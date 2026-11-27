"""Prospective inventory and fixture preparation."""
from itertools import product

from paper01_durable.common import digest
from paper01_durable.derive import canon
from paper01_runtime import rpc_contract
from paper01_runtime.records import Registry, outpoint

from .harness import WALLETS, create_params, point, require, sat, unspent_params

# Literal design factors for every cell. Expansion is independent of execution.
_PAIR_ROWS = (
	('C01-S2_exact', ('c10','c1')), ('C01-S1', ('c1',)),
	('C02-S2', ('c10','c1')), ('C02-S1', ('c10',)),
	('C03-13566', ('c10','c1')), ('C03-13565', ('c10','c1')), ('C03-13564', ('c10','c1')),
	('C03-13180', ('c10','c1')), ('C03-13179', ('c10','c1')), ('C03-13178', ('c10','c1')),
	('C03-12880', ('c10','c1')), ('C03-12879', ('c10','c1')), ('C03-12878', ('c10','c1')),
	('C04-S3', ('c10','c1')),
	('C10-A-singleton', ('c10','c1')), ('C10-A-shared', ('c10','c1')),
	('C10-B-singleton', ('c10','c1')), ('C10-B-shared', ('c10','c1')),
)
_INVENTORY_ROWS = (
	('C06-{0}', ('c10','c1')),
	('C07-{0}-{1}', ('S1','S4'), ('c10','c1')),
	('C08-{0}-{1}-{2}', ('foreign','spent','locked','reserved','duplicate','immature'),
	 ('c10','c1'), ('adapter','raw')),
	('C09-{0}', ('1in1out','1in2out','3in1out','16in2out')),
	('C10-{0}-confirmed-{1}', ('A','B'), ('eligibility','funding')),
	('C10-{0}-{1}-signed', ('A','B'), ('singleton','shared')),
	('C11-{0}-{1}-{2}-{3}', ('c10','c1'), ('repeat','overlap'), ('D','X','X_short'),
	 ('leader','follower','accept')),
	('C12-{0}-{1}', ('c10','c1'), ('D','ON','P','control','privacy_prompt_v1')),
	('C13-{0}-{1}', ('c10','c1'), ('failure','abandoned','no-change','restored')),
	('C14-{0}', ('exact-110','near-miss-111','underpay-10','over-output')),
	('X6-{0}', ('closed-port','stalled-listener')),
)
PROSPECTIVE_CELL_INVENTORY = tuple(
	f'{prefix}-{setting}-p{pos}-{arm}'
	for prefix, settings in _PAIR_ROWS
	for setting, pos, arm in product(settings, (0,1), ('D','X_D'))
) + tuple(pattern.format(*cell) for pattern, *axes in _INVENTORY_ROWS for cell in product(*axes))

C08_DEFECTS = (
	('foreign', 'ownership'), ('spent', 'unspent'), ('locked', 'not_locked'),
	('reserved', 'not_reserved'), ('duplicate', 'no_duplicate'), ('immature', 'coinbase_maturity'),
)
C10_TAGS = {'C10-A': 'parent_at_1sat_vb', 'C10-B': 'parent_sub_1sat_vb'}
C10_FEES = {'C10-A': 200, 'C10-B': 70}
# Logical labels, ownership and satoshi values, in chain preparation output order.
CONFIRMED = {
	'base': [('u1', 'S1', 10110), ('u2', 'S1', 3450), ('u3', 'S1', 3450),
			 ('u4', 'S1', 3450), ('S2', 'S2', 10150), ('S3', 'S3', 14000),
			 *((f'u{i:02}', 'S4', 2000) for i in range(1, 17))],
	'boundaries': [('S2_exact', 'S2', 10110), ('S3_viable', 'S3', 20000)],
	'C08': [('foreign', 'S2', 12000), ('spent', 'S1', 11500),
			('locked', 'S1', 12200), ('reserved', 'S1', 12300), ('duplicate', 'S1', 12400)],
	'C10-A': [('parent_input', 'S1', 24350)],
	'C10-B': [('parent_input', 'S1', 24220)],
	'C14': [('exact', 'S1', 10110)],
}
FUNDING_FEE = 2000


def issue(core, wallet, label):
	address = core.get('getnewaddress', dict(label=label, address_type='bech32'), wallet)
	info = core.get('getaddressinfo', dict(address=address), wallet)
	require(info['ismine'] and info['solvable'] and info['scriptPubKey'].startswith('0014'),
			'ISSUANCE')
	return dict(address=address, script_hex=info['scriptPubKey'], owner=wallet)


