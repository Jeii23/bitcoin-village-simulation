"""Mechanical integrity checks and direct disclosure scanning."""
import base64
from collections import Counter
from collections.abc import Mapping
import json

from paper01_bank.materialize import prepare_bundle
from paper01_bank.solver_p import RULES
from paper01_signing.boundary import check_report

from . import FRAME_R7, GOVERNANCE, Stage0BankRefusal, canon, checksum, digest, require
from .d10_evaluator import (
    _bound_registry, _retained, certified, exhaustive, funded, integer, parity_clean,
    registry_states_match, safe, sha256_field,
)
from .preflight import local_information, run_d2_audits
from .recipes import BATCHES, CAPS, SETTINGS

CHAIN_ARMS = ('shared_target_first', 'shared_target_last', 'per_state_isolated')
GATE_NAMES = (
    'state_materialization', 'truth_ownership_isolation', 'chain_design_check',
    'o9_confirmed_scope_o10', 'matching_restoration', 'retention_classification_integrity',
    'surplus_cache_invariant_integrity', 'p_search_certification',
    'exhaustive_vs_bnb_validation', 'unresolved_blocking_control', 'disclosure_hygiene',
    'registration_prep_budget',
)


def scan_stage0_bundle(report, files, raw_objects, passwords, *, frame=FRAME_R7):
    try:
        require(type(frame) is bytes and frame == FRAME_R7, 'STAGE0_FRAME_MISMATCH')
        require(isinstance(files, Mapping) and isinstance(raw_objects, Mapping),
                'STAGE0_SCAN_INPUTS_INVALID')
        passwords = tuple(passwords)
        require(bool(passwords) and all(type(p) is str and p for p in passwords),
                'STAGE0_SCAN_PASSWORD_INVALID')
        framed = frame + canon(report)
        check_report(framed, passwords)
        for name, data in files.items():
            require(type(name) is str and name and '\x00' not in name and type(data) is bytes,
                    'STAGE0_SCAN_FILE_INVALID')
            check_report(name.encode() + b'\x00' + data, passwords)
        for key, raw in raw_objects.items():
            require(sha256_field(key) and type(raw) is bytes and digest(raw) == key,
                    'STAGE0_RAW_HASH_MISMATCH')
            check_report(b'archive\x00' + raw, passwords)
            obj = json.loads(raw)
            encoded = obj['raw_response_b64']
            response = None if encoded is None else base64.b64decode(encoded, validate=True)
            expected = None if response is None else digest(response)
            require(obj['response_sha256'] == expected, 'STAGE0_RESPONSE_HASH_MISMATCH')
            if response is not None:
                require(not any(p.encode() in response for p in passwords), 'STAGE0_RAW_DISCLOSURE')
                text = response.decode('utf-8', 'replace')
                try:
                    decoded = json.loads(text)
                except ValueError:
                    decoded = text
                payload = decoded if isinstance(decoded, dict) else {'body': decoded}
                check_report(b'response\x00' + canon(payload), passwords)
    except Stage0BankRefusal:
        raise
    except (ValueError, TypeError, AttributeError, KeyError, RecursionError) as exc:
        raise Stage0BankRefusal('STAGE0_DISCLOSURE_SCAN_FAILED') from exc
    return dict(GOVERNANCE, passed=True, framed_sha256=digest(framed),
                files_scanned=len(files), raw_objects_scanned=len(raw_objects), secret_hits=0)


def _launch_ok(launch):
    return (all(launch[k] is True for k in ('pre_auth_attested','stop_attested','clean_shutdown'))
            and type(launch['returncode']) is int and launch['returncode'] == 0)


def _clean(states, chains):
    return all(row['frozen_unchanged'] is True and chains[name]['frozen_unchanged'] is True
               and len(chains[name]['launches']) >= 3 and all(
                   _launch_ok(launch) for launch in chains[name]['launches'])
               and len(chains[name]['restores']) >= 2 and all(
                   rec['matched'] is True for rec in chains[name]['restores'])
               for name,row in states.items())


