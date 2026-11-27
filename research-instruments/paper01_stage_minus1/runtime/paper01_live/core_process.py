"""Owned daemon lifecycle and verified offline regtest snapshots."""
import hmac
import json
import os
from pathlib import Path
import secrets
import shutil
import stat
import subprocess
from decimal import Decimal
from threading import Lock
from time import monotonic_ns, sleep

from paper01_durable.common import digest, is_hash
from paper01_durable.derive import canon
from paper01_durable.seals import SLOT_REFS, SLOTS
from paper01_quote import TransportError
from paper01_runtime.envelope import request_object
from paper01_runtime.inventory import QUOTE_CONTEXTS
from paper01_runtime.rpc_contract import whitelist

from .attestation import (GENESIS_HASH, STARTUP_LIMIT_NS, build_attestation_bytes,
                          file_sha256, port_has_listener, verify_binary, verify_live_process)
from .http_transport import HttpTransport, LiveRefusal, USERS

PREPARATION = 'preparation'
VALIDATION = 'validation'
SCOPES = (PREPARATION, *QUOTE_CONTEXTS, VALIDATION)
STATES = ('S1', 'S2', 'S3', 'S4')
FLAGS = (
    '-regtest=1', '-server=1', '-daemon=0', '-txindex=1', '-norpccookiefile=1', '-nosettings=1',
    '-rpcbind=127.0.0.1:19443', '-rpcport=19443', '-rpcallowip=127.0.0.1/32',
    '-networkactive=0', '-listen=0', '-listenonion=0', '-connect=0', '-dnsseed=0',
    '-fixedseeds=0', '-discover=0', '-natpmp=0', '-maxconnections=0',
    '-fallbackfee=0', '-printtoconsole=0',
)
NS = 1_000_000_000
C10 = dict(consolidation=10000, long_term=10000, discard=10000, dust=3000,
           mempool_minimum=100, relay=100, avoid_reuse=False, avoid_partial_spends=False,
           ancestor_count=25, ancestor_size=101000, descendant_count=25, descendant_size=101000)
LIVE_SETTINGS = {
    PREPARATION: dict(networkactive=False, txindex=True),
    'c10': C10,
    'c1': dict(C10, consolidation=1000, long_term=1000),
}
VALIDATION_CONTEXT = {slot: ref['context'] for slot, ref in zip(SLOTS[1:], SLOT_REFS[1:])}


def elapsed_ms(start):
    return round((monotonic_ns() - start) / 1e6, 3)


def owned_path(path):
    path = Path(path)
    absolute = path.absolute()
    if '..' in path.parts or absolute != absolute.resolve():
        raise LiveRefusal('WORK_ROOT')
    return absolute


def _entries(root):
    if not stat.S_ISDIR(root.lstat().st_mode):
        raise LiveRefusal('SNAPSHOT_MISMATCH')
    for child in root.iterdir():
        info = child.lstat()
        if stat.S_ISDIR(info.st_mode):
            yield child, 'd', 0
            yield from _entries(child)
        elif stat.S_ISREG(info.st_mode):
            yield child, 'f', info.st_size
        else:
            raise LiveRefusal('SNAPSHOT_MISMATCH')


def _digest(roots):
    rows, files, total = [], 0, 0
    for prefix, root in roots:
        if prefix.parts:
            rows.append([prefix.as_posix(), 'd', None])
        for child, kind, size in _entries(root):
            rows.append([(prefix / child.relative_to(root)).as_posix(), kind,
                         file_sha256(child) if kind == 'f' else None])
            files += kind == 'f'
            total += size
    return digest(canon(sorted(rows))), files, total


def tree_digest(root):
    return _digest(((Path(), Path(root)),))


