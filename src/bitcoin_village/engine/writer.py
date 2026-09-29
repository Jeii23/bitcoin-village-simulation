"""Coordinator-owned schedules and atomic Phase 5 event commits."""

from __future__ import annotations

from dataclasses import dataclass, field
import threading
from typing import Sequence

from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from bitcoin_village.config import ScenarioConfigV1, scenario_config_hash
from bitcoin_village.domain import event_schemas as s
from bitcoin_village.persistence.canonical import (
    HashWork, Phase05Error, canonical_json, content_hash, content_identifier, domain_bytes,
    raw_digest, safe_boundary, sha256, u64, failure_point,
)
from bitcoin_village.persistence.database import RepositoryPaths, WriterLock, database_engine
from bitcoin_village.persistence.migrations import HEAD, apply_revision, validate_schema
from bitcoin_village.persistence.models import COMMAND_PAYLOAD_TYPES, EVENT_RULES, TABLES
from bitcoin_village.persistence.repository import (
    Checkpoint, RowStore, SourceView, chain_anchor, commit_records, initialize, initialization_transition,
    source_record, transition_record, verify_principal_mapping,
)
from .clock import apply_event, coordinates
from .randomness import Randomness, exogenous_context_id, treatment_context_id, principal_order


def _existing(identity):
    return s.make(s.ExistingSourceLocatorV1,locator_kind='existing_source',source_id=identity)


def _event_locator(command_id, ordinal):
    return s.make(s.CommandEventLocatorV1,locator_kind='command_event',command_id=command_id,event_ordinal_within_command=ordinal)


def _observation_locator(command_id, ordinal, principal_id):
    return s.make(s.CommandObservationLocatorV1,locator_kind='command_observation',command_id=command_id,event_ordinal_within_command=ordinal,principal_id=principal_id)


def command_handler(*, identity: s.CommitCommandIdentityInputV1, command_id: str,
                    payload: s.CommandPayload, state: s.EngineStateV1,
                    run: s.SimulationRunV1, principals, prior_source,
                    live: Randomness | None, recorded_draws=()) -> tuple[s.RegisteredEventIntentV1,...]:
    """The closed synthetic handler chooses every subject, event, and structural assertion."""
    principal=next((p for p in principals if p.principal_id==identity.producer_principal_id),None)
    if principal is None or principal.run_id!=run.run_id:
        raise Phase05Error('source_owner_mismatch')
    expected=COMMAND_PAYLOAD_TYPES.get(identity.command_schema_id)
    if type(payload) is not expected:
        raise Phase05Error('command_schema_invalid')
    is_claim=type(payload) is s.SyntheticClaimPayloadV1
    if principal.principal_kind!=('actor' if is_claim else 'engine'):
        raise Phase05Error('source_owner_mismatch')
    actors={p.principal_ordinal:p for p in principals if p.principal_kind=='actor'}
    if type(payload) is s.SyntheticOccurrenceAndTransitionCommandPayloadV1:
        # Fixture subject is a semantic engine command slot, allocated before payloads.
        subject=actors[identity.command_local_ordinal % 15].principal_id
        events=(('phase05.synthetic_occurrence_recorded',payload.occurrence,(subject,)),
                ('phase05.synthetic_state_transitioned',payload.transition,(subject,)))
    elif is_claim:
        events=(('phase05.synthetic_claim_recorded',payload,(actors[(principal.principal_ordinal+1)%15].principal_id,)),)
    elif type(payload) is s.VisibilityGrantedPayloadV1:
        if payload.grantee_principal_id not in {p.principal_id for p in actors.values()} or payload.projection_schema_id!='phase05.synthetic-occurrence.actor-projection-v1':
            raise Phase05Error('visibility_projection_invalid')
        events=(('phase05.visibility_granted',payload,(payload.grantee_principal_id,)),)
    else:
        event_type={s.RunInitializedPayloadV1:'phase05.run_initialized',s.ClockAdvancedPayloadV1:'phase05.clock_advanced',s.RecoveryVerifiedPayloadV1:'phase05.recovery_verified'}[type(payload)]
        events=((event_type,payload,()),)
    intents=[]
    for ordinal,(event_type,event_payload,subjects) in enumerate(events):
        rule=EVENT_RULES[event_type]
        current=_event_locator(command_id,ordinal)
        preceding=_event_locator(command_id,ordinal-1) if ordinal else prior_source
        evidence=[]
        causal=[]
        correlations=[]
        draws=()
        if event_type=='phase05.synthetic_occurrence_recorded':
            batch=identity.coordinates
            coordinate=s.make(s.TreatmentRandomCoordinatesV1,simulation_time_us=batch.simulation_time_us,day=batch.day,phase_ordinal=batch.phase_ordinal,round=batch.round,tick=batch.tick,entity_id=subjects[0],decision_id=command_id,draw_index=0)
            if live is not None:
                draw=live.treatment(coordinate)
            else:
                matching=tuple(d for d in recorded_draws if d.coordinates==coordinate)
                if len(matching)!=1:
                    raise Phase05Error('randomness_draw_conflict')
                draw=matching[0]
            if draw.randomness_class!='treatment_specific' or draw.domain!='phase05_synthetic_occurrence_v1' or draw.randomness_context_id!=treatment_context_id(run.treatment_context):
                raise Phase05Error('experimental_context_invalid')
            draws=(draw,)
        if is_claim:
            target=_observation_locator(command_id,ordinal,principal.principal_id)
            cited=_existing(event_payload.about_observation_id)
            for role in rule.evidence_roles:
                evidence.append(s.make(s.EvidenceSpecV1,principal_id=principal.principal_id,target_source=target,evidence_source=cited,evidence_role=role))
            causal.append(s.make(s.CausalLinkSpecV1,principal_id=principal.principal_id,source=cited,target=target,link_type='responds_to'))
            for link_type in rule.correlation_link_types:
                correlations.append(s.make(s.CorrelationLinkSpecV1,principal_id=principal.principal_id,left_source=cited,right_source=target,link_type=link_type))
        else:
            cited_sources=tuple(_existing(source) for source in (run.run_input.phase3_prehistory_source_id,run.run_input.phase4_prehistory_source_id))
            if preceding is not None:
                cited_sources=(*cited_sources,preceding)
            for role in rule.evidence_roles:
                for cited in cited_sources:
                    evidence.append(s.make(s.EvidenceSpecV1,principal_id=principal.principal_id,target_source=current,evidence_source=cited,evidence_role=role))
            if event_type=='phase05.visibility_granted':
                preceding=_existing(event_payload.source_event_id)
            if preceding is not None:
                for link_type in rule.causal_link_types:
                    causal.append(s.make(s.CausalLinkSpecV1,principal_id=principal.principal_id,source=preceding,target=current,link_type=link_type))
                for link_type in rule.correlation_link_types:
                    correlations.append(s.make(s.CorrelationLinkSpecV1,principal_id=principal.principal_id,left_source=preceding,right_source=current,link_type=link_type))
        intent=s.make(s.RegisteredEventIntentV1,event_type=event_type,event_ordinal_within_command=ordinal,
            subject_principal_ids=subjects,payload=event_payload,payload_sha256=content_hash(event_payload),
            random_draws=draws,visibility_rule_id=rule.visibility_rule_id,evidence_specs=tuple(evidence),
            causal_link_specs=tuple(causal),correlation_link_specs=tuple(correlations))
        # Check state-dependent payloads in their semantic command/event order.
        state=apply_event(state,event_type,event_payload,state.last_committed_sequence+1)
        intents.append(intent)
    return tuple(intents)


