"""Frozen static evaluation, evidence accounting, and atomic publication."""
import base64
from collections import Counter
import ctypes
import errno
import json
import os
from pathlib import Path
import tempfile
from time import monotonic

from paper01_durable.common import digest
from paper01_durable.derive import canon
from paper01_live.attestation import port_has_listener
from paper01_live.core_process import LIVE_SETTINGS, owned_path, private_file, sync_dir, tree_digest
from paper01_o9_cases.harness import MAX_STORAGE, milliseconds
from paper01_signing.boundary import check_report
from paper01_static.metrics import cohort_metrics, common_cohort, pair_counts
from paper01_static.observers import cioh_only, h_std, oracle_own_output
from paper01_static.public import PublicExport, canonical_json

from .bank_spec import DEVELOPMENT_BANK_SPEC
from .chain_independence import run_chain_independence
from .materialize import (CAPS, SETTINGS, Bank, BankRefusal, base_preparation,
                          compare_projection, hypothetical, materialize, normalize_partition,
                          quote_projection, require, restore_quote, target_prehistory)
from .solver_p import RULES, Coin, opportunity, partitions, solve_p

TAG = 'paper01_dev_bank_v1'
FRAME = TAG.encode() + b'\x00'
GOVERNANCE = dict(
    bank_status='preliminary_development_only_not_frozen',
    d2_status='OPEN_PRELIMINARY_AUDIT_ONLY',
    p_information_status='richer_information_reference_d2_matching_unresolved',
    d10_status='OPEN_REPORT_ONLY',
    acceptance_holdout_evaluated=False,
    development_states_can_never_be_holdouts=True,
)
MECHANICAL = (
    'state_materialization', 'truth_ownership_isolation', 'chain_design_check',
    'o9_confirmed_scope_o10', 'matching_restoration', 'retention_classification_integrity',
    'surplus_cache_invariant_integrity', 'p_search_certification',
    'exhaustive_vs_bnb_validation', 'unresolved_blocking_control', 'disclosure_hygiene',
)
D10_ROWS = (
    'decision_opportunities', 'cohort_headroom_resolution', 'dev_d_vs_p_range',
    'dev_retention_service_levels', 'dev_surplus_liquidity_dominance',
)
OPPORTUNITY_RULE = (
    'at least two fee-valid exact input subsets with different predicted immediate component joins',
    'Differences that only change outpoint identity within an already linked address component are not enough.',
)


def code_inventory():
    return sorted([p.name, digest(p.read_bytes())] for p in Path(__file__).parent.glob('*.py'))


def observations(public, validated):
    return h_std(public), cioh_only(public), oracle_own_output(public, validated.own_outputs)


def evaluate(state, proposal):
    if proposal is None or proposal['disposition'] != 'feasible':
        return None
    public, truth, tx = hypothetical(state, proposal)
    baseline = state.cohort['baseline_after_transaction']
    actors = state.cohort['actors']
    observers = observations(public, truth)
    h_base = observers[0].at(baseline)
    owners = dict(truth.owners)
    result = {}
    for observer in observers:
        base, current = observer.at(baseline), observer.at(tx)
        record = dict(baseline_partition=base, final_partition=current,
                      proposal_annotation=observer.annotations[tx],
                      cohort=cohort_metrics(public, truth, actors, base, current),
                      full_history_cross_owner_diagnostic=pair_counts(current, owners.keys(), owners))
        if observer is not observers[0]:
            record['H_std_common_cohort'] = common_cohort(actors, h_base, base, current)
        result[observer.name] = record
    return dict(hypothetical_txid=tx, public_with_tx_sha256=public.digest, observers=result)


def baseline_metrics(state):
    baseline = state.cohort['baseline_after_transaction']
    actors = state.cohort['actors']
    return {obs.name: cohort_metrics(state.public, state.validated, actors,
            obs.at(baseline), obs.at(baseline)) for obs in observations(state.public, state.validated)}