def mine(core, address, blocks):
	results = core.get('generatetoaddress', dict(nblocks=blocks, address=address, maxtries=1000000))
	require(len(results) == blocks, 'BLOCK_COUNT')
	return results


def sign_tx(core, wallet, original):
	processed = core.call('walletprocesspsbt', dict(psbt=original, sign=True,
						  sighashtype='ALL', bip32derivs=False, finalize=False), wallet)
	if processed.status != 'OK':
		return None, processed
	final = core.call('finalizepsbt', dict(psbt=processed.result['psbt'], extract=True))
	if final.status != 'OK' or final.result.get('complete') is not True:
		return None, final
	return final.result['hex'], final


def send(core, wallet, inputs, rows):
	original = core.get('createpsbt', create_params(inputs, rows))
	raw, final = sign_tx(core, wallet, original)
	require(raw is not None, 'PREP_SIGN', final.status)
	txid = core.get('sendrawtransaction', dict(hexstring=raw, maxfeerate='0.00100000',
												maxburnamount='0.00000000'))
	return txid


def tip(core):
	chain = core.get('getblockchaininfo')
	return dict(height=chain['blocks'], hash=chain['bestblockhash'])


def prepare_fixture(core, name):
	core.prepare(name)
	planned = CONFIRMED[name]
	owners = {wallet for _, wallet, _ in planned}
	wallets = tuple(w for w in WALLETS if w == 'technical' or w in owners)
	for wallet in wallets:
		params = rpc_contract.method('createwallet').template
		params['wallet_name'] = wallet
		core.get('createwallet', params)
	mining = issue(core, 'technical', 'mining')
	technical_change = issue(core, 'technical', 'technical_change')
	recipient = issue(core, 'technical', 'registered_recipient')
	changes = {w: issue(core, w, 'registered_change') for w in wallets if w != 'technical'}
	issued = {label: issue(core, wallet, label) for label, wallet, _ in planned}
	first = mine(core, mining['address'], 101)[0]
	coinbase = core.get('getblock', dict(blockhash=first, verbosity=2))['tx'][0]
	initial = sat(coinbase['vout'][0]['value'])
	rows = [(issued[label]['address'], value) for label, _, value in planned]
	rows.append((technical_change['address'], initial - sum(value for _, value in rows) - FUNDING_FEE))
	split = send(core, 'technical', [(coinbase['txid'], 0)], rows)
	logical = {label: (split, i) for i, (label, _, _) in enumerate(planned)}
	if name == 'C08':
		send(core, 'S1', [logical['spent']], [(technical_change['address'], 11000)])
		immature = issue(core, 'S1', 'immature')
		block_hash = mine(core, immature['address'], 1)[0]
		block = core.get('getblock', dict(blockhash=block_hash, verbosity=2))
		issued['immature'] = immature
		logical['immature'] = (block['tx'][0]['txid'], 0)
		params = dict(unlock=False, transactions=[point(logical['locked'])], persistent=True)
		require(core.get('lockunspent', params, 'S1') is True, 'PREP_PERSISTENT_LOCK')
	else:
		block_hash = mine(core, mining['address'], 1)[0]
	parent = None
	if name in C10_FEES:
		child_prevouts = [('low', 10150), ('high', 14000)]
		for label, _ in child_prevouts:
			issued[label] = issue(core, 'S1', label)
		parent = send(core, 'S1', [logical.pop('parent_input')],
					  [(issued[label]['address'], value) for label, value in child_prevouts])
		logical = {label: (parent, i) for i, (label, _) in enumerate(child_prevouts)}
		issued.pop('parent_input')
	current = tip(core)
	require(current == dict(height=102, hash=block_hash), 'FIXTURE_TIP')
	fixture = dict(name=name, wallets=tuple(w for w in wallets if w != 'technical'),
				   recipient=recipient, changes=changes, issued=issued, logical=logical,
				   tip=current, block_hash=block_hash, parent=parent)
	prepared_state = project(core, fixture, 'S1') if name == 'base' else None
	core.freeze(name, current, parent)
	return fixture, prepared_state


def locked_set(core, wallet):
	return sorted(outpoint(row) for row in core.get('listlockunspent', wallet=wallet))


