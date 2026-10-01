"""Recursive exact-type contracts. Object traversal is lexical, lists retain supplied order."""
from fractions import Fraction
import re
from .rejection import Paper01Rejection

OBS = ('H_std', 'CIOH_only', 'ORACLE_OWN_OUTPUT')
REASONS = {'undefined_denominator', 'not_computed', 'not_applicable'}


def reject(stage, code, path, message):
    raise Paper01Rejection(stage, code, path, message)


def scalar(value, kind, path, stage='case_contract'):
    if type(value) is not kind or (kind is str and not value):
        reject(stage, 'EXACT_TYPE', path, f'{path}: expected {kind.__name__}')


def obj(value, keys, path, stage='case_contract', optional=()):
    if type(value) is not dict or any(type(k) is not str or not k for k in value):
        reject(stage, 'OBJECT', path, f'{path}: expected object')
    if keys is not None:
        missing = set(keys)-set(value)
        if missing:
            reject(stage, 'REQUIRED_KEYS', path, f'{path}: missing required keys {sorted(missing)}')
        if set(value)-set(keys)-set(optional):
            reject(stage, 'UNKNOWN_KEYS', path, f'{path}: unknown fields {sorted(set(value)-set(keys)-set(optional))}')


def sequence(value, path, stage='case_contract', nonempty=False):
    if type(value) is not list or (nonempty and not value):
        reject(stage, 'ARRAY', path, f'{path}: expected '+('nonempty ' if nonempty else '')+'array')


def strings(value, path, stage='case_contract', nonempty=False, unique=True):
    sequence(value, path, stage, nonempty)
    for i, child in enumerate(value): scalar(child, str, f'{path}/{i}', stage)
    if unique and len(set(value)) != len(value):
        reject(stage, 'UNIQUE_ARRAY', path, 'duplicate array members')


def integer(value, path, stage='case_contract', minimum=0):
    if type(value) is not int:
        reject(stage, 'EXACT_TYPE', path, f'{path}: expected int; scheduled first-appearance slot integers reject bool')
    if value < minimum: reject(stage, 'INTEGER_RANGE', path, 'integer below minimum')


def rational(value, path):
    if value is None: return
    if type(value) is not str or re.fullmatch(r'-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?', value) is None:
        reject('case_contract', 'RATIONAL', path, 'expected exact rational string or null')
    # Equivalent unreduced exact rationals are well-formed comparison targets.
    Fraction(value)


def partition(value, path):
    sequence(value, path, nonempty=True)
    flat = []
    for i, group in enumerate(value):
        strings(group, f'{path}/{i}', nonempty=True); flat.extend(group)
    if len(flat) != len(set(flat)): reject('case_contract', 'PARTITION_DISJOINT', path, 'partition groups must be disjoint')


def slot(value, path, stage='cohort_structure', unreachable=False):
    if type(value) is dict and 'scheduled' in value and unreachable:
        obj(value, {'scheduled','slot'}, path, stage)
        if value != {'scheduled':False,'slot':'precommitted_unreachable'} or type(value['scheduled']) is not bool:
            reject(stage, 'UNREACHABLE_SLOT', path, 'invalid unreachable enrollment')
        return
    obj(value, {'block_height','in_block_position','transaction','vout'}, path, stage)
    for k in sorted(value):
        if k == 'transaction': scalar(value[k], str, path+'/'+k, stage)
        else: integer(value[k], path+'/'+k, stage)


def actors(value, path, stage='cohort_structure', empty=False):
    obj(value, None, path, stage)
    if not value and not empty: reject(stage, 'ACTOR_COHORT_EMPTY', path, 'empty/invalid actor cohort')
    flat=[]
    for owner in sorted(value):
        scalar(owner, str, path, stage); strings(value[owner], path+'/'+owner, stage, nonempty=True)
        flat.extend(value[owner])
    if len(flat)!=len(set(flat)): reject(stage,'COHORT_DISJOINT',path,'duplicate cohort address')


