"""Closed imports, seal validation, catalogue boundaries and semantic corruption."""
import ast
import copy
import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from paper01_durable import Refused, recover
from paper01_durable.common import enc, JOURNAL_TAG
from paper01_durable.journal import frame, read_frames, MAX_FRAME
from paper01_runtime.catalogue import Template, check_identity
from tests_durable.helpers import fixture, replay_to, arguments, stage, tree_bytes, RUNTIME
from tests_durable.test_store import fresh


class RuleTests(unittest.TestCase):
    def test_ast_rules(self):
        allowed = {'base64', 'dataclasses', 'errno', 'fcntl', 'hashlib', 'json', 'os', 'stat', 'threading', 'typing', 'paper01_runtime', 'paper01_durable'}
        os_ok = {'open', 'close', 'read', 'write', 'fsync', 'fstat', 'fchmod', 'mkdir', 'listdir', 'stat', 'posix_fallocate', 'lseek', 'getuid'}
        forbidden = {'open', 'eval', 'exec', '__import__', 'compile', 'importlib', 'breakpoint', 'input'}
        for path in sorted((RUNTIME/'paper01_durable').glob('*.py')):
            with self.subTest(module=path.name):
                tree = ast.parse(path.read_text())
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        self.assertTrue(all(n.name.split('.')[0] in allowed for n in node.names))
                    if isinstance(node, ast.ImportFrom) and not node.level:
                        self.assertIn(node.module.split('.')[0], allowed)
                        if node.module == 'os':
                            self.assertTrue(all(n.name in os_ok or n.name.startswith(('O_', 'SEEK_')) for n in node.names))
                        if node.module == 'fcntl':
                            self.assertTrue(all(n.name == 'flock' or n.name.startswith('LOCK_') for n in node.names))
                    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                        if node.value.id == 'os':
                            self.assertTrue(node.attr in os_ok or node.attr.startswith(('O_', 'SEEK_')), node.attr)
                        if node.value.id == 'fcntl':
                            self.assertTrue(node.attr == 'flock' or node.attr.startswith('LOCK_'))
                    if isinstance(node, ast.Name):
                        self.assertNotIn(node.id, forbidden)
        # The digest preimage enumerates all modules, including __init__.py.
        pairs = [[p.relative_to(RUNTIME).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest()]
                 for directory in ('paper01_runtime', 'paper01_durable') for p in (RUNTIME/directory).glob('*.py')]
        from paper01_durable.common import code_digest
        expected = hashlib.sha256(enc('paper01_o9_code_v1', sorted(pairs))).hexdigest()
        self.assertEqual(code_digest(pairs), expected)
        self.assertEqual(code_digest(list(reversed(pairs))), expected)

    def test_seal_rules(self):
        content = {'registry': fixture('e2e')['registries']['S1-c10'], 'tip_time': fixture('e2e')['tip_time']}
        for defect in ('missing_tip', 'bad_tip', 'bad_registry', 'bad_context', 'extra_field'):
            with self.subTest(defect=defect), tempfile.TemporaryDirectory(prefix='durable-') as d:
                store, clock = fresh(Path(d))
                try:
                    bad = copy.deepcopy(content)
                    if defect == 'missing_tip':
                        del bad['tip_time']
                    elif defect == 'bad_tip':
                        bad['tip_time'] = True
                    elif defect == 'bad_registry':
                        bad['registry']['excluded'] = 0
                    elif defect == 'bad_context':
                        bad['registry']['context'] = 'S1-c1'
                    else:
                        bad['extra'] = 0
                    before = tree_bytes(Path(d))
                    with self.assertRaises(Refused) as caught:
                        store.seal('context_registry', 'S1-c10', bad)
                    self.assertEqual(caught.exception.code, 'SEAL_FORM')
                    self.assertEqual(tree_bytes(Path(d)), before)
                finally:
                    store.release()
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            store, clock = fresh(Path(d))
            try:
                store.seal('context_registry', 'S1-c10', content)
                before = tree_bytes(Path(d))
                with self.assertRaises(Refused) as caught:
                    store.seal('context_registry', 'S1-c10', content)
                self.assertEqual(caught.exception.code, 'CONSUMED')
                self.assertEqual(tree_bytes(Path(d)), before)
            finally:
                store.release()

    def test_catalogue_and_triple_consumption(self):
        t = Template('S1', 'c10', 'I1', 'exact', ('u2',))
        self.assertEqual(check_identity(t), t)
        rows = fixture('admission')['rows']
        self.assertTrue(any(r['expect'].get('refused') == 'CATALOGUE' for r in rows))
        # A non-X_D key must be refused when its derived triple was consumed.
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            store, clock, dispatcher = replay_to(Path(d), 'E014')
            try:
                template = next(t['args']['template'] for t in fixture('e2e')['steps'] if t['op'] == 'begin_funding')
                _, triple, _ = store._derive(template, None)
                store.triples[enc(JOURNAL_TAG, triple)] = 999  # labelled consumed-triple injection
                with self.assertRaises(Refused) as caught:
                    store.begin_funding(template)
                self.assertEqual(caught.exception.code, 'CONSUMED')
            finally:
                store.release()

    def test_unknown_and_zero_frames(self):
        body = enc(JOURNAL_TAG, {'seq': 0, 'type': 'UNKNOWN'})
        raw = b'P9J1' + len(body).to_bytes(4, 'big') + body + hashlib.sha256(bytes(32)+body).digest()
        self.assertEqual(read_frames(raw)[2], 0)
        raw = b'P9J1' + bytes(4) + hashlib.sha256(bytes(32)).digest()
        self.assertEqual(read_frames(raw)[2], 0)

    def test_many_unresolved(self):
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            store, clock = fresh(Path(d))
            try:
                for i in range(100):
                    store.begin_read('preparation', None, 'decodepsbt', '1'*64)
            finally:
                store.release()
            report = recover(d)
            expected = dict(counters={'funding': 0, 'signing': 0}, keys=[], slots=[],
                attempts=[[i, 'read', 'DERIVED_UNRESOLVED'] for i in range(1, 101)],
                seals=[], orphans=[], damage=None)
            self.assertEqual(report['result'], expected)
            body = report['appended']['body']
            self.assertEqual(body['counts'], {'attempts_unresolved': 100, 'signing_incomplete': 0, 'orphans': 0})
            self.assertLessEqual(len(bytes.fromhex(report['appended']['hex'])), MAX_FRAME)
            before = tree_bytes(Path(d))
            self.assertIsNone(recover(d)['appended'])
            self.assertEqual(tree_bytes(Path(d)), before)

    def test_stop_and_closed_states(self):
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            store, clock = fresh(Path(d))
            try:
                # A stray byte at the next append position is a real integrity stop.
                fd = store.fds['dispatch.log']
                os.lseek(fd, store.ends['dispatch.log'], os.SEEK_SET)
                os.write(fd, b'x')
                os.fsync(fd)
                with self.assertRaises(Refused) as caught:
                    store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                self.assertEqual(caught.exception.code, 'INTEGRITY_FAILURE')
                self.assertEqual(store.stop_reason, 'INTEGRITY_FAILURE')
                self.assertFalse(store.intents)
            finally:
                store.release()
            before = tree_bytes(Path(d))
            self.assertEqual(recover(d)['status'], 'INTEGRITY_FAILURE')
            self.assertEqual(recover(d)['status'], 'INTEGRITY_FAILURE')
            self.assertEqual(tree_bytes(Path(d)), before)
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            store, clock = fresh(Path(d))
            try:
                seq = store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                with self.assertRaises(Refused) as caught:
                    store.close()
                self.assertEqual(caught.exception.code, 'IN_FLIGHT')
                store.complete(seq, 'OK')
                store.close()
                before = tree_bytes(Path(d))
                for call in (lambda: store.close(), lambda: store.write_sanitized(b'x'), lambda: store.complete(seq, 'OK'), lambda: store.begin_read('preparation', None, 'decodepsbt', '1'*64)):
                    with self.assertRaises(Refused) as caught:
                        call()
                    self.assertEqual(caught.exception.code, 'STORE_STATE')
                self.assertEqual(tree_bytes(Path(d)), before)
            finally:
                store.release()

    def test_intent_after_stop_no_recovery(self):
        """A valid frame is still illegal after STOP, and must remain untouched."""
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            root = Path(d)
            store, clock = fresh(root)
            try:
                anchor = fixture('e2e')['open_record']['anchor']
                clock.fixed = (anchor['wall_ns'] - 1, anchor['mono_ns'])
                with self.assertRaises(Refused) as caught:
                    store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                self.assertEqual(caught.exception.code, 'CLOCK_FAILURE')
                self.assertEqual(store.state, 'STOPPED')
                self.assertEqual(store.frames[-1]['type'], 'STOP')
                with self.assertRaises(Refused) as caught:
                    store.begin_read('preparation', None, 'decodepsbt', '1'*64)
                self.assertEqual(caught.exception.code, 'STORE_STATE')
                # Reuse a pre-code, otherwise legitimate preparation-read body.
                # Its seq follows STOP across the two journal files.
                body = copy.deepcopy(next(row['body'] for row in fixture('e2e')['frames']
                    if row['body']['type'] == 'INTENT' and row['body']['kind'] == 'read'
                    and row['body']['context'] == 'preparation'))
                body['seq'] = store.seq
                offset = store.ends['dispatch.log']
                raw = frame(body, store.hashes['dispatch.log'])
                fd = store.fds['dispatch.log']
                os.lseek(fd, offset, os.SEEK_SET)
                written = 0
                while written < len(raw):
                    size = os.write(fd, raw[written:])
                    self.assertGreater(size, 0)
                    written += size
                os.fsync(fd)
            finally:
                store.release()
            before = tree_bytes(root)
            rows, end, damage = read_frames(before['journal/dispatch.log'])
            self.assertIsNone(damage)
            self.assertEqual([row[1]['type'] for row in rows], ['OPEN', 'INTENT'])
            self.assertEqual(rows[-1][1], body)
            expected = {'status': 'INTEGRITY_FAILURE',
                        'damage': {'file': 'dispatch.log', 'offset': offset}}
            self.assertEqual(recover(d), expected)
            self.assertEqual(tree_bytes(root), before)
            self.assertEqual(recover(d), expected)
            self.assertEqual(tree_bytes(root), before)
