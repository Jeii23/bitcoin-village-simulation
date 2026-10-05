"""O17 counterexamples, fixed-seed enrollment graphs and synthetic acceptance panels."""
from copy import deepcopy
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from paper01_static import compute, export_blocks, validate_ownership, certify_protocol_enrollment, canonical_json
from paper01_static import acceptance, evaluate, observers, metrics
from paper01_static.conformance import check_case, remove_expectations, report
from paper01_static.rejection import Paper01Rejection, strict_loads
from tests.test_instrument import load


def oracle(stage,code,entry='check_case'):
    return {'entry_point':entry,'primary_invariant':code,'location':'/synthetic',
            'expected_stage':stage,'expected_code':code,'acceptance_rule':'controlled_rejection_before_evaluation_no_report',
            'valid_companion_or_minimal_change':'one explicitly described synthetic mutation of the valid companion'}


def generated_enrollment(seed):
    """Independent graph generator: random receipt schedules, no observer-derived labels."""
    rng=random.Random(seed); count=rng.randint(1,4); boot_count=rng.randint(1,4)
    source_outs=[{'vout':i,'address':f'source_{seed}_{i}','script_id':f'script_source_{seed}_{i}','script_type':'P2WPKH','value_sats':10000+rng.randrange(1000)} for i in range(count+1)]
    cb={'id':f'genesis_{seed}','coinbase':True,'inputs':[],'outputs':source_outs}
    truth={'owner_classes':{'actor':'actor','source':'source'},'addresses':{},'outputs':{},'transactions':{cb['id']:{'payer':None}}}
    for o in source_outs:
        truth['addresses'][o['address']]={'owner':'source','purpose':['source']};truth['outputs'][f'{cb["id"]}:{o["vout"]}']={'owner':'source','purpose':'source'}
    boot={'id':f'bootstrap_{seed}','coinbase':False,'inputs':[{'transaction':cb['id'],'vout':0}],
          'outputs':[{'vout':i,'address':f'boot_{seed}_{i}','script_id':f'script_boot_{seed}_{i}','script_type':'P2WPKH','value_sats':1000+rng.randrange(100)} for i in range(boot_count)]}
    txs=[cb,boot];receipts=[]
    for i in range(count):
        address=f'receipt_{seed}_{i}';txid=f'credit_{seed}_{i}'
        txs.append({'id':txid,'coinbase':False,'inputs':[{'transaction':cb['id'],'vout':i+1}],
                    'outputs':[{'vout':0,'address':address,'script_id':'script_'+address,'script_type':'P2WPKH','value_sats':9000+rng.randrange(100)}]})
    end={'id':f'end_{seed}','coinbase':False,'inputs':[{'transaction':boot['id'],'vout':0}],
         'outputs':[{'vout':0,'address':f'change_{seed}','script_id':f'script_change_{seed}','script_type':'P2WPKH','value_sats':900}]}
    txs.append(end); blocks=[];height=0
    for tx in txs:
        if blocks and rng.choice([True,False]):blocks[-1]['transactions'].append(tx)
        else:blocks.append({'height':height,'transactions':[tx]});height+=1
    slots={}; bootstrap=[]; receipt_nodes=[]
    for b in blocks:
        for pos,tx in enumerate(b['transactions']):
            if tx is cb:continue
            purpose='bootstrap' if tx is boot else 'change' if tx is end else 'receipt'
            truth['transactions'][tx['id']]={'payer':'actor' if tx is end else 'source'}
            for out in tx['outputs']:
                a=out['address'];truth['addresses'][a]={'owner':'actor','purpose':[purpose]};truth['outputs'][f'{tx["id"]}:{out["vout"]}']={'owner':'actor','purpose':purpose}
                if purpose=='change':continue
                slots[a]={'block_height':b['height'],'in_block_position':pos,'transaction':tx['id'],'vout':out['vout']}
                (bootstrap if purpose=='bootstrap' else receipt_nodes).append(a)
                if purpose=='receipt':receipts.append({'actor':'actor','address':a,'scheduled_slot':deepcopy(slots[a]),'source_outpoint':deepcopy(tx['inputs'][0]),'committed':True,'unconditional':True})
    baseline_index=rng.randrange(1,len(txs)-1);baseline=txs[baseline_index]
    cutoff=txs[-2]
    if seed%3==0:baseline=cutoff # t_E = t0, also t0 immediately precedes T
    height_by_id={t['id']:b['height'] for b in blocks for t in b['transactions']}
    before={o['address'] for tx in txs[:txs.index(baseline)+1] for o in tx['outputs']}
    cohort={'kind':'protocol_enrollment','actors':{'actor':bootstrap+receipt_nodes},'baseline_after_transaction':baseline['id'],
            'conceptual_future_addresses':sorted(set(bootstrap+receipt_nodes)-before),'enrollment_slots':slots,
            'enrollment_manifest':{'bootstrap':{'actor':bootstrap},'receipts':receipts,
                't_E':{'after_transaction':cutoff['id'],'height':height_by_id[cutoff['id']]},'T':{'after_transaction':end['id'],'height':height_by_id[end['id']]}}}
    return {'blocks':blocks,'truth':truth,'cohort':cohort,'reporting':{'b3':bool(seed%2),'named_checkpoints':{'credit_partitions':cutoff['id']}}}


