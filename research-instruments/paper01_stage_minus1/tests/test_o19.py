"""O19 regressions. All payloads below are development-fixture mutants, never a panel."""
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
import io
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from paper01_static import acceptance
from paper01_static.conformance import remove_expectations
from paper01_static.public import canonical_json
from paper01_static.rejection import MAX_INPUT_BYTES, pointer
from tests.test_instrument import load
from tests.test_o17 import oracle

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=Path('/tmp/paper01-2r4-evidence')
# This test-only bootstrap exercises main(--worker) and its real transport/startup/
# dispatch/audits. It replaces only the unavailable approved freeze-record gate.
BOOTSTRAP='import sys;sys.path[:]=%r;from paper01_static import acceptance as a;a.verify_record=lambda p: {"synthetic":True};raise SystemExit(a.main(["--worker"]))' % acceptance.worker_roots()


def actual_worker(frame,bootstrap=BOOTSTRAP,flags=acceptance.WORKER_FLAGS,env=None,executable=None):
    run=subprocess.run([executable or sys.executable,*flags,'-c',bootstrap],input=frame,capture_output=True,cwd='/tmp',env=env or acceptance.worker_environment(),timeout=10)
    if run.returncode:raise AssertionError((run.returncode,run.stderr))
    return json.loads(run.stdout)


def header(payload,o=None,golden=None,case_id='synthetic'):
    return {'expected_case_id':case_id,'freeze_record':'/tmp/SYNTHETIC-NO-FREEZE','payload_length':len(payload),'golden':golden,'oracle':o,'mandatory_targets':[]}


def worker_invalid(payload,stage,code,entry='strict_json',case_id='synthetic'):
    h=header(payload,oracle(stage,code,entry),case_id=case_id)
    return actual_worker(acceptance.encode_transport(h,payload))


def walk(v,path=()):
    yield path,v
    if type(v) is dict:
        for k,c in sorted(v.items()):yield from walk(c,path+(k,))
    elif type(v) is list:
        for k,c in enumerate(v):yield from walk(c,path+(k,))


def mutate(v,path,operation):
    v=deepcopy(v)
    if not path:
        return {'null':None,'type':{},'empty':{},'negative':-1}.get(operation,v)
    parent=v
    for k in path[:-1]:parent=parent[k]
    k=path[-1];old=parent[k]
    if operation=='delete':del parent[k]
    elif operation=='null':parent[k]=None
    elif operation=='type':parent[k]={} if type(old) not in (dict,list) else 'bad'
    elif operation=='empty':parent[k]=[] if type(old) is list else {} if type(old) is dict else ''
    elif operation=='negative':parent[k]=-1
    elif operation=='duplicate':parent[k].append(deepcopy(parent[k][0]))
    elif operation=='extra':parent[k]['__unknown__']=None
    return v