def actor_projection(event: s.EventV1, schema_id: str):
    """Direct field allowlists. No full-event redaction path exists."""
    p=event.payload
    if schema_id=='phase05.run-initialized.actor-projection-v1' and type(p) is s.RunInitializedPayloadV1:
        return s.make(s.RunInitializedActorProjectionV1,record_kind='engine_control',event_type=event.event_type,run_id=event.run_id,epoch_time_us=p.epoch_time_us,behavioral_measurement_start_height=p.behavioral_measurement_start_height)
    if schema_id=='phase05.clock-advanced.actor-projection-v1' and type(p) is s.ClockAdvancedPayloadV1:
        return s.make(s.ClockAdvancedActorProjectionV1,record_kind='engine_control',event_type=event.event_type,from_simulation_time_us=p.from_simulation_time_us,to_simulation_time_us=p.to_simulation_time_us,from_day=p.from_day,to_day=p.to_day,to_round=p.to_round,to_tick=p.to_tick)
    if schema_id=='phase05.synthetic-occurrence.actor-projection-v1' and type(p) is s.SyntheticOccurrencePayloadV1:
        return s.make(s.SyntheticOccurrenceActorProjectionV1,record_kind='objective_occurrence',event_type=event.event_type,occurrence_code=p.occurrence_code,public_value=p.public_value,subject_principal_ids=event.subject_principal_ids)
    if schema_id=='phase05.synthetic-state-transition.actor-projection-v1' and type(p) is s.SyntheticStateTransitionPayloadV1:
        return s.make(s.SyntheticStateTransitionActorProjectionV1,record_kind='objective_state_transition',event_type=event.event_type,counter_id=p.counter_id,previous_value=p.previous_value,delta=p.delta,new_value=p.new_value)
    if schema_id=='phase05.synthetic-claim.owner-projection-v1' and type(p) is s.SyntheticClaimPayloadV1:
        return s.make(s.SyntheticClaimOwnerProjectionV1,record_kind='claim',event_type=event.event_type,claimant_principal_id=event.emitter_principal_id,subject_principal_ids=event.subject_principal_ids,claim_code=p.claim_code,claimed_value=p.claimed_value,about_observation_id=p.about_observation_id)
    if schema_id=='phase05.synthetic-claim.recipient-projection-v1' and type(p) is s.SyntheticClaimPayloadV1:
        return s.make(s.SyntheticClaimRecipientProjectionV1,record_kind='claim',event_type=event.event_type,claimant_principal_id=event.emitter_principal_id,subject_principal_ids=event.subject_principal_ids,claim_code=p.claim_code,claimed_value=p.claimed_value)
    if schema_id=='phase05.visibility-granted.actor-projection-v1' and type(p) is s.VisibilityGrantedPayloadV1:
        return s.make(s.VisibilityGrantedActorProjectionV1,record_kind='engine_control',event_type=event.event_type,source_event_id=p.source_event_id,grantee_principal_id=p.grantee_principal_id,projection_schema_id=p.projection_schema_id,availability_mode=p.availability_mode)
    raise Phase05Error('visibility_projection_invalid')