def public_shapes(blocks):
    stage='public_history'; sequence(blocks, '/blocks', stage, True); previous=-1
    for bi, block in enumerate(blocks):
        path=f'/blocks/{bi}'; obj(block, {'height','transactions'},path,stage,{'id'})
        if 'id' in block: scalar(block['id'],str,path+'/id',stage)
        integer(block['height'],path+'/height',stage)
        if block['height'] <= previous: reject(stage,'BLOCKS_ASCENDING',path+'/height','supplied blocks must be strictly ascending')
        previous=block['height']; sequence(block['transactions'],path+'/transactions',stage,True)
        for ti, tx in enumerate(block['transactions']):
            p=f'{path}/transactions/{ti}'; obj(tx,{'id','coinbase','inputs','outputs'},p,stage,{'expectation'})
            scalar(tx['id'],str,p+'/id',stage); scalar(tx['coinbase'],bool,p+'/coinbase',stage)
            sequence(tx['inputs'],p+'/inputs',stage); sequence(tx['outputs'],p+'/outputs',stage,True)
            for ii, inp in enumerate(tx['inputs']):
                q=f'{p}/inputs/{ii}'; obj(inp,{'transaction','vout'},q,stage); scalar(inp['transaction'],str,q+'/transaction',stage); integer(inp['vout'],q+'/vout',stage)
            for oi, out in enumerate(tx['outputs']):
                q=f'{p}/outputs/{oi}'; obj(out,{'vout','address','script_id','script_type','value_sats'},q,stage)
                for k in ('address','script_id','script_type'): scalar(out[k],str,q+'/'+k,stage)
                integer(out['vout'],q+'/vout',stage); integer(out['value_sats'],q+'/value_sats',stage,1)


def truth_shapes(truth):
    stage='truth_ownership'; obj(truth,{'owner_classes','addresses','outputs','transactions'},'/truth',stage)
    for k in sorted(truth): obj(truth[k],None,'/truth/'+k,stage)
    for owner in sorted(truth['owner_classes']): scalar(truth['owner_classes'][owner],str,'/truth/owner_classes/'+owner,stage)
    for a in sorted(truth['addresses']):
        p='/truth/addresses/'+a; v=truth['addresses'][a]; obj(v,{'owner','purpose'},p,stage,{'precommitted'})
        scalar(v['owner'],str,p+'/owner',stage); strings(v['purpose'],p+'/purpose',stage,True)
        if 'precommitted' in v: scalar(v['precommitted'],bool,p+'/precommitted',stage)
    for a in sorted(truth['outputs']):
        p='/truth/outputs/'+a; v=truth['outputs'][a]; obj(v,{'owner','purpose'},p,stage)
        for k in sorted(v): scalar(v[k],str,p+'/'+k,stage)
    for a in sorted(truth['transactions']):
        p='/truth/transactions/'+a; v=truth['transactions'][a]; obj(v,{'payer'},p,stage)
        if v['payer'] is not None: scalar(v['payer'],str,p+'/payer',stage)


def cohort_shapes(cohort):
    stage='cohort_structure'; p='/cohort'
    obj(cohort,{'kind','actors','baseline_after_transaction','enrollment_slots','conceptual_future_addresses'},p,stage,{'exclusions','alternate_cohorts','enrollment_manifest'})
    scalar(cohort['kind'],str,p+'/kind',stage); scalar(cohort['baseline_after_transaction'],str,p+'/baseline_after_transaction',stage)
    actors(cohort['actors'],p+'/actors'); strings(cohort['conceptual_future_addresses'],p+'/conceptual_future_addresses',stage)
    if 'exclusions' in cohort: scalar(cohort['exclusions'],str,p+'/exclusions',stage)
    obj(cohort.get('alternate_cohorts',{}),None,p+'/alternate_cohorts',stage)
    for label in sorted(cohort.get('alternate_cohorts',{})): actors(cohort['alternate_cohorts'][label],p+'/alternate_cohorts/'+label)
    obj(cohort['enrollment_slots'],None,p+'/enrollment_slots',stage)
    for a in sorted(cohort['enrollment_slots']): slot(cohort['enrollment_slots'][a],p+'/enrollment_slots/'+a,unreachable=cohort['kind']=='arbitrary_set_arithmetic')
    if cohort['kind']=='arbitrary_set_arithmetic' and 'enrollment_manifest' in cohort:
        reject(stage,'ARITHMETIC_MANIFEST',p+'/enrollment_manifest','arbitrary-set cohort cannot declare protocol certification evidence')


