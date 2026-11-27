import ast
import base64
from pathlib import Path
from unittest.mock import patch

from paper01_durable import Refused
from paper01_durable.derive import canon
from paper01_durable.common import digest, enc
from paper01_durable.seals import SLOTS
from paper01_quote import QuoteRunner
from paper01_runtime.records import Registry
from paper01_signing import SigningRefusal, SigningRunner
from paper01_signing.adapter import SigningAdapter
from paper01_signing.boundary import check_report
from paper01_signing.report import TAG

from . import SigningCase


class NegativeAndBlindness(SigningCase):
    def refusal(self, code, call, *args, **kwargs):
        with self.assertRaises(SigningRefusal) as caught:
            call(*args, **kwargs)
        self.assertEqual(caught.exception.code, code)

    def _no_later_validation(self, mock):
        self.assertEqual(list(mock.validations), [SLOTS[1]])
        self.assertNotIn('unloadwallet', [m for _, role, _, m, _ in mock.calls.values() if role == 'VALID'])

    def test_missing_preregistered_accept(self):
        ledger, _, mock, runner = self.fixture()
        real_accept = QuoteRunner.accept

        def skip_accept(quoter, key):
            if (key['state'], key['setting'], key['intent']) != ('S1', 'c1', 'I1'):
                return real_accept(quoter, key)
            return None

        with patch.object(QuoteRunner, 'accept', skip_accept):
            report = runner.run_all()
        row = ledger.slot_state(SLOTS[1])
        self.assertEqual((row['status'], row['terminal']['reason']), ('INCOMPLETE', 'proposal_missing'))
        self.assertNotIn(SLOTS[1], mock.validations)
        self.assertEqual([s['status'] for s in report['slots']], ['SIGNED', 'INCOMPLETE', 'SIGNED', 'SIGNED'])
        self.assertEqual(report['signing_counter'], 3)
        self.assertIn('signing_slot_incomplete', report['scientific_acceptance']['blockers'])

    def test_policy_denial_retains_measurements_and_stops(self):
        _, _, mock, runner = self.fixture()

        def deny(context, method, result):
            if (context, method) == ('validation', 'testmempoolaccept'):
                result[0]['allowed'] = False
            return result

        mock.sabotage = deny
        report = runner.run_all()
        self.assertEqual(report['stop'][:2], ['SIGNING_CHECK_FAILURE', 'not_allowed'])
        self.assertIn('signing_check_failed', report['scientific_acceptance']['blockers'])
        slot = report['slots'][1]
        self.assertEqual(slot['check_detail'], 'not_allowed')
        self.assertEqual((slot['derived']['weight'], slot['derived']['allowed']), (437, False))
        self._no_later_validation(mock)

    def test_oversize_signature_aborts_before_decoded_measurements(self):
        _, _, mock, runner = self.fixture()

        def oversized(context, method, result):
            if (context, method) == ('validation', 'finalizepsbt'):
                witness = next(iter(mock.validations[mock.active_slot].witnesses.values()))
                sig = witness.stacks[0][0]
                padded = b'\x30\x45\x02\x21\x00' + bytes([sig[4] | 128]) + sig[5:]
                self.assertEqual(len(padded), 72)
                result['hex'] = result['hex'].replace('47' + sig.hex(), '48' + padded.hex(), 1)
            return result

        mock.sabotage = oversized
        report = runner.run_all()
        self.assertEqual(report['stop'][:2], ['SIGNING_CHECK_FAILURE', 'witness_encoding'])
        self.assertIsNone(report['slots'][1]['derived'])
        self.assertIn('signing_check_failed', report['scientific_acceptance']['blockers'])
        self._no_later_validation(mock)

    def test_decoded_reported_weight_or_vsize_mismatch(self):
        for metric in ('weight', 'vsize'):
            with self.subTest(metric=metric):
                _, _, mock, runner = self.fixture()

                def tamper(context, method, result):
                    if (context, method) == ('validation', 'decoderawtransaction'):
                        result[metric] += 1
                    return result

                mock.sabotage = tamper
                report = runner.run_all()
                self.assertEqual(report['stop'][:2], ['SIGNING_CHECK_FAILURE', metric + '_mismatch'])
                self.assertEqual(report['slots'][1]['check_detail'], metric + '_mismatch')
                self.assertEqual(report['slots'][1]['derived'][metric], {'weight': 437, 'vsize': 110}[metric])
                self._no_later_validation(mock)

    def test_prep_transport_failure_stops_before_quoting(self):
        ledger, _, mock, runner = self.fixture()
        mock.error = lambda c, m: (c, m) == ('preparation', 'createwallet')
        report = runner.run_all()
        self.assertEqual(report['stop'][:2], ['PREPARATION_FAILURE', 'transport_unknown'])
        self.assertEqual(sum(m == 'createwallet' for _, _, _, m, _ in mock.calls.values()), 1)
        self.assertEqual(ledger.live_snapshot()['state'], 'STOPPED')
        self.assertIsNone(report['quote_coverage'])
        self.assertTrue({'preparation_not_done', 'quote_phase_not_run', 'undisposed_identities'} <=
                        set(report['scientific_acceptance']['blockers']))
        self.assertEqual(report['telemetry'][-1][4:6], ['transport_error', 'timeout'])

    def test_proposal_failed_records_incomplete_and_continues(self):
        ledger, _, mock, runner = self.fixture()
        mock.error = lambda c, m: (c, m) == ('S1-c1', 'walletcreatefundedpsbt')
        report = runner.run_all()
        row = ledger.slot_state(SLOTS[1])
        self.assertEqual((row['status'], row['terminal']['reason']), ('INCOMPLETE', 'proposal_failed'))
        self.assertNotIn(SLOTS[1], mock.validations)
        self.assertEqual([s['status'] for s in report['slots']], ['SIGNED', 'INCOMPLETE', 'SIGNED', 'SIGNED'])
        self.assertEqual(report['signing_counter'], 3)
        self.assertIn('signing_slot_incomplete', report['scientific_acceptance']['blockers'])

    def test_close_failed_returns_unpersisted_close_blocker(self):
        ledger, _, _, runner = self.fixture()
        with patch.object(ledger, 'close', side_effect=Refused('FS_ERROR')):
            report = runner.run_all()
        self.assertFalse(report['persisted'])
        self.assertFalse(report['scientific_acceptance']['accepted'])
        self.assertEqual(report['scientific_acceptance']['blockers'], ['close_failed', 'report_not_persisted'])

    def test_bad_preparation_inspection_refuses_immediately(self):
        for method in ('getaddressinfo', 'getblockhash', 'getblock', 'gettxout', 'getrawtransaction'):
            with self.subTest(method=method):
                _, _, mock, runner = self.fixture()

                def invalid(context, name, result):
                    if context != 'preparation' or name != method:
                        return result
                    if method == 'getaddressinfo':
                        return dict(result, iswatchonly=True)
                    if method == 'getblockhash':
                        return '12' * 32 if mock.prep.height == 101 else result
                    if method == 'getblock':
                        return dict(result, time=0) if mock.prep.height == 102 else result
                    if method == 'gettxout':
                        return dict(result, confirmations=99)
                    return dict(result, blockhash='12' * 32)

                mock.sabotage = invalid
                report = runner.run_all()
                self.assertEqual(list(mock.calls.values())[-1][3], method)
                self.assertIn('preparation_not_done', report['scientific_acceptance']['blockers'])
                self.assertIsNone(report['quote_coverage'])

    def test_validation_signing_timeout_keeps_running(self):
        ledger, _, mock, runner = self.fixture()
        mock.error = lambda c, m: (c, m, mock.active_slot) == ('validation', 'walletprocesspsbt', SLOTS[1])
        report = runner.run_all()
        self.assertEqual(report['store_state'], 'OPEN')
        self.assertIsNone(report['stop'])
        failed = ledger.slot_state(SLOTS[1])
        self.assertEqual(failed['terminal']['reason'], 'call_unresolved')
        self.assertEqual([(c['method'], c['state']) for c in failed['calls']],
                         [('walletprocesspsbt', 'UNRESOLVED')])
        self.assertEqual([s['status'] for s in report['slots']],
                         ['SIGNED', 'SIGNING_FAILED', 'SIGNED', 'SIGNED'])
        self.assertEqual(ledger.gate_state(SLOTS[1])['state'], 'DONE')
        self.assertEqual(list(mock.validations), list(SLOTS[1:]))
        self.assertTrue(all(not clone.loaded for clone in mock.validations.values()))
        self.assertIn('signing_check_failed', report['scientific_acceptance']['blockers'])

    def test_validation_wallet_failure_stop_note(self):
        _, _, mock, runner = self.fixture()
        mock.error = lambda c, m: (c, m) == ('validation', 'loadwallet')
        report = runner.run_all()
        self.assertEqual(report['stop'][:2], ['PREPARATION_FAILURE', 'transport_unknown'])
        self.assertIn('validation wallet mutation failure', report['stop_note'])
        self._no_later_validation(mock)

    def test_recheck_identity_mismatch(self):
        for slot, generation in (('preparation', 0), (SLOTS[1], 9)):
            with self.subTest(slot=slot):
                ledger, _, mock, runner = self.fixture()
                subject = runner.preparation if generation == 0 else runner.validation
                restore = ledger.gate_restore

                def check_drift(gate, raw):
                    seq = restore(gate, raw)
                    if gate == slot:
                        subject.attest = lambda g, n: mock.attest(g, n, pid=999)
                        self.refusal('STOPPED', subject.recheck, slot)
                        raise SigningRefusal('STOPPED')
                    return seq

                with patch.object(ledger, 'gate_restore', side_effect=check_drift):
                    report = runner.run_all()
                self.assertEqual(report['stop'][:2], ['IDENTITY_MISMATCH', 'pid'])
                self.assertIn('config_or_attestation', report['scientific_acceptance']['blockers'])

    def test_adapter_refuses_forbidden_methods_and_hash_mismatch(self):
        ledger, _, mock, runner = self.fixture()
        with patch.object(ledger, 'gate_ready', side_effect=SigningRefusal('STATE')):
            self.refusal('STATE', runner.preparation.run)
        for method, role in (('sendrawtransaction', 'VALID'), ('generatetoaddress', 'VALID'),
                             ('getnetworkinfo', 'PREP')):
            slot = SLOTS[1] if role == 'VALID' else None
            context = 'validation' if slot else 'preparation'
            fake_seq = max(mock.calls) + 10
            params = {}
            # Supply journal-shaped input to exercise the adapter even though
            # the actual ledger also disallows forbidden validation intents.
            hashed = '0' * 64 if role == 'PREP' else digest(canon({}))
            body = dict(kind='read', context=context, slot=slot, method=method, input_hash=hashed)
            adapter = SigningAdapter(ledger, mock, mock.credentials, Registry(dict(
                context=context, outpoints=[], addresses=[], history=[])), slot)
            with (patch.object(ledger, 'attempt_of', return_value=dict(type='INTENT', body=body)),
                  patch.object(ledger, 'complete') as complete):
                self.refusal('INTERNAL', adapter.dispatch, fake_seq, method, params)
            complete.assert_called_once_with(fake_seq, payload=None)
            self.assertNotIn(fake_seq, mock.calls)

    def test_artifact_hash_binding_prevents_send_for_each_signing_call(self):
        for index in range(1, 5):
            with self.subTest(index=index):
                ledger, _, mock, runner = self.fixture()
                actual = ledger.signing_params_of
                attempt_of = ledger.attempt_of

                def substitute(seq):
                    params = actual(seq)
                    if attempt_of(seq)['body']['index'] != index:
                        return params
                    if 'psbt' in params:
                        value = base64.b64encode(base64.b64decode(params['psbt']) + b'\x00').decode()
                        return dict(params, psbt=value)
                    if 'hexstring' in params:
                        return dict(params, hexstring=params['hexstring'] + '00')
                    return dict(params, rawtxs=[params['rawtxs'][0] + '00'])

                with patch.object(ledger, 'signing_params_of', side_effect=substitute):
                    report = runner.run_all()
                calls = ledger.slot_state('preparation')['calls']
                self.assertEqual(len(calls), index)
                self.assertEqual(calls[-1]['state'], 'UNRESOLVED')
                self.assertNotIn(calls[-1]['intent_seq'], mock.calls)
                self.assertIn('internal', report['scientific_acceptance']['blockers'])

    def test_completed_attempt_is_never_sent_again(self):
        _, _, mock, runner = self.fixture()
        with patch.object(runner.preparation.ledger, 'gate_ready', side_effect=SigningRefusal('STATE')):
            self.refusal('STATE', runner.preparation.run)
        adapter = runner.preparation.adapter
        seq = next(iter(mock.calls))
        self.refusal('STATE', adapter.dispatch, seq, 'getnetworkinfo', {})
        self.assertEqual(len(mock.calls), 6)

    def test_disclosure_prevents_persistence(self):
        for payload in ('credential', 'cHNidP8AAAA', '02000000000101' + 'ab' * 120):
            with self.subTest(payload=payload):
                ledger, _, mock, runner = self.fixture()
                mock.error = lambda c, m: m == 'createwallet'
                original = runner._report

                def leak(*args):
                    report = original(*args)
                    report['stop_note'] = mock.credentials['validation'] if payload == 'credential' else payload
                    return report

                with (patch.object(runner, '_report', side_effect=leak),
                      patch.object(ledger, 'write_sanitized', wraps=ledger.write_sanitized) as write):
                    self.refusal('DISCLOSURE', runner.run_all)
                write.assert_not_called()

    def test_disclosure_scans_keys_and_decoded_artifacts_and_all_credentials(self):
        _, _, mock, _ = self.fixture()
        credentials = mock.credentials.values()
        self.assertEqual(len(credentials), 10)
        forbidden = [
            {'raw_tx': 'removed'}, {'nested': [{'txinwitness': None}]},
            {'artifact': 'wpkh(testkey)'}, {'artifact': 'xprv9s21ZrQH143K'},
            {'artifact': '30440220' + '12' * 32 + '0220' + '34' * 32 + '01'},
        ]
        forbidden.extend({'stashed': s} for s in credentials)
        for report in forbidden:
            self.refusal('DISCLOSURE', check_report, enc(TAG, report), credentials)
        check_report(enc(TAG, dict(txid='020000000001' + '12' * 26,
                                   wtxid='ab' * 32, sha256='cd' * 32)), credentials)

    def test_write_refusal_recomputes_verdict(self):
        ledger, _, mock, runner = self.fixture()
        write = ledger.write_sanitized

        def fail_signing(raw):
            if raw.startswith(TAG.encode() + b'\x00'):
                raise Refused('FS_ERROR')
            return write(raw)

        with patch.object(ledger, 'write_sanitized', side_effect=fail_signing):
            report = runner.run_all()
        self.assertFalse(report['persisted'])
        self.assertEqual(report['scientific_acceptance']['blockers'], ['report_not_persisted'])
        self.assertEqual(ledger.live_snapshot()['state'], 'OPEN')

    def test_foreign_read_cannot_be_accounted_as_preparation(self):
        _, _, _, runner = self.fixture()
        original = runner.preparation.run

        def inject():
            data = original()
            runner.preparation.accounted_preparation_reads.append(3)
            return data

        with patch.object(runner.preparation, 'run', side_effect=inject):
            report = runner.run_all()
        self.assertNotIn(3, report['accounted_preparation_reads'])
        self.assertEqual(report['scientific_acceptance']['blockers'], ['internal'])

    def test_unaccounted_preparation_read_keeps_read_blocker(self):
        ledger, _, _, runner = self.fixture()
        original = ledger.gate_done
        extra_reads = []

        def finish(gate, observation):
            if gate == 'preparation':
                seq, _ = runner.preparation.adapter.request('read', 'getblockhash', height=102)
                extra_reads.append(seq)
            return original(gate, observation)

        with patch.object(ledger, 'gate_done', side_effect=finish):
            report = runner.run_all()
        self.assertEqual(report['unexpected_unreferenced_reads'], extra_reads)
        self.assertEqual(len(report['ledger_unreferenced_reads']), 43)
        self.assertEqual(report['scientific_acceptance']['blockers'], ['unreferenced_reads'])

    def test_config_validation(self):
        ledger, _, mock, _ = self.fixture()
        credentials = dict(mock.credentials, validation=mock.credentials['preparation'])
        self.refusal('CONFIG', SigningRunner, ledger, mock, credentials, mock.settings, mock.attest)
        settings = dict(mock.settings, c1=dict(mock.settings['c1'], avoid_reuse=0))
        self.refusal('CONFIG', SigningRunner, ledger, mock, mock.credentials, settings, mock.attest)
        self.refusal('CONFIG', SigningRunner, ledger, mock, mock.credentials, mock.settings,
                     mock.attest, evidence_kind='')
        self.refusal('CONFIG', SigningRunner, ledger, mock, mock.credentials, mock.settings,
                     mock.attest, evidence_kind=123)
        custom = SigningRunner(ledger, mock, mock.credentials, mock.settings, mock.attest,
                               evidence_kind='live_bitcoind_v30_3_regtest')
        self.assertEqual(custom.evidence_kind, 'live_bitcoind_v30_3_regtest')

    def test_signing_ast_boundary(self):
        root = Path(__file__).parent.parent / 'paper01_signing'
        sources = sorted(root.glob('*.py'))
        self.assertEqual(len(sources), 6)
        self.assertLessEqual(sum(p.stat().st_size for p in sources), 38000)
        allowed = {'base64', 'dataclasses', 'hashlib', 'json', 're', 'threading', 'typing',
                   'paper01_runtime', 'paper01_durable', 'paper01_quote'}
        forbidden = {'open', 'eval', 'exec', 'os', 'io', 'sys', 'pathlib', 'subprocess',
                     'socket', 'urllib', 'http', 'time', 'datetime'}
        for source in sources:
            for node in ast.walk(ast.parse(source.read_bytes())):
                with self.subTest(file=source.name, line=getattr(node, 'lineno', 0)):
                    if isinstance(node, ast.Import):
                        self.assertTrue(all(alias.name.split('.')[0] in allowed for alias in node.names))
                    if isinstance(node, ast.ImportFrom) and node.level == 0:
                        self.assertIn(node.module.split('.')[0], allowed)
                    if isinstance(node, ast.Name):
                        self.assertNotIn(node.id, forbidden)
                    if isinstance(node, ast.Attribute):
                        self.assertNotEqual(node.attr, 'readiness_specs')
                        if node.attr.startswith('_'):
                            self.assertIn(ast.unparse(node.value), ('self', 'super()'), node.attr)
