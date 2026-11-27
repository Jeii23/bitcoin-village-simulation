"""Closed errors and controller data for the offline O9 quote interface."""
from paper01_durable.common import decode, RECORD_TAG, snapshot
from paper01_durable.derive import canon


class QuoteRefusal(ValueError):
    def __init__(self, code):
        self.code = code if code in ('CONFIG', 'STATE', 'TRANSPORT', 'ALIAS',
                                     'DISCLOSURE', 'STOPPED', 'INTERNAL') else 'INTERNAL'
        super().__init__(self.code)


class TransportError(Exception):
    def __init__(self, kind):
        self.kind = kind if kind in ('timeout', 'connection', 'size_limit', 'other') else 'other'
        super().__init__(self.kind)


VIEW_TAG = 'paper01_o9_view_v1'
BASE = frozenset(('key', 'disposition', 'ref', 'state', 'reason', 'alias_of',
                  'aliased_state', 'mechanical_accepted'))
FUNDED = ('fee_sats', 'modeled_vsize', 'excess_over_modeled_sats', 'excess_cause',
          'change_sats', 'change_destination')
PROPOSAL = frozenset(FUNDED + ('normalized_psbt_sha256', 'selected_set'))


def controller_view(ledger, key, disposition, aliased, accepted):
    view = {field: disposition[field] for field in ('disposition', 'ref', 'state', 'reason', 'alias_of')}
    view.update(tag=VIEW_TAG, key=key, aliased_state=aliased, mechanical_accepted=accepted)
    if disposition['state'] == 'PROPOSAL':
        funded = decode(RECORD_TAG, ledger.record_of(key))['funded']
        view.update({field: funded[field] for field in FUNDED})
        view.update(normalized_psbt_sha256=disposition['output_hash'],
                    selected_set=disposition['selected_set'] if key['mode'] == 'automatic' else None)
    return view


def checked_view(view, key, credentials):
    """Validate the published boundary, including escaped credential values."""
    if type(view) is not dict or view.get('key') != key:
        raise QuoteRefusal('DISCLOSURE')
    fields = BASE | {'tag'}
    if view.get('state') == 'PROPOSAL':
        fields |= PROPOSAL
    if set(view) != fields or view.get('tag') != VIEW_TAG:
        raise QuoteRefusal('DISCLOSURE')
    try:
        raw = canon(view)
    except (ValueError, TypeError):
        raise QuoteRefusal('DISCLOSURE') from None
    if any(canon(ref)[1:-1] in raw for ref in credentials):
        raise QuoteRefusal('DISCLOSURE')
    return snapshot(view)