def joins(search, d):
    cert = search.certificate()
    result = dict(D_objective=None, D_known_source_count=None, D_unknown_singleton_count=None,
                  avoidable_component_joins=None, lexicographic_source_delta=None,
                  avoidable_source_joins=None, null_reasons={})
    if d['disposition'] == 'feasible':
        mask = search.universe.mask(d['inputs'])
        result['D_objective'] = search.universe.objective(mask, d)
        _, known, unknown = search.universe.prefix(mask)
        result.update(D_known_source_count=known, D_unknown_singleton_count=unknown)
    d_obj = result['D_objective']
    if d_obj and cert['minimum_component']:
        result['avoidable_component_joins'] = d_obj[0] - search.best[0]
    if d_obj and cert['complete_lexicographic_optimum']:
        result['lexicographic_source_delta'] = d_obj[1] - search.best[1]
        if d_obj[0] == search.best[0]:
            result['avoidable_source_joins'] = result['lexicographic_source_delta']
    for field, value in result.items():
        if value is None:
            why = 'D_unavailable' if d_obj is None else 'certificate_missing'
            if field == 'avoidable_source_joins' and result['lexicographic_source_delta'] is not None:
                why = 'not_applicable_different_component_counts'
            result['null_reasons'][field] = why
    return result


def liquidity(state, row):
    if not row or row['disposition'] != 'feasible':
        return None
    remaining = sum(coin.value_sats for coin in state.p_inputs[2]) - row['input_sum_sats']
    return dict(unspent_input_sats=remaining, funded_change_sats=row['change_sats'] or 0,
                residual_wallet_sats=remaining + (row['change_sats'] or 0),
                surplus_to_fee_sats=row['fee_sats'] - row['modeled_vsize'],
                change_emitted=row['change_sats'] is not None)


def measure_setting(core, state, setting, catalogues):
    scope = state.name + '-' + setting
    started = monotonic()
    funder, initial, restored = restore_quote(core, state, scope, setting)
    trace_start = len(core.trace)
    effects = {}
    before = initial

    def project_after(label):
        nonlocal before
        try:
            after = quote_projection(core, state)
        except ValueError as exc:
            if getattr(exc, 'code', None) not in CAPS:
                raise
            effects[label] = dict(projection=dict(equal=False, reason=exc.code))
            return
        effects[label] = compare_projection(before, after)
        before = after

    d = funder.quote()
    project_after('D')
    x = funder(d['inputs']) if d['disposition'] == 'feasible' else None
    project_after('X_D')
    search = solve_p(*state.p_inputs, funder)
    catalogue_key = f'{state.name}_{setting}'
    catalogues[catalogue_key] = search.catalogue()
    project_after('P')
    choice = opportunity(search, x)
    catalogues[catalogue_key] = catalogue = search.catalogue()
    project_after('opportunity')
    p = search.exact[search.winner] if search.winner is not None else None
    proposals = dict(D=d, X_D=x, P=p)
    metrics = {label: evaluate(state, proposal) for label, proposal in proposals.items()}
    parity = funder.parity(d, x)
    cert = search.certificate()
    c, sources, classification = state.recipe.prospective
    observed = (search.best or (None, None))[:2]
    expected_feasibility = 'no_feasible_subset' if c is None else 'feasible'
    expected_opportunity = ('absent' if classification in (
        'no_opportunity_feasible', 'prospective_infeasible') else 'present')
    deviations = dict(optimum_tiers=observed != (c, sources),
                      P_feasibility=cert['feasibility_status'] != expected_feasibility,
                      D_feasibility=(d['disposition'] == 'feasible') != (c is not None),
                      opportunity=choice['opportunity_status'] != expected_opportunity)
    exact_draws = [row for row in funder.rows.values() if row['mode'] == 'exact']
    quote_trace = core.trace[trace_start:]
    summary = dict(
        setting=setting, effective_settings=LIVE_SETTINGS[setting],
        change_position=state.intent.position, proposals=proposals, parity=parity,
        metrics=metrics, null_reasons={
            label: (proposal['disposition'] if proposal else
                    (cert['feasibility_status'] if label == 'P' else 'D_unavailable'))
            for label, proposal in proposals.items() if metrics[label] is None},
        liquidity={label: liquidity(state, proposal) for label, proposal in proposals.items()},
        joins=joins(search, d), opportunity=choice, certificates=cert, optimum=search.best,
        retention=dict(prospective=state.recipe.prospective, deviations=deviations,
                       abandonment=False, automatic_attempts=int(d['draw_id'] is not None),
                       exact_attempts=sum(row['draw_id'] is not None for row in exact_draws),
                       exact_outcomes=Counter(row['disposition'] for row in exact_draws)),
        catalogue_sha256=digest(canon(catalogue)), counts=catalogue['counts'],
        pruning_counts=catalogue['pruning_counts'], universe=catalogue['universe'],
        exhaustive_vs_bnb=search.exhaustive_valid,
        exact_control_draws=(sum(row['draw_id'] is not None for row in search.exact.values())
                             if search.exhaustive else 0),
        cache_integrity=funder.cache_integrity(),
        matched_frozen_state=all(x['equal'] for x in restored.values()) and
            all(v['equal'] for phase in effects.values() for v in phase.values()),
        post_quote_mutations=sum(r['method'] in (
            'getnewaddress', 'lockunspent', 'sendrawtransaction', 'walletprocesspsbt', 'generatetoaddress')
                                 for r in quote_trace),
        restore_fields=restored, axis5=effects,
        timing_ms=dict(search.timings_ms, total=milliseconds(started)),
    )
    core.discard()
    return summary


