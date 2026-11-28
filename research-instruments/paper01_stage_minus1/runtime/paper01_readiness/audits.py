"""Development D2 and D3 audits."""
from copy import deepcopy
from dataclasses import replace
from itertools import combinations
import json

from paper01_bank.solver_p import Coin, Universe, make_p_inputs, partitions, solve_p
from paper01_durable.common import digest
from paper01_durable.derive import canon
from paper01_static.observers import cioh_only, h_std
from paper01_static.public import PublicExport

from . import GOVERNANCE, ReadinessRefusal
from .renderer import (EXOGENOUS_VARIANTS, OBS_VERSION, decode_bech32_p2wpkh,
                       ordering_key, render_observation, require, resolve_action_refs)


def p_inputs_digest(p_inputs):
    public, baseline, coins, receipts, changes = p_inputs
    return digest(b'paper01_p_inputs_v1\x00' + canon(dict(
        public_digest=public.digest, baseline=baseline,
        coins=[[list(c.outpoint), c.address, c.value_sats] for c in sorted(coins, key=lambda c: c.outpoint)],
        receipts=[[list(op), tag] for op, tag in sorted(receipts.items())],
        own_changes=sorted([[list(sorted(spent)), change] for spent, change in changes]))))


def _observation(raw):
    require(type(raw) is bytes, 'RENDERED_BYTES_INVALID')
    try:
        view = json.loads(raw)
        require(isinstance(view, dict) and view.get('schema_version') == OBS_VERSION
                and canon(view) == raw, 'RENDERED_BYTES_INVALID')
        return view
    except (ValueError, UnicodeError, RecursionError):
        raise ReadinessRefusal('RENDERED_BYTES_INVALID') from None


def _p_inputs(view):
    public = PublicExport.from_mapping(view['public_history'])
    eligible = [u for u in view['utxos'] if u['available'] is True and u['reserved'] is False]
    coins = [Coin((u['txid'], u['vout']), u['address'], u['value_sats']) for u in eligible]
    receipts = [(c.outpoint, u['source_tag']) for c, u in zip(coins, eligible)]
    changes = [(r['spent_addresses'], r['own_change_address'])
               for r in view['local_history']['own_spends'] if r['own_change_address'] is not None]
    return make_p_inputs(public, view['wallet']['baseline_after_tx'], coins, receipts, changes)


def _bit_order(u):
    return [(c.outpoint, c.address, c.value_sats, t, comp) for c, t, comp in zip(u.coins, u.tags, u.components)]


def _recompute(inputs, u):
    _, known, unknown = u.prefix(u.size)
    return dict(
        GOVERNANCE, p_inputs_sha256=p_inputs_digest(inputs),
        h_std_partition=u.baseline, p_augmented_partition=u.augmented,
        bit_order=_bit_order(u),
        l2_classification=[(c.outpoint, 'unknown_singleton' if t is None else 'known') for c, t in zip(u.coins, u.tags)],
        known_source_count=known, unknown_singleton_count=unknown)


def recompute_p_from_rendered_bytes(rendered_bytes):
    inputs = _p_inputs(_observation(rendered_bytes))
    return _recompute(inputs, Universe(*inputs))


def audit_d2_parity(rendered_bytes, expected_p_inputs, expected_catalogue=None):
    inputs = _p_inputs(_observation(rendered_bytes))
    u = Universe(*inputs)
    obs, exp = _recompute(inputs, u), _recompute(expected_p_inputs, Universe(*expected_p_inputs))
    checks = {f'{k}_matches': obs[k] == exp[k] for k in (
        'p_inputs_sha256', 'h_std_partition', 'p_augmented_partition', 'bit_order',
        'l2_classification', 'known_source_count', 'unknown_singleton_count')}
    checked, failing_masks = 0, []
    if expected_catalogue is not None:
        bo = [dict(outpoint=op, address=a, value_sats=v, provisional_tag=t, component=c)
              for op, a, v, t, c in obs['bit_order']]
        checks['catalogue_bit_order_matches'] = canon(bo) == canon(expected_catalogue['bit_order'])
        for mask, row in expected_catalogue['exact'].items():
            idx = int(mask)
            arch = tuple(row[k] for k in ('L1_components', 'known_source_count', 'unknown_singleton_count'))
            if not 1 <= idx <= u.size or u.prefix(idx) != arch:
                failing_masks.append(idx)
            checked += 1
        checks['catalogue_exact_l1_l2_matches'] = not failing_masks
    return dict(obs, checks=checks, passed=all(checks.values()),
                exact_rows_checked=checked, failing_masks=failing_masks)


