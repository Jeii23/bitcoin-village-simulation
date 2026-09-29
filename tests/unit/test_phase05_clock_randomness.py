"""Public synthetic vectors only; constants come from the independently reviewed plan."""

import hashlib
import hmac
import json
import os
import pickle
import struct

import pytest
from pydantic import ValidationError

from bitcoin_village.domain import event_schemas as s
from bitcoin_village.engine import randomness as r
from bitcoin_village.persistence.canonical import Phase05Error, content_hash

COMMITMENT = 'sha256:826e6dc5bffa296ad7b32b4f403c157345f8f9520dc9d8f92b41df1f8c0bec5c'
VECTORS = (
    ('2cff54b8a6fbfd9b155288138aadce9b581cead91934a715ec32ac2a69376ff1', '7642e64406d2770f9d9c397f2de70163906b41df28fac0e05edbefd82a5edab1', 'b5108564e70317429011792f4d20bd4e8811c3256b3ec1080251f9f8e0e92c6f', '12adda8bb64afb7d16ee1151c6e23d44c1071617ed62ccbdef2283915002bdb2', '4a72415cdeebe45a9d633f59bfba31c3a3dad9db86a7a1c14042e50978d1a8fb', '4577eb325b73b6d63f3e73d3efac1712a7d1dc9ddc79cd55da53e6e17f750003', '02ae2e04b78db0a48ce4aa25f178b80680fba332c261ecb468906f90938601d0'),
    ('2cff54b8a6fbfd9b155288138aadce9b581cead91934a715ec32ac2a69376ff1', '7642e64406d2770f9d9c397f2de70163906b41df28fac0e05edbefd82a5edab1', '048c9c932273715b81ffb72171196251d6645d3334f348a599ccc551f1e986c2', 'a3b5c741f535946fbbdf66ba102a04fac55d51c66f6c4e68c60d59bac4acb725', '4a72415cdeebe45a9d633f59bfba31c3a3dad9db86a7a1c14042e50978d1a8fb', '04aae5a31be24bbe9717766b8021db5c17b9f6a2a66ac286eaae3b211938155c', 'a6ced67c975e4b3510ae1dce5232d5fb7e6f16e09637e18b9f78254ac7ed040a'),
    ('c8a6212c64c894b528eec7e3c50f14436f589c88ed3e4923eee37eebdde0329f', '8c992726467f139572891e8cde6c62043050348c562274935f367ec4278d609a', 'b5108564e70317429011792f4d20bd4e8811c3256b3ec1080251f9f8e0e92c6f', '0b8c9b97cb24ea77c0bd2ac533dfc61f0902d55bf0ea04620de5d7540e07d1a5', 'b30e71204275b8dd77d9992668ef5e3021c009b72619d51891671238484115cb', 'd6a7297f6763023ac0920d94f9ee35a0ba50d2d758460b8a8f1d31bc069f589f', 'ca5f4d3d7b4e899e1d14c18e645f4356f2e839bc27837e8acafca3d83074486a'),
)


def vector_inputs(block=0, condition=0, *, epoch=0, commitment=COMMITMENT):
    matched = s.make(s.MatchedScenarioInputV1, block_ordinal=block, scenario=s.make(s.Phase05ExogenousScenarioV1, epoch_time_us=epoch, clock_policy_id='phase05-simulation-clock-v1', phase_id='phase05_fixture', phase_ordinal=5, actor_ordinals=tuple(range(15))))
    exo = s.make(s.ExogenousRandomnessContextV1, matched_scenario_id=r.matched_scenario_id(matched), master_seed_commitment=commitment, randomness_policy_id=r.POLICY)
    treatment = s.make(s.TreatmentIdentityInputV1, treatment_schema_id='phase05-synthetic-treatment-v1', condition_ordinal=condition)
    tx = s.make(s.TreatmentRandomnessContextV1, exogenous_randomness_context_id=r.exogenous_context_id(exo), treatment_id=r.treatment_id(treatment))
    config = s.make(s.Phase05ConfigurationInputV1, base_configuration_sha256='sha256:'+'11'*32, treatment=treatment)
    opaque = 'sha256:'+'11'*32
    inp = s.make(s.SimulationRunInputV1, scenario_schema_id='phase05-deterministic-fixture-v1', scenario_sha256='sha256:'+('22' if condition else '11')*32, configuration_sha256=content_hash(config), source_tree_sha256=opaque, dependency_lock_sha256=opaque, phase3_prehistory_source_id='prehistory_sha256:'+'33'*32, phase3_prehistory_source_sha256=opaque, phase4_prehistory_source_id='prehistory_sha256:'+'44'*32, phase4_prehistory_source_sha256=opaque, final_block_height=102, behavioral_measurement_start_height=103, epoch_time_us=epoch, clock_policy_id='phase05-simulation-clock-v1', randomness_policy_id=r.POLICY, matched_scenario_id=r.matched_scenario_id(matched), exogenous_randomness_context_id=r.exogenous_context_id(exo), treatment_id=r.treatment_id(treatment), canonicalization_policy_id='canonical_json_nfc_ascii_sorted_v1', event_registry_sha256=opaque, projection_registry_sha256=opaque, command_registry_sha256=opaque, run_creation_migration_manifest_sha256=opaque, run_creation_schema_revision='p05_0002_append_only_guards', master_seed_commitment=commitment)
    return matched, exo, treatment, tx, inp


