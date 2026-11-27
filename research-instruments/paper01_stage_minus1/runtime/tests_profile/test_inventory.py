"""DA13 pins paths only. Digests are computed from the current code at test time."""
import ast
import unittest
from pathlib import Path
from paper01_durable.common import code_digest, digest

INVENTORY = (
    'paper01_durable/__init__.py', 'paper01_durable/clock.py', 'paper01_durable/common.py',
    'paper01_durable/derive.py', 'paper01_durable/derive_signing.py', 'paper01_durable/journal.py', 'paper01_durable/ledger.py',
    'paper01_durable/profile.py', 'paper01_durable/recovery.py', 'paper01_durable/seals.py', 'paper01_durable/store.py',
    'paper01_runtime/__init__.py', 'paper01_runtime/catalogue.py', 'paper01_runtime/eligibility.py',
    'paper01_runtime/envelope.py', 'paper01_runtime/funded.py', 'paper01_runtime/inventory.py',
    'paper01_runtime/keys.py', 'paper01_runtime/psbt.py', 'paper01_runtime/records.py', 'paper01_runtime/rpc_contract.py')


class InventoryTests(unittest.TestCase):
    def test_da13_inventory(self):
        root = Path(__file__).parent.parent
        actual = sorted(str(p.relative_to(root)) for directory in ('paper01_runtime', 'paper01_durable') for p in (root / directory).rglob('*.py') if '__pycache__' not in p.parts)
        self.assertEqual(actual, list(INVENTORY))
        rows = [(name, digest((root / name).read_bytes())) for name in actual]
        self.assertEqual(code_digest(rows), code_digest(list(reversed(rows))))
        self.assertEqual(len(code_digest(rows)), 64)

    def test_pure_imports(self):
        root = Path(__file__).parent.parent
        allowed = {'base64', 'dataclasses', 'hashlib', 'json', 'typing', 'paper01_runtime', 'paper01_durable'}
        for filename in ('derive.py', 'profile.py'):
            with self.subTest(id=filename):
                tree = ast.parse((root / 'paper01_durable' / filename).read_text())
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        self.assertTrue(all(alias.name.split('.')[0] in allowed for alias in node.names))
                    if isinstance(node, ast.ImportFrom) and node.level == 0:
                        self.assertIn(node.module.split('.')[0], allowed)
