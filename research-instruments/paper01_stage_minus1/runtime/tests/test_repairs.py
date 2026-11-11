"""O41 X1--X6 regression pairs and independent expectations."""
import base64
import copy
from decimal import Decimal, localcontext, Overflow, InvalidOperation
from hashlib import sha256
import json
import unittest
from paper01_runtime import catalogue, keys, rpc_contract as rpc, eligibility, envelope, psbt
from paper01_runtime.records import Refusal, Registry, sats, btc
from tests.helpers import registry, vector, with_settings


class Repairs(unittest.TestCase):
    def bound(self, r, names):
        t = catalogue.exact_d(r.record['context'], r.record['intents'][0]['intent_id'])
        return catalogue.bind_exact_d(t, catalogue.DOutcome(keys.selection_key(r, t), 'automatic', True, names), r).template

    def test_x1_bound_keys(self):
        r = with_settings('S1-c1')
        t = self.bound(r, ['u1'])
        self.assertEqual(keys.selection_key(r, t), keys.selection_key(r, catalogue.templates()[2]))
        self.assertEqual(keys.construction_key(r, t), keys.construction_key(r, t, r.record['outpoints'][:1]))
        unbound = catalogue.exact_d('S1-c1', 'I1')
        with self.assertRaises(Refusal):
            keys.construction_key(r, unbound, r.record['outpoints'][:1])
        r = with_settings('S4-c1')
        bound = self.bound(r, list(catalogue.ALL_S4))
        literal = next(t for t in catalogue.templates() if t.context == 'S4-c1' and t.submitted_set == catalogue.ALL_S4)
        self.assertEqual(keys.construction_key(r, bound), keys.construction_key(r, literal))
        self.assertEqual(keys.construction_key(r, literal, r.record['outpoints']), keys.construction_key(r, literal))
        for coins in (r.record['outpoints'][:1], r.record['outpoints'][:-1] + [dict(r.record['outpoints'][0], txid='aa' * 32)]):
            with self.subTest(coins=len(coins)), self.assertRaises(Refusal):
                keys.construction_key(r, literal, coins)
        with self.assertRaises(Refusal):
            self.bound(r, ['foreign'])

    def test_x2_outpoint_types(self):
        r = with_settings('S1-c1')
        # vout 1 is a genuine registered, eligible coin (u2).
        coin = r.record['outpoints'][1]
        self.assertEqual(coin['vout'], 1)
        t = self.bound(r, ['u2'])
        obs = dict(coin, gettxout_present=True, ismine=True)
        good = [coin]
        self.assertEqual(eligibility.validate(r, 'S1', good, good, [obs]).status, 'ELIGIBLE')
        rpc.funding_params(r, 'I1', 'exact', good)
        keys.construction_key(r, t, good)
        for field, bad in (('vout', True), ('txid', coin['txid'].upper())):
            changed = [dict(coin, **{field: bad})]
            with self.subTest(field=field):
                with self.assertRaises(Refusal):
                    rpc.funding_params(r, 'I1', 'exact', changed)
                with self.assertRaises(Refusal):
                    keys.construction_key(r, t, changed)
                self.assertEqual(eligibility.validate(r, 'S1', good, changed, [obs]).status, 'REFUSED')
                malformed = Registry.from_dict(r.record)
                malformed.record['outpoints'][1][field] = bad
                with self.assertRaises(Refusal):
                    keys.selection_key(malformed, t)
                with self.assertRaises(Refusal):
                    rpc.params_for('gettxout', malformed, 'S1-c1', slots={'txid': coin['txid'], 'n': 1})
        self.assertEqual(eligibility.validate(r, 'S1', good, good, [obs, obs]).status, 'UNRESOLVED_VALIDATION')

    def test_x3_registry_binding_and_projection(self):
        r = with_settings('S1-c1')
        a, b = r.record['history']
        good = {'txid': a['txid'], 'blockhash': a['blockhash']}
        self.assertEqual(rpc.params_for('getrawtransaction', r, 'S1-c1', slots=good)['blockhash'], a['blockhash'])
        with self.assertRaises(Refusal):
            rpc.params_for('getrawtransaction', r, 'S1-c1', slots=dict(good, blockhash=b['blockhash']))
        t = catalogue.templates()[2]
        before = keys.selection_key(r, t)
        r.record['mining_counts'] = [101]
        for index, address in enumerate(r.record['addresses']):
            address['issuance_id'] = 'issued-' + str(index)
        self.assertEqual(keys.selection_key(r, t), before)
        no_a1 = Registry.from_dict(r.record)
        del no_a1.record['mining_counts']
        for h in no_a1.record['history']:
            del h['blockhash']
        for a in no_a1.record['addresses']:
            del a['issuance_id']
        self.assertEqual(keys.state_record(r), keys.state_record(no_a1))
        self.assertEqual(keys.selection_key(r, t), keys.selection_key(no_a1, t))
        r = registry('preparation@101')
        names = ('S1_A1', 'S1_A2', 'S1_A3', 'S1_A4', 'S2_A1', 'S3_A1', 'S4_A01', 'S4_A02', 'S4_A03', 'S4_A04', 'S4_A05', 'S4_A06', 'S4_A07', 'S4_A08', 'S4_A09', 'S4_A10', 'S4_A11', 'S4_A12', 'S4_A13', 'S4_A14', 'S4_A15', 'S4_A16', 'TECHNICAL_CHANGE')
        r.record['addresses'] = [dict(address='issued-' + n, issuance_id=n, owner='technical', purpose='technical', script_hex='0014' + f'{index:040x}') for index, n in enumerate(names)]
        rpc.params_for('createpsbt', r, 'preparation')
        rpc.params_for('getnewaddress', r, 'preparation', 'technical', slots={'label': 'S1_A1'})
        del r.record['addresses'][0]['issuance_id']
        for name, slots in (('createpsbt', {}), ('getnewaddress', {'label': 'S1_A1'})):
            with self.subTest(method=name), self.assertRaises(Refusal):
                rpc.params_for(name, r, 'preparation', 'technical', slots=slots)
        for field, method, slots in (('height', 'getblockhash', {'height': 0}), ('hash', 'getblock', {'blockhash': r.record['tip']['hash']})):
            c = Registry.from_dict(r.record)
            del c.record['tip'][field]
            with self.subTest(tip=field), self.assertRaises(Refusal):
                rpc.params_for(method, c, 'preparation', slots=slots)
        r.record['mining_counts'] = [101]
        rpc.params_for('generatetoaddress', r, 'preparation', 'technical', slots={'nblocks': 101, 'address': 'issued-S1_A1'})
        del r.record['mining_counts']
        with self.assertRaises(Refusal):
            rpc.params_for('generatetoaddress', r, 'preparation', 'technical', slots={'nblocks': 101, 'address': 'issued-S1_A1'})
        for missing in ('history', 'tip', 'addresses', 'outpoints'):
            c = Registry.from_dict(r.record)
            del c.record[missing]
            method, slots = {'history': ('getrawtransaction', good), 'tip': ('getblockhash', {'height': 0}), 'addresses': ('getnewaddress', {'label': 'S1_A2'}), 'outpoints': ('gettxout', {'txid': good['txid'], 'n': 0})}[missing]
            with self.subTest(missing=missing), self.assertRaises(Refusal):
                rpc.params_for(method, c, 'preparation', slots=slots)

    def test_x4_amounts_and_integer_tokens(self):
        text = vector('t4_psbt')['normalization'][0]['psbt_b64']
        raw = ('{"jsonrpc":"2.0","id":1,"result":{"psbt":"' + text + '","fee":0.00000110,"changepos":-1}}').encode()
        self.assertEqual(envelope.classify_funding(raw).status, 'PROPOSAL')
        envelope.parse_response(raw, 1)
        for bad in (b'1e1000000', b'1e-9', b'21000000.00000001', b'-0.00000001'):
            changed = raw.replace(b'0.00000110', bad)
            with self.subTest(fee=bad):
                self.assertEqual(envelope.classify_funding(changed).status, 'UNRESOLVED')
                with self.assertRaises(Refusal):
                    envelope.parse_response(changed, 1)
        with localcontext() as context:
            context.traps[Overflow] = True
            context.traps[InvalidOperation] = True
            self.assertEqual(envelope.classify_funding(raw.replace(b'0.00000110', b'1e1000000')).status, 'UNRESOLVED')
        for token in (b'1.0', b'1e0'):
            with self.subTest(id=token), self.assertRaises(Refusal):
                envelope.parse_response(raw.replace(b'"id":1', b'"id":' + token), 1)
        self.assertEqual(envelope.amount_sats(Decimal('21000000')), 2100000000000000)
        self.assertEqual(sats('21000000.00000000'), 2100000000000000)
        self.assertEqual(btc(2100000000000000), '21000000.00000000')
        with self.assertRaises(Refusal):
            sats('21000000.00000001')
        with self.assertRaises(Refusal):
            btc(2100000000000001)
        with self.assertRaises(TypeError):
            envelope.parse_response(raw)

    def test_x5_recognized_values(self):
        # Complete prior transaction, including a nonempty scriptSig, not an unsigned-only fixture.
        previous = bytes.fromhex('0200000001' + '11' * 32 + '000000000151feffffff01e803000000000000015100000000')
        txid = sha256(sha256(previous).digest()).digest()[::-1].hex()
        tx = psbt.Transaction(2, (psbt.Input(txid, 0, 4294967294),), (psbt.Output(900, '51'),), 0)
        def encoded(kind, key, value):
            maps = [((b'\x00', psbt.encode_tx(tx)),), (), ()]
            maps[kind] += ((key, value),)
            return base64.b64encode(b'psbt\xff' + b''.join(psbt.encode_map(m) for m in maps)).decode()
        pub = b'\x02' + b'\x11' * 32
        xpub = b'\x04\x88\xb2\x1e' + b'\x00' * 41 + pub
        rows = [(1, b'\x00', previous, b''),
                (1, b'\x00', previous, previous[:-4] + b'\x01\x00\x00\x00'),
                (1, b'\x00', previous, previous + b'\x00'),
                (1, b'\x01', bytes.fromhex('e8030000000000000151'), b'\x00'),
                (1, b'\x01', bytes.fromhex('e8030000000000000151'), bytes.fromhex('e803000000000000015100')),
                (0, b'\xfb', b'\x00' * 4, b'\x00'),
                (0, b'\x01' + xpub, b'\x00' * 4, b'\x00'),
                (1, b'\x06' + pub, b'\x00' * 4, b'\x00'),
                (2, b'\x02' + pub, b'\x00' * 4, b'\x00')]
        for kind, key, good, bad in rows:
            with self.subTest(kind=kind, key=key.hex(), bad=bad.hex()):
                psbt.normalize(encoded(kind, key, good))
                with self.assertRaises(Refusal):
                    psbt.normalize(encoded(kind, key, bad))
        for kind, field in ((1, 6), (2, 2)):
            for goodpub, badpub in ((pub, b'\x04' + pub[1:]), (b'\x04' + b'\x11' * 64, b'\x02' + b'\x11' * 64)):
                with self.subTest(kind=kind, prefix=badpub[0]):
                    psbt.normalize(encoded(kind, bytes((field,)) + goodpub, b'\x00' * 4))
                    with self.assertRaises(Refusal):
                        psbt.normalize(encoded(kind, bytes((field,)) + badpub, b'\x00' * 4))
        # Scripts are arbitrary bytes, but their singleton key must have no key data.
        for kind, field in ((1, 4), (1, 5), (2, 0), (2, 1), (0, 0)):
            good = psbt.encode_tx(tx) if (kind, field) == (0, 0) else b'\x51'
            maps = [(), (), ()] if kind == 0 else None
            if kind == 0:
                value = base64.b64encode(b'psbt\xff' + psbt.encode_map(((b'\x00', good),)) + b'\x00\x00').decode()
                psbt.normalize(value)
                bad = base64.b64encode(b'psbt\xff' + psbt.encode_map(((b'\x00\x01', good),)) + b'\x00\x00').decode()
            else:
                psbt.normalize(encoded(kind, bytes((field,)), good))
                bad = encoded(kind, bytes((field, 1)), good)
            with self.subTest(kind=kind, field=field), self.assertRaises(Refusal):
                psbt.normalize(bad)
        empty = base64.b64encode(b'psbt\xff' + psbt.encode_map(((b'\x00', psbt.encode_tx(tx)),)) + b'\x00\x00').decode()
        for kind, fields in ((0, (2, 3, 4, 5, 6)), (1, (14, 15, 16, 17, 18)), (2, (3, 4))):
            for field in fields:
                with self.subTest(v2_kind=kind, field=field):
                    psbt.normalize(empty)
                    with self.assertRaises(Refusal):
                        psbt.normalize(encoded(kind, bytes((field,)), b'\x00'))
        for kind in (0, 1, 2):
            psbt.normalize(encoded(kind, b'\xfc\x01a\x00', b'preserved'))
            with self.assertRaises(Refusal):
                psbt.normalize(encoded(kind, b'\xfc\x00', b'preserved'))

    def test_x6_key_field_lists(self):
        r = with_settings('S1-c1')
        t = self.bound(r, ['u1'])
        state, selection, construction = keys.state_record(r), keys.selection_record(r, t), keys.construction_record(r, t)
        self.assertEqual(set(state), {'tip', 'history', 'outpoints', 'addresses', 'wallet_flags'})
        self.assertEqual(set(selection), {'state_digest', 'intent_id', 'recipient_script', 'amount_sats', 'change_script', 'change_position', 'core_identity', 'effective_settings', 'controls'})
        self.assertEqual(set(construction), {'selection_key', 'mode', 'submitted_set'})
        self.assertEqual(set(state['tip']), {'hash', 'height'})
        self.assertEqual(set(state['history'][0]), {'height', 'position', 'txid'})
        self.assertEqual(set(state['outpoints'][0]), {'txid', 'vout', 'value_sats', 'script_hex', 'confirmations', 'coinbase', 'locked', 'reserved', 'safe', 'solvable'})
        self.assertEqual(set(state['addresses'][0]), {'address', 'script_hex', 'owner', 'purpose'})
        self.assertEqual(set(state['wallet_flags']), {'descriptors', 'private_keys_enabled', 'avoid_reuse', 'external_signer'})
        self.assertEqual(set(selection['controls']), {'requested_rate', 'include_unsafe', 'minconf', 'maxconf', 'max_tx_weight', 'subtractFeeFromOutputs', 'lockUnspents', 'replaceable', 'locktime', 'version', 'sequence', 'bip32derivs'})
        self.assertEqual(set(selection['effective_settings']), {'consolidation', 'long_term', 'discard', 'dust', 'mempool_minimum', 'relay', 'avoid_reuse', 'avoid_partial_spends', 'ancestor_count', 'ancestor_size', 'descendant_count', 'descendant_size'})
        for record in (state, selection, construction):
            self.assertNotIn('namespace', json.dumps(record))

    def test_x6_literal_requests(self):
        r = registry('S1-c1')
        r.record['intents'][0].update(recipient_address='recipient', change_address='change')
        r.record['outpoints'][0].update(txid='11' * 32, vout=0)
        automatic = json.loads('''{"inputs":[],"outputs":[{"recipient":"0.00010000"}],"locktime":0,"options":{"add_inputs":true,"include_unsafe":false,"minconf":1,"maxconf":9999999,"changeAddress":"change","changePosition":0,"lockUnspents":false,"fee_rate":1,"subtractFeeFromOutputs":[],"max_tx_weight":400000,"replaceable":false},"bip32derivs":false,"version":2}''')
        exact = json.loads('''{"inputs":[{"txid":"1111111111111111111111111111111111111111111111111111111111111111","vout":0,"sequence":4294967294}],"outputs":[{"recipient":"0.00010000"}],"locktime":0,"options":{"add_inputs":false,"include_unsafe":false,"minconf":1,"maxconf":9999999,"changeAddress":"change","changePosition":0,"lockUnspents":false,"fee_rate":1,"subtractFeeFromOutputs":[],"max_tx_weight":400000,"replaceable":false},"bip32derivs":false,"version":2}''')
        self.assertEqual(rpc.funding_params(r, 'I1', 'automatic'), automatic)
        self.assertEqual(rpc.funding_params(r, 'I1', 'exact', r.record['outpoints'][:1]), exact)
        r.record['history'] = [{'height': 1, 'position': 0, 'txid': '11' * 32, 'blockhash': '22' * 32}]
        raw = json.loads('''{"txid":"1111111111111111111111111111111111111111111111111111111111111111","verbosity":2,"blockhash":"2222222222222222222222222222222222222222222222222222222222222222"}''')
        self.assertEqual(rpc.params_for('getrawtransaction', r, 'S1-c1', slots={'txid': '11' * 32, 'blockhash': '22' * 32}), raw)
        r = registry('preparation@101')
        r.record['outpoints'][0]['txid'] = '11' * 32
        r.record['addresses'] = [dict(issuance_id=n, address=n.lower(), script_hex='0014' + '00' * 20, owner='technical', purpose='technical') for n in ('S1_A1', 'S1_A2', 'S1_A3', 'S1_A4', 'S2_A1', 'S3_A1', 'S4_A01', 'S4_A02', 'S4_A03', 'S4_A04', 'S4_A05', 'S4_A06', 'S4_A07', 'S4_A08', 'S4_A09', 'S4_A10', 'S4_A11', 'S4_A12', 'S4_A13', 'S4_A14', 'S4_A15', 'S4_A16', 'TECHNICAL_CHANGE')]
        preparation = json.loads('''{"inputs":[{"txid":"1111111111111111111111111111111111111111111111111111111111111111","vout":0,"sequence":4294967294}],"outputs":[{"s1_a1":"0.00010110"},{"s1_a2":"0.00003450"},{"s1_a3":"0.00003450"},{"s1_a4":"0.00003450"},{"s2_a1":"0.00010150"},{"s3_a1":"0.00014000"},{"s4_a01":"0.00002000"},{"s4_a02":"0.00002000"},{"s4_a03":"0.00002000"},{"s4_a04":"0.00002000"},{"s4_a05":"0.00002000"},{"s4_a06":"0.00002000"},{"s4_a07":"0.00002000"},{"s4_a08":"0.00002000"},{"s4_a09":"0.00002000"},{"s4_a10":"0.00002000"},{"s4_a11":"0.00002000"},{"s4_a12":"0.00002000"},{"s4_a13":"0.00002000"},{"s4_a14":"0.00002000"},{"s4_a15":"0.00002000"},{"s4_a16":"0.00002000"},{"technical_change":"49.99922390"}],"locktime":0,"replaceable":false,"version":2}''')
        self.assertEqual(rpc.params_for('createpsbt', r, 'preparation'), preparation)