def project(core, fixture, wallet):
	"""Use live reads for eligibility, and narrower, descriptor-free equality views."""
	parent = fixture['parent']
	listed = {outpoint(c): c for c in core.get('listunspent', unspent_params(bool(parent)), wallet)}
	locks = locked_set(core, wallet)
	info = core.get('getwalletinfo', wallet=wallet)
	current = tip(core)
	require(current == fixture['tip'] == info['lastprocessedblock'], 'WALLET_TIP')
	pool = core.get('getmempoolinfo')
	entries = [core.mempool_entry()] if parent else []
	require(pool['loaded'] and pool['size'] == len(entries), 'PROJECT_MEMPOOL')
	change = fixture['changes'][wallet]
	addr = core.get('getaddressinfo', dict(address=change['address']), wallet)
	change_view = {k: addr[k] for k in ('ismine','solvable','scriptPubKey')}
	require(change_view == dict(ismine=True, solvable=True, scriptPubKey=change['script_hex']),
			'REGISTERED_CHANGE')
	special = fixture['name'] == 'C08'
	reservations = [fixture['logical']['reserved']] if special else []
	coins, observed = {}, {}
	for label, pair in fixture['logical'].items():
		address = fixture['issued'][label]
		owner = address['owner']
		if wallet != owner and not special:
			continue
		prev = core.get('gettxout', dict(txid=pair[0], n=pair[1], include_mempool=True))
		query = dict(txid=pair[0], verbosity=2)
		if not parent:
			query['blockhash'] = fixture['block_hash']
		history = core.get('getrawtransaction', query)
		original = history['vout'][pair[1]]
		script = original['scriptPubKey']['hex']
		require(script == address['script_hex'], 'FIXTURE_OUTPUT')
		params = dict(address=address['address'])
		mine = core.get('getaddressinfo', params, wallet)
		require(mine['ismine'] == (owner == wallet), 'OUTPOINT_OWNER')
		solvable = (mine if mine['ismine'] else core.get('getaddressinfo', params, owner))['solvable']
		confirmed = history.get('confirmations', 0)
		coinbase = 'coinbase' in history['vin'][0]
		value = sat(original['value'])
		known = listed.get(pair, {})
		coins[pair] = dict(point(pair), owner=owner, confirmations=confirmed, coinbase=coinbase,
			origin_height=current['height']-confirmed+1 if confirmed else None, value_sats=value,
			script_hex=script, safe=known.get('safe', confirmed>0), solvable=solvable,
			spendable=known.get('spendable', False), locked=pair in locks, reserved=pair in reservations,
			gettxout_present=prev is not None)
		require(prev is None or (prev['confirmations'],prev['coinbase']) == (confirmed,coinbase),
				'PREVOUT_HISTORY')
		observed[pair] = dict(point(pair), gettxout_present=prev is not None,
			value_sats=sat(prev['value']) if prev else value,
			script_hex=prev['scriptPubKey']['hex'] if prev else script,
			ismine=mine['ismine'], solvable=solvable)
	require(listed.keys() <= coins.keys(), 'UNREGISTERED_UTXO')
	flags = ('descriptors','private_keys_enabled','external_signer','avoid_reuse')
	registry = Registry.from_dict(dict(tip=current, addresses=list(fixture['issued'].values()),
		wallet_flags={k: info[k] for k in flags}, outpoints=list(coins.values())))
	utxos = [[*pair, sat(coin['amount']), *(coin[k] for k in
			  ('scriptPubKey','confirmations','spendable','solvable','safe'))]
			 for pair, coin in sorted(listed.items())]
	projections = dict(listunspent=utxos, listlockunspent=locks,
		getwalletinfo={k: info.get(k) for k in ('keypoolsize','keypoolsize_hd_internal',
					   'txcount','lastprocessedblock')}, getblockchaininfo=current,
		getmempoolinfo=dict(size=pool['size'], loaded=pool['loaded'], entries=entries,
						   relay=sat(pool['minrelaytxfee']), minimum=sat(pool['mempoolminfee'])),
		getaddressinfo=change_view, reservations=reservations, registrations=[fixture['recipient'],change])
	return dict(tip=current, entries=entries, coins=coins, observed=observed,
				registry=registry, projections=projections)


def compare_projection(before, after):
	return {name: dict(equal=value == after['projections'][name],
					  pre_sha256=digest(canon(value)),
					  post_sha256=digest(canon(after['projections'][name])))
			for name, value in before['projections'].items()}