class Regressions(unittest.TestCase):
    def assert_rejected(self, callable_,stage,code):
        calls=[]
        def profile(frame,event,arg):
            if event=='call' and frame.f_globals.get('__name__') in {'paper01_static.observers','paper01_static.metrics'}:calls.append(frame.f_code.co_name)
        old=sys.getprofile();sys.setprofile(profile)
        try:
            with self.assertRaises(Paper01Rejection) as caught:callable_()
        finally:sys.setprofile(old)
        self.assertEqual((caught.exception.stage,caught.exception.code),(stage,code));self.assertIsInstance(caught.exception.location,str);self.assertEqual(calls,[])

    def test_bootstrap_after_cutoff(self):
        i=remove_expectations(load(25));m=i['cohort']['enrollment_manifest'];m['t_E']={'after_transaction':'cb','height':0}
        self.assert_rejected(lambda:compute(**i),'protocol_enrollment','BOOTSTRAP_BY_ENROLLMENT_CUTOFF')

    def test_final_partition_object(self):
        c=load(1);c['expectations']['final_partitions']['H_std']={}
        self.assert_rejected(lambda:check_case(c),'case_contract','ARRAY')

    def test_eligible_actors_object(self):
        c=load(1);c['expectations']['metrics']['H_std']['eligible_actors']={}
        self.assert_rejected(lambda:check_case(c),'case_contract','ARRAY')

    def test_cohort_string_array(self):
        i=remove_expectations(load(25));i['cohort']['actors']['A']='abef'
        self.assert_rejected(lambda:compute(**i),'cohort_structure','ARRAY')

    def test_boolean_slot(self):
        i=remove_expectations(load(25));i['cohort']['enrollment_slots']['a']['vout']=False
        self.assert_rejected(lambda:compute(**i),'cohort_structure','EXACT_TYPE')

    def test_reversed_blocks(self):
        i=remove_expectations(load(25));i['blocks'].reverse()
        self.assert_rejected(lambda:compute(**i),'public_history','BLOCKS_ASCENDING')

    def test_certification_bound_to_truth(self):
        i=remove_expectations(load(25));p=export_blocks(i['blocks']);v=validate_ownership(p,i['truth'],i['cohort'])
        other=deepcopy(i['truth']['addresses']);other['f']['precommitted']=False
        self.assert_rejected(lambda:certify_protocol_enrollment(p,v,other),'protocol_enrollment','CERTIFICATION_TRUTH_BINDING')
        i['truth']['addresses']['f']['precommitted']=False
        self.assertEqual(certify_protocol_enrollment(p,v).validation_level,'protocol_enrollment')

    def test_arbitrary_set_certification(self):
        i=remove_expectations(load(25));i['cohort']['kind']='arbitrary_set_arithmetic';i['cohort'].pop('enrollment_manifest')
        p=export_blocks(i['blocks']);v=validate_ownership(p,i['truth'],i['cohort'])
        self.assert_rejected(lambda:certify_protocol_enrollment(p,v),'protocol_enrollment','CERTIFICATION_KIND')

    def test_alternate_metrics_collision(self):
        i=remove_expectations(load(13));i['cohort']['alternate_cohorts']['metrics']=i['cohort']['alternate_cohorts'].pop('unreachable_view')
        self.assert_rejected(lambda:compute(**i),'reporting','REPORT_LABEL_COLLISION')

    def test_baseline_before_T(self):
        i=remove_expectations(load(25));i['cohort']['baseline_after_transaction']='t';i['cohort']['conceptual_future_addresses']=[]
        self.assert_rejected(lambda:compute(**i),'protocol_enrollment','BASELINE_BEFORE_END')

    def test_t0_after_cutoff_is_allowed(self):
        i=remove_expectations(load(25));i['cohort']['baseline_after_transaction']='receipt1';i['cohort']['conceptual_future_addresses']=[]
        # Strictly earlier t_E than t0, with bootstrap already visible and no receipts in this subset.
        i['cohort']['actors']={'A':['a','b'],'B':['g','h']};i['cohort']['enrollment_slots']={a:v for a,v in i['cohort']['enrollment_slots'].items() if a in {'a','b','g','h'}}
        i['cohort']['enrollment_manifest']['receipts']=[];i['cohort']['enrollment_manifest']['t_E']={'after_transaction':'bootstrap','height':1}
        self.assertEqual(compute(**i)['expectations']['validation']['level'],'protocol_enrollment')

    def test_numeric_expectation_remains_mismatch(self):
        c=load(1);c['expectations']['metrics']['H_std']['TP']=999
        self.assertTrue(check_case(c)[1])

    def test_strict_json(self):
        for value,code in [(b'\xff','UTF8'),(b'{"x":1,"x":2}','DUPLICATE_KEY'),(b'{"x":NaN}','NONFINITE'),(b'{"x":Infinity}','NONFINITE'),(b'{"x":1e999}','NONFINITE'),(b'"\\ud800"','UNICODE_SCALAR'),(b'{','JSON_SYNTAX')]:
            self.assert_rejected(lambda:strict_loads(value),'json_input',code)

    def test_120_generated_enrollment_graphs_and_mutations(self):
        for seed in range(702000,702120):
            with self.subTest(seed=seed):
                i=generated_enrollment(seed);a=compute(**i);self.assertEqual(canonical_json(a),canonical_json(compute(**i)))
                for mutation,stage,code in [
                    (lambda x:x['cohort']['actors'].update(actor='bad'),'cohort_structure','ARRAY'),
                    (lambda x:next(iter(x['cohort']['enrollment_slots'].values())).update(vout=True),'cohort_structure','EXACT_TYPE'),
                    (lambda x:x['reporting']['named_checkpoints'].update(metrics=x['cohort']['baseline_after_transaction']),'reporting','REPORT_LABEL_COLLISION'),
                    (lambda x:x['cohort']['enrollment_manifest']['receipts'][0].update(unconditional=False),'protocol_enrollment','RECEIPT_COMMITMENT')]:
                    bad=deepcopy(i);mutation(bad);self.assert_rejected(lambda:compute(**bad),stage,code)
                if len(i['blocks'])>1:
                    i['blocks'].reverse();self.assert_rejected(lambda:compute(**i),'public_history','BLOCKS_ASCENDING')

    def test_recursive_container_type_mutations(self):
        cases=[load(13),load(25)]
        self.generated_container_mutations=0
        def containers(value,path=()):
            if type(value) in (dict,list):
                yield path
                children=sorted(value.items()) if type(value) is dict else enumerate(value)
                for k,child in children:yield from containers(child,path+(k,))
        for original in cases:
            for path in containers(original):
                if not path:continue
                with self.subTest(case=original['case_id'],path=path):
                    bad=deepcopy(original);parent=bad
                    for k in path[:-1]:parent=parent[k]
                    parent[path[-1]]=None
                    calls=[]
                    def profile(frame,event,arg):
                        if event=='call' and frame.f_globals.get('__name__') in {'paper01_static.observers','paper01_static.metrics'}:calls.append(frame.f_code.co_name)
                    old=sys.getprofile();sys.setprofile(profile)
                    try:
                        with self.assertRaises(Paper01Rejection) as caught:check_case(bad)
                    finally:sys.setprofile(old)
                    self.assertTrue(caught.exception.code);self.assertEqual(calls,[])
                    self.generated_container_mutations+=1


    def test_hash_seed_report_bytes(self):
        outputs=[]
        code='import sys;sys.path[:]=%r;from paper01_static.conformance import report;from paper01_static.public import canonical_json;print(canonical_json(report()),end="")'%acceptance.worker_roots()
        for seed in ('0','1','random'):
            env=acceptance.worker_environment();env['PYTHONHASHSEED']=seed
            with tempfile.TemporaryDirectory() as cache:
                outputs.append(subprocess.check_output([sys.executable,*acceptance.WORKER_FLAGS,'-X','pycache_prefix='+cache,'-c',code],env=env))
        self.assertEqual(outputs[0],outputs[1]);self.assertEqual(outputs[1],outputs[2]);self.assertEqual(json.loads(outputs[0])['mismatch_count'],0)


