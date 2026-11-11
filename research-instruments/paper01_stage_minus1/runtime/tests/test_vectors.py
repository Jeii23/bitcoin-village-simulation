"""T4--T7: every installed vector, with passing refusal controls."""
import copy
import unittest
from paper01_runtime import psbt, eligibility, funded, catalogue, inventory, keys
from paper01_runtime.records import Refusal
from tests.helpers import vector, registry, patch, independent_decode, with_settings


class Vectors(unittest.TestCase):
    def test_t4_normalization(self):
        rows = vector('t4_psbt')['normalization']
        index = {v['id']: v for v in rows}
        count = 0
        for v in rows:
            with self.subTest(id=v['id']):
                count += 1
                if v['expect'] == 'REJECT':
                    psbt.normalize(index[v['base_id']]['psbt_b64'])
                    with self.assertRaises(Refusal) as raised:
                        psbt.normalize(v['psbt_b64'])
                    self.assertIn(raised.exception.check, v['reasons'])
                    continue
                n = psbt.normalize(v['psbt_b64'])
                self.assertEqual(n.psbt_b64, v['normalized_psbt_b64'])
                for name in ('original_psbt_sha256', 'normalized_psbt_sha256', 'normalized_unsigned_tx_sha256'):
                    self.assertEqual(getattr(n, name), v[name])
                self.assertEqual(list(n.old_to_new), v['old_to_new'])
                original = independent_decode(v['psbt_b64'])
                decoded = independent_decode(n.psbt_b64)
                self.assertEqual(decoded[0], v['version'])
                self.assertEqual(decoded[3], v['locktime'])
                self.assertEqual(decoded[2], original[2])
                self.assertEqual([dict(txid=t, vout=vout, sequence=seq) for t, vout, seq in decoded[1]], v['normalized_inputs'])
                self.assertEqual([dict(value_sats=value, script_hex=script) for value, script in decoded[2]], v['outputs'])
                self.assertEqual(decoded[6], [sorted(m) for m in original[6]])
                for old, new in enumerate(n.old_to_new):
                    self.assertEqual(dict(decoded[5][new]), dict(original[5][old]))
                    self.assertEqual(decoded[1][new], original[1][old])
                for m in [decoded[4]] + decoded[5] + decoded[6]:
                    self.assertEqual(m, sorted(m))
        self.assertEqual(count, len(rows))

    def test_t4_compare(self):
        rows = vector('t4_psbt')['compare_d_exact']
        self.assertEqual(psbt.COMPARE_FIELDS, ('selected_set', 'outputs', 'change_position', 'fee', 'version', 'locktime', 'sequence', 'unsigned_bytes', 'metadata', 'modeled_size'))
        count = 0
        for v in rows:
            with self.subTest(id=v['id']):
                count += 1
                a, b = v['d'], v['x_d']
                differences = psbt.compare_d_exact(psbt.normalize(a['psbt_b64']), psbt.normalize(b['psbt_b64']), a['fee'], b['fee'], a['changepos'], b['changepos'])
                self.assertEqual([n for n, _ in differences], v['expected_differences'])
                self.assertEqual(dict(differences), v['expected_classification'])
                self.assertEqual(any(c == 'structural' for _, c in differences), v['expected_o9_structural_failure'])
        self.assertEqual(count, len(rows))

    def eligibility_case(self, v):
        r = registry(v['registry'], v['registry_ops'])
        o = patch(v['observation'], v['observation_ops'])
        return eligibility.validate(r, v['wallet'], v['declared_set'], v['submitted_set'], o)

    def test_t5(self):
        rows = vector('t5_eligibility')['vectors']
        index = {v['id']: v for v in rows}
        self.assertEqual(eligibility.CHECKS, ('registered_outpoint', 'ownership', 'signing_capable', 'unspent', 'value_matches_history', 'script_matches_history', 'coinbase_maturity', 'confirmations_range', 'safe', 'solvable', 'not_locked', 'not_reserved', 'no_duplicate', 'canonical_order', 'complete_set'))
        count = 0
        for v in rows:
            with self.subTest(id=v['id']):
                count += 1
                if 'base_id' in v:
                    self.assertEqual(self.eligibility_case(index[v['base_id']]).status, 'ELIGIBLE')
                result = self.eligibility_case(v)
                self.assertEqual(result.status, v['expect'])
                if 'failing_checks' in v:
                    self.assertIn(result.check, v['failing_checks'])
        self.assertEqual(count, len(rows))

    def funded_case(self, v):
        r = registry(v['registry'], v.get('registry_ops', ()))
        n = psbt.normalize(v['psbt_b64'])
        self.assertEqual(n.psbt_b64, v['psbt_b64'])
        return funded.validate_funded(funded.Request(v['intent_id'], v['mode'], v['request_params']), r, v['original_input_count'], n, v['reported_fee'], v['reported_changepos'])

    def test_t6(self):
        data = vector('t6_funded')
        rows, index = data['vectors'], {v['id']: v for v in data['vectors']}
        self.assertEqual(list(funded.CHECKS), data['checks'])
        count = 0
        for v in rows:
            with self.subTest(id=v['id']):
                count += 1
                if 'base_id' in v:
                    self.assertTrue(self.funded_case(index[v['base_id']]).passed)
                result = self.funded_case(v)
                self.assertEqual(result.passed, v['expect'] == 'PASS')
                if result.passed:
                    for key, expected in v['expected'].items():
                        self.assertEqual(getattr(result, key), expected)
                else:
                    self.assertIn(result.check, v['failing_checks'])
                    for name in v['failing_checks']:
                        self.assertIn(name, result.failures)
        self.assertEqual(count, len(rows))

    def test_t7_identities_and_dependencies(self):
        data = vector('t7_catalogue')
        actual = catalogue.templates()
        def hand(row):
            value = row['submitted_set']
            if isinstance(value, dict):
                value = value['ref']
            elif isinstance(value, list):
                value = tuple(value)
            return catalogue.Template(row['state'], row['setting'], row['intent'], row['mode'], value)
        count = 0
        for row in data['identities']:
            with self.subTest(id=str(row)):
                count += 1
                self.assertIn(hand(row), actual)
        self.assertEqual(count, len(data['identities']))
        self.assertEqual(len(actual), count)
        self.assertEqual(tuple(data['context_order']), inventory.QUOTE_CONTEXTS)
        self.assertEqual([t.context for t in actual], sorted([t.context for t in actual], key=data['context_order'].index))
        count = 0
        for dependency in data['dependencies']:
            with self.subTest(id=str(dependency)):
                count += 1
                if 'identity' in dependency:
                    for before in dependency['after']:
                        self.assertLess(actual.index(hand(before)), actual.index(hand(dependency['identity'])))
                else:
                    self.assertEqual(dependency['kind'], 'S4 cold-cache concurrent pair')
                    self.assertEqual(len(dependency['concurrent']), 2)
                    for member in dependency['concurrent']:
                        self.assertIn(hand(member), actual)
        self.assertEqual(count, len(data['dependencies']))

    def test_t7_binding(self):
        rows = vector('t7_catalogue')['binding']
        count = 0
        for v in rows:
            with self.subTest(id=v['id']):
                count += 1
                if v['expect'] == 'REFUSED':
                    q = v['request_set']
                    catalogue.check_set('S4-c1', 'I4', catalogue.ALL_S4)
                    with self.assertRaises(Refusal):
                        catalogue.check_set(q['context'], q['intent'], q['set'])
                    continue
                context, identity = v['x_d'].split('/')
                t = catalogue.exact_d(context, identity)
                d = v['d']
                key = keys.selection_key(with_settings(context), t)
                outcome = catalogue.DOutcome(keys.selection_key(with_settings(d['context']), catalogue.exact_d(d['context'], d['intent'])), d['mode'], d['validated'], d['set'])
                control = catalogue.bind_exact_d(t, catalogue.DOutcome(key, 'automatic', True, ['u1'] if t.state != 'S4' else catalogue.ALL_S4), with_settings(context))
                self.assertNotEqual(control.status, 'INCOMPLETE')
                b = catalogue.bind_exact_d(t, outcome, with_settings(context))
                self.assertEqual(b.status, v['expect'])
                if 'bound_set' in v:
                    self.assertEqual(list(b.template.submitted_set), v['bound_set'])
                if b.status == 'BOUND_SAME_AS_X_ALL':
                    self.assertEqual(len(catalogue.materialized(((t, b),))), 27)
        self.assertEqual(count, len(rows))

    def test_t7_signing(self):
        data = vector('t7_catalogue')['signing']
        count = 0
        for v in data['slots']:
            with self.subTest(id=v['slot']):
                count += 1
                slot = catalogue.slot_for(v['proposal'])
                self.assertEqual(slot.name, v['slot'])
                self.assertEqual(slot.wallet, v['validation_wallet'])
                self.assertEqual(inventory.wallets('validation', v['proposal']), (slot.wallet,))
        self.assertEqual(count, len(data['slots']))
        count = 0
        for v in data['refused']:
            with self.subTest(id=v['id']):
                count += 1
                repaired = copy.deepcopy(v['proposal'])
                if v['id'] in ('T7-S01', 'T7-S03', 'T7-S05'):
                    repaired['context'] = {'T7-S01': 'S1-c1', 'T7-S03': 'S3-c10', 'T7-S05': 'S4-c1'}[v['id']]
                elif v['id'] == 'T7-S02':
                    repaired['mode'] = 'automatic'
                    del repaired['set']
                elif v['id'] == 'T7-S04':
                    repaired['intent'] = 'I3-at'
                elif v['id'] == 'T7-S06':
                    repaired.update(mode='exact', set=['u01', 'u02', 'u03', 'u04', 'u05', 'u06', 'u07', 'u08', 'u09', 'u10', 'u11', 'u12', 'u13', 'u14', 'u15', 'u16'])
                self.assertIn(repaired, [row['proposal'] for row in data['slots']])
                catalogue.slot_for(repaired)
                with self.assertRaises(Refusal):
                    catalogue.slot_for(v['proposal'])
        self.assertEqual(count, len(data['refused']))
