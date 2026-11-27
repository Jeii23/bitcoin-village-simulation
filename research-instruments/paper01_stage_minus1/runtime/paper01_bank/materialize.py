"""Attested chain preparation, frozen quote contexts, and independent ownership wiring."""
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass, field
import os
import secrets
import shutil
from time import monotonic

from paper01_durable.common import digest
from paper01_durable.derive import canon
from paper01_live.attestation import GENESIS_HASH
from paper01_live.core_process import copy_tree, owned_path, tree_digest
from paper01_o9_cases.fixtures import compare_projection, issue, mine, send, tip
from paper01_o9_cases.harness import (FUND, MAX_STORAGE, O9CaseRefusal, Session,
                                     milliseconds, sat, unspent_params)
from paper01_o9_cases.keys_cache import SingleFlight, key_payload, keys
from paper01_o9_cases.suites import Intent, from_dispatch, identity, model
from paper01_runtime import eligibility, psbt, rpc_contract
from paper01_runtime.records import Registry, outpoint
from paper01_static.public import PublicExport, canonical_json
from paper01_static.truth import validate_ownership

from .bank_spec import PREP_FEE, UNRELATED, change_position
from .solver_p import Coin, make_p_inputs, partitions

WALLETS = ('technical', 'S1', 'S2')
SETTINGS = ('c10', 'c1')
CAPS = frozenset(('FUNDING_CAP', 'DEADLINE_EXHAUSTED', 'STORAGE_CAP', 'LAUNCH_CAP'))


class BankRefusal(ValueError):
    def __init__(self, code, detail=None):
        self.code = code
        super().__init__(code if detail is None else f'{code}: {detail}')


def require(condition, code, detail=None):
    if not condition:
        raise BankRefusal(code, detail)


class BankSession(Session):
    """Retain the inherited loopback boundary and account for bank-wide limits."""
    def __init__(self, bank, name):
        self.bank = bank
        super().__init__(bank.binary, bank.root / name, bank.remaining(), bank.storage)
        self.deadline = bank.deadline

    def storage_check(self):
        super().storage_check()
        self.bank.peak = max(self.bank.peak, self.bank.archived_bytes + sum(c.peak for c in self.bank.active))
        require(self.bank.peak <= self.bank.storage, 'STORAGE_CAP')

    def _launch(self, *args, **kwargs):
        require(self.bank.launch_count + sum(len(c.launches) for c in self.bank.active) < 60, 'LAUNCH_CAP')
        super()._launch(*args, **kwargs)

    def _auth_config(self):
        path, lines = super()._auth_config()
        # A cloned PREP needs the frozen public test wallets. -nosettings
        # disables autoload. Admit only the existing scoped loadwallet call.
        if self.role == 'PREP' and self.scope in (
                'shared_target_first', 'shared_target_last', 'per_state_isolated'):
            user, password, methods = self.auth['PREP']
            old = next(line for line in lines if line.startswith(f'rpcwhitelist={user}:'))
            new = old + ',loadwallet'
            path.write_bytes(path.read_bytes().replace(old.encode(), new.encode(), 1))
            lines[lines.index(old)] = new
            self.auth['PREP'] = (user, password, methods | {'loadwallet'})
        return path, lines

    def call(self, method, *args, **kwargs):
        if method == FUND:
            require(self.bank.funding + sum(c.funding for c in self.bank.active) < self.bank.funding_cap, 'FUNDING_CAP')
        return super().call(method, *args, **kwargs)


