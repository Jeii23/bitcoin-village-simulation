"""O22 final pre-freeze regressions, mapped to findings F1–F7."""
O21='O21 — 2026-10-04. Freeze of slice 2R5 is declined. Approved: (1) the operator commits the reviewed slice-2R5 working tree as a non-frozen baseline (expected tree e51cb23a5e12a6da0ba636c66763f404d6892430); (2) slice 2R6, last pre-freeze corrections: a sanitized blind-author packet with only operative normative clauses (each with a provenance reference), the complete schema, coverage and rejection requirements, the panel allocation and current runner constraints, without decision records, review or development history or result claims, with regression checks; decisions from O21 on are recorded verbatim in PROGRESS.md and the protocol and plan, not in the author packet; a preregistered interpreter preservation and restoration procedure, with interpreter-identity status reported by the tests and conformance commands and enforced by the evidence command; documented disposable checkouts for evidence regeneration; a corrected validation summary; development evidence regenerated in a new 2r6 evidence leaf; (3) the operator locks python3.12 and python3.12-libs 3.12.14-1.fc44 with dnf versionlock from now until Paper 1 instrument acceptance. Observer, metric, public-export and rejection semantics, the 25 fixtures and all compute outputs stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or network execution is authorized.'
O22='O22 — 2026-10-04. Freeze of slice 2R6 is declined. Approved: (1) the operator commits the reviewed slice-2R6 working tree as a non-frozen baseline (expected tree d6a51718680ed63a021247c18caee077c07bc5d8); (2) slice 2R7, final pre-freeze corrections: the normative annotation-output vocabulary (every exact abstention reason, change rule, edge-rule tag and status string that goldens must reproduce, their precedence, and the applicability definitions) disclosed in the schema and the blind-author packet, with a regression that every compared literal is disclosed; weight-map membership defined as exactly the eligible actors, with the empty map permitted, and validation aligned, without changing observer or metric code; retrospective sentences removed from the schema and the packet, with regressions; the O21 records corrected to the exact approved text; a frozen-reproduction evidence mode that verifies the sealed freeze identity and writes only to an explicit external destination; registration of the operator-archived interpreter RPMs with SHA-256 and a preservation period through the end of Paper 1 review and reproduction; development evidence regenerated in a new 2r7 evidence leaf; (3) before the slice, the operator archives the exact python3.12 and python3.12-libs 3.12.14-1.fc44 RPMs in the durable evidence store and keeps the versionlock through the end of Paper 1 review and reproduction. Observer, metric, public-export and rejection semantics, the 25 fixtures and all compute outputs stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or developer network execution is authorized.'

from contextlib import contextmanager, redirect_stdout, redirect_stderr
from copy import deepcopy
import ast
import io
import json
from pathlib import Path
import re
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from paper01_static import acceptance, commands, contracts, evidence, observers
from paper01_static.conformance import check_case, remove_expectations
from paper01_static.evaluate import compute
from paper01_static.public import canonical_json
from paper01_static.rejection import Paper01Rejection
from tests.test_instrument import load
from tests.test_o21 import forbidden

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'holdout_author_materials/protocol_extracts.md'


def contract_literals(text):
    table=text.split('## Annotation-output contract\n',1)[1].split('\nH_std applicable',1)[0]
    return {m.group(1) for line in table.splitlines()
            if (m:=re.match(r'^\| [^|]+ \| `([^`]+)` \| .+ \|',line))}


