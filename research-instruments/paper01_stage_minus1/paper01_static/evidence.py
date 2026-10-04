"""Regenerate durable development evidence; never author or evaluate acceptance holdouts."""
import json
from pathlib import Path
import subprocess
import time

from . import acceptance
from .commands import tests
from .conformance import FIXTURES, remove_expectations, report
from .evaluate import compute
from .public import canonical_json
from .rejection import strict_load

STORE=Path('/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r5')
COMPUTE_DIGEST='5cdd62d58ea0faef109b12083147a225d0474e3b5bf3295cd718281cc93ecac8'
CONFORMANCE_DIGEST='a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1'


def normalize(value):
    roots=acceptance.worker_roots()
    if isinstance(value,str):
        for root,label in zip(roots,('stdlib','stdlib/lib-dynload',acceptance.INSTRUMENT)):
            if value==root or value.startswith(root+'/'):return label+value[len(root):]
        return value
    if isinstance(value,list):return [normalize(v) for v in value]
    if isinstance(value,dict):return {k:normalize(v) for k,v in value.items()}
    return value


def write_addressed(data):
    digest=acceptance.sha(data);path=STORE/(digest+'.json')
    if path.exists():
        if path.is_symlink() or path.read_bytes()!=data:raise acceptance.IntegrityFailure('existing evidence object differs')
    else:
        with path.open('xb') as handle:handle.write(data)
    return {'path':str(path),'sha256':digest,'size_bytes':len(data)}


def source_hashes():
    candidate=json.loads((acceptance.REPOSITORY/acceptance.INSTRUMENT/'FREEZE_CANDIDATE_MANIFEST.json').read_text())
    return {name:acceptance.sha((acceptance.REPOSITORY/name).read_bytes()) for name in candidate['frozen_scope']}


def persist_test_run(summary, artifacts, before):
    """The command harness persists scratch results only after successful audited tests."""
    if before!=source_hashes():raise acceptance.IntegrityFailure('sources changed during test command')
    STORE.mkdir(parents=True,exist_ok=True)
    stable={name:normalize(json.loads(data)) for name,data in artifacts.items() if name!='identity-timing.json'}
    bundle={'summary':summary,'source_hashes':before,'artifacts':stable}
    row=write_addressed(canonical_json(bundle).encode())
    receipt=STORE/('tests-'+summary['order']+'-receipt.json')
    if receipt.is_symlink():raise acceptance.IntegrityFailure('test receipt symlink refused')
    receipt.write_text(canonical_json(row))


def read_test_run(order):
    row=json.loads((STORE/('tests-'+order+'-receipt.json')).read_text())
    path=Path(row['path'])
    if path.parent!=STORE or path.is_symlink() or path.name!=row['sha256']+'.json':raise acceptance.IntegrityFailure('test receipt path mismatch')
    data=path.read_bytes()
    if acceptance.sha(data)!=row['sha256']:raise acceptance.IntegrityFailure('test receipt digest mismatch')
    bundle=json.loads(data)
    if bundle['source_hashes']!=source_hashes():raise acceptance.IntegrityFailure('test receipt is stale; rerun both declared test commands')
    if not bundle['summary']['pass'] or bundle['summary']['order']!=order or bundle['summary']['failures'] or bundle['summary']['errors']:raise acceptance.IntegrityFailure('failed or misordered test receipt')
    return bundle,row


def generate():
    # Witnesses are fresh outputs of the two declared test commands. Source hashes
    # and content addressing prevent reuse after any frozen-source edit. Replaying
    # an already passing expensive suite here would add no independent check.
    first,first_row=read_test_run('default');second,second_row=read_test_run('reverse')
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
                      'startup-controls.json':canonical_json({'flags':acceptance.assert_startup_controls(),'bytecode':acceptance.assert_bytecode_controls(),'modules':normalize(acceptance.loaded_modules())}).encode()})
    # Timings and local paths are retained as separate unpinned diagnostics only.
    artifacts.pop('identity-timing.json',None)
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
    manifest.write_text(json.dumps(candidate,indent=2)+'\n')
    print(canonical_json({'evidence':catalogue,'total_size_bytes':size,'numerical_digests':digests}),end='')
