"""Snapshot-bound offline quotes and the allowlisted R4 export adapter."""
import json
from copy import deepcopy

from paper01_bank.metrics_report import FRAME
from paper01_readiness import ReadinessRefusal, decode_bech32_p2wpkh, render_observation
from paper01_readiness.report import _VerifiedExport, _adapt, _outputs
from paper01_readiness.renderer import FEE_NOTE, hex64
from paper01_static.public import PublicExport

from . import SimRefusal, canon, checksum, digest, require

R4_MANIFEST_SHA256 = 'a569eb67d44394105ac8b85e9a33743cbad7133b81935316024d10297e2494fc'
DISPOSITIONS = frozenset(('feasible', 'unresolved', 'infeasible', 'conclusively_infeasible'))
FIELDS = frozenset(('disposition', 'inputs', 'outputs', 'fee_sats', 'modeled_vsize',
                    'proposal_hash', 'selection_key', 'construction_key'))
OUTPUT_FIELDS = frozenset(('position', 'address', 'value_sats', 'role', 'script_hex'))


def _eligible(o):
    return {(r['txid'], r['vout']): r['value_sats'] for r in o.eligible_utxos
            if r['available'] and not r['reserved'] and r['confirmations'] >= 1}


def _provenance(quote):
    return {k: quote[k] for k in ('proposal_hash', 'selection_key', 'construction_key')}


def _default_view(quote, point_refs=None):
    feasible = quote['disposition'] == 'feasible'
    view = dict(disposition=quote['disposition'], feasible=feasible,
                outputs=[{k: v for k, v in o.items() if k != 'script_hex'} for o in quote['outputs']],
                fee_sats=quote['fee_sats'], modeled_vsize=quote['modeled_vsize'],
                error_code=None if feasible else 'D_QUOTE_UNAVAILABLE')
    if point_refs is None:
        view.update(_provenance(quote), canonical_inputs=quote['inputs'])
    else:
        view.update(input_refs=[point_refs[tuple(p)] for p in quote['inputs']],
                    requested_fee_rate_sat_vb=1, fee_contract_note=FEE_NOTE)
    return view


class QuoteCache:
    """Validated normalized D and EXACT records, plus an optional archived P reference."""

    def __init__(self, observation_input, *, default, exact, snapshot_sha256=None,
                 consolidation_setting=None, obligation_ref=None, export_digest=None, p=None):
        try:
            rendered = render_observation(observation_input)
            obs, manifest = rendered['observation'], rendered['context_manifest']
            self.binding = (manifest['snapshot_sha256'], manifest['consolidation_setting'],
                            obs['obligation']['obligation_ref'])
            supplied = (snapshot_sha256, consolidation_setting, obligation_ref)
            require(all(a is None or a == b for a, b in zip(supplied, self.binding))
                    and (export_digest is None or hex64(export_digest)), 'SNAPSHOT_CORRUPT')
            self.export_digest = export_digest
            self._eligible = _eligible(observation_input)
            self._default, self._exact, self._p = deepcopy((default, exact, p))
            require(type(exact) is dict, 'SNAPSHOT_CORRUPT')
            self._validate(self._default, observation_input)
            require(canon(_default_view(self._default)) == canon(observation_input.default_proposal),
                    'SNAPSHOT_CORRUPT')
            for key, quote in self._exact.items():
                require(type(key) is tuple and key and key == tuple(sorted(set(key)))
                        and set(key) <= self._eligible.keys(), 'SNAPSHOT_CORRUPT')
                self._validate(quote, observation_input, key)
            if p is not None:
                self._validate(self._p, observation_input)
            self.certified_infeasible_liquidity = (
                self._default['disposition'] in ('unresolved', 'infeasible', 'conclusively_infeasible')
                and len(self._exact) == self.universe_size
                and all(quote['disposition'] == 'conclusively_infeasible'
                        for quote in self._exact.values()))
        except (ReadinessRefusal, TypeError, KeyError, ValueError, IndexError) as exc:
            if isinstance(exc, SimRefusal):
                raise
            raise SimRefusal('SNAPSHOT_CORRUPT') from exc

    def _validate(self, quote, o, key=None):
        require(type(quote) is dict and quote.keys() == FIELDS
                and quote['disposition'] in DISPOSITIONS and type(quote['inputs']) is list
                and type(quote['outputs']) is list
                and all(quote[k] is None or hex64(quote[k])
                        for k in ('proposal_hash', 'selection_key', 'construction_key')),
                'SNAPSHOT_CORRUPT')
        points = tuple(map(tuple, quote['inputs']))
        if quote['disposition'] != 'feasible':
            require(not points and not quote['outputs']
                    and all(quote[k] is None for k in ('fee_sats', 'modeled_vsize', 'proposal_hash')),
                    'SNAPSHOT_CORRUPT')
            return
        require(points and points == tuple(sorted(set(points))) and (key is None or points == key)
                and all(point in self._eligible for point in points) and hex64(quote['proposal_hash'])
                and type(quote['fee_sats']) is int and quote['fee_sats'] >= 0
                and type(quote['modeled_vsize']) is int and quote['modeled_vsize'] > 0,
                'SNAPSHOT_CORRUPT')
        payments = []
        for position, output in enumerate(quote['outputs']):
            require(type(output) is dict and output.keys() == OUTPUT_FIELDS
                    and type(output['position']) is int and output['position'] == position
                    and type(output['value_sats']) is int and output['value_sats'] > 0
                    and decode_bech32_p2wpkh(output['address']) == output['script_hex'],
                    'SNAPSHOT_CORRUPT')
            if output['role'] == 'payment':
                payments.append((output['address'], output['value_sats']))
            else:
                require(output['role'] == 'change' and output['address'] in o.owned_addresses,
                        'SNAPSHOT_CORRUPT')
        require(payments == [(o.recipient_address, o.amount_sats)]
                and sum(self._eligible[p] for p in points) -
                sum(v['value_sats'] for v in quote['outputs']) == quote['fee_sats'], 'SNAPSHOT_CORRUPT')

    @property
    def universe_size(self):
        return (1 << len(self._eligible)) - 1

    @property
    def default(self):
        return deepcopy(self._default)

    @property
    def default_available(self):
        return self._default['disposition'] == 'feasible'

    @property
    def exact(self):
        return deepcopy(self._exact)

    @property
    def p(self):
        return deepcopy(self._p)

    def lookup(self, points):
        return deepcopy(self._exact.get(points))

    def verify_binding(self, obs, manifest):
        actual = (obs['wallet']['snapshot_sha256'], manifest['consolidation_setting'],
                  obs['obligation']['obligation_ref'])
        require(actual == self.binding and actual[0] == manifest['snapshot_sha256'], 'SNAPSHOT_CORRUPT')
        if not obs['policy']['manual_mode']:
            require(canon(obs['default_proposal']) ==
                    canon(_default_view(self._default, manifest['outpoint_to_ref']))
                    and manifest['default_proposal_provenance'] == _provenance(self._default),
                    'SNAPSHOT_CORRUPT')