def material(inputs, seed=None):
    matched, exo, treatment, tx, inp = inputs
    # Public synthetic vector seed; never used by the live simulation fixture.
    seed = bytearray(range(32)) if seed is None else seed
    return r.Randomness(seed, execution_id=r.run_id(inp), matched=matched, exogenous=exo, treatment=treatment, treatment_context=tx)


def exogenous_coordinates(kind='actor', ordinal=0, **overrides):
    fields=dict(simulation_time_us=0, day=0, phase_ordinal=5, round=0, tick=0, schedule_slot=0, entity_kind=kind, entity_ordinal=ordinal, draw_index=0)
    fields.update(overrides)
    return s.make(s.ExogenousRandomCoordinatesV1, **fields)


def treatment_coordinates(index=0):
    return s.make(s.TreatmentRandomCoordinatesV1, simulation_time_us=0, day=0, phase_ordinal=5, round=0, tick=0, entity_id='principal_hmac256:'+'11'*32, decision_id='command_sha256:'+'22'*32, draw_index=index)


@pytest.mark.parametrize('position,block,condition', [(0,0,0),(1,0,1),(2,1,0)])
def test_reviewed_known_answers(position, block, condition):
    inputs = vector_inputs(block, condition)
    matched, exo, treatment, tx, inp = inputs
    with material(inputs) as live:
        actual = tuple(value.split(':')[-1] for value in (r.matched_scenario_id(matched), r.exogenous_context_id(exo), r.treatment_id(treatment), r.treatment_context_id(tx), live.exogenous(exogenous_coordinates()).output_hex, live.treatment(treatment_coordinates()).output_hex, r.run_id(inp)))
        assert actual == VECTORS[position]
    assert r.seed_commitment(bytearray(range(32))) == COMMITMENT


@pytest.mark.parametrize('position,block,condition', [(0,0,0),(1,0,1),(2,1,0)])
def test_independent_arithmetic_reproduces_constants(position, block, condition):
    # No production canonical/hash/HMAC/ID function computes this reference path.
    seed = bytes(range(32))  # Public synthetic known-answer input only.
    def canonical(value):
        return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')
    def identifier(domain, value):
        return hashlib.sha256(domain.encode('ascii')+b'\0'+canonical(value)).hexdigest()
    def lp(value):
        return struct.pack('>I',len(value))+value
    matched = dict(schema_version='matched-scenario-input-v1', block_ordinal=block, scenario=dict(schema_version='phase05-exogenous-scenario-v1', epoch_time_us=0, clock_policy_id='phase05-simulation-clock-v1', phase_id='phase05_fixture', phase_ordinal=5, actor_ordinals=list(range(15))))
    mid=identifier('bvs-phase05-matched-scenario-id-v1',matched)
    commitment='sha256:'+hashlib.sha256(b'bvs-phase05-master-seed-commitment-v1\0'+seed).hexdigest()
    assert commitment == COMMITMENT
    exo=dict(schema_version='exogenous-randomness-context-v1', matched_scenario_id='matched_scenario_sha256:'+mid, master_seed_commitment=commitment, randomness_policy_id='phase05-hmac-sha256-v2')
    eid=identifier('bvs-phase05-exogenous-context-id-v1',exo)
    treatment=dict(schema_version='treatment-identity-input-v1', treatment_schema_id='phase05-synthetic-treatment-v1', condition_ordinal=condition)
    tid=identifier('bvs-phase05-treatment-id-v1',treatment)
    tx=dict(schema_version='treatment-randomness-context-v1', exogenous_randomness_context_id='exogenous_context_sha256:'+eid, treatment_id='treatment_sha256:'+tid)
    txid=identifier('bvs-phase05-treatment-context-id-v1',tx)
    ek=hmac.new(seed,b'bvs-phase05-exogenous-randomness-key-v1\0'+bytes.fromhex(eid),hashlib.sha256).digest()
    tk=hmac.new(seed,b'bvs-phase05-treatment-randomness-key-v1\0'+bytes.fromhex(txid),hashlib.sha256).digest()
    clock=struct.pack('>QIHIQ',0,0,5,0,0)
    em=b'bvs-phase05-exogenous-random-draw-v1\0'+lp(b'phase05_principal_rank_v1')+clock+struct.pack('>I',0)+lp(b'actor')+struct.pack('>HI',0,0)
    tm=b'bvs-phase05-treatment-random-draw-v1\0'+lp(b'phase05_synthetic_occurrence_v1')+clock+lp(('principal_hmac256:'+'11'*32).encode())+lp(('command_sha256:'+'22'*32).encode())+struct.pack('>I',0)
    outputs=(hmac.new(ek,em,hashlib.sha256).hexdigest(),hmac.new(tk,tm,hashlib.sha256).hexdigest())
    inp=vector_inputs(block,condition)[-1].model_dump(mode='json')
    # Overwrite all derived inputs with independently computed values.
    inp.update(matched_scenario_id='matched_scenario_sha256:'+mid, exogenous_randomness_context_id='exogenous_context_sha256:'+eid, treatment_id='treatment_sha256:'+tid, master_seed_commitment=commitment, configuration_sha256='sha256:'+hashlib.sha256(canonical(dict(schema_version='phase05-configuration-input-v1',base_configuration_sha256='sha256:'+'11'*32,treatment=treatment))).hexdigest())
    rid=hashlib.sha256(b'bvs-phase05-run-id-v1\0'+hashlib.sha256(canonical(inp)).digest()).hexdigest()
    assert (mid,eid,tid,txid,*outputs,rid) == VECTORS[position]


