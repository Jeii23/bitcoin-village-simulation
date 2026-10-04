from tests import support
"""O18 development-only regressions, fixed-seed mutations and contract checks."""
from copy import deepcopy
from itertools import combinations
from pathlib import Path
import ast
import hashlib
import json
import random
import sys
import tempfile
import unittest
from unittest.mock import patch

from paper01_static import acceptance, contracts, public, truth, evaluate, observers, metrics
from paper01_static.conformance import check_case, validate_case, remove_expectations, FIXTURES, report
from paper01_static.public import canonical_json, export_blocks
from paper01_static.rejection import Paper01Rejection, strict_loads, STAGES, MAX_INPUT_BYTES
from tests.test_instrument import load
from tests.test_o17 import oracle

ROOT=Path(__file__).resolve().parents[1]
from tests.support import TemporaryEvidenceCase

# Test-only construction-site instrumentation counts real module rejections,
# excluding direct synthetic exceptions authored by tests.
SEEN_REJECTIONS=set()
_ORIGINAL_REJECTION_INIT=Paper01Rejection.__init__
def _record_rejection(self,stage,code,location,message):
    if sys._getframe(1).f_globals.get('__name__','').startswith('paper01_static.'):
        SEEN_REJECTIONS.add((stage,code))
    _ORIGINAL_REJECTION_INIT(self,stage,code,location,message)
Paper01Rejection.__init__=_record_rejection


def rejection(fn):
    try:fn()
    except Paper01Rejection as e:return e
    raise AssertionError('invalid mutation accepted')


def paths(v, path=()):
    yield path,v
    if type(v) in (dict,list):
        for k,c in (sorted(v.items()) if type(v)is dict else enumerate(v)):
            yield from paths(c,path+(k,))


def replace(v, path, value):
    if not path:return value
    parent=v
    for k in path[:-1]:parent=parent[k]
    parent[path[-1]]=value
    return v


def dispatch(entry, value):
    acceptance.validate_entry_envelope(entry,value)
    if entry=='check_case':return check_case(value)
    if entry=='compute':return evaluate.compute(**value)
    if entry=='export_blocks':return export_blocks(value)
    if entry in {'validate_truth','certify_protocol_enrollment'}:
        p=export_blocks(value['blocks'],location='/blocks')
        v=truth.validate_ownership(p,value['truth'],value['cohort'])
        return truth.validate_truth(p,value['truth'],value['cohort']) if entry=='validate_truth' else truth.certify_protocol_enrollment(p,v,value.get('certification_address_truth'))
    return value