class Bank:
    def __init__(self, binary, work_root, deadline, storage, funding):
        require(type(deadline) in (int, float) and 0 < deadline <= 3600, 'DEADLINE_CONFIG')
        require(type(storage) is int and 0 < storage <= MAX_STORAGE, 'STORAGE_CONFIG')
        require(type(funding) is int and 0 < funding <= 2500, 'FUNDING_CONFIG')
        self.started = monotonic()
        self.deadline = self.started + deadline
        self.binary = binary
        self.storage, self.funding_cap = storage, funding
        self.root = owned_path(work_root or '/tmp/bvs-paper01-r4-' + secrets.token_hex(8))
        self.root.mkdir(mode=0o700)
        self.raw = self.root / 'archive'
        self.raw.mkdir(mode=0o700)
        self.passwords, self.chains, self.active = [], {}, []
        self.peak = self.archived_bytes = self.funding = self.launch_count = 0

    def remaining(self):
        seconds = self.deadline - monotonic()
        require(seconds > 0, 'DEADLINE_EXHAUSTED')
        return seconds

    @contextmanager
    def session(self, name):
        core = BankSession(self, name)
        self.active.append(core)
        try:
            yield core
        finally:
            try:
                core.stop()
            finally:
                try:
                    self.active.remove(core)
                    self.passwords.extend(core.passwords)
                    self.funding += core.funding
                    self.launch_count += len(core.launches)
                    for path in core.raw_dir.glob('*.json'):
                        target = self.raw / path.name
                        if not target.exists():
                            # Keep the child evidence intact until its normal cleanup.
                            os.link(path, target)
                            self.archived_bytes += target.stat().st_size
                    self.chains[name] = dict(datadir=str(core.path / 'core'), binary_sha256=core.binary_sha256,
                        fs_model=core.fs_model, launches=list(core.launches), restores=list(core.restores),
                        snapshots=core.snapshots.copy(), frozen_unchanged=core.frozen_unchanged(),
                        raw_trace=list(core.trace), funding_dispatches=core.funding,
                        signing_dispatches=core.signing, peak_working_bytes=core.peak,
                        elapsed_ms=milliseconds(core.started))
                finally:
                    core.cleanup()

    def cleanup(self):
        shutil.rmtree(self.root)


@dataclass
class Preparation:
    issued: dict = field(default_factory=dict)
    registered: dict = field(default_factory=dict)
    logical: dict = field(default_factory=dict)
    expected: dict = field(default_factory=dict)
    receipts: list = field(default_factory=list)
    own_changes: list = field(default_factory=list)
    block_by_tx: dict = field(default_factory=dict)

    def address(self, core, label, wallet, owner, purpose):
        self.issued[label] = issue(core, wallet, label)
        self.registered[self.issued[label]['address']] = (owner, purpose)

    def payment(self, core, wallet, input_labels, rows):
        inputs = [self.logical[label] for label in input_labels]
        outputs = [(self.issued[label]['address'], value) for label, _, value in rows]
        txid = send(core, wallet, inputs, outputs)
        self.expected[txid] = (tuple(inputs), tuple(outputs))
        for index, (_, coin, _) in enumerate(rows):
            self.logical[coin] = txid, index
        return txid

    def confirm(self, core, txids):
        block_hash = mine(core, self.issued['mining']['address'], 1)[0]
        for txid in txids:
            self.block_by_tx[txid] = block_hash


def base_preparation(core, name, recipe, *, unrelated=False):
    core.prepare(name)
    wallets = (*WALLETS, 'S3') if unrelated else WALLETS
    for wallet in wallets:
        params = rpc_contract.method('createwallet').template
        core.get('createwallet', dict(params, wallet_name=wallet))
    prep = Preparation()
    for label, wallet, owner, purpose in (
            ('mining', 'technical', 'technical', 'coinbase'),
            ('split_change', 'technical', 'technical', 'change'),
            ('recipient', 'technical', 'payee_target', 'payment'),
            ('change', 'S1', 'actor', 'change')):
        prep.address(core, label, wallet, owner, purpose)
    for label in recipe.cohort:
        own = recipe.own_change and label == recipe.own_change[1]
        prep.address(core, label, 'S1', 'actor', 'change' if own else 'receipt')
    for i in range(len(recipe.cospends)):
        prep.address(core, f'payee_{i}', 'technical', f'payee_{i}', 'payment')
    if recipe.own_change:
        prep.address(core, 'payee_change', 'technical', 'payee_change', 'payment')
    rows = []
    for label, _, value, _, _ in recipe.receipts():
        funding = 'fund_' + label
        prep.address(core, funding, 'S2', 'src_' + label, 'source_funding')
        rows.append((funding, funding, value + PREP_FEE))
    if unrelated:
        wallet, funding, value, payee, _ = UNRELATED
        prep.address(core, funding, wallet, 'unrelated', 'source_funding')
        prep.address(core, payee, wallet, 'unrelated', 'self_output')
        rows.append((funding, funding, value))
    if recipe.seen:
        rows.append(('recipient', 'prior_recipient', 3000))
    first = mine(core, prep.issued['mining']['address'], 101)[0]
    coinbase = core.get('getblock', dict(blockhash=first, verbosity=2))['tx'][0]
    initial = sat(coinbase['vout'][0]['value'])
    require(initial == 5_000_000_000, 'INITIAL_SUBSIDY')
    prep.logical['coinbase'] = (coinbase['txid'], 0)
    rows.append(('split_change', 'split_change', initial - sum(v for _, _, v in rows) - PREP_FEE))
    prep.confirm(core, [prep.payment(core, 'technical', ['coinbase'], rows)])
    require(tip(core)['height'] == 102, 'SPLIT_HEIGHT')
    return prep


