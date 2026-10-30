"""Regenerate durable development evidence; never author or evaluate acceptance holdouts."""
import datetime  # Same audited module inventory before both development and freeze verification.
import json
import shlex
from pathlib import Path
import subprocess
import time
import sys

from . import acceptance
from .commands import tests
from .conformance import FIXTURES, remove_expectations, report
from .evaluate import compute
from .public import canonical_json
from .rejection import strict_load, strict_loads

STORE=Path('/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r9')
PREFREEZE_BASELINE='049bdcd2bdb02b6e4a0c9a6b5e0edb0317f9cba5'
COMPUTE_DIGEST='f73f8d89ff76ddb14ca154e2a797d843b7c25b839ec3480812a00b5753128643'
CONFORMANCE_DIGEST='35ea700df8da134b871116a901ac9bde1fe05fb2fe873b0413bde60918add200'


def normalize(value):
    roots=acceptance.worker_roots()
    if isinstance(value,str):
        for root,label in zip(roots,('stdlib','stdlib/lib-dynload',acceptance.INSTRUMENT)):
            if value==root or value.startswith(root+'/'):return label+value[len(root):]
        return value
    if isinstance(value,list):return [normalize(v) for v in value]
    if isinstance(value,dict):return {k:normalize(v) for k,v in value.items()}
    return value


def write_addressed(data, store=STORE):
    digest=acceptance.sha(data);path=store/(digest+'.json')
    if path.exists():
        if path.is_symlink() or path.read_bytes()!=data:raise acceptance.IntegrityFailure('existing evidence object differs')
    else:
        with path.open('xb') as handle:handle.write(data)
    return {'path':str(path),'sha256':digest,'size_bytes':len(data)}