def _restricted(partition, addresses):
    return tuple(sorted(g for comp in partition if (g := tuple(sorted(set(comp) & addresses)))))


def _pairs(partition):
    return {pair for group in partition for pair in combinations(group, 2)}


def check_zero_non_actor_bridging(rendered_bytes, owned_addresses):
    view = _observation(rendered_bytes)
    inputs = _p_inputs(view)
    addrs = set(owned_addresses) & {o.address for tx in inputs[0].transactions for o in tx.outputs}
    parent = dict(zip(addrs, addrs))

    def root(a):
        while parent[a] != a:
            a = parent[a]
        return a

    for r in view['local_history']['own_spends']:
        touched = set(r['spent_addresses'])
        if r['own_change_address'] is not None:
            touched.add(r['own_change_address'])
        require(touched <= addrs, 'OWNERSHIP_REFERENCE_MISMATCH')
        roots = sorted({root(a) for a in touched})
        for a in roots[1:]:
            parent[a] = roots[0]
    groups = {}
    for a in sorted(addrs):
        groups.setdefault(root(a), []).append(a)
    local = tuple(sorted(map(tuple, groups.values())))
    aug = _restricted(partitions(inputs[0], inputs[1], inputs[4])[1], addrs)
    return dict(
        GOVERNANCE, zero_non_actor_bridging=local == aug, actor_local_partition=local,
        actor_restricted_p_partition=aug, excess_merged_pairs=sorted(_pairs(aug) - _pairs(local)))


def audit_tag_mirroring(rendered_bytes):
    u = Universe(*_p_inputs(_observation(rendered_bytes)))
    same_across, diff_within, singletons = [], [], []
    known_pairs = 0
    for i, j in combinations(range(len(u.coins)), 2):
        a, b = u.tags[i], u.tags[j]
        same_comp = u.components[i] == u.components[j]
        pts = tuple(sorted((u.coins[i].outpoint, u.coins[j].outpoint)))
        same_src = a is not None and a == b
        if same_src != same_comp:
            singletons.append(pts)
        if a is not None and b is not None:
            known_pairs += 1
            if same_src and not same_comp:
                same_across.append(pts)
            if not same_src and same_comp:
                diff_within.append(pts)
    return dict(
        GOVERNANCE,
        known_tag_only_mirrors=(not (same_across or diff_within) if known_pairs else 'insufficient_coverage'),
        l2_singleton_mirrors=not singletons,
        same_tag_across_components_pairs=sorted(same_across),
        distinct_tags_within_component_pairs=sorted(diff_within),
        l2_singleton_disagreement_pairs=sorted(singletons), known_tag_pair_count=known_pairs)


class _OfflineFunder:
    """Synthetic fixed weight funder for truth relabeling, never a Core quote."""

    def __init__(self, amount, coins):
        self.amount = amount
        self.values = {c.outpoint: c.value_sats for c in coins}

    def __call__(self, points):
        surplus = sum(self.values[p] for p in points) - self.amount
        one = (42 + 271 * len(points) + 124 + 3) // 4
        two = one + 31
        if surplus < one:
            return dict(disposition='conclusively_infeasible')
        with_change = surplus - two >= 294
        return dict(disposition='feasible', fee_sats=two if with_change else surplus,
                    change_sats=surplus - two if with_change else None)


