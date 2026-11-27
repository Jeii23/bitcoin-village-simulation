"""Sign only the three preregistered proposals in disposable clones."""
from paper01_durable.derive import READY_METHODS
from paper01_durable.ledger import template_dict
from paper01_durable.seals import SLOTS, SLOT_REFS
from paper01_runtime.catalogue import templates
from paper01_runtime.records import Registry

from .adapter import SigningAdapter, require_ok, sign
from .boundary import SigningRefusal, checked_credentials, identity_gate


def source_template(ref):
    return next(t for t in templates() if
                (t.context, t.intent, t.mode, t.submitted_set) ==
                (ref['context'], ref['intent'], ref['mode'], tuple(ref['set']) if 'set' in ref else None))


class ValidationRunner:
    def __init__(self, ledger, transport, credentials, attest, prepare_clone=None):
        self.ledger = ledger
        self.transport = transport
        self.credentials = checked_credentials(credentials)
        if (not callable(attest) or not callable(getattr(transport, 'send', None))
                or (prepare_clone is not None and not callable(prepare_clone))):
            raise SigningRefusal('CONFIG')
        self.attest = attest
        self.prepare_clone = prepare_clone
        self._adapters = []

    def telemetry(self):
        return [row for adapter in self._adapters for row in adapter.telemetry()]

    def recheck(self, slot):
        if slot not in SLOTS[1:]:
            raise SigningRefusal('CONFIG')
        return identity_gate(self.ledger.recheck, self.attest, slot, 8 + SLOTS.index(slot))

    def _run_slot(self, index, slot, ref, handoff):
        ledger = self.ledger
        source = ledger.registry_of(ref['context'])
        registry = dict(source['registry'], context='validation')
        ledger.seal('validation_registry', slot, dict(registry=registry, tip_time=source['tip_time']))
        if self.prepare_clone is not None:
            try:
                self.prepare_clone(slot)
            except Exception:
                raise SigningRefusal('CONFIG') from None
        identity_gate(ledger.gate_restore, self.attest, slot, 8 + index)
        adapter = SigningAdapter(ledger, self.transport, self.credentials, Registry(registry), slot)
        self._adapters.append(adapter)
        wallet = handoff['wallet']
        seq, _ = adapter.request('mutation', 'loadwallet', wallet, filename=wallet)
        require_ok(ledger, seq)
        specs = [(method, {'height': 0} if method == 'getblockhash' else {})
                 for method in (*READY_METHODS, 'listlockunspent')]
        specs.extend(('gettxout', dict(txid=coin['txid'], n=coin['vout']))
                     for coin in handoff['prevouts'])
        reads = [adapter.request('read', method, wallet, **slots)[0] for method, slots in specs]
        ledger.gate_ready(slot, reads, None)
        sign(ledger, adapter, slot, handoff['normalized_psbt_sha256'], wallet)
        if ledger.live_snapshot()['state'] == 'OPEN':
            seq, _ = adapter.request('mutation', 'unloadwallet', wallet, wallet_name=wallet)
            require_ok(ledger, seq)
            ledger.gate_done(slot, None)

    def run(self):
        ledger = self.ledger
        for index, slot in enumerate(SLOTS[1:], 1):
            if ledger.live_snapshot()['state'] != 'OPEN':
                break
            ref = SLOT_REFS[index]
            handoff = ledger.signing_handoff(slot)
            if handoff is None:
                disposition = ledger.disposition_of(template_dict(source_template(ref)))
                failed = disposition is not None and disposition['state'] != 'PROPOSAL'
                ledger.record_terminal(slot, 'INCOMPLETE', 'proposal_failed' if failed else 'proposal_missing')
                continue
            self._run_slot(index, slot, ref, handoff)
