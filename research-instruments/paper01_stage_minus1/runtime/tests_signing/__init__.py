"""In-memory Core response tests for the offline O9 signing runner."""
import tempfile
import unittest
from pathlib import Path

from paper01_durable import Ledger
from paper01_durable.common import SIGNING_PROFILE
from paper01_runtime.inventory import QUOTE_CONTEXTS
from paper01_runtime.keys import SETTING_FIELDS
from paper01_signing import SigningRunner

from .mock_core import CoreMock, GENESIS, EXE, ENDPOINT, TIP_TIME


class SigningCase(unittest.TestCase):
    def fixture(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix='o9-signing-')))
        fixed = ((TIP_TIME + 60) * 10**9, 10**9)
        record = dict(profile=SIGNING_PROFILE, anchor=dict(wall_ns=fixed[0], mono_ns=fixed[1]),
                      tolerance_ns=0, reserve_ns=dict(read=0, funding=0, signing_call=0,
                      write=0, shutdown=10**10), expected_identity=dict(version=300300,
                      genesis_hash=GENESIS, executable_digest=EXE, endpoint=ENDPOINT, chain='regtest'),
                      code_digest='e1' * 32, fs_model='ext4')
        ledger = Ledger(str(root), record, lambda: fixed)
        self.addCleanup(ledger.release)
        credentials = {key: f'PRIVATE-CANARY[{key}]-"é"\\tail'
                       for key in ('preparation', *QUOTE_CONTEXTS, 'validation')}
        settings = {f'c{rate}': {field: (False if field.startswith('avoid_') else
                                        rate if field in ('consolidation', 'long_term') else 1)
                                 for field in SETTING_FIELDS} for rate in (10, 1)}
        settings['preparation'] = {'networkactive': False, 'txindex': True}
        mock = CoreMock(credentials, settings)
        runner = SigningRunner(ledger, mock, credentials, settings, mock.attest,
                               mock.prepare_quote, mock.prepare_clone)
        return ledger, root, mock, runner