def _grant(source: s.EventV1, created: s.EventV1, principal_id: str, schema_id: str, basis: str):
    if source.run_id != created.run_id:
        raise Phase05Error('source_owner_mismatch')
    if (source.timestamp.simulation_time_us, source.sequence) > (created.timestamp.simulation_time_us, created.sequence):
        raise Phase05Error('source_future')
    if source.information_class in ('evaluator_only','administrator_only','restricted_research'):
        raise Phase05Error('visibility_projection_invalid')
    rule = EVENT_RULES[source.event_type]
    permitted = False
    if source.event_id == created.event_id:
        if rule.visibility_rule_id == 'phase05.visibility.public-all-at-source-v1':
            permitted = basis == 'public_projection' and schema_id == rule.projection_schema_ids[0]
        elif source.event_type in ('phase05.synthetic_occurrence_recorded', 'phase05.visibility_granted'):
            permitted = basis == 'event_subject' and principal_id in source.subject_principal_ids and schema_id == rule.projection_schema_ids[0]
        elif source.event_type == 'phase05.synthetic_claim_recorded':
            expected = rule.projection_schema_ids[0] if principal_id == source.emitter_principal_id else rule.projection_schema_ids[1]
            permitted = basis == 'event_participant' and principal_id in (source.emitter_principal_id, *source.subject_principal_ids) and schema_id == expected
    elif created.event_type == 'phase05.visibility_granted' and source.event_type == 'phase05.synthetic_occurrence_recorded':
        if source.sequence >= created.sequence:
            raise Phase05Error('source_future')
        payload = created.payload
        permitted = (basis == 'explicit_engine_rule' and payload.source_event_id == source.event_id
            and principal_id == payload.grantee_principal_id and principal_id in created.subject_principal_ids
            and principal_id not in source.subject_principal_ids
            and schema_id == payload.projection_schema_id == rule.projection_schema_ids[0])
    if not permitted:
        raise Phase05Error('visibility_projection_invalid')
    projection=actor_projection(source,schema_id)
    digest=content_hash(projection)
    identity=s.make(s.VisibilityGrantIdentityInputV1,run_id=source.run_id,source_event_id=source.event_id,granted_by_event_id=created.event_id,principal_id=principal_id,grant_basis=basis,projection_schema_id=schema_id,projection_sha256=digest,information_class=source.information_class,available_from_sequence=created.sequence,available_from_time_us=created.timestamp.simulation_time_us)
    grant=s.identified(s.VisibilityGrantV1,identity)
    observation=s.identified(s.ActorObservationV1,s.make(s.ActorObservationIdentityInputV1,run_id=source.run_id,principal_id=principal_id,source_event_id=source.event_id,created_by_event_id=created.event_id,grant_id=grant.grant_id,observed_at_sequence=created.sequence,observed_at_time_us=created.timestamp.simulation_time_us,projection_schema_id=schema_id,projection=projection,projection_sha256=digest,source_semantic_class=source.semantic_class,information_class=source.information_class))
    return grant,observation


def validate_schedule(schedule: s.OrderingScheduleV1, run: s.SimulationRunV1, principals, live: Randomness | None):
    if schedule.run_id!=run.run_id:
        raise Phase05Error('experimental_context_invalid')
    by_id={p.principal_id:p for p in principals}
    for rank in schedule.seeded_principal_ranks:
        principal=by_id.get(rank.principal_id)
        if principal is None or rank.draw.randomness_context_id!=exogenous_context_id(run.exogenous_context):
            raise Phase05Error('experimental_context_invalid')
        principal_order(rank,principal)
        if live is not None and live.exogenous(rank.draw.coordinates)!=rank.draw:
            raise Phase05Error('randomness_draw_conflict')
    return {rank.principal_id:rank for rank in schedule.seeded_principal_ranks}


def ordered_expected(batch: s.CommitBatchV1, principals):
    by_id={p.principal_id:p for p in principals}
    ranks={rank.principal_id:rank for rank in batch.ordering_schedule.seeded_principal_ranks}
    return tuple(sorted(batch.expected_commands,key=lambda command:(*principal_order(ranks[command.producer_principal_id],by_id[command.producer_principal_id]),command.command_local_ordinal)))


def prepare_request(batch: s.CommitBatchV1, checkpoint: Checkpoint, run: s.SimulationRunV1,
                    principals, prior_source, *, live: Randomness | None, recorded_draws=()):
    validate_schedule(batch.ordering_schedule,run,principals,live)
    state=checkpoint.state
    ranks={rank.principal_id:rank for rank in batch.ordering_schedule.seeded_principal_ranks}
    commands=[]
    for expected in ordered_expected(batch,principals):
        identity=s.make(s.CommitCommandIdentityInputV1,run_id=run.run_id,batch_id=batch.batch_id,coordinates=batch.coordinates,producer_principal_id=expected.producer_principal_id,command_schema_id=expected.command_schema_id,command_payload_sha256=expected.command_payload_sha256,command_local_ordinal=expected.command_local_ordinal)
        command_id=content_identifier('command_sha256:','bvs-phase05-command-id-v1',identity)
        intents=command_handler(identity=identity,command_id=command_id,payload=expected.command_payload,state=state,run=run,principals=principals,prior_source=prior_source,live=live,recorded_draws=recorded_draws)
        command=s.make(s.CommitCommandV1,**identity.model_dump(),command_id=command_id,command_payload=expected.command_payload,seeded_principal_rank_hex=ranks[expected.producer_principal_id].rank_output_hex,event_intents=intents)
        commands.append(command)
        for intent in intents:
            state=apply_event(state,intent.event_type,intent.payload,state.last_committed_sequence+1)
        prior_source=_event_locator(command_id,len(intents)-1)
    content=s.make(s.CommitRequestContentV1,run_id=run.run_id,batch=batch,expected_command_set_sha256=batch.expected_command_set_sha256,ordered_commands=tuple(commands),ordered_command_ids=tuple(c.command_id for c in commands),expected_event_count=sum(len(c.event_intents) for c in commands))
    return s.CommitRequestV1.model_validate({**content.model_dump(),'commit_request_id':content_identifier('commit_request_sha256:','bvs-phase05-commit-request-id-v1',content),'request_sha256':content_hash(content)})


