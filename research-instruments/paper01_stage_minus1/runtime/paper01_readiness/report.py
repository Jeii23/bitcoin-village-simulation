"""Read-only audit of the closed R4 development export."""
import sys
import json
from pathlib import Path

from paper01_bank.metrics_report import FRAME
from paper01_bank.solver_p import Coin, make_p_inputs
from paper01_durable.common import digest
from paper01_durable.derive import canon
from paper01_static.public import PublicExport

from . import GOVERNANCE
from .audits import (audit_d2_parity, audit_d3_ordering, audit_tag_mirroring,
                     check_zero_non_actor_bridging)
from .manual_calc import calculate_manual_tx
from .packets import audit_d4_factorial_neutrality, audit_d4_manual_neutrality
from .renderer import ObservationInput, decode_bech32_p2wpkh, render_observation, require

R4_DIR = Path('/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank')
STATES = tuple(f'DEV-{i:02d}' for i in range(1, 11))
SETTINGS = ('c10', 'c1')
R4_FILES = frozenset(
    ['sanitized/report.json', 'sanitized/report.framed']
    + [f'public/{state}.json' for state in STATES]
    + [f'catalogues/{state}_{setting}.json' for state in STATES for setting in SETTINGS])


def _snapshot(directory):
    snapshot = {}
    for path in (directory, *directory.rglob('*')):
        stat = path.lstat()
        snapshot[str(path.relative_to(directory))] = (stat.st_mode, stat.st_size, stat.st_mtime_ns)
    return snapshot


class _VerifiedExport:
    def __init__(self, directory):
        self.root = Path(directory).resolve(strict=True)
        self.before = _snapshot(self.root)
        path = self.root / 'manifest.json'
        require(path.is_file() and not path.is_symlink(), 'R4_PATH_INVALID')
        self.manifest_raw = path.read_bytes()
        self.files = json.loads(self.manifest_raw)['files']
        self.verified = {}

    def read(self, relative):
        require(relative in R4_FILES and relative in self.files, 'R4_PATH_NOT_ALLOWED')
        path = self.root / relative
        require(path.is_file() and path.resolve() == path, 'R4_PATH_INVALID')
        content = path.read_bytes()
        identity = dict(bytes=len(content), sha256=digest(content))
        require(self.files[relative] == identity, 'R4_MANIFEST_MISMATCH')
        self.verified[relative] = identity
        return content

    def verify_unchanged(self):
        current = _snapshot(self.root)
        manifest_after = (self.root / 'manifest.json').read_bytes()
        require(self.before == current and self.manifest_raw == manifest_after, 'R4_EXPORT_CHANGED')
        return dict(manifest_sha256_before=digest(self.manifest_raw),
                    manifest_sha256_after=digest(manifest_after), mtimes_unchanged=True,
                    snapshot_entries=len(current), files_verified=len(self.verified))


def _spent_records(public, prevouts, owned, own_changes):
    records = []
    indexes = {tuple(sorted(spent)): [] for spent, _ in own_changes}
    for tx in public.transactions:
        points = sorted((i.transaction, i.vout) for i in tx.inputs)
        spent = sorted({prevouts[op].address for op in points})
        if not owned.intersection(spent):
            continue
        require(owned.issuperset(spent), 'R4_MIXED_OWNER_SPEND')
        record = dict(txid=tx.id, height=tx.height, position=tx.position,
                      input_outpoints=points, spent_addresses=spent,
                      own_change_address=None, own_change_vout=None)
        records.append(record)
        if tuple(spent) in indexes:
            indexes[tuple(spent)].extend((record, out) for out in tx.outputs)
    for spent, address in own_changes:
        matches = [(r, o) for r, o in indexes[tuple(sorted(spent))] if o.address == address]
        require(len(matches) == 1, 'R4_OWN_CHANGE_AMBIGUOUS')
        record, output = matches[0]
        require(record['own_change_vout'] is None, 'R4_OWN_CHANGE_AMBIGUOUS')
        record.update(own_change_address=address, own_change_vout=output.vout)
    return records


def _outputs(proposal):
    recipient = proposal['sanitized_request']['recipient_address']
    change = proposal['registered_change_address']
    addresses = {'recipient': recipient, 'change': change}
    outputs = []
    for i, out in enumerate(proposal['outputs']):
        role = out['role']
        require(role in addresses, 'R4_OUTPUT_UNRESOLVED')
        address = addresses[role]
        require(decode_bech32_p2wpkh(address) == out['script_hex'], 'R4_OUTPUT_UNRESOLVED')
        outputs.append(dict(position=i, address=address, value_sats=out['value_sats'],
                            role='payment' if role == 'recipient' else 'change'))
    return outputs