def candidates():
    raw={'syntax':b'{','duplicate':b'{"x":1,"x":2}','size':b' '*(MAX_INPUT_BYTES+1),'digits':b'1'*257,'depth':b'['*65+b'0'+b']'*65,'nonfinite':b'1e999','unicode':b'"\\ud800"','utf8':b'\xff'}
    for name,p in raw.items():yield 'json:'+name,'strict_json',p,'synthetic'
    for entry in acceptance.ENTRY_POINTS:
        if entry!='strict_json':yield 'envelope:'+entry,entry,b'null','synthetic'
    # Reuse explicit independent enrollment mutation recipes already tested under O16.
    from tests.test_contracts import EnrollmentContracts
    gathered=[]
    class Recipes(EnrollmentContracts):
        def reject(self,change,error):
            v=remove_expectations(load(25));change(v);gathered.append((self._testMethodName,len(gathered),v))
    for name in sorted(n for n in dir(Recipes) if n.startswith('test_')):
        if name not in {'test_bootstrap_only_and_receipt_only','test_structural_validation_does_not_certify'}:getattr(Recipes(name),name)()
    for name,index,v in gathered:yield 'recipe:'+name+':'+str(index),'compute',canonical_json(v).encode(),'synthetic'
    # Semantic values cannot be discovered solely with grammar swaps.
    semantic=[
        ('public_identifier',1,lambda c:c['blocks'][0]['transactions'][0].update(id='bad:identifier')),
        ('public_duplicate',1,lambda c:c['blocks'][1]['transactions'][0].update(id='cb')),
        ('public_input',1,lambda c:c['blocks'][1]['transactions'][0]['inputs'][0].update(transaction='BAD')),
        ('public_coinbase',1,lambda c:c['blocks'][0]['transactions'][0].update(inputs=[{'transaction':'BAD','vout':0}])),
        ('public_vout',1,lambda c:c['blocks'][0]['transactions'][0]['outputs'][0].update(vout=99)),
        ('public_fee',1,lambda c:c['blocks'][1]['transactions'][0]['outputs'][0].update(value_sats=999999999)),
        ('public_address',1,lambda c:c['blocks'][1]['transactions'][0]['outputs'][0].update(address=c['blocks'][0]['transactions'][0]['outputs'][0]['address'])),
        ('public_script',1,lambda c:c['blocks'][1]['transactions'][0]['outputs'][0].update(script_id=c['blocks'][0]['transactions'][0]['outputs'][0]['script_id'])),
        ('truth_class',1,lambda c:c['truth']['owner_classes'].update(A='bad')),
        ('truth_identifier',1,lambda c:c['truth']['owner_classes'].update(null_reasons='actor')),
        ('truth_purpose',1,lambda c:c['truth']['addresses']['a'].update(purpose=['bad'])),
        ('truth_missing_class',1,lambda c:c['truth']['addresses']['a'].update(owner='BAD')),
        ('truth_payer',1,lambda c:c['truth']['transactions']['cb'].update(payer='A')),
        ('truth_input_owner',1,lambda c:c['truth']['transactions'][c['blocks'][1]['transactions'][0]['id']].update(payer='B')),
        ('truth_output_owner',1,lambda c:c['truth']['outputs']['cb:0'].update(owner='B')),
        ('cohort_kind',1,lambda c:c['cohort'].update(kind='bad')),
        ('cohort_class',1,lambda c:c['truth']['owner_classes'].update(A='source')),
        ('cohort_ownership',1,lambda c:c['cohort']['actors']['A'].append('source0')),
        ('cohort_disjoint',1,lambda c:c['cohort']['actors']['B'].append('a')),
        ('cohort_first_slot',1,lambda c:c['cohort']['enrollment_slots']['a'].update(vout=99)),
        ('cohort_unreachable',13,lambda c:c['cohort']['enrollment_slots'].update({next(a for a,s in c['cohort']['enrollment_slots'].items() if 'scheduled' in s):{'block_height':0,'in_block_position':0,'transaction':'cb','vout':0}})),
        ('cohort_baseline',1,lambda c:c['cohort'].update(baseline_after_transaction='BAD')),
        ('cohort_future',1,lambda c:c['cohort'].update(conceptual_future_addresses=['a'])),
        ('cohort_manifest',1,lambda c:c['cohort'].update(enrollment_manifest={})),
        ('cohort_extra_truth',1,lambda c:c['truth']['addresses'].update(extra={'owner':'A','purpose':['bootstrap']})),
        ('protocol_endpoint',25,lambda c:c['cohort']['enrollment_manifest']['T'].update(height=999)),
        ('protocol_baseline',25,lambda c:c['cohort'].update(baseline_after_transaction='t',conceptual_future_addresses=[])),
        ('protocol_cutoff',25,lambda c:c['cohort']['enrollment_manifest'].update(t_E={'after_transaction':'cb','height':0})),
        ('protocol_alternate',25,lambda c:c['cohort'].update(alternate_cohorts={'extra':deepcopy(c['cohort']['actors'])})),
        ('protocol_source',25,lambda c:c['cohort']['enrollment_manifest']['receipts'][0]['source_outpoint'].update(transaction='BAD')),
        ('protocol_disjoint',25,lambda c:c['cohort']['enrollment_manifest']['bootstrap'].update(B=['a'])),
        ('protocol_purpose_mismatch',25,lambda c:(c['cohort']['enrollment_manifest']['bootstrap']['A'].remove('a'),c['cohort']['enrollment_manifest']['receipts'].insert(0,{'actor':'A','address':'a','scheduled_slot':deepcopy(c['cohort']['enrollment_slots']['a']),'source_outpoint':{'transaction':'cb','vout':0},'committed':True,'unconditional':True}))),
        ('protocol_membership',25,lambda c:c['cohort']['enrollment_manifest']['bootstrap']['A'].append('BAD')),
        ('protocol_purpose',25,lambda c:c['truth']['addresses']['a'].update(purpose=['bootstrap','change'])),
        ('target_exact_type',1,lambda c:c['expectations']['metrics']['H_std'].update(TP=True)),
        ('target_null_reason',1,lambda c:c['expectations']['metrics']['H_std']['null_reasons'].update(BAD='undefined_denominator')),
        ('target_schema',1,lambda c:c.update(schema_version='old')),
        ('target_status',1,lambda c:c.update(status='bad')),
        ('target_case_id',1,lambda c:c.update(case_id='different')),
        ('target_edge',1,lambda c:c['blocks'][0]['transactions'][0]['expectation']['CIOH_only'].update(union_edges=[['a','b']])),
        ('target_eligible',1,lambda c:c['expectations']['metrics']['H_std'].update(eligible_actors=['BAD'])),
        ('target_disjoint',25,lambda c:c['expectations']['cohort_membership']['bootstrap'].update(B=['a'])),
        ('target_partition',1,lambda c:c['expectations']['final_partitions'].update(H_std=[['a'],['a']])),
        ('target_pair',1,lambda c:c['expectations'].update(closure_pairs={'H_std':{'true':[['a']],'false':[]}})),
        ('target_rational',1,lambda c:c['expectations']['metrics']['H_std'].update(precision='bad')),
        ('target_rational_digits',1,lambda c:c['expectations']['metrics']['H_std'].update(precision='1'*257)),
        ('report_targets',1,lambda c:c['reporting']['named_checkpoints'].update(extra_partitions='cb')),
        ('report_checkpoint',1,lambda c:c['reporting']['named_checkpoints'].update(extra_partitions='BAD')),
        ('report_collision',1,lambda c:c['reporting']['named_checkpoints'].update(metrics='cb')),
        ('report_suffix',1,lambda c:c['reporting']['named_checkpoints'].update(extra='cb')),
        ('report_alternate',1,lambda c:c['expectations'].update(alternate_cohorts={'extra':{'opportunity_status':'typed'}})),
        ('report_b3',1,lambda c:(c['expectations']['full_history_B3'].update(H_std={'precision':'1','recall':'1','F1':'1'}),c['expectations']['full_history_B3']['null_reasons'].pop('H_std'))),
    ]
    for name,number,change in semantic:
        c=load(number);change(c)
        entry='check_case' if name.startswith(('target_','report_alternate','report_b3','report_targets')) else 'compute'
        yield 'semantic:'+name,entry,canonical_json(c if entry=='check_case' else remove_expectations(c)).encode(),load(number)['case_id']
    v=remove_expectations(load(1));v.pop('reporting')
    yield 'certify:kind','certify_protocol_enrollment',canonical_json(v).encode(),'synthetic'
    v=remove_expectations(load(25));v.pop('reporting');v['certification_address_truth']=deepcopy(v['truth']['addresses']);v['certification_address_truth']['a']['precommitted']=False
    yield 'certify:binding','certify_protocol_enrollment',canonical_json(v).encode(),'synthetic'
    for entry,number in [('check_case',1),('check_case',25),('compute',1),('compute',13),('compute',25)]:
        base=load(number) if entry=='check_case' else remove_expectations(load(number))
        for path,value in walk(base):
            operations=['null','type','delete','empty'] if path else ['null','type']
            if type(value) is int:operations.append('negative')
            if type(value) is list and value:operations.append('duplicate')
            if type(value) is dict:operations.append('extra')
            for op in operations:
                name='sweep:'+entry+':'+str(number)+':'+canonical_json(list(path)).strip()+':'+op
                yield name,entry,canonical_json(mutate(base,path,op)).encode(),load(number)['case_id']