def build_commit(request: s.CommitRequestV1, checkpoint: Checkpoint, run: s.SimulationRunV1,
                 principals, sources: SourceView, event_lookup, *, live: Randomness | None):
    """Derive only the current request's rows and terminal; no historical snapshot input."""
    head=checkpoint.head
    if checkpoint.schema_meta.current_schema_revision!=HEAD:
        raise Phase05Error('schema_revision_mismatch')
    if request.batch.coordinates!=coordinates(checkpoint.state):
        raise Phase05Error('clock_regression')
    previous=event_lookup(head.last_sequence) if head.last_sequence else None
    prior_source=_existing(previous.event_id) if previous is not None else None
    recorded_draws=tuple(d for command in request.ordered_commands for intent in command.event_intents for d in intent.random_draws)
    expected=prepare_request(request.batch,checkpoint,run,principals,prior_source,live=live,recorded_draws=recorded_draws)
    if canonical_json(expected)!=canonical_json(request):
        raise Phase05Error('commit_order_invalid')
    state=checkpoint.state
    previous_hash=head.last_event_hash
    events=[]
    intents=[]
    locators={}
    for command in request.ordered_commands:
        for intent in command.event_intents:
            rule=EVENT_RULES[intent.event_type]
            next_state=apply_event(state,intent.event_type,intent.payload,state.last_committed_sequence+1)
            timestamp=s.make(s.SimulationTimestampV1,**{name:getattr(request.batch.coordinates,name) for name in s.BatchCoordinatesV1.model_fields if name!='schema_version'},insertion_ordinal=len(events))
            content=s.make(s.EventContentV1,run_id=run.run_id,sequence=next_state.last_committed_sequence,commit_request_id=request.commit_request_id,timestamp=timestamp,emitter_principal_id=command.producer_principal_id,subject_principal_ids=intent.subject_principal_ids,event_type=intent.event_type,semantic_class=rule.semantic_class,information_class=rule.information_class,origin='phase05_simulation',payload=intent.payload,payload_sha256=intent.payload_sha256,random_draws=intent.random_draws,state_before_sha256=state.state_sha256,state_after_sha256=next_state.state_sha256)
            event_id='event_sha256:'+sha256(domain_bytes('bvs-phase05-event-id-v1')+raw_digest(run.run_id,'run_sha256:')+u64(content.sequence)+raw_digest(content_hash(content),'sha256:'))[7:]
            chain=s.EventChainInputV1.model_validate({**content.model_dump(),'event_id':event_id,'previous_event_hash':previous_hash})
            event=s.EventV1.model_validate({**chain.model_dump(),'event_hash':sha256(domain_bytes('bvs-phase05-event-chain-v1')+raw_digest(previous_hash,'sha256:')+canonical_json(chain))})
            if type(event.payload) is s.RunInitializedPayloadV1:
                payload=event.payload
                if (payload.run_input_sha256!=run.run_input_sha256 or payload.epoch_time_us!=run.run_input.epoch_time_us or payload.prehistory_source_ids!=(run.run_input.phase3_prehistory_source_id,run.run_input.phase4_prehistory_source_id) or any(getattr(payload,name)!=getattr(checkpoint.schema_meta,name) for name in ('run_creation_schema_revision','run_creation_migration_manifest_sha256','current_schema_revision','current_schema_manifest_sha256'))):
                    raise Phase05Error('prehistory_boundary_invalid')
            if type(event.payload) is s.RecoveryVerifiedPayloadV1:
                if event.payload.repository_terminal_before!=head.repository_terminal_sha256 or event.payload.recovered_event_hash!=head.last_event_hash:
                    raise Phase05Error('repository_invalid')
            events.append(event)
            intents.append(intent)
            locators[('command_event',command.command_id,intent.event_ordinal_within_command)]=event.event_id
            sources.add(source_record(event,source_type='event',run_id=run.run_id,sequence=event.sequence,time_us=timestamp.simulation_time_us,owner=None,information_class=event.information_class))
            state=next_state
            previous_hash=event.event_hash
    by_event={event.event_id:event for event in events}
    visibility={}
    for command in request.ordered_commands:
        for intent in command.event_intents:
            event=by_event[locators[('command_event',command.command_id,intent.event_ordinal_within_command)]]
            rule=EVENT_RULES[event.event_type]
            pairs=[]
            actors=tuple(p for p in principals if p.principal_kind=='actor')
            if rule.visibility_rule_id=='phase05.visibility.public-all-at-source-v1':
                pairs=[_grant(event,event,p.principal_id,rule.projection_schema_ids[0],'public_projection') for p in actors]
            elif event.event_type=='phase05.synthetic_occurrence_recorded':
                pairs=[_grant(event,event,event.subject_principal_ids[0],rule.projection_schema_ids[0],'event_subject')]
            elif event.event_type=='phase05.synthetic_claim_recorded':
                sources.visible(event.payload.about_observation_id,event.emitter_principal_id,sequence=event.sequence-1,time_us=event.timestamp.simulation_time_us)
                pairs=[_grant(event,event,event.emitter_principal_id,rule.projection_schema_ids[0],'event_participant')]
                if event.subject_principal_ids[0]!=event.emitter_principal_id:
                    pairs.append(_grant(event,event,event.subject_principal_ids[0],rule.projection_schema_ids[1],'event_participant'))
            elif event.event_type=='phase05.visibility_granted':
                p=event.payload
                source=by_event.get(p.source_event_id) or event_lookup(p.source_event_id)
                if source is None: raise Phase05Error('source_not_found')
                if source.event_type!='phase05.synthetic_occurrence_recorded': raise Phase05Error('source_type_invalid')
                if source.run_id!=run.run_id or source.sequence>=event.sequence: raise Phase05Error('source_future')
                if p.grantee_principal_id in source.subject_principal_ids: raise Phase05Error('visibility_projection_invalid')
                pairs=[_grant(event,event,p.grantee_principal_id,rule.projection_schema_ids[0],'event_subject'),_grant(source,event,p.grantee_principal_id,p.projection_schema_id,'explicit_engine_rule')]
            for grant,observation in pairs:
                sources.add(source_record(observation,source_type='observation',run_id=run.run_id,sequence=observation.observed_at_sequence,time_us=observation.observed_at_time_us,owner=observation.principal_id,information_class=observation.information_class))
                if observation.source_event_id==event.event_id:
                    key=('command_observation',command.command_id,intent.event_ordinal_within_command,observation.principal_id)
                    if key in locators: raise Phase05Error('visibility_projection_invalid')
                    locators[key]=observation.observation_id
            visibility[event.event_id]=pairs
    def resolve(locator):
        if locator.locator_kind=='existing_source':
            sources.get(locator.source_id)
            return locator.source_id
        key=(locator.locator_kind,locator.command_id,locator.event_ordinal_within_command)
        if locator.locator_kind=='command_observation': key=(*key,locator.principal_id)
        if key not in locators: raise Phase05Error('source_not_found')
        return locators[key]
    outbox=[]
    export_hash=head.last_export_hash
    evidence_edges=[]
    causal_edges=[]
    correlation_pairs=set()
    for event,intent in zip(events,intents):
        evidence=[]
        causal=[]
        correlations=[]
        common=dict(run_id=run.run_id,created_by_event_id=event.event_id,created_at_sequence=event.sequence,created_at_time_us=event.timestamp.simulation_time_us)
        for spec in intent.evidence_specs:
            row=s.identified(s.EvidenceReferenceV1,s.make(s.EvidenceReferenceIdentityInputV1,**common,principal_id=spec.principal_id,target_source_id=resolve(spec.target_source),evidence_source_id=resolve(spec.evidence_source),evidence_role=spec.evidence_role))
            sources.validate_evidence(row,event)
            evidence_edges.append((row.target_source_id,row.evidence_source_id))
            evidence.append(row)
        for spec in intent.causal_link_specs:
            row=s.identified(s.TypedCausalLinkV1,s.make(s.TypedCausalLinkIdentityInputV1,**common,principal_id=spec.principal_id,source_id=resolve(spec.source),target_id=resolve(spec.target),link_type=spec.link_type))
            sources.validate_causal(row,event)
            causal_edges.append((row.source_id,row.target_id))
            causal.append(row)
        for spec in intent.correlation_link_specs:
            left,right=sorted((resolve(spec.left_source),resolve(spec.right_source)),key=lambda value:raw_digest(value,value.split(':')[0]+':'))
            row=s.identified(s.TypedCorrelationLinkV1,s.make(s.TypedCorrelationLinkIdentityInputV1,**common,principal_id=spec.principal_id,left_source_id=left,right_source_id=right,link_type=spec.link_type))
            sources.validate_correlation(row,event)
            pair=(left,right,spec.link_type)
            if pair in correlation_pairs: raise Phase05Error('link_type_invalid')
            correlation_pairs.add(pair)
            correlations.append(row)
        for kind,rows in (('evidence_reference',evidence),('causal_link',causal),('correlation_link',correlations)):
            for row in rows:
                sources.add(source_record(row,source_type=kind,run_id=run.run_id,sequence=event.sequence,time_us=event.timestamp.simulation_time_us,owner=row.principal_id,information_class='actor_private' if next(p for p in principals if p.principal_id==row.principal_id).principal_kind=='actor' else 'restricted_research'))
        pairs=visibility[event.event_id]
        content=s.make(s.CommittedEventBundleChainInputV1,event=event,visibility_grants=tuple(sorted((g for g,_ in pairs),key=lambda g:(g.principal_id,g.grant_id))),actor_observations=tuple(sorted((o for _,o in pairs),key=lambda o:(o.principal_id,o.observation_id))),evidence_references=tuple(sorted(evidence,key=lambda e:e.evidence_reference_id)),causal_links=tuple(sorted(causal,key=lambda c:c.causal_link_id)),correlation_links=tuple(sorted(correlations,key=lambda c:c.correlation_link_id)),previous_export_hash=export_hash)
        export_hash=sha256(domain_bytes('bvs-phase05-jsonl-chain-v1')+raw_digest(export_hash,'sha256:')+canonical_json(content))
        bundle=s.CommittedEventBundleV1.model_validate({**content.model_dump(),'export_hash':export_hash})
        line=canonical_json(bundle)+b'\n'
        identity=s.make(s.OutboxIdentityInputV1,run_id=run.run_id,event_sequence=event.sequence,event_id=event.event_id,bundle_sha256=content_hash(bundle),previous_export_hash=bundle.previous_export_hash,export_hash=export_hash,line_sha256=sha256(line))
        outbox.append(s.make(s.ImmutableOutboxProjectionV1,**identity.model_dump(),outbox_id=content_identifier('outbox_sha256:','bvs-phase05-outbox-id-v1',identity),bundle=bundle,line_bytes_lowerhex=line.hex()))
    from bitcoin_village.persistence.repository import assert_acyclic
    assert_acyclic(evidence_edges,'evidence_cycle')
    assert_acyclic(causal_edges,'causal_cycle')
    receipt_identity=s.make(s.CommitReceiptIdentityInputV1,run_id=run.run_id,commit_request_id=request.commit_request_id,batch_id=request.batch.batch_id,request_sha256=request.request_sha256,expected_command_set_sha256=request.expected_command_set_sha256,ordered_command_ids=request.ordered_command_ids,first_sequence=events[0].sequence,last_sequence=events[-1].sequence,event_ids=tuple(e.event_id for e in events),event_hashes=tuple(e.event_hash for e in events),outbox_ids=tuple(o.outbox_id for o in outbox),engine_state_after_sha256=state.state_sha256,event_chain_terminal_after=events[-1].event_hash,export_chain_terminal_after=export_hash,repository_terminal_before=head.repository_terminal_sha256,repository_transition_ordinal=head.last_transition_ordinal+1,database_generation_id=checkpoint.schema_meta.database_generation_id,current_schema_revision=checkpoint.schema_meta.current_schema_revision,current_schema_manifest_sha256=checkpoint.schema_meta.current_schema_manifest_sha256)
    receipt=s.CommitReceiptTerminalProjectionV1.model_validate({**receipt_identity.model_dump(),'receipt_id':content_identifier('commit_receipt_sha256:','bvs-phase05-commit-receipt-id-v1',receipt_identity)})
    head_after=s.make(s.SequenceHeadTransitionProjectionV1,run_id=run.run_id,next_sequence=events[-1].sequence+1,last_sequence=events[-1].sequence,last_event_hash=events[-1].event_hash,last_export_hash=export_hash,last_commit_receipt_id=receipt.receipt_id,terminal_transition_kind='commit',last_transition_ordinal=head.last_transition_ordinal+1)
    delta=s.make(s.CommitDeltaV1,schema_meta=checkpoint.schema_meta,engine_state_before=checkpoint.state,engine_state_after=state,sequence_head_before=s.project(s.SequenceHeadTransitionProjectionV1,head),sequence_head_after=head_after,request=request,new_immutable_sources=tuple(sorted(sources.pending.values(),key=lambda r:r.source_id)),outbox_entries=tuple(outbox),receipt=receipt)
    transition=transition_record(s.make(s.RepositoryTransitionV1,run_id=run.run_id,transition_ordinal=head.last_transition_ordinal+1,transition_kind='commit',repository_terminal_before=head.repository_terminal_sha256,delta=delta))
    full_receipt=s.CommitReceiptV1.model_validate({**receipt.model_dump(),'repository_terminal_after':transition.repository_terminal_after})
    full_head=s.SequenceHeadV1.model_validate({**head_after.model_dump(),'repository_terminal_sha256':transition.repository_terminal_after})
    return delta,transition,full_receipt,Checkpoint(state,full_head,checkpoint.schema_meta)