def private_file(path, raw):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def copy_tree(source, dest, *, omit=(), sync=False):
    dest.mkdir(mode=0o700)
    for path in sorted(source.iterdir()):
        if path.name in omit:
            continue
        target = dest / path.name
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            copy_tree(path, target, omit=omit, sync=sync)
        elif stat.S_ISREG(mode):
            with path.open('rb') as raw, os.fdopen(
                    os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as out:
                shutil.copyfileobj(raw, out)
                if sync:
                    out.flush()
                    os.fsync(out.fileno())
        else:
            raise LiveRefusal('SNAPSHOT_MISMATCH')
    if sync:
        sync_dir(dest)


class CoreManager:
    def __init__(self, bitcoind_path, work_root=None, transport=None,
                 deadline_mono_ns=None, storage_cap_bytes=2 * 1024**3):
        self.binary, self.exe_sha256 = verify_binary(bitcoind_path)
        self.root = owned_path(work_root or '/tmp/bvs-paper01-stage-minus1a-' + secrets.token_hex(8))
        try:
            os.mkdir(self.root, 0o700)
        except OSError:
            raise LiveRefusal('WORK_ROOT') from None
        self.root_identity = self._root_identity()
        self.transport = transport or HttpTransport()
        self.deadline = deadline_mono_ns if deadline_mono_ns is not None else monotonic_ns() + 3600 * NS
        self.storage_cap = storage_cap_bytes
        self.credentials = {scope: 'ref-' + secrets.token_hex(16) for scope in SCOPES}
        self.passwords = []
        self.launches = []
        self.probe_raw_trace = []
        self.frozen_digests = {}
        self.clone_verifications = []
        self.peak_root_bytes = 0
        self.timings = {}
        self.first_refusal_code = None
        self.tip_hash = None
        self.proc = None
        self.scope = None
        self.start_ticks = None
        self._metrics_lock = Lock()
        self.frozen = self.root / 'scratch/frozen'
        try:
            for subdir in ('credentials', 'core-data', 'wallets', 'scratch',
                           'scratch/frozen', 'scratch/process'):
                (self.root / subdir).mkdir(mode=0o700)
        except BaseException:
            self.cleanup()
            raise

    def _root_identity(self):
        info = self.root.lstat()
        return info.st_dev, info.st_ino, info.st_uid

    def _paths(self, scope):
        return self.root / 'core-data' / scope, self.root / 'wallets' / scope

    def _remaining(self, cutoff=None):
        deadline = self.deadline if cutoff is None else min(cutoff, self.deadline)
        seconds = (deadline - monotonic_ns()) / NS
        if seconds <= 0:
            raise LiveRefusal('STARTUP_TIMEOUT' if deadline < self.deadline else 'DEADLINE_EXHAUSTED')
        return seconds

    def _storage(self):
        current = 0
        for directory, _, files in os.walk(self.root):
            for name in files:
                try:
                    current += (Path(directory) / name).lstat().st_size
                except FileNotFoundError:
                    continue
        with self._metrics_lock:
            self.peak_root_bytes = max(current, self.peak_root_bytes)
        if current >= self.storage_cap:
            raise LiveRefusal('STORAGE_CAP')

    def _auth(self, scope, active_role):
        config = self.root / 'credentials' / scope
        config.mkdir(mode=0o700, exist_ok=True)
        target = config / 'server-auth.conf'
        target.unlink(missing_ok=True)
        auth = {}
        selected = ['rpcwhitelistdefault=1']
        lines = whitelist().splitlines()
        verifiers = []
        for role in (active_role, 'LIFE'):
            user = USERS[role]
            password = secrets.token_hex(24)
            salt = secrets.token_hex(16)
            hashed = hmac.digest(salt.encode(), password.encode(), 'sha256').hex()
            self.passwords.append(password)
            auth[role] = self.credentials[scope], user, password
            selected.append(next(line for line in lines if line.startswith('rpcwhitelist=' + user + ':')))
            verifiers.append(f'rpcauth={user}:{salt}${hashed}')
        private_file(target, ('\n'.join(selected + verifiers) + '\n').encode('ascii'))
        return auth, selected, target

    def _identity(self, *, enforce_limits=True):
        if self.proc is None or self.proc.poll() is not None:
            raise LiveRefusal('PROCESS_GONE')
        if enforce_limits:
            self._remaining()
            self._storage()
        core, _ = self._paths(self.scope)
        identity = verify_live_process(self.proc.pid, core, self.exe_sha256, self.start_ticks)
        with self._metrics_lock:
            row = self.launches[-1]
            for key in ('rss_bytes', 'cpu_ticks'):
                row['peaks'][key] = max(row['peaks'][key], identity[key])
        return identity

    def _wait_identity(self, cutoff):
        while True:
            remaining = self._remaining(cutoff)
            try:
                return self._identity()
            except LiveRefusal as error:
                if error.code not in ('LOCK_MISMATCH', 'SOCKET_BOUNDARY'):
                    raise
            sleep(min(remaining, 0.05))

    def _probe(self, role, name, params=None, route='/', *, cutoff=None, shutdown=False):
        started = monotonic_ns()
        status = None
        timeout = min(10 if shutdown else 5, self._remaining(cutoff))
        _, user, password = self.auth[role]
        try:
            status, raw = self.transport.probe_raw(
                user, password, route, canon(request_object(0, name, params or {})), timeout,
                identity_check=lambda: self._identity(enforce_limits=not shutdown))
            if status != 200:
                self.launches[-1]['probe_failure'] = dict(method=name, http_status=status)
                raise LiveRefusal('PROBE_HTTP')
            obj = json.loads(raw, parse_float=Decimal)
            if (type(obj) is not dict or obj.get('jsonrpc') != '2.0'
                    or type(obj.get('id')) is not int or obj['id'] != 0
                    or ('result' in obj) == (obj.get('error') is not None)):
                raise LiveRefusal('PROBE_RESPONSE')
            return obj
        except TransportError as error:
            raise LiveRefusal('PROBE_' + error.kind.upper()) from None
        except (ValueError, RecursionError):
            raise LiveRefusal('PROBE_RESPONSE') from None
        finally:
            self.probe_raw_trace.append([self.scope, role, name, status, elapsed_ms(started)])

    def _ready_call(self, name, cutoff, *, params=None, route='/', ready=None):
        while True:
            obj = self._probe(self.role, name, params, route, cutoff=cutoff)
            error = obj.get('error')
            if error is None:
                result = obj['result']
                if ready is None or ready(result):
                    return result
            elif type(error) is not dict or error.get('code') != -28:
                self.launches[-1]['probe_failure'] = dict(method=name, rpc_error=error)
                raise LiveRefusal('PROBE_RPC')
            sleep(min(0.1, self._remaining(cutoff)))

    def _readiness(self, core, cutoff):
        row = self.launches[-1]
        network = self._ready_call('getnetworkinfo', cutoff)
        row['network'] = {k: network.get(k) for k in ('version', 'networkactive', 'connections')}
        if row['network'] != dict(version=300300, networkactive=False, connections=0):
            raise LiveRefusal('NETWORK_READINESS')
        height, tip = (0, GENESIS_HASH) if self.scope == PREPARATION else (102, self.tip_hash)
        chain = self._ready_call('getblockchaininfo', cutoff)
        fields = ('chain', 'blocks', 'headers', 'initialblockdownload', 'bestblockhash')
        row['chain'] = {k: chain.get(k) for k in fields}
        if ((chain.get('chain'), chain.get('blocks'), chain.get('headers'), chain.get('bestblockhash'))
                != ('regtest', height, height, tip)
                or (height and chain.get('initialblockdownload') is not False)):
            raise LiveRefusal('CHAIN_READINESS')
        index = self._ready_call('getindexinfo', cutoff, params={'index_name': 'txindex'},
                                 ready=lambda result: result.get('txindex', {}).get('synced') is True)
        row['txindex'] = index['txindex']
        if row['txindex'].get('best_block_height') != height:
            raise LiveRefusal('INDEX_READINESS')
        pool = self._ready_call('getmempoolinfo', cutoff, ready=lambda result: result.get('loaded') is True)
        fees = {'mempoolminfee': 'mempool_minimum', 'minrelaytxfee': 'relay'}
        row['mempool'] = dict(loaded=True, size=pool.get('size'), **{k: str(pool.get(k)) for k in fees})
        if pool.get('size') != 0 or any(
                pool.get(k) != Decimal(LIVE_SETTINGS['c10'][setting]) / 100_000_000
                for k, setting in fees.items()):
            raise LiveRefusal('MEMPOOL_READINESS')
        if os.path.lexists(core / 'regtest/.cookie'):
            raise LiveRefusal('COOKIE_FILE')

    def _launch(self, scope, role, setting):
        self._remaining()
        self._storage()
        if port_has_listener():
            raise LiveRefusal('PORT_BUSY')
        self.auth, lines, conf = self._auth(scope, role)
        self.scope, self.role, self.setting = scope, role, setting
        self.start_ticks = None
        core, wallets = self._paths(scope)
        argv = [str(self.binary), *FLAGS, f'-datadir={core}', f'-walletdir={wallets}', f'-conf={conf}']
        if setting == 'c1':
            argv.append('-consolidatefeerate=0.00001000')
        log = self.root / 'scratch/process' / f'{scope}-{len(self.launches)}.log'
        with os.fdopen(os.open(log, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as stream:
            launch_mono = monotonic_ns()
            self.proc = subprocess.Popen(argv, env={'PATH': ''}, stdin=subprocess.DEVNULL,
                                         stdout=stream, stderr=subprocess.STDOUT, umask=0o077)
        row = dict(scope=scope, role=role, setting=setting, argv=argv, whitelist=lines,
                   startup_ns=None, clean_shutdown=False, returncode=None,
                   debug_log_sha256=None, parsed_arguments=[], peaks=dict(rss_bytes=0, cpu_ticks=0))
        self.launches.append(row)
        cutoff = launch_mono + STARTUP_LIMIT_NS
        identity = self._wait_identity(cutoff)
        self.start_ticks = identity['pid_start_ticks']
        row['identity'] = {k: v for k, v in identity.items() if k not in ('rss_bytes', 'cpu_ticks')}
        row['owned_listeners'] = [identity['endpoint']]
        self._readiness(core, cutoff)
        self.startup_ns = monotonic_ns() - launch_mono
        self._remaining(cutoff)
        row['startup_ns'] = self.startup_ns
        child = self.proc

        def check():
            if self.proc is not child:
                raise LiveRefusal('STALE_SCOPE')
            self._identity()

        self.transport.bind_scope(scope, self.auth, check)
        return cutoff

    def start_preparation(self):
        for path in self._paths(PREPARATION):
            path.mkdir(mode=0o700)
        self._launch(PREPARATION, 'PREP', PREPARATION)

    def attest(self, gate_key, generation):
        source = VALIDATION_CONTEXT.get(gate_key)
        scope = VALIDATION if source else gate_key
        setting = PREPARATION if scope == PREPARATION else (source or scope).rsplit('-', 1)[-1]
        if (scope, setting, gate_key if source else None) != (
                self.scope, self.setting, self.launches[-1].get('slot')):
            raise LiveRefusal('ATTESTATION_SCOPE')
        return build_attestation_bytes(self._identity(), scope, generation,
                                       LIVE_SETTINGS[setting], self.startup_ns)

    def _collect_log(self, core, row):
        path = core / 'regtest/debug.log'
        if path.is_file():
            row['debug_log_sha256'] = file_sha256(path)
            with path.open('rb') as stream:
                text = stream.read(2 * 1024**2).decode(errors='replace')
            row['parsed_arguments'] = [line for line in text.splitlines()
                if 'Command-line arg:' in line and not any(
                    key in line for key in ('rpcauth', 'rpcuser', 'rpcpassword'))]

    def stop(self):
        child = self.proc
        if child is None:
            return
        row = self.launches[-1]
        started = monotonic_ns()
        cutoff = started + 10 * NS
        try:
            obj = self._probe('LIFE', 'stop', cutoff=cutoff, shutdown=True)
            if obj.get('error') is not None or child.wait(timeout=self._remaining(cutoff)) != 0:
                raise LiveRefusal('UNCLEAN_SHUTDOWN')
            row['clean_shutdown'] = True
        except (LiveRefusal, subprocess.TimeoutExpired):
            raise LiveRefusal('UNCLEAN_SHUTDOWN') from None
        finally:
            self.transport.clear_scope()
            try:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        child.kill()
                child.wait()
            finally:
                self.proc = None
                self.auth = {}
                row['returncode'] = child.returncode
                row['shutdown_ms'] = elapsed_ms(started)
                self._collect_log(self._paths(self.scope)[0], row)

    def freeze_preparation(self, expected_tip_hash):
        if (self.proc is not None or not self.launches or self.launches[0]['scope'] != PREPARATION
                or not self.launches[0]['clean_shutdown'] or self.launches[0]['returncode'] != 0):
            raise LiveRefusal('UNCLEAN_SHUTDOWN')
        if not is_hash(expected_tip_hash):
            raise LiveRefusal('SNAPSHOT_MISMATCH')
        started = monotonic_ns()
        core, wallets = self._paths(PREPARATION)
        if {path.name for path in wallets.iterdir()} != {'technical', *STATES}:
            raise LiveRefusal('SNAPSHOT_MISMATCH')
        prep = self.frozen / PREPARATION
        prep.mkdir(mode=0o700)
        copy_tree(core, prep / 'core-data', omit=('.lock', 'debug.log'))
        copy_tree(wallets, prep / 'wallets')
        self.timings['full_snapshot_ms'] = elapsed_ms(started)
        wallet_times = {}
        for state in STATES:
            target = self.frozen / state
            target.mkdir(mode=0o700)
            copy_tree(prep / 'core-data', target / 'core-data')
            (target / 'wallets').mkdir(mode=0o700)
            started = monotonic_ns()
            copy_tree(prep / 'wallets' / state, target / 'wallets' / state)
            wallet_times[state] = elapsed_ms(started)
        self.timings['wallet_only_copy_ms'] = wallet_times
        self._storage()
        for name in (PREPARATION, *STATES):
            target = self.frozen / name
            self.frozen_digests[name] = tree_digest(target)
            for path, kind, _ in _entries(target):
                path.chmod(0o500 if kind == 'd' else 0o400)
            target.chmod(0o500)
        self.tip_hash = expected_tip_hash

    def _restore(self, scope, context):
        self._remaining()
        self.stop()
        if self.scope is not None and self.scope != PREPARATION:
            for path in self._paths(self.scope):
                shutil.rmtree(path)
            self.scope = None
        started = monotonic_ns()
        state, setting = context.split('-')
        source = self.frozen / state
        core, wallets = self._paths(scope)
        copy_tree(source / 'core-data', core)
        copy_tree(source / 'wallets', wallets)
        clone = _digest(((Path('core-data'), core), (Path('wallets'), wallets)))
        expected = self.frozen_digests[state]
        matched = clone == expected and os.listdir(wallets) == [state]
        self.clone_verifications.append(dict(scope=scope, source=context, matched=matched,
            clone_sha256=clone[0], frozen_sha256=expected[0], files=clone[1],
            bytes=clone[2], restore_ms=elapsed_ms(started)))
        if not matched:
            raise LiveRefusal('SNAPSHOT_MISMATCH')
        return state, setting

    def prepare_quote(self, context):
        if context not in QUOTE_CONTEXTS:
            raise LiveRefusal('ATTESTATION_SCOPE')
        self._prepare(context, context)

    def prepare_clone(self, slot):
        self._prepare(VALIDATION, VALIDATION_CONTEXT[slot], slot)

    def _prepare(self, scope, context, slot=None):
        try:
            if not self.frozen_digests and context == QUOTE_CONTEXTS[0] and slot is None:
                chain = self._ready_call('getblockchaininfo', self.deadline)
                if chain.get('blocks') != 102:
                    raise LiveRefusal('CHAIN_READINESS')
                self.stop()
                self.freeze_preparation(chain.get('bestblockhash'))
            if not self.frozen_digests:
                raise LiveRefusal('SNAPSHOT_MISMATCH')
            state, setting = self._restore(scope, context)
            cutoff = self._launch(scope, 'VALID' if slot else 'QUOTE', setting)
            self.launches[-1]['slot'] = slot
            loaded = []
            if slot is None:
                self._ready_call('loadwallet', cutoff, params=dict(filename=state, load_on_startup=False))
                tip = dict(hash=self.tip_hash, height=102)
                self._ready_call('getwalletinfo', cutoff, route='/wallet/' + state,
                                 ready=lambda result: result.get('lastprocessedblock') == tip)
                loaded.append(state)
            if self._ready_call('listwallets', cutoff) != loaded:
                raise LiveRefusal('WALLET_ISOLATION')
        except LiveRefusal as error:
            self.first_refusal_code = self.first_refusal_code or error.code
            raise

    def verify_frozen_unchanged(self):
        if any(tree_digest(self.frozen / name) != self.frozen_digests.get(name)
               for name in (PREPARATION, *STATES)):
            raise LiveRefusal('SNAPSHOT_MISMATCH')
        return True

    def export_replay_bundle(self, dest_dir):
        self.verify_frozen_unchanged()
        path = owned_path(dest_dir)
        if path.is_relative_to(self.root):
            raise LiveRefusal('EXPORT_PATH')
        copy_tree(self.frozen, path, sync=True)
        private_file(path / 'live-settings.json', canon(LIVE_SETTINGS))
        for state, expected in self.frozen_digests.items():
            if tree_digest(path / state) != expected:
                raise LiveRefusal('SNAPSHOT_MISMATCH')
        sync_dir(path)
        sync_dir(path.parent)

    def cleanup(self):
        try:
            self.stop()
        finally:
            if self._root_identity() != self.root_identity or self.root_identity[2] != os.getuid():
                raise LiveRefusal('WORK_ROOT')
            for name, _, _ in os.walk(self.frozen):
                path = Path(name)
                if path.lstat().st_uid != os.getuid():
                    raise LiveRefusal('WORK_ROOT')
                path.chmod(0o700)
            shutil.rmtree(self.root)