def _default(p):
    ok = p['disposition'] == 'feasible'
    return dict(
        disposition=p['disposition'], feasible=ok,
        canonical_inputs=sorted(map(tuple, p['inputs'])) if ok else [],
        outputs=_outputs(p) if ok else [], fee_sats=p['fee_sats'] if ok else None,
        modeled_vsize=p['modeled_vsize'] if ok else None,
        error_code=None if ok else 'D_QUOTE_UNAVAILABLE',
        proposal_hash=p['proposal_hash'] if ok else None,
        selection_key=p['selection_key'], construction_key=p['construction_key'])


def _adapt(state_name, row, public, setting):
    mat = row['materialized_manifest']
    labels = {k: v['address'] for k, v in mat['issued'].items() if v['owner'] == 'S1'}
    owned = set(labels.values())
    prevouts = {(tx.id, o.vout): o for tx in public.transactions for o in tx.outputs}
    seen_addrs = {o.address for o in prevouts.values()}
    utxos, coins = [], []
    for item in mat['eligible_utxos']:
        op = item['txid'], item['vout']
        require(op in prevouts, 'R4_PREVOUT_UNRESOLVED')
        prev = prevouts[op]
        require(item['owner'] == 'S1' and item['script_hex'] == prev.script_id
                and item['value_sats'] == prev.value_sats, 'R4_PREVOUT_UNRESOLVED')
        avail = (item['safe'] and item['spendable'] and item['solvable']
                 and item['gettxout_present'] and not item['locked'])
        utxos.append(dict(txid=op[0], vout=op[1], address=prev.address, value_sats=prev.value_sats,
                          confirmations=item['confirmations'], available=avail, reserved=item['reserved']))
        if avail and not item['reserved']:
            coins.append(Coin(op, prev.address, prev.value_sats))
    local = row['local_information']
    rcpt_rows = [(tuple(r['outpoint']), r['source_tag']) for r in local['receipts']]
    rcpts = dict(rcpt_rows)
    require(len(rcpt_rows) == len(rcpts), 'R4_DUPLICATE_RECEIPT')
    changes = local['own_change_records']
    prop = row['cells'][setting]['proposals']['D']
    req = prop['sanitized_request']
    slot = row['tip']['height']
    policy = dict(requested_fee_rate_sat_vb=1, manual_exact_fee_sat_vb=None, script_type='P2WPKH',
                  confirmed_only=True, input_override_allowed=False, manual_mode=False, max_attempts=1,
                  remaining_attempts=1, remaining_token_budget=65536, consolidation_setting=setting)
    obs = ObservationInput(
        state_id=state_name, scenario_id=state_name, actor_id='S1', obligation_id='payment',
        recipient_address=req['recipient_address'], amount_sats=req['amount_sats'],
        decision_slot=slot, deadline_slot=slot, public_history=public.to_mapping()['transactions'],
        baseline_after_tx=row['baseline_after_tx'], owned_addresses=tuple(sorted(owned)),
        fresh_owned_destinations=tuple(sorted(owned - seen_addrs)), eligible_utxos=utxos,
        local_receipt_records=rcpts, local_spend_records=_spent_records(public, prevouts, owned, changes),
        prior_actions=[], default_proposal=_default(prop), policy=policy,
        presentation=dict(mode='canonical', variant='canonical'))
    elig_pts = {c.outpoint for c in coins}
    p_inputs = make_p_inputs(public, row['baseline_after_tx'], coins,
                             [r for r in rcpt_rows if r[0] in elig_pts], changes)
    archived = tuple(sorted(tuple(sorted(labels[x] for x in g)) for g in row['p_augmented_components']))
    return obs, p_inputs, archived


def _quote_sizes(rendered, proposals):
    view, refs, checks = rendered['observation'], rendered['context_manifest']['outpoint_to_ref'], {}
    for arm in ('D', 'P'):
        p = proposals[arm]
        if p is None or p['disposition'] != 'feasible':
            continue
        outs = [{k: u[k] for k in ('address', 'value_sats')} for u in _outputs(p)]
        inps = [refs[tuple(op)] for op in p['inputs']]
        sz = calculate_manual_tx(view['utxos'], inps, outs)['modeled_vsize_nominal']
        checks[arm] = dict(nominal_vsize=sz, archived_vsize=p['modeled_vsize'], matches=sz == p['modeled_vsize'])
    return checks