def validate_complete_cache(quote_cache):
    # Keys are validated unique nonempty subsets at load time, so equal cardinality proves coverage.
    require(len(quote_cache._exact) == quote_cache.universe_size
            and all(row['disposition'] in ('feasible', 'conclusively_infeasible')
                    for row in quote_cache._exact.values()), 'QUOTE_CACHE_INCOMPLETE')


def _normalize(p):
    feasible = p['disposition'] == 'feasible'
    outputs = [dict(row, script_hex=decode_bech32_p2wpkh(row['address']))
               for row in _outputs(p)] if feasible else []
    return dict(disposition=p['disposition'], inputs=sorted(map(tuple, p['inputs'])) if feasible else [],
                outputs=outputs, fee_sats=p['fee_sats'] if feasible else None,
                modeled_vsize=p['modeled_vsize'] if feasible else None,
                proposal_hash=p['proposal_hash'] if feasible else None,
                selection_key=p['selection_key'], construction_key=p['construction_key'])


def _verified_report(export):
    require(digest(export.manifest_raw) == R4_MANIFEST_SHA256, 'R4_MANIFEST_MISMATCH')
    report = json.loads(export.read('sanitized/report.json'))
    require(export.read('sanitized/report.framed') == FRAME + canon(report), 'R4_FRAME_MISMATCH')
    return report


def _load_cell(export, report, state_name, setting):
    require(state_name in report['states'] and setting in ('c10', 'c1'), 'R4_CELL_INVALID')
    row = report['states'][state_name]
    public = PublicExport.from_mapping(json.loads(export.read(f'public/{state_name}.json')))
    require(public.digest == row['prehistory_sha256'], 'R4_PUBLIC_DIGEST_MISMATCH')
    cat = json.loads(export.read(f'catalogues/{state_name}_{setting}.json'))
    cell = row['cells'][setting]
    require(checksum(cat) == cell['catalogue_sha256'], 'R4_CATALOGUE_DIGEST_MISMATCH')
    obs, _, _ = _adapt(state_name, row, public, setting)
    bits = [tuple(x['outpoint']) for x in cat['bit_order']]
    require(len(set(bits)) == len(bits) and set(bits) == _eligible(obs).keys(), 'SNAPSHOT_CORRUPT')
    exact = {}
    for mask, proposal in cat['exact'].items():
        value = int(mask)
        require(str(value) == mask and 0 < value < (1 << len(bits)), 'SNAPSHOT_CORRUPT')
        points = tuple(sorted(point for i, point in enumerate(bits) if value & (1 << i)))
        require(points == tuple(sorted(map(tuple, proposal['submitted_set']))), 'SNAPSHOT_CORRUPT')
        quote = _normalize(proposal)
        require(quote['disposition'] != 'feasible' or points == tuple(quote['inputs']), 'SNAPSHOT_CORRUPT')
        exact[points] = quote
    proposals = cell['proposals']
    return obs, QuoteCache(obs, default=_normalize(proposals['D']), exact=exact,
                           p=_normalize(proposals['P']) if proposals['P'] else None,
                           export_digest=digest(export.manifest_raw))


def load_r4_quote_cache(r4_dir, state_name, setting):
    """Return (base observation, normalized cache) from the pinned allowlisted export."""
    export = _VerifiedExport(r4_dir)
    try:
        return _load_cell(export, _verified_report(export), state_name, setting)
    finally:
        export.verify_unchanged()
