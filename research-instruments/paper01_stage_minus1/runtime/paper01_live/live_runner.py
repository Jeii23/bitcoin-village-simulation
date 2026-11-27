"""Execute O9 once and retain operational evidence next to the durable results."""
import json
import os
from pathlib import Path
import stat
from time import monotonic_ns, time_ns

from paper01_durable import Ledger, Refused, recover
from paper01_durable import common
from paper01_quote.funding import context_of
from paper01_quote.publish import COVERAGE_TAG, S4_NOTE
from paper01_runtime import psbt
from paper01_runtime.envelope import parse_response
from paper01_runtime.inventory import QUOTE_CONTEXTS
from paper01_runtime.records import Refusal
from paper01_signing.boundary import SigningRefusal, check_report
from paper01_signing.report import SigningRunner

from .attestation import ENDPOINT, EXPECTED_EXE_SHA256, GENESIS_HASH, detect_fs_model
from .core_process import (LIVE_SETTINGS, NS, CoreManager, _entries, copy_tree, elapsed_ms,
                           file_sha256, owned_path, sync_dir)
from .http_transport import LiveRefusal

RUNTIME = Path(__file__).resolve().parents[1]
BITCOIND = RUNTIME.parents[2] / '.tools/bitcoin-core/30.3/linux-amd64/bin/bitcoind'
TAG = 'paper01_o9_live_v1'
EVIDENCE_KIND = 'live_bitcoind_v30_3_regtest'
SCOPE_DEVIATIONS = [
    'Non-root host loopback with host PID and network namespace inodes.',
    'Unexercised controls: mount/network/PID namespaces, kernel tmpfs cap and cgroup CPU/RAM hard caps.',
    'Evidence on tmpfs is not host-crash durable until exported.',
]


def real_clock():
    return time_ns(), monotonic_ns()


def module_hashes():
    return sorted((path.relative_to(RUNTIME).as_posix(), file_sha256(path))
                  for package in ('runtime', 'durable', 'quote', 'signing', 'live')
                  for path in (RUNTIME / ('paper01_' + package)).rglob('*.py'))


def file_inventory(root):
    return {p.relative_to(root).as_posix(): file_sha256(p) for p, k, _ in _entries(root) if k == 'f'}


def export_evidence(source, dest, recovered):
    source, dest = Path(source).resolve(), owned_path(dest)
    if dest.is_relative_to(source) or source.is_relative_to(dest):
        raise LiveRefusal('EXPORT_PATH')
    files = file_inventory(source)
    copy_tree(source, dest, sync=True)
    sync_dir(dest.parent)
    if recover(str(dest)) != recovered or file_inventory(dest) != files:
        raise LiveRefusal('EXPORT_MISMATCH')
    return dict(directory=str(dest), file_count=len(files), inventory_sha256=common.digest(
        common.enc('paper01_o9_live_export_v1', files)), recover_parity=True)


def retained_response(ledger, directory, attempt):
    name = (ledger.outcome_of(attempt) or {}).get('name')
    if name:
        try:
            return parse_response((directory / name).read_bytes(), attempt)
        except Refusal:
            pass


def frozen_observations(ledger, directory, snap):
    wallets = {}
    for seq, context, *_ in snap['observations']:
        for attempt in ledger.observation_of(seq)['reads']:
            if ledger.attempt_of(attempt)['body']['method'] == 'getwalletinfo':
                obj = retained_response(ledger, directory, attempt)
                if obj and type(obj.get('result')) is dict:
                    wallets[seq] = context, obj['result']
                break
    comparisons = []
    for attempt, key, _, _, after in snap['fundings']:
        context = context_of(key)
        before = max((seq for seq, (ctx, _) in wallets.items() if ctx == context and seq < attempt),
                     default=None)
        post = after[0] if after and after[0] in wallets else None
        changed = None
        if before is not None and post is not None:
            a, b = wallets[before][1], wallets[post][1]
            changed = [k for k in sorted(a.keys() | b.keys())
                       if (k in a) != (k in b) or a.get(k) != b.get(k)]
        projected = {'descriptors', 'private_keys_enabled', 'avoid_reuse',
                     'external_signer', 'lastprocessedblock'}
        comparisons.append(dict(attempt=attempt, context=context, before=before, after=post,
            changed_fields=changed, changed_non_selection_fields=None if changed is None else
            sorted(set(changed) - projected)))
    observed = [row['changed_non_selection_fields'] for row in comparisons
                if row['changed_non_selection_fields'] is not None]
    return dict(comparisons=comparisons, walletinfo_count=len(wallets),
                non_selection_wallet_bookkeeping_changed=any(observed) if observed else None,
                s4_shared_observation_note=S4_NOTE,
                unobserved=['descriptor index', 'keypool index', 'registry-only reservations'])