@lru_cache(maxsize=1)
def registered_witnesses():
    rows=json.loads((ROOT/'tests/invalid_family_witnesses.json').read_text())
    wanted={r['candidate'] for r in rows};found={}
    for name,entry,payload,case_id in candidates():
        if name in wanted:found[name]=(entry,payload,case_id)
    if set(found)!=wanted:raise AssertionError('missing registered mutation recipe')
    return rows,found


class O19Regressions(unittest.TestCase):
    def test_actual_worker_input_size_and_maximum_legitimate_payload(self):
        r=worker_invalid(b' '*(MAX_INPUT_BYTES+1),'json_input','INPUT_SIZE')
        self.assertEqual((r['outcome'],r['stage'],r['code'],r['calls']),('pass','json_input','INPUT_SIZE',{'observer':0,'metric':0}))
        # Exercise the production subprocess_case launcher as well as main's
        # actual worker. Only substitute the unavailable freeze gate in bootstrap.
        real_run=subprocess.run
        def launch(argv,**kwargs):
            self.assertEqual(argv[1:5],list(acceptance.WORKER_FLAGS));self.assertEqual(kwargs['env'],acceptance.worker_environment())
            self.assertEqual(kwargs['cwd'],'/tmp')
            argv=[*argv];argv[-1]=BOOTSTRAP
            return real_run(argv,**kwargs)
        p=b' '*(MAX_INPUT_BYTES+1);row={'kind':'invalid','case_id':'synthetic','payload':'p','oracle':'o'}
        with patch.object(acceptance.subprocess,'run',launch):
            result=acceptance.subprocess_case(Path('/tmp'),row,10,freeze_record='/tmp/SYNTHETIC-NO-FREEZE',verified_bytes={'p':p,'o':canonical_json(oracle('json_input','INPUT_SIZE','strict_json')).encode()})
        self.assertEqual((result['outcome'],result['code'],result['calls']),('pass','INPUT_SIZE',{'observer':0,'metric':0}))
        c=load(1);c['status']='holdout';g={'expectations':c.pop('expectations'),'annotations':{t['id']:t.pop('expectation') for b in c['blocks'] for t in b['transactions']}}
        p=canonical_json(c).encode();p+=b' '*(MAX_INPUT_BYTES-len(p))
        r=actual_worker(acceptance.encode_transport(header(p,golden=g,case_id=c['case_id']),p))
        self.assertEqual(r['outcome'],'pass');self.assertGreater(r['calls']['observer'],0);self.assertGreater(r['calls']['metric'],0)
        self.assertEqual(r['execution']['flags']['hash_randomization'],0)

    def test_actual_worker_malformed_and_oversized_transport_headers(self):
        for frame in (b'',struct.pack('!I',1)+b'{',struct.pack('!I',acceptance.MAX_TRANSPORT_HEADER_BYTES+1),struct.pack('!I',2)+b'{}'):
            with self.subTest(frame=frame[:20]):self.assertEqual(actual_worker(frame)['outcome'],'transport_failure')
        p=b'null';h=header(p,oracle('case_contract','ENTRY_ENVELOPE','compute'));frame=acceptance.encode_transport(h,p)
        for broken in (frame[:-1],frame+b'x'):
            self.assertEqual(actual_worker(broken)['outcome'],'transport_failure')

    def test_actual_worker_startup_and_pre_post_import_audits(self):
        p=b'null';h=header(p,oracle('case_contract','ENTRY_ENVELOPE','compute'));frame=acceptance.encode_transport(h,p)
        r=actual_worker(frame);self.assertEqual(r['outcome'],'pass');self.assertTrue(r['execution']['loaded_modules_before']);self.assertTrue(r['execution']['loaded_modules'])
        for flags in (('-s','-B','-P'),('-s','-S','-B')):
            self.assertEqual(actual_worker(frame,flags=flags)['outcome'],'worker_integrity_failure')
        env=acceptance.worker_environment();env['PYTHONHASHSEED']='1'
        self.assertEqual(actual_worker(frame,env=env)['outcome'],'worker_integrity_failure')
        env=acceptance.worker_environment();env['PYTHONWARNINGS']='ignore'
        self.assertEqual(actual_worker(frame,env=env)['outcome'],'worker_integrity_failure')
        # Host system site-packages already contains .pth files. -S prevents their
        # processing before this bootstrap can run, regardless of their contents.
        import sysconfig
        pths=sorted({p for base in (Path('/usr/lib'),Path('/usr/lib64'),Path('/usr/local/lib')) for p in base.glob('python*/site-packages/*.pth')})
        self.assertTrue(pths,'isolation regression must run on a host containing .pth files')
        for when in ('before','after'):
            injection='import types;a.sys.modules["synthetic_unregistered"]=types.SimpleNamespace(__file__="/tmp/unregistered.py");'
            if when=='before':code=BOOTSTRAP.replace('raise SystemExit',injection+'raise SystemExit')
            else:
                code=BOOTSTRAP.replace('raise SystemExit','original=a.evaluate_payload\ndef injected(*args):\n r=original(*args)\n '+injection+'\n return r\na.evaluate_payload=injected\nraise SystemExit')
            self.assertEqual(actual_worker(frame,bootstrap=code)['outcome'],'worker_integrity_failure')

    def test_no_site_prevents_pth_processing_in_synthetic_installation(self):
        # A disposable Python 3.12 prefix provides an active .pth canary without
        # modifying the host installation. The control proves it would be processed.
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            prefix=Path(d);(prefix/'bin').mkdir();exe=prefix/'bin/python3.12';exe.symlink_to(sys.executable)
            (prefix/'pyvenv.cfg').write_text('home = '+str(Path(sys.executable).parent)+'\ninclude-system-site-packages = true\n')
            site=prefix/'lib/python3.12/site-packages';site.mkdir(parents=True);marker=prefix/'pth-processed'
            (site/'canary.pth').write_text('import pathlib; pathlib.Path('+repr(str(marker))+').write_text("processed")\n')
            control=subprocess.run([str(exe),'-s','-B','-P','-c','pass'],env=acceptance.worker_environment(),capture_output=True)
            self.assertEqual(control.returncode,0);self.assertTrue(marker.is_file());marker.unlink()
            p=b'null';h=header(p,oracle('case_contract','ENTRY_ENVELOPE','compute'))
            result=actual_worker(acceptance.encode_transport(h,p),executable=str(exe))
            self.assertEqual(result['outcome'],'pass');self.assertEqual(result['execution']['flags']['no_site'],1);self.assertFalse(marker.exists())

    def test_family_dispatch_witnesses_disjoint_semantic(self):
        taxonomy=json.loads((ROOT/'paper01_static/rejection_contract.json').read_text());families=acceptance.coverage_contract()['invalid'];rows,found=registered_witnesses()
        expected={(f,*identity) for f,ids in taxonomy['invalid_family_identities'].items() for identity in ids}
        self.assertEqual({(r['family'],r['stage'],r['code']) for r in rows},expected)
        identities=[tuple(i) for ids in taxonomy['invalid_family_identities'].values() for i in ids];self.assertEqual(len(identities),len(set(identities)))
        grammar={'ARRAY','OBJECT','EXACT_TYPE','REQUIRED_KEYS','UNKNOWN_KEYS','UNIQUE_ARRAY','INTEGER_RANGE'}
        reports=[]
        for row in rows:
            with self.subTest(family=row['family'],identity=(row['stage'],row['code'])):
                entry,payload,case_id=found[row['candidate']];self.assertIn(entry,families[row['family']]['entry_points'])
                if int(row['family'][-2:])>=4:self.assertNotIn(row['code'],grammar)
                o=oracle(row['stage'],row['code'],entry);acceptance.validate_oracle(o,row['family'])
                result=acceptance.evaluate_payload(payload,oracle=o,expected_case_id=case_id)
                self.assertEqual((result['outcome'],result['stage'],result['code'],result['calls']),('pass',row['stage'],row['code'],{'observer':0,'metric':0}))
                reports.append({**row,'location':result['location'],'calls':result['calls']})
        EVIDENCE.mkdir(exist_ok=True);(EVIDENCE/'family-witnesses.json').write_text(canonical_json(reports))

    def test_case_id_dispatch_uses_inventory_file_stem(self):
        c=load(1);r=acceptance.evaluate_payload(canonical_json(c).encode(),oracle=oracle('case_contract','CASE_ID_DIFFERS_FROM_FILE_STEM'),expected_case_id='different')
        self.assertEqual((r['outcome'],r['code'],r['calls']),('pass','CASE_ID_DIFFERS_FROM_FILE_STEM',{'observer':0,'metric':0}))

    def test_mandatory_targets_exact_sets_and_duplicates_refused(self):
        c=acceptance.coverage_contract();rows=[]
        for f,v in c['focused'].items():rows.extend({'kind':'focused','family':f,'mandatory_targets':list(reversed(v['mandatory_targets']))} for _ in range(v['count']))
        mechanisms=list(c['focused'])[:3];targets=sorted(set(c['composite']['mandatory_targets']).union(*(c['focused'][f]['mandatory_targets'] for f in mechanisms)))
        rows.extend({'kind':'composite','family':'composite','mechanisms':mechanisms,'mandatory_targets':list(reversed(targets))} for _ in range(6));rows.extend({'kind':'invalid','family':f} for f in c['invalid'])
        acceptance.validate_allocation(rows)
        rows[0]['mandatory_targets'].append(rows[0]['mandatory_targets'][0])
        with self.assertRaises(acceptance.IntegrityFailure):acceptance.validate_allocation(rows)
        with self.assertRaises(acceptance.IntegrityFailure):acceptance.validate_targets({},['/x','/x'])

    def test_scope_and_required_fields_anchored_to_frozen_commit(self):
        candidate=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
        record={k:None for k in candidate['required_record_fields']};record.update(status='frozen',operator_approval=True,utc_timestamp='2026-10-01T00:00:00Z',freeze_identity={'commit':'1'*40,'tree':'2'*40},file_hashes={})
        frozen=canonical_json(candidate).encode();calls=[]
        def git(args,**kw):
            calls.append(args)
            return SimpleNamespace(returncode=0,stdout='2'*40+'\n' if args[1]=='rev-parse' else frozen)
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            checkout=Path(d)/'checkout';declaration=checkout/acceptance.INSTRUMENT/'FREEZE_CANDIDATE_MANIFEST.json';declaration.parent.mkdir(parents=True);reduced=deepcopy(candidate);reduced['frozen_scope']=[];reduced['file_hashes']={};reduced['required_record_fields'].append('extra');declaration.write_text(canonical_json(reduced))
            path=Path(d)/'record';path.write_text(canonical_json(record));path.with_name('record.sha256').write_text(acceptance.sha(path.read_bytes()))
            with patch.object(acceptance.subprocess,'run',git):
                with self.assertRaisesRegex(acceptance.IntegrityFailure,'scope'):acceptance.verify_record(path,checkout=checkout)
            self.assertIn(['git','show','1'*40+':'+acceptance.INSTRUMENT+'/FREEZE_CANDIDATE_MANIFEST.json'],calls)
            # A reduced declaration in the working tree is never consulted.
            record['file_hashes']=candidate['file_hashes'];record['extra']=True
            path.write_text(canonical_json(record));path.with_name('record.sha256').write_text(acceptance.sha(path.read_bytes()))
            with patch.object(acceptance.subprocess,'run',git):
                with self.assertRaisesRegex(acceptance.IntegrityFailure,'field set'):acceptance.verify_record(path,checkout=checkout)

    def test_schema_uniqueness_and_verbatim_extract(self):
        schema=(ROOT/'fixtures/observer_cases/SCHEMA.md').read_text();self.assertEqual(schema.count('## Bounded input and entry-point envelopes'),1);self.assertIn(schema,(ROOT/'holdout_author_materials/protocol_extracts.md').read_text())

    def test_runner_constraints_equal_sealed_material_tables(self):
        brief=(ROOT/'holdout_author_materials/coverage_and_rejection_contract.md').read_text();c=acceptance.coverage_contract();taxonomy=json.loads((ROOT/'paper01_static/rejection_contract.json').read_text())
        expected_invalid=['| '+ ' | '.join([f,str(v['count']),', '.join(v['entry_points']),'; '.join(stage+'/'+code for stage,code in taxonomy['invalid_family_identities'][f])])+' |' for f,v in c['invalid'].items()]
        expected_focused=['| '+ ' | '.join([f,str(v['count']),'; '.join(v['mandatory_targets'])])+' |' for f,v in c['focused'].items()]
        actual_invalid=[line for line in brief.splitlines() if line.startswith('| invalid_') and len(line.split(' | '))==4]
        actual_focused=[line for line in brief.splitlines() if line.startswith('| ') and line.split(' | ')[0][2:] in c['focused'] and len(line.split(' | '))==3 and ' | /' in line]
        self.assertEqual(actual_invalid,expected_invalid);self.assertEqual(actual_focused,expected_focused)
        statements=['exact sets','duplicates are refused','union','empty root pointer','8 MiB (8388608 bytes)','64 KiB (65536 bytes)','four-byte unsigned big-endian','six composites','exactly one','at least three distinct','no extra files or symlinks','all sealed files are referenced','zero recorded function calls','10-second timeout','stage and code gate']
        for statement in statements:self.assertIn(statement.lower(),brief.lower())
        composite=c['composite'];self.assertIn('; '.join(composite['mandatory_targets']),brief);self.assertEqual(composite['count'],6);self.assertEqual(composite['minimum_mechanisms'],3)
        self.assertEqual(acceptance.MAX_PANEL_FILE_BYTES,8388608);self.assertEqual(acceptance.MAX_TRANSPORT_HEADER_BYTES,65536)

    def test_verify_panel_refuses_file_above_cap_before_parsing(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            panel=Path(d);p=panel/'inventory.json';p.write_bytes(b' '*(acceptance.MAX_PANEL_FILE_BYTES+1))
            with self.assertRaisesRegex(acceptance.IntegrityFailure,'8 MiB cap'):acceptance.verify_panel(panel)
            # Same check applies to payloads/sidecars in the sealed file loop.
            payload=panel/'payload';payload.write_bytes(b'x'*(acceptance.MAX_PANEL_FILE_BYTES+1))
            data={'schema_version':'paper01_sealed_panel_v2','files':{'payload':acceptance.sha(payload.read_bytes())},'cases':[{}],'provenance':'synthetic development cap regression','blindness':True}
            p.write_text(canonical_json(data));(panel/'inventory.json.sha256').write_text(acceptance.sha(p.read_bytes()))
            with self.assertRaisesRegex(acceptance.IntegrityFailure,'8 MiB cap'):acceptance.verify_panel(panel)

    def test_escaped_identifiers_locations_resolve_through_dispatch(self):
        def rename(case):
            ids={case['case_id']}
            ids.update(case['truth']['owner_classes']);ids.update(case['truth']['addresses'])
            for b in case['blocks']:
                if 'id' in b:ids.add(b['id'])
                for t in b['transactions']:
                    ids.add(t['id']);ids.update(o['script_id'] for o in t['outputs'])
            ids.update(case['cohort'].get('alternate_cohorts',{}));ids.update(case['reporting']['named_checkpoints'])
            mapping={v:'renamed/~'+v for v in ids}
            def visit(v):
                if type(v) is dict:return {(k if k=='bootstrap' and 'receipts' in v and ('t_E' in v or 'enrollment_cutoff' in v) else visit(k)):deepcopy(child) if k=='purpose' else visit(child) for k,child in v.items()}
                if type(v) is list:return [visit(child) for child in v]
                if type(v) is str:
                    if ':' in v and v.rsplit(':',1)[0] in mapping:
                        tx,index=v.rsplit(':',1);return mapping[tx]+':'+index
                    return mapping.get(v,v)
                return v
            return visit(case)
        def resolves(value,location):
            self.assertTrue(location=='' or location.startswith('/'),location)
            if location=='':return
            import re
            self.assertIsNone(re.search(r'~(?![01])',location),location)
            segments=[s.replace('~1','/').replace('~0','~') for s in location[1:].split('/')]
            node=value
            for index,key in enumerate(segments):
                if type(node) is dict:
                    if key not in node:
                        self.assertEqual(index,len(segments)-1,location);return # missing final member, parent exists
                    node=node[key]
                else:
                    self.assertIsInstance(node,list,location);self.assertTrue(key.isdecimal(),location);node=node[int(key)]
        checked=0;dynamic=[]
        for number in (1,13,16,25):
            c=rename(load(number))
            # Ensure renamed companions still evaluate, independent of mutants.
            from paper01_static.conformance import check_case
            self.assertEqual(check_case(c)[1],[])
            for entry in ('check_case','compute'):
                base=c if entry=='check_case' else remove_expectations(c)
                for path,value in list(walk(base)):
                    for op in (['type','delete'] if path else ['null']):
                        v=mutate(base,path,op)
                        r=acceptance.evaluate_payload(canonical_json(v).encode(),oracle={'entry_point':entry,'expected_stage':'unused','expected_code':'UNUSED','location':''},expected_case_id=c['case_id'])
                        if r['outcome']=='wrong_rejection':
                            self.assertEqual(r['calls'],{'observer':0,'metric':0});resolves(v,r['location']);checked+=1
                            if '~0' in r['location'] or '~1' in r['location']:dynamic.append(r['location'])
                        else:self.assertIn(r['outcome'],('invalid_accepted',),r)
                # Semantic locations for identifier-bearing maps and checkpoint labels.
                first=next(iter(base['cohort']['enrollment_slots']));v=deepcopy(base);v['cohort']['enrollment_slots'][first]['vout']=99
                r=acceptance.evaluate_payload(canonical_json(v).encode(),oracle=oracle('cohort_structure','ENROLLMENT_IS_NOT_FIRST_OUTPUT_SLOT',entry),expected_case_id=c['case_id'])
                self.assertEqual(r['outcome'],'pass');resolves(v,r['location']);dynamic.append(r['location']);checked+=1
            # Malformed envelope member must point to the actual member.
            v=remove_expectations(c);v['reporting']=[]
            r=acceptance.evaluate_payload(canonical_json(v).encode(),oracle=oracle('case_contract','ENTRY_ENVELOPE','compute'))
            self.assertEqual(r['location'],'/reporting');resolves(v,r['location'])
        self.assertGreater(checked,1000);self.assertTrue(dynamic)
        (EVIDENCE/'pointer-witnesses.json').write_text(canonical_json({'checked':checked,'escaped_locations':sorted(set(dynamic)),'fixtures':[1,13,16,25]}))
