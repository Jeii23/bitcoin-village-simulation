"""Core lifecycle and RPC evidence."""
import base64
from dataclasses import dataclass, replace
from decimal import Decimal
import hmac
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
from threading import Lock
from time import monotonic, sleep

from paper01_durable.common import digest
from paper01_durable.derive import canon
from paper01_live.attestation import (GENESIS_HASH, STARTUP_LIMIT_NS, detect_fs_model,
									  port_has_listener, verify_binary, verify_live_process)
from paper01_live.core_process import (FLAGS, LIVE_SETTINGS, copy_tree, owned_path,
									   private_file, tree_digest)
from paper01_live.http_transport import LiveRefusal, USERS
from paper01_runtime import envelope, rpc_contract
from paper01_runtime.rpc_contract import whitelist
from paper01_runtime.records import btc, outpoint

WALLETS = ('technical', 'S1', 'S2', 'S3', 'S4')
PORT = 19443
MAX_STORAGE = 2 * 1024**3
MAX_RESPONSE = 8 * 1024**2
FUND = 'walletcreatefundedpsbt'
SIGN = 'walletprocesspsbt'
BLOCKED_MANUAL = (FUND, 'sendrawtransaction', 'generatetoaddress')
ALGORITHM = re.compile(rb'Coin Selection: Algorithm:([^,\r\n]+), Waste Metric Score:-?\d+')
ADDRESS = re.compile(r'bcrt1q[0-9a-z]{38}')



class O9CaseRefusal(ValueError):
	def __init__(self, code, detail=None):
		self.code, self.detail = code, detail
		super().__init__(code if detail is None else f'{code}: {detail}')


def require(condition, code, detail=None):
	if not condition:
		raise O9CaseRefusal(code, detail)


def point(pair, sequence=False):
	row = dict(zip(('txid', 'vout'), pair, strict=True))
	outpoint(row)
	if sequence:
		row['sequence'] = 4294967294
	return row


def sat(value):
	return envelope.amount_sats(Decimal(value))


def milliseconds(started):
	return round((monotonic() - started) * 1000, 3)


def unspent_params(parent=False):
	return dict(minconf=0 if parent else 1, maxconf=9999999, addresses=[],
				include_unsafe=bool(parent), query_options={})


def outputs(rows):
	require(rows and len({address for address, _ in rows}) == len(rows), 'OUTPUTS')
	require(all(ADDRESS.fullmatch(address) for address, _ in rows), 'ADDRESS')
	return [{address: btc(value)} for address, value in rows]


def funding_params(wallet, recipient, amount, change, position, exact, parent=False):
	require(wallet in WALLETS[1:] and ADDRESS.fullmatch(change) and change != recipient
			and type(position) is int and position in (0, 1), 'FUNDING_INTENT')
	params = rpc_contract.method(FUND).template
	params['inputs'] = [point(pair, sequence=True) for pair in exact or ()]
	params['outputs'] = outputs([(recipient, amount)])
	params['options'].update(add_inputs=exact is None, changeAddress=change,
							 changePosition=position, minconf=0 if parent else 1,
							 include_unsafe=bool(parent))
	return params


def create_params(inputs, rows):
	return dict(inputs=[point(p, sequence=True) for p in inputs], outputs=outputs(rows),
				locktime=0, replaceable=False, version=2)


@dataclass(frozen=True)
class Dispatch:
	status: str
	result: object
	error: object
	raw_sha256: str
	number: int
	algorithm: str | None


def response(raw, status, number):
	if status != 200:
		return 'UNRESOLVED_TRANSIENT', None, dict(fault='http_status', detail=status)
	try:
		obj = json.loads(raw, parse_float=Decimal, parse_constant=envelope.constant,
						 object_pairs_hook=envelope.unique)
		if (type(obj) is not dict or set(obj) - {'jsonrpc', 'id', 'result', 'error'}
				or obj.get('jsonrpc') != '2.0' or type(obj.get('id')) is not int
				or obj['id'] != number):
			raise ValueError
		error = obj.get('error')
		if (error is not None and obj.get('result') is None and type(error) is dict
				and set(error) == {'code', 'message'} and type(error['code']) is int
				and type(error['message']) is str):
			return 'RPC_ERROR', None, error
		if error is None and 'result' in obj:
			return 'OK', obj['result'], None
		raise ValueError
	except (ValueError, UnicodeError, RecursionError):
		return 'UNRESOLVED_TRANSIENT', None, dict(fault='malformed_envelope', detail='JSON-RPC 2.0')