def emitted_code_literals(source):
    """Resolve scalar constants flowing to dict values/list entries, not field names.

    Traverse assignment and function-return dependencies as well as conditional
    expressions. Dynamic identifiers, f-strings and rational str conversions are
    input/arithmetic vocabularies, not finite literals. New dict/list output values
    and new reason branches are discovered without a fixed allowlist.
    """
    tree=ast.parse(source);bindings={};functions={}
    for node in ast.walk(tree):
        if isinstance(node,ast.Assign):
            for target in node.targets:
                if isinstance(target,ast.Name):bindings.setdefault(target.id,[]).append(node.value)
        if isinstance(node,ast.FunctionDef):
            functions[node.name]=node
            defaults=list(node.args.defaults)
            for arg,value in zip(node.args.args[-len(defaults):],defaults):
                bindings.setdefault(arg.arg,[]).append(value)
    def values(node,seen=frozenset()):
        if isinstance(node,ast.Constant):return {node.value} if type(node.value) is str else set()
        if isinstance(node,ast.Name):
            if node.id in seen:return set()
            return set().union(*(values(v,seen|{node.id}) for v in bindings.get(node.id,[])))
        if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Add):
            left=values(node.left,seen);right=values(node.right,seen)
            return {a+b for a in left for b in right}
        if isinstance(node,ast.IfExp):return values(node.body,seen)|values(node.orelse,seen)
        if isinstance(node,ast.JoinedStr) and all(isinstance(v,ast.Constant) for v in node.values):return {''.join(v.value for v in node.values)}
        if isinstance(node,ast.Dict):return set().union(*(values(v,seen) for v in node.values))
        if isinstance(node,(ast.List,ast.Tuple,ast.Set)):return set().union(*(values(v,seen) for v in node.elts))
        if isinstance(node,ast.ListComp):return values(node.elt,seen)
        if isinstance(node,ast.DictComp):return values(node.value,seen)
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in functions:
            name=node.func.id
            if name in seen:return set()
            return set().union(*(values(n.value,seen|{name}) for n in ast.walk(functions[name]) if isinstance(n,ast.Return) and n.value is not None))
        return set()
    # Only the computation functions are emission paths; validation function
    # metadata and rejection messages do not enter compared report fields.
    emitted=set()
    for node in tree.body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='OBSERVERS' for t in node.targets):emitted|=values(node.value)
        if isinstance(node,ast.FunctionDef) and node.name!='validate_reporting':
            for child in ast.walk(node):
                if isinstance(child,(ast.Dict,ast.DictComp,ast.List,ast.ListComp)):emitted|=values(child)
                if isinstance(child,ast.Assign) and any(isinstance(t,ast.Subscript) for t in child.targets):emitted|=values(child.value)
                if isinstance(child,ast.Call):
                    if isinstance(child.func,ast.Name) and child.func.id=='Paper01Rejection':continue
                    args=child.args
                    # Open-map accessors use their first argument as a field name;
                    # defaults and helpers' other arguments may emit literal values.
                    if isinstance(child.func,ast.Attribute) and child.func.attr in {'get','pop','setdefault'}:args=args[1:]
                    for argument in args:emitted|=values(argument)
                    for keyword in child.keywords:
                        if keyword.arg!='location':emitted|=values(keyword.value)
    return emitted


def fixture_literals(case, computed):
    dynamic={owner for owner in case['truth']['owner_classes']}
    for block in case['blocks']:
        for tx in block['transactions']:
            dynamic.add(tx['id'])
            for out in tx['outputs']:
                dynamic.update((out['address'],out['script_id'],out['script_type'],f"{tx['id']}:{out['vout']}"))
    dynamic.update(case['truth']['addresses'])
    def walk(value):
        if type(value) is str:
            return {value} if value not in dynamic and not re.fullmatch(r'-?\d+(?:/\d+)?',value) else set()
        if type(value) is dict:return set().union(*(walk(v) for v in value.values()))
        if type(value) is list:return set().union(*(walk(v) for v in value))
        return set()
    # Test both supplied literals and independently computed supplemental values.
    annotations={t['id']:t['expectation'] for b in case['blocks'] for t in b['transactions']}
    return walk({'annotations':annotations,'expectations':case['expectations']})|walk(computed)