class O18Regressions(TemporaryEvidenceCase):
    def test_certification_membership_before_dereference(self):
        i=remove_expectations(load(25));i['cohort']['actors']['A'].remove('a');i['cohort']['enrollment_slots'].pop('a')
        e=rejection(lambda:evaluate.compute(**i))
        self.assertEqual((e.stage,e.code,e.location),('protocol_enrollment','MANIFEST_MEMBERSHIP','/cohort/enrollment_manifest/bootstrap/A/0'))

    def test_5000_digit_integer(self):
        e=rejection(lambda:strict_loads('1'*5000));self.assertEqual(e.code,'INTEGER_DIGITS');self.assertEqual(e.location,'')

    def test_1100_nested_arrays(self):
        e=rejection(lambda:strict_loads('['*1100+'0'+']'*1100));self.assertEqual(e.code,'NESTING_DEPTH')

    def test_5000_digit_rational(self):
        c=load(1);c['expectations']['metrics']['H_std']['precision']='1'*5000
        self.assertEqual(rejection(lambda:validate_case(c)).code,'RATIONAL_DIGITS')
        c['expectations']['metrics']['H_std']['precision']='1/'+'1'*5000
        self.assertEqual(rejection(lambda:validate_case(c)).code,'RATIONAL_DIGITS')

    def test_max_input_size(self):
        self.assertEqual(rejection(lambda:strict_loads(b' '* (MAX_INPUT_BYTES+1))).code,'INPUT_SIZE')

    def test_compute_empty_envelope(self):
        self.assertEqual(rejection(lambda:evaluate.compute(**{})).code,'ENTRY_ENVELOPE')
        r=acceptance.evaluate_payload(b'{}',oracle=oracle('case_contract','ENTRY_ENVELOPE',entry='compute'))
        self.assertEqual(r['outcome'],'pass')

    def test_mandatory_count_null_with_local_reason(self):
        c=load(1);m=c['expectations']['metrics']['H_std'];m['TP']=None;m.setdefault('null_reasons',{})['TP']='undefined_denominator'
        e=rejection(lambda:validate_case(c));self.assertEqual(e.code,'FIELD_NULLABILITY');self.assertEqual(e.location,'/expectations/metrics/H_std/TP')

    def test_mandatory_change_rules_not_null(self):
        for name in ('CIOH_only','ORACLE_OWN_OUTPUT'):
            c=load(1);c['blocks'][0]['transactions'][0]['expectation'][name]['change_rule']=None
            self.assertEqual(rejection(lambda:validate_case(c)).code,'EXACT_TYPE')

    def test_invalid_cohort_kind_before_malformed_actor_array(self):
        i=remove_expectations(load(25));i['cohort']['kind']='bad';i['cohort']['actors']['A']='malformed'
        e=rejection(lambda:evaluate.compute(**i));self.assertEqual((e.stage,e.code,e.location),('truth_ownership','INVALID_COHORT_KIND','/cohort/kind'))

    def test_nested_duplicate_escaped_pointer_and_unicode_syntax_root(self):
        e=rejection(lambda:strict_loads('{"é":[{"a/b~c":1,"a/b~c":2}]}'))
        self.assertEqual(e.location,'/é/0/a~1b~0c')
        self.assertEqual(rejection(lambda:strict_loads('{"é":')).location,'')

    def test_extra_and_missing_golden_annotation(self):
        c=load(1);c['status']='holdout';gold={'expectations':c.pop('expectations'),'annotations':{t['id']:t.pop('expectation') for b in c['blocks'] for t in b['transactions']}}
        for extra in (True,False):
            g=deepcopy(gold)
            if extra:g['annotations']['nonexistent']=deepcopy(next(iter(g['annotations'].values())))
            else:g['annotations'].pop(next(iter(g['annotations'])))
            self.assertEqual(acceptance.evaluate_payload(canonical_json(c).encode(),g)['outcome'],'integrity_failure')

    def test_empty_alternate_comparison(self):
        c=load(13);c['expectations']['alternate_cohorts']['unreachable_view']={}
        self.assertEqual(rejection(lambda:check_case(c)).code,'EMPTY_TARGET')

    def test_root_oracle_location_and_diagnostic_disagreement(self):
        o=oracle('json_input','JSON_SYNTAX',entry='strict_json');o['location']='';acceptance.validate_oracle(o)
        self.assertEqual(acceptance.evaluate_payload(b'{',oracle=o)['outcome'],'pass')
        o['location']='/diagnostic/disagreement';r=acceptance.evaluate_payload(b'{',oracle=o)
        self.assertEqual(r['outcome'],'pass');self.assertFalse(r['location_agrees'])

    def test_internal_oracles_refused(self):
        for e in json.loads((ROOT/'paper01_static/rejection_contract.json').read_text())['codes']:
            if e['class']=='internal':
                with self.assertRaises(acceptance.IntegrityFailure):acceptance.validate_oracle(oracle(e['stage'],e['code']))

    def test_all_invalid_family_identities_normative_and_reachable(self):
        contract=json.loads((ROOT/'paper01_static/rejection_contract.json').read_text());codes={(e['stage'],e['code']):e for e in contract['codes']}
        families=acceptance.coverage_contract()['invalid']
        self.assertEqual(set(contract['invalid_family_identities']),set(families))
        for f,ids in contract['invalid_family_identities'].items():
            self.assertTrue(ids)
            for identity in ids:
                e=codes[tuple(identity)];self.assertEqual(e['class'],'normative');self.assertTrue(set(e['entry_points'])&set(families[f]['entry_points']))

    def test_registry_static_construction_completeness(self):
        contract=json.loads((ROOT/'paper01_static/rejection_contract.json').read_text());expected={(e['stage'],e['code']) for e in contract['codes']};found=set();sites=0
        for path in sorted((ROOT/'paper01_static').glob('*.py')):
            for n in ast.walk(ast.parse(path.read_text())):
                if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in {'Paper01Rejection','reject'}:
                    self.assertTrue(all(isinstance(a,ast.Constant) and type(a.value)is str for a in n.args[:2]),f'{path.name}:{n.lineno}')
                    identity=tuple(a.value for a in n.args[:2]);self.assertIn(identity,expected);found.add(identity);sites+=1
        self.assertEqual(found,expected)
        self.evidence.mkdir(exist_ok=True);(self.evidence/'registry-static.json').write_text(canonical_json({'identities':len(found),'sites':sites,'normative':sum(e['class']=='normative' for e in contract['codes']),'internal':sum(e['class']=='internal' for e in contract['codes'])}))

    def test_schema_table_exact_and_embedded_verbatim(self):
        contract=json.loads((ROOT/'paper01_static/rejection_contract.json').read_text());schema=(ROOT/'fixtures/observer_cases/SCHEMA.md').read_text()
        rows=[line for line in schema.splitlines() if line.startswith('| ') and line.split(' | ')[0][2:] in STAGES]
        expected=['| '+' | '.join([e['stage'],e['code'],e['class'],e['invariant'],e['location_rule'],', '.join(e['entry_points']) or 'none'])+' |' for e in contract['codes']]
        self.assertEqual(rows,expected);self.assertIn(support.normative_text(schema),support.normative_text((ROOT/'holdout_author_materials/protocol_extracts.md').read_text()))

    def test_exact_scope_41_of_50_and_extra_record_fields_refused(self):
        candidate=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
        record={k:None for k in candidate['required_record_fields']};record.update(status='frozen',operator_approval=True,utc_timestamp='2026-10-01T00:00:00Z',freeze_identity={'commit':'1'*40,'tree':'2'*40},file_hashes=dict(list(candidate['file_hashes'].items())[:41]))
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            path=Path(d)/'synthetic-record.json'
            def seal():path.write_text(canonical_json(record));path.with_name(path.name+'.sha256').write_text(acceptance.sha(path.read_bytes()))
            from types import SimpleNamespace
            def git(args,**kwargs):return SimpleNamespace(returncode=0,stdout='2'*40+'\n' if args[1]=='rev-parse' else canonical_json(candidate).encode())
            seal()
            with patch.object(acceptance.subprocess,'run',git):
                with self.assertRaisesRegex(acceptance.IntegrityFailure,'scope'):acceptance.verify_record(path)
                record['file_hashes']=candidate['file_hashes'];record['extra']=True;seal()
                with self.assertRaisesRegex(acceptance.IntegrityFailure,'field set'):acceptance.verify_record(path)

    def test_panel_allocation_and_missing_target(self):
        c=acceptance.coverage_contract();rows=[]
        for f,v in c['focused'].items():rows.extend({'kind':'focused','family':f,'mandatory_targets':v['mandatory_targets']} for _ in range(v['count']))
        mechanisms=list(c['focused'])[:3];targets=sorted(set(c['composite']['mandatory_targets']).union(*(c['focused'][f]['mandatory_targets'] for f in mechanisms)))
        rows.extend({'kind':'composite','family':'composite','mechanisms':mechanisms,'mandatory_targets':targets} for _ in range(6))
        rows.extend({'kind':'invalid','family':f} for f in c['invalid']);acceptance.validate_allocation(rows)
        with self.assertRaises(acceptance.IntegrityFailure):acceptance.validate_allocation(rows[:-1])
        rows[0]['mandatory_targets']=[]
        with self.assertRaises(acceptance.IntegrityFailure):acceptance.validate_allocation(rows)
        with self.assertRaises(acceptance.IntegrityFailure):acceptance.validate_targets({'expectations':{'metrics':{}}},['/expectations/metrics'])
        with self.assertRaises(acceptance.IntegrityFailure):acceptance.validate_targets({},['/expectations/metrics'])

    def test_verified_bytes_survive_disk_mutation(self):
        c=load(1);c['status']='holdout';gold={'expectations':c.pop('expectations'),'annotations':{t['id']:t.pop('expectation') for b in c['blocks'] for t in b['transactions']}}
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            panel=Path(d);payload=canonical_json(c).encode();golden=canonical_json(gold).encode();(panel/'p').write_bytes(payload);(panel/'g').write_bytes(golden)
            row={'case_id':c['case_id'],'kind':'focused','payload':'p','golden':'g'};verified={'p':payload,'g':golden}
            (panel/'p').write_bytes(b'{}');(panel/'g').write_bytes(b'{}')
            from tests.test_o17 import SYNTHETIC_WORKER
            with patch.object(acceptance,'safe_relative',side_effect=AssertionError('must not re-read verified file')):
                result=acceptance.subprocess_case(panel,row,2,freeze_record='/tmp/SYNTHETIC-NO-FREEZE',command=[sys.executable,'-B','-s','-c',SYNTHETIC_WORKER],verified_bytes=verified)
            self.assertEqual(result['outcome'],'pass')

    def test_identity_diagnostics_do_not_gate_and_native_digest_present(self):
        identity=acceptance.interpreter_identity();self.assertNotIn('platform',identity);self.assertNotIn('release',identity);self.assertEqual(len(identity['stdlib_native_digest']),64)
        with patch.object(acceptance.platform,'platform',return_value='unrelated diagnostic'),patch.object(acceptance.platform,'release',return_value='different kernel'):
            self.assertEqual(acceptance.interpreter_identity(),identity)

    def test_isolated_worker_paths_and_loaded_modules(self):
        roots=acceptance.worker_roots();code='import sys;sys.path[:]=%r;from paper01_static.acceptance import loaded_modules,assert_startup_controls;import json;print(json.dumps({"paths":sys.path,"flags":assert_startup_controls(),"modules":loaded_modules()}))'%roots
        import subprocess,time
        started=time.monotonic()
        with tempfile.TemporaryDirectory() as cache:
            result=json.loads(subprocess.check_output([sys.executable,*acceptance.WORKER_FLAGS,'-X','pycache_prefix='+cache,'-c',code],env=acceptance.worker_environment()))
        self.assertEqual(result['paths'],roots);self.assertEqual(result['flags']['hash_randomization'],0);self.assertTrue(result['modules'])
        (self.evidence/'isolated-modules.json').write_text(canonical_json(result))
        started=time.monotonic();acceptance.interpreter_identity();elapsed=time.monotonic()-started
        (self.evidence/'identity-timing.json').write_text(canonical_json({'identity_verification_seconds':elapsed,'case_timeout_seconds':10,'fraction_of_timeout':elapsed/10}))

    def test_stage_precedence_pairwise_property(self):
        c=load(25)
        mutants=[('case_contract',lambda x:x['expectations']['metrics']['H_std'].update(TP=None)),('public_history',lambda x:x['blocks'][0]['transactions'][0]['outputs'][0].update(value_sats=0)),('truth_ownership',lambda x:x['cohort'].update(kind='bad')),('cohort_structure',lambda x:x['cohort']['actors'].update(A='bad')),('protocol_enrollment',lambda x:x['cohort']['enrollment_manifest']['receipts'][0].update(committed=False)),('reporting',lambda x:x['reporting']['named_checkpoints'].update(metrics='cb'))]
        singles=0;pairs=0;excluded=[]
        for stage,change in mutants:
            v=deepcopy(c);change(v);self.assertEqual(rejection(lambda:check_case(v)).stage,stage);singles+=1
        for (s,a),(t,b) in combinations(mutants,2):
            v=deepcopy(c);a(v);b(v);e=rejection(lambda:check_case(v));self.assertEqual(e.stage,min((s,t),key=STAGES.index));pairs+=1
        # Repeat independently over arithmetic fixtures for the stages they support.
        for number in range(1,25):
            base=load(number)
            first=[('case_contract',lambda x:x['expectations']['metrics']['H_std'].update(TP=None)),('public_history',lambda x:x['blocks'][0]['transactions'][0]['outputs'][0].update(value_sats=0)),('truth_ownership',lambda x:x['cohort'].update(kind='bad')),('reporting',lambda x:x['reporting']['named_checkpoints'].update(metrics=x['cohort']['baseline_after_transaction']))]
            for stage,change in first:
                v=deepcopy(base);change(v);self.assertEqual(rejection(lambda:check_case(v)).stage,stage);singles+=1
            for (s,a),(t,b) in combinations(first,2):
                v=deepcopy(base);a(v);b(v);self.assertEqual(rejection(lambda:check_case(v)).stage,min((s,t),key=STAGES.index));pairs+=1
        # JSON-stage single mutants and cross-stage combinations retain the same
        # annotated payload but repeat a case identifier in the raw object.
        for number in range(1,26):
            base=load(number)
            later=mutants if number==25 else first
            def duplicate(value):return canonical_json(value)[:-2]+',"case_id":"duplicate"}'
            self.assertEqual(rejection(lambda:strict_loads(duplicate(base))).stage,'json_input');singles+=1
            for stage,change in later:
                value=deepcopy(base);change(value)
                self.assertEqual(rejection(lambda:check_case(strict_loads(duplicate(value)))).stage,'json_input');pairs+=1
        (self.evidence/'precedence.json').write_text(canonical_json({'single_violation_mutants':singles,'pairwise_combinations':pairs,'excluded_pairs':excluded,'seed':'deterministic ordered fixture mutants','stages':list(STAGES)}))

    def test_deterministic_adversarial_sweep(self):
        rng=random.Random(718003);counts={};accepted=[];context=None
        taxonomy=json.loads((ROOT/'paper01_static/rejection_contract.json').read_text())
        identities={(e['stage'],e['code']):e for e in taxonomy['codes']}
        reached=set()
        def attempt(entry,category,data,invalid=True):
            key=entry+':'+category;row=counts.setdefault(key,{'tested':0,'controlled_rejections':0,'accepted_permitted':0,'uncontrolled_exceptions':0,'accepted_invalid':0});row['tested']+=1
            try:
                value=strict_loads(data) if type(data)in(bytes,str) else data
                dispatch(entry,value)
            except Paper01Rejection as error:
                identity=(error.stage,error.code);self.assertIn(identity,identities)
                item=identities[identity];self.assertEqual(item['class'],'normative');self.assertIn(entry,item['entry_points'])
                # Blind family eligibility is deliberately narrower than the full normative grammar registry under O19.
                reached.add((entry,error.stage,error.code))
                row['controlled_rejections']+=1;return
            except Exception as e:
                row['uncontrolled_exceptions']+=1
                raise AssertionError(f'{key}: uncontrolled {type(e).__name__}: {e}') from e
            if invalid:
                row['accepted_invalid']+=1;raise AssertionError(f'{key}: accepted invalid by construction at {context}')
            row['accepted_permitted']+=1
        for entry in acceptance.ENTRY_POINTS:
            for data in ('1'*5000,'['*1100+'0'+']'*1100):attempt(entry,'oversize_numbers' if data[0]=='1' else 'excess_depth',data)
            attempt(entry,'input_size',b' '*(MAX_INPUT_BYTES+1))
            if entry=='strict_json':
                for data in ('{','{"x":1,"x":2}','[NaN]','"\\ud800"',b'\xff'):attempt(entry,'envelope_type_key',data)
                # JSON itself permits arbitrary keys, null and scalar type swaps.
                for data in ('{}','[]','null','{"x":null}','{"x":1,"y":2}'):attempt(entry,'grammar_permitted',data,False)
                continue
            for value in (None,False,17,'bad',[]):
                if entry=='export_blocks' and value==[]:continue
                attempt(entry,'envelope_type_key',canonical_json(value))
            base=load(25) if entry=='check_case' else remove_expectations(load(25))
            if entry=='export_blocks':base=base['blocks']
            if entry=='validate_truth':base.pop('reporting')
            if entry=='certify_protocol_enrollment':base.pop('reporting');base['certification_address_truth']=deepcopy(base['truth']['addresses'])
            allpaths=list(paths(base));rng.shuffle(allpaths)
            for path,value in allpaths:
                # Every scalar receives a type swap; every container receives null.
                bad=replace(deepcopy(base),path,{} if type(value)not in(dict,list) else None)
                attempt(entry,'type_swaps',canonical_json(bad))
                if value is not None:
                    # Structural annotation nulls and metric nulls with matching local
                    # reasons are not invalid by construction. Their rules are tested
                    # separately; retain a count of permitted/null classifications.
                    structural=bool(path) and path[-1] in {'predicted_change','abstention_reason','payer'}
                    bad=replace(deepcopy(base),path,None);attempt(entry,'null_swaps',canonical_json(bad),not structural)
                else:attempt(entry,'null_swaps',canonical_json(base),False)
                if type(value)is dict:
                    bad=deepcopy(base);parent=bad
                    for k in path:parent=parent[k]
                    parent['__unknown__']=None
                    attempt(entry,'extra_keys',canonical_json(bad))
                    # Missing required fields: open/selected maps and optional keys
                    # are classified separately, rather than called invalid.
                    for k in value:
                        context=path+(k,)
                        optional = k in {'certification_address_truth','null_reasons','exclusions','alternate_cohorts','precommitted','equal_actor_weights','component_merge_run_mean'} or (k=='id' and ((path and path[0]=='blocks' and len(path)==2) or (entry=='export_blocks' and len(path)==1)))
                        optional |= bool(path and path[0]=='expectations' and len(path)==1 and k not in {'baseline_partitions','final_partitions','baseline_metrics','metrics','final_observed_universe','full_history_B3','cohort_membership'})
                        optional |= bool(path and any(p in {'cohort_subsets_all_observers','closure_pairs','full_history_pair_counts','alternate_cohorts'} for p in path))
                        bad=deepcopy(base);parent=bad
                        for part in path:parent=parent[part]
                        del parent[k]
                        # Addresses in public inputs are not keys; map membership keys
                        # here belong to closed required structures or complete truth.
                        permitted = (path == ('reporting','named_checkpoints') and entry != 'check_case') or (len(path)==3 and path[:2]==('expectations','cohort_membership') and path[2] in {'bootstrap','receipts'})
                        attempt(entry,'missing_keys',canonical_json(bad), not (permitted or optional))
            if entry!='export_blocks':
                for address in ('a','f'):
                    for target in ('actors','enrollment_slots','enrollment_manifest','truth_addresses','truth_outputs'):
                        bad=deepcopy(base)
                        if target=='actors':
                            bad['cohort']['actors']['A'].remove(address)
                        elif target=='enrollment_slots':bad['cohort']['enrollment_slots'].pop(address)
                        elif target=='enrollment_manifest':
                            m=bad['cohort']['enrollment_manifest']
                            if address=='a':m['bootstrap']['A'].remove(address)
                            else:m['receipts']=[x for x in m['receipts'] if x['address']!=address]
                        elif target=='truth_addresses':bad['truth']['addresses'].pop(address)
                        else:
                            point=next(t['id']+':'+str(o['vout']) for b in bad['blocks'] for t in b['transactions'] for o in t['outputs'] if o['address']==address);bad['truth']['outputs'].pop(point)
                        attempt(entry,'parallel_map_asymmetries',canonical_json(bad))
        self.assertEqual(sum(r['uncontrolled_exceptions'] for r in counts.values()),0);self.assertEqual(sum(r['accepted_invalid'] for r in counts.values()),0)
        (self.evidence/'adversarial.json').write_text(canonical_json({'seed':718003,'counts':counts,'reachable_identities':[list(v) for v in sorted(reached)],'classification':'Bounds and envelope/container/type violations, unknown fields, required-field deletions, and inconsistent complete parallel maps are invalid by construction. JSON arbitrary keys/null/scalars are permitted; optional/selected-key deletions and structural nullable leaves are excluded from invalid classification.'}))