class Session:
	def __init__(self, binary, root, deadline, storage):
		require(type(deadline) in (int, float) and 0 < deadline <= 3600, 'DEADLINE_CONFIG')
		require(type(storage) is int and 0 < storage <= MAX_STORAGE, 'STORAGE_CONFIG')
		require(os.getuid() != 0, 'ROOT_EXECUTION')
		self.started = monotonic()
		self.deadline = self.started + deadline
		self.storage = storage
		self.binary, self.binary_sha256 = verify_binary(binary)
		self.root = owned_path(root or '/tmp/bvs-paper01-r3-' + secrets.token_hex(8))
		self.fs_model = detect_fs_model(self.root.parent)
		self.root.mkdir(mode=0o700)
		self.path = self.root / 'active'
		self.raw_dir = self.root / 'raw'
		self.proc = None
		self.passwords = []
		self.trace = []
		self.launches = []
		self.snapshots = {}
		self.restores = []
		self.peak = self.funding = self.signing = 0
		self._rpc_lock = Lock()
		self.raw_dir.mkdir(mode=0o700)

	def remaining(self, cutoff=None):
		remaining = min(self.deadline, cutoff or self.deadline) - monotonic()
		require(remaining > 0, 'DEADLINE_EXHAUSTED')
		return remaining

	def storage_check(self):
		total = sum((Path(directory) / name).stat().st_size
					for directory, _, files in os.walk(self.root) for name in files)
		self.peak = max(self.peak, total)
		require(total <= self.storage, 'STORAGE_CAP')

	def _auth_config(self):
		lines = whitelist().splitlines()
		config, verifiers = [lines[0]], []
		self.auth = {}
		for role in (self.role, 'LIFE'):
			user = USERS[role]
			line = next(line for line in lines if line.startswith(f'rpcwhitelist={user}:'))
			if role == 'PREP' and self.scope == 'C08':
				line += ',lockunspent'
			if role in ('QUOTE', 'VALID') and self.parent:
				line += ',getmempoolentry'
			config.append(line)
			salt, password = secrets.token_hex(16), secrets.token_hex(24)
			verifier = hmac.digest(salt.encode(), password.encode(), 'sha256').hex()
			self.passwords.append(password)
			self.auth[role] = (user, password, frozenset(line.split(':', 1)[1].split(',')))
			verifiers.append(f'rpcauth={user}:{salt}${verifier}')
		path = self.path / 'auth.conf'
		config_bytes = '\n'.join(config + verifiers) + '\n'
		private_file(path, config_bytes.encode('ascii'))
		return path, config

	def _identity(self):
		require(self.proc is not None and self.proc.poll() is None, 'PROCESS_GONE')
		return verify_live_process(self.proc.pid, self.core, self.binary_sha256, self.start_ticks)

	def _launch(self, scope, role, setting, *, parent=None, tip=None):
		self.remaining()
		self.storage_check()
		require(len(self.launches) < 40, 'LAUNCH_CAP')
		require(not port_has_listener(), 'PORT_BUSY')
		self.scope, self.role, self.setting, self.parent = scope, role, setting, parent
		self.core = self.path / 'core'
		self.start_ticks = None
		conf, lines = self._auth_config()
		flags = list(FLAGS)
		if setting == 'c1':
			flags.append('-consolidatefeerate=0.00001000')
		if scope == 'C14-manual':
			flags.append('-wallet=S1')
		if role == 'QUOTE':
			flags.append('-debug=selectcoins')
		argv = [str(self.binary), *flags, f'-datadir={self.core}',
				f'-walletdir={self.path / "wallets"}', f'-conf={conf}']
		started = monotonic()
		with open(self.path / 'process.log', 'xb', opener=_private_open) as log:
			self.proc = subprocess.Popen(argv, env={'PATH': ''}, stdin=subprocess.DEVNULL,
										 stdout=log, stderr=subprocess.STDOUT, umask=0o077)
		row = dict(scope=scope, role=role, setting=setting, flags=flags, whitelist=lines,
				   pre_auth_attested=False, stop_attested=False, clean_shutdown=False)
		self.launches.append(row)
		cutoff = started + STARTUP_LIMIT_NS / 1e9
		while True:
			self.remaining(cutoff)
			try:
				identity = self._identity()
				break
			except LiveRefusal as exc:
				if exc.code not in ('SOCKET_BOUNDARY', 'LOCK_MISMATCH'):
					raise
			sleep(min(0.03, self.remaining(cutoff)))
		self.start_ticks = identity['pid_start_ticks']
		row.update(identity=identity, pre_auth_attested=True)
		self._readiness(tip, cutoff)
		row['startup_ms'] = milliseconds(started)

	def _readiness(self, tip, cutoff):
		expected = dict(version=300300, networkactive=False, connections=0)
		network = self._ready('getnetworkinfo', cutoff)
		require({k: network[k] for k in expected} == expected, 'NETWORK_READINESS')
		chain = self._ready('getblockchaininfo', cutoff)
		tip = tip or dict(height=0, hash=GENESIS_HASH)
		height = tip['height']
		require((chain['chain'], chain['blocks'], chain['headers'], chain['bestblockhash']) ==
				('regtest', height, height, tip['hash']), 'CHAIN_READINESS')
		index = self._ready('getindexinfo', cutoff, {'index_name': 'txindex'},
							lambda r: r['txindex']['synced'])['txindex']
		require(index['best_block_height'] == height, 'INDEX_READINESS')
		pool = self._ready('getmempoolinfo', cutoff, ready=lambda r: r['loaded'] is True)
		require(pool['size'] == bool(self.parent), 'MEMPOOL_READINESS')
		fees = dict(relay=sat(pool['minrelaytxfee']), mempool_minimum=sat(pool['mempoolminfee']))
		require(all(value == LIVE_SETTINGS['c10'][k] for k, value in fees.items()), 'MEMPOOL_FEES')
		require(not os.path.lexists(self.core / 'regtest/.cookie'), 'COOKIE_FILE')
		row = self.launches[-1]
		row.update(network=expected, chain=tip, txindex=index,
				   mempool=dict(loaded=True, size=pool['size'], **fees))
		if self.parent:
			row['mempool']['entry'] = self.mempool_entry()

	def _ready(self, method, cutoff, params=None, ready=lambda _: True):
		while True:
			result = self.call(method, params, timeout=min(5, self.remaining(cutoff)))
			if result.status == 'OK':
				if ready(result.result):
					return result.result
			elif result.status != 'RPC_ERROR' or result.error['code'] != -28:
				raise O9CaseRefusal('READINESS_RPC', (method, result.status, result.error))
			sleep(min(0.05, self.remaining(cutoff)))

	def mempool_entry(self):
		entry = self.get('getmempoolentry', dict(txid=self.parent))
		result = dict(txid=self.parent, **{name: entry[name] for name in (
			'vsize', 'ancestorcount', 'ancestorsize', 'descendantcount', 'descendantsize')})
		result.update(fee_sats=sat(entry['fees']['base']),
					  ancestorfees_sats=sat(entry['fees']['ancestor']))
		require(result['ancestorcount'] == result['descendantcount'] == 1, 'PARENT_TOPOLOGY')
		return result

	def _check_call(self, method, params, wallet, role):
		require(method in self.auth[role][2], 'RPC_WHITELIST', method)
		if self.scope == 'C14-manual':
			require(method not in BLOCKED_MANUAL, 'MANUAL_RPC')
			if method == 'createpsbt':
				require(len(params['inputs']) == len(params['outputs']) == 1, 'MANUAL_SHAPE')
		if method == 'getmempoolentry':
			require(wallet is None and params == {'txid': self.parent}, 'PARENT_RPC')
		elif method == 'lockunspent':
			require(wallet == 'S1' and params['persistent'] is True and params['unlock'] is False,
					'PERSISTENT_LOCK_PARAMS')
		else:
			spec = rpc_contract.method(method)
			require((wallet in WALLETS if spec.route_kind == 'wallet' else wallet is None)
					and params.keys() <= spec.template.keys(), 'RPC_SCOPE', method)
			if method == FUND:
				opts = params['options']
				require(opts['lockUnspents'] is False and
						(self.parent or not opts['include_unsafe']), 'FUNDING_OPTIONS')

	def call(self, method, params=None, wallet=None, *, role=None, timeout=5, shutdown=False):
		params = {} if params is None else params
		role = role or self.role
		self._check_call(method, params, wallet, role)
		with self._rpc_lock:
			if not shutdown:
				timeout = min(timeout, self.remaining())
				self.storage_check()
			if method == FUND:
				require(self.funding < 400, 'FUNDING_CAP')
				self.funding += 1
			if method == SIGN:
				require(self.signing < 40, 'SIGNING_CAP')
				self.signing += 1
			route = '/' if wallet is None else '/wallet/' + wallet
			self._identity()
			log = self.core / 'regtest/debug.log'
			offset = log.stat().st_size if method == FUND else None
			user, password, _ = self.auth[role]
			reply = self._exchange(method, params, route, role, PORT, timeout, (user, password))
			if offset is not None:
				with log.open('rb') as handle:
					handle.seek(offset)
					algorithms = ALGORITHM.findall(handle.read())
				if algorithms and algorithms[-1] != b'manual':
					label = algorithms[-1].decode('ascii')
					reply = replace(reply, algorithm=label)
			if not shutdown:
				self.storage_check()
			return reply

	def _exchange(self, method, params, route, role, port, timeout, auth=None):
		number = len(self.trace) + 1
		started = monotonic()
		headers = {'Content-Type': 'application/json', 'Connection': 'close'}
		if auth is not None:
			headers['Authorization'] = 'Basic ' + base64.b64encode(':'.join(auth).encode()).decode()
		client = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout)
		status, raw, fault = None, None, None
		try:
			client.request('POST', route, canon(envelope.request_object(number, method, params)), headers)
			reply = client.getresponse()
			status = reply.status
			raw = reply.read(MAX_RESPONSE + 1)
			if len(raw) > MAX_RESPONSE:
				fault = dict(fault='size_limit', detail=MAX_RESPONSE)
		except (OSError, http.client.HTTPException) as exc:
			fault = dict(fault=type(exc).__name__, detail=str(exc))
		finally:
			client.close()
		archive = dict(method=method, route=route, role=role, params=params, http_status=status,
					   raw_response_b64=None if raw is None else base64.b64encode(raw).decode(),
					   response_sha256=None if raw is None else digest(raw))
		serialized = canon(archive)
		sha = digest(serialized)
		path = self.raw_dir / f'{sha}.json'
		if not path.exists():
			private_file(path, serialized)
		self.trace.append(dict(dispatch=number, method=method, route=route, role=role,
							   launch=len(self.launches) if port == PORT else None,
							   elapsed_ms=milliseconds(started),
							   raw_dispatch_sha256=sha))
		state, result, error = ('UNRESOLVED_TRANSIENT', None, fault) if fault else response(raw, status, number)
		return Dispatch(state, result, error, sha, number, None)

	def get(self, method, params=None, wallet=None):
		reply = self.call(method, params, wallet)
		require(reply.status == 'OK', 'RPC_REQUIRED', (method, reply.status, reply.error))
		return reply.result

	def prepare(self, scope):
		self.discard()
		self.path.mkdir(mode=0o700)
		for name in ('core', 'wallets'):
			(self.path / name).mkdir(mode=0o700)
		self._launch(scope, 'PREP', 'manual')

	def freeze(self, name, tip, parent=None):
		self.stop()
		require(self.launches[-1]['clean_shutdown'], 'UNCLEAN_SHUTDOWN')
		started = monotonic()
		target = self.root / name
		omitted = ('.lock', 'debug.log', 'auth.conf', 'process.log', 'peers.dat')
		if not parent:
			omitted += ('mempool.dat',)
		copy_tree(self.path, target, omit=omitted)
		require((target / 'core/regtest/mempool.dat').is_file() == bool(parent), 'SNAPSHOT_MEMPOOL')
		measured = tree_digest(target)
		for entry in sorted(target.rglob('*'), key=lambda p: -len(p.parts)):
			entry.chmod(0o500 if entry.is_dir() else 0o400)
		target.chmod(0o500)
		self.snapshots[name] = dict(tree_sha256=measured[0], files=measured[1], bytes=measured[2],
									tip=tip, parent=parent,
									freeze_ms=milliseconds(started))
		self.storage_check()
		self.discard()

	def restore(self, name, scope, role, setting, wallets):
		self.discard()
		started = monotonic()
		snapshot = self.snapshots[name]
		source = self.root / name
		copy_tree(source, self.path)
		expected = tuple(snapshot[k] for k in ('tree_sha256', 'files', 'bytes'))
		require(tree_digest(self.path) == expected == tree_digest(source), 'SNAPSHOT_MISMATCH')
		self.restores.append(dict(scope=scope, source=name, matched=True, tree_sha256=expected[0],
								  restore_ms=milliseconds(started)))
		self._launch(scope, role, setting, parent=snapshot['parent'], tip=snapshot['tip'])
		if role != 'PREP':
			for wallet in wallets:
				self.get('loadwallet', dict(filename=wallet, load_on_startup=False))
		require(sorted(self.get('listwallets')) == sorted(wallets), 'WALLET_ISOLATION')
		if self.parent:
			coins = self.get('listunspent', unspent_params(True), 'S1')
			require(len(coins) == 2 and all(c['txid'] == self.parent and c['confirmations'] == 0
											for c in coins), 'RESTORED_UNCONFIRMED')

	def stop(self):
		child = self.proc
		if child is None:
			return
		row = self.launches[-1]
		started = monotonic()
		try:
			reply = self.call('stop', role='LIFE', shutdown=True)
			row['stop_attested'] = True
			require(reply.status == 'OK' and child.wait(timeout=10) == 0, 'UNCLEAN_SHUTDOWN')
			row['clean_shutdown'] = True
		finally:
			if child.poll() is None:
				child.terminate()
				try:
					child.wait(timeout=2)
				except subprocess.TimeoutExpired:
					child.kill()
					child.wait(timeout=5)
			row.update(returncode=child.returncode, shutdown_ms=milliseconds(started))
			self.proc = None
			self.auth = {}

	def discard(self):
		self.stop()
		if self.path.exists():
			shutil.rmtree(self.path)

	def frozen_unchanged(self):
		return all(tree_digest(self.root / name) == tuple(
			snapshot[k] for k in ('tree_sha256', 'files', 'bytes'))
				   for name, snapshot in self.snapshots.items())

	def cleanup(self):
		try:
			self.stop()
		finally:
			for name in self.snapshots:
				target = self.root / name
				target.chmod(0o700)
				for entry in target.rglob('*'):
					if entry.is_dir():
						entry.chmod(0o700)
			shutil.rmtree(self.root)

	def faults(self, wallet, params):
		require(self.proc is None, 'FAULT_LIFECYCLE')
		route = '/wallet/' + wallet
		with socket.socket() as listener:
			listener.bind(('127.0.0.1', 0))
			port = listener.getsockname()[1]
			require(not port_has_listener(port), 'FAULT_PORT')
			closed = self._exchange(FUND, params, route, 'QUOTE', port, 0.15)
		with socket.socket() as listener:
			listener.bind(('127.0.0.1', 0))
			listener.listen(1)
			listener.settimeout(1)
			return closed, self._stall(listener, route, params)

	def _stall(self, listener, route, params):
		from concurrent.futures import ThreadPoolExecutor
		from threading import Event

		release = Event()

		def hold():
			connection, _ = listener.accept()
			with connection:
				release.wait(2)

		with ThreadPoolExecutor(max_workers=1) as pool:
			stalled = pool.submit(hold)
			try:
				return self._exchange(FUND, params, route, 'QUOTE', listener.getsockname()[1],
									  0.15, ('synthetic', 'dummy-token'))
			finally:
				release.set()
				stalled.result(timeout=2)


def _private_open(path, flags):
	return os.open(path, flags, 0o600)
