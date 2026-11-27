"""Shared-base Core comparison of target-first, target-last and isolated preparation."""
from copy import deepcopy

from paper01_static.observers import cioh_only, h_std, oracle_own_output

from .bank_spec import TARGET, UNRELATED
from .materialize import (SETTINGS, base_preparation, clone_snapshot, compare_projection,
                          materialize, normalize_partition, quote_projection, require,
                          restore_quote, target_prehistory, tip)

ARMS = ('shared_target_first', 'shared_target_last', 'per_state_isolated')


def unrelated_prehistory(core, prep):
    wallet, funding, _, payee, value = UNRELATED
    prep.confirm(core, [prep.payment(core, wallet, [funding], [(payee, payee, value)])])


def observers(state):
    baseline = state.cohort['baseline_after_transaction']
    labels = {state.prep.issued[label]['address']: label for label in TARGET.cohort}
    results = (h_std(state.public), cioh_only(state.public),
               oracle_own_output(state.public, state.validated.own_outputs))
    return {result.name: normalize_partition(result.at(baseline), labels) for result in results}


def target_comparison_view(state, quotes):
    prep = state.prep
    logical = {label: pair for label, pair in prep.logical.items() if not label.startswith('u_')}
    relative_origins = {block: i for i, block in enumerate(
        sorted({state.origins[tx][1] for tx in prep.expected
                if tx != prep.logical.get('u_pay', (None,))[0]}))}
    history = []
    for tx in state.public.transactions:
        if tx.id not in prep.expected or tx.id == prep.logical.get('u_pay', (None,))[0]:
            continue
        history.append(dict(txid=tx.id, target_stage=relative_origins[tx.height],
                            inputs=[(i.transaction, i.vout) for i in tx.inputs],
                            outputs=[(o.address, o.value_sats) for o in tx.outputs]))
    seen = {o.address for tx in state.public.transactions for o in tx.outputs}
    registered = {label: row for label, row in prep.issued.items() if not label.startswith('u_')}
    return dict(target_lineage=history, target_logical_outpoints=logical,
                observer_partitions=observers(state),
                freshness={label: row['address'] not in seen for label, row in registered.items()},
                target_registrations=registered, eligibility=state.wallet_state['projections']['listunspent'],
                tip=state.tip, public_sha256=state.public.digest, quotes=quotes,
                unrelated_txid=prep.logical.get('u_pay', (None,))[0])


def exact_diff(before, after):
    return {field: dict(equal=before[field] == after[field],
                        before=before[field] if before[field] != after[field] else None,
                        after=after[field] if before[field] != after[field] else None)
            for field in before}


def arm_quotes(core, state, arm):
    rows = {}
    for setting in SETTINGS:
        funder, before, restored = restore_quote(core, state, arm, setting)
        d = funder.quote()
        x = funder(d['inputs']) if d['disposition'] == 'feasible' else None
        parity = funder.parity(d, x)
        effects = compare_projection(before, quote_projection(core, state))
        rows[setting] = dict(D=d, X_D=x, parity=parity, restored=restored,
                             side_effects=effects, cache_integrity=funder.cache_integrity())
        core.discard()
    return rows


def run_chain_independence(bank):
    views = {}
    with bank.session('chain_indep_base') as base:
        prepared = base_preparation(base, 'chain_indep_base', TARGET, unrelated=True)
        base_tip = tip(base)
        base.freeze('chain_indep_base', base_tip)
        base_digest = base.snapshots['chain_indep_base']['tree_sha256']
        for arm in ARMS:
            with bank.session(arm) as core:
                clone_snapshot(base, core)
                prep = deepcopy(prepared)
                if arm == 'shared_target_last':
                    unrelated_prehistory(core, prep)
                target_prehistory(core, prep, TARGET)
                if arm == 'shared_target_first':
                    unrelated_prehistory(core, prep)
                state = materialize(core, prep, 'T_probe', TARGET)
                require(state.tip['height'] == (105 if arm == 'per_state_isolated' else 106),
                        'CHAIN_ARM_HEIGHT')
                core.freeze('quote_source', state.tip)
                views[arm] = target_comparison_view(state, arm_quotes(core, state, arm))
                require(core.frozen_unchanged(), 'CHAIN_ARM_FROZEN')
    first, last, isolated = (views[arm] for arm in ARMS)
    same = ('target_lineage', 'target_logical_outpoints', 'observer_partitions', 'freshness',
            'target_registrations')
    require(all(first[field] == last[field] == isolated[field] for field in same),
            'TARGET_LOGICAL_EQUIVALENCE')
    require(first['unrelated_txid'] == last['unrelated_txid'] and first['unrelated_txid']
            and isolated['unrelated_txid'] is None, 'UNRELATED_TX_ATTRIBUTION')
    require(first['tip'] != last['tip'] and first['eligibility'] != last['eligibility'], 'ORDER_CONTEXT')
    comparisons = {}
    for left, right in ((ARMS[0], ARMS[1]), (ARMS[0], ARMS[2]), (ARMS[1], ARMS[2])):
        old, new = views[left], views[right]
        comparisons[f'{left}_vs_{right}'] = dict(
            fields=exact_diff({key: value for key, value in old.items() if key != 'quotes'},
                              {key: value for key, value in new.items() if key != 'quotes'}),
            quotes={setting: {
                label: exact_diff(old['quotes'][setting][label], new['quotes'][setting][label])
                if old['quotes'][setting][label] and new['quotes'][setting][label]
                else dict(before=old['quotes'][setting][label], after=new['quotes'][setting][label])
                for label in ('D', 'X_D', 'parity')
            } for setting in SETTINGS})
    order_keys_diverge = all(first['quotes'][setting][label][key] !=
                             last['quotes'][setting][label][key]
                             for setting in SETTINGS for label in ('D', 'X_D')
                             for key in ('selection_key', 'construction_key'))
    integrity = all(quote['cache_integrity'] and
                    all(v['equal'] for k in ('restored', 'side_effects') for v in quote[k].values())
                    for arm in views.values() for quote in arm['quotes'].values())
    return dict(scope='empirical architectural comparison on Core v30.3',
                common_base_tip=base_tip, common_base_snapshot_sha256=base_digest,
                arms=views, pairwise_diffs=comparisons, order_keys_diverge=order_keys_diverge,
                target_normalized_equal=True, provisional_check=integrity and order_keys_diverge)