class RejectionWitnesses(TemporaryEvidenceCase):
    def test_grammar_boundary_witnesses(self):
        for stage in ('case_contract','cohort_structure','protocol_enrollment'):
            self.assertEqual(rejection(lambda:contracts.actors({},'/test',stage)).code,'ACTOR_COHORT_EMPTY')
            self.assertEqual(rejection(lambda:contracts.actors({'A':['a'],'B':['a']},'/test',stage)).code,'COHORT_DISJOINT')
        for stage in ('case_contract','cohort_structure','protocol_enrollment','truth_ownership'):
            self.assertEqual(rejection(lambda:contracts.strings(['a','a'],'/test',stage)).code,'UNIQUE_ARRAY')
        for stage in ('case_contract','cohort_structure','protocol_enrollment'):
            self.assertEqual(rejection(lambda:contracts.integer(-1,'/test',stage)).code,'INTEGER_RANGE')
        for stage in ('cohort_structure','protocol_enrollment'):
            self.assertEqual(rejection(lambda:contracts.slot({'scheduled':True,'slot':'precommitted_unreachable'},'/test',stage,True)).code,'UNREACHABLE_SLOT')
        self.assertEqual(rejection(lambda:contracts.partition([['a'],['a']],'/test')).code,'PARTITION_DISJOINT')
        self.assertEqual(rejection(lambda:contracts.actor_map({'A':[['a']]},{'A':[]},'/test','pairs')).code,'PAIR_SHAPE')
        for code,change in [('EDGE_TRIPLE',lambda c:c['blocks'][0]['transactions'][0]['expectation']['CIOH_only'].update(union_edges=[['a','b']])),('ELIGIBLE_ACTOR',lambda c:c['expectations']['metrics']['H_std'].update(eligible_actors=['BAD']))]:
            c=load(1);change(c);self.assertEqual(rejection(lambda:check_case(c)).code,code)
        self.assertEqual(rejection(lambda:strict_loads({})).code,'JSON_TEXT')

    def test_internal_api_witnesses(self):
        from dataclasses import replace
        i=remove_expectations(load(1));p=export_blocks(i['blocks']);v=truth.validate_truth(p,i['truth'],i['cohort']);partition=observers.h_std(p).at(i['cohort']['baseline_after_transaction'])
        tests=[('INVALID_PARTITION',lambda:metrics.lookup([['a'],['a']])),('INVALID_METRIC_COHORT',lambda:metrics.cohort_metrics(p,v,{'A':['BAD']},partition,partition)),('METRICS_REQUIRE_INDEPENDENTLY_VALIDATED_TRUTH',lambda:truth.ValidatedTruth('',(),(),(),'',None,None)),('TRANSACTIONS_MUST_BE_IMMUTABLE',lambda:public.PublicExport([])),('INVALID_PUBLIC_TRANSACTION_TYPE',lambda:public.PublicExport(({},))),('INVALID_CHAIN_SLOT',lambda:public.PublicExport((replace(p.transactions[0],height=-1),))),('INVALID_PUBLIC_TRANSACTION_STRUCTURE',lambda:public.PublicExport((replace(p.transactions[0],inputs=[]),))),('INVALID_INPUT',lambda:public.PublicExport((replace(p.transactions[0],coinbase=False,inputs=({},)),))),('INVALID_OUTPUT_VALUE',lambda:public.PublicExport((replace(p.transactions[0],outputs=(replace(p.transactions[0].outputs[0],value_sats=0),)),))),('INVALID_TRANSACTION_SEQUENCE',lambda:public.PublicExport.from_mapping({'transactions':{}})),('PUBLIC_SEQUENCES',lambda:public.PublicExport.from_mapping({'transactions':[{'id':'cb','height':0,'position':0,'coinbase':True,'inputs':[],'outputs':[]}]})),('UNKNOWN_OBSERVER',lambda:observers.run_observer(p,'bad')),('UNKNOWN_CHECKPOINT',lambda:observers.h_std(p).at('BAD'))]
        for code,fn in tests:
            with self.subTest(code=code):
                e=rejection(fn);self.assertEqual(e.code,code);self.assertTrue(e.location.startswith('api:'))

    def test_public_semantic_witnesses(self):
        cases=[('INVALID_LOGICAL_IDENTIFIER',lambda b:b[0]['transactions'][0].update(id='bad:identifier')),('CHAIN_ORDER_OR_DUPLICATE_TRANSACTION',lambda b:b[1]['transactions'][0].update(id=b[0]['transactions'][0]['id'])),('INVALID_COINBASE_INPUT_STRUCTURE',lambda b:b[0]['transactions'][0].update(inputs=[{'transaction':'bad','vout':0}])),('INVALID_ORDERED_VOUT',lambda b:b[0]['transactions'][0]['outputs'][0].update(vout=99)),('NONPOSITIVE_ILLUSTRATIVE_FEE',lambda b:b[1]['transactions'][0]['outputs'][0].update(value_sats=999999999)),('ADDRESS_SCRIPT_INCONSISTENCY',lambda b:b[1]['transactions'][0]['outputs'][0].update(address=b[0]['transactions'][0]['outputs'][0]['address']))]
        for code,mutate in cases:
            b=remove_expectations(load(1))['blocks'];mutate(b);self.assertEqual(rejection(lambda:export_blocks(b)).code,code)

    def test_truth_and_cohort_semantic_witnesses(self):
        cases=[('INVALID_ADDRESS_PURPOSES',lambda i:i['truth']['addresses']['a'].update(purpose=['unsupported'])),('INVALID_OWNER_IDENTIFIER',lambda i:i['truth']['owner_classes'].update(null_reasons='actor')),('ARITHMETIC_MANIFEST',lambda i:i['cohort'].update(enrollment_manifest={})),('COHORT_ADDRESS_OWNERSHIP_CONFLICT',lambda i:i['cohort']['actors']['A'].append('source0')),('INCORRECT_CONCEPTUAL_FUTURE_ADDRESSES',lambda i:i['cohort'].update(conceptual_future_addresses=['a'])),('INVALID_ACTOR_COHORT',lambda i:i['truth']['owner_classes'].update(A='source')),('INVALID_BASELINE_CHECKPOINT',lambda i:i['cohort'].update(baseline_after_transaction='BAD')),('UNREGISTERED_OR_EXTRA_ADDRESS_TRUTH',lambda i:i['truth']['addresses'].update(extra={'owner':'A','purpose':['bootstrap']}))]
        for code,mutate in cases:
            i=remove_expectations(load(1));mutate(i)
            self.assertEqual(rejection(lambda:evaluate.compute(**i)).code,code)
        i=remove_expectations(load(13));slots=i['cohort']['enrollment_slots'];address=next(a for a,s in slots.items() if 'scheduled' in s);slots[address]={'block_height':0,'in_block_position':0,'transaction':'cb','vout':0}
        self.assertEqual(rejection(lambda:evaluate.compute(**i)).code,'INVALID_UNREACHABLE_ENROLLMENT')

    def test_protocol_and_reporting_semantic_witnesses(self):
        cases=[('ENROLLMENT_ENDPOINT',lambda i:i['cohort']['enrollment_manifest']['T'].update(height=999)),('INVALID_DECLARED_RECEIPT_SOURCE_OUTPOINT',lambda i:i['cohort']['enrollment_manifest']['receipts'][0]['source_outpoint'].update(transaction='BAD')),('MANIFEST_ENROLLMENT_PURPOSE_MISMATCH',lambda i:i['cohort']['enrollment_manifest']['receipts'].insert(0,{'actor':'A','address':'a','scheduled_slot':deepcopy(i['cohort']['enrollment_slots']['a']),'source_outpoint':{'transaction':'cb','vout':0},'committed':True,'unconditional':True}))]
        for code,mutate in cases:
            i=remove_expectations(load(25))
            if code=='MANIFEST_ENROLLMENT_PURPOSE_MISMATCH':i['cohort']['enrollment_manifest']['bootstrap']['A'].remove('a')
            mutate(i);self.assertEqual(rejection(lambda:evaluate.compute(**i)).code,code)
        i=remove_expectations(load(25));i['cohort']['alternate_cohorts']={'extra':deepcopy(i['cohort']['actors'])}
        self.assertEqual(rejection(lambda:evaluate.compute(**i)).code,'PROTOCOL_ENROLLMENT_CANNOT_BE_UNREACHABLE')
        i=remove_expectations(load(1));i['reporting']['named_checkpoints']['extra_partitions']='BAD'
        self.assertEqual(rejection(lambda:evaluate.compute(**i)).code,'REPORT_CHECKPOINT')
        c=load(1);c['expectations']['alternate_cohorts']={'extra':{'opportunity_status':'typed target'}}
        self.assertEqual(rejection(lambda:check_case(c)).code,'ALTERNATE_DECLARATION')


class ZRegistryCoverage(TemporaryEvidenceCase):
    def test_every_registered_identity_has_executable_test_witness(self):
        entries=json.loads((ROOT/'paper01_static/rejection_contract.json').read_text())['codes']
        expected={(e['stage'],e['code']) for e in entries}
        if expected-SEEN_REJECTIONS:
            # A focused invocation remains self-contained; ordinary full discovery
            # already exercised the preceding suites and needs no repetition.
            suite=unittest.TestSuite()
            for module in ('tests.test_contracts','tests.test_instrument','tests.test_o17'):
                suite.addTests(unittest.defaultTestLoader.loadTestsFromName(module))
            suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(O18Regressions))
            suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(RejectionWitnesses))
            import io
            result=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
            self.assertTrue(result.wasSuccessful(),str(result.failures)+str(result.errors))
        missing=sorted(expected-SEEN_REJECTIONS)
        (self.evidence/'registry-exercised.json').write_text(canonical_json({'registered':len(expected),'exercised':len(expected&SEEN_REJECTIONS),'missing':missing,'evidence':'actual Paper01Rejection construction sites inside instrument modules, exercised by tests; direct test-authored exception constructors excluded'}))
        self.assertEqual(missing,[])