def target_prehistory(core, prep, recipe):
    for height in (103, 104, 105):
        txids = []
        if height == 104:
            prior = dict(recipe.prior)
            for i, group in enumerate(recipe.cospends):
                payee = f'payee_{i}'
                txids.append(prep.payment(core, 'S1', ['old_' + a for a in group],
                                          [(payee, payee, sum(prior[a] for a in group) - PREP_FEE)]))
            if recipe.own_change:
                old, change, value = recipe.own_change
                txids.append(prep.payment(core, 'S1', ['old_' + old], [
                    ('payee_change', 'payee_change', value),
                    (change, 'own_change', prior[old] - value - PREP_FEE)]))
                prep.own_changes.append(((prep.issued[old]['address'],), prep.issued[change]['address']))
                prep.receipts.append((prep.logical['own_change'], None))
        for label, address, value, tag, slot in recipe.receipts():
            if slot == height:
                txids.append(prep.payment(core, 'S2', ['fund_' + label], [(address, label, value)]))
                if label.startswith('live_'):
                    prep.receipts.append((prep.logical[label], tag))
        if txids:
            prep.confirm(core, txids)


def project_chain(core, prep):
    current = tip(core)
    genesis = core.get('getblockhash', dict(height=0))
    require(genesis == GENESIS_HASH, 'GENESIS')
    origins, projected, omitted, observed, values = {}, [], set(), set(), {}
    previous = genesis
    for height in range(1, current['height'] + 1):
        blockhash = core.get('getblockhash', dict(height=height))
        block = core.get('getblock', dict(blockhash=blockhash, verbosity=2))
        require((block['height'], block['hash'], block['previousblockhash']) ==
                (height, blockhash, previous), 'BLOCK_LINK')
        previous = blockhash
        for position, tx in enumerate(block['tx']):
            txid = tx['txid']
            coinbase = 'coinbase' in tx['vin'][0]
            require(coinbase == (position == 0), 'COINBASE_POSITION')
            inputs = [] if coinbase else [(i['txid'], i['vout']) for i in tx['vin']]
            require(not (omitted & set(inputs)), 'OMITTED_OUTPUT_SPENT')
            origins[txid] = blockhash, height
            outputs = []
            for index, row in enumerate(tx['vout']):
                require(index == row['n'], 'OUTPUT_INDEX')
                value, script = sat(row['value']), row['scriptPubKey']
                if (coinbase and index == len(tx['vout']) - 1 and value == 0
                        and script['type'] == 'nulldata' and script['hex'].startswith('6a24aa21a9ed')):
                    omitted.add((txid, index))
                    continue
                require(value > 0 and script['type'] == 'witness_v0_keyhash'
                        and script['hex'].startswith('0014') and len(script['hex']) == 44,
                        'PUBLIC_OUTPUT')
                outputs.append(dict(vout=index, address=script['address'], script_id=script['hex'],
                                    script_type='P2WPKH', value_sats=value))
            if coinbase:
                require(len(outputs) == 1 and outputs[0]['address'] == prep.issued['mining']['address'],
                        'COINBASE_PROJECTION')
            else:
                require(txid in prep.expected and prep.block_by_tx[txid] == blockhash, 'FOREIGN_HISTORY')
                require(prep.expected[txid] == (tuple(inputs), tuple((o['address'], o['value_sats'])
                        for o in outputs)), 'DECODED_PREPARATION')
                require(sum(values[pair] for pair in inputs) -
                        sum(o['value_sats'] for o in outputs) == PREP_FEE, 'PREPARATION_FEE')
                observed.add(txid)
            values.update({(txid, o['vout']): o['value_sats'] for o in outputs})
            projected.append(dict(id=txid, coinbase=coinbase, height=height, position=position,
                                  inputs=[dict(transaction=t, vout=v) for t, v in inputs], outputs=outputs))
    require(observed == prep.expected.keys() and previous == current['hash'], 'HISTORY_COVERAGE')
    public = PublicExport.from_mapping(dict(transactions=projected))
    require(digest(canonical_json(public.to_mapping()).encode()) == public.digest, 'PUBLIC_DIGEST')
    return public, origins, current, len(omitted), genesis


