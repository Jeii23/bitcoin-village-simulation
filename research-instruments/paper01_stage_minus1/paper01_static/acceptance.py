"""Explicit, sealed-panel acceptance. Draft records always refuse; no holdouts are bundled."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import sys
import sysconfig
import time
import fnmatch
import re
import struct
import tempfile

from .rejection import Paper01Rejection, strict_load, strict_loads, pointer
from .public import canonical_json

REPOSITORY = Path(__file__).resolve().parents[3]
INSTRUMENT = 'research-instruments/paper01_stage_minus1'
MAX_PANEL_FILE_BYTES = 8 * 1024 * 1024
MAX_TRANSPORT_HEADER_BYTES = 4 * 1024 * 1024
WORKER_FLAGS = ('-s', '-S', '-B', '-P')
DECLARED_PYTHON_ENV = {'PYTHONHASHSEED': '0', 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONNOUSERSITE': '1'}
ENTRY_POINTS = ('check_case', 'compute', 'export_blocks', 'validate_truth', 'certify_protocol_enrollment', 'strict_json')


class IntegrityFailure(ValueError):
    pass


def sha(data):
    return hashlib.sha256(data).hexdigest()


def interpreter_identity():
    executable = Path(sys.executable).resolve()
    libname = sysconfig.get_config_var('LDLIBRARY')
    libdir=Path(sysconfig.get_config_var('LIBDIR') or '')
    lib=libdir / (libname or '')
    if not lib.is_file():lib=libdir / (sysconfig.get_config_var('INSTSONAME') or '')
    if sysconfig.get_config_var('Py_ENABLE_SHARED') and not lib.is_file():raise IntegrityFailure('shared libpython identity unavailable')
    stdlib = Path(sysconfig.get_path('stdlib')).resolve()
    entries = []
    for p in sorted(stdlib.rglob('*.py')):
        relative = p.relative_to(stdlib)
        if any(part in {'site-packages', 'dist-packages','__pycache__'} for part in relative.parts): continue
        entries.append([relative.as_posix(),sha(p.read_bytes())])
    return {'implementation':platform.python_implementation(), 'version':platform.python_version(),
            'executable_sha256':sha(executable.read_bytes()),
            'libpython_sha256':sha(lib.read_bytes()) if lib.is_file() else None,
            'stdlib_py_digest':sha(canonical_json(entries).encode()),
            'stdlib_native_digest':sha(canonical_json([[p.name, sha(p.read_bytes())] for p in sorted((stdlib/'lib-dynload').glob('*')) if p.is_file()]).encode()),
            'system':platform.system(),
            'machine':platform.machine()}


def safe_relative(root, relative):
    if type(relative) is not str or not relative or Path(relative).is_absolute() or '..' in Path(relative).parts:
        raise IntegrityFailure('invalid inventory relative path')
    path = root / relative
    if any(p.is_symlink() for p in [path,*path.parents] if p!=root.parent):
        raise IntegrityFailure('symlink input refused')
    if not path.is_file(): raise IntegrityFailure('missing inventory input: '+relative)
    return path


def verify_seal(path):
    seal_path=path.with_name(path.name+'.sha256')
    seal=seal_path.read_text(encoding='ascii').strip()
    if len(seal)!=64 or sha(path.read_bytes())!=seal:raise IntegrityFailure('inventory/record seal mismatch')
    return seal


def verify_record(path, checkout=REPOSITORY):
    verify_seal(path)
    record=strict_load(path)
    if type(record) is not dict:raise IntegrityFailure('freeze record must be an object')
    if record.get('status')!='frozen' or record.get('operator_approval') is not True or not record.get('utc_timestamp') or not record.get('freeze_identity'):
        raise PermissionError('record is a draft or lacks separately approved freeze identity')
    import datetime
    try:
        timestamp=datetime.datetime.fromisoformat(record['utc_timestamp'].replace('Z','+00:00'))
        if timestamp.utcoffset()!=datetime.timedelta(0):raise ValueError('not UTC')
    except (ValueError,TypeError,AttributeError):raise IntegrityFailure('invalid UTC freeze timestamp')
    identity=record['freeze_identity']
    if type(identity) is not dict or set(identity)!={'commit','tree'}:raise IntegrityFailure('freeze identity fields')
    if not all(type(identity[k]) is str and len(identity[k])==40 and all(c in '0123456789abcdef' for c in identity[k]) for k in identity):raise IntegrityFailure('freeze identity hash')
    result=subprocess.run(['git','rev-parse',identity['commit']+'^{tree}'],cwd=checkout,env=worker_environment(),capture_output=True,text=True)
    if result.returncode or result.stdout.strip()!=identity['tree']:raise IntegrityFailure('unknown/mismatched frozen commit tree')
    frozen_candidate=subprocess.run(['git','show',identity['commit']+':'+INSTRUMENT+'/FREEZE_CANDIDATE_MANIFEST.json'],cwd=checkout,env=worker_environment(),capture_output=True)
    if frozen_candidate.returncode:raise IntegrityFailure('frozen scope declaration unavailable')
    candidate=strict_loads(frozen_candidate.stdout)
    if set(record) != set(candidate['required_record_fields']):raise IntegrityFailure('freeze record field set differs from preregistered scope')
    if set(record.get('file_hashes', {})) != set(candidate['frozen_scope']):raise IntegrityFailure('incomplete or extra frozen scope hashes')
    if record['manifest_version']!='paper01_observer_freeze_record_v3':raise IntegrityFailure('freeze record version mismatch')
    assert_startup_controls();assert_bytecode_controls()
    if record.get('worker_sys_path')!=['stdlib','stdlib/lib-dynload',INSTRUMENT]:raise IntegrityFailure('unregistered worker path roots')
    if record.get('interpreter')!=candidate.get('interpreter') or record.get('interpreter')!=interpreter_identity():
        raise IntegrityFailure('record/frozen candidate/live interpreter/standard-library/platform mismatch')
    if record.get('panel_counts')!={'valid':30,'invalid':12}:raise IntegrityFailure('unregistered holdout allocation')
    expected=record.get('file_hashes')
    if type(expected) is not dict or not expected:raise IntegrityFailure('missing observer scope hashes')
    for name,digest in sorted(expected.items()):
        p=safe_relative(checkout,name)
        if sha(p.read_bytes())!=digest:raise IntegrityFailure('checkout hash mismatch: '+name)
        frozen=subprocess.run(['git','show',identity['commit']+':'+name],cwd=checkout,env=worker_environment(),capture_output=True)
        if frozen.returncode or sha(frozen.stdout)!=digest:raise IntegrityFailure('frozen commit hash mismatch: '+name)
    if record.get('strict_json')!='utf8_duplicate_keys_nonfinite_surrogates_rejected_exact_types_rationals':raise IntegrityFailure('JSON contract mismatch')
    if record.get('case_timeout_seconds')!=10:raise IntegrityFailure('unregistered timeout')
    return record


def verify_panel(panel, freeze_record="/EXTERNAL/APPROVED-RECORD.json"):
    inventory_path=safe_relative(panel,'inventory.json')
    inventory_bytes=bounded_panel_bytes(inventory_path); seal=sha(inventory_bytes)
    if bounded_panel_bytes(safe_relative(panel,'inventory.json.sha256')).decode('ascii').strip()!=seal:raise IntegrityFailure('inventory/record seal mismatch')
    inventory=strict_loads(inventory_bytes)
    if type(inventory) is not dict or set(inventory)!={'schema_version','files','cases','provenance','blindness'} or inventory['schema_version']!='paper01_sealed_panel_v2':raise IntegrityFailure('invalid panel inventory')
    files=inventory['files']; cases=inventory['cases']
    if type(files) is not dict or type(cases) is not list or not cases:raise IntegrityFailure('empty or malformed panel')
    if type(inventory['provenance']) is not str or not inventory['provenance'] or inventory['blindness'] is not True:raise IntegrityFailure('missing panel provenance/blindness declaration')
    actual={p.relative_to(panel).as_posix() for p in panel.rglob('*') if p.is_file()}
    if actual!=set(files)|{'inventory.json','inventory.json.sha256'}:raise IntegrityFailure('extra/missing sealed panel files')
    verified_bytes={}
    for name,digest in sorted(files.items()):
        data=bounded_panel_bytes(safe_relative(panel,name))
        if type(digest) is not str or sha(data)!=digest:raise IntegrityFailure('tampered panel file: '+name)
        verified_bytes[name]=data
    if set(files)&{'inventory.json','inventory.json.sha256'}:raise IntegrityFailure('reserved inventory files cannot be case inputs')
    ids=set(); referenced=set()
    for row in cases:
        if type(row) is not dict or type(row.get('kind')) is not str or row.get('kind') not in {'focused','composite','invalid'}:raise IntegrityFailure('invalid case inventory')
        keys={'case_id','kind','family','payload','oracle' if row['kind']=='invalid' else 'golden'}
        if row['kind']!='invalid':keys|={'mandatory_targets'}
        if row['kind']=='composite':keys|={'mechanisms'}
        if set(row)!=keys or type(row['case_id']) is not str or not row['case_id'] or row['case_id'] in ids:raise IntegrityFailure('invalid/duplicate panel case identity')
        ids.add(row['case_id'])
        for k in ('payload','oracle' if row['kind']=='invalid' else 'golden'):
            if type(row[k]) is not str or row[k] not in files:raise IntegrityFailure('unsealed case input')
            referenced.add(row[k])
        if type(row['family']) is not str:raise IntegrityFailure('invalid family identity')
        if row['kind']=='invalid':validate_oracle(strict_loads(verified_bytes[row['oracle']]), row['family'])
        else:validate_targets(strict_loads(verified_bytes[row['golden']]), row['mandatory_targets'])
    if referenced!=set(files):raise IntegrityFailure('unreferenced panel inputs')
    validate_allocation(cases)
    # Preflight every frame before the caller can evaluate even the first case.
    for row in cases:
        try: encode_transport(case_request(row, verified_bytes, freeze_record), verified_bytes[row['payload']])
        except TransportFailure as error: raise IntegrityFailure('panel transport preflight: '+str(error)) from error
    inventory["verified_bytes"]=verified_bytes
    return inventory,seal


def validate_oracle(oracle, family=None):
    keys={'entry_point','primary_invariant','location','expected_stage','expected_code','acceptance_rule','valid_companion_or_minimal_change'}
    if type(oracle) is not dict or set(oracle)!=keys or any(type(v) is not str or (not v and k!='location') for k,v in oracle.items()):raise IntegrityFailure('invalid external rejection oracle')
    if oracle['location'] and (not oracle['location'].startswith('/') or re.search(r'~(?![01])',oracle['location'])):raise IntegrityFailure('oracle location must be an RFC 6901 pointer')
    from .rejection import STAGES
    taxonomy=strict_load(Path(__file__).with_name('rejection_contract.json'))
    identities={(r['stage'],r['code']) for r in taxonomy['codes'] if r['class']=='normative' and oracle['entry_point'] in r['entry_points']}
    if family is not None:
        coverage=coverage_contract()
        if family not in coverage['invalid'] or oracle['entry_point'] not in coverage['invalid'][family]['entry_points']:raise IntegrityFailure('entry point incompatible with invariant family')
        allowed=taxonomy['invalid_family_identities'][family]
        if [oracle['expected_stage'],oracle['expected_code']] not in allowed:raise IntegrityFailure('identity incompatible with invariant family')
    if (oracle['expected_stage'],oracle['expected_code']) not in identities:raise IntegrityFailure('unknown rejection stage/code')
    if oracle['entry_point'] not in ENTRY_POINTS or oracle['expected_stage'] not in STAGES or not oracle['expected_code'].isupper() or oracle['acceptance_rule']!='controlled_rejection_before_evaluation_no_report':raise IntegrityFailure('invalid rejection oracle identity/rule')


def evaluate_payload(payload_bytes, golden=None, oracle=None, expected_case_id=None):
    """Worker core. Instrument every Python function call in observer and metric modules."""
    from . import conformance, public, truth, evaluate
    calls={'observer':0,'metric':0}; computed=None
    def profile(frame,event,arg):
        if event=='call':
            module=frame.f_globals.get('__name__','')
            if module=='paper01_static.observers':calls['observer']+=1
            if module=='paper01_static.metrics':calls['metric']+=1
    previous=sys.getprofile();sys.setprofile(profile)
    try:
        payload=strict_loads(payload_bytes)
        if oracle is None:
            # Payload is a full case; the separate golden file supplies all targets.
            from copy import deepcopy
            case=deepcopy(payload)
            if type(case) is not dict or 'expectations' in case:raise IntegrityFailure('valid targets must be supplied only in the golden sidecar')
            if expected_case_id is not None and (type(case) is not dict or case.get('case_id')!=expected_case_id):raise IntegrityFailure('payload/inventory case identity mismatch')
            if type(golden) is not dict or set(golden)!={'expectations','annotations'}:raise IntegrityFailure('invalid golden format')
            from .contracts import obj, sequence, scalar
            obj(case, {'schema_version','case_id','status','provenance','blocks','truth','cohort','reporting','derivation','discriminates'}, '')
            sequence(case['blocks'], '/blocks', 'public_history', True)
            txids=[]
            for bi,b in enumerate(case['blocks']):
                obj(b, {'height','transactions'}, pointer(pointer('', 'blocks'), bi), 'public_history', {'id'})
                sequence(b['transactions'], pointer(pointer(pointer('', 'blocks'), bi), 'transactions'), 'public_history', True)
                for ti,t in enumerate(b['transactions']):
                    obj(t, {'id','coinbase','inputs','outputs'}, pointer(pointer(pointer(pointer('', 'blocks'), bi), 'transactions'), ti), 'public_history')
                    scalar(t['id'], str, pointer(pointer(pointer(pointer(pointer('', 'blocks'), bi), 'transactions'), ti), 'id'))
                    txids.append(t['id'])
            if type(golden['annotations']) is not dict or set(golden['annotations']) != set(txids):raise IntegrityFailure('golden annotations must equal transaction identity set exactly')
            case['expectations']=golden['expectations']
            for b in case['blocks']:
                for tx in b['transactions']:
                    if 'expectation' in tx:raise IntegrityFailure('valid annotations must be supplied only in the golden sidecar')
                    tx['expectation']=golden['annotations'][tx['id']]
            computed,mismatches=conformance.check_case(case,expected_case_id,allow_holdout=True)
            return {'outcome':'pass' if not mismatches else 'valid_mismatch','mismatches':mismatches,'calls':calls,'computed_sha256':sha(canonical_json(computed).encode())}
        entry=oracle['entry_point']
        validate_entry_envelope(entry, payload)
        if entry=='check_case':computed=conformance.check_case(payload,expected_case_id,allow_holdout=True)
        elif entry=='compute':computed=evaluate.compute(**payload)
        elif entry=='export_blocks':computed=public.export_blocks(payload)
        elif entry=='validate_truth':
            p=public.export_blocks(payload['blocks'], location='/blocks');computed=truth.validate_truth(p,payload['truth'],payload['cohort'])
        elif entry=='certify_protocol_enrollment':
            p=public.export_blocks(payload['blocks'], location='/blocks');v=truth.validate_ownership(p,payload['truth'],payload['cohort'])
            computed=truth.certify_protocol_enrollment(p,v,payload.get('certification_address_truth'))
        elif entry=='strict_json':computed=payload
        else:raise IntegrityFailure('unknown entry point')
        return {'outcome':'invalid_accepted','calls':calls,'report_produced':computed is not None}
    except Paper01Rejection as error:
        intended=(oracle is not None and (error.stage,error.code)==(oracle['expected_stage'],oracle['expected_code']))
        before=not any(calls.values()) and computed is None
        return {'outcome':'pass' if intended and before else 'evaluation_before_rejection' if not before else 'wrong_rejection',
                'stage':error.stage,'code':error.code,'location':error.location,'location_agrees':oracle is not None and error.location==oracle['location'],'calls':calls,'report_produced':computed is not None}
    except IntegrityFailure as error:
        return {'outcome':'integrity_failure','detail':str(error),'calls':calls,'report_produced':computed is not None}
    except Exception as error:
        return {'outcome':'uncontrolled_exception','exception':type(error).__name__,'detail':str(error),'calls':calls,'report_produced':computed is not None}
    finally:sys.setprofile(previous)


def case_request(row, verified_bytes, freeze_record):
    return {'expected_case_id':row['case_id'],'freeze_record':str(freeze_record) if freeze_record else None,
             'payload_length':len(verified_bytes[row['payload']]),
             'golden':strict_loads(verified_bytes[row['golden']]) if row['kind']!='invalid' else None,
             'oracle':strict_loads(verified_bytes[row['oracle']]) if row['kind']=='invalid' else None,
             'mandatory_targets':row.get('mandatory_targets', [])}


def subprocess_case(panel,row,timeout,*,freeze_record=None,command=None,verified_bytes=None):
    if verified_bytes is None:
        # Direct calls are synthetic diagnostics only; production supplies verified bytes.
        verified_bytes={k:safe_relative(panel,k).read_bytes() for k in (row['payload'], row.get('golden', row.get('oracle')))}
    request=case_request(row, verified_bytes, freeze_record)
    env=worker_environment()
    roots=worker_roots()
    bootstrap='import sys;sys.path[:]=%r;from paper01_static.acceptance import main;raise SystemExit(main(["--worker"]))' % roots
    try:
        frame=encode_transport(request,verified_bytes[row['payload']])
    except TransportFailure as error:return {'outcome':'transport_failure','detail':str(error)}
    try:
        started=time.monotonic()
        with tempfile.TemporaryDirectory() as cache:
            argv=command or [str(Path(sys.executable).resolve()),*WORKER_FLAGS,'-c',bootstrap]
            # Even test-only alternate commands get the production startup controls.
            if command is not None:
                code=argv[argv.index('-c')+1]
                argv=[argv[0],*WORKER_FLAGS,'-c','import sys;sys.path[:]=%r;'%roots+code]
            argv=[argv[0],*WORKER_FLAGS,'-X','pycache_prefix='+cache,*argv[len(WORKER_FLAGS)+1:]]
            run=subprocess.run(argv,input=frame,capture_output=True,env=env,timeout=timeout,cwd=cache)
            if any(Path(cache).iterdir()):raise IntegrityFailure('worker wrote bytecode cache')
        wall=time.monotonic()-started
    except subprocess.TimeoutExpired:return {'outcome':'timeout'}
    if run.returncode:return {'outcome':'crash','exit_status':run.returncode,'stderr_sha256':sha(run.stderr)}
    try:result=strict_loads(run.stdout)
    except Paper01Rejection:return {'outcome':'uncontrolled_worker_output'}
    if type(result) is not dict or 'outcome' not in result:return {'outcome':'uncontrolled_worker_output'}
    result.setdefault('execution', {})['case_wall_seconds']=wall
    return result


def assert_clean_freeze_checkout(record, checkout=REPOSITORY):
    head=subprocess.run(['git','rev-parse','HEAD'],cwd=checkout,env=worker_environment(),capture_output=True,text=True)
    status=subprocess.run(['git','status','--porcelain','--untracked-files=all'],cwd=checkout,env=worker_environment(),capture_output=True,text=True)
    if head.returncode or status.returncode or head.stdout.strip()!=record['freeze_identity']['commit'] or status.stdout:
        raise IntegrityFailure('acceptance requires clean checkout of freeze commit')


def run_panel(panel,freeze_record,destination):
    destination=Path(destination).resolve();panel=Path(panel).resolve();freeze_record=Path(freeze_record).resolve()
    for path in (destination,panel,freeze_record):
        if path==REPOSITORY or REPOSITORY in path.parents:raise PermissionError('holdout inputs/record/output must be outside repository')
    assert_startup_controls();assert_bytecode_controls();loaded_modules()
    record=verify_record(freeze_record);assert_clean_freeze_checkout(record);inventory,seal=verify_panel(panel, freeze_record)
    if {kind:sum((r['kind']!='invalid' if kind=='valid' else r['kind']=='invalid') for r in inventory['cases']) for kind in ('valid','invalid')}!=record['panel_counts']:raise IntegrityFailure('panel allocation mismatch')
    cases=[]
    for row in inventory['cases']:
        result=subprocess_case(panel,row,record['case_timeout_seconds'],freeze_record=freeze_record,verified_bytes=inventory['verified_bytes']);cases.append({'case_id':row['case_id'],**result})
    assert_startup_controls();assert_bytecode_controls();loaded_modules()
    result={'schema_version':'paper01_acceptance_report_v1','freeze_record_sha256':sha(freeze_record.read_bytes()),
            'freeze_identity':record['freeze_identity'],'panel_inventory_sha256':seal,
            'timeout_seconds':record['case_timeout_seconds'],'cases':cases,
            'pass':all(c['outcome']=='pass' for c in cases)}
    with destination.open('x',encoding='utf-8') as handle:handle.write(canonical_json(result))
    return 0 if result['pass'] else 1


def coverage_contract():
    return strict_load(Path(__file__).with_name('coverage_contract.json'))


def validate_allocation(cases):
    contract=coverage_contract()
    focused={f:0 for f in contract['focused']};invalid={f:0 for f in contract['invalid']};composites=0
    for row in cases:
        family=row['family'];kind=row['kind']
        if kind=='focused':
            if family not in focused:raise IntegrityFailure('unknown focused family')
            focused[family]+=1;targets=contract['focused'][family]['mandatory_targets']
        elif kind=='composite':
            if family!='composite' or type(row['mechanisms']) is not list or any(type(f) is not str for f in row['mechanisms']) or len(set(row['mechanisms']))<3 or not set(row['mechanisms'])<=set(focused):raise IntegrityFailure('invalid composite mechanism coverage')
            composites+=1
            targets=sorted(set(contract['composite']['mandatory_targets']).union(*(contract['focused'][f]['mandatory_targets'] for f in row['mechanisms'])))
        else:
            if family not in invalid:raise IntegrityFailure('unknown invalid family')
            invalid[family]+=1;continue
        if not target_set(row['mandatory_targets']) == target_set(targets):raise IntegrityFailure('mandatory target coverage map differs from family contract')
    if focused!={f:v['count'] for f,v in contract['focused'].items()} or composites!=6 or set(invalid.values())!={1}:raise IntegrityFailure('exact 24 focused / 6 composite / 12 invalid allocation required')


def validate_targets(golden, targets):
    def walk(value, path=''):
        yield path,value
        if type(value) is dict:
            for key,child in value.items():yield from walk(child,pointer(path,key))
        elif type(value) is list:
            for i,child in enumerate(value):yield from walk(child,pointer(path, i))
    nodes=list(walk(golden))
    target_set(targets)
    for target in targets:
        matches=[v for p,v in nodes if len(p.split('/'))==len(target.split('/')) and all(fnmatch.fnmatchcase(a,b) for a,b in zip(p.split('/'),target.split('/')))]
        if not matches:raise IntegrityFailure('missing mandatory golden target: '+target)
        # Empty edge/prior-output lists and explicitly permitted freshness-evidence
        # maps carry a comparison. Empty mechanism/report objects do not, except an
        # empty enrollment subset section beside a non-empty one (D7; O35).
        empty=[v for v in matches if type(v) is dict and not v]
        if empty and not target.endswith('strictly_preceding_output_evidence') and not (target=='/expectations/cohort_subsets*' and len(empty)<len(matches)):raise IntegrityFailure('empty mandatory comparison object: '+target)


def validate_entry_envelope(entry, payload):
    if entry in {'compute','validate_truth','certify_protocol_enrollment'}:
        keys={'blocks','truth','cohort'}|({'reporting'} if entry=='compute' else set())
        optional={'reporting'} if entry=='validate_truth' else {'certification_address_truth'} if entry=='certify_protocol_enrollment' else set()
        if type(payload) is not dict or set(payload)-keys-optional or not keys<=set(payload):
            raise Paper01Rejection('case_contract','ENTRY_ENVELOPE','','entry point requires its declared fields')
        for k in ('truth','cohort'):
            if type(payload[k]) is not dict:
                raise Paper01Rejection('case_contract','ENTRY_ENVELOPE',pointer('', k),'entry point requires object fields')
        for k,kind in (('blocks',list),('reporting',dict),('certification_address_truth',dict)):
            if k in payload and type(payload[k]) is not kind:
                raise Paper01Rejection('case_contract','ENTRY_ENVELOPE',pointer('',k),'entry point requires declared container types')
    elif entry=='check_case':
        if type(payload) is not dict:
            raise Paper01Rejection('case_contract','ENTRY_ENVELOPE','','case entry point requires object')
    elif entry=='export_blocks':
        if type(payload) is not list:
            raise Paper01Rejection('case_contract','ENTRY_ENVELOPE','','block entry point requires array')


def worker_roots():
    stdlib=Path(sysconfig.get_path('stdlib')).resolve()
    return [str(stdlib),str(stdlib/'lib-dynload'),str(Path(__file__).resolve().parents[1])]


def loaded_modules():
    assert_bytecode_controls()
    roots=[Path(p).resolve() for p in worker_roots()];result=[]
    for name,module in sorted(sys.modules.items()):
        filename=getattr(module,'__file__',None)
        spec=getattr(module,'__spec__',None)
        cached=getattr(spec,'cached',None)
        origin=getattr(spec,'origin',None)
        if cached and Path(cached).exists():raise IntegrityFailure('existing loaded-module bytecode cache: '+name)
        if (origin and str(origin).endswith(('.pyc','.pyo'))) or (filename and str(filename).endswith(('.pyc','.pyo'))):raise IntegrityFailure('bytecode module origin: '+name)
        if filename is None:continue
        path=Path(filename).resolve()
        if not any(path==root or root in path.parents for root in roots):raise IntegrityFailure('module outside frozen execution roots: '+name)
        if 'site-packages' in path.parts or 'dist-packages' in path.parts:raise IntegrityFailure('site module in isolated worker')
        result.append({'name':name,'file':str(path),'sha256':sha(path.read_bytes())})
    return result



class TransportFailure(ValueError):
    pass


def bounded_panel_bytes(path):
    with path.open('rb') as handle:data=handle.read(MAX_PANEL_FILE_BYTES+1)
    if len(data)>MAX_PANEL_FILE_BYTES:raise IntegrityFailure('panel file exceeds 8 MiB cap: '+path.name)
    return data


def worker_environment():
    return {'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8',**DECLARED_PYTHON_ENV}


def target_set(targets):
    if type(targets) is not list or any(type(p) is not str for p in targets) or len(set(targets))!=len(targets):
        raise IntegrityFailure('mandatory targets must be an array of distinct strings')
    return set(targets)


def encode_transport(header,payload):
    data=canonical_json(header).encode('utf-8')
    if len(data)>MAX_TRANSPORT_HEADER_BYTES:raise TransportFailure('header exceeds 4 MiB cap')
    if len(payload)>MAX_PANEL_FILE_BYTES:raise TransportFailure('payload exceeds panel-file cap')
    return struct.pack('!I',len(data))+data+payload


def read_transport(stream):
    prefix=stream.read(4)
    if len(prefix)!=4:raise TransportFailure('missing four-byte header length')
    size=struct.unpack('!I',prefix)[0]
    if not 0<size<=MAX_TRANSPORT_HEADER_BYTES:raise TransportFailure('header length outside 4 MiB bound')
    data=stream.read(size)
    if len(data)!=size:raise TransportFailure('truncated header')
    try:header=strict_loads(data)
    except Paper01Rejection as error:raise TransportFailure('header is not strict JSON: '+error.code) from error
    keys={'expected_case_id','freeze_record','payload_length','golden','oracle','mandatory_targets'}
    if type(header) is not dict or set(header)!=keys:raise TransportFailure('header field set mismatch')
    if type(header['expected_case_id']) is not str or not header['expected_case_id']:raise TransportFailure('invalid case identity')
    if type(header['freeze_record']) is not str or not header['freeze_record']:raise TransportFailure('sealed freeze record path required')
    if type(header['payload_length']) is not int or not 0<=header['payload_length']<=MAX_PANEL_FILE_BYTES:raise TransportFailure('invalid payload length')
    if (header['golden'] is None)==(header['oracle'] is None):raise TransportFailure('exactly one golden or oracle required')
    if type(header['golden'] if header['oracle'] is None else header['oracle']) is not dict:raise TransportFailure('sidecar must be an object')
    try:target_set(header['mandatory_targets'])
    except IntegrityFailure as error:raise TransportFailure(str(error)) from error
    payload=stream.read(header['payload_length'])
    if len(payload)!=header['payload_length'] or stream.read(1):raise TransportFailure('payload length mismatch or trailing bytes')
    return header,payload


def assert_bytecode_controls():
    """A new empty external cache root plus -B prevents reads and writes, including stdlib."""
    prefix=sys.pycache_prefix
    if not prefix or sys._xoptions.get('pycache_prefix')!=prefix:
        raise IntegrityFailure('fresh -X pycache_prefix required')
    path=Path(prefix)
    if not path.is_absolute() or path.is_symlink() or not path.is_dir():
        raise IntegrityFailure('bytecode prefix must be an existing external directory')
    resolved=path.resolve()
    if resolved==REPOSITORY or REPOSITORY in resolved.parents:
        raise IntegrityFailure('bytecode prefix inside checkout')
    if any(path.iterdir()):raise IntegrityFailure('bytecode prefix is not empty')
    return {'cache_reads':'disabled_by_fresh_empty_prefix','cache_directory_empty':True}


def assert_startup_controls():
    expected={'no_site':1,'no_user_site':1,'safe_path':1,'dont_write_bytecode':1,'hash_randomization':0}
    if any(getattr(sys.flags,k)!=v for k,v in expected.items()):raise IntegrityFailure('worker requires -s -S -B -P and effective PYTHONHASHSEED=0')
    actual={k:v for k,v in os.environ.items() if k.startswith('PYTHON')}
    if actual!=DECLARED_PYTHON_ENV:raise IntegrityFailure('undeclared or mismatched PYTHON environment')
    if 'site' in sys.modules or 'sitecustomize' in sys.modules:raise IntegrityFailure('site processing in worker')
    return expected


def worker_response(stream):
    try:request,payload=read_transport(stream)
    except TransportFailure as error:return {'outcome':'transport_failure','detail':str(error)}
    try:
        flags=assert_startup_controls();bytecode=assert_bytecode_controls()
        if sys.path!=worker_roots():raise IntegrityFailure('worker path mismatch')
        before=loaded_modules()
        started=time.monotonic();verify_record(Path(request['freeze_record']));identity_wall=time.monotonic()-started
        if request['golden'] is not None:validate_targets(request['golden'],request['mandatory_targets'])
        else:validate_oracle(request['oracle'])
        result=evaluate_payload(payload,request['golden'],request['oracle'],request['expected_case_id'])
        # Audit again even when evaluation returned a controlled payload failure.
        assert_startup_controls()
        after=loaded_modules();assert_bytecode_controls()
    except (IntegrityFailure,PermissionError,Paper01Rejection,OSError) as error:
        return {'outcome':'worker_integrity_failure','detail':str(error)}
    result['execution']={'sys_path':list(sys.path),'flags':flags,'bytecode':bytecode,'loaded_modules_before':before,'loaded_modules':after,'identity_verification_seconds':identity_wall,'case_timeout_seconds':10,'diagnostic_environment':{'platform':platform.platform(),'kernel_release':platform.release()}}
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--panel',type=Path);parser.add_argument('--freeze-record',type=Path);parser.add_argument('--report',type=Path)
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args(argv)
    if args.worker:
        result=worker_response(sys.stdin.buffer)
        sys.stdout.write(canonical_json(result));return 0
    if not all((args.panel,args.freeze_record,args.report)):parser.error('explicit sealed panel, freeze record and external report required')
    try:return run_panel(args.panel,args.freeze_record,args.report)
    except PermissionError as error:print('refusal: '+str(error),file=sys.stderr);return 2
    except (IntegrityFailure,Paper01Rejection,OSError,KeyError,TypeError,UnicodeError) as error:print('integrity failure: '+str(error),file=sys.stderr);return 3


if __name__=='__main__':raise SystemExit(main())
