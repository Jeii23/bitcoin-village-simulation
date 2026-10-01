"""Explicit, sealed-panel acceptance. Draft records always refuse; no holdouts are bundled."""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import sys
import sysconfig

from .rejection import Paper01Rejection, strict_load, strict_loads
from .public import canonical_json

REPOSITORY = Path(__file__).resolve().parents[3]
INSTRUMENT = 'research-instruments/paper01_stage_minus1'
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
            'stdlib_py_digest':sha(canonical_json(entries).encode()),'stdlib_py_count':len(entries),
            'platform':platform.platform(),'system':platform.system(),'release':platform.release(),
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
    if not sys.flags.no_user_site or not sys.dont_write_bytecode or os.environ.get('PYTHONHASHSEED')!='0':
        raise PermissionError('freeze commands require -B -s and PYTHONHASHSEED=0')
    import datetime
    try:
        timestamp=datetime.datetime.fromisoformat(record['utc_timestamp'].replace('Z','+00:00'))
        if timestamp.utcoffset()!=datetime.timedelta(0):raise ValueError('not UTC')
    except (ValueError,TypeError,AttributeError):raise IntegrityFailure('invalid UTC freeze timestamp')
    identity=record['freeze_identity']
    if type(identity) is not dict or set(identity)!={'commit','tree'}:raise IntegrityFailure('freeze identity fields')
    if not all(type(identity[k]) is str and len(identity[k])==40 and all(c in '0123456789abcdef' for c in identity[k]) for k in identity):raise IntegrityFailure('freeze identity hash')
    result=subprocess.run(['git','rev-parse',identity['commit']+'^{tree}'],cwd=checkout,capture_output=True,text=True)
    if result.returncode or result.stdout.strip()!=identity['tree']:raise IntegrityFailure('unknown/mismatched frozen commit tree')
    if record.get('interpreter')!=interpreter_identity():raise IntegrityFailure('interpreter/standard-library/platform mismatch')
    if record.get('panel_counts')!={'valid':30,'invalid':12}:raise IntegrityFailure('unregistered holdout allocation')
    expected=record.get('file_hashes')
    if type(expected) is not dict or not expected:raise IntegrityFailure('missing observer scope hashes')
    required={p.relative_to(checkout).as_posix() for p in (checkout/INSTRUMENT/'paper01_static').glob('*.py')}
    required|={INSTRUMENT+'/paper01_static/rejection_contract.json'}
    required|={INSTRUMENT+'/fixtures/observer_cases/SCHEMA.md'}
    required|={p.relative_to(checkout).as_posix() for p in (checkout/INSTRUMENT/'fixtures/observer_cases').glob('*.json')}
    required|={INSTRUMENT+'/holdout_author_materials/'+n for n in ('protocol_extracts.md','coverage_and_rejection_contract.md','materials_manifest.json')}
    if not required<=set(expected):raise IntegrityFailure('incomplete observer/author/runner scope')
    for name,digest in sorted(expected.items()):
        p=safe_relative(checkout,name)
        if sha(p.read_bytes())!=digest:raise IntegrityFailure('checkout hash mismatch: '+name)
        frozen=subprocess.run(['git','show',identity['commit']+':'+name],cwd=checkout,capture_output=True)
        if frozen.returncode or sha(frozen.stdout)!=digest:raise IntegrityFailure('frozen commit hash mismatch: '+name)
    if record.get('strict_json')!='utf8_duplicate_keys_nonfinite_surrogates_rejected_exact_types_rationals':raise IntegrityFailure('JSON contract mismatch')
    if record.get('case_timeout_seconds')!=10:raise IntegrityFailure('unregistered timeout')
    return record


