"""C6: exact-set validation from supplied history and observations."""
from dataclasses import dataclass
from .records import outpoint, Refusal

CHECKS = ('registered_outpoint', 'ownership', 'signing_capable', 'unspent', 'value_matches_history', 'script_matches_history', 'coinbase_maturity', 'confirmations_range', 'safe', 'solvable', 'not_locked', 'not_reserved', 'no_duplicate', 'canonical_order', 'complete_set')


@dataclass(frozen=True)
class Eligibility:
    status: str
    check: str = ''
    canonical_set: tuple = ()


def validate(registry, wallet, declared_set, submitted_set, observation):
    r = registry.record
    for name in ('tip', 'addresses', 'outpoints', 'wallet_flags'):
        if name not in r:
            return Eligibility('UNRESOLVED_VALIDATION', name)
    if 'height' not in r['tip']:
        return Eligibility('UNRESOLVED_VALIDATION', 'height')
    for record, names in ((r['wallet_flags'], ('descriptors', 'private_keys_enabled', 'external_signer', 'avoid_reuse')),):
        for name in names:
            if name not in record:
                return Eligibility('UNRESOLVED_VALIDATION', name)
    for records, names in ((r['addresses'], ('script_hex', 'owner')),
                           (r['outpoints'], ('txid', 'vout')),
                           (observation, ('txid', 'vout')),
                           (submitted_set, ('txid', 'vout')),
                           (declared_set, ('txid', 'vout'))):
        for record in records:
            for name in names:
                if name not in record:
                    return Eligibility('UNRESOLVED_VALIDATION', name)
    try:
        submitted = tuple(outpoint(p) for p in submitted_set)
        declared = tuple(outpoint(p) for p in declared_set)
        coins = {outpoint(p): p for p in r['outpoints']}
        observed = tuple(outpoint(p) for p in observation)
    except Refusal as error:
        return Eligibility('REFUSED', error.check)
    if len(set(observed)) != len(observed):
        return Eligibility('UNRESOLVED_VALIDATION', 'duplicate_observation')
    obs = dict(zip(observed, observation))
    failures = []
    if any(p not in coins for p in submitted):
        failures.append('registered_outpoint')
    for p in submitted:
        if p not in coins:
            continue
        c = coins[p]
        if p not in obs:
            return Eligibility('UNRESOLVED_VALIDATION', 'observation')
        o = obs[p]
        for name in ('value_sats', 'script_hex', 'confirmations', 'coinbase', 'origin_height', 'locked', 'reserved', 'safe', 'solvable'):
            if name not in c:
                return Eligibility('UNRESOLVED_VALIDATION', name)
        for name in ('gettxout_present', 'value_sats', 'script_hex', 'ismine', 'solvable'):
            if name not in o:
                return Eligibility('UNRESOLVED_VALIDATION', name)
        for name in ('descriptors', 'private_keys_enabled', 'external_signer', 'avoid_reuse'):
            if name not in r['wallet_flags']:
                return Eligibility('UNRESOLVED_VALIDATION', name)
        matches = [a for a in r['addresses'] if a['script_hex'] == c['script_hex']]
        flags = r['wallet_flags']
        conditions = (
            ('ownership', len(matches) == 1 and matches[0]['owner'] == wallet and o['ismine'] is True),
            ('signing_capable', flags['descriptors'] is True and flags['private_keys_enabled'] is True and flags['external_signer'] is False),
            ('unspent', o['gettxout_present'] is True),
            ('value_matches_history', type(o['value_sats']) is int and o['value_sats'] == c['value_sats']),
            ('script_matches_history', o['script_hex'] == c['script_hex']),
            ('coinbase_maturity', c['coinbase'] is False or (c['coinbase'] is True and r['tip']['height'] - c['origin_height'] + 1 >= 101)),
            ('confirmations_range', type(c['confirmations']) is int and 1 <= c['confirmations'] <= 9999999),
            ('safe', c['safe'] is True),
            ('solvable', c['solvable'] is True and o['solvable'] is True),
            ('not_locked', c['locked'] is False),
            ('not_reserved', c['reserved'] is False))
        failures.extend(name for name, passed in conditions if not passed)
    if len(set(submitted)) != len(submitted):
        failures.append('no_duplicate')
    if submitted != tuple(sorted(submitted)):
        failures.append('canonical_order')
    if set(submitted) != set(declared):
        failures.append('complete_set')
    for name in CHECKS:
        if name in failures:
            return Eligibility('REFUSED', name)
    return Eligibility('ELIGIBLE', canonical_set=tuple(sorted(submitted)))