def _d2(row, evidence):
    public = evidence['public']
    protected = {'actor', 'technical'}
    for key in ('aliases_a','aliases_b'):
        aliases = evidence[key]
        if protected.intersection(aliases) or protected.intersection(aliases.values()):
            return False
    if (public.digest != row['prehistory_sha256'] or
            public.digest != evidence['p_inputs'][0].digest or
            set(evidence['catalogues']) != set(SETTINGS)
            or not all(checksum(evidence['catalogues'][s]) ==
                       row['cells'][s]['catalogue_sha256'] and
                       checksum(row['cells'][s]['catalogue']) == row['cells'][s]['catalogue_sha256']
                       for s in SETTINGS)):
        return False
    prep = evidence['prep']
    _, truth, cohort, _ = prepare_bundle(public, prep, evidence['cohort_addresses'],
                                         evidence['p_inputs'][1], evidence['p_inputs'][2])
    if (checksum(dict(truth=truth, cohort=cohort)) != row['truth_bundle_sha256'] or
            row['truth_bundle_sha256'] != evidence['truth_bundle_sha256'] or
            not row['local_information'] or checksum(row['local_information']) !=
            checksum(evidence['local_information']) or checksum(local_information(prep)) !=
            checksum(row['local_information'])):
        return False
    _, parity, bridging, metamorphic = run_d2_audits(evidence)
    return (all(parity[s]['passed'] is True for s in SETTINGS)
            and bridging['zero_non_actor_bridging'] is True and metamorphic['passed'] is True
            and bool(metamorphic['split_pairs']) and bool(metamorphic['merged_pairs']))


def _design_arm_parity(report):
    if 'chain_independence' not in report:
        return True
    design = report['chain_independence']
    arms = design['arms']
    return (design['provisional_check'] is True and set(arms) == set(CHAIN_ARMS)
            and all(set(arm['quotes']) == set(SETTINGS) and all(parity_clean(quote)
                for quote in arm['quotes'].values()) for arm in arms.values()))


def _chain_design(report, states, chains):
    fields = {k: set() for k in ('directories','processes','wallets','history','addresses','tips','first')}
    for name,row in states.items():
        chain = chains[name]
        manifest = row['materialized_manifest']
        launches = chain['launches']
        ids = [(l['identity']['pid'],l['identity']['pid_start_ticks']) for l in launches]
        addresses = [v['address'] for v in manifest['issued'].values()]
        wallets = list(manifest['wallet_snapshot_sha256'].values())
        if not (all(integer(p,1) and integer(t,1) for p,t in ids)
                and len(wallets) == 3 and all(sha256_field(v) for v in wallets)):
            return False
        current = dict(directories=[chain['datadir']], processes=ids, wallets=wallets,
                       history=list(manifest['histories']), addresses=addresses,
                       tips=[row['tip']['hash']], first=[row['first_block']])
        if any(not values or not all(values) or len(values) != len(set(values))
               or fields[k].intersection(values) for k,values in current.items()):
            return False
        for k, values in current.items():
            fields[k].update(values)
    for b in report['execution']['batches'].values():
        for c in b['validation_clones'].values():
            pid = c['identity']['pid'], c['identity']['pid_start_ticks']
            if not (integer(pid[0], 1) and integer(pid[1], 1)) or pid in fields['processes']:
                return False
            fields['processes'].add(pid)
    return _design_arm_parity(report)


def _budget(report, registry):
    execution = report['execution']
    chains = execution['chains']
    if chains.keys() != registry.keys() or set(execution['batches']) != set(BATCHES):
        return False
    batches = execution['batches']
    total_launches, total_funding = 0, 0
    clone_owners = {}
    for batch in BATCHES:
        records = batches[batch]
        clones = records['validation_clones']
        if not isinstance(clones, dict) or len(clones) > CAPS['max_validation_clones_per_batch']:
            return False
        for key, clone in clones.items():
            name, setting = clone['state_id'], clone['setting']
            if (type(key) is not str or not key or key in clone_owners
                    or registry[name]['batch_id'] != batch or setting not in SETTINGS
                    or not _launch_ok(clone)):
                return False
            clone_owners[key] = name, setting
        launches = len(clones)
        for name, reg in registry.items():
            if reg['batch_id'] != batch:
                continue
            chain = chains[name]
            predicted = chain['predicted_prep_signings']
            if (not integer(predicted) or predicted != reg['predicted_prep_signings']
                    or predicted > CAPS['max_prep_signings_per_state']
                    or not integer(chain['signing_dispatches'])
                    or chain['signing_dispatches'] > CAPS['max_prep_signings_per_state']
                    or not integer(chain['funding_dispatches'])
                    or chain['funding_dispatches'] > CAPS['max_funding_calls_per_state']):
                return False
            launches += len(chain['launches'])
            total_funding += chain['funding_dispatches']
        if (not integer(records['daemon_launches']) or records['daemon_launches'] != launches
                or launches > CAPS['max_launches_per_batch']):
            return False
        total_launches += launches
    used_clones = set()
    for name, settings in report['signing_validation'].items():
        for setting, arms in settings.items():
            for validation in arms.values():
                key = validation['disposable_clone_id']
                if clone_owners[key] != (name,setting):
                    return False
                used_clones.add(key)
    return (used_clones == set(clone_owners)
            and integer(execution['daemon_launches']) and total_launches == execution['daemon_launches']
            and integer(execution['funding_dispatches']) and total_funding == execution['funding_dispatches']
            and total_funding <= CAPS['max_funding_calls_bank_wide'])


