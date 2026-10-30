"""O20 regressions F1–F9. Every panel-like object is a development-fixture mutant."""
from copy import deepcopy
import importlib.util
from importlib._bootstrap_external import _code_to_timestamp_pyc
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from paper01_static import acceptance
from paper01_static.public import canonical_json
from tests import support
from tests import test_o17
from tests.test_o19 import actual_worker, header, BOOTSTRAP
from tests.test_o17 import oracle

ROOT=Path(__file__).resolve().parents[1]
REPO=acceptance.REPOSITORY


def registered(name):
    return shlex.split(json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())['commands'][name])


def command(name,*args,cwd=REPO):
    return subprocess.run([*registered(name),*args],cwd=cwd,capture_output=True,timeout=900)


class O20Regressions(unittest.TestCase):
    def test_F1_stale_cache_worker_tests_and_conformance(self):
        if support.CACHE_CHILD:
            self.assertTrue(acceptance.assert_bytecode_controls()['cache_directory_empty']);return
        with tempfile.TemporaryDirectory() as d:
            copy=Path(d)/'checkout';instrument=copy/acceptance.INSTRUMENT
            shutil.copytree(ROOT,instrument,ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copy2(REPO/'PROGRESS.md',copy/'PROGRESS.md')
            (copy/'docs/research').mkdir(parents=True)
            for name in ('paper-01-experimental-design.md','paper-01-stage-minus-1-plan.md'):
                shutil.copy2(REPO/'docs/research'/name,copy/'docs/research'/name)
            (copy/'notes').mkdir()
            for name in ('scientific-review-2026-09-30.md','scientific-review-sources-2026-09-30.json'):
                shutil.copy2(REPO/'notes'/name,copy/'notes'/name)
            (copy/'.git').write_text('gitdir: '+str(REPO/'.git')+'\n')
            source=instrument/'paper01_static/conformance.py'
            original=source.read_text();stat=source.stat()
            malicious=compile(original+'\ndef compare(*args, **kwargs): return []\n',str(source),'exec')
            # Timestamp-valid code, with original source mtime and size.
            cache=source.parent/'__pycache__'/('conformance.'+sys.implementation.cache_tag+'.pyc')
            cache.parent.mkdir();cache.write_bytes(_code_to_timestamp_pyc(malicious,int(stat.st_mtime),stat.st_size))
            # Positive control: the planted cache bypasses comparison without the O20 prefix.
            code='import sys;sys.path[:]=%r;from paper01_static.conformance import compare;print(compare(1,2))'%[str(instrument),*acceptance.worker_roots()[:2]]
            unsafe=subprocess.check_output([sys.executable,*acceptance.WORKER_FLAGS,'-c',code],env=acceptance.worker_environment())
            self.assertEqual(unsafe.strip(),b'[]')
            helper=test_o17.SyntheticPanels();panel=Path(d)/'synthetic';panel.mkdir();row=helper.panel(panel,mismatch=True)
            roots=[*acceptance.worker_roots()[:2],str(instrument)]
            bootstrap=BOOTSTRAP.replace(repr(acceptance.worker_roots()),repr(roots))
            # Actual subprocess_case + actual worker startup/transport/audits; only freeze gate mocked in test bootstrap.
            with patch.object(acceptance,'worker_roots',return_value=roots):
                real=subprocess.run
                def launch(argv,**kw):
                    argv=list(argv);argv[-1]=bootstrap;return real(argv,**kw)
                with patch.object(acceptance.subprocess,'run',launch):
                    result=acceptance.subprocess_case(panel,row,10,freeze_record=Path(d)/'SYNTHETIC-NO-FREEZE')
            self.assertEqual(result['outcome'],'valid_mismatch')
            self.assertTrue(result['execution']['bytecode']['cache_directory_empty'])
            self.assertGreaterEqual(result['execution']['case_wall_seconds'],0)
            self.assertTrue(cache.is_file())
            tests=command('tests','--order-child','--cache-child',cwd=copy)
            self.assertEqual(tests.returncode,0,tests.stderr.decode());self.assertTrue(json.loads(tests.stdout)['pass'])
            conformance=command('conformance',cwd=copy)
            self.assertEqual(conformance.returncode,0,conformance.stderr.decode())
            self.assertEqual(acceptance.sha(conformance.stdout),'35ea700df8da134b871116a901ac9bde1fe05fb2fe873b0413bde60918add200')
            self.assertEqual(source.read_text(),original)

    def test_F1_worker_without_cache_control_refuses(self):
        payload=b'null';frame=acceptance.encode_transport(header(payload,oracle('case_contract','ENTRY_ENVELOPE','compute')),payload)
        run=subprocess.run([sys.executable,*acceptance.WORKER_FLAGS,'-c',BOOTSTRAP],input=frame,env=acceptance.worker_environment(),capture_output=True)
        self.assertEqual(json.loads(run.stdout)['outcome'],'worker_integrity_failure')
        self.assertIn('pycache_prefix',json.loads(run.stdout)['detail'])

    def test_F1_loaded_module_cache_audit(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'existing.pyc';path.write_bytes(b'cache')
            import types
            fake=types.SimpleNamespace(__file__=str(ROOT/'paper01_static/conformance.py'),__spec__=types.SimpleNamespace(cached=str(path),origin=str(ROOT/'paper01_static/conformance.py')))
            with patch.dict(sys.modules,{'synthetic_cache_audit':fake}):
                with self.assertRaisesRegex(acceptance.IntegrityFailure,'existing loaded-module bytecode'):acceptance.loaded_modules()

    def test_F2_default_and_reverse_order_owned_directories(self):
        if support.ORDER_CHILD or support.CACHE_CHILD:
            self.assertTrue(acceptance.assert_bytecode_controls()['cache_directory_empty']);return
        for name in ('test_o18.py','test_o19.py'):
            self.assertNotIn("EVIDENCE=Path('/tmp",(ROOT/'tests'/name).read_text())
        result=command('tests','--reverse','--order-child','--cache-child')
        self.assertEqual(result.returncode,0,result.stderr.decode())
        summary=json.loads(result.stdout);self.assertEqual((summary['failures'],summary['errors']),(0,0));self.assertEqual(summary['order'],'reverse')

    def test_F3_synthetic_pth_independent_of_host_presence(self):
        source=(ROOT/'tests/test_o19.py').read_text()
        self.assertNotIn('self.assertTrue(pths',source)
        # Execute the synthetic installation canary even when no host .pth exists.
        from tests.test_o19 import O19Regressions
        case=O19Regressions('test_no_site_prevents_pth_processing_in_synthetic_installation')
        result=unittest.TestResult();case.run(result);self.assertTrue(result.wasSuccessful(),str(result.errors)+str(result.failures))

    def test_F4_every_registered_command_identical_startup(self):
        manifest=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text());readme=(ROOT/'README.md').read_text()
        for name,value in manifest['commands'].items():
            words=shlex.split(value);self.assertEqual(words[:2],['env','-i'])
            env=dict(w.split('=',1) for w in words[2:8]);self.assertEqual(env,acceptance.worker_environment())
            self.assertEqual(words[8:16],['python3.12',*acceptance.WORKER_FLAGS,'-X','pycache_prefix=/dev/null/paper01-bootstrap',acceptance.INSTRUMENT+'/run_controlled.py'])
            self.assertNotIn('PYTHONPATH',env);self.assertIn(value,readme)
        launcher=(ROOT/'run_controlled.py').read_text();self.assertIn("'pycache_prefix='+cache",launcher);self.assertIn('sys.path[:]',launcher)

    def test_F5_git_independent_of_interpreter_location(self):
        with patch.object(acceptance.sys,'executable','/separate/prefix/bin/python3.12'):
            env=acceptance.worker_environment();self.assertEqual(env['PATH'],'/usr/bin:/bin')
            result=subprocess.run(['git','--version'],env=env,capture_output=True)
            self.assertEqual(result.returncode,0);self.assertTrue(result.stdout.startswith(b'git version'))

    def test_F6_last_frame_refused_before_any_evaluation(self):
        with tempfile.TemporaryDirectory() as d:
            panel=Path(d);helper=test_o17.SyntheticPanels();row=helper.panel(panel)
            inv=json.loads((panel/'inventory.json').read_text())
            last=deepcopy(row);last.update(case_id='last',golden='large-golden.json')
            golden=json.loads((panel/'golden.json').read_text());# The header escapes non-ASCII text, so a sidecar under the 4 MiB parse bound can exceed the header cap.
            golden['padding']='\u00e9'*(acceptance.MAX_TRANSPORT_HEADER_BYTES//6+1)
            data=json.dumps(golden,ensure_ascii=False,separators=(',',':')).encode()
            self.assertLess(len(data),acceptance.MAX_TRANSPORT_HEADER_BYTES);self.assertGreater(len(canonical_json(golden).encode()),acceptance.MAX_TRANSPORT_HEADER_BYTES);(panel/last['golden']).write_bytes(data)
            inv['files'][last['golden']]=acceptance.sha(data);inv['cases'].append(last)
            (panel/'inventory.json').write_text(canonical_json(inv));(panel/'inventory.json.sha256').write_text(acceptance.sha((panel/'inventory.json').read_bytes()))
            with patch.object(acceptance,'validate_allocation'),patch.object(acceptance,'verify_record',return_value={'freeze_identity':{'commit':'1'*40}}),patch.object(acceptance,'assert_clean_freeze_checkout'),patch.object(acceptance,'evaluate_payload') as evaluate,patch.object(acceptance,'subprocess_case') as worker:
                with self.assertRaisesRegex(acceptance.IntegrityFailure,'transport preflight'):acceptance.run_panel(panel,Path(d)/'record',Path(d)/'report')
                evaluate.assert_not_called();worker.assert_not_called()

    def test_F7_schema_status_extract_and_hashes(self):
        schema=(ROOT/'fixtures/observer_cases/SCHEMA.md').read_text();self.assertIn('Status: O31 slice 2R9',schema)
        self.assertIn(support.normative_text(schema),support.normative_text((ROOT/'holdout_author_materials/protocol_extracts.md').read_text()))
        manifest=json.loads((ROOT/'holdout_author_materials/materials_manifest.json').read_text())
        checkout=ROOT.parents[1]
        for name,digest in manifest['files'].items():self.assertEqual(acceptance.sha((checkout/name).read_bytes()),digest)
        for row in manifest['source_sections']:self.assertEqual(acceptance.sha((checkout/row['source']).read_bytes()),row['source_sha256'])

    def test_F8_continuation_excluded_from_frozen_scope(self):
        manifest=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
        self.assertNotIn('PROGRESS.md',manifest['frozen_scope'])
        self.assertFalse(any(p.startswith('docs/research/paper-01-addenda/') for p in manifest['frozen_scope']))
        for name in ('paper-01-experimental-design.md','paper-01-stage-minus-1-plan.md'):
            text=(ROOT.parents[1]/'docs/research'/name).read_text()
            for rule in ('frozen documents are never edited','versioned addenda under docs/research/paper-01-addenda/','new instrument version and fresh blind acceptance','clean checkout of the freeze commit'):self.assertIn(rule,text)

    def test_F8_acceptance_requires_clean_freeze_checkout(self):
        from types import SimpleNamespace
        record={'freeze_identity':{'commit':'1'*40}}
        for head,status in [('2'*40,''),('1'*40,' M frozen')]:
            with patch.object(acceptance.subprocess,'run',side_effect=[SimpleNamespace(returncode=0,stdout=head+'\n'),SimpleNamespace(returncode=0,stdout=status)]):
                with self.assertRaises(acceptance.IntegrityFailure):acceptance.assert_clean_freeze_checkout(record)

    def test_F9_durable_content_addressed_evidence_contract(self):
        manifest=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
        self.assertIn('O15 durable evidence store',manifest['evidence_persistence'])
        self.assertIn('diagnostics.json',manifest['evidence_persistence'])
        for row in manifest['content_addressed_development_evidence'].values():
            self.assertTrue(row['path'].startswith('/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r9/'))
            self.assertTrue(Path(row['path']).name.startswith(row['sha256']))
        self.assertIn('evidence',manifest['commands'])