class Invocation:
    """Producer port: its only accepted input is the preassigned strict payload."""
    __slots__=('_slot','_payload','_closed','_guard','_live')
    def __init__(self, slot: s.CommandScheduleSlotV1, live: Randomness):
        self._slot=slot
        self._payload=None
        self._closed=False
        self._guard=threading.Lock()
        self._live=live

    @safe_boundary('command_schema_invalid')
    def submit(self, payload):
        with self._guard:
            if self._closed: raise Phase05Error('commit_command_late')
            try:
                self._live.assert_safe(payload)
                model=COMMAND_PAYLOAD_TYPES[self._slot.command_schema_id]
                value=model.model_validate(payload.model_dump() if isinstance(payload,s.StrictV1) else payload)
                self._live.assert_safe(value)
            except ValidationError:
                raise Phase05Error('command_schema_invalid') from None
            if self._payload is not None:
                if value==self._payload: raise Phase05Error('commit_command_duplicate')
                raise Phase05Error('commit_batch_conflicting')
            self._payload=value


@dataclass(eq=False)
class FrozenBatch:
    schedule: s.OrderingScheduleV1
    invocations: tuple[Invocation,...]
    _owner: object = field(repr=False)
    _request: s.CommitRequestV1 | None = field(default=None,repr=False)


