"""Pure wire, envelope and ordered check outcomes."""
import copy
import unittest
from dataclasses import replace

from paper01_durable.common import Refused
from paper01_durable.derive_signing import (
    BOUNDS, decode_signed_psbt, decode_witness_tx, decoded_check, final_checks,
    parse_rpc, policy_check, validate_low_r_sig,
)
from paper01_runtime import psbt
from . import HASH, PK, SIG, SLOTS, decoded, policy, prepared_tx, psbt_text, rpc, script, uhex, witness_hex


class DeriveSigning(unittest.TestCase):
    def refused(self, detail, fn, *args):
        with self.assertRaises(Refused) as error:
            fn(*args)
        self.assertEqual(error.exception.code, detail)

    def test_rpc_envelope(self):
        self.assertEqual(parse_rpc(rpc(7, None, error=None), 7), ('OK', None))
        self.assertEqual(parse_rpc(rpc(7, error=dict(code=-8, message='error')), 7), ('ERROR', 'rpc_error'))
        for value in (None, b'\xff', b'null', b'{"jsonrpc":"2.0","id":7}', b'{}', rpc(6),
                      rpc(True), rpc(7.0), rpc(7, error=True), rpc(7, error=dict(code=-1.0, message='x')),
                      rpc(7, error=dict(code=True, message='x')), rpc(7, error=dict(code=1, message=None)),
                      rpc(7, {}, error=dict(code=-8, message='x')), b'{"jsonrpc":"1.0","id":7,"result":{}}',
                      b'{"jsonrpc":"2.0","id":7,"result":null,"result":3}'):
            with self.subTest(value=value):
                self.assertEqual(parse_rpc(value, 7), ('UNRESOLVED', 'transport_unknown'))

    def test_der_edges(self):
        min_sig = bytes.fromhex('300602010102010101')
        self.assertTrue(validate_low_r_sig(min_sig))
        self.assertTrue(validate_low_r_sig(SIG))
        for sig in (b'', SIG[:-1], SIG[:-1] + b'\x02', b'\x31' + SIG[1:],
                    bytes.fromhex('304502210080' + '00'*31 + '0220' + '23'*32 + '01'),
                    bytes.fromhex('30440220' + 'a0'*32 + '0220' + '23'*32 + '01'),
                    bytes.fromhex('30440220' + '12'*32 + '0220' + '7f' + 'ff'*31 + '01'),
                    bytes.fromhex('30070202000102010101'), bytes.fromhex('300602010002010101')):
            with self.subTest(sig=sig.hex()):
                self.assertFalse(validate_low_r_sig(sig))

    def test_all_wire_shapes(self):
        for slot, (n, m, weight, vsize) in BOUNDS.items():
            with self.subTest(slot=slot):
                tx = prepared_tx() if slot == SLOTS[0] else psbt.Transaction(2,
                    tuple(psbt.Input(uhex(i), 0, 4294967294) for i in range(n)),
                    tuple(psbt.Output(100+i, script(i)) for i in range(m)), 0)
                normalized = psbt.normalize(psbt_text(tx))
                signed = psbt_text(tx, [[(b'\x02' + PK, SIG)]] * n)
                partial, raw = decode_signed_psbt(signed, normalized)
                witness = decode_witness_tx(witness_hex(tx))
                self.assertEqual((witness.weight, witness.vsize), (weight, vsize))
                self.assertEqual(witness.witnesses, tuple(partial))
                self.assertEqual(witness.base_size, len(psbt.encode_tx(tx)))
                self.assertEqual(witness.total_size, witness.base_size + 2 + 107*n)
                self.assertNotEqual(witness.txid, witness.wtxid)
                self.assertTrue(raw.startswith(b'psbt\xff'))

    def test_signed_map_refusals(self):
        tx = prepared_tx()
        key = b'\x02' + PK
        partial = [(key, SIG)]
        norm = psbt.normalize(psbt_text(tx))
        wrong = (1).to_bytes(8, 'little') + psbt.blob(bytes.fromhex(script(3)))
        cases = [
            ('finalized_unexpected', psbt_text(tx, [partial + [(b'\x08', b'')]])),
            ('finalized_unexpected', psbt_text(tx, [partial + [(b'\x07', b'')]])),
            ('sighash_type', psbt_text(tx, [partial + [(b'\x03', bytes(4))]])),
            ('sig_encoding', psbt_text(tx, [[(key, b'\x00' * 72)]])),
            ('sig_encoding', psbt_text(tx, [[(b'\x02' + b'\x04' + PK[1:], SIG)]])),
            ('missing_partial_sig', psbt_text(tx)),
            ('missing_partial_sig', psbt_text(tx, [partial + [(b'\x02\x03' + PK[1:], SIG)]])),
            ('utxo_mismatch', psbt_text(tx, [partial + [(b'\x01', wrong)]])),
            ('utxo_mismatch', psbt_text(tx, [partial + [(b'\x00', psbt.encode_tx(tx))]])),
            ('unsigned_tx_mismatch', psbt_text(replace(tx, locktime=1), [partial])),
            ('psbt_field', psbt_text(tx, [partial * 2])),
            ('psbt_field', psbt_text(tx, [partial + [(b'\x1c', b'')]])),
            ('psbt_field', psbt_text(tx, [partial], global_extra=[(b'\xfb', b'\x02\x00\x00\x00')])),
            ('psbt_field', psbt_text(tx, [partial], outputs=[[(b'\xfc\x01x\x01', b'v')]] + [()] * 22)),
            ('psbt_decode', 'not base64'),
        ]
        for detail, encoded in cases:
            with self.subTest(detail=detail):
                self.refused(detail, decode_signed_psbt, encoded, norm)
        carried = (b'\xfc\x01x\x01', b'v')
        input_map = [(b'\x06' + PK, bytes(4))]
        norm = psbt.normalize(psbt_text(tx, [input_map], global_extra=[carried]))
        signed = psbt_text(tx, [input_map + partial], global_extra=[carried])
        self.assertEqual(decode_signed_psbt(signed, norm)[0], [(SIG, PK)])

    def test_witness_refusals(self):
        tx = prepared_tx()
        text = witness_hex(tx)
        for malformed in (text.upper(), text[:-1], text + '00', text[:8] + '0002' + text[12:],
                          witness_hex(replace(tx, inputs=tx.inputs * 2))):
            self.refused('tx_decode', decode_witness_tx, malformed)
        for signature, pubkey in ((SIG + b'\x01', PK), (bytes(71), PK), (SIG, PK + b'\x00')):
            self.refused('witness_encoding', decode_witness_tx, witness_hex(tx, signature, pubkey))

    def test_final_check_order_and_measurements(self):
        tx = prepared_tx()
        w = decode_witness_tx(witness_hex(tx))
        normal = psbt.normalize(psbt_text(tx))
        handoff = dict(slot=SLOTS[0], prevouts=[dict(value_sats=5000000000)], expected_fee_sats=1000,
                       expected_inputs=1, expected_outputs=23, max_weight=3165, max_vsize=792)
        for detail, measured, normalized, sigs, updates in [
            ('tx_structure_mismatch', decode_witness_tx(witness_hex(replace(tx, version=3))), normal, w.witnesses, {}),
            ('sig_continuity', w, normal, [(SIG, b'\x03' + PK[1:])], {}),
            ('shape_mismatch', w, normal, w.witnesses, dict(expected_outputs=22)),
            ('fee_mismatch', w, normal, w.witnesses, dict(expected_fee_sats=999)),
            ('weight_bound', w, normal, w.witnesses, dict(max_weight=3164)),
            ('vsize_bound', w, normal, w.witnesses, dict(max_vsize=791)),
        ]:
            with self.subTest(detail=detail):
                actual, metrics = final_checks(measured, normalized, sigs, dict(handoff, **updates))
                self.assertEqual(actual, detail)
                self.assertEqual(metrics['wtxid'], measured.wtxid)
        outputs = (replace(tx.outputs[0], value_sats=tx.outputs[0].value_sats+1),
                   replace(tx.outputs[1], value_sats=tx.outputs[1].value_sats-1), *tx.outputs[2:])
        change = replace(tx, outputs=outputs)
        changed = decode_witness_tx(witness_hex(change))
        self.assertEqual(final_checks(changed, psbt.normalize(psbt_text(change)), w.witnesses, handoff)[0],
                         'prep_output_mismatch')

    def test_decode_rpc_fields(self):
        w = decode_witness_tx(witness_hex(prepared_tx()))
        value = decoded(w)
        self.assertIsNone(decoded_check(parse_rpc(rpc(1, value), 1)[1], w))
        cases = [('txid', HASH, 'txid_mismatch'), ('hash', HASH, 'wtxid_mismatch'),
                 ('size', 0, 'size_mismatch'), ('weight', 0, 'weight_mismatch'),
                 ('vsize', 0, 'vsize_mismatch'), ('size', float(w.total_size), 'result_shape'),
                 ('version', True, 'result_shape'), ('version', 3, 'vin_mismatch'),
                 ('vin', [dict(value['vin'][0], sequence=1)], 'vin_mismatch'),
                 ('vin', [dict(value['vin'][0], txinwitness=[])], 'witness_mismatch'),
                 ('vout', value['vout'][1:], 'vout_mismatch')]
        for field, replacement, detail in cases:
            with self.subTest(field=field, detail=detail):
                self.assertEqual(decoded_check(parse_rpc(rpc(1, dict(value, **{field: replacement})), 1)[1], w),
                                 detail)
        wrong_amount = copy.deepcopy(value)
        wrong_amount['vout'][0]['value'] = True
        self.assertEqual(decoded_check(parse_rpc(rpc(1, wrong_amount), 1)[1], w), 'result_shape')

    def test_policy_checks(self):
        w = decode_witness_tx(witness_hex(prepared_tx()))
        value = policy(w, 1000)[0]
        self.assertEqual(policy_check(parse_rpc(rpc(1, [value]), 1)[1], w, 1000), (None, True))
        for field, v, detail in [('txid', HASH, 'txid_mismatch'), ('wtxid', HASH, 'wtxid_mismatch'),
                                 ('allowed', False, 'not_allowed'), ('allowed', 1, 'result_shape'),
                                 ('vsize', float(w.vsize), 'vsize_mismatch'), ('vsize', 1, 'vsize_mismatch'),
                                 ('fees', dict(base=True), 'fee_mismatch'), ('fees', dict(base=1), 'fee_mismatch')]:
            with self.subTest(field=field, detail=detail):
                self.assertEqual(policy_check(parse_rpc(rpc(1, [dict(value, **{field: v})]), 1)[1], w, 1000)[0],
                                 detail)

    def test_derive_signing_ast_purity(self):
        import ast, pathlib
        path = pathlib.Path(__file__).resolve().parents[1] / 'paper01_durable/derive_signing.py'
        tree = ast.parse(path.read_text())
        allowed = {'base64', 'dataclasses', 'hashlib', 'paper01_runtime'}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertIn(alias.name.split('.')[0], allowed)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                self.assertIn(node.module.split('.')[0], allowed)
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                self.assertNotIn(node.func.id, ('open', 'eval', 'exec'))

    def test_signed_psbt_explicit_prevouts_binding(self):
        tx = prepared_tx()
        key = b'\x02' + PK
        partial = [(key, SIG)]
        norm = psbt.normalize(psbt_text(tx))
        prev_script = script(99)
        prevout = dict(value_sats=5000000000, script_hex=prev_script)
        good_utxo = (5000000000).to_bytes(8, 'little') + psbt.blob(bytes.fromhex(prev_script))
        self.assertEqual(
            decode_signed_psbt(psbt_text(tx, [partial + [(b'\x01', good_utxo)]]), norm, [prevout])[0],
            [(SIG, PK)])
        for bad_utxo, bad_prev in (
            ((4999999999).to_bytes(8, 'little') + psbt.blob(bytes.fromhex(prev_script)), prevout),
            ((5000000000).to_bytes(8, 'little') + psbt.blob(bytes.fromhex(script(98))), prevout),
            (good_utxo + b'\x00', prevout),
            (good_utxo, dict(value_sats=5000000000, script_hex=None)),
        ):
            self.refused('utxo_mismatch', decode_signed_psbt,
                         psbt_text(tx, [partial + [(b'\x01', bad_utxo)]]), norm, [bad_prev])
        prev_tx = psbt.Transaction(2, (psbt.Input('00' * 32, 0, 4294967294),),
                                   (psbt.Output(5000000000, prev_script),), 0)
        prev_raw = psbt.encode_tx(prev_tx)
        prev_txid = psbt.previous_txid(prev_raw)
        tx2 = replace(tx, inputs=(psbt.Input(prev_txid, 0, 4294967294),))
        norm2 = psbt.normalize(psbt_text(tx2))
        self.assertEqual(
            decode_signed_psbt(psbt_text(tx2, [partial + [(b'\x00', prev_raw)]]), norm2, [prevout])[0],
            [(SIG, PK)])
