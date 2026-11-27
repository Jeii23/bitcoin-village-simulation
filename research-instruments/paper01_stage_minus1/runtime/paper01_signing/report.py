"""Run the offline lifecycle and publish its combined sanitized evidence."""
from paper01_durable import Refused
from paper01_durable.common import enc
from paper01_durable.seals import SLOTS
from paper01_quote import QuoteRunner, QuoteRefusal
from paper01_runtime.inventory import QUOTE_CONTEXTS

from .boundary import (SigningRefusal, attestation_bytes, check_report,
                       checked_credentials)
from .preparation import PREP, PreparationRunner
from .validation import ValidationRunner

TAG = 'paper01_o9_signing_v1'
INSPECTIONS = frozenset(('getaddressinfo', 'getblockhash', 'getblock', 'gettxout', 'getrawtransaction'))


class SigningRunner:
    """Offline lifecycle coordinator.

    The attestation callback receives a gate key and generation. Clone callbacks
    run before restore, and the caller owns release and subsequent recovery.
    """
    def __init__(self, ledger, transport, credentials, settings, attest,
                 prepare_quote=None, prepare_clone=None,
                 evidence_kind='mock_offline_signing_e2e'):
        self.ledger = ledger
        self.credentials = checked_credentials(credentials)
        if (not callable(getattr(transport, 'send', None)) or not callable(attest)
                or type(evidence_kind) is not str or not evidence_kind
                or any(callback is not None and not callable(callback)
                       for callback in (prepare_quote, prepare_clone))):
            raise SigningRefusal('CONFIG')
        self.transport = transport
        self.attest = attest
        self.prepare_quote = prepare_quote
        self.evidence_kind = evidence_kind
        self.preparation = PreparationRunner(ledger, transport, self.credentials, settings, attest)
        self.validation = ValidationRunner(ledger, transport, self.credentials, attest, prepare_clone)

    def _quote_attest(self, context, generation):
        if self.prepare_quote is not None:
            self.prepare_quote(context)
        return attestation_bytes(self.attest, context, generation)

    def _accounted(self, blockers):
        verified = []
        ready = self.preparation.prep_ready_seq
        for seq in self.preparation.accounted_preparation_reads:
            record = self.ledger.attempt_of(seq) or {}
            attempt = record.get('body', {})
            outcome = self.ledger.outcome_of(seq) or {}
            if (type(seq) is int and ready is not None and seq > ready
                    and record.get('type') == 'INTENT'
                    and attempt.get('context') == PREP and attempt.get('kind') == 'read'
                    and attempt.get('method') in INSPECTIONS and outcome.get('state') == 'OK'):
                verified.append(seq)
            else:
                blockers.add('internal')
        if verified != sorted(set(verified)):
            blockers.add('internal')
        return verified

    def _report(self, snap, quote, run_blockers, persisted):
        ledger = self.ledger
        blockers = set(run_blockers)
        done_gates = {name for name, _, status in snap['gates'] if status == 'DONE'}
        accounted = self._accounted(blockers)
        unexpected = sorted(set(snap['unreferenced_reads']) - set(accounted))
        telemetry = self.preparation.adapter.telemetry() + self.validation.telemetry()
        coverage = None
        if quote is None:
            blockers.update(('quote_phase_not_run', 'undisposed_identities'))
        else:
            quote_blockers = set(quote['scientific_acceptance']['blockers'])
            quote_blockers.discard('signing_checks_not_implemented')
            if set(quote['unreferenced_reads']) <= set(accounted):
                quote_blockers.discard('unreferenced_reads')
            blockers.update(quote_blockers)
            if not set(QUOTE_CONTEXTS) <= done_gates:
                blockers.add('quote_gate_not_done')
            predictions = {}
            for identity in quote['identities']:
                status = identity['prediction_status']
                predictions[status] = predictions.get(status, 0) + 1
            coverage = dict(dispositions=sum(i['status'] == 'disposed' for i in quote['identities']),
                            mechanical_accepts=len(quote['mechanical_accepts']),
                            predictions=predictions, persisted=quote['persisted'])
            telemetry.extend([seq, context, 'QUOTE', method, status, kind, sampled]
                             for seq, context, method, status, kind, sampled in quote['telemetry']['attempts'])
        telemetry.sort(key=lambda row: row[0])

        summary = ledger.signing_summary()
        counter = summary['signing_counter']
        slots = []
        for slot in SLOTS:
            state = summary['slots'][slot]
            derived = state['derived']
            detail = next((c['check_detail'] for c in state['calls']
                           if c['check_detail'] is not None), (derived or {}).get('check_detail'))
            slots.append(dict(slot=slot, status=state['status'], attempt=state['attempt'],
                              check_detail=detail, derived=derived))

        after_stop = snap['after_stop_dispatch']
        if after_stop != 'unknown':
            sampled_after_stop = {seq for seq, _, _, _, status, _, sampled in telemetry
                                  if status != 'not_sent' and sampled is True}
            after_stop = sorted(set(after_stop) | sampled_after_stop)
        stop = snap['stop']
        stop_note = None
        if stop and stop[0] == 'PREPARATION_FAILURE':
            for seq, _, role, method, _, _, _ in telemetry:
                if role == 'VALID' and method in ('loadwallet', 'unloadwallet'):
                    if (ledger.outcome_of(seq) or {}).get('seq') == stop[2]:
                        stop_note = 'PREPARATION_FAILURE records a validation wallet mutation failure.'
                        break
        conditions = {
            'preparation_not_done': PREP not in done_gates,
            'signing_slot_incomplete': any(row['status'] != 'SIGNED' for row in slots),
            'signing_check_failed': any(row['status'] == 'SIGNING_FAILED' or row['check_detail'] is not None
                                        for row in slots),
            'signing_counter_mismatch': counter != 4,
            'validation_gate_not_done': not set(SLOTS[1:]) <= done_gates,
            'store_stopped': snap['state'] == 'STOPPED' or stop or snap['owed_stop'],
            'unreferenced_reads': unexpected,
            'after_stop_dispatch': after_stop,
            'report_not_persisted': not persisted,
        }
        blockers.update(name for name, blocked in conditions.items() if blocked)
        return dict(tag=TAG, evidence_kind=self.evidence_kind, persisted=persisted,
                    store_state=snap['state'], stop=stop, stop_note=stop_note, gates=snap['gates'],
                    quote_coverage=coverage, signing_counter=counter, slots=slots,
                    ledger_unreferenced_reads=snap['unreferenced_reads'],
                    accounted_preparation_reads=accounted, unexpected_unreferenced_reads=unexpected,
                    after_stop_dispatch=after_stop, telemetry=telemetry,
                    scientific_acceptance=dict(accepted=not blockers, blockers=sorted(blockers)))

    def _record_failure(self, error, blockers):
        code = error.code
        if code in ('CONFIG', 'ATTESTATION_FORM', 'IDENTITY_MISMATCH', 'SEAL_MISSING',
                    'MISSING_ASSUMPTION') or self.ledger.live_snapshot()['stop_reason'] == 'IDENTITY_MISMATCH':
            blockers.add('config_or_attestation')
        elif code == 'DISCLOSURE':
            blockers.add('disclosure')
        elif code == 'INTERNAL':
            blockers.add('internal')

    def _checked_report(self, snap, quote, blockers, persisted):
        report = self._report(snap, quote, blockers, persisted)
        raw = enc(TAG, report)
        try:
            check_report(raw, self.credentials.values())
        except SigningRefusal:
            blockers.add('disclosure')
            report['persisted'] = False
            raise
        return report, raw

    def run_all(self, close=True):
        """Persist the report and close an accepted run. The caller releases the ledger."""
        ledger = self.ledger
        quote = None
        blockers = set()
        try:
            prepared = self.preparation.run()
            for context in QUOTE_CONTEXTS:
                ledger.seal('context_registry', context, prepared['context_registries'][context])
            runner = QuoteRunner(ledger, self.transport,
                                 {c: self.credentials[c] for c in QUOTE_CONTEXTS}, self._quote_attest)
            quote = runner.run_all(close=False)
            if ledger.live_snapshot()['state'] == 'OPEN':
                self.validation.run()
        except (SigningRefusal, QuoteRefusal, Refused) as error:
            self._record_failure(error, blockers)

        snap = ledger.live_snapshot()
        report, raw = self._checked_report(snap, quote, blockers, persisted=True)
        try:
            ledger.write_sanitized(raw)
        except Refused:
            return self._checked_report(ledger.live_snapshot(), quote, blockers, persisted=False)[0]
        if close and report['scientific_acceptance']['accepted'] and snap['state'] == 'OPEN':
            try:
                ledger.close()
            except Refused:
                blockers.add('close_failed')
                return self._checked_report(ledger.live_snapshot(), quote, blockers, persisted=False)[0]
        return report