def manifest_shapes(m):
    stage='protocol_enrollment'; p='/cohort/enrollment_manifest'
    obj(m,{'bootstrap','receipts','t_E','T'},p,stage); actors(m['bootstrap'],p+'/bootstrap',stage,True)
    sequence(m['receipts'],p+'/receipts',stage)
    for i, r in enumerate(m['receipts']):
        q=f'{p}/receipts/{i}'; obj(r,{'actor','address','scheduled_slot','source_outpoint','committed','unconditional'},q,stage)
        for k in ('actor','address'): scalar(r[k],str,q+'/'+k,stage)
        for k in ('committed','unconditional'): scalar(r[k],bool,q+'/'+k,stage)
        slot(r['scheduled_slot'],q+'/scheduled_slot',stage)
        obj(r['source_outpoint'],{'transaction','vout'},q+'/source_outpoint',stage)
        scalar(r['source_outpoint']['transaction'],str,q+'/source_outpoint/transaction',stage); integer(r['source_outpoint']['vout'],q+'/source_outpoint/vout',stage)
    for k in ('t_E','T'):
        obj(m[k],{'after_transaction','height'},p+'/'+k,stage); scalar(m[k]['after_transaction'],str,p+'/'+k+'/after_transaction',stage); integer(m[k]['height'],p+'/'+k+'/height',stage)

# Report grammar: all permitted diagnostics have typed keys, recursively; unknown keys reject.
COUNTS=set('cohort_addresses total_pairs true_pairs cross_owner_pairs TP FP predicted_pairs cross_owner_false_links global_cohort_component_count k0 kT headroom addresses pairs ordinary_transactions applicable_transactions change_prediction_count eligible_pair_count linked_count observer_baseline_linked_count newly_linked_since_observer_baseline eligible_pairs newly_linked_eligible_pairs'.split())
RATIOS=set('pair_recall precision recall F1 FDR cross_owner_false_link_rate link_coverage non_singleton_address_fraction largest_cluster_owner_purity component_merge_fraction one_join_component_resolution R_run R_micro B3 component_merge_run_mean applicability_coverage change_prediction_coverage incremental_R_run incremental_R_micro coverage actor_weight'.split())
MAP_COUNTS={'baseline_linked_by_actor','final_linked_by_actor','newly_linked_since_own_baseline_by_actor','eligible_pairs_by_actor','newly_linked_eligible_pairs_by_actor','linked_H_std_eligible_pairs_by_actor','observer_baseline_linked_H_std_eligible_pairs_by_actor','newly_linked_H_std_eligible_pairs_since_observer_baseline_by_actor'}
MAP_RATIOS={'pair_recovery_by_actor','one_pair_resolution_by_actor','equal_actor_weights','recovery_by_actor','incremental_recovery_by_actor'}
STRING_ARRAYS={'final_observed_universe','conceptual_singletons','eligible_actors','universe','change_namespace','invoice_namespace','receipt_completed_before_t0','precommitted_future_receipts_at_t0','verified_payer_owned_outpoints'}
TEXT_KEYS={'definition','opportunity_status','level'}


def nulls(value,path):
    reasons=value.get('null_reasons',{})
    obj(reasons,None,path+'/null_reasons')
    for k in sorted(reasons):
        if type(reasons[k]) is not str or reasons[k] not in REASONS or k not in value or value[k] is not None:
            reject('case_contract','NULL_REASON',path+'/null_reasons/'+k,'invalid null_reason')
    for k in sorted(value):
        if value[k] is None and k!='null_reasons' and (type(reasons.get(k)) is not str or reasons.get(k) not in REASONS):
            reject('case_contract','NULL_REASON',path+'/'+k,'missing or invalid null_reason')


def actor_map(value,owners,path,mode):
    obj(value,set(owners),path,optional={'null_reasons'})
    for a in sorted(owners):
        if mode=='count': integer(value[a],path+'/'+a)
        elif mode=='ratio': rational(value[a],path+'/'+a)
        elif mode=='components':
            obj(value[a],{'k0','kT','headroom','component_merge_fraction','one_join_component_resolution'},path+'/'+a,optional={'null_reasons'})
            report_tree(value[a],owners,path+'/'+a)
        elif mode=='pairs':
            sequence(value[a],path+'/'+a)
            for i,pair in enumerate(value[a]):
                strings(pair,f'{path}/{a}/{i}',nonempty=True)
                if len(pair)!=2: reject('case_contract','PAIR_SHAPE',path+'/'+a,'pair must have two strings')
    nulls(value,path)