def audit_r4_export(r4_dir=R4_DIR):
    export = _VerifiedExport(r4_dir)
    try:
        report = json.loads(export.read('sanitized/report.json'))
        require(export.read('sanitized/report.framed') == FRAME + canon(report), 'R4_FRAME_MISMATCH')
        require(set(report['states']) == set(STATES), 'R4_STATE_COVERAGE')
        cells, mirroring = {}, {}
        for state in STATES:
            row = report['states'][state]
            public = PublicExport.from_mapping(json.loads(export.read(f'public/{state}.json')))
            require(public.digest == row['prehistory_sha256'], 'R4_PUBLIC_DIGEST_MISMATCH')
            for setting in SETTINGS:
                cell = row['cells'][setting]
                cat = json.loads(export.read(f'catalogues/{state}_{setting}.json'))
                require(digest(canon(cat)) == cell['catalogue_sha256'], 'R4_CATALOGUE_DIGEST_MISMATCH')
                obs, expected, arch_part = _adapt(state, row, public, setting)
                rendered = render_observation(obs)
                raw = rendered['rendered_bytes']
                parity = audit_d2_parity(raw, expected, cat)
                bridging = check_zero_non_actor_bridging(raw, obs.owned_addresses)
                arch_ok = arch_part == bridging['actor_restricted_p_partition']
                parity['checks']['actor_partition_matches_archive'] = arch_ok
                parity['passed'] &= arch_ok
                tags = audit_tag_mirroring(raw)
                require(mirroring.setdefault(state, tags) == tags, 'R4_SETTING_CHANGED_TAG_MIRROR')
                default = rendered['observation']['default_proposal']
                cells[state, setting] = dict(
                    state=state, setting=setting, d2_parity=parity, d2_bridging=bridging,
                    d3=audit_d3_ordering(obs), d4_factorial=audit_d4_factorial_neutrality(obs),
                    d4_manual=audit_d4_manual_neutrality(obs), d5=_quote_sizes(rendered, cell['proposals']),
                    default_disposition=default['disposition'], default_error_code=default['error_code'],
                    p_feasibility_status=cell['certificates']['feasibility_status'])
        require(export.verified.keys() == R4_FILES, 'R4_VERIFICATION_COVERAGE')
    finally:
        integrity = export.verify_unchanged()

    rows = list(cells.values())
    quotes = [q for c in rows for q in c['d5'].values()]
    totals = dict(
        cells=len(rows), distinct_p_inputs=len({c['d2_parity']['p_inputs_sha256'] for c in rows}),
        d5_quotes=len(quotes), d5_nominal_vsize_matches=sum(q['matches'] for q in quotes),
        known_tag_only_mirrors=sum(r['known_tag_only_mirrors'] is True for r in mirroring.values()),
        known_tag_no_discordance=sum(r['known_tag_only_mirrors'] is not False for r in mirroring.values()),
        l2_singleton_mirrors=sum(r['l2_singleton_mirrors'] for r in mirroring.values()))
    for name in ('d2_parity', 'd3', 'd4_factorial', 'd4_manual'):
        totals['d3_ordering' if name == 'd3' else name] = sum(c[name]['passed'] for c in rows)
    totals['d2_zero_bridging'] = sum(c['d2_bridging']['zero_non_actor_bridging'] for c in rows)
    unresolved = all(
        c['default_disposition'] == 'unresolved' and c['default_error_code'] == 'D_QUOTE_UNAVAILABLE'
        and c['p_feasibility_status'] == 'no_feasible_subset' for c in rows if c['state'] == 'DEV-10')
    known_disc = [s for s, t in mirroring.items() if t['known_tag_only_mirrors'] is False]
    l2_disc = [s for s, t in mirroring.items() if not t['l2_singleton_mirrors']]
    checks = dict(
        render_then_recompute_parity=totals['d2_parity'] == len(rows),
        zero_non_actor_bridging=totals['d2_zero_bridging'] == len(rows),
        tag_discordance_observed=known_disc == ['DEV-09'] and l2_disc == ['DEV-04', 'DEV-09'],
        stage0_holdout_evaluated=False, stage0_tag_discordant_holdout_verified=False)
    passed = (all(totals[k] == 20 for k in ('d2_parity', 'd2_zero_bridging', 'd3_ordering',
              'd4_factorial', 'd4_manual')) and len(quotes) == 36
              and all(q['matches'] for q in quotes) and checks['tag_discordance_observed'] and unresolved)
    return dict(GOVERNANCE, passed=passed, frame_verified=True, integrity=integrity, cells=rows,
                totals=totals, mirroring=mirroring, d2_checks=checks, dev10_unresolved_preserved=unresolved)


def main():
    args = sys.argv[1:]
    require(len(args) <= 1, 'R4_EXPECTED_ONE_PATH')
    audit = audit_r4_export(*args)
    print(canon(audit).decode('ascii'))
    return int(not audit['passed'])


if __name__ == '__main__':
    raise SystemExit(main())