def verify_panel(panel):
    inventory_path=panel/'inventory.json'; seal=verify_seal(inventory_path); inventory=strict_load(inventory_path)
    if type(inventory) is not dict or set(inventory)!={'schema_version','files','cases','provenance','blindness'} or inventory['schema_version']!='paper01_sealed_panel_v1':raise IntegrityFailure('invalid panel inventory')
    files=inventory['files']; cases=inventory['cases']
    if type(files) is not dict or type(cases) is not list or not cases:raise IntegrityFailure('empty or malformed panel')
    if type(inventory['provenance']) is not str or not inventory['provenance'] or inventory['blindness'] is not True:raise IntegrityFailure('missing panel provenance/blindness declaration')
    actual={p.relative_to(panel).as_posix() for p in panel.rglob('*') if p.is_file()}
    if actual!=set(files)|{'inventory.json','inventory.json.sha256'}:raise IntegrityFailure('extra/missing sealed panel files')
    for name,digest in sorted(files.items()):
        if type(digest) is not str or sha(safe_relative(panel,name).read_bytes())!=digest:raise IntegrityFailure('tampered panel file: '+name)
    ids=set(); referenced=set()
    for row in cases:
        if type(row) is not dict or row.get('kind') not in {'valid','invalid'}:raise IntegrityFailure('invalid case inventory')
        keys={'case_id','kind','payload','golden' if row['kind']=='valid' else 'oracle'}
        if set(row)!=keys or type(row['case_id']) is not str or not row['case_id'] or row['case_id'] in ids:raise IntegrityFailure('invalid/duplicate panel case identity')
        ids.add(row['case_id'])
        for k in keys-{'case_id','kind'}:
            if type(row[k]) is not str or row[k] not in files:raise IntegrityFailure('unsealed case input')
            referenced.add(row[k])
        if row['kind']=='invalid':validate_oracle(strict_load(safe_relative(panel,row['oracle'])))
    if referenced!=set(files):raise IntegrityFailure('unreferenced panel inputs')
    return inventory,seal


def validate_oracle(oracle):
    keys={'entry_point','primary_invariant','location','expected_stage','expected_code','acceptance_rule','valid_companion_or_minimal_change'}
    if type(oracle) is not dict or set(oracle)!=keys or any(type(v) is not str or not v for v in oracle.values()):raise IntegrityFailure('invalid external rejection oracle')
    from .rejection import STAGES
    taxonomy=strict_load(Path(__file__).with_name('rejection_contract.json'))
    identities={(r['stage'],r['code']) for r in taxonomy['codes']}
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
            case['expectations']=golden['expectations']
            for b in case['blocks']:
                for tx in b['transactions']:
                    if 'expectation' in tx:raise IntegrityFailure('valid annotations must be supplied only in the golden sidecar')
                    tx['expectation']=golden['annotations'][tx['id']]
            computed,mismatches=conformance.check_case(case,allow_holdout=True)
            return {'outcome':'pass' if not mismatches else 'valid_mismatch','mismatches':mismatches,'calls':calls,'computed_sha256':sha(canonical_json(computed).encode())}
        entry=oracle['entry_point']
        if entry=='check_case':computed=conformance.check_case(payload,allow_holdout=True)
        elif entry=='compute':computed=evaluate.compute(**payload)
        elif entry=='export_blocks':computed=public.export_blocks(payload)
        elif entry=='validate_truth':
            p=public.export_blocks(payload['blocks']);computed=truth.validate_truth(p,payload['truth'],payload['cohort'])
        elif entry=='certify_protocol_enrollment':
            p=public.export_blocks(payload['blocks']);v=truth.validate_ownership(p,payload['truth'],payload['cohort'])
            computed=truth.certify_protocol_enrollment(p,v,payload.get('certification_address_truth'))
        elif entry=='strict_json':computed=payload
        else:raise IntegrityFailure('unknown entry point')
        return {'outcome':'invalid_accepted','calls':calls,'report_produced':computed is not None}
    except Paper01Rejection as error:
        intended=(oracle is not None and (error.stage,error.code)==(oracle['expected_stage'],oracle['expected_code']))
        before=not any(calls.values()) and computed is None
        return {'outcome':'pass' if intended and before else 'evaluation_before_rejection' if not before else 'wrong_rejection',
                'stage':error.stage,'code':error.code,'location':error.location,'calls':calls,'report_produced':computed is not None}
    except Exception as error:
        return {'outcome':'uncontrolled_exception','exception':type(error).__name__,'detail':str(error),'calls':calls,'report_produced':computed is not None}
    finally:sys.setprofile(previous)