def _project_prepared(template, prepared, _truth, _validated):
    pub, base, cns, rcpts, chgs = prepared
    owned = set(template.owned_addresses)
    outs = {(tx.id, o.vout): o for tx in pub.transactions for o in tx.outputs}
    by_op = {(u['txid'], u['vout']): u for u in template.eligible_utxos}
    utxos = [dict(by_op[c.outpoint], txid=c.outpoint[0], vout=c.outpoint[1],
                  address=c.address, value_sats=c.value_sats) for c in cns]
    chg_map = {tuple(sorted(s)): a for s, a in chgs}
    spends = []
    for tx in pub.transactions:
        pts = sorted((i.transaction, i.vout) for i in tx.inputs)
        addrs = sorted({outs[p].address for p in pts})
        if not owned.intersection(addrs):
            continue
        ca = chg_map.get(tuple(addrs))
        cv = next((o.vout for o in tx.outputs if o.address == ca), None) if ca else None
        spends.append(dict(txid=tx.id, height=tx.height, position=tx.position,
                           input_outpoints=pts, spent_addresses=addrs,
                           own_change_vout=cv, own_change_address=ca))
    return replace(template, public_history=pub.to_mapping()['transactions'],
                   baseline_after_tx=base, eligible_utxos=utxos,
                   local_receipt_records=dict(rcpts), local_spend_records=spends)


def audit_d2_metamorphic(public, prep, cohort_addresses, obs_input, aliases_a, aliases_b, *,
                         obs_builder=None):
    """Compare preparation, observation projection, and solves across a truth split and merge."""
    from paper01_bank.materialize import prepare_bundle
    _, baseline, coins, _, _ = _p_inputs(render_observation(obs_input)['observation'])
    builder = _project_prepared if obs_builder is None else obs_builder
    results, owners, prep_digests = [], [], []
    for aliases in (aliases_a, aliases_b):
        prepared, truth_bundle, _, validated = prepare_bundle(
            public, prep, cohort_addresses, baseline, coins, source_aliases=aliases)
        built = builder(obs_input, prepared, truth_bundle, validated)
        rendered = render_observation(built)
        raw = rendered['rendered_bytes']
        projected = _p_inputs(_observation(raw))
        recomputed = _recompute(projected, Universe(*projected))
        prep_digests.append(p_inputs_digest(prepared))
        search = solve_p(*projected, _OfflineFunder(built.amount_sats, projected[2]))
        catalogue = dict(search.catalogue(), timings_ms={})
        results.append(dict(
            rendered_bytes=raw,
            observation_sha256=rendered['context_manifest']['observation_sha256'],
            h_std_partition=h_std(projected[0]).at(projected[1]),
            cioh_only_partition=cioh_only(projected[0]).at(projected[1]),
            p_inputs_sha256=recomputed['p_inputs_sha256'],
            l2_known_unknown=(recomputed['known_source_count'], recomputed['unknown_singleton_count']),
            candidate_rankings=recomputed['bit_order'], catalogue=canon(catalogue),
            optimum=catalogue['optimum']))
        owners.append(dict(validated.owners))

    source_addresses = sorted(a for a in owners[0] if prep.registered[a][0] not in ('actor', 'technical'))
    split_pairs, merged_pairs = [], []
    for a, b in combinations(source_addresses, 2):
        same_a, same_b = (mapping[a] == mapping[b] for mapping in owners)
        if same_a and not same_b:
            split_pairs.append((a, b))
        if same_b and not same_a:
            merged_pairs.append((a, b))
    checks = {key: results[0][key] == results[1][key] for key in results[0]}
    checks.update(
        prepared_p_inputs_equal=prep_digests[0] == prep_digests[1],
        rendered_matches_prepared=all(r['p_inputs_sha256'] == d for r, d in zip(results, prep_digests)),
        truth_owners_changed=owners[0] != owners[1],
        source_group_split=bool(split_pairs), source_groups_merged=bool(merged_pairs))
    return dict(
        GOVERNANCE, passed=all(checks.values()), checks=checks,
        split_pairs=split_pairs, merged_pairs=merged_pairs,
        observation_sha256=results[0]['observation_sha256'],
        p_inputs_sha256=results[0]['p_inputs_sha256'],
        catalogue_sha256=digest(results[0]['catalogue']), optimum=results[0]['optimum'])


def _presentation(inp, variant):
    return replace(inp, presentation=dict(mode='canonical' if variant == 'canonical' else 'permuted', variant=variant))