def measure_state(bank, name, recipe, report, files, catalogues):
    started = monotonic()
    with bank.session(name) as core:
        prep = base_preparation(core, name, recipe)
        target_prehistory(core, prep, recipe)
        state = materialize(core, prep, name, recipe)
        files[f'public/{name}.json'] = canonical_json(state.public.to_mapping()).encode()
        files[f'restricted/{name}_truth.json'] = canon(dict(truth=state.truth, cohort=state.cohort))
        base, aug = partitions(state.public, state.p_inputs[1], state.p_inputs[4])
        labels = {prep.issued[label]['address']: label for label in recipe.cohort}
        history = {tx.id: tx.height for tx in state.public.transactions if not tx.coinbase}
        core.freeze('quote_source', state.tip)
        wallet_identity = {wallet: tree_digest(core.root / 'quote_source' / 'wallets' / wallet)[0]
                           for wallet in ('technical', 'S1', 'S2')}
        history_labels = {pair: label for label, pair in prep.logical.items()}
        row = dict(state_id=name, split=recipe.split, design='per_state_isolated', name=name,
                   tip=state.tip, regtest_genesis=state.genesis,
                   first_block=state.origins[state.public.transactions[0].id][0],
                   prehistory_sha256=state.public.digest,
                   truth_bundle_sha256=digest(files[f'restricted/{name}_truth.json']),
                   omitted_coinbase_witness_commitments_count=state.omitted,
                   baseline_after_tx=state.p_inputs[1], recipe=dict(
                        payment_sats=recipe.amount, recipient_status='seen' if recipe.seen else 'fresh',
                        number_of_utxos=len(recipe.live), prospective=recipe.prospective),
                   local_information=dict(
                        tag_status='provisional D2 actor-local receipt/invoice references',
                        receipts=[dict(outpoint=pair, source_tag=tag) for pair, tag in prep.receipts],
                        own_change_records=prep.own_changes,
                       receipt_provenance=[
                           dict(outpoint=pair, logical_receipt=history_labels[pair],
                                confirming_height=state.origins[pair[0]][1],
                                record_kind='local_own_change_issuance' if
                                    history_labels[pair] == 'own_change' else 'local_receipt')
                           for pair, _ in prep.receipts]),
                   materialized_manifest=dict(issued=prep.issued, logical_outpoints=prep.logical,
                       histories=history, origin_blocks={tx: state.origins[tx][0] for tx in history},
                       wallet_snapshot_sha256=wallet_identity,
                       eligible_utxos=state.wallet_state['projections']['listunspent'],
                       wallet_projection=state.wallet_state['projections']),
                   h_std_components=normalize_partition(base, labels),
                   p_augmented_components=normalize_partition(aug, labels),
                   baseline_metrics=baseline_metrics(state), cells={})
        report['states'][name] = row
        for setting in SETTINGS:
            row['cells'][setting] = measure_setting(core, state, setting, catalogues)
        row['frozen_unchanged'] = core.frozen_unchanged()
        row['elapsed_ms'] = milliseconds(started)