# Test subprocess harness is confined to test source. It never enables the production runner.
SYNTHETIC_WORKER='from paper01_static.acceptance import evaluate_payload,read_transport;from paper01_static.public import canonical_json;import sys;r,p=read_transport(sys.stdin.buffer);print(canonical_json(evaluate_payload(p,r["golden"],r["oracle"],r["expected_case_id"])),end="")'


class SyntheticPanels(unittest.TestCase):
    def panel(self,p,invalid=False,wrong=False,mismatch=False):
        c=load(1);c['case_id']='synthetic';c['status']='holdout'
        if invalid:
            c['expectations']['final_partitions']['H_std']={};payload=c
            target=oracle('case_contract','EXACT_TYPE' if wrong else 'ARRAY');kind='invalid';targetname='rejection.json'
        else:
            payload=deepcopy(c);payload.pop('expectations')
            for b in payload['blocks']:
                for t in b['transactions']:t.pop('expectation')
            target={'expectations':c['expectations'],'annotations':{t['id']:t['expectation'] for b in c['blocks'] for t in b['transactions']}}
            if mismatch:target['expectations']['metrics']['H_std']['TP']=999
            kind='focused';targetname='golden.json'
        for name,data in [('payload.json',payload),(targetname,target)]: (p/name).write_text(canonical_json(data))
        row={'case_id':'synthetic','kind':kind,'family':'invalid_03' if invalid else 'CIOH','payload':'payload.json','oracle' if invalid else 'golden':targetname}
        if not invalid:row['mandatory_targets']=acceptance.coverage_contract()['focused']['CIOH']['mandatory_targets']
        inv={'schema_version':'paper01_sealed_panel_v2','files':{name:acceptance.sha((p/name).read_bytes()) for name in ('payload.json',targetname)},'cases':[row],'provenance':'synthetic unittest panel; never acceptance holdout','blindness':True}
        (p/'inventory.json').write_text(canonical_json(inv));(p/'inventory.json.sha256').write_text(acceptance.sha((p/'inventory.json').read_bytes())+'\n')
        return row

    def synthetic_run(self,**kwargs):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            p=Path(tmp);row=self.panel(p,**kwargs)
            with patch.object(acceptance,'validate_allocation'):acceptance.verify_panel(p)
            return acceptance.subprocess_case(p,row,2,freeze_record='/tmp/SYNTHETIC-NO-FREEZE',command=[sys.executable,'-B','-s','-c',SYNTHETIC_WORKER])

    def test_valid_pass(self):self.assertEqual(self.synthetic_run()['outcome'],'pass')
    def test_valid_mismatch(self):self.assertEqual(self.synthetic_run(mismatch=True)['outcome'],'valid_mismatch')
    def test_intended_rejection(self):
        r=self.synthetic_run(invalid=True);self.assertEqual(r['outcome'],'pass');self.assertEqual(r['calls'],{'observer':0,'metric':0});self.assertFalse(r['report_produced'])
    def test_wrong_code_rejection(self):self.assertEqual(self.synthetic_run(invalid=True,wrong=True)['outcome'],'wrong_rejection')
    def test_uncontrolled_exception(self):
        with patch('paper01_static.conformance.check_case',side_effect=RuntimeError('synthetic defect')):
            r=acceptance.evaluate_payload(canonical_json(load(1)).encode(),oracle=oracle('case_contract','ARRAY'))
        self.assertEqual(r['outcome'],'uncontrolled_exception')
    def test_observer_before_rejection(self):
        def bad(case,file_stem=None,**kwargs):
            observers.h_std(export_blocks(remove_expectations(load(1))['blocks']))
            raise Paper01Rejection('case_contract','ARRAY','/synthetic','late detection')
        with patch('paper01_static.conformance.check_case',bad):r=acceptance.evaluate_payload(canonical_json(load(1)).encode(),oracle=oracle('case_contract','ARRAY'))
        self.assertEqual(r['outcome'],'evaluation_before_rejection');self.assertGreater(r['calls']['observer'],0)
    def test_timeout_and_crash(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            p=Path(tmp);row=self.panel(p)
            for command,outcome in [('import time;time.sleep(1)','timeout'),('import os;os._exit(7)','crash')]:
                self.assertEqual(acceptance.subprocess_case(p,row,.05,command=[sys.executable,'-c',command])['outcome'],outcome)
    def test_tampered_inventory_and_seal(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            p=Path(tmp);self.panel(p);(p/'payload.json').write_text('{}')
            with self.assertRaises(acceptance.IntegrityFailure):acceptance.verify_panel(p)
            self.panel(p);(p/'inventory.json').write_text('{}')
            with self.assertRaises(acceptance.IntegrityFailure):acceptance.verify_panel(p)
    def test_draft_record_refusal_and_worker_refusal(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            p=Path(tmp)/'record.json';p.write_text(canonical_json({'status':'draft'}));p.with_name(p.name+'.sha256').write_text(acceptance.sha(p.read_bytes()))
            with self.assertRaises(PermissionError):acceptance.verify_record(p)
        with tempfile.TemporaryDirectory() as cache:
            code='import sys;sys.path[:]=%r;from paper01_static.acceptance import main;raise SystemExit(main(["--worker"]))'%acceptance.worker_roots()
            r=subprocess.run([sys.executable,*acceptance.WORKER_FLAGS,'-X','pycache_prefix='+cache,'-c',code],input='{}',capture_output=True,text=True,env=acceptance.worker_environment())
        self.assertEqual(r.returncode,0);self.assertEqual(json.loads(r.stdout)['outcome'],'transport_failure')
    def test_frozen_hash_gate_with_synthetic_record(self):
        from types import SimpleNamespace
        repo=acceptance.REPOSITORY;prefix=acceptance.INSTRUMENT
        candidate=json.loads((repo/prefix/'FREEZE_CANDIDATE_MANIFEST.json').read_bytes())
        names=set(candidate.get('frozen_scope',candidate['file_hashes']))
        synthetic={'status':'frozen','operator_approval':True,'utc_timestamp':'2026-10-01T00:00:00Z','freeze_identity':{'commit':'1'*40,'tree':'2'*40},
                   'interpreter':{'synthetic':True},'file_hashes':{n:acceptance.sha((repo/n).read_bytes()) for n in names},
                   'strict_json':'utf8_duplicate_keys_nonfinite_surrogates_rejected_exact_types_rationals','case_timeout_seconds':10,'panel_counts':{'valid':30,'invalid':12},'manifest_version':'paper01_observer_freeze_record_v3','diagnostic_environment':{'synthetic':True},'worker_sys_path':['stdlib','stdlib/lib-dynload',prefix]}
        def git(args,**kwargs):
            if args[1]=='rev-parse':return SimpleNamespace(returncode=0,stdout='2'*40+'\n')
            if args[-1].endswith('/FREEZE_CANDIDATE_MANIFEST.json'):
                pinned=dict(candidate,interpreter={'synthetic':True})
                return SimpleNamespace(returncode=0,stdout=canonical_json(pinned).encode())
            return SimpleNamespace(returncode=0,stdout=(repo/args[-1].split(':',1)[1]).read_bytes())
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            p=Path(tmp)/'synthetic-record.json'
            def seal():
                p.write_text(canonical_json(synthetic));p.with_name(p.name+'.sha256').write_text(acceptance.sha(p.read_bytes()))
            seal()
            with patch.object(acceptance,'interpreter_identity',return_value={'synthetic':True}),patch.object(acceptance.subprocess,'run',git),patch.object(acceptance.sys,'flags',SimpleNamespace(**{**{k:getattr(sys.flags,k) for k in dir(sys.flags) if not k.startswith('_')},'no_user_site':True})),patch.dict(os.environ,{'PYTHONHASHSEED':'0'}):
                self.assertEqual(acceptance.verify_record(p)['status'],'frozen')
                synthetic['file_hashes'][prefix+'/paper01_static/acceptance.py']='0'*64;seal()
                with self.assertRaisesRegex(acceptance.IntegrityFailure,'checkout hash mismatch'):acceptance.verify_record(p)
                synthetic['file_hashes'].pop(prefix+'/paper01_static/acceptance.py');seal()
                with self.assertRaisesRegex(acceptance.IntegrityFailure,'incomplete'):acceptance.verify_record(p)

    def test_full_runner_synthetic_report_and_exit_codes(self):
        original=acceptance.subprocess_case
        def synthetic(*args,**kwargs):
            kwargs['command']=[sys.executable,'-B','-s','-c',SYNTHETIC_WORKER];return original(*args,**kwargs)
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            p=Path(tmp);self.panel(p);record=p/'fake-record'
            # Mock only the freeze gate in this explicitly synthetic unit test; no actual freeze exists.
            with patch.object(acceptance,'assert_clean_freeze_checkout'),patch.object(acceptance,'verify_record',return_value={'case_timeout_seconds':2,'freeze_identity':{'synthetic':True},'panel_counts':{'valid':1,'invalid':0}}),patch.object(acceptance,'subprocess_case',synthetic),patch.object(acceptance,'validate_allocation'):
                record.write_text('synthetic record')
                # Record is separate from sealed panel.
                panel=p/'panel';panel.mkdir();self.panel(panel)
                self.assertEqual(acceptance.run_panel(panel,record,p/'pass-report.json'),0)
                self.panel(panel,mismatch=True);self.assertEqual(acceptance.run_panel(panel,record,p/'fail-report.json'),1)
        with patch.object(acceptance,'run_panel',side_effect=PermissionError('draft')):self.assertEqual(acceptance.main(['--panel','/tmp/p','--freeze-record','/tmp/f','--report','/tmp/r']),2)
        with patch.object(acceptance,'run_panel',side_effect=acceptance.IntegrityFailure('tamper')):self.assertEqual(acceptance.main(['--panel','/tmp/p','--freeze-record','/tmp/f','--report','/tmp/r']),3)