def make_truth(public, registered, cohort_addresses, baseline, source_aliases=None):
    """Build a separate evaluator bundle from issuance facts and materialized history."""
    aliases = source_aliases or {}
    truth = dict(owner_classes={'actor': 'actor', 'technical': 'technical'},
                 addresses={}, outputs={}, transactions={})
    first, prior = {}, {}
    for tx in public.transactions:
        payer = None if tx.coinbase else prior[tx.inputs[0].transaction, tx.inputs[0].vout]
        truth['transactions'][tx.id] = dict(payer=payer)
        for output in tx.outputs:
            address = output.address
            owner, purpose = registered[address]
            owner = aliases.get(owner, owner)
            truth['owner_classes'].setdefault(owner, 'source')
            truth['addresses'][address] = dict(owner=owner, purpose=[purpose])
            truth['outputs'][f'{tx.id}:{output.vout}'] = dict(owner=owner, purpose=purpose)
            prior[tx.id, output.vout] = owner
            first.setdefault(address, dict(block_height=tx.height, in_block_position=tx.position,
                                          transaction=tx.id, vout=output.vout))
    require({a for a, label in truth['addresses'].items() if label['owner'] == 'actor'}
            == set(cohort_addresses), 'ACTOR_COHORT')
    cohort = dict(kind='arbitrary_set_arithmetic', actors={'actor': list(cohort_addresses)},
                  baseline_after_transaction=baseline, conceptual_future_addresses=[],
                  enrollment_slots={a: first[a] for a in cohort_addresses})
    return truth, cohort, validate_ownership(public, truth, cohort)


def prepare_bundle(public, prep, cohort_addresses, baseline, eligible, source_aliases=None):
    # P is wired before evaluator ownership, from the same materialized facts.
    p_inputs = make_p_inputs(public, baseline, eligible, prep.receipts, prep.own_changes)
    truth, cohort, validated = make_truth(public, prep.registered, cohort_addresses, baseline,
                                          source_aliases)
    return p_inputs, truth, cohort, validated


@dataclass
class Materialized:
    name: str
    recipe: object
    prep: Preparation
    public: PublicExport
    origins: dict
    tip: dict
    omitted: int
    genesis: str
    wallet_state: dict
    p_inputs: tuple
    truth: dict
    cohort: dict
    validated: object

    @property
    def intent(self):
        return Intent('S1', self.recipe.amount, change_position(self.name),
                      self.prep.issued['recipient'], self.prep.issued['change'])