def report_tree(v,owners,path,key=''):
    if key=='B3' or (key in OBS and ('/full_history_B3/' in path or '/baseline_full_history_B3/' in path)):
        if v is None:return
        obj(v,{'precision','recall','F1'},path,optional={'null_reasons'})
        for k in ('precision','recall','F1'):rational(v[k],path+'/'+k)
        nulls(v,path);return
    if key in OBS and '/eligible_pair_sets/' in path:
        actor_map(v,owners,path,'pairs');return
    if key=='deduplicated_own_output_edges' or (key in OBS and '/suppressed_identity_edges/' in path):
        sequence(v,path)
        for i,edge in enumerate(v):
            strings(edge,f'{path}/{i}',unique=False)
            if len(edge)!=3:reject('case_contract','EDGE_TRIPLE',path,'edge must be a triple')
        return
    if key in {'public_partitions','evaluator_completion'} or (key in OBS and ('/final_partitions' in path or '/final_evaluator_completion' in path)):
        partition(v,path);return
    if key in MAP_COUNTS: actor_map(v,owners,path,'count');return
    if key in MAP_RATIOS: actor_map(v,owners,path,'ratio');return
    if key=='actor_components': actor_map(v,owners,path,'components');return
    if key in STRING_ARRAYS:
        strings(v,path)
        if key=='eligible_actors' and not set(v)<=set(owners): reject('case_contract','ELIGIBLE_ACTOR',path,'unknown eligible actor')
        return
    if key=='addresses' and type(v) is list: strings(v,path);return
    if key in COUNTS:
        if v is not None: integer(v,path)
        return
    if key in RATIOS and key!='B3': rational(v,path);return
    if key in TEXT_KEYS: scalar(v,str,path);return
    if key in {'enrollment_cutoff','t_E','T'}:
        obj(v,{'after_transaction','height'},path); scalar(v['after_transaction'],str,path+'/after_transaction');integer(v['height'],path+'/height');return
    if key=='measurement_end_height':integer(v,path);return
    if key in {'bootstrap','receipts','cohort'}:actors(v,path,'case_contract',True);return
    if key=='null_reasons':return
    if key in {'true','false'}:
        sequence(v,path)
        for i,pair in enumerate(v):
            strings(pair,f'{path}/{i}',nonempty=True)
            if len(pair)!=2:reject('case_contract','PAIR_SHAPE',path,'pair must have two strings')
        return
    required = None; optional = {'null_reasons'}
    if key in {'baseline_partitions'} or key.endswith('_partitions') or key=='final_evaluator_completion':required=set(OBS)
    elif key in {'baseline_metrics','metrics','full_history_B3','baseline_full_history_B3'}:required=set(OBS)
    elif key in OBS and any('/'+k+'/' in path for k in ('baseline_partitions',)) or key in OBS and path.split('/')[-2].endswith('_partitions'):
        required={'public_partitions','evaluator_completion','conceptual_singletons','final_observed_universe'}
    elif key in OBS and any('/'+k+'/' in path for k in ('baseline_metrics','metrics')):
        from .conformance import METRIC_KEYS
        required=set(METRIC_KEYS); optional|={'equal_actor_weights','component_merge_run_mean'}
    elif key in {'bootstrap_only','receipt_only'} and '/cohort_subsets_all_observers/' in path:
        required={'addresses','total_pairs','true_pairs','TP','FP','eligible_pairs_by_actor','newly_linked_eligible_pairs_by_actor','R_run','R_micro'}
    elif key=='cohort_membership':
        required={'bootstrap','receipts','change_namespace','invoice_namespace','enrollment_cutoff','measurement_end_height','receipt_completed_before_t0','precommitted_future_receipts_at_t0'}; optional|={'t_E','T'}
    elif key=='eligible_pair_sets':required=set(OBS)
    elif key=='closure_pairs':required=set();optional|=set(OBS)
    elif key in OBS and '/closure_pairs/' in path:required={'true','false'}
    elif key=='H_std_common_cohort_comparison':required={'definition','CIOH_only','ORACLE_OWN_OUTPUT'}
    elif key in OBS and '/H_std_common_cohort_comparison/' in path:required={'eligible_pairs_by_actor','baseline_linked_by_actor','final_linked_by_actor','newly_linked_since_own_baseline_by_actor','R_run','R_micro','incremental_R_run','incremental_R_micro'}
    elif key=='full_history_pair_counts':required=set();optional|=set(OBS)|{'all_observers','universe','total_pairs','true_pairs','cross_owner_pairs'}
    elif key=='observer_diagnostics':required=set(OBS)
    elif key=='suppressed_identity_edges':required={'ORACLE_OWN_OUTPUT'}
    elif key=='cohort_subsets':required={'bootstrap_only','receipt_only'}
    elif key in {'bootstrap_only','receipt_only'} and '/cohort_subsets/' in path:required=set(OBS)
    elif key in OBS and '/cohort_subsets/' in path:required={'addresses','total_pairs','true_pairs','TP','FP','eligible_pairs_by_actor','newly_linked_eligible_pairs_by_actor','R_run','R_micro'}
    elif key=='validation':required={'level'}
    elif key=='operational_completion':required={'C_run'}
    elif key in OBS and '/observer_diagnostics/' in path:required={'ordinary_transactions','applicable_transactions','applicability_coverage','change_prediction_count','change_prediction_coverage'}
    if key=='C_run':
        if v is not None:rational(v,path)
        return
    if required is None:
        # Typed supplemental comparison objects are partial targets, never arbitrary JSON.
        allowed=COUNTS|RATIOS|MAP_COUNTS|MAP_RATIOS|STRING_ARRAYS|TEXT_KEYS|set(OBS)|{'actor_components','cohort','metrics','all_observers_metrics','all_observers','true','false','bootstrap_only','receipt_only','C_run'}
        required=set();optional|=allowed
    obj(v,required,path,optional=optional); nulls(v,path)
    for k in sorted(v):
        if k=='null_reasons':continue
        report_tree(v[k],owners,path+'/'+k,k)