def _exhaustive(cells, registry):
    small = [(name, c) for name,c in cells if registry[name]['utxo_count'] <= 6]
    expected = 2*sum((1 << r['utxo_count'])-1 for r in registry.values() if r['utxo_count'] <= 6)
    counts = Counter()
    for _,cell in cells:
        values = cell['pruning_counts']
        if set(values) != set(RULES) or not all(integer(v) for v in values.values()):
            return False
        counts.update(values)
    return (len(small) == 2*sum(r['utxo_count'] <= 6 for r in registry.values())
            and all(exhaustive(c, registry[name]) for name,c in small)
            and sum(c['exact_control_draws'] for _,c in small) == expected
            and all(counts[rule] > 0 for rule in RULES))


def _unresolved_controls(report):
    controls = report['unresolved_controls']
    return (set(controls) == {'lower_component','same_component'}
            and all(controls[n]['passed'] is True
                    and controls[n]['minimum_component'] is (n == 'same_component')
                    and controls[n]['complete_lexicographic_optimum'] is False
                    and controls[n]['unresolved_disposition'] == 'unresolved'
                    and controls[n]['no_automatic_fallback'] is True for n in controls))


def evaluate_hardened_mechanical_gates(report, *, registry, d2_audit_inputs, files,
                                       raw_objects, passwords):
    pin = _bound_registry(registry)
    reg = registry['states']
    states = report.get('states') if isinstance(report, Mapping) else None
    checks = dict.fromkeys(GATE_NAMES, False)
    scan = None
    if (isinstance(report, Mapping) and report.get('registry_sha256') == pin
            and registry_states_match(states, reg) and all(report.get(k) == v for k,v in GOVERNANCE.items())):
        cells = [(n,c) for n,row in states.items() for c in row['cells'].values()]
        execution = report.get('execution')
        chains = execution.get('chains', {}) if isinstance(execution, Mapping) else {}
        complete_clean = safe(lambda: chains.keys() == reg.keys() and _clean(states, chains))
        checks.update(
            state_materialization=complete_clean,
            truth_ownership_isolation=safe(lambda: d2_audit_inputs.keys() == reg.keys()
                and all(_d2(row,d2_audit_inputs[n]) for n,row in states.items())),
            chain_design_check=complete_clean and safe(_chain_design,report,states,chains),
            o9_confirmed_scope_o10=safe(lambda: all(
                type(c['post_quote_mutations']) is int and c['post_quote_mutations'] == 0
                and c['matched_frozen_state'] is True for _,c in cells)),
            matching_restoration=complete_clean and safe(lambda: _design_arm_parity(report)
                and all(c['matched_frozen_state'] is True and (
                    c['proposals']['D']['disposition'] in ('unresolved','conclusively_infeasible')
                    or funded(c,'D') and parity_clean(c)) for _,c in cells)),
            retention_classification_integrity=safe(lambda: all(
                _retained(states[n],c,reg[n]) for n,c in cells)
                and len({c['proposals']['D']['draw_id'] for _,c in cells}) == 64),
            surplus_cache_invariant_integrity=safe(lambda: all(c['cache_integrity'] is True for _,c in cells)),
            p_search_certification=safe(lambda: all(certified(c,reg[n]) for n,c in cells)),
            exhaustive_vs_bnb_validation=safe(_exhaustive,cells,reg),
            unresolved_blocking_control=safe(_unresolved_controls,report),
            registration_prep_budget=safe(_budget,report,reg),
        )
        try:
            passwords = tuple(passwords)
            pre = dict(report, disclosure_scan_clean=False, disclosure_hygiene='FAIL')
            initial = scan_stage0_bundle(pre, files, raw_objects, passwords)
            require(initial['passed'] is True, 'STAGE0_INITIAL_SCAN_FAILED')
            derived = dict(pre, disclosure_scan_clean=True, disclosure_hygiene='PASS')
            scan = scan_stage0_bundle(derived, files, raw_objects, passwords)
            require(scan['passed'] is True, 'STAGE0_FINAL_SCAN_FAILED')
            checks['disclosure_hygiene'] = True
        except Exception:
            scan = None
    statuses = {k: 'PASS' if passed else 'FAIL' for k,passed in checks.items()}
    return dict(GOVERNANCE, verdict_scope='OFFLINE_MECHANICAL_GATES_ONLY', registry_sha256=pin,
                gates=statuses, all_mechanical_passed=all(checks.values()),
                disclosure_hygiene=statuses['disclosure_hygiene'],
                disclosure_scan_clean=checks['disclosure_hygiene'], disclosure_scan=scan)