def subprocess_case(panel,row,timeout,*,freeze_record=None,command=None):
    request={'expected_case_id':row['case_id'],'freeze_record':str(freeze_record) if freeze_record else None,'payload_hex':safe_relative(panel,row['payload']).read_bytes().hex(),
             'golden':strict_load(safe_relative(panel,row['golden'])) if row['kind']=='valid' else None,
             'oracle':strict_load(safe_relative(panel,row['oracle'])) if row['kind']=='invalid' else None}
    env={'PATH':str(Path(sys.executable).resolve().parent),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8',
         'PYTHONHASHSEED':'0','PYTHONDONTWRITEBYTECODE':'1','PYTHONNOUSERSITE':'1','PYTHONPATH':str(Path(__file__).resolve().parents[1])}
    try:
        run=subprocess.run(command or [str(Path(sys.executable).resolve()),'-B','-s','-m','paper01_static.acceptance','--worker'],input=canonical_json(request),capture_output=True,text=True,env=env,timeout=timeout,cwd='/tmp')
    except subprocess.TimeoutExpired:return {'outcome':'timeout'}
    if run.returncode:return {'outcome':'crash','exit_status':run.returncode,'stderr_sha256':sha(run.stderr.encode())}
    try:result=strict_loads(run.stdout)
    except Paper01Rejection:return {'outcome':'uncontrolled_worker_output'}
    if type(result) is not dict or 'outcome' not in result:return {'outcome':'uncontrolled_worker_output'}
    return result


def run_panel(panel,freeze_record,destination):
    destination=Path(destination).resolve();panel=Path(panel).resolve();freeze_record=Path(freeze_record).resolve()
    for path in (destination,panel,freeze_record):
        if path==REPOSITORY or REPOSITORY in path.parents:raise PermissionError('holdout inputs/record/output must be outside repository')
    record=verify_record(freeze_record);inventory,seal=verify_panel(panel)
    if {kind:sum(r['kind']==kind for r in inventory['cases']) for kind in ('valid','invalid')}!=record['panel_counts']:raise IntegrityFailure('panel allocation mismatch')
    cases=[]
    for row in inventory['cases']:
        result=subprocess_case(panel,row,record['case_timeout_seconds'],freeze_record=freeze_record);cases.append({'case_id':row['case_id'],**result})
    result={'schema_version':'paper01_acceptance_report_v1','freeze_record_sha256':sha(freeze_record.read_bytes()),
            'freeze_identity':record['freeze_identity'],'panel_inventory_sha256':seal,
            'timeout_seconds':record['case_timeout_seconds'],'cases':cases,
            'pass':all(c['outcome']=='pass' for c in cases)}
    with destination.open('x',encoding='utf-8') as handle:handle.write(canonical_json(result))
    return 0 if result['pass'] else 1


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--panel',type=Path);parser.add_argument('--freeze-record',type=Path);parser.add_argument('--report',type=Path)
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args(argv)
    if args.worker:
        # Internal subprocess transport does not evaluate a panel or create evidence.
        request=strict_loads(sys.stdin.buffer.read())
        if not request.get('freeze_record'):
            print('worker refusal: sealed freeze record required',file=sys.stderr);return 2
        verify_record(Path(request['freeze_record']))
        result=evaluate_payload(bytes.fromhex(request['payload_hex']),request['golden'],request['oracle'],request.get('expected_case_id'))
        sys.stdout.write(canonical_json(result));return 0
    if not all((args.panel,args.freeze_record,args.report)):parser.error('explicit sealed panel, freeze record and external report required')
    try:return run_panel(args.panel,args.freeze_record,args.report)
    except PermissionError as error:print('refusal: '+str(error),file=sys.stderr);return 2
    except (IntegrityFailure,Paper01Rejection,OSError,KeyError,TypeError,UnicodeError) as error:print('integrity failure: '+str(error),file=sys.stderr);return 3


if __name__=='__main__':raise SystemExit(main())