class EngineWriter:
    """Trusted coordinator and sole writer; actors receive only Invocation ports."""
    @safe_boundary()
    def __init__(self, run: s.SimulationRunV1, live: Randomness, *,
                 fixture: s.Phase05DeterministicFixtureV1,
                 configuration: ScenarioConfigV1, create: bool = False):
        self.live=live
        self._lock=None
        self._engine=None
        self._connection=None
        self._closed=False
        self._unusable=False
        self._owner=object()
        self._queue=[]
        self._slots={}
        self._membership={}
        self.last_commit_work=None
        self.fail_at=None
        self._history_identities=set()
        try:
            self.run=s.SimulationRunV1.model_validate(run.model_dump())
            fixture=s.Phase05DeterministicFixtureV1.model_validate(fixture.model_dump())
            configuration=ScenarioConfigV1.model_validate(configuration.model_dump())
            if (fixture.matched_scenario!=run.matched_scenario or fixture.treatment!=run.treatment
                or content_hash(fixture)!=run.run_input.scenario_sha256
                or 'sha256:'+scenario_config_hash(configuration)!=run.configuration.base_configuration_sha256
                or fixture.prehistory.phase3_source_sha256!=run.run_input.phase3_prehistory_source_sha256
                or fixture.prehistory.phase4_source_sha256!=run.run_input.phase4_prehistory_source_sha256):
                raise Phase05Error('experimental_context_invalid')
            live.verify_run(self.run)
            self.principals=live.principals()
            verify_principal_mapping(self.run,self.principals,live)
            # Validate creation identities/provenance without creating paths or
            # applying a migration. Recorded replay uses its own seedless path.
            initialization_transition(self.run,self.principals)
            self.paths=RepositoryPaths(run.run_id,create=create)
            self._lock=WriterLock(self.paths)
            if (self.paths.migration/'active-operation-v1.json').exists():
                from bitcoin_village.persistence.migrations import recover_migration
                recover_migration(self.paths)
            exists=self.paths.database.exists()
            if not exists:
                if not create: raise Phase05Error('repository_invalid')
                apply_revision(self.paths.database,HEAD)
            self._engine=database_engine(self.paths.database,readonly=False)
            self._connection=self._engine.connect()
            self.store=RowStore(self._connection,run.run_id)
            self._connection.exec_driver_sql('BEGIN IMMEDIATE')
            existing=self.store.get('simulation_runs',run.run_id)
            if existing is None:
                if not create: raise Phase05Error('repository_invalid')
                initialize(self.store,run,self.principals)
                self._connection.commit()
            else:
                if existing!=run: raise Phase05Error('experimental_context_invalid')
                self._connection.rollback()
            from bitcoin_village.persistence.repository import audit_repository
            audited=audit_repository(self.store,run=run,live=live)
            self.checkpoint=audited.checkpoint
            self.audit_counts=audited.counts
            self._membership=audited.membership
            self._verified_sources={r.source_id:r for r in audited.inventory['immutable_sources']}
            self._verified_events={r.event_id:r for r in audited.inventory['events']}
            self._events_by_sequence={r.sequence:r for r in audited.inventory['events']}
            self._remember_history((table,row) for table,rows in audited.inventory.items() for row in rows)
            for schedule in audited.schedules:
                key=canonical_json(schedule.coordinates)
                self._slots[key]=max(self._slots.get(key,0),schedule.schedule_slot+1)
            self._connection.rollback()
            from bitcoin_village.persistence.outbox import materialize
            materialize(self.paths,self.store)
        except BaseException:
            self.close()
            raise

    def __enter__(self): return self
    def __exit__(self,*_): self.close()

    def close(self):
        if self._connection is not None:
            self._connection.close()
            self._connection=None
        if self._engine is not None:
            self._engine.dispose()
        if self._lock is not None:
            self._lock.close()
        self.live.close()
        self._closed=True

    def _ready(self):
        if self._closed or self._unusable: raise Phase05Error('repository_invalid')

    def _event(self, identity):
        if type(identity) is str:
            return self._verified_events.get(identity)
        if type(identity) is not int: raise Phase05Error('source_type_invalid')
        return self._events_by_sequence.get(identity)

    def _remember_history(self,records):
        from bitcoin_village.persistence.models import PRIMARY_KEYS
        for table,record in records:
            for key in PRIMARY_KEYS[table]:
                if hasattr(record,key):
                    self._history_identities.add((type(record).__name__,key,getattr(record,key)))

    @safe_boundary()
    def freeze(self, commands: Sequence[tuple[s.PrincipalV1,str]]) -> FrozenBatch:
        """Called only by trusted engine code, before invoking any payload producer."""
        self._ready()
        if not commands or len(commands)>4096: raise Phase05Error('commit_batch_incomplete')
        coordinates_value=coordinates(self.checkpoint.state)
        key=canonical_json(coordinates_value)
        schedule_slot=self._slots.get(key,0)
        slots=[]
        ordinals={}
        for principal,command_schema in commands:
            if principal not in self.principals or command_schema not in COMMAND_PAYLOAD_TYPES:
                raise Phase05Error('command_schema_invalid')
            if (command_schema=='phase05.record_claim.command-v1')!=(principal.principal_kind=='actor'):
                raise Phase05Error('source_owner_mismatch')
            ordinal=ordinals.get(principal.principal_id,0)
            slots.append(s.make(s.CommandScheduleSlotV1,producer_principal_id=principal.principal_id,command_schema_id=command_schema,command_local_ordinal=ordinal))
            ordinals[principal.principal_id]=ordinal+1
        slots=tuple(sorted(slots,key=lambda slot:(slot.producer_principal_id,slot.command_local_ordinal)))
        identity=s.make(s.OrderingScheduleIdentityInputV1,run_id=self.run.run_id,coordinates=coordinates_value,schedule_slot=schedule_slot)
        identifier=content_identifier('schedule_sha256:','bvs-phase05-ordering-schedule-id-v1',identity)
        ranks=[]
        for principal in sorted((p for p in self.principals if p.principal_id in ordinals),key=lambda p:p.principal_id):
            c=s.make(s.ExogenousRandomCoordinatesV1,**{name:getattr(coordinates_value,name) for name in ('simulation_time_us','day','phase_ordinal','round','tick')},schedule_slot=schedule_slot,entity_kind=principal.principal_kind,entity_ordinal=principal.principal_ordinal,draw_index=0)
            draw=self.live.exogenous(c)
            ranks.append(s.make(s.SeededPrincipalRankV1,run_id=self.run.run_id,schedule_id=identifier,principal_id=principal.principal_id,draw=draw,rank_output_hex=draw.output_hex))
        schedule=s.make(s.OrderingScheduleV1,schedule_id=identifier,run_id=self.run.run_id,coordinates=coordinates_value,schedule_slot=schedule_slot,command_slots=slots,seeded_principal_ranks=tuple(ranks))
        frozen=FrozenBatch(schedule,tuple(Invocation(slot,self.live) for slot in slots),self._owner)
        self._queue.append(frozen)
        self._slots[key]=schedule_slot+1
        return frozen

    @safe_boundary()
    def collect(self, frozen: FrozenBatch) -> s.CommitRequestV1:
        self._ready()
        if frozen._owner is not self._owner: raise Phase05Error('commit_command_unexpected')
        if frozen._request is not None: return frozen._request
        if not self._queue or self._queue[0] is not frozen: raise Phase05Error('commit_order_invalid')
        # Acquire all ports in their fixed schedule order to close collection atomically.
        for port in frozen.invocations: port._guard.acquire()
        try:
            if any(port._payload is None for port in frozen.invocations):
                raise Phase05Error('commit_batch_incomplete')
            expected=tuple(s.make(s.ExpectedCommandV1,producer_principal_id=port._slot.producer_principal_id,command_schema_id=port._slot.command_schema_id,command_payload=port._payload,command_payload_sha256=content_hash(port._payload),command_local_ordinal=port._slot.command_local_ordinal) for port in frozen.invocations)
            expected_hash=sha256(domain_bytes('bvs-phase05-expected-command-set-v1')+canonical_json([command.model_dump(mode='json') for command in expected]))
            batch_content=s.make(s.CommitBatchIdentityInputV1,run_id=self.run.run_id,batch_kind='phase05_closed_batch_v1',coordinates=frozen.schedule.coordinates,ordering_schedule=frozen.schedule,command_registry_sha256=self.run.run_input.command_registry_sha256,expected_commands=expected,expected_command_count=len(expected),expected_command_set_sha256=expected_hash)
            batch=s.CommitBatchV1.model_validate({**batch_content.model_dump(),'batch_id':content_identifier('batch_sha256:','bvs-phase05-commit-batch-id-v1',batch_content)})
            prior=self._event(self.checkpoint.head.last_sequence) if self.checkpoint.head.last_sequence else None
            request=prepare_request(batch,self.checkpoint,self.run,self.principals,_existing(prior.event_id) if prior else None,live=self.live)
            frozen._request=request
            for port in frozen.invocations: port._closed=True
            return request
        finally:
            for port in reversed(frozen.invocations): port._guard.release()

    @safe_boundary()
    def commit(self, frozen: FrozenBatch) -> s.CommitReceiptV1:
        request=self.collect(frozen)
        receipt=self._commit_request(request)
        if self._queue and self._queue[0] is frozen:
            self._queue.pop(0)
        return receipt

    @safe_boundary()
    def _commit_request(self, request: s.CommitRequestV1) -> s.CommitReceiptV1:
        with HashWork(historical_identities=self._history_identities) as work:
            result=self._commit_request_impl(request)
            if self.last_commit_work is not None:
                self.last_commit_work.update(sha_calls=work.calls,sha_bytes=work.bytes_hashed,
                    historical_rows_serialized=work.historical_serializations,
                    full_logical_hashes=work.logical_hashes)
            return result

    def _commit_request_impl(self, request: s.CommitRequestV1) -> s.CommitReceiptV1:
        """Internal exact-request retry port; never exposed to a producer."""
        self._ready()
        try:
            request=s.CommitRequestV1.model_validate(request.model_dump())
        except (ValidationError,Phase05Error):
            raise Phase05Error('idempotency_conflict') from None
        self.live.assert_safe(request)
        self._connection.rollback()
        committed=False
        commit_attempted=False
        try:
            failure_point(self.fail_at,'before_begin')
            self._connection.exec_driver_sql('BEGIN IMMEDIATE')
            validate_schedule(request.batch.ordering_schedule,self.run,self.principals,self.live)
            existing=self.store.get('commit_requests',request.commit_request_id)
            if existing is not None:
                if existing!=request: raise Phase05Error('idempotency_conflict')
                row=self._connection.execute(select(TABLES['commit_receipts']).where(TABLES['commit_receipts'].c.commit_request_id==request.commit_request_id)).mappings().one_or_none()
                if row is None: raise Phase05Error('repository_invalid')
                receipt=self.store.decode('commit_receipts',row)
                transition=self.store.get('repository_transitions',self.run.run_id,receipt.repository_transition_ordinal)
                if transition is None or self._membership.get(receipt.repository_transition_ordinal)!=transition.transition_sha256:
                    raise Phase05Error('repository_invalid')
                if receipt.repository_terminal_after!=transition.repository_terminal_after:
                    raise Phase05Error('receipt_terminal_mismatch')
                if s.project(s.CommitReceiptTerminalProjectionV1,receipt)!=transition.transition.delta.receipt:
                    raise Phase05Error('repository_invalid')
                self._connection.rollback()
                self.last_commit_work={'kind':'retry'}
                return receipt
            if self.store.get('ordering_schedules',request.batch.ordering_schedule.schedule_id) is not None:
                raise Phase05Error('idempotency_conflict')
            if not self._queue or self._queue[0]._request!=request:
                raise Phase05Error('commit_order_invalid')
            current=Checkpoint(self.store.get('engine_state',self.run.run_id),self.store.get('sequence_head',self.run.run_id),self.store.get('schema_meta',self.run.run_id))
            if current!=self.checkpoint or self.store.get('simulation_runs',self.run.run_id)!=self.run:
                raise Phase05Error('repository_invalid')
            self.store.write_steps=0
            view=SourceView(self.run,self.principals,self.store,records=self._verified_sources)
            delta,transition,receipt,after=build_commit(request,current,self.run,self.principals,view,self._event,live=self.live)
            records=list(commit_records(delta,transition))
            # Source rows may precede underlying rows inside this single transaction.
            for table,record in records:
                if table=='immutable_sources': self.store.insert(table,record)
            for table,record in records:
                if table!='immutable_sources': self.store.insert(table,record)
            self.store.insert('repository_transitions',transition)
            self.store.update_control('engine_state',after.state)
            self.store.update_control('sequence_head',after.head)
            failure_point(self.fail_at,'after_writes')
            self.last_commit_work={'kind':'commit','transition_bytes':len(canonical_json(transition.transition)),'new_rows':len(records)+1,'control_rows':3}
            failure_point(self.fail_at,'before_commit')
            commit_attempted=True
            self._connection.commit()
            committed=True
            failure_point(self.fail_at,'after_commit')
            self.checkpoint=after
            self._membership[transition.transition.transition_ordinal]=transition.transition_sha256
            self._verified_sources.update(view.pending)
            for entry in delta.outbox_entries:
                event=entry.bundle.event
                self._verified_events[event.event_id]=event
                self._events_by_sequence[event.sequence]=event
            self._remember_history(records)
            return receipt
        except BaseException:
            if commit_attempted:
                self._unusable=True
            if not committed:
                self._connection.rollback()
            raise

    def materialize(self):
        self._ready()
        from bitcoin_village.persistence.outbox import materialize
        return materialize(self.paths,self.store)