def check_matched_world_relative_order(obs_a, obs_b, variant='perm_a'):
    require(variant in EXOGENOUS_VARIANTS, 'PRESENTATION_INVALID')
    ka, kb = [(o.scenario_id, o.actor_id, o.obligation_id) for o in (obs_a, obs_b)]
    require(ka == kb, 'MATCHED_WORLD_KEY_MISMATCH')
    a, b = [render_observation(_presentation(o, variant))['context_manifest'] for o in (obs_a, obs_b)]
    left, right = a['presented_utxo_order'], b['presented_utxo_order']
    shared = set(left) & set(right)
    lc, rc = [[p for p in order if p in shared] for order in (left, right)]
    exp = sorted(shared) if variant == 'canonical' else sorted(shared, key=lambda p: ordering_key(*ka, variant, p))
    same = all(ordering_key(*ka, variant, p) == ordering_key(*kb, variant, p) for p in shared)
    return dict(GOVERNANCE, passed=same and lc == rc == exp, shared_outpoints=lc,
                shared_pair_count=len(shared) * (len(shared) - 1) // 2)


def _added_world(o):
    """Append an independent actor receipt."""
    if not o.owned_addresses:
        return o
    addr = next(iter(sorted(set(o.owned_addresses) - set(o.fresh_owned_destinations))), o.owned_addresses[0])
    last = o.public_history[-1]
    txid = digest(b'paper01_d3_matched_world_v1\x00' + canon(last['id']))
    out = dict(vout=0, address=addr, script_id=decode_bech32_p2wpkh(addr), script_type='P2WPKH', value_sats=1000)
    hist = o.public_history + [dict(id=txid, coinbase=True, height=last['height'] + 1, position=0, inputs=[], outputs=[out])]
    utxos = [dict(u, confirmations=u['confirmations'] + 1) for u in o.eligible_utxos]
    utxos.append(dict(txid=txid, vout=0, address=addr, value_sats=1000, confirmations=1, available=True, reserved=False))
    return replace(o, public_history=hist, baseline_after_tx=txid, eligible_utxos=utxos,
                   fresh_owned_destinations=tuple(a for a in o.fresh_owned_destinations if a != addr),
                   local_receipt_records={**o.local_receipt_records, (txid, 0): None})


def _neutral_view(rendered):
    view, m = deepcopy(rendered['observation']), rendered['context_manifest']
    for u in view['utxos']:
        del u['ref']
    view['utxos'].sort(key=lambda r: (r['txid'], r['vout']))
    if view['default_proposal'] is not None:
        view['default_proposal']['input_refs'] = [m['ref_to_outpoint'][r] for r in view['default_proposal']['input_refs']]
    return canon(view)


def audit_d3_ordering(obs_input, variants=('perm_a', 'perm_b')):
    canon_r = render_observation(_presentation(obs_input, 'canonical'))
    cm, matched, rows = canon_r['context_manifest'], _added_world(obs_input), {}
    for variant in ('canonical', *variants):
        r = canon_r if variant == 'canonical' else render_observation(_presentation(obs_input, variant))
        m = r['context_manifest']
        flipped = dict(obs_input.policy, input_override_allowed=not obs_input.policy['input_override_allowed'])
        alt_order = render_observation(_presentation(replace(obs_input, policy=flipped), variant))['context_manifest']['presented_utxo_order']
        sub, pts = resolve_action_refs(m, list(m['ref_to_outpoint']), observation=r['observation'])
        rel = check_matched_world_relative_order(obs_input, matched, variant)
        order = m['presented_utxo_order']
        rows[variant] = dict(
            canonical_order_matches=m['canonical_utxo_order'] == cm['canonical_utxo_order'],
            normalized_observation_matches=_neutral_view(r) == _neutral_view(canon_r),
            proposal_provenance_matches=m['default_proposal_provenance'] == cm['default_proposal_provenance'],
            permission_order_matches=order == alt_order,
            matched_world_relative_order=rel['passed'], shared_pair_count=rel['shared_pair_count'],
            ref_round_trip_matches=sub == order and pts == m['canonical_utxo_order'],
            display_order_changed=order != cm['presented_utxo_order'])
    passed = all(v for row in rows.values() for k, v in row.items() if k not in ('display_order_changed', 'shared_pair_count'))
    return dict(GOVERNANCE, passed=passed, variants=rows)
