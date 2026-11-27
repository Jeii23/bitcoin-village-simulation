"""Static predictions and coverage verdicts outside the controller boundary."""
from paper01_durable.common import decode, digest, snapshot, RECORD_TAG
from paper01_durable.derive import canon

from .boundary import QuoteRefusal, checked_view, controller_view
from .funding import context_of


COVERAGE_TAG = 'paper01_o9_coverage_v1'
P_FROZEN = (
    'P-FROZEN assumes selection-relevant Core state stays unchanged during observation reads '
    'and concurrent funding. Mock responses cannot establish this premise. Reopen it before '
    'making real-Core claims and verify isolation and selection-relevant state on the real system.'
)
S4_NOTE = ('The S4 concurrent pair shares a post-funding observation. '
           'A side effect cannot be attributed to either member individually.')
PREDICTIONS = {
    ('S1', 'c1'): (110, None, ['u1']),
    ('S1', 'c10'): (350, None, ['u2', 'u3', 'u4']),
    'S2': (150, None, None),
    'I3-below': (1120, None, None),
    'I3-at': (141, 980, None),
    'I3-above': (141, 981, None),
    'X_all': (1157, 5830, None),
}


def prediction(ledger, key, disposition, view):
    submitted = key['submitted_set']
    state = disposition['state'] if disposition is not None else None
    if key['state'] == 'S4':
        if submitted is None or submitted == 'X_D':
            return 'not_predicted'
        if len(submitted) == 1:
            if disposition is not None and disposition['disposition'] == 'outcome':
                attempt = decode(RECORD_TAG, ledger.record_of(key))['attempt']
                if ledger.raw_error_of(attempt) is not None:
                    return 'match'
            return 'mismatch' if state in ('PROPOSAL', 'INVALID') else 'inconclusive'
        expected = PREDICTIONS['X_all']
    else:
        index = {'S1': (key['state'], key['setting']), 'S2': 'S2', 'S3': key['intent']}
        expected = PREDICTIONS[index[key['state']]]
    if state == 'INVALID':
        return 'mismatch'
    if state != 'PROPOSAL' or view is None:
        return 'inconclusive'
    fee, change, selected = expected
    match = (view['fee_sats'], view['change_sats']) == (fee, change)
    if selected is not None:
        if key['mode'] == 'automatic':
            match = match and view['selected_set'] == selected
        else:
            match = match and disposition['bound_set'] == selected
    return 'match' if match else 'mismatch'


def verdict(snap, identities, dispositions, blockers, persisted):
    blockers = set(blockers) | {'signing_checks_not_implemented'}
    if snap['state'] == 'STOPPED' or snap['stop'] is not None or snap['owed_stop'] is not None:
        blockers.add('store_stopped')
    if any(d is None for d in dispositions):
        blockers.add('undisposed_identities')
    comparisons = snap['comparisons']
    parity_refs = {row[0] for row in comparisons if row[2] == 'parity'}
    if any(row[2] != 'parity' for row in comparisons) or any(
        d and d['state'] == 'PROPOSAL' and i['key']['mode'] == 'automatic'
        and d['ref'] not in parity_refs for i, d in zip(identities, dispositions)
    ):
        blockers.add('comparison_not_parity')
    if any(row[4] is None for row in snap['fundings']):
        blockers.add('post_observation_unavailable')
    for item, d in zip(identities, dispositions):
        status = item['prediction_status']
        if status in ('mismatch', 'inconclusive'):
            blockers.add('prediction_' + status)
        if d and d['state'] not in ('PROPOSAL', 'ALIASED') and status != 'match':
            blockers.add('unexpected_non_proposal')
    if snap['unreferenced_reads']:
        blockers.add('unreferenced_reads')
    if not persisted:
        blockers.add('report_not_persisted')
    return dict(accepted=not blockers, blockers=sorted(blockers))


class Publishing:
    def _publish(self, key, disposition=None):
        if disposition is None:
            disposition = self._ledger.disposition_of(key)
        if disposition is None:
            raise QuoteRefusal('STATE')
        snap = self._ledger.live_snapshot()
        alias_state = None
        if disposition['state'] == 'ALIASED':
            material = dict(key, submitted_set=disposition['bound_set'])
            target = self._ledger.disposition_of(material)
            if target is None or target['ref'] != disposition['alias_of']:
                raise QuoteRefusal('INTERNAL')
            alias_state = target['state']
        accepted = any(row[1] == disposition['triple'] for row in snap['accepts'])
        try:
            view = checked_view(controller_view(self._ledger, key, disposition, alias_state, accepted),
                                key, self._credentials.values())
        except QuoteRefusal as error:
            if error.code == 'DISCLOSURE':
                with self._flight_lock:
                    self._disclosure = True
                    self._blockers.add('disclosure')
            raise
        with self._flight_lock:
            trace = self._trace[canon(key)]
            if trace['view_sha256'] is None:
                trace['view_sha256'] = digest(canon(view))
        return view

    def retrieve(self, template):
        key = self._key(template)
        try:
            disposition = self._ledger.disposition_of(key)
            view = self._publish(key, disposition)
            with self._flight_lock:
                self._trace[canon(key)]['retrievals'] += 1
            return view
        except Exception as error:
            raise QuoteRefusal(self._code(error)) from None

    def _coverage(self, snap, persisted):
        telemetry = self._adapter.telemetry()
        sent = {row[0] for row in telemetry if row[3] != 'not_sent'}
        counts = {}
        for row in telemetry:
            counts[row[3]] = counts.get(row[3], 0) + 1
        dispatched = {canon(key) for seq, key, *_ in snap['fundings'] if seq in sent}
        identities, dispositions = [], []
        for token, key in self._keys.items():
            d = self._ledger.disposition_of(key)
            view = None
            if d is not None:
                try:
                    view = self._publish(key, d)
                except QuoteRefusal as error:
                    if error.code != 'DISCLOSURE':
                        raise
            trace = snapshot(self._trace[token])
            trace['dispatches'] = int(token in dispatched)
            identities.append(dict(key=key, status='disposed' if d is not None else 'undisposed',
                                   view=view, prediction_status=prediction(self._ledger, key, d, view),
                                   trace=trace))
            dispositions.append(d)
        report = {k: snap[k] for k in ('comparisons', 'stop', 'stop_unwritten',
                                       'owed_stop', 'after_stop_dispatch', 'unreferenced_reads')}
        report.update(tag=COVERAGE_TAG, persisted=persisted, premise_p_frozen=P_FROZEN,
            not_observed=['keypool_index', 'descriptor_index', 'registry_only_reservations'],
            contexts=snap['gates'], identities=identities, mechanical_accepts=[r[0] for r in snap['accepts']],
            scientific_acceptance=verdict(snap, identities, dispositions, self._blockers, persisted),
            s4_shared_observation_note=S4_NOTE, telemetry=dict(counts=counts, attempts=telemetry))
        return snapshot(report)
