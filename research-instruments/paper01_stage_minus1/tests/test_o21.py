"""O21 regressions F1–F5; packet checks distinguish operative rules from history."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import io
import json
from pathlib import Path
import re
import shlex
import unittest
from unittest.mock import patch

from paper01_static import acceptance, commands, evidence
from paper01_static.public import canonical_json
from tests import support

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'holdout_author_materials'
# Phrase-level patterns avoid normative baseline, history, diagnostic and correction rules.
MARKERS={
    r'OPERATOR DECISION': 'A decision-record heading exposes operator deliberations.',
    r'\bO\d+\s*[—–-]\s*\d{4}-\d{2}-\d{2}': 'A dated O-number introduces a verbatim decision record.',
    r'\b(?:PROVISIONAL|OPEN) DECISION': 'Decision-status labels disclose deliberation rather than operative clauses.',
    r'\badvisory\s*:': 'Advisory dispositions identify review history.',
    r'\b(?:analyst|reviewer) (?:review|confirmation|agreement|disposition)': 'Reviewer activity discloses development review history.',
    r'\b(?:NOT APPROVED|APPROVED WITH NON-BLOCKING OBSERVATIONS)': 'These phrases are review dispositions.',
    r'\bfreeze (?:of .*? )?is declined': 'Freeze-decline language is an operator disposition.',
    r'\bslice[- ]*2r?\d*': 'Slice names disclose the implementation chronology.',
    r'\b(?:expected tree|non-frozen baseline|reviewed .*? working tree)': 'Baseline descriptions expose development identities.',
    r'\b[0-9a-f]{40}\b': 'A standalone Git object identity exposes a baseline; source SHA-256 pins remain allowed.',
    r'fix the bootstrap-only crash': 'This phrase exposes a development defect diagnosis.',
    r'\b(?:development mutation witness|tested for exact equality)': 'These phrases claim development verification results.',
    r'\b(?:tests?|conformance|witnesses?) (?:PASS|passed|results?|found)': 'These phrases claim observed verification results.',
    r'\b(?:defect|correction|development) history': 'Explicit retrospective history is excluded from the packet.',
    r'(?:exceed the entire legitimate development corpus|by wide margins|development case identities and all numerical targets|complete old-to-new identity reconciliation|unreachable branch retirement|prospective rejection-contract revision)': 'Retrospective corpus, result and code-change claims are excluded.',
}
PROVENANCE=re.compile(r'<!-- Provenance: (?:Protocol §\d+|SCHEMA v4|O\d+\([^)]*\)).*? -->')


def forbidden(text):
    return [marker for marker in MARKERS if re.search(marker,text,re.I)]


def mismatch():
    candidate=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
    observed=deepcopy(candidate['interpreter']);observed['version']='mocked-mismatch'
    return observed


class O21Regressions(unittest.TestCase):
    def test_F1_packet_rejects_decision_and_history_markers(self):
        for name in ('protocol_extracts.md','coverage_and_rejection_contract.md','materials_manifest.json'):
            self.assertEqual(forbidden((PACKET/name).read_text()),[],name)
        # Positive controls show the detector rejects each forbidden form.
        samples=['OPERATOR DECISION','O21 — 2026-10-04','PROVISIONAL DECISION','advisory:',
                 'analyst review','NOT APPROVED','freeze is declined','slice 2R6','expected tree',
                 '1'*40,'fix the bootstrap-only crash','development mutation witness','tests PASS','defect history']
        for marker,sample in zip(MARKERS,samples):self.assertIn(marker,forbidden(sample))

    def test_F1_every_normative_clause_has_provenance(self):
        for name in ('protocol_extracts.md','coverage_and_rejection_contract.md'):
            fenced=False;previous=''
            for n,line in enumerate((PACKET/name).read_text().splitlines(),1):
                if line.startswith('```'):
                    if not fenced:self.assertRegex(previous,PROVENANCE,f'{name}:{n} fenced grammar')
                    fenced=not fenced;continue
                if fenced:continue
                if not line or line.startswith('#') or re.match(r'^\|\s*[-:]+',line):continue
                self.assertRegex(line,PROVENANCE,f'{name}:{n} clause/row');previous=line
            self.assertFalse(fenced,name)
        m=json.loads((PACKET/'materials_manifest.json').read_text())
        for field in ('status','delivery','blindness'):self.assertRegex(m[field+'_provenance'],r'^O\d+\(')
        for row in m['source_sections']:self.assertTrue(row['provenance'])

    def test_F1_complete_schema_and_material_pins(self):
        schema=(ROOT/'fixtures/observer_cases/SCHEMA.md').read_text()
        self.assertIn(support.normative_text(schema),support.normative_text((PACKET/'protocol_extracts.md').read_text()))
        m=json.loads((PACKET/'materials_manifest.json').read_text())
        for name,digest in m['files'].items():self.assertEqual(acceptance.sha((acceptance.REPOSITORY/name).read_bytes()),digest)
        for row in m['source_sections']:self.assertEqual(acceptance.sha((acceptance.REPOSITORY/row['source']).read_bytes()),row['source_sha256'])

    def test_F2_brief_environment_flags_and_cache_controls(self):
        brief=(PACKET/'coverage_and_rejection_contract.md').read_text()
        # Read the exact six declared key/value tokens from the brief.
        stated={key:value.rstrip('.') for key,value in re.findall(r'\b(PATH|LANG|LC_ALL|PYTHONHASHSEED|PYTHONDONTWRITEBYTECODE|PYTHONNOUSERSITE)=([^ ,;<]+)',brief)}
        self.assertEqual(stated,acceptance.worker_environment())
        flags=re.search(r'Each worker starts with (.*?), without',brief).group(1).split()
        self.assertEqual(tuple(flags),acceptance.WORKER_FLAGS)
        import run_controlled
        self.assertEqual(tuple(flags),run_controlled.FLAGS);self.assertEqual(stated,run_controlled.ENV)
        m=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
        self.assertEqual(flags,m['environment_controls']['python_flags'])
        for command in m['commands'].values():self.assertEqual(shlex.split(command)[9:13],flags)
        for text in ('fresh -X pycache_prefix=','/dev/null/paper01-bootstrap','cache directory to remain empty','bytecode origins','existing spec cache files','no_site=1','hash_randomization=0'):
            self.assertIn(text,brief)

    def test_F3_tests_command_reports_mocked_identity_mismatch_in_bundle(self):
        out=io.StringIO();err=io.StringIO();summary={'pass':True,'order':'default'}
        def suite(*args,**kw):summary['interpreter_identity']=kw['identity'];return summary
        with patch.object(acceptance,'interpreter_identity',side_effect=mismatch),patch.object(commands,'tests',side_effect=suite),patch.object(evidence,'source_hashes',return_value={}),patch.object(evidence,'persist_test_run') as persist,patch.object(support,'ARTIFACTS',{}),patch.object(support,'COLLECT',False),redirect_stdout(out),redirect_stderr(err):
            self.assertEqual(commands.main(['tests']),0)
        identity=json.loads(err.getvalue())['interpreter_identity']
        self.assertEqual(identity['status'],'mismatch');self.assertEqual(set(identity['differing_fields']),{'version'})
        self.assertEqual(persist.call_args.args[0]['interpreter_identity'],identity)

    def test_F3_conformance_command_reports_mocked_identity_mismatch(self):
        from paper01_static import conformance
        out=io.StringIO();err=io.StringIO();result={'case_count':25,'mismatch_count':0}
        with patch.object(acceptance,'interpreter_identity',side_effect=mismatch),patch.object(conformance,'report',return_value=result),redirect_stdout(out),redirect_stderr(err):
            self.assertEqual(commands.main(['conformance']),0)
        identity=json.loads(err.getvalue())['interpreter_identity']
        self.assertEqual(identity['status'],'mismatch');self.assertEqual(set(identity['differing_fields']),{'version'})
        self.assertEqual(out.getvalue(),canonical_json(result))

    def test_F3_evidence_command_refuses_mocked_identity_mismatch(self):
        err=io.StringIO()
        with patch.object(acceptance,'interpreter_identity',side_effect=mismatch),patch.object(evidence,'generate') as generate,redirect_stderr(err):
            with self.assertRaisesRegex(acceptance.IntegrityFailure,'identity mismatch'):commands.main(['evidence','--pre-freeze-development'])
        generate.assert_not_called();self.assertEqual(json.loads(err.getvalue())['interpreter_identity']['status'],'mismatch')

    def test_F3_direct_evidence_refuses_mismatch_before_receipts(self):
        with patch.object(acceptance,'interpreter_identity',side_effect=mismatch),patch.object(evidence,'read_test_run') as receipts,patch.object(evidence,'write_addressed') as write:
            with self.assertRaisesRegex(acceptance.IntegrityFailure,'identity mismatch'):evidence.generate(pre_freeze_development=True)
        receipts.assert_not_called();write.assert_not_called()

    def test_F3_preservation_and_restoration_preregistered(self):
        m=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text());p=m['interpreter_preservation'];readme=(ROOT/'README.md').read_text()
        self.assertEqual(p['packages'],{'python3.12':'3.12.14-1.fc44','python3.12-libs':'3.12.14-1.fc44'})
        self.assertEqual(len(p['archived_rpms']),2)
        for row in p['archived_rpms']:self.assertEqual(acceptance.sha(Path(row['path']).read_bytes()),row['sha256'])
        for command in p['preservation_commands']:self.assertIn(command,readme)
        for command in p['restoration_commands']:self.assertIn(command,readme)
        self.assertIn('only when every interpreter identity field matches',readme)

    def test_F4_evidence_requires_explicit_development_rewrite(self):
        with patch.object(evidence,'read_test_run') as receipts:
            with self.assertRaisesRegex(acceptance.IntegrityFailure,'disposable checkout'):evidence.generate()
        receipts.assert_not_called()

    def test_F4_committed_or_current_frozen_manifest_refuses(self):
        m=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
        for which in ('current','committed'):
            frozen=deepcopy(m);frozen.update(status='frozen',operator_approval=True)
            current=frozen if which=='current' else m;committed=frozen if which=='committed' else m
            with patch.object(evidence.json,'loads',side_effect=[current,committed]),patch.object(evidence.subprocess,'check_output',return_value=b'{}'):
                with self.assertRaisesRegex(acceptance.IntegrityFailure,'frozen or approved'):evidence.assert_development_rewrite(True)
        with patch.object(evidence.json,'loads',side_effect=[m,m]),patch.object(evidence.subprocess,'check_output',side_effect=[b'{}',b'2'*40]):
            with self.assertRaisesRegex(acceptance.IntegrityFailure,'outside authorized O31'):evidence.assert_development_rewrite(True)
        self.assertIn('never in the clean checkout used for acceptance',(ROOT/'README.md').read_text())

    def test_F5_new_evidence_leaf_and_summary(self):
        m=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
        self.assertEqual(evidence.STORE,Path('/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r9'))
        for row in m['content_addressed_development_evidence'].values():self.assertEqual(Path(row['path']).parent,evidence.STORE)
        suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),top_level_dir=str(ROOT))
        self.assertEqual(m['validation_summary']['tests'],suite.countTestCases())
        self.assertEqual(m['validation_summary']['skipped'],0)
        self.assertEqual(m['validation_summary']['compute_concatenation_sha256'],evidence.COMPUTE_DIGEST)
        self.assertEqual(m['validation_summary']['conformance_sha256'],evidence.CONFORMANCE_DIGEST)
