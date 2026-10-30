"""O23 regressions F1–F5; full unmocked mode verification is also required at review."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from paper01_static import acceptance, evidence
from paper01_static.public import canonical_json
from tests.test_o22 import synthetic_reproduction

ROOT=Path(__file__).resolve().parents[1]


class O23Regressions(unittest.TestCase):
    def test_F1_generate_and_reproduction_paths_identical(self):
        """Real evidence_objects, fresh capture and real test summaries in both paths.

        A small real suite supplies independent default/reverse summaries, keeping
        this regression nonrecursive. The reproduction path additionally executes
        the real record verifier (synthetic Git backend only). Neither the evidence
        builder nor startup capture is substituted. STEP 4 additionally exercises
        the complete registered modes, suites and Git backend without substitution.
        """
        code='''import sys
sys.path[:]=%r
import io,json,unittest
from contextlib import redirect_stdout
from paper01_static import acceptance,commands,evidence
from paper01_static.public import canonical_json
from tests import test_instrument
from tests.test_o22 import synthetic_reproduction
unittest.defaultTestLoader.discover=lambda *a,**k: unittest.defaultTestLoader.loadTestsFromModule(test_instrument)
with redirect_stdout(io.StringIO()):
 first={'summary':commands.tests(identity={'status':'match','differing_fields':{}}),'artifacts':{}}
 second={'summary':commands.tests(reverse=True,identity={'status':'match','differing_fields':{}}),'artifacts':{}}
if sys.argv[1]=='reproduce':
 with synthetic_reproduction() as (repo,record,dest,runs):
  acceptance.verify_record(record,checkout=repo)
 # This is the extra module responsible for the reviewed command-path mismatch.
 import encodings.ascii
objects,digests=evidence.evidence_objects(first,second,{'status':'match','differing_fields':{}})
print(canonical_json({name:json.loads(objects[name]) for name in ('startup-controls.json','tests-default.json','tests-reverse.json')}),end='')
'''%acceptance.worker_roots()
        outputs=[]
        for mode in ('generate','reproduce'):
            with tempfile.TemporaryDirectory() as cache:
                result=subprocess.run([sys.executable,*acceptance.WORKER_FLAGS,'-X','pycache_prefix='+cache,
                                       '-c',code,mode],env=acceptance.worker_environment(),
                                      cwd=acceptance.REPOSITORY,capture_output=True,timeout=120)
            self.assertEqual(result.returncode,0,result.stderr.decode())
            outputs.append(result.stdout)
        self.assertEqual(outputs[0],outputs[1])
        result=json.loads(outputs[0])
        for order in ('default','reverse'):
            self.assertTrue(result['tests-'+order+'.json']['pass'])
            self.assertEqual(result['tests-'+order+'.json']['tests'],25)
        self.assertTrue(result['startup-controls.json']['modules'])

    def test_F1_all_comparisons_reported_before_refusal(self):
        with synthetic_reproduction(bad_pin=True) as (repo,record,dest,runs):
            with self.assertRaisesRegex(acceptance.IntegrityFailure,'pin mismatch'):
                evidence.reproduce(record,dest)
            result=json.loads((dest/'evidence-comparisons.json').read_text())
            self.assertFalse(result['pass'])
            self.assertEqual(len(result['evidence_comparisons']),3)
            self.assertFalse(result['evidence_comparisons']['synthetic-result.json']['pass'])
            self.assertTrue(result['evidence_comparisons']['test-bundle-default.json']['pass'])
            self.assertTrue(result['evidence_comparisons']['test-bundle-reverse.json']['pass'])
            self.assertFalse((dest/'reproduction.json').exists())

    def test_F1_missing_extra_digest_and_size_all_compared(self):
        data=canonical_json({'sample':42}).encode()
        pin={'sha256':acceptance.sha(data),'size_bytes':len(data)}
        result=evidence.compare_evidence({'good':data,'extra':data,'size':data,'digest':data},
                                        {'good':pin,'missing':pin,'size':dict(pin,size_bytes=1),
                                         'digest':dict(pin,sha256='0'*64)})
        self.assertEqual(set(result),{'good','extra','missing','size','digest'})
        self.assertEqual([name for name,row in result.items() if row['pass']],['good'])

    def test_F2_record_and_live_agree_but_committed_pin_differs_refused(self):
        with synthetic_reproduction() as (repo,record,dest,runs):
            original=acceptance.subprocess.run
            def git(argv,**kwargs):
                result=original(argv,**kwargs)
                if argv[1]=='show' and argv[2].endswith('/FREEZE_CANDIDATE_MANIFEST.json'):
                    candidate=json.loads(result.stdout)
                    candidate['interpreter']={'synthetic':'different frozen pin'}
                    result.stdout=canonical_json(candidate).encode()
                return result
            with patch.object(acceptance.subprocess,'run',side_effect=git):
                with self.assertRaisesRegex(acceptance.IntegrityFailure,'record/frozen candidate/live interpreter'):
                    acceptance.verify_record(record,checkout=repo)
            runs.assert_not_called()
            self.assertFalse(dest.exists())

    def test_F3_current_decision_and_operator_only_records(self):
        m=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
        self.assertEqual(m['decision'],'O31; slice 2R9 pre-freeze determinacy corrections only; no freeze or acceptance claim')
        records=[]
        for name,count in [('PROGRESS.md',1),('docs/research/paper-01-experimental-design.md',2),
                           ('docs/research/paper-01-stage-minus-1-plan.md',1)]:
            lines=[l for l in (acceptance.REPOSITORY/name).read_text().splitlines() if l.startswith('O23 — ')]
            self.assertEqual(len(lines),count)
            records.extend(lines)
        self.assertEqual({acceptance.sha(l.encode()) for l in records},
                         {'b95e97f6d52356ba241dfa346ecbca9e209ab2a81dd6384a4b96af4652581367'})
        for path in (ROOT/'holdout_author_materials').iterdir():
            if path.is_file():self.assertNotIn(records[0],path.read_text())

    def test_F4_runtime_dependency_archives_and_derivation(self):
        p=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())['interpreter_preservation']
        rows=p['dependency_rpms'];self.assertEqual(len(rows),18)
        sums=Path(rows[0]['path']).parent/'SHA256SUMS'
        expected={name.removesuffix('.rpm'):h for h,name in (line.split() for line in sums.read_text().splitlines())}
        self.assertEqual({r['package_nevra']:r['sha256'] for r in rows},expected)
        readme=(ROOT/'README.md').read_text()
        for row in rows:
            path=Path(row['path']);self.assertFalse(path.is_symlink())
            self.assertEqual(path.name,row['package_nevra']+'.rpm')
            self.assertEqual(acceptance.sha(path.read_bytes()),row['sha256'])
            self.assertIn(row['path'],readme)
        for phrase in ('rpm --whatprovides','i686','python3.12-libs','python-pip-wheel','not installed'):
            self.assertIn(phrase,p['dependency_derivation'])
        for phrase in ('Fedora Koji','6d9f90a6','SHA256HEADER','rpm --dump'):
            self.assertIn(phrase,p['dependency_archive_provenance'])
        self.assertIn('disposable Fedora 44 container or host',readme)
        self.assertIn('only when the interpreter identity matches',readme)

    def test_F5_single_new_leaf_and_current_baseline(self):
        m=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
        self.assertEqual(evidence.STORE,Path('/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r9'))
        self.assertEqual(evidence.PREFREEZE_BASELINE,'049bdcd2bdb02b6e4a0c9a6b5e0edb0317f9cba5')
        self.assertEqual(m['evidence_regeneration']['pre_freeze_baseline'],evidence.PREFREEZE_BASELINE)
        for row in m['content_addressed_development_evidence'].values():
            self.assertEqual(Path(row['path']).parent,evidence.STORE)