def wallet_projection(core, prep, origins, current, public):
    actual_tip = tip(core)
    wallet = core.get('getwalletinfo', wallet='S1')
    pool = core.get('getmempoolinfo')
    locks = core.get('listlockunspent', wallet='S1')
    require(actual_tip == current == wallet['lastprocessedblock'], 'WALLET_TIP')
    require(pool['loaded'] is True and pool['size'] == 0 and locks == [], 'O10_SCOPE')
    require(sat(pool['mempoolminfee']) == sat(pool['minrelaytxfee']) == 100, 'MEMPOOL_POLICY')
    flags = {k: wallet[k] for k in ('descriptors', 'private_keys_enabled',
                                    'external_signer', 'avoid_reuse')}
    require(flags == dict(descriptors=True, private_keys_enabled=True,
                          external_signer=False, avoid_reuse=False), 'WALLET_FLAGS')
    registration = {}
    for label in ('recipient', 'change'):
        declared = prep.issued[label]
        info = core.get('getaddressinfo', dict(address=declared['address']), 'S1')
        require(info['ismine'] == (label == 'change') and
                info['scriptPubKey'] == declared['script_hex'] and
                (label == 'recipient' or info['solvable']), 'REGISTERED_INTENT')
        registration[label] = dict(address=declared['address'], script_hex=info['scriptPubKey'],
                                   ismine=info['ismine'], solvable=info['solvable'])
    points = {(tx.id, o.vout): o for tx in public.transactions for o in tx.outputs}
    listed = core.get('listunspent', unspent_params(), 'S1')
    coins, observed = {}, {}
    eligible = []
    for entry in listed:
        pair = outpoint(entry)
        require(pair in points and pair not in coins, 'LISTED_OUTPOINT')
        out = points[pair]
        origin, height = origins[pair[0]]
        confirmations = current['height'] - height + 1
        confirmed = core.get('getrawtransaction', dict(txid=pair[0], verbosity=2, blockhash=origin))
        prev = core.get('gettxout', dict(txid=pair[0], n=pair[1], include_mempool=True))
        addr = core.get('getaddressinfo', dict(address=out.address), 'S1')
        original = confirmed['vout'][pair[1]]
        require(confirmed['txid'] == pair[0] and confirmed['blockhash'] == origin and
                confirmed['confirmations'] == confirmations >= 1 and
                'coinbase' not in confirmed['vin'][0] and prev and not prev['coinbase'] and
                prev['bestblock'] == current['hash'] and
                prev['confirmations'] == entry['confirmations'] == confirmations,
                'CONFIRMED_PREVOUT')
        require(entry['spendable'] is entry['solvable'] is entry['safe'] is True and
                addr['ismine'] is addr['solvable'] is True and
                entry['address'] == original['scriptPubKey']['address'] == out.address and
                entry['scriptPubKey'] == addr['scriptPubKey'] == prev['scriptPubKey']['hex'] ==
                original['scriptPubKey']['hex'] == out.script_id and
                sat(entry['amount']) == sat(prev['value']) == sat(original['value']) == out.value_sats,
                'ELIGIBLE_COIN')
        coins[pair] = dict(txid=pair[0], vout=pair[1], value_sats=out.value_sats,
                           script_hex=out.script_id, confirmations=confirmations, origin_height=height,
                           coinbase=False, safe=True, solvable=True, spendable=True, locked=False,
                           reserved=False, gettxout_present=True, owner='S1')
        observed[pair] = dict(txid=pair[0], vout=pair[1], gettxout_present=True,
                              value_sats=out.value_sats, script_hex=out.script_id,
                              ismine=True, solvable=True)
        eligible.append(Coin(pair, out.address, out.value_sats))
    require(set(coins) == {pair for pair, _ in prep.receipts}, 'LIVE_RECEIPT_SET')
    registry = Registry.from_dict(dict(tip=current, wallet_flags=flags, outpoints=list(coins.values()),
        addresses=[addr for label, addr in prep.issued.items() if addr['owner'] == 'S1'
                   or label == 'recipient']))
    reservations = []
    projection = dict(listunspent=[coins[pair] for pair in sorted(coins)], listlockunspent=locks,
        getwalletinfo={k: wallet.get(k) for k in ('keypoolsize', 'keypoolsize_hd_internal',
                                                'txcount', 'lastprocessedblock')},
        getblockchaininfo=current, getmempoolinfo=dict(loaded=pool['loaded'], size=pool['size'],
            relay=sat(pool['minrelaytxfee']), minimum=sat(pool['mempoolminfee']), entries=[]),
        getaddressinfo=registration, reservations=reservations, registrations=registration,
        gettxout=[observed[pair] for pair in sorted(observed)])
    return dict(tip=current, entries=[], coins=coins, observed=observed, eligible=eligible,
                registry=registry, projections=projection)


def materialize(core, prep, name, recipe):
    public, origins, current, omitted, genesis = project_chain(core, prep)
    state = wallet_projection(core, prep, origins, current, public)
    addresses = {prep.issued[label]['address']: label for label in recipe.cohort}
    receipts = dict(prep.receipts)
    actual = Counter((addresses[coin.address], coin.value_sats, receipts[coin.outpoint])
                     for coin in state['eligible'])
    require(actual == Counter(recipe.live), 'RECIPE_LIVE')
    observed = Counter(addresses[o.address] for tx in public.transactions for o in tx.outputs
                       if o.address in addresses)
    expected = Counter(a for _, a, _, _, _ in recipe.receipts())
    if recipe.own_change:
        expected[recipe.own_change[1]] += 1
    require(observed == expected, 'RECIPE_REUSE')
    seen = {o.address for tx in public.transactions for o in tx.outputs}
    require((prep.issued['recipient']['address'] in seen) == recipe.seen and
            prep.issued['change']['address'] not in seen, 'INTENT_FRESHNESS')
    baseline = public.transactions[-1].id
    p_inputs, truth, cohort, validated = prepare_bundle(
        public, prep, tuple(sorted(addresses)), baseline, state['eligible'])
    base, augmented = partitions(public, baseline, prep.own_changes)
    groups = tuple(normalize_partition(p, addresses) for p in (base, augmented))
    expected_groups = tuple(tuple(sorted(tuple(sorted(group)) for group in p))
                            for p in (recipe.h_components, recipe.p_components))
    require(groups == expected_groups, 'RECIPE_PARTITIONS', groups)
    if name == 'DEV-04':
        require(len(groups[1]) == 3 < len(groups[0]) == 4, 'OWN_CHANGE_STRICT_MERGE')
    return Materialized(name, recipe, prep, public, origins, current, omitted, genesis,
                        state, p_inputs, truth, cohort, validated)


