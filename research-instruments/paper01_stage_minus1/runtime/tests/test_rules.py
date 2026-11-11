"""T1--T3 and T8: independent specification checks and adversarial fixtures."""
import ast
import base64
import copy
from decimal import Decimal
import json
from pathlib import Path
import re
import unittest
from paper01_runtime import inventory, rpc_contract as rpc, envelope, keys, catalogue, funded, psbt
from paper01_runtime.records import Registry, Refusal
from tests.helpers import registry, vector


def leaves(value, prefix=()):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from leaves(v, prefix + (k,))
    elif isinstance(value, (list, tuple)):
        for k, v in enumerate(value):
            yield from leaves(v, prefix + (k,))
    else:
        yield prefix, value


def containers(value, prefix=()):
    if isinstance(value, (dict, list)):
        yield prefix, value
        items = value.items() if isinstance(value, dict) else enumerate(value)
        for k, v in items:
            yield from containers(v, prefix + (k,))


def replace(obj, path, value):
    changed = json.loads(json.dumps(obj))
    if not path:
        return value
    parent = changed
    for part in path[:-1]:
        parent = parent[part]
    parent[path[-1]] = value
    return changed


def key_registry():
    r = registry('S1-c1').record
    r['effective_settings'] = {name: (False if name in ('avoid_reuse', 'avoid_partial_spends') else 1000) for name in keys.SETTING_FIELDS}
    return Registry.from_dict(r)


