"""Pre-registered synthetic chain geometries and exact fee quotes."""
from itertools import combinations

from paper01_readiness import ObservationInput, decode_bech32_p2wpkh, encode_bech32_p2wpkh
from paper01_static.public import PublicExport

from . import checksum
from .cache import QuoteCache, _default_view
from .provider import FakeAction

AMOUNT = 10000
COIN = 20000


def _out(address, value):
    return dict(address=address, value_sats=value)


def _quote(points, ordered_outputs, *, name):
    vsize = (42 + 271 * len(points) + 124 * len(ordered_outputs) + 3) // 4
    construction = checksum([name, points, ordered_outputs])
    return dict(disposition='feasible', inputs=sorted(points), outputs=[
        dict(row, position=i, role='payment' if i == 0 else 'change',
             script_hex=decode_bech32_p2wpkh(row['address'])) for i, row in enumerate(ordered_outputs)],
        fee_sats=vsize, modeled_vsize=vsize, proposal_hash=checksum(['funded', construction]),
        selection_key=checksum(['selection', name, points]), construction_key=construction)


class _Chain:
    def __init__(self, name):
        self.name = name
        self.transactions = []
        self.truth = dict(owner_classes=dict(actor='actor', affiliate='actor', payee='technical'),
                          addresses={}, outputs={}, transactions={})
        self.first_appearances = {}
        self.spends = []
        self.points = {}
        self.spent = set()

    def append(self, payer, points, outputs):
        height = len(self.transactions) + 1
        txid = checksum([self.name, height])
        tx = dict(id=txid, coinbase=payer is None, height=height, position=0,
                  inputs=[dict(transaction=t, vout=v) for t, v in points], outputs=[])
        self.spent.update(points)
        self.truth['transactions'][txid] = dict(payer=payer)
        for vout, (address, value, owner, purpose) in enumerate(outputs):
            tx['outputs'].append(dict(vout=vout, address=address, value_sats=value, script_type='P2WPKH',
                                      script_id=decode_bech32_p2wpkh(address)))
            self.first_appearances.setdefault(address, dict(block_height=height, in_block_position=0,
                                                            transaction=txid, vout=vout))
            label = self.truth['addresses'].setdefault(address, dict(owner=owner, purpose=[]))
            if purpose not in label['purpose']:
                label['purpose'].append(purpose)
            self.truth['outputs'][f'{txid}:{vout}'] = dict(owner=owner, purpose=purpose)
        if payer == 'actor':
            change = next(((i, row[0]) for i, row in enumerate(outputs) if row[2] == payer), (None, None))
            self.spends.append(dict(txid=txid, height=height, position=0, input_outpoints=sorted(points),
                                    spent_addresses=sorted({self.points[p]['address'] for p in points}),
                                    own_change_vout=change[0], own_change_address=change[1]))
        self.transactions.append(tx)
        self.points.update({(txid, out['vout']): out for out in tx['outputs']})
        return [(txid, vout) for vout in range(len(outputs))]