def funding_measurements(ledger, directory, snap, transport):
    rows = []
    short = dict.fromkeys(('S4-c10', 'S4-c1'))
    for seq, key, state, _, _ in snap['fundings']:
        submitted = key['submitted_set']
        if key['state'] == 'S4' and type(submitted) is list and len(submitted) == 1:
            short[context_of(key)] = ledger.raw_error_of(seq)
        count = len(submitted) if type(submitted) is list else None
        obj = retained_response(ledger, directory, seq)
        result = obj.get('result') if obj else None
        if type(result) is dict and type(result.get('psbt')) is str:
            try:
                count = len(psbt.normalize(result['psbt']).parsed.tx.inputs)
            except Refusal:
                pass
        rows.append(dict(attempt=seq, key=key, mode=key['mode'], state=state,
                         elapsed_ms=transport.timings.get(seq), input_count=count))
    return rows, short


def cache_timings(ledger, directory):
    timings = []
    for path in sorted((directory / 'sanitized').glob('*.json')):
        raw = path.read_bytes()
        if raw.startswith(COVERAGE_TAG.encode() + b'\0'):
            for row in common.decode(COVERAGE_TAG, raw)['identities']:
                if row['status'] == 'disposed':
                    started = monotonic_ns()
                    ledger.record_of(row['key'])
                    timings.append([row['key'], elapsed_ms(started)])
    return timings


def _epilogue(ledger, directory, manager, report, record, replay_export_dir):
    transport = manager.transport
    blockers = set()
    try:
        manager.stop()
    except LiveRefusal as error:
        blockers.add(error.code)
    frozen_verified = False
    if manager.frozen_digests:
        try:
            frozen_verified = manager.verify_frozen_unchanged()
            if replay_export_dir is not None:
                manager.export_replay_bundle(replay_export_dir)
        except LiveRefusal as error:
            blockers.add(error.code)
    if not frozen_verified:
        blockers.add('frozen_snapshots_unverified')
    if any(not row['clean_shutdown'] for row in manager.launches):
        blockers.add('UNCLEAN_SHUTDOWN')
    if manager.first_refusal_code:
        blockers.add(manager.first_refusal_code)
    snap = ledger.live_snapshot()
    funding, short = funding_measurements(ledger, directory, snap, transport)
    if not all(short.values()):
        blockers.add('x_short_errors_incomplete')
    mining = [dict(attempt=row[0], elapsed_ms=transport.timings.get(row[0]))
              for row in report['telemetry'] if row[3] == 'generatetoaddress']
    errors = []
    for seq, context, role, name, *_ in report['telemetry']:
        if (ledger.outcome_of(seq) or {}).get('state') not in ('OK', 'PROPOSAL'):
            raw = retained_response(ledger, directory, seq)
            if raw and raw.get('error') is not None:
                errors.append(dict(attempt=seq, context=context, role=role, method=name,
                                   error=json.loads(json.dumps(raw['error'], default=int))))
    live = dict(tag=TAG, code_digest=record['code_digest'], fs_model=record['fs_model'],
        scope_deviations=SCOPE_DEVIATIONS, launches=manager.launches,
        probe_raw_trace=manager.probe_raw_trace, frozen_digests=manager.frozen_digests,
        frozen_verified_unchanged=frozen_verified, clone_verifications=manager.clone_verifications,
        x_short_errors=short, rpc_errors=errors, p_frozen_check=frozen_observations(ledger, directory, snap),
        timings_ms=dict(preparation=manager.timings.get('preparation_ms'),
            mining=mining, snapshots=manager.timings,
            restores=[row['restore_ms'] for row in manager.clone_verifications],
            funding=funding, post_run_cache_retrieval=cache_timings(ledger, directory)),
        peaks=dict(working_root_bytes=manager.peak_root_bytes, cpu_ticks_per_second=os.sysconf('SC_CLK_TCK'),
                   **{k: max(row['peaks'][k] for row in manager.launches) for k in ('rss_bytes', 'cpu_ticks')}),
        first_refusal_code=manager.first_refusal_code or (snap['stop'] or [None])[0],
        live_blockers=sorted(blockers), disclosure_findings=[],
        accepted=report['scientific_acceptance']['accepted'] and not blockers)
    secrets = (*manager.credentials.values(), *manager.passwords)
    payload = common.enc(TAG, live)
    try:
        check_report(payload, secrets)
        for path in (directory / 'sanitized').glob('*.json'):
            check_report(path.read_bytes(), secrets)
    except SigningRefusal:
        raise LiveRefusal('DISCLOSURE') from None
    try:
        ledger.write_sanitized(payload)
    except Refused as error:
        live.update(accepted=False, live_blockers=sorted(blockers | {error.code}))
    if live['accepted'] and ledger.live_snapshot()['state'] == 'OPEN':
        ledger.close()
    return live