@contextmanager
def synthetic_reproduction(*,dirty=False,wrong_commit=False,bad_seal=False,bad_pin=False):
    """Temporary synthetic repository with a read-only fake Git object backend.

    No Git write operation is needed: immutable commit bytes and working files
    are separate, and every Git read exercised by the real gates is supplied.
    Only expensive suite collection is substituted by small synthetic bundles.
    """
    with tempfile.TemporaryDirectory() as d:
        base=Path(d);repo=base/'checkout';repo.mkdir();destination=base/'reproduction'
        instrument=repo/acceptance.INSTRUMENT;instrument.mkdir(parents=True)
        (repo/'frozen.txt').write_text('synthetic immutable source\n')
        candidate={'interpreter':{'synthetic':True},'frozen_scope':['frozen.txt'],'required_record_fields':[],
                   'commands':{'tests':'synthetic controlled tests'},'content_addressed_development_evidence':{}}
        sample=canonical_json({'synthetic_result':42}).encode()
        bundles={order:canonical_json({'summary':{'order':order,'pass':True},'source_hashes':{},'artifacts':{}}).encode() for order in ('default','reverse')}
        objects={'synthetic-result.json':sample,**{'test-bundle-'+o+'.json':b for o,b in bundles.items()}}
        candidate['content_addressed_development_evidence']={name:{'path':'/ARCHIVED/'+name,'sha256':acceptance.sha(b),'size_bytes':len(b)} for name,b in objects.items()}
        if bad_pin:candidate['content_addressed_development_evidence']['synthetic-result.json']['sha256']='0'*64
        record={'status':'frozen','operator_approval':True,'utc_timestamp':'2026-10-04T00:00:00Z',
                'freeze_identity':{'commit':'1'*40,'tree':'2'*40},'interpreter':{'synthetic':True},
                'file_hashes':{'frozen.txt':acceptance.sha((repo/'frozen.txt').read_bytes())},
                'strict_json':'utf8_duplicate_keys_nonfinite_surrogates_rejected_exact_types_rationals',
                'case_timeout_seconds':10,'panel_counts':{'valid':30,'invalid':12},
                'manifest_version':'paper01_observer_freeze_record_v3','worker_sys_path':['stdlib','stdlib/lib-dynload',acceptance.INSTRUMENT]}
        candidate['required_record_fields']=sorted(record)
        manifest=instrument/'FREEZE_CANDIDATE_MANIFEST.json';manifest.write_text(canonical_json(candidate))
        committed={str(manifest.relative_to(repo)):manifest.read_bytes(),'frozen.txt':(repo/'frozen.txt').read_bytes()}
        path=base/'synthetic-record.json';path.write_text(canonical_json(record))
        path.with_name(path.name+'.sha256').write_text('0'*64 if bad_seal else acceptance.sha(path.read_bytes()))
        def git(args,**kw):
            if args[1]=='show':return SimpleNamespace(returncode=0,stdout=committed[args[2].split(':',1)[1]])
            if args[1]=='status':return SimpleNamespace(returncode=0,stdout=' M frozen.txt\n' if dirty else '')
            if args[1]=='rev-parse':
                value='2'*40 if args[2].endswith('^{tree}') else ('3'*40 if wrong_commit else '1'*40)
                return SimpleNamespace(returncode=0,stdout=value+'\n')
            raise AssertionError('unexpected Git read '+repr(args))
        def collected(c,dest):
            rows=[]
            for order,data in bundles.items():
                row=evidence.write_addressed(data,dest);rows.append((json.loads(data),row))
            return tuple(rows)
        def generated(*args):
            # Recreate synthetic output from the function, never from a pin path.
            return {'synthetic-result.json':canonical_json({'synthetic_result':6*7}).encode()},{'synthetic':True}
        before={p.relative_to(repo).as_posix():p.read_bytes() for p in repo.rglob('*') if p.is_file()}
        with patch.object(acceptance,'REPOSITORY',repo),patch.object(acceptance,'interpreter_identity',return_value={'synthetic':True}),patch.object(acceptance.subprocess,'run',side_effect=git),patch.object(evidence.subprocess,'check_output',side_effect=lambda args,**kw:committed[args[2].split(':',1)[1]]),patch.object(evidence,'reproduction_test_runs',side_effect=collected) as runs,patch.object(evidence,'evidence_objects',side_effect=generated),redirect_stdout(io.StringIO()):
            yield repo,path,destination,runs
        after={p.relative_to(repo).as_posix():p.read_bytes() for p in repo.rglob('*') if p.is_file()}
        if after!=before:raise AssertionError('reproduction changed synthetic checkout')