def normalize_partition(partition, labels):
    return tuple(sorted(tuple(sorted(labels[a] for a in group if a in labels))
                        for group in partition if any(a in labels for a in group)))


def hypothetical(state, proposal):
    public = state.public.to_mapping()
    txid = 'hyp_' + proposal['proposal_hash'][:16]
    outputs = []
    truth = deepcopy(state.truth)
    truth['transactions'][txid] = dict(payer='actor')
    for index, out in enumerate(proposal['outputs']):
        is_change = out['role'] == 'change'
        registered = state.intent.change if is_change else state.intent.recipient
        address = registered['address']
        owner, purpose = ('actor', 'change') if is_change else ('payee_target', 'payment')
        row = truth['addresses'].setdefault(address, dict(owner=owner, purpose=[]))
        if purpose not in row['purpose']:
            row['purpose'].append(purpose)
        truth['owner_classes'].setdefault(owner, 'source')
        truth['outputs'][f'{txid}:{index}'] = dict(owner=owner, purpose=purpose)
        outputs.append(dict(address=address, script_id=out['script_hex'], value_sats=out['value_sats'],
                            script_type='P2WPKH', vout=index))
    public['transactions'].append(dict(id=txid, coinbase=False, position=0,
        height=state.tip['height'] + 1, outputs=outputs,
        inputs=[dict(transaction=tx, vout=v) for tx, v in sorted(proposal['inputs'])]))
    export = PublicExport.from_mapping(public)
    return export, validate_ownership(export, truth, state.cohort), txid


INSUFFICIENT = 'The preselected coins total amount does not cover the transaction target'


def failed_disposition(reply):
    if (reply.status == 'RPC_ERROR' and reply.error['code'] == -4
            and reply.error['message'].startswith(INSUFFICIENT)):
        return 'conclusively_infeasible'
    return 'unresolved'