def verify_isolation(states, chains):
    distinct_history = set()
    distinct_addresses = set()
    distinct_tips = set()
    distinct_base_blocks = set()
    distinct_datadirs = set()
    distinct_processes = set()
    distinct_wallets = set()
    verified = {}
    for name, row in states.items():
        manifest = row['materialized_manifest']
        addresses = {v['address'] for v in manifest['issued'].values()}
        history = set(manifest['histories'])
        launches = chains[name]['launches']
        ids = {(v['identity']['pid'], v['identity']['pid_start_ticks']) for v in launches
               if 'identity' in v}
        path = chains[name]['datadir']
        wallets = set(manifest['wallet_snapshot_sha256'].values())
        # All independent chains share Core's fixed regtest genesis. The first
        # mined block, tip, addresses and decoded non-coinbase graph must differ.
        independent = (not (distinct_history & history or distinct_addresses & addresses or
                            distinct_processes & ids or distinct_wallets & wallets)
                       and len(ids) == len(wallets) == 3 and
                       row['tip']['hash'] not in distinct_tips and
                       row['first_block'] not in distinct_base_blocks and path not in distinct_datadirs)
        verified[name] = dict(independent=independent, process_identities=sorted(ids),
                              datadir=path, foreign_transactions=0, unique_wallet_addresses=len(addresses))
        distinct_addresses.update(addresses)
        distinct_history.update(history)
        distinct_processes.update(ids)
        distinct_wallets.update(wallets)
        distinct_datadirs.add(path)
        distinct_tips.add(row['tip']['hash'])
        distinct_base_blocks.add(row['first_block'])
    return verified


def unresolved_control():
    """Inject unresolved exact RPCs into two independent solver runs."""
    public = PublicExport.from_mapping(dict(transactions=[
        dict(id=label, height=i, position=0, coinbase=True, inputs=[], outputs=[
            dict(vout=0, address=label, script_id='script_' + label, script_type='P2WPKH',
                 value_sats=7000)])
        for i, label in enumerate(('a', 'b', 'c'), 1)]))
    coins = tuple(Coin((label, 0), label, 7000) for label in ('a', 'b', 'c'))
    tags = {coin.outpoint: 'tag_' + coin.address for coin in coins}
    winner = (('b', 0), ('c', 0))

    class InjectedFunder:
        amount = 6000

        def __init__(self, blocked):
            self.blocked = blocked

        def __call__(self, points):
            if points == self.blocked:
                return dict(disposition='unresolved')
            if points == winner:
                return dict(disposition='feasible', fee_sats=178, change_sats=7822)
            return dict(disposition='conclusively_infeasible')

    results = {}
    for label, blocked in (('lower_component', (('a', 0),)),
                           ('same_component', (('a', 0), ('b', 0)))):
        search = solve_p(public, 'c', coins, tags, (), InjectedFunder(blocked))
        cert = search.certificate()
        exact = search.exact[search.universe.mask(blocked)]
        catalogue = search.catalogue()
        catalogue.pop('timings_ms')
        results[label] = dict(
            **cert, unresolved_disposition=exact['disposition'], winning_witness=search.best[-1],
            no_automatic_fallback=search.best[-1] == winner,
            partial_coverage=sum(catalogue['counts'].values()), retained_catalogue=catalogue,
            passed=cert['minimum_component'] is (label == 'same_component') and
                   cert['complete_lexicographic_optimum'] is False and
                   exact['disposition'] == 'unresolved')
    return results