class O22Regressions(unittest.TestCase):
    def test_F1_every_emitted_literal_has_contract_table_entry(self):
        defined=contract_literals(PACKET.read_text());schema=contract_literals((ROOT/'fixtures/observer_cases/SCHEMA.md').read_text())
        self.assertEqual(defined,schema)
        emitted=set()
        for name in ('observers','evaluate','metrics'):
            emitted|=emitted_code_literals((ROOT/'paper01_static'/f'{name}.py').read_text())
        for number in range(1,26):
            case=load(number);emitted|=fixture_literals(case,compute(**remove_expectations(case)))
        self.assertFalse(emitted-defined,sorted(emitted-defined))
        self.assertTrue({'disabled','not_used','CIOH','change_prediction','verified_own_output','undefined_denominator','not_computed','not_applicable'}<=emitted)

    def test_F1_new_literal_and_mention_only_refuse(self):
        source=(ROOT/'paper01_static/observers.py').read_text().replace('reason = "coinbase"','reason = "undisclosed_new_reason"')
        defined=contract_literals(PACKET.read_text()+'\nMention only: undisclosed_new_reason.\n')
        self.assertIn('undisclosed_new_reason',emitted_code_literals(source)-defined)
        # Constants returned by a helper must also be discovered.
        self.assertIn('new_helper_value',emitted_code_literals('def helper():\n return "new_helper_value"\ndef output():\n return {"field":helper()}\n'))
        for source in ('def output():\n return null_reasons({}, reason="new_argument")\n',
                       'def output():\n return dict(field="new_argument")\n',
                       'def output():\n result={}\n result["field"]=f"new_argument"\n return result\n'):
            self.assertIn('new_argument',emitted_code_literals(source))

    def test_F1_applicability_precedence_and_array_rules_disclosed(self):
        text=PACKET.read_text()
        for phrase in ('first precedence','second precedence','third precedence','fourth precedence','fifth precedence','sixth precedence','bool(cioh)','bool(cioh or verified_payer_owned_outpoints)','Partition members and groups','output/vout order','lexical','Identity suppression precedes duplicate suppression','alternate_cohorts.*.cohort actor-address arrays copy the supplied actor-address order exactly'):
            self.assertIn(phrase,text)
        actual=compute(**remove_expectations(load(1)))
        for annotation in actual['annotations'].values():
            for observer in observers.OBSERVERS:
                entry=annotation[observer]
                expected=(entry['predicted_change'] is not None if observer=='H_std' else bool(entry['union_edges']) if observer=='CIOH_only' else bool(entry['union_edges'] or entry['verified_payer_owned_outpoints']))
                self.assertEqual(entry['applicable'],expected)

        alternate=load(13)
        label=next(iter(alternate['cohort']['alternate_cohorts']))
        addresses=alternate['cohort']['alternate_cohorts'][label]['A']
        addresses.reverse()
        alternate['expectations']['alternate_cohorts'][label]['cohort']['A']=list(addresses)
        self.assertEqual(check_case(alternate)[1],[])
        actual=compute(**remove_expectations(alternate))
        self.assertEqual(actual['expectations']['alternate_cohorts'][label]['cohort']['A'],addresses)

    def test_F2_mixed_eligibility_weight_membership(self):
        case=load(1);actual=compute(**remove_expectations(case))
        for section in ('baseline_metrics','metrics'):
            for name,m in actual['expectations'][section].items():
                self.assertEqual(m['equal_actor_weights'],{'A':'1'})
                case['expectations'][section][name]['equal_actor_weights']=m['equal_actor_weights']
        self.assertEqual(check_case(case)[1],[])
        for wrong in ({'A':'1','B':'0'},{}):
            target=deepcopy(case);target['expectations']['metrics']['H_std']['equal_actor_weights']=wrong
            with self.assertRaises(Paper01Rejection):check_case(target)

    def test_F2_zero_eligible_empty_weight_map_passes(self):
        case=load(13);actual=compute(**remove_expectations(case))
        for section in ('baseline_metrics','metrics'):
            for name,m in actual['expectations'][section].items():
                self.assertEqual(m['equal_actor_weights'],{})
                case['expectations'][section][name]['equal_actor_weights']={}
        self.assertEqual(check_case(case)[1],[])

    def test_F2_exact_computed_weights_and_other_actor_maps(self):
        for number in range(1,26):
            case=load(number);actual=compute(**remove_expectations(case))
            for section in ('baseline_metrics','metrics'):
                for name,m in actual['expectations'][section].items():
                    case['expectations'][section][name]['equal_actor_weights']=m['equal_actor_weights']
                    owners=set(case['cohort']['actors'])
                    for key in ('actor_components','eligible_pairs_by_actor','newly_linked_eligible_pairs_by_actor','pair_recovery_by_actor','one_pair_resolution_by_actor'):
                        self.assertEqual(set(m[key])-{'null_reasons'},owners)
            self.assertEqual(check_case(case)[1],[],number)
        with self.assertRaises(Paper01Rejection):contracts.report_tree({'equal_actor_weights':{}},{},'/expectations/shared')

    def test_F3_retrospective_markers_removed_and_detected(self):
        examples=['bounds exceed the entire legitimate development corpus by wide margins',
                  'development case identities and all numerical targets remain v4 and unchanged',
                  'the code-change register retains the complete old-to-new identity reconciliation, including unreachable branch retirement',
                  'Bounds are part of this prospective rejection-contract revision']
        for text in examples:self.assertTrue(forbidden(text),text)
        for path in (PACKET,ROOT/'holdout_author_materials/coverage_and_rejection_contract.md',ROOT/'fixtures/observer_cases/SCHEMA.md'):
            text=path.read_text()
            # The schema's operator status is outside the operative author copy.
            text='\n'.join(line for line in text.splitlines() if not line.startswith('Status:'))
            self.assertEqual(forbidden(text),[],str(path))

    def test_F4_O21_and_O22_records_exact(self):
        for name,count in (('PROGRESS.md',1),('docs/research/paper-01-experimental-design.md',2),('docs/research/paper-01-stage-minus-1-plan.md',1)):
            text=(ROOT.parents[1]/name).read_text()
            for tag,expected in (('O21',O21),('O22',O22)):
                lines=[line for line in text.splitlines() if line.startswith(tag+' — ')]
                self.assertEqual(lines,[expected]*count,name)
        for p in (ROOT/'holdout_author_materials').iterdir():
            if p.is_file():
                self.assertNotIn(O21,p.read_text());self.assertNotIn(O22,p.read_text())

    def test_F5_reproduction_identical_pins_and_read_only_checkout(self):
        with synthetic_reproduction() as (repo,record,dest,runs):
            result=evidence.reproduce(record,dest)
            self.assertTrue(result['pass']);runs.assert_called_once()
            self.assertEqual(len(result['evidence']),3)
            for row in result['evidence'].values():
                self.assertEqual(Path(row['path']).parent,dest)
                self.assertEqual(acceptance.sha(Path(row['path']).read_bytes()),row['sha256'])
            self.assertTrue((dest/'reproduction.json').is_file())

    def test_F5_dirty_checkout_refuses_before_output(self):
        with synthetic_reproduction(dirty=True) as (repo,record,dest,runs):
            with self.assertRaisesRegex(acceptance.IntegrityFailure,'clean checkout'):evidence.reproduce(record,dest)
            self.assertFalse(dest.exists());runs.assert_not_called()

    def test_F5_wrong_commit_refuses_before_output(self):
        with synthetic_reproduction(wrong_commit=True) as (repo,record,dest,runs):
            with self.assertRaisesRegex(acceptance.IntegrityFailure,'clean checkout'):evidence.reproduce(record,dest)
            self.assertFalse(dest.exists());runs.assert_not_called()

    def test_F5_repository_destination_refuses(self):
        with synthetic_reproduction() as (repo,record,dest,runs):
            for bad in (repo,repo/'nested',Path('relative-destination')):
                with self.assertRaises(PermissionError):evidence.reproduce(record,bad)
            self.assertFalse(dest.exists());runs.assert_not_called()

    def test_F5_bad_seal_refuses_before_output(self):
        with synthetic_reproduction(bad_seal=True) as (repo,record,dest,runs):
            with self.assertRaisesRegex(acceptance.IntegrityFailure,'seal mismatch'):evidence.reproduce(record,dest)
            self.assertFalse(dest.exists());runs.assert_not_called()

    def test_F5_different_pin_refuses(self):
        with synthetic_reproduction(bad_pin=True) as (repo,record,dest,runs):
            with self.assertRaisesRegex(acceptance.IntegrityFailure,'pin mismatch'):evidence.reproduce(record,dest)
            self.assertFalse((dest/'reproduction.json').exists())

    def test_F5_registered_command_routes_external_mode(self):
        with patch.object(evidence,'reproduce') as reproduce,redirect_stderr(io.StringIO()):
            self.assertEqual(commands.main(['evidence','--frozen-reproduction','--freeze-record','/EXTERNAL/record','--destination','/EXTERNAL/new']),0)
        reproduce.assert_called_once_with(Path('/EXTERNAL/record'),Path('/EXTERNAL/new'))

    def test_F6_registered_archives_hashes_provenance_and_period(self):
        m=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text());p=m['interpreter_preservation']
        self.assertEqual(p['period'],'through the end of Paper 1 review and reproduction')
        expected={'python3.12-3.12.14-1.fc44.x86_64':'93e6c00596cdb5fb19747d80382a34039ff7bdf64c342175e248f51661d3531c',
                  'python3.12-libs-3.12.14-1.fc44.x86_64':'eac23f6d96051e1c41ad72e332e5a58a43590ec6259248b794ef46ced28f8b59'}
        self.assertEqual({r['package_nevra']:r['sha256'] for r in p['archived_rpms']},expected)
        for row in p['archived_rpms']:
            self.assertEqual(acceptance.sha(Path(row['path']).read_bytes()),row['sha256'])
            self.assertIn(row['path'],(ROOT/'README.md').read_text())
        for phrase in ('Fedora Koji','6d9f90a6','SHA256HEADER','rpm --dump','SHA256SUMS'):self.assertIn(phrase,p['archive_provenance'])

    def test_F7_evidence_leaf_diagnostics_and_baseline_registration(self):
        m=json.loads((ROOT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
        self.assertEqual(evidence.STORE,Path('/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r8'))
        self.assertEqual(evidence.PREFREEZE_BASELINE,'e73621c1a229dbe267effc60d2d1490a8c09a2f9')
        self.assertEqual(m['evidence_regeneration']['pre_freeze_baseline'],evidence.PREFREEZE_BASELINE)
        self.assertEqual(m['commands']['frozen_reproduction'],m['commands']['evidence'].replace('--pre-freeze-development','--frozen-reproduction --freeze-record /EXTERNAL/APPROVED-RECORD.json --destination /EXTERNAL/NEW-REPRODUCTION'))
        self.assertTrue(m['diagnostic_environment']['platform']);self.assertTrue(m['diagnostic_environment']['kernel_release'])
        for row in m['content_addressed_development_evidence'].values():self.assertEqual(Path(row['path']).parent,evidence.STORE)