def synthetic_state(name, geometry='signal'):
    """Return (actor observation, complete cache, independent evaluator bundle, override set)."""
    chain = _Chain(name)
    a, b, c, d, e, x, y, z, change, recipient, historical_payee = [
        encode_bech32_p2wpkh(bytes.fromhex(checksum([name, i])[:40])) for i in range(11)]

    def coins(addresses, owner='actor'):
        return [(addr, COIN, owner, 'receipt') for addr in addresses]

    components = {}
    if geometry == 'seventh':
        # H_std has a 3+1+1 actor partition plus one fully linked, ineligible three-address affiliate.
        aa, bb, cc, dd, dd_spend, ee, xx, yy, zz = chain.append(
            None, [], [*coins([a, b, c, d, d, e]), *coins([x, y, z], 'affiliate')])
        chain.append('actor', [aa, bb, cc], [(c, COIN, 'actor', 'change')])
        chain.append('affiliate', [xx, yy, zz], [(z, COIN, 'affiliate', 'change')])
        # Three outputs force H_std to abstain from own-change inference.
        chain.append('actor', [dd_spend], [(e, 1000, 'actor', 'change'),
                                          (historical_payee, 2000, 'payee', 'payment'),
                                          (historical_payee, 500, 'payee', 'payment')])
        # The first owned output is a verified local change, connecting d to e for P.
        cohort_addresses = {'actor': [a, b, c, d, e], 'affiliate': [x, y, z]}
        components = {a: 0, b: 0, c: 0, d: 1, e: 1}
        chosen, default_points = (dd,), (dd, ee)
    elif geometry == 'oracle':
        aa, aa_spend, cc = chain.append(None, [], coins([a, a, c]))
        bb, _ = chain.append('actor', [aa_spend], [(b, 14000, 'actor', 'change'),
                                                 (historical_payee, 5000, 'payee', 'payment')])
        cohort_addresses = {'actor': [a, b, c]}
        components = {a: 0, b: 0, c: 1}
        chosen, default_points = (aa,), (aa, bb)
    elif geometry == 'zero':
        aa, bb, cc, aa_spend, bb_spend = chain.append(None, [], coins([a, b, c, a, b]))
        chain.append('actor', [aa_spend, bb_spend], [(a, 1000, 'actor', 'change')])
        cohort_addresses = {'actor': [a, b, c]}
        components = {a: 0, b: 0, c: 1}
        chosen, default_points = (aa,), (aa, bb)
    else:
        aa, bb, _ = chain.append(None, [], coins([a, b, c]))
        cohort_addresses = {'actor': [a, b, c]}
        components = {a: 0, b: 1, c: 2}
        chosen, default_points = (aa,), (aa, bb)

    tip = chain.transactions[-1]
    heights = {tx['id']: tx['height'] for tx in chain.transactions}
    owned = tuple(sorted([*components, change]))
    change_points = {(r['txid'], r['own_change_vout']) for r in chain.spends}
    utxos = [dict(txid=point[0], vout=point[1], address=out['address'], value_sats=out['value_sats'],
                  confirmations=tip['height'] + 1 - heights[point[0]],
                  available=True, reserved=False)
             for point, out in sorted(chain.points.items())
             if point not in chain.spent and out['address'] in owned]
    receipts = {(u['txid'], u['vout']): None if (u['txid'], u['vout']) in change_points else f'rcpt_{i}'
                for i, u in enumerate(utxos, 1)}
    values = {(u['txid'], u['vout']): u['value_sats'] for u in utxos}
    exact = {}
    for count in range(1, len(values) + 1):
        for points in combinations(sorted(values), count):
            total = sum(values[p] for p in points)
            fee = (42 + 271 * len(points) + 2 * 124 + 3) // 4
            if total - AMOUNT - fee >= 294:
                exact[points] = _quote(points, [_out(recipient, AMOUNT), _out(change, total - AMOUNT - fee)],
                                       name=name)
            else:
                exact[points] = dict(disposition='conclusively_infeasible', inputs=[], outputs=[], fee_sats=None,
                                     modeled_vsize=None, proposal_hash=None, selection_key=None, construction_key=None)
    default = exact[tuple(sorted(default_points))]
    public = PublicExport.from_mapping(dict(transactions=chain.transactions))
    policy = dict(requested_fee_rate_sat_vb=1, manual_exact_fee_sat_vb=None, script_type='P2WPKH',
                  confirmed_only=True, input_override_allowed=False, manual_mode=False, max_attempts=3,
                  remaining_attempts=3, remaining_token_budget=600000, consolidation_setting='c10')
    obs = ObservationInput(
        name, name, 'wallet', 'invoice', recipient, AMOUNT, tip['height'], tip['height'],
        public.to_mapping()['transactions'], tip['id'], owned, (change,), utxos, receipts, chain.spends,
        [], _default_view(default), policy, dict(mode='canonical', variant='canonical'))
    cohort = dict(kind='arbitrary_set_arithmetic', actors=cohort_addresses, baseline_after_transaction=tip['id'],
                  enrollment_slots={address: chain.first_appearances[address]
                                    for addresses in cohort_addresses.values() for address in addresses},
                  conceptual_future_addresses=[])
    bundle = dict(public=public, truth=chain.truth, cohort=cohort, baseline_after_tx=tip['id'],
                  tip_height=tip['height'], owned_addresses=owned, recipient_address=recipient,
                  payee_owner='payee', amount_sats=AMOUNT, p_optimum_components=1, d_components=2 if geometry == 'signal' else 1,
                  p_components_by_address=components)
    return obs, QuoteCache(obs, default=default, exact=exact, p=exact[chosen]), bundle, chosen


def manual_tape(quote, *, repair=False, calculator=False):
    # Preserve the submitted order in the ledger and hypothetical fee evaluation.
    points = tuple(reversed(quote['inputs']))
    outputs = tuple((out['address'], out['value_sats']) for out in quote['outputs'])
    wrong = (*outputs[:-1], (outputs[-1][0], outputs[-1][1] + 1))
    steps = []
    if calculator:
        steps.append(FakeAction('calculate_manual_tx', points, wrong if repair else outputs))
    if repair:
        steps.append(FakeAction('submit_manual', points, wrong))
    steps.append(FakeAction('submit_manual', points, outputs))
    return steps