def annotation(v,outputs,path):
    obj(v,{'output_count','distinct_address_script_count','predicates','freshness','strictly_preceding_output_evidence','output_freshness',*OBS},path)
    for k in ('output_count','distinct_address_script_count'):integer(v[k],path+'/'+k)
    obj(v['predicates'],{'exactly_two_outputs','exactly_two_distinct_address_scripts','both_scripts_P2WPKH'},path+'/predicates')
    for k in sorted(v['predicates']):scalar(v['predicates'][k],bool,path+'/predicates/'+k)
    # Shapes here; addresses cross-checked only after public-history validation.
    for k in ('freshness','strictly_preceding_output_evidence'):
        obj(v[k],None,path+'/'+k)
        for a in sorted(v[k]):
            if k=='freshness':
                if type(v[k][a]) is not str or v[k][a] not in {'fresh','seen'}:reject('case_contract','FRESHNESS_STATUS',path+'/'+k+'/'+a,'invalid freshness status')
            else:strings(v[k][a],path+'/'+k+'/'+a,nonempty=True)
    if type(outputs) is list and all(type(o) is dict and type(o.get('address')) is str for o in outputs):
        addresses={o['address'] for o in outputs}
        obj(v['freshness'],addresses,path+'/transaction freshness')
        seen={a for a in addresses if v['freshness'][a]=='seen'}
        obj(v['strictly_preceding_output_evidence'],seen,path+'/preceding-output evidence')
        if type(v['output_freshness']) is not list or len(v['output_freshness'])!=len(outputs):
            reject('case_contract','OUTPUT_FRESHNESS_LENGTH',path+'/output_freshness','incomplete per-output freshness annotations')
    sequence(v['output_freshness'],path+'/output_freshness')
    for i,item in enumerate(v['output_freshness']):
        q=f'{path}/output_freshness/{i}';obj(item,{'vout','address','status','prior_outputs'},q)
        integer(item['vout'],q+'/vout');scalar(item['address'],str,q+'/address');strings(item['prior_outputs'],q+'/prior_outputs')
        if type(item['status']) is not str or item['status'] not in {'fresh','seen'}:reject('case_contract','FRESHNESS_STATUS',q+'/status','invalid freshness status')
    for name in OBS:
        q=path+'/'+name;item=v[name];keys={'applicable','predicted_change','union_edges','abstention_reason' if name=='H_std' else 'change_rule'}
        if name=='ORACLE_OWN_OUTPUT':keys.add('verified_payer_owned_outpoints')
        obj(item,keys,q);scalar(item['applicable'],bool,q+'/applicable')
        for k in ('predicted_change','abstention_reason','change_rule'):
            if k in item and item[k] is not None:scalar(item[k],str,q+'/'+k)
        sequence(item['union_edges'],q+'/union_edges')
        for i,edge in enumerate(item['union_edges']):
            strings(edge,f'{q}/union_edges/{i}',unique=False)
            if len(edge)!=3:reject('case_contract','EDGE_TRIPLE',q+'/union_edges','edge must be a triple')
        if name=='ORACLE_OWN_OUTPUT':strings(item['verified_payer_owned_outpoints'],q+'/verified_payer_owned_outpoints')