def test_r1_r2_r3_r4_r5_r6_mathematical_contract():
    a,b,c = vector_inputs(),vector_inputs(0,1),vector_inputs(1,0)
    with material(a) as first, material(a) as again, material(b) as other, material(c) as block:
        for kind, ordinal in r.SEMANTIC_SLOTS:
            coordinates = exogenous_coordinates(kind,ordinal)
            assert first.exogenous(coordinates) == again.exogenous(coordinates) == other.exogenous(coordinates)
            assert first.exogenous(coordinates).randomness_context_id != block.exogenous(coordinates).randomness_context_id
            assert first.principal(kind,ordinal) != other.principal(kind,ordinal)
        assert first.treatment(treatment_coordinates()).output_hex != other.treatment(treatment_coordinates()).output_hex
        assert r.run_id(a[-1]) != r.run_id(b[-1])
        assert a[-1].configuration_sha256 != b[-1].configuration_sha256
        for field in ('source_tree_sha256','dependency_lock_sha256'):
            inp=s.SimulationRunInputV1.model_validate({**a[-1].model_dump(),field:'sha256:'+'55'*32})
            with material((*a[:-1],inp)) as provenance:
                assert r.run_id(inp) != r.run_id(a[-1])
                for kind,ordinal in r.SEMANTIC_SLOTS:
                    assert provenance.exogenous(exogenous_coordinates(kind,ordinal)) == first.exogenous(exogenous_coordinates(kind,ordinal))


@pytest.mark.parametrize('field,value', [('run_id','run_sha256:'+'11'*32),('entity_id','principal_hmac256:'+'11'*32),('decision_id','command_sha256:'+'22'*32),('principal_id','principal_hmac256:'+'11'*32),('schedule_id','schedule_sha256:'+'11'*32),('draw_index',1<<32),('entity_ordinal',15),('entity_ordinal',True),('entity_kind','government')])
def test_forbidden_coordinates(field,value):
    with pytest.raises((ValidationError,Phase05Error)):
        s.ExogenousRandomCoordinatesV1.model_validate({**exogenous_coordinates().model_dump(),field:value})


def test_bounded_integer_rejects_bias_and_records_attempts():
    with material(vector_inputs()) as live:
        original=live.treatment(treatment_coordinates())
        def draw(index):
            return s.DeterministicRandomDrawV1.model_validate({**original.model_dump(), 'coordinates':treatment_coordinates(index), 'output_hex':'f'*64 if index==0 else '0'*63+'5'})
        result,attempts=r.bounded_integer(draw,upper_bound=3,first_index=0,last_index=1)
        assert result==2 and len(attempts)==2 and attempts[0].output_hex=='f'*64
        with pytest.raises(Phase05Error,match='randomness_index_exhausted'):
            r.bounded_integer(draw,upper_bound=3,first_index=0,last_index=0)
        for invalid in [True,0,-1,1<<63]:
            with pytest.raises(Phase05Error):
                r.bounded_integer(draw,upper_bound=invalid,first_index=0,last_index=1)