def source_hashes():
    candidate=json.loads((acceptance.REPOSITORY/acceptance.INSTRUMENT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
    return {name:acceptance.sha((acceptance.REPOSITORY/name).read_bytes()) for name in candidate['frozen_scope']}


def persist_test_run(summary, artifacts, before, store=STORE):
    """The command harness persists scratch results only after successful audited tests."""
    if before!=source_hashes():raise acceptance.IntegrityFailure('sources changed during test command')
    store.mkdir(parents=True,exist_ok=True)
    stable={name:normalize(json.loads(data)) for name,data in artifacts.items() if name!='identity-timing.json'}
    bundle={'summary':summary,'source_hashes':before,'artifacts':stable}
    row=write_addressed(canonical_json(bundle).encode(), store)
    receipt=store/('tests-'+summary['order']+'-receipt.json')
    if receipt.is_symlink():raise acceptance.IntegrityFailure('test receipt symlink refused')
    receipt.write_text(canonical_json(row))


def read_test_run(order, store=STORE):
    row=json.loads((store/('tests-'+order+'-receipt.json')).read_text())
    path=Path(row['path'])
    if path.parent!=store or path.is_symlink() or path.name!=row['sha256']+'.json':raise acceptance.IntegrityFailure('test receipt path mismatch')
    data=path.read_bytes()
    if acceptance.sha(data)!=row['sha256']:raise acceptance.IntegrityFailure('test receipt digest mismatch')
    bundle=json.loads(data)
    if bundle['source_hashes']!=source_hashes():raise acceptance.IntegrityFailure('test receipt is stale; rerun both declared test commands')
    if not bundle['summary']['pass'] or bundle['summary']['order']!=order or bundle['summary']['failures'] or bundle['summary']['errors']:raise acceptance.IntegrityFailure('failed or misordered test receipt')
    return bundle,row


def assert_development_rewrite(pre_freeze_development):
    """Refuse before side effects unless both declarations authorize a draft rewrite."""
    if not pre_freeze_development:raise acceptance.IntegrityFailure('evidence requires disposable checkout and --pre-freeze-development')
    name=acceptance.INSTRUMENT+'/FREEZE_CANDIDATE_MANIFEST.json'
    current=json.loads((acceptance.REPOSITORY/name).read_text())
    committed=json.loads(subprocess.check_output(['git','show','HEAD:'+name],cwd=acceptance.REPOSITORY,env=acceptance.worker_environment()))
    for candidate in (current,committed):
        if candidate.get('status')!='draft_for_review_not_frozen' or candidate.get('operator_approval')!='PLACEHOLDER_SEPARATELY_APPROVED_FREEZE_ONLY':
            raise acceptance.IntegrityFailure('evidence cannot rewrite a frozen or approved manifest')
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=acceptance.REPOSITORY,env=acceptance.worker_environment()).decode('ascii').strip()
    if head!=PREFREEZE_BASELINE:raise acceptance.IntegrityFailure('evidence rewrite outside authorized O31 pre-freeze baseline')
    return current


def generate(pre_freeze_development=False):
    from .commands import interpreter_comparison
    comparison=interpreter_comparison()
    if comparison['status']!='match':raise acceptance.IntegrityFailure('evidence interpreter identity mismatch: '+canonical_json(comparison))
    assert_development_rewrite(pre_freeze_development)
    # Witnesses are fresh outputs of the two declared test commands. Source hashes
    # and content addressing prevent reuse after any frozen-source edit. Replaying
    # an already passing expensive suite here would add no independent check.
    first,first_row=read_test_run('default');second,second_row=read_test_run('reverse')
    artifacts,digests=evidence_objects(first,second,comparison)
    default=first['summary'];reverse=second['summary']
    STORE.mkdir(parents=True,exist_ok=True)
    catalogue={name:write_addressed(canonical_json(normalize(json.loads(data))).encode()) for name,data in sorted(artifacts.items())}
    catalogue['test-bundle-default.json']=first_row;catalogue['test-bundle-reverse.json']=second_row
    started=time.monotonic();identity=acceptance.interpreter_identity();elapsed=time.monotonic()-started
    from tests.test_instrument import load
    from tests.test_o19 import actual_worker, header, BOOTSTRAP
    timings=[]
    bootstrap=BOOTSTRAP.replace('a.verify_record=lambda p: {"synthetic":True}', 'a.verify_record=lambda p: a.interpreter_identity()')
    for number in range(1,26):
        c=load(number);c['status']='holdout'
        golden={'expectations':c.pop('expectations'),'annotations':{t['id']:t.pop('expectation') for b in c['blocks'] for t in b['transactions']}}
        payload=canonical_json(c).encode();started=time.monotonic()
        result=actual_worker(acceptance.encode_transport(header(payload,golden=golden,case_id=c['case_id']),payload),bootstrap=bootstrap)
        wall=time.monotonic()-started
        if result['outcome']!='pass':raise acceptance.IntegrityFailure('development timing case failed')
        timings.append({'case_id':c['case_id'],'wall_seconds':wall,'identity_verification_seconds':result['execution']['identity_verification_seconds']})
    diagnostics={'pinned':False,'scope':'development-fixture timing only; no freeze record, seal, panel authoring or blind acceptance; test-only freeze gate substituted by interpreter identity verification',
                 'checkout':str(acceptance.REPOSITORY),'identity':identity,'identity_verification_seconds':elapsed,'case_timeout_seconds':10,'cases':timings}
    # This named diagnostic is intentionally mutable and never part of the pins.
    diagnostic=STORE/'diagnostics.json'
    if diagnostic.is_symlink():raise acceptance.IntegrityFailure('diagnostics symlink refused')
    diagnostic.write_text(canonical_json(diagnostics))
    size=sum(p.stat().st_size for p in STORE.iterdir() if p.is_file())
    if size>=256*1024*1024:raise acceptance.IntegrityFailure('development evidence store exceeds 256 MiB')
    manifest=acceptance.REPOSITORY/acceptance.INSTRUMENT/'FREEZE_CANDIDATE_MANIFEST.json'
    candidate=json.loads(manifest.read_text());candidate['content_addressed_development_evidence']=catalogue
    candidate['unpinned_diagnostics']={'path':str(diagnostic),'reason':'absolute checkout paths and measured timings; never identity or measurement semantics','test_receipts':['tests-default-receipt.json','tests-reverse-receipt.json'],'receipt_rule':'Mutable content-addressed bundle references only; bundles are pinned, receipts are not'}
    assert_development_rewrite(pre_freeze_development)
    candidate['validation_summary'].update({'tests':default['tests'],'failures':default['failures'],'errors':default['errors'],'skipped':default['skipped'],'modules':default['modules'],'interpreter_identity':comparison,'compute_concatenation_sha256':digests['compute_concatenation_sha256'],'conformance_sha256':digests['conformance_sha256']})
    manifest.write_text(json.dumps(candidate,indent=2)+'\n')
    print(canonical_json({'evidence':catalogue,'total_size_bytes':size,'numerical_digests':digests}),end='')


def evidence_objects(first, second, comparison):
    default=first['summary'];reverse=second['summary']
    artifacts={name:canonical_json(value).encode() for name,value in first['artifacts'].items()}
    conformance=canonical_json(report()).encode()
    outputs=b''.join(canonical_json(compute(**remove_expectations(strict_load(p)))).encode() for p in sorted(FIXTURES.glob('*.json')))
    digests={'compute_concatenation_sha256':acceptance.sha(outputs),'conformance_sha256':acceptance.sha(conformance)}
    if digests!={'compute_concatenation_sha256':COMPUTE_DIGEST,'conformance_sha256':CONFORMANCE_DIGEST}:raise acceptance.IntegrityFailure('numerical invariant changed: '+str(digests))
    protected={}
    for name in ('notes/scientific-review-2026-09-30.md','notes/scientific-review-sources-2026-09-30.json',acceptance.INSTRUMENT+'/paper01_static/observers.py',acceptance.INSTRUMENT+'/paper01_static/metrics.py'):
        protected[name]=acceptance.sha((acceptance.REPOSITORY/name).read_bytes())
    fixture_hashes={}
    for p in sorted(FIXTURES.glob('*.json')):
        name=p.relative_to(acceptance.REPOSITORY).as_posix()
        baseline=subprocess.check_output(['git','show','HEAD:'+name],cwd=acceptance.REPOSITORY,env=acceptance.worker_environment())
        if p.read_bytes()!=baseline:raise acceptance.IntegrityFailure('fixture bytes changed: '+name)
        fixture_hashes[name]=acceptance.sha(baseline)
    artifacts.update({'conformance.json':conformance,'byte-identity.json':canonical_json({'protected':protected,'fixture_count':25,'fixtures_byte_identical_to_HEAD':True,'fixtures':fixture_hashes}).encode(),
                      'tests-default.json':canonical_json(default).encode(),'tests-reverse.json':canonical_json(reverse).encode(),'numerical-invariants.json':canonical_json(digests).encode(),
                      'interpreter-identity.json':canonical_json(comparison).encode(),
                      'startup-controls.json':controlled_startup_evidence()})
    # Timings and local paths are retained as separate unpinned diagnostics only.
    artifacts.pop('identity-timing.json',None)
    return artifacts,digests


def startup_snapshot():
    """Fixed fresh-command inventory; live command/acceptance audits remain mandatory."""
    return {'flags':acceptance.assert_startup_controls(),
            'bytecode':acceptance.assert_bytecode_controls(),
            'modules':normalize(acceptance.loaded_modules())}


def controlled_startup_evidence():
    candidate=json.loads((acceptance.REPOSITORY/acceptance.INSTRUMENT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
    result=subprocess.run(shlex.split(candidate['commands']['startup_controls']),
                          cwd=acceptance.REPOSITORY,env=acceptance.worker_environment(),capture_output=True)
    if result.returncode:raise acceptance.IntegrityFailure('startup evidence command failed: '+result.stderr.decode('utf-8'))
    return canonical_json(strict_loads(result.stdout)).encode()


def compare_evidence(artifacts, pins):
    """Complete object-set, digest and size comparison before any mismatch refusal."""
    comparisons={}
    for name in sorted(set(artifacts)|set(pins)):
        observed=None
        if name in artifacts:
            data=canonical_json(normalize(json.loads(artifacts[name]))).encode()
            observed={'sha256':acceptance.sha(data),'size_bytes':len(data)}
        expected={k:pins[name][k] for k in ('sha256','size_bytes')} if name in pins else None
        comparisons[name]={'expected':expected,'observed':observed,
                           'pass':expected is not None and observed==expected}
    return comparisons


def reproduction_test_runs(candidate, destination):
    """Run both registered suites with bundles confined to the verified external leaf."""
    for reverse in (False, True):
        argv=shlex.split(candidate['commands']['tests'])
        argv+=['--evidence-destination',str(destination)]
        if reverse:argv.append('--reverse')
        result=subprocess.run(argv,cwd=acceptance.REPOSITORY,env=acceptance.worker_environment(),capture_output=True)
        if result.returncode:
            raise acceptance.IntegrityFailure('reproduction tests failed: '+result.stderr.decode('utf-8'))
    return read_test_run('default',destination),read_test_run('reverse',destination)


def reproduce(freeze_record, destination):
    """Verify a sealed commit; recreate pins without writing to checkout or manifest."""
    if not Path(destination).is_absolute() or not Path(freeze_record).is_absolute():
        raise PermissionError('reproduction requires explicit absolute external paths')
    destination=Path(destination).resolve();freeze_record=Path(freeze_record).resolve()
    repository=acceptance.REPOSITORY.resolve()
    for path in (destination,freeze_record):
        if path==repository or repository in path.parents:
            raise PermissionError('reproduction record and destination must be outside repository')
    record=acceptance.verify_record(freeze_record,checkout=repository)
    acceptance.assert_clean_freeze_checkout(record,checkout=repository)
    name=acceptance.INSTRUMENT+'/FREEZE_CANDIDATE_MANIFEST.json'
    candidate=json.loads(subprocess.check_output(['git','show',record['freeze_identity']['commit']+':'+name],cwd=repository,env=acceptance.worker_environment()))
    pins=candidate['content_addressed_development_evidence']
    if not pins:raise acceptance.IntegrityFailure('no pinned evidence objects')
    # A new leaf prevents overwriting unrelated external files or prior reproductions.
    destination.mkdir(exist_ok=False)
    (first,first_row),(second,second_row)=reproduction_test_runs(candidate,destination)
    comparison={'status':'match','differing_fields':{}}
    artifacts,digests=evidence_objects(first,second,comparison)
    # Bundles were regenerated by the audited harness, not copied from stored pins.
    artifacts['test-bundle-default.json']=Path(first_row['path']).read_bytes()
    artifacts['test-bundle-reverse.json']=Path(second_row['path']).read_bytes()
    comparisons=compare_evidence(artifacts,pins)
    passed=all(row['pass'] for row in comparisons.values())
    print(canonical_json({'evidence_comparisons':comparisons,'pass':passed}),end='',file=sys.stderr)
    comparison_path=destination/'evidence-comparisons.json'
    with comparison_path.open('x') as handle:handle.write(canonical_json({'evidence_comparisons':comparisons,'pass':passed}))
    if not passed:
        failures=[name for name,row in comparisons.items() if not row['pass']]
        raise acceptance.IntegrityFailure('reproduced evidence pin mismatch: '+', '.join(failures))
    catalogue={name:write_addressed(canonical_json(normalize(json.loads(data))).encode(),destination)
               for name,data in sorted(artifacts.items())}
    acceptance.assert_clean_freeze_checkout(record,checkout=repository)
    result={'freeze_record_sha256':acceptance.sha(freeze_record.read_bytes()),'freeze_identity':record['freeze_identity'],
            'interpreter_identity':comparison,'evidence':catalogue,'evidence_comparisons':comparisons,'numerical_digests':digests,'pass':True}
    with (destination/'reproduction.json').open('x') as handle:handle.write(canonical_json(result))
    print(canonical_json(result),end='')
    return result