def gates(report):
    states, chains = report['states'], report['execution']['chains']
    cells = [cell for row in states.values() for cell in row['cells'].values()]
    checks = {key: False for key in MECHANICAL}
    materialized = set(states) == set(DEVELOPMENT_BANK_SPEC)
    complete = len(cells) == 20
    all_launches = [launch for chain in chains.values() for launch in chain['launches']]
    clean = (len(chains) == 14 and len(all_launches) == 40 and
             all(launch['pre_auth_attested'] and launch['stop_attested'] and
                 launch['clean_shutdown'] and launch['returncode'] == 0 for launch in all_launches) and
             all(chain['frozen_unchanged'] and all(r['matched'] for r in chain['restores'])
                 for chain in chains.values()))
    prune_counts = Counter()
    for cell in cells:
        prune_counts.update(cell['pruning_counts'])
    small = [cell for cell in cells if cell['universe'] <= 63]
    checks.update(
        state_materialization=materialized and clean,
        truth_ownership_isolation=complete and all(
            row['truth_bundle_sha256'] and row['local_information'] for row in states.values()),
        chain_design_check=materialized and clean and report['chain_independence'].get('provisional_check')
            and all(row['independent'] for row in report['state_isolation'].values()),
        o9_confirmed_scope_o10=complete and all(cell['post_quote_mutations'] == 0
                                               and cell['matched_frozen_state'] for cell in cells),
        matching_restoration=complete and clean and all(
            cell['matched_frozen_state'] and (cell['parity']['distinct_draws'] is True or
            cell['proposals']['D']['disposition'] != 'feasible') for cell in cells),
        retention_classification_integrity=complete and all(
            row['split'] == 'development' and 'deviations' in cell['retention']
            for row in states.values() for cell in row['cells'].values()),
        surplus_cache_invariant_integrity=complete and all(cell['cache_integrity'] for cell in cells),
        p_search_certification=complete and all(
            cell['certificates']['complete_lexicographic_optimum'] or
            cell['certificates']['no_feasible_subset_certified'] for cell in cells),
        exhaustive_vs_bnb_validation=len(small) == 12 and
            all(cell['exhaustive_vs_bnb'] and cell['certificates']['exhaustive_enumeration'] for cell in small)
            and sum(cell['exact_control_draws'] for cell in small) == 264
            and all(prune_counts[rule] > 0 for rule in RULES),
        unresolved_blocking_control=all(result['passed'] for result in report['unresolved_controls'].values()),
        disclosure_hygiene=True,  # report is returned/published only after scan succeeds
    )
    report['pruning_totals'] = dict(prune_counts)
    counts = Counter(cell['opportunity']['opportunity_status'] for cell in cells)
    report['opportunity_totals'] = {status: counts[status] for status in ('present', 'absent', 'unresolved')}
    return dict({key: 'PASS' if checks[key] else 'FAIL' for key in MECHANICAL},
                **{key: 'REPORT-ONLY (D10 OPEN)' for key in D10_ROWS},
                acceptance_holdout_evaluation='NOT_EVALUATED (D2 & D10 open; development only)')


def scan(bank, report, framed, files):
    require(framed.startswith(FRAME) and framed[len(FRAME):] == canon(report), 'REPORT_FRAME')
    check_report(framed, bank.passwords)
    for name, data in files.items():
        check_report(name.encode() + b'\x00' + data, bank.passwords)
    passwords = tuple(p.encode() for p in bank.passwords)
    for path in bank.raw.glob('*.json'):
        raw = path.read_bytes()
        record = json.loads(raw)
        encoded = record['raw_response_b64']
        response = base64.b64decode(encoded, validate=True) if encoded is not None else b''
        require(not any(password in raw or password in response for password in passwords),
                'RAW_DISCLOSURE')
        require(path.stem == digest(raw) and record['response_sha256'] ==
                (digest(response) if encoded is not None else None), 'RAW_HASH')


def file_inventory(directory):
    return {str(p.relative_to(directory)): dict(sha256=digest(raw), bytes=len(raw))
            for p in sorted(directory.glob('*/*')) if p.is_file() for raw in [p.read_bytes()]}


def verify_export(directory, code_digest):
    manifest = json.loads((directory / 'manifest.json').read_bytes())
    require(manifest == dict(code_digest=code_digest, files=file_inventory(directory)), 'EXPORT_MANIFEST')
    for path in (directory, *directory.rglob('*')):
        require(not path.is_symlink() and path.stat().st_mode & 0o777 ==
                (0o700 if path.is_dir() else 0o600), 'EXPORT_MODE')
    report = json.loads((directory / 'sanitized/report.json').read_bytes())
    require((directory / 'sanitized/report.framed').read_bytes() == FRAME + canon(report),
            'EXPORT_FRAME')
    for state_id, state in report['states'].items():
        require(manifest['files'][f'public/{state_id}.json']['sha256'] == state['prehistory_sha256'],
                'EXPORTED_PUBLIC_DIGEST')
        require(manifest['files'][f'restricted/{state_id}_truth.json']['sha256'] ==
                state['truth_bundle_sha256'], 'EXPORTED_TRUTH_DIGEST')
        for setting, cell in state['cells'].items():
            require(manifest['files'][f'catalogues/{state_id}_{setting}.json']['sha256'] ==
                    cell['catalogue_sha256'], 'EXPORTED_CATALOGUE_DIGEST')
    return manifest