def test_seed_key_lifetime_and_wallet_neutrality():
    seed=bytearray(range(32))  # Public synthetic known-answer input only.
    live=material(vector_inputs(),seed)
    buffers=(live._seed,live._identity_key,live._exogenous_key,live._treatment_key)
    assert not any(seed)
    try:
        principal=live.principal('actor',0)
        reference=live.wallet_container_ref(principal,0)
        assert reference==live.wallet_container_ref(principal,0)
        assert reference!=live.wallet_container_ref(principal,1)
        assert reference!=live.wallet_container_ref(live.principal('actor',1),0)
        assert reference.startswith('wallet_container_hmac256:') and len(reference.split(':')[1])==64
        for token in ['core','sparrow','manual','balance','utxo','address','transaction','time']:
            assert token not in reference
        with pytest.raises(Phase05Error): pickle.dumps(live)
        with pytest.raises(Phase05Error): live.assert_safe(bytes(range(32)).hex())
    finally:
        live.close()
    assert all(not any(buffer) for buffer in buffers)
    with pytest.raises(Phase05Error): live.principal('actor',0)


def test_anonymous_seed_input(tmp_path):
    fd=os.memfd_create('phase05-input',os.MFD_CLOEXEC)
    try:
        os.fchmod(fd,0o600)
        os.write(fd,bytes(range(32)))  # Public synthetic known-answer input only.
        os.lseek(fd,0,os.SEEK_SET)
        result=r.read_seed(fd)
        assert result==bytearray(range(32))
        result[:]=bytes(32)
    finally: os.close(fd)
    path=tmp_path/'named-input'
    path.write_bytes(bytes(range(32)))
    with path.open('rb') as stream:
        with pytest.raises(Phase05Error): r.read_seed(stream.fileno())


def test_r4_scenario_input_separation_and_r6_collision_tie_order():
    original=vector_inputs()
    changed=vector_inputs(epoch=1)
    with material(original) as a,material(changed) as b:
        assert a._exo_id!=b._exo_id
        assert a.exogenous(exogenous_coordinates()).output_hex!=b.exogenous(exogenous_coordinates(simulation_time_us=1)).output_hex
    orders=[]
    for condition in (0,1):
        with material(vector_inputs(condition=condition)) as live:
            rows=[]
            for principal in reversed(live.principals()):
                coordinate=exogenous_coordinates(principal.principal_kind,principal.principal_ordinal)
                actual=live.exogenous(coordinate)
                injected=s.DeterministicRandomDrawV1.model_validate({**actual.model_dump(),'output_hex':'0'*64})
                rank=s.make(s.SeededPrincipalRankV1,run_id=principal.run_id,schedule_id='schedule_sha256:'+'11'*32,
                    principal_id=principal.principal_id,draw=injected,rank_output_hex='0'*64)
                rows.append((rank,principal))
            orders.append(tuple((p.principal_kind,p.principal_ordinal) for rank,p in sorted(rows,key=lambda pair:r.principal_order(*pair))))
    assert orders[0]==orders[1]==r.SEMANTIC_SLOTS


def test_r6_principal_bijection_and_context_substitution_rejection():
    from test_phase05_repository import test_run
    run,live=test_run()
    try:
        principals=live.principals()
        r.verify_principal_mapping(run,principals,live)
        for invalid in (principals[:-1],(*principals[:-1],principals[0])):
            with pytest.raises(Phase05Error): r.verify_principal_mapping(run,invalid,live)
        actors=[p for p in principals if p.principal_kind=='actor']
        swapped={actors[0].principal_id:actors[1].principal_ordinal,actors[1].principal_id:actors[0].principal_ordinal}
        remapped=tuple(s.PrincipalV1.model_validate({**p.model_dump(),'principal_ordinal':swapped.get(p.principal_id,p.principal_ordinal)}) for p in principals)
        with pytest.raises(Phase05Error): r.verify_principal_mapping(run,remapped,live)
        with pytest.raises(Phase05Error): live.exogenous(exogenous_coordinates())
    finally: live.close()
    matched,exo,treatment,context,inp=vector_inputs()
    bad_exo=s.ExogenousRandomnessContextV1.model_validate({**exo.model_dump(),'matched_scenario_id':'matched_scenario_sha256:'+'55'*32})
    seed=bytearray(range(32))  # Public synthetic vector material.
    with pytest.raises(Phase05Error):
        r.Randomness(seed,execution_id=r.run_id(inp),matched=matched,exogenous=bad_exo,treatment=treatment,treatment_context=context)
    assert not any(seed)