class Rules(unittest.TestCase):
    def test_t1_specification(self):
        spec = (Path(__file__).parents[2] / 'spec' / 'rpc_allowlist.md').read_text()
        rows = re.findall(r'^\| (\w+); ([A-Z,]+) \|', spec, re.M)
        routes = re.findall(r'^\| (\w+); [A-Z,]+ \| ([^|]+) \|', spec, re.M)
        for name, text in routes:
            marker = re.search(r'root|wallet', text, re.I)
            if marker is None:
                self.assertEqual(name, 'getblock')
                self.assertTrue(text.startswith('blockhash from current manifest/verified chain;'))
            self.assertEqual(rpc.method(name).route_kind, marker[0].lower() if marker else 'root')
        self.assertEqual(len(rows), 27)
        self.assertEqual([(m.name, m.roles) for m in rpc.METHODS], [(name, tuple(roles.split(','))) for name, roles in rows])
        self.assertEqual([sum(role in m.roles for m in rpc.METHODS) for role in ('PREP', 'QUOTE', 'VALID', 'LIFE')], [24, 17, 20, 5])
        literal = re.search(r'```text\n(rpcwhitelistdefault=1\n.*?)```', spec, re.S)[1]
        self.assertEqual(rpc.whitelist(), literal)
        table = spec.split('## Exact Core v30.3 named-parameter objects')[1]
        for name, text in re.findall(r'^\| (\w+) \| `([^`]+)`', table, re.M):
            with self.subTest(method=name):
                self.assertEqual(rpc.method(name).template, json.loads(text))
        blocks = re.findall(r'```json\n(.*?)\n```', table, re.S)
        self.assertEqual(rpc.method('createpsbt').template, json.loads(blocks[0]))
        self.assertEqual(rpc.method('walletcreatefundedpsbt').template, json.loads(blocks[1]))
        exact = json.loads(blocks[2])
        automatic = json.loads(blocks[1])
        automatic['inputs'] = exact['inputs']
        automatic['options']['add_inputs'] = False
        self.assertEqual(automatic, exact)

    def test_c1(self):
        self.assertEqual(len(inventory.CONTEXTS), 10)
        for context in inventory.CONTEXTS[:-1]:
            for wallet in inventory.wallets(context):
                self.assertEqual(inventory.check_wallet(context, wallet), wallet)
            with self.assertRaises(Refusal):
                inventory.check_wallet(context, 'foreign')
        for bad in ('unknown', '', 'S1', 's1-c1'):
            with self.assertRaises(Refusal):
                inventory.roles(bad)

    def call_fixtures(self):
        r = registry('S1-c1')
        coinbase = registry('preparation@101').record['outpoints'][0]
        r.record['outpoints'].append(coinbase)
        r.record['mining_counts'] = [101, 1]
        r.record['addresses'].append({'address': 'technical-target', 'script_hex': '0014' + 'aa' * 20, 'owner': 'technical', 'purpose': 'technical', 'issuance_id': 'mining'})
        names = [next(iter(o)) for o in rpc.method('createpsbt').template['outputs']]
        for index, name in enumerate(names):
            r.record['addresses'].append({'address': 'issued-' + name, 'script_hex': '0014' + f'{index:040x}', 'owner': 'S1', 'purpose': 'state_receipt', 'issuance_id': name})
        raw_psbt = vector('t4_psbt')['normalization'][0]['psbt_b64']
        for m in rpc.METHODS:
            if m.name == 'walletcreatefundedpsbt':
                for mode in ('automatic', 'exact'):
                    binding = {'intent_id': 'I1', 'mode': mode, 'submitted_set': [] if mode == 'automatic' else [r.record['outpoints'][0]]}
                    yield 'S1-c1', 'QUOTE', '/wallet/S1', m.name, r, 'S1', binding
                continue
            role = 'PREP' if 'PREP' in m.roles else ('LIFE' if m.name == 'stop' else 'QUOTE')
            context = 'S1-c1' if role == 'QUOTE' else 'preparation'
            wallet = 'technical' if m.name == 'generatetoaddress' else 'S1'
            slots = {}
            if m.name in ('createwallet', 'unloadwallet'):
                slots = {'wallet_name': 'S1'}
            if m.name == 'loadwallet':
                slots = {'filename': 'S1'}
            if m.name == 'getblockhash':
                slots = {'height': 0}
            if m.name in ('getblock', 'getrawtransaction'):
                slots['blockhash'] = r.record['history'][-1]['blockhash']
            if m.name in ('getrawtransaction', 'gettxout'):
                slots['txid'] = r.record['outpoints'][0]['txid']
            if m.name == 'gettxout':
                slots['n'] = r.record['outpoints'][0]['vout']
            if m.name == 'getnewaddress':
                slots['label'] = 'S1_A1'
            if m.name == 'getaddressinfo':
                slots['address'] = r.record['addresses'][0]['address']
            if m.name == 'generatetoaddress':
                slots.update(nblocks=101, address='technical-target')
            if 'psbt' in m.template:
                slots['psbt'] = raw_psbt
            if 'hexstring' in m.template or 'rawtxs' in m.template:
                slots['rawtx'] = '02000000'
            yield context, role, '/wallet/' + wallet if m.route_kind == 'wallet' else '/', m.name, r, wallet, {'slots': slots}

    def test_t2_template_mutations(self):
        for context, role, route, name, r, wallet, binding in self.call_fixtures():
            r.record['context'] = context
            p = rpc.params_for(name, r, context, wallet, **binding)
            def check(value):
                return rpc.validate_call(context, role, route, name, value, r, wallet, **binding)
            self.assertEqual(check(p), p)
            for path, value in leaves(p):
                mutation = (not value) if type(value) is bool else (value + 1 if type(value) is int else value + 'x')
                with self.subTest(method=name, leaf=path), self.assertRaises(Refusal):
                    check(replace(p, path, mutation))
                if type(value) is int:
                    with self.subTest(method=name, boolean=path), self.assertRaises(Refusal):
                        check(replace(p, path, True))
            for path, container in containers(p):
                mutation = dict(container, inserted=0) if type(container) is dict else container + [0]
                with self.subTest(method=name, insertion=path), self.assertRaises(Refusal):
                    check(replace(p, path, mutation))
            with self.subTest(method=name, positional=True), self.assertRaises(Refusal):
                check(list(p.values()))
            for bad in ('/wallet/S2', '/wallet/%53%31', '/wallet/S1/', '//', '/%2f'):
                with self.subTest(method=name, route=bad), self.assertRaises(Refusal):
                    rpc.validate_call(context, role, bad, name, p, r, wallet, **binding)

    def test_t2_envelope(self):
        self.assertEqual(envelope.request_object(1, 'stop', {}), {'jsonrpc': '2.0', 'id': 1, 'method': 'stop', 'params': {}})
        for identifier, params in ((None, {}), (True, {}), (1, []), (1, [{}])):
            with self.assertRaises(Refusal):
                envelope.request_object(identifier, 'stop', params)
        psbt_text = vector('t4_psbt')['normalization'][0]['psbt_b64']
        good = ('{"jsonrpc":"2.0","id":1,"result":{"psbt":"' + psbt_text + '","fee":0.00000110,"changepos":-1}}').encode()
        self.assertEqual(envelope.classify_funding(good).status, 'PROPOSAL')
        self.assertEqual(envelope.classify_funding(good).fee_sats, 110)
        bads = [good.replace(b'"id":1', b'"id":1,"id":1'), good.replace(b'"id":1', b'"id":2'), good.replace(b'0.00000110', b'0.000001101'), good.replace(b'0.00000110', b'NaN'), good.replace(b'0.00000110', b'Infinity'), good.replace(b'0.00000110', b'-Infinity'), good[:-1] + b',"error":{"code":-1,"message":"x"}}', b'{"jsonrpc":"2.0","id":1,"result":null}', b'{"jsonrpc":"2.0","id":1,"result":null,"error":null}', b'{"jsonrpc":"2.0","id":1,"error":{"code":-6,"message":"Insufficient funds"}}', b'{}', b'[]', b'\xff', b'{', good[:-1] + b',"extra":0}']
        for raw in bads:
            with self.subTest(raw=raw[:90]):
                self.assertEqual(envelope.classify_funding(raw).status, 'UNRESOLVED')
        for raw in bads[:5]:
            with self.subTest(strict=raw[:90]):
                if b'0.000001101' not in raw:
                    with self.assertRaises(Refusal):
                        envelope.parse_response(raw, 1)
        with self.assertRaises(Refusal):
            envelope.amount_sats(Decimal('0.000000001'))

    def test_t3_vector_and_sets(self):
        self.assertEqual(keys.digest('paper01_o9_selection_v1', {'b': 1, 'a': ['x']}), 'e061ea0190f41aaf9416f1310db2226b583d8539e9386f6c814f419bf20d2cb2')
        r = key_registry()
        t = catalogue.templates()[2]
        first = keys.selection_key(r, t)
        r.record['outpoints'].reverse()
        r.record['addresses'].reverse()
        self.assertEqual(first, keys.selection_key(r, t))
        exact = catalogue.exact_d('S1-c1', 'I1')
        coins = r.record['outpoints']
        exact = catalogue.bind_exact_d(exact, catalogue.DOutcome(keys.selection_key(r, exact), 'automatic', True, [c['logical'] for c in coins]), r).template
        self.assertEqual(keys.construction_key(r, exact, coins), keys.construction_key(r, exact, list(reversed(coins))))
        with self.assertRaises(Refusal):
            keys.construction_key(r, exact, coins[:1])
        for record in (keys.state_record(r), keys.selection_record(r, t)):
            self.assertNotIn('namespace', json.dumps(record))
        for kind in ('selection', 'construction'):
            self.assertEqual(keys.lookup(kind, first), (keys.NAMESPACE, kind, first))
            with self.assertRaises(Refusal):
                keys.lookup(kind, first, 'another')

    def test_t3_fields(self):
        r = key_registry()
        t = catalogue.templates()[2]
        original = keys.selection_key(r, t)
        paths = [p for p, _ in leaves(r.record) if p[0] in ('tip', 'history', 'wallet_flags', 'effective_settings') and p[-1] != 'blockhash']
        paths += [('outpoints', 0, k) for k in r.record['outpoints'][0] if k not in ('logical', 'origin_height')]
        paths += [('addresses', 0, k) for k in ('address', 'script_hex', 'owner', 'purpose')]
        paths += [('intents', 0, k) for k in ('amount_sats', 'change_position')]
        for path in paths:
            value = r.record
            for part in path:
                value = value[part]
            changed = not value if type(value) is bool else (value + 1 if type(value) is int else value + '0')
            if path[-1] == 'txid':
                changed = 'a' + value[1:]
            if path[-1] == 'owner':
                changed = 'S2'
            if path[-1] == 'purpose':
                changed = 'technical'
            with self.subTest(path=path):
                other = Registry.from_dict(replace(r.record, path, changed))
                self.assertNotEqual(keys.selection_key(other, t), original)
        # Every structured subfield of the derived selection record is encoded.
        selected = keys.selection_record(r, t)
        for path, value in leaves(selected):
            changed = not value if type(value) is bool else (value + 1 if type(value) is int else value + 'x')
            with self.subTest(encoded=path):
                self.assertNotEqual(keys.digest(keys.DOMAINS[1], replace(selected, path, changed)), original)

    def test_t3_closed_schema(self):
        r, t = key_registry(), catalogue.templates()[2]
        keys.selection_key(r, t)
        excluded = ('pid', 'start_time', 'namespace_inode', 'credential_reference', 'attempt_id', 'draw_id', 'clock', 'restoration_id', 'wallet_database_bytes', 'arm', 'technique', 'model_response', 'run_id', 'namespace', 'context_name', 'clock_values')
        for field in excluded:
            with self.subTest(field=field), self.assertRaises(Refusal):
                keys.selection_key(Registry.from_dict(dict(r.record, **{field: 'injected'})), t)
        for path in (('mempool_size',), ('addresses', 0, 'purpose')):
            value = 1 if path[0] == 'mempool_size' else 'arbitrary-label'
            with self.assertRaises(Refusal):
                keys.selection_key(Registry.from_dict(replace(r.record, path, value)), t)

    def test_t8_ast(self):
        package = Path(__file__).parents[1] / 'paper01_runtime'
        allowed = {'base64', 'dataclasses', 'decimal', 'enum', 'hashlib', 'json', 're', 'typing', 'paper01_runtime'}
        forbidden = {'eval', 'exec', '__import__', 'open', 'importlib'}
        for path in sorted(package.glob('*.py')):
            with self.subTest(module=path.name):
                tree = ast.parse(path.read_text())
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for name in node.names:
                            self.assertIn(name.name.split('.')[0], allowed)
                    if isinstance(node, ast.ImportFrom) and node.level == 0:
                        self.assertIn(node.module.split('.')[0], allowed)
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                        self.assertNotIn(node.func.id, forbidden)
                    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                        self.assertNotIn(node.value.id, ('os', 'importlib'))
                self.check_module_state(tree)

    def test_c7_conservation(self):
        v = vector('t6_funded')['vectors'][0]
        r = registry(v['registry'])
        n = psbt.normalize(v['psbt_b64'])
        request = funded.Request(v['intent_id'], v['mode'], v['request_params'])
        self.assertTrue(funded.validate_funded(request, r, 1, n, 110, -1).passed)
        tx = n.parsed.tx
        changed = psbt.Transaction(tx.version, tx.inputs, (psbt.Output(20000, tx.outputs[0].script_hex),), tx.locktime)
        globals_ = tuple((k, psbt.encode_tx(changed) if k == b'\x00' else val) for k, val in n.parsed.global_map)
        encoded = b'psbt\xff' + psbt.encode_map(globals_) + b''.join(psbt.encode_map(m) for m in n.parsed.input_maps + n.parsed.output_maps)
        other = psbt.normalize(base64.b64encode(encoded).decode())
        result = funded.validate_funded(request, r, 1, other, -9890, -1)
        self.assertFalse(result.passed)
        self.assertIn('conservation', result.failures)

    def test_c6_missing_structure(self):
        from paper01_runtime.eligibility import validate
        v = vector('t5_eligibility')['vectors'][0]
        base = registry(v['registry'])
        self.assertEqual(validate(base, v['wallet'], v['declared_set'], v['submitted_set'], v['observation']).status, 'ELIGIBLE')
        for name in ('tip', 'addresses', 'outpoints', 'wallet_flags'):
            r = Registry.from_dict(base.record)
            del r.record[name]
            with self.subTest(missing=name):
                self.assertEqual(validate(r, v['wallet'], v['declared_set'], v['submitted_set'], v['observation']).status, 'UNRESOLVED_VALIDATION')
        for parent, name in (('tip', 'height'), ('wallet_flags', 'descriptors')):
            r = Registry.from_dict(base.record)
            del r.record[parent][name]
            with self.subTest(missing=(parent, name)):
                self.assertEqual(validate(r, v['wallet'], v['declared_set'], v['submitted_set'], v['observation']).status, 'UNRESOLVED_VALIDATION')

    def test_c2_context_binding(self):
        r = registry('S1-c1')
        params = rpc.funding_params(r, 'I1', 'automatic')
        rpc.validate_call('S1-c1', 'QUOTE', '/wallet/S1', 'walletcreatefundedpsbt', params, r, 'S1', intent_id='I1')
        with self.assertRaises(Refusal):
            rpc.validate_call('S2-c1', 'QUOTE', '/wallet/S2', 'walletcreatefundedpsbt', params, r, 'S2', intent_id='I1')


    def check_module_state(self, tree):
        def visit(node):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                for expression in getattr(node, 'decorator_list', ()):
                    visit(expression)
                for expression in node.args.defaults:
                    visit(expression)
                for expression in node.args.kw_defaults:
                    if expression is not None:
                        visit(expression)
                return
            self.assertFalse(isinstance(node, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                self.assertNotIn(node.func.id, ('dict', 'list', 'set', 'bytearray'))
            if isinstance(node, ast.Attribute) and isinstance(node.ctx, (ast.Store, ast.Del)):
                self.fail('module attribute assignment')
            for child in ast.iter_child_nodes(node):
                visit(child)
        visit(tree)

    def test_x6_ast_controls(self):
        self.check_module_state(ast.parse('CACHE = (1, 2)'))
        for text in ('CACHE = dict()', 'CACHE = (list(),)', 'CACHE = set()', 'CACHE = bytearray()', 'CACHE = (x for x in ())', 'CACHE = tuple([x for x in ()])', 'module.CACHE = ()', 'if True: module.CACHE = ()'):
            with self.subTest(source=text), self.assertRaises(AssertionError):
                self.check_module_state(ast.parse(text))
        for text in (
            'def f(c=dict()): pass',
            'def f(*, c=[]): pass',
            'lambda c=set(): c',
            'class C:\n    CACHE = list()',
            'class C:\n    class Nested:\n        CACHE = dict()',
            '@decorate(list())\ndef f(): pass',
            'async def f(c=bytearray()): pass',
            'lambda *, c={}: c',
            '@decorate([])\nclass C: pass',
            'class C(base(list())): pass',
            'class C(metaclass=meta(dict())): pass',
            'class C:\n    def f(c=set()): pass',
            'class C:\n    module.CACHE = ()',
            'class C:\n    del module.CACHE',
        ):
            with self.subTest(source=text), self.assertRaises(AssertionError):
                self.check_module_state(ast.parse(text))
        for text in (
            'def f(c=()): pass',
            'lambda c=0: c',
            'class C:\n    X = 1',
            'def f():\n    return dict()',
            'lambda: dict()',
            'class C:\n    def f():\n        return dict()',
        ):
            with self.subTest(source=text):
                self.check_module_state(ast.parse(text))