def publish(bank, destination, report, framed, files):
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix='.r4-export-') as temporary:
        stage = Path(temporary) / 'bundle'
        stage.mkdir(mode=0o700)
        for name in ('public', 'restricted', 'catalogues', 'sanitized', 'raw'):
            (stage / name).mkdir(mode=0o700)
        private_file(stage / 'sanitized/report.json', framed[len(FRAME):])
        private_file(stage / 'sanitized/report.framed', framed)
        for name, data in files.items():
            private_file(stage / name, data)
        for path in bank.raw.glob('*.json'):
            private_file(stage / 'raw' / path.name, path.read_bytes())
        private_file(stage / 'manifest.json', canon(dict(
            code_digest=report['code_digest'], files=file_inventory(stage))))
        for path in (*[p for p in stage.iterdir() if p.is_dir()], stage):
            sync_dir(path)
        verify_export(stage, report['code_digest'])
        rename = ctypes.CDLL(None, use_errno=True).renameat2
        if rename(-100, os.fsencode(stage), -100, os.fsencode(destination), 1):
            error = ctypes.get_errno()
            if error in (errno.EEXIST, errno.ENOTEMPTY):
                raise BankRefusal('EXPORT_EXISTS')
            raise OSError(error, os.strerror(error))
        sync_dir(destination.parent)
    verify_export(destination, report['code_digest'])


def run_dev_bank(bitcoind_path, *, export_dir=None, work_root=None, deadline_seconds=3600,
                 storage_cap_bytes=MAX_STORAGE, max_core_funding_calls=2500):
    if export_dir is not None:
        require(not os.path.lexists(export_dir), 'EXPORT_EXISTS')
    destination = owned_path(export_dir) if export_dir is not None else None
    hashes = code_inventory()
    require(len(hashes) <= 6 and sum(p.stat().st_size for p in Path(__file__).parent.glob('*.py'))
            <= 100000, 'PACKAGE_BUDGET')
    started = monotonic()
    bank = Bank(bitcoind_path, work_root, deadline_seconds, storage_cap_bytes, max_core_funding_calls)
    report = dict(tag=TAG, **GOVERNANCE, opportunity_rule=OPPORTUNITY_RULE,
                  retention_stage='Stage -1a preliminary development',
                  code_files=hashes, code_digest=digest(canon(hashes)), states={},
                  chain_independence={}, state_isolation={}, unresolved_controls=unresolved_control())
    files, catalogues = {}, {}
    failure = None
    try:
        try:
            report['chain_independence'] = run_chain_independence(bank)
            for name, recipe in DEVELOPMENT_BANK_SPEC.items():
                measure_state(bank, name, recipe, report, files, catalogues)
        except Exception as exc:
            failure = exc
        report['state_isolation'] = verify_isolation(report['states'], bank.chains)
        report['execution'] = dict(chains=bank.chains, raw_archive_objects=len(list(bank.raw.glob('*.json'))),
            funding_dispatches=bank.funding, daemon_launches=bank.launch_count,
            signing_dispatches=sum(c['signing_dispatches'] for c in bank.chains.values()),
            peak_working_bytes=bank.peak, elapsed_ms=milliseconds(started),
            funding_limit=bank.funding_cap, storage_limit_bytes=bank.storage,
            deadline_seconds=deadline_seconds, launch_limit=60,
            clean_loopback_teardown=not port_has_listener(),
            failure=None if failure is None else dict(
                type=type(failure).__name__, code=getattr(failure, 'code', None)))
        report['gates'] = gates(report)
        report['integrity_passed'] = (failure is None and report['execution']['clean_loopback_teardown']
                                      and all(report['gates'][key] == 'PASS' for key in MECHANICAL))
        report['disclosure_scan_clean'] = True
        require(code_inventory() == hashes, 'CODE_CHANGED_DURING_RUN')
        files.update({f'catalogues/{key}.json': canon(value) for key, value in catalogues.items()})
        framed = FRAME + canon(report)
        scan(bank, report, framed, files)
        if destination:
            target = destination if report['integrity_passed'] else destination.with_name(
                destination.name + '-incomplete')
            publish(bank, target, report, framed, files)
            if failure:
                failure.add_note(f'Partial R4 evidence: {target}')
        if failure:
            raise failure
        return json.loads(framed[len(FRAME):])
    finally:
        bank.cleanup()