def case_shapes(case):
    obj(case,{'schema_version','case_id','status','provenance','blocks','truth','cohort','reporting','expectations','derivation','discriminates'},'/case')
    for k in ('schema_version','case_id','status','provenance','derivation'):scalar(case[k],str,'/'+k)
    strings(case['discriminates'],'/discriminates',nonempty=True,unique=False)
    # Guard traversal without claiming later-stage container validation prematurely.
    if type(case['blocks']) is list:
        for bi,b in enumerate(case['blocks']):
            if type(b) is dict and type(b.get('transactions')) is list:
                for ti,t in enumerate(b['transactions']):
                    if type(t) is dict:
                        if 'expectation' not in t:reject('case_contract','REQUIRED_KEYS',f'/blocks/{bi}/transactions/{ti}/expectation','missing required keys expectation')
                        annotation(t['expectation'],t.get('outputs'),f'/blocks/{bi}/transactions/{ti}/expectation')
    mandatory={'baseline_partitions','final_partitions','baseline_metrics','metrics','final_observed_universe','full_history_B3'}
    allowed={'final_evaluator_completion','baseline_full_history_B3','eligible_pair_sets','H_std_common_cohort_comparison','closure_pairs','suppressed_identity_edges','deduplicated_own_output_edges','observer_diagnostics','operational_completion','validation','full_history_pair_counts','alternate_cohorts','cohort_membership','cohort_subsets','cohort_subsets_all_observers'}
    reporting=case['reporting'] if type(case['reporting']) is dict else {}
    named=reporting.get('named_checkpoints',{})
    if type(named) is dict:allowed.update(named)
    # Named views absent from declarations remain a reporting-stage consistency defect.
    if type(case['expectations']) is dict:allowed.update(k for k in case['expectations'] if k.endswith('_partitions'))
    obj(case['expectations'],mandatory,'/expectations',optional=allowed)
    # Check mandatory report shapes in the case stage, before any public-history work.
    if reporting.get('b3') is True and 'baseline_full_history_B3' not in case['expectations']:
        reject('case_contract','REQUIRED_KEYS','/expectations','missing required keys baseline_full_history_B3')
    if type(case['cohort']) is dict and case['cohort'].get('kind')=='protocol_enrollment':
        e=case['expectations']
        if 'cohort_membership' not in e:reject('case_contract','REQUIRED_KEYS','/expectations','missing required keys cohort_membership')
        shared=e.get('cohort_subsets_all_observers',{})
        separate=e.get('cohort_subsets',{})
        if type(shared) is dict and type(separate) is dict:
            for label in ('bootstrap_only','receipt_only'):
                if label not in shared and label not in separate:reject('case_contract','REQUIRED_KEYS','/expectations','missing required keys '+label)
    # Actors are a later-stage structure: malformed actor maps still have controlled rejection.
    owners=case['cohort'].get('actors',{}) if type(case['cohort']) is dict else {}
    if type(owners) is not dict:owners={}
    for k in sorted(case['expectations']):
        v=case['expectations'][k]
        if k=='alternate_cohorts':
            obj(v,None,'/expectations/'+k)
            for label in sorted(v):
                alternates=case['cohort'].get('alternate_cohorts',{}) if type(case['cohort']) is dict else {}
                alternate=alternates.get(label,{}) if type(alternates) is dict else {}
                if type(alternate) is not dict:alternate={}
                report_tree(v[label],alternate,'/expectations/'+k+'/'+label)
        elif k in {'cohort_subsets_all_observers','cohort_subsets'}:
            obj(v,None,'/expectations/'+k)
            for label in sorted(v):
                manifest=case['cohort'].get('enrollment_manifest',{}) if type(case['cohort']) is dict else {}
                if type(manifest) is not dict:manifest={}
                members=manifest.get('bootstrap',{}) if label=='bootstrap_only' else {}
                if type(members) is not dict:members={}
                if label=='receipt_only':
                    receipts=manifest.get('receipts',[])
                    for r in receipts if type(receipts) is list else []:
                        if type(r) is dict and type(r.get('actor')) is str:members[r['actor']]=[]
                report_tree(v[label],members,'/expectations/'+k+'/'+label)
        else:report_tree(v,owners,'/expectations/'+k,k)
