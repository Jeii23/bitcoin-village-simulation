"""Shared harness for the quote tests, using the pinned profile fixture."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from threading import Lock

from paper01_quote import QuoteRunner
from tests_profile.helpers import HISTORIES, arguments, drive, fresh, steps_for, store_data

P2 = HISTORIES['P2']
STEPS = steps_for(P2)
ROWS, PAYLOADS = store_data(P2['store'])
CANARY = 'CREDENTIAL_CANARY_4EF79ACD'
SEALS = STEPS[:8]
ATTESTATIONS = {s['args']['context']: arguments(s['args'], PAYLOADS)['attestation']
                for s in STEPS if s['op'] == 'gate_restore'}
TIMES = {s['frames'][0]: tuple(s['clock']) for s in STEPS if s.get('clock') and s['frames']}
INTENTS = {r['body']['seq']: r['body'] for r in ROWS if r['body']['type'] == 'INTENT'}
OUTCOMES = {r['body']['attempt']: r['body'] for r in ROWS if r['body']['type'] == 'OUTCOME'}
RESTORES = [s for s in STEPS if s['op'] == 'gate_restore']
FIRST_D = INTENTS[50]['key']
FIRST_X = INTENTS[80]['key']
S4_D = INTENTS[799]['key']
S4_ALL = INTENTS[800]['key']
S4_D_ALIAS = ROWS[848]['body']['key']
S4_SHORT = INTENTS[852]['key']


def response(result, seq):
    return json.dumps(dict(jsonrpc='2.0', id=seq, result=result)).encode()


class Scripted:
    def __init__(self):
        self.calls = {}
        self.lock = Lock()
        self.override = None

    def send(self, context, role, route, raw, credential):
        request = json.loads(raw)
        seq = request['id']
        with self.lock:
            if seq in self.calls:
                raise AssertionError('duplicate dispatch')
            self.calls[seq] = (context, role, route, raw, credential)
        return self.override(request) if self.override else self.fixture_payload(seq)

    @staticmethod
    def fixture_payload(seq):
        return PAYLOADS[OUTCOMES[seq]['name']].encode('ascii')


class QuoteCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='quote-test-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.ledger, self.clock, _ = fresh(self.root, P2)
        self.addCleanup(self.ledger.release)
        drive(self, self.ledger, self.clock, PAYLOADS, SEALS)
        self.transport = Scripted()
        self.runner = self.make_runner()
        self.ledger.guard.clock = lambda: TIMES.get(self.ledger.seq, TIMES[1175] if self.ledger.seq > 1175 else self.clock.fixed)

    def make_runner(self, attest=None, credential=CANARY):
        return QuoteRunner(self.ledger, self.transport, credential,
                           attest or (lambda context, generation: ATTESTATIONS[context]))

    def to_seq(self, seq):
        steps = [s for s in STEPS[len(SEALS):] if s['frames'][-1] < seq]
        drive(self, self.ledger, self.clock, PAYLOADS, steps)
        self.assertEqual(self.ledger.seq, seq)


def histories_hash():
    path = Path(__file__).parent.parent / 'tests_profile' / 'fixtures' / 'histories.json'
    return hashlib.sha256(path.read_bytes()).hexdigest()
