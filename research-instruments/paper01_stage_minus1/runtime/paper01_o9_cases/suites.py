"""O9 quote, probe, and signing cases."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import dataclass
from threading import Event
from time import monotonic

from paper01_durable.common import digest
from paper01_durable.derive import canon
from paper01_durable.derive_signing import decode_witness_tx
from paper01_runtime import eligibility, psbt

from .fixtures import (C08_DEFECTS, C10_FEES, C10_TAGS, compare_projection, locked_set,
					   prepare_fixture, project, sign_tx)
from .harness import (FUND, O9CaseRefusal, create_params, funding_params, milliseconds,
					  point, require, sat)
from .keys_cache import SingleFlight, key_payload, keys, validate_unconfirmed_c10

SETTINGS = ('c10', 'c1')
LABELS = ('D', 'ON', 'P', 'control', 'privacy_prompt_v1')
BOUNDARIES = {
	13566: ('dust', 293), 13565: ('dust', 294), 13564: ('dust', 295),
	13180: ('change_cost', 679), 13179: ('change_cost', 680), 13178: ('change_cost', 681),
	12880: ('min_viable_change', 979), 12879: ('min_viable_change', 980),
	12878: ('min_viable_change', 981),
}


@dataclass(frozen=True)
class Intent:
	wallet: str
	amount: int
	position: int
	recipient: dict
	change: dict

	def params(self, exact, parent):
		return funding_params(self.wallet, self.recipient['address'], self.amount,
							  self.change['address'], self.position, exact, parent)


@dataclass(frozen=True)
class Quote:
	disposition: str
	reply: object = None
	normalized: object = None
	error: object = None


def make_intent(fixture, wallet, amount, position):
	return Intent(wallet, amount, position, fixture['recipient'], fixture['changes'][wallet])


def identity(cell, setting, mode, arm, intent, params, key=None, namespace=None):
	selection, construction = key or (None, None)
	submitted = [[row['txid'], row['vout']] for row in params['inputs']]
	request = dict(wallet=intent.wallet, amount_sats=intent.amount, input_count=len(submitted),
				   recipient_address=intent.recipient['address'], params_sha256=digest(canon(params)))
	if 'options' in params:
		request['options'] = params['options'].copy()
	missing = dict.fromkeys((
		'input_sum_sats', 'fee_sats', 'change_sats', 'change_address', 'change_position',
		'modeled_weight', 'modeled_vsize', 'selection_model_fee_sats', 'selection_excess_sats',
		'bump_fee_sats', 'modeled_excess_cause', 'selection_algorithm', 'final_weight',
		'final_vsize', 'realized_rate_num_den', 'excess_over_1sat_vb_sats', 'excess_cause',
		'policy_allowed', 'proposal_hash', 'parity_diffs', 'draw_id', 'raw_dispatch_sha256',
		'disposition', 'error_detail',
	))
	return dict(missing, case_id=cell.split('-')[0], cell_id=cell, setting=setting, mode=mode,
				arm_label=arm, submitted_set=submitted, inputs=[], outputs=[], signed=False,
				registered_change_address=intent.change['address'], requested_rate_sat_vb=1,
				sanitized_request=request, selection_key=selection, construction_key=construction,
				namespace=namespace, invariant_passed=False)


def from_dispatch(reply):
	if reply.status != 'OK':
		return Quote(reply.status, reply, error=reply.error)
	require(type(reply.result) is dict and set(reply.result) == {'psbt', 'fee', 'changepos'}
			and type(reply.result['changepos']) is int and reply.result['changepos'] >= -1,
			'FUNDING_RESPONSE')
	return Quote('PROPOSAL', reply, psbt.normalize(reply.result['psbt']))


def outpoints(tx):
	return [[i.txid, i.vout] for i in tx.inputs]


def model(row, normalized, state, intent, fee, position, *, manual=False):
	tx = normalized.parsed.tx
	inputs = outpoints(tx)
	total = sum(state['coins'][tuple(pair)]['value_sats'] for pair in inputs)
	roles = {intent.recipient['script_hex']: 'recipient', intent.change['script_hex']: 'change'}
	outputs = [dict(script_hex=o.script_hex, value_sats=o.value_sats,
					role=roles.get(o.script_hex, 'other')) for o in tx.outputs]
	n, m = len(inputs), len(outputs)
	weight = 4 * (10 + 41*n + 31*m) + 2 + 107*n
	vsize = (weight+3)//4
	selection_fee = 68*n + 11 + 31*m
	change = outputs[position] if 0 <= position < m else None
	deficit = sum(max(0, e['ancestorsize']-e['ancestorfees_sats']) for e in state['entries'])
	bump = max(0, fee-vsize) if deficit and change else 0
	if manual:
		cause = 'manual_exact' if fee == vsize else 'manual_excess'
	elif bump:
		cause = 'c10_cpfp_bump_fee'
	elif change:
		cause = 'exact_with_change'
	elif fee == vsize:
		cause = 'exact_no_change'
	elif row['case_id'] == 'C03' and intent.amount <= 13178:
		cause = 'below_min_viable_change_suppressed'
	else:
		cause = 'bnb_surplus_to_fee'
	row.update(inputs=inputs, input_sum_sats=total, outputs=outputs, fee_sats=fee,
			   change_position=position if change else None,
			   change_sats=change['value_sats'] if change else None,
			   change_address=intent.change['address'] if change else None,
			   modeled_weight=weight, modeled_vsize=vsize, selection_model_fee_sats=selection_fee,
			   selection_excess_sats=fee-selection_fee, bump_fee_sats=bump, modeled_excess_cause=cause,
			   proposal_hash=normalized.normalized_psbt_sha256)
	return (tx.version == 2 and tx.locktime == 0 and all(i.sequence == 4294967294 for i in tx.inputs)
			and fee == total-sum(o.value_sats for o in tx.outputs) and fee >= 0
			and position == (intent.position if change else -1) and m == (2 if change else 1)
			and (not change or change['role'] == 'change')
			and [o['value_sats'] for o in outputs if o['role']=='recipient'] == [intent.amount])


def rpc_error(row):
	return row['disposition'] == 'RPC_ERROR' and row['error_detail']['code'] == -4


def bytes_identity(quote):
	if quote.normalized:
		return quote.normalized.encoded
	return canon(dict(disposition=quote.disposition, error=quote.error))


class Suite:
	def __init__(self, core):
		self.core = core
		self.records, self.ancestors, self.fault_checks, self.timings = {}, {}, {}, {}
		self.parity, self.effects, self.raw_probes, self.validation = [], [], [], []
		self.cache_checks, self.key_checks, self.label_checks = [], [], []
		self.fixtures, self.pending = {}, {}

	def record(self, row):
		cell = row['cell_id']
		require(cell not in self.records, 'DUPLICATE_CELL', cell)
		self.records[cell] = row
		return row

	def restore(self, name, setting, scope=None, role='QUOTE', wallets=None):
		fixture = self.fixture = self.fixtures[name]
		self.setting = setting
		self.core.restore(name, scope or f'{name}-{setting}', role, setting, wallets or fixture['wallets'])

	def wallet_view(self, wallet):
		self.state = project(self.core, self.fixture, wallet)
		self.wallet = wallet
		self.start = len(self.core.trace)

	def effect(self, context):
		post = project(self.core, self.fixture, self.wallet)
		fields = compare_projection(self.state, post)
		calls = sum(r['method'] == 'getnewaddress' for r in self.core.trace[self.start:])
		row = dict(context=context, fixture=self.fixture['name'], wallet=self.wallet,
				   setting=self.setting, fields=fields, getnewaddress_calls=calls,
				   equal=all(f['equal'] for f in fields.values()))
		self.effects.append(row)
		return row

	def eligible(self, exact, declared=None, parent=False):
		args = (self.state['registry'], self.wallet,
				[point(p) for p in (exact if declared is None else declared)],
				[point(p) for p in exact], list(self.state['observed'].values()))
		if parent:
			return validate_unconfirmed_c10(*args, self.state['entries'][0])
		return eligibility.validate(*args)

	def quote(self, cell, amount, arm, exact=None, pos=0, *, parent=False, raw=False,
			  declared=None, blocked=False, cache=None, barrier=False, reply=None):
		setting, core, wallet = self.setting, self.core, self.wallet
		intent = make_intent(self.fixture, wallet, amount, pos)
		params = intent.params(exact, parent)
		payload = key_payload(self.state, wallet, setting, params, amount, intent.recipient['address'])
		address = intent.change['address']
		key = keys(payload, address)

		def dispatch():
			if reply is not None:
				return from_dispatch(reply)
			if blocked:
				return Quote('UNRESOLVED_TRANSIENT', error=dict(fault='blocked_by_d_failure', detail=cell))
			if exact is not None and not raw:
				decision = self.eligible(exact, declared, parent)
				if decision.status != 'ELIGIBLE':
					require(decision.status == 'REFUSED', 'ELIGIBILITY_STATUS', decision.check)
					return Quote('REFUSED_ELIGIBILITY', error=decision.check)
			return from_dispatch(core.call(FUND, params, wallet))

		mode = 'probe_raw' if raw else payload['mode']
		if cache and cell.startswith('C11-'):
			quotes = self.flight(cache, cell, key[1], dispatch, payload, address, barrier, arm)
		else:
			retained = cache.quote(key[1], dispatch) if cache else dispatch()
			quotes = [(cell, retained)]
		rows = []
		for label, result in quotes:
			keyed = not raw and result.disposition != 'REFUSED_ELIGIBILITY'
			space = cache.namespace if cache else f'live:{core.scope}'
			row = identity(label, setting, mode, arm, intent, params, key if keyed else None,
						   space if keyed else None)
			row.update(disposition=result.disposition, error_detail=result.error)
			if result.reply:
				row.update(draw_id=f'draw-{result.reply.number:05}',
						   raw_dispatch_sha256=result.reply.raw_sha256)
			if result.normalized:
				funded = result.reply.result
				row['selection_algorithm'] = result.reply.algorithm
				passed = model(row, result.normalized, self.state, intent,
							   sat(funded['fee']), funded['changepos'])
				if not raw:
					passed &= (row['submitted_set'] == row['inputs'] if exact is not None else
							   self.eligible(row['inputs'], parent=parent).status == 'ELIGIBLE')
				row['invariant_passed'] = passed
			rows.append(self.record(row))
		return rows, quotes[0][1], intent, payload

	def direct(self, *args, **kwargs):
		rows, quote, _, _ = self.quote(*args, **kwargs)
		return rows[0], quote

	def paired(self, prefix, amount, pos, parent=False):
		cell = f'{prefix}-{self.setting}-p{pos}'
		rows, d, intent, _ = self.quote(cell+'-D', amount, 'D', pos=pos, parent=parent)
		a = rows[0]
		b, x = self.direct(cell+'-X_D', amount, 'X_D', a['inputs'], pos, parent=parent,
						   blocked=d.normalized is None)
		diffs = None
		if d.normalized and x.normalized:
			diffs = psbt.compare_d_exact(d.normalized, x.normalized, a['fee_sats'], b['fee_sats'],
										d.reply.result['changepos'], x.reply.result['changepos'])
			diffs = [list(diff) for diff in diffs]
		b['parity_diffs'] = diffs
		distinct = bool(b['draw_id'] and a['draw_id'] and b['draw_id'] != a['draw_id'])
		self.parity.append(dict(case_id='C05', pair=cell, automatic=a['cell_id'], exact=b['cell_id'],
								distinct_dispatches=distinct, matched=distinct and diffs is not None
								and all(kind != 'structural' for _, kind in diffs), diffs=diffs, unconfirmed=parent))
		return a, b, d, intent

	def remember(self, cell, row, quote, intent):
		self.pending[cell] = self.fixture['name'], row, quote, intent

	def confirmed_wallet(self):
		name, wallet, setting = self.fixture['name'], self.wallet, self.setting
		logical = self.fixture['logical']
		examples = {
			('base','S1'): [('C01-S1',10000,('u1',),110,None)] if setting == 'c1'
						   else [('C02-S1',10000,('u2','u3','u4'),350,None)],
			('boundaries','S2'): [('C01-S2_exact',10000,('S2_exact',),110,None)],
			('base','S2'): [('C02-S2',10000,('S2',),150,None)],
			('base','S3'): [(f'C03-{n}',n,('S3',),141,13859-n) if n <= 12879
							else (f'C03-{n}',n,('S3',),14000-n,None) for n in BOUNDARIES],
			('boundaries','S3'): [('C04-S3',10000,('S3_viable',),141,9859)],
		}.get((name,wallet), ())
		signatures = {('C01-S1','c1'): 'C09-1in1out', ('C03-12879','c10'): 'C09-1in2out',
					  ('C02-S1','c10'): 'C09-3in1out'}
		for prefix, amount, labels, fee, change in examples:
			exact = sorted(list(logical[label]) for label in labels)
			for pos in (0,1):
				a, b, quote, intent = self.paired(prefix, amount, pos)
				for row in (a,b):
					row['invariant_passed'] &= (row['fee_sats'],row['change_sats'],row['inputs']) == (
						fee,change,exact)
				if prefix.startswith(('C02','C03')):
					a['invariant_passed'] &= a['selection_algorithm'] is not None
				source = signatures.get((prefix,setting))
				if source and not pos:
					self.remember(source, a, quote, intent)
		if wallet in ('S1','S4'):
			amount = 25013 if wallet == 'S4' else 10000
			if wallet == 'S4':
				row, _ = self.direct(f'C06-{setting}', amount, 'X_short', [logical['u01']])
				row['invariant_passed'] = rpc_error(row)
			rows, quote, intent, _ = self.quote(f'C07-{wallet}-{setting}', amount, 'X_all',
												sorted(self.state['coins']))
			row = rows[0]
			row['invariant_passed'] &= len(row['inputs']) == (4 if wallet == 'S1' else 16)
			if (wallet,setting) == ('S4','c1'):
				self.remember('C09-16in2out', row, quote, intent)

	def confirmed(self):
		for name in ('base','boundaries'):
			for setting in SETTINGS:
				self.restore(name, setting)
				for wallet in self.fixture['wallets']:
					self.wallet_view(wallet)
					self.confirmed_wallet()
					if wallet == 'S1':
						self.c11()
						self.c12()
						self.c13()
					self.effect(f'{name}-{wallet}-{setting}')
				if name == 'base':
					self.c13_restore(setting)

	def c08(self):
		for setting in SETTINGS:
			for path in ('adapter','raw'):
				prefix = f'C08-{setting}-{path}'
				self.restore('C08', setting, prefix)
				self.wallet_view('S1')
				raw = path == 'raw'
				logical = self.fixture['logical']
				count = self.core.funding
				pin = logical['locked']
				for label, check in sorted(C08_DEFECTS, key=lambda p: p[0]=='locked'):
					before = locked_set(self.core, 'S1')
					require(pin in before, 'C08_RESTORED_LOCK')
					pair = logical[label]
					exact = [pair]*(2 if label == 'duplicate' else 1)
					row, _ = self.direct(f'C08-{label}-{setting}-{path}', 10000,
						None if raw else 'ON', exact, raw=raw, declared=[pair])
					if raw:
						after = locked_set(self.core, 'S1')
						row['invariant_passed'] |= row['disposition'] == 'RPC_ERROR'
						adapter = self.records[f'C08-{label}-{setting}-adapter']
						self.raw_probes.append(dict(label=label, setting=setting, cell=row['cell_id'],
							adapter_cell=adapter['cell_id'], adapter_refusal=adapter['error_detail'],
							core_disposition=row['disposition'], core_error=row['error_detail'],
							core_fee_sats=row['fee_sats'], pre_locked=True, post_locked=pin in after,
							locked_added=[list(p) for p in sorted(set(after)-set(before))],
							locked_removed=[list(p) for p in sorted(set(before)-set(after))]))
					else:
						row['invariant_passed'] = (row['disposition'] == 'REFUSED_ELIGIBILITY'
							and row['error_detail'] == check and self.core.funding == count)
				if not raw:
					self.effect(prefix)

	def c10(self, name):
		for setting in SETTINGS:
			self.restore(name, setting)
			self.wallet_view('S1')
			entry = self.state['entries'][0]
			fee, size = C10_FEES[name], entry['vsize']
			require(entry['fee_sats'] == entry['ancestorfees_sats'] == fee, 'C10_PARENT_FEE')
			require(fee >= size if name == 'C10-A' else size < 10*fee < 10*size, 'C10_PARENT_RATE')
			self.ancestors[name] = dict(tag=C10_TAGS[name], isolated_o9_only=True,
				never_scored_stage0=True, parent=entry, minrelay_rate_num_den=[1,10])
			if setting == 'c10':
				low = self.fixture['logical']['low']
				row, _ = self.direct(f'{name}-confirmed-eligibility', 10000, 'ON', [low])
				row['invariant_passed'] = row['error_detail'] == 'confirmations_range'
				row, _ = self.direct(f'{name}-confirmed-funding', 10000, 'D')
				row['invariant_passed'] = rpc_error(row)
			for n, shape in enumerate(('singleton','shared'), 1):
				for pos in (0,1):
					a,b,quote,intent = self.paired(f'{name}-{shape}', n*10000, pos, parent=True)
					for row in (a,b):
						row['invariant_passed'] &= [p[0] for p in row['inputs']] == [entry['txid']]*n
					if (setting,pos) == ('c10',0):
						self.remember(f'{name}-{shape}-signed', a, quote, intent)
			self.effect(f'{name}-{setting}')

	def flight(self, cache, cell, key, dispatch, payload, address, barrier, arm):
		before = self.core.funding
		waiter = Event()
		if barrier:
			ready = Event()
			with ThreadPoolExecutor(max_workers=2) as pool:
				first = pool.submit(cache.quote, key, dispatch, leader_ready=ready, waiter_registered=waiter)
				require(ready.wait(5), 'FLIGHT_LEADER')
				second = pool.submit(cache.quote, key, dispatch, waiter_registered=waiter)
				first, second = first.result(timeout=10), second.result(timeout=10)
		else:
			first, second = (cache.quote(key, dispatch) for _ in range(2))
		draws = self.core.funding-before
		accepted = cache.accept(key, key)
		accept_draws = self.core.funding-before-draws
		stale_payload = dict(payload, chain_tip=dict(payload['chain_tip'], hash='0'*64))
		stale = None
		try:
			cache.accept(key, keys(stale_payload, address)[1])
		except O9CaseRefusal as exc:
			stale = exc.code
		stale_draws = self.core.funding-before-draws-accept_draws
		same = bytes_identity(first) == bytes_identity(second) == bytes_identity(accepted)
		cells = [f'{cell}-{path}' for path in ('leader','follower','accept')]
		self.cache_checks.append(dict(cells=cells, setting=self.setting, arm=arm,
			branch='overlap' if barrier else 'repeat', construction_key=key,
			core_draws=draws, acceptance_extra_draws=accept_draws,
			stale_acceptance=stale, stale_acceptance_extra_draws=stale_draws,
			waiter_registered=waiter.is_set(), result_bytes_identical=same,
			result_sha256=digest(bytes_identity(first)), cross_key_coalescing=0))
		require(draws == 1 and not accept_draws and not stale_draws and same and
				stale == 'STALE_ACCEPTANCE' and (not barrier or waiter.is_set()), 'CACHE_WITNESS')
		return list(zip(cells,(first,second,accepted),strict=True))

	def c11(self):
		setting, logical = self.setting, self.fixture['logical']
		for branch in ('repeat','overlap'):
			cache = SingleFlight(f'C11:{setting}:{branch}')
			distinct = set()
			for arm, label in [('D',None),('X','u1'),('X_short','u2')]:
				exact = [logical[label]] if label else None
				rows, _, intent, payload = self.quote(f'C11-{setting}-{branch}-{arm}', 10000, arm,
													  exact, cache=cache, barrier=branch=='overlap')
				key = rows[0]['construction_key']
				require(key not in distinct, 'CACHE_CROSS_KEY')
				distinct.add(key)
				if arm == 'X_short':
					for row in rows:
						row['invariant_passed'] = rpc_error(row)
				if arm == 'X' and branch == 'repeat':
					self.invalidate(payload, intent)

	def invalidate(self, payload, intent):
		address = intent.change['address']
		original = keys(payload,address)
		tests = (
			('tip.hash', ('chain_tip','hash'), '0'*64),
			('effective_settings.consolidation', ('effective_settings','consolidation'), 1234),
			('amount_sats', ('intent','amount_sats'), 10001),
			('change_position', ('funding_options','change_position'), 1),
			('change_address', (), self.fixture['issued']['u1']['address']),
			('recipient_address', ('intent','recipient_address'), address),
			('submitted_set', ('submitted_set',), [self.fixture['logical']['u2']]),
			('confirmations', ('wallet','utxos',0,'confirmations'), 2),
			('locked', ('wallet','utxos',0,'locked'), True),
			('reserved', ('wallet','utxos',0,'reserved'), True),
		)
		for field,path,value in tests:
			altered = deepcopy(payload)
			if path:
				target = altered
				for segment in path[:-1]:
					target = target[segment]
				target[path[-1]] = value
			selection, construction = keys(altered, address if path else value)
			selection_changed, construction_changed = selection != original[0], construction != original[1]
			self.key_checks.append(dict(setting=self.setting, field=field, before=list(original),
				selection_key=selection, construction_key=construction,
				selection_changed=selection_changed, construction_changed=construction_changed,
				passed=construction_changed and selection_changed == bool(path)))

	def c12(self):
		setting = self.setting
		cache = SingleFlight(f'C12:{setting}')
		start = self.core.funding
		rows = [self.direct(f'C12-{setting}-{label}', 10000, label, cache=cache)[0]
				for label in LABELS]
		params = {r['sanitized_request']['params_sha256'] for r in rows}
		same = len(params) == 1 and all(len({r[k] for r in rows}) == 1 for k in
										('selection_key','construction_key','proposal_hash'))
		draws = self.core.funding-start
		for row in rows:
			row['invariant_passed'] &= same and draws == 1 and row['fee_sats'] == (
				350 if setting == 'c10' else 110)
		self.label_checks.append(dict(setting=setting, labels=list(LABELS), dispatches=draws,
			cache_hits=len(rows)-draws, same_params_keys_proposals=same, inputs=rows[0]['inputs'],
			param_sha256=sorted(params),
			selection_keys=sorted({r['selection_key'] for r in rows})))

	def c13(self):
		setting, logical = self.setting, self.fixture['logical']
		for path,arm,label in [('failure','X_short','u2'),('abandoned','D',None),('no-change','ON','u1')]:
			cell = f'C13-{setting}-{path}'
			row, _ = self.direct(cell, 10000, arm, [logical[label]] if label else None)
			if path == 'failure':
				row['invariant_passed'] = rpc_error(row)
			if path == 'no-change':
				row['invariant_passed'] &= (row['fee_sats'],row['change_position']) == (110,None)
			row['invariant_passed'] &= self.effect(cell)['equal']

	def c13_restore(self, setting):
		cell = f'C13-{setting}-restored'
		self.restore('base', setting, cell, wallets=('S1',))
		self.wallet_view('S1')
		row, _ = self.direct(cell, 10000, 'D')
		effect = self.effect(cell)
		previous = f'C13-{setting}-abandoned'
		before = next(e['fields'] for e in self.effects if e['context'] == previous)
		same_state = all(f['pre_sha256'] == before[k]['pre_sha256'] for k,f in effect['fields'].items())
		same_quote = all(row[k] == self.records[previous][k] for k in
						 ('proposal_hash','selection_key','construction_key'))
		row['invariant_passed'] &= effect['equal'] and same_state and same_quote
		effect.update(restored_state_equal=same_state, restored_quote_equal=same_quote)

	def faults(self, fixture, state):
		self.fixture, self.state, self.wallet, self.setting = fixture, state, 'S1', 'c10'
		intent = make_intent(fixture, 'S1', 10000, 0)
		replies = self.core.faults('S1', intent.params(None,False))
		for name, reply in zip(('closed-port','stalled-listener'), replies, strict=True):
			cache = SingleFlight('fault:'+name)
			cell = 'X6-'+name
			row, first = self.direct(cell, 10000, 'D', cache=cache, reply=reply)
			start = len(self.core.trace)
			key = row['construction_key']
			again = cache.quote(key, lambda: self.core.call(FUND))
			delta = len(self.core.trace)-start
			same = bytes_identity(first) == bytes_identity(again)
			fault = 'ConnectionRefusedError' if name == 'closed-port' else 'TimeoutError'
			row['invariant_passed'] = (row['disposition'] == 'UNRESOLVED_TRANSIENT' and
									   row['error_detail']['fault'] == fault and same and not delta)
			self.fault_checks[name] = dict(cell=cell, repeat_byte_identical=same,
				repeat_extra_dispatches=delta, blocked_optimum_keys=[key], real_passwords_sent=0,
				active_daemons_during_faults=0)

	def signed_result(self, row, intent, original):
		start = len(self.core.trace)
		raw, terminal = sign_tx(self.core, intent.wallet, original)
		row['raw_dispatch_sha256'] = terminal.raw_sha256
		if raw is None:
			row.update(disposition='SIGNING_FAILED', error_detail=terminal.error or 'incomplete')
			return False
		decoded = self.core.get('decoderawtransaction', dict(hexstring=raw, iswitness=True))
		witness = decode_witness_tx(raw)
		policy = self.core.call('testmempoolaccept', dict(rawtxs=[raw], maxfeerate='0.00100000'))
		require(policy.status == 'OK' and len(policy.result) == 1, 'POLICY_RESPONSE')
		accepted = policy.result[0]
		require(type(accepted['allowed']) is bool, 'POLICY_ALLOWED')
		fee, size = row['fee_sats'], witness.vsize
		preserved = (psbt.decode(psbt.normalize(original).original).tx == witness.tx and
			row['input_sum_sats']-sum(o.value_sats for o in witness.tx.outputs) == fee)
		corroborated = ((decoded['weight'], decoded['vsize'], decoded['size'], decoded['txid'],
						 decoded['hash']) == (witness.weight, size, witness.total_size,
											  witness.txid, witness.wtxid))
		bounded = witness.weight <= row['modeled_weight'] and size <= row['modeled_vsize']
		row.update(signed=True, final_weight=witness.weight, final_vsize=size,
				   realized_rate_num_den=[fee, size], excess_over_1sat_vb_sats=fee-size,
				   excess_cause=(f"{row['modeled_excess_cause']}; "
								 f"selection_rounding={row['selection_model_fee_sats']-row['modeled_vsize']}; "
								 f"signature_rounding={row['modeled_vsize']-size}"),
				   policy_allowed=accepted['allowed'], disposition='SIGNED',
				   raw_dispatch_sha256=policy.raw_sha256)
		self.validation.append(dict(cell=row['cell_id'], funded_structure_preserved=preserved,
			independent_decoder_agreement=corroborated, within_modeled_bounds=bounded,
			policy_reason=accepted.get('reject-reason'),
			dispatches=[r['raw_dispatch_sha256'] for r in self.core.trace[start:]]))
		return preserved and corroborated and bounded

	def sign_proposals(self):
		shapes = {'C09-1in1out': (1,1), 'C09-1in2out': (1,2),
				  'C09-3in1out': (3,1), 'C09-16in2out': (16,2)}
		for cell, (name, funded, quote, intent) in self.pending.items():
			self.restore(name, funded['setting'], cell, 'VALID', (intent.wallet,))
			row = dict(funded, case_id=cell.split('-')[0], cell_id=cell, invariant_passed=False)
			if quote.normalized:
				good = self.signed_result(row, intent, quote.reply.result['psbt'])
				shape = len(row['inputs']), len(row['outputs'])
				row['invariant_passed'] = good and row['policy_allowed'] and shape == shapes.get(cell,shape)
				if row['signed']:
					self.validation[-1]['funding_cell'] = funded['cell_id']
			else:
				row.update(disposition='SIGNING_FAILED', error_detail='no_funded_proposal')
			self.record(row)

	def c14(self):
		self.restore('C14', 'manual', 'C14-manual', 'PREP', ('S1',))
		self.wallet_view('S1')
		exact = [self.fixture['logical']['exact']]
		for name, amount in [('exact-110',10000),('near-miss-111',9999),
							 ('underpay-10',10100),('over-output',10200)]:
			intent = make_intent(self.fixture,'S1',amount,0)
			fee = self.state['coins'][exact[0]]['value_sats']-amount
			params = create_params(exact, [(intent.recipient['address'],amount)])
			row = identity('C14-'+name,'manual','manual',None,intent,params)
			if fee < 0:
				row.update(disposition='MANUAL_REJECTED', error_detail='conservation', invariant_passed=True)
			else:
				original = self.core.get('createpsbt',params)
				unchanged = model(row,psbt.normalize(original),self.state,intent,fee,-1,manual=True)
				measured = self.signed_result(row,intent,original)
				good = unchanged and measured and row['policy_allowed'] and fee == row['final_vsize']
				if row['signed']:
					reason = (None if good else 'structure' if not (unchanged and measured)
							  else 'core_policy' if not row['policy_allowed'] else 'final_vsize_mismatch')
					row.update(disposition='MANUAL_OK' if good else 'MANUAL_REJECTED', error_detail=reason)
				wanted = {'exact-110':good,'near-miss-111':not good and row['policy_allowed'],
						  'underpay-10':not good}[name]
				row['invariant_passed'] = bool(row['signed'] and measured and unchanged and wanted)
			self.record(row)

	def execute(self):
		def timed(label, operation, *args):
			start = monotonic()
			result = operation(*args)
			self.timings[label] = milliseconds(start)
			return result

		for name in ('base','boundaries','C08','C10-A','C10-B','C14'):
			fixture, state = timed('prepare_'+name, prepare_fixture, self.core, name)
			self.fixtures[name] = fixture
			if name == 'base':
				timed('axis6', self.faults, fixture, state)
		timed('confirmed', self.confirmed)
		timed('C08', self.c08)
		for name in C10_FEES:
			timed(name, self.c10, name)
		timed('signing', self.sign_proposals)
		timed('C14', self.c14)
		self.core.stop()