@pytest.mark.parametrize('field,value',[
    ('randomness_class','treatment_specific'),('domain','phase05_synthetic_occurrence_v1'),
    ('randomness_context_id','treatment_context_sha256:'+'11'*32),('output_hex','A'*64),
])
def test_closed_draw_class_domain_prefix_and_output_encoding(field,value):
    with material(vector_inputs()) as live:
        draw=live.exogenous(exogenous_coordinates())
        with pytest.raises((Phase05Error,ValidationError)):
            s.DeterministicRandomDrawV1.model_validate({**draw.model_dump(),field:value})


def test_clock_day_boundaries_zero_duration_monotonic_ticks_and_overflow():
    from test_phase05_repository import test_run
    from bitcoin_village.engine.clock import initial_state,apply_event,clock_payload,DAY_US
    run,live=test_run()
    try:
        state=initial_state(run)
        payload=s.make(s.RunInitializedPayloadV1,run_input_sha256=run.run_input_sha256,epoch_time_us=state.epoch_time_us,
            final_block_height=102,behavioral_measurement_start_height=103,
            run_creation_schema_revision=run.run_input.run_creation_schema_revision,
            run_creation_migration_manifest_sha256=run.run_input.run_creation_migration_manifest_sha256,
            current_schema_revision=run.run_input.run_creation_schema_revision,
            current_schema_manifest_sha256=run.run_input.run_creation_migration_manifest_sha256,
            prehistory_source_ids=(run.run_input.phase3_prehistory_source_id,run.run_input.phase4_prehistory_source_id))
        state=apply_event(state,'phase05.run_initialized',payload,1)
        state=apply_event(state,'phase05.clock_advanced',clock_payload(state,delta_us=0,to_round=1,to_tick=1),2)
        assert state.day==0 and state.simulation_time_us==state.epoch_time_us
        with pytest.raises(Phase05Error):
            apply_event(state,'phase05.clock_advanced',clock_payload(state,delta_us=DAY_US,to_round=0,to_tick=0),3)
        with pytest.raises((Phase05Error,ValidationError)):
            clock_payload(state,delta_us=0,to_round=0,to_tick=2)
        state=apply_event(state,'phase05.clock_advanced',clock_payload(state,delta_us=DAY_US-1,to_round=0,to_tick=2),3)
        assert state.day==0
        state=apply_event(state,'phase05.clock_advanced',clock_payload(state,delta_us=1,to_round=0,to_tick=3),4)
        assert state.day==1 and state.simulation_time_us==state.epoch_time_us+DAY_US
        for invalid in (-1,True,1<<64,1.0):
            with pytest.raises((Phase05Error,ValidationError)):
                clock_payload(state,delta_us=invalid,to_round=0,to_tick=4)
        with pytest.raises(Phase05Error):
            apply_event(state,'phase05.clock_advanced',clock_payload(state,delta_us=0,to_round=0,to_tick=4),6)
    finally: live.close()


def test_seed_mismatch_and_rejection_index_boundaries():
    seed=bytearray(range(1,33))  # Public synthetic negative vector only.
    with pytest.raises(Phase05Error,match='experimental_context_invalid'):
        material(vector_inputs(),seed)
    assert not any(seed)
    with material(vector_inputs()) as live:
        def rejected(index):
            actual=live.treatment(treatment_coordinates(index))
            return s.DeterministicRandomDrawV1.model_validate({**actual.model_dump(),'output_hex':'f'*64})
        for first,last in ((True,1),(0,True),(-1,1),(2,1),(0,1<<32)):
            with pytest.raises(Phase05Error,match='randomness_index_exhausted'):
                r.bounded_integer(rejected,upper_bound=3,first_index=first,last_index=last)
        with pytest.raises(Phase05Error,match='randomness_index_exhausted'):
            r.bounded_integer(rejected,upper_bound=3,first_index=(1<<32)-1,last_index=(1<<32)-1)
        with pytest.raises(Phase05Error,match='randomness_coordinate_invalid'):
            r.bounded_integer(lambda _:rejected(0),upper_bound=3,first_index=1,last_index=1)
        with pytest.raises(Phase05Error): live.exogenous(treatment_coordinates())
        with pytest.raises(Phase05Error): live.treatment(exogenous_coordinates())