def run_live_o9(evidence_dir, bitcoind_path=BITCOIND, work_root=None, export_evidence_dir=None,
                replay_export_dir=None, keep_work_root=False):
    directory = owned_path(evidence_dir)
    if work_root is not None and directory.is_relative_to(owned_path(work_root)):
        raise LiveRefusal('EVIDENCE_PATH')
    manager = CoreManager(bitcoind_path, work_root)
    ledger = None
    try:
        directory.mkdir(mode=0o700, exist_ok=True)
        info = directory.lstat()
        if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700 or any(directory.iterdir()):
            raise LiveRefusal('EVIDENCE_PATH')
        fs_model = detect_fs_model(directory)
        code_digest = common.code_digest(module_hashes())
        wall, mono = real_clock()
        manager.deadline = mono + 3600 * NS
        record = dict(profile=common.SIGNING_PROFILE, anchor=dict(wall_ns=wall, mono_ns=mono),
                      tolerance_ns=NS, reserve_ns=dict(read=5 * NS, funding=10 * NS,
                      signing_call=10 * NS, write=5 * NS, shutdown=10 * NS),
                      expected_identity=dict(version=300300, genesis_hash=GENESIS_HASH,
                      executable_digest=EXPECTED_EXE_SHA256, endpoint=ENDPOINT, chain='regtest'),
                      code_digest=code_digest, fs_model=fs_model)
        ledger = Ledger(str(directory), record, real_clock)
        started = monotonic_ns()
        manager.start_preparation()

        def prepare_quote(context):
            if context == QUOTE_CONTEXTS[0]:
                manager.timings['preparation_ms'] = elapsed_ms(started)
            manager.prepare_quote(context)

        runner = SigningRunner(ledger, manager.transport, manager.credentials, LIVE_SETTINGS, manager.attest,
                               prepare_quote=prepare_quote, prepare_clone=manager.prepare_clone,
                               evidence_kind=EVIDENCE_KIND)
        report = runner.run_all(close=False)
        manager.timings.setdefault('preparation_ms', elapsed_ms(started))
        live = _epilogue(ledger, directory, manager, report, record, replay_export_dir)
    finally:
        try:
            if keep_work_root:
                manager.stop()
            else:
                manager.cleanup()
        finally:
            if ledger is not None:
                ledger.release()
    recovered = recover(str(directory))
    if recovered.get('appended') is not None:
        recovered = recover(str(directory))  # Stable view after the RECOVERY append.
    exported = export_evidence(directory, export_evidence_dir, recovered) if export_evidence_dir else None
    return dict(report=report, live_report=live, recovered=recovered, exported=exported)