class Funder:
    def __init__(self, core, state, setting, scope):
        self.core, self.wallet_state, self.intent = core, state.wallet_state, state.intent
        self.amount, self.scope, self.setting = self.intent.amount, scope, setting
        self.flight = SingleFlight(f'r4:{scope}:{setting}:exact')
        self.rows = {}
        self.normalized = {}

    def __call__(self, points):
        return self.quote(points)

    def quote(self, points=None):
        exact = None if points is None else tuple(sorted(tuple(p) for p in points))
        params = self.intent.params(exact, False)
        payload = key_payload(self.wallet_state, 'S1', self.setting, params, self.amount,
                              self.intent.recipient['address'])
        key = keys(payload, self.intent.change['address'])
        namespace = self.flight.namespace if exact is not None else f'r4:{self.scope}:{self.setting}:D'

        def dispatch():
            row = identity(self.scope, self.setting, payload['mode'],
                           'exact' if exact is not None else 'D', self.intent, params, key, namespace)
            start = monotonic()
            reply = None
            trace_before = len(self.core.trace)
            try:
                reply = self.core.call(FUND, params, 'S1')
            except (BankRefusal, O9CaseRefusal) as exc:
                if exc.code not in CAPS:
                    raise
                row.update(disposition='unresolved', error_detail=dict(fault=exc.code))
                if len(self.core.trace) > trace_before:
                    event = self.core.trace[-1]
                    row.update(draw_id=f"{self.scope}/draw-{event['dispatch']:05}",
                               raw_dispatch_sha256=event['raw_dispatch_sha256'])
            if reply is not None:
                row.update(draw_id=f'{self.scope}/draw-{reply.number:05}',
                           raw_dispatch_sha256=reply.raw_sha256)
                if reply.status != 'OK':
                    row.update(disposition=failed_disposition(reply), error_detail=reply.error,
                               invariant_passed=True)
                else:
                    try:
                        normalized = from_dispatch(reply).normalized
                        passed = model(row, normalized, self.wallet_state, self.intent,
                                       sat(reply.result['fee']), reply.result['changepos'])
                        if exact is not None:
                            passed &= tuple(sorted(map(tuple, row['inputs']))) == exact
                        passed &= self.eligible(row['inputs'])
                        if not passed:
                            raise BankRefusal('FUNDED_MODEL')
                    except (ValueError, KeyError, TypeError, ArithmeticError, IndexError) as exc:
                        row.update(disposition='unresolved', error_detail=dict(
                            fault='funded_model_invariant', kind=type(exc).__name__))
                    else:
                        row.update(disposition='feasible', invariant_passed=True,
                                   selection_algorithm=reply.algorithm)
                        self.normalized[key[1]] = (normalized, reply.result['changepos'])
            row['elapsed_ms'] = milliseconds(start)
            self.rows[key[1]] = row
            return row

        if exact is None:
            require(key[1] not in self.rows, 'AUTOMATIC_REDRAW')
            return dispatch()
        require(exact and self.eligible(exact), 'EXACT_ADAPTER_ELIGIBILITY')
        return self.flight.quote(key[1], dispatch)

    def eligible(self, inputs):
        rows = [dict(txid=tx, vout=v) for tx, v in inputs]
        return eligibility.validate(self.wallet_state['registry'], 'S1', rows, rows,
                                    list(self.wallet_state['observed'].values())).status == 'ELIGIBLE'

    def parity(self, d, x_d):
        if not x_d or x_d['disposition'] != 'feasible':
            return dict(matched=None, diffs=None, distinct_draws=(
                bool(x_d['draw_id'] and d['draw_id'] != x_d['draw_id']) if x_d else None))
        left, lp = self.normalized[d['construction_key']]
        right, rp = self.normalized[x_d['construction_key']]
        diffs = psbt.compare_d_exact(left, right, d['fee_sats'], x_d['fee_sats'], lp, rp)
        return dict(matched=all(kind != 'structural' for _, kind in diffs), diffs=diffs,
                    distinct_draws=d['draw_id'] != x_d['draw_id'])

    def cache_integrity(self):
        observed = {f"{self.scope}/draw-{r['dispatch']:05}": r['raw_dispatch_sha256']
                    for r in self.core.trace if r['method'] == FUND and
                    r['launch'] == len(self.core.launches)}
        retained = {r['draw_id']: r['raw_dispatch_sha256']
                    for r in self.rows.values() if r['draw_id']}
        draws = [row['draw_id'] for row in self.rows.values() if row['draw_id']]
        return (retained == observed and len(set(draws)) == len(draws) and
                all(self.flight.accept(key, key) is row for key, row in self.rows.items()
                    if row['mode'] == 'exact') and
                all(row['invariant_passed'] for row in self.rows.values()))


def restore_quote(core, state, scope, setting):
    core.restore('quote_source', scope, 'QUOTE', setting, ('S1',))
    restored = quote_projection(core, state)
    fields = compare_projection(state.wallet_state, restored)
    return Funder(core, state, setting, scope), restored, fields


def quote_projection(core, state):
    return wallet_projection(core, state.prep, state.origins, state.tip, state.public)


def clone_snapshot(source_core, core):
    source = source_core.root / 'chain_indep_base'
    target = core.root / 'chain_indep_base'
    copy_tree(source, target)
    for entry in sorted(target.rglob('*'), key=lambda p: -len(p.parts)):
        entry.chmod(0o500 if entry.is_dir() else 0o400)
    target.chmod(0o500)
    expected = source_core.snapshots['chain_indep_base']
    core.snapshots['chain_indep_base'] = expected.copy()
    require(tree_digest(target) == (expected['tree_sha256'], expected['files'], expected['bytes']),
            'CLONE_SOURCE')
    core.restore('chain_indep_base', core.root.name, 'PREP', 'manual', ())
    for wallet in (*WALLETS, 'S3'):
        core.get('loadwallet', dict(filename=wallet, load_on_startup=False), wallet=None)
    require(sorted(core.get('listwallets')) == sorted((*WALLETS, 'S3')), 'CLONE_WALLETS')
