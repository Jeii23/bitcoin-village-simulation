"""Checkpoint B: offline domain execution and wallet-neutral authority."""

import ast
import builtins
import io
from pathlib import Path
import socket
import sqlite3
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/unit'))
from test_phase05_repository import test_run, execution_inputs, isolated_root
from test_phase05_visibility_evidence import closed_fixture

from bitcoin_village.domain import event_schemas as s
from bitcoin_village.engine.writer import EngineWriter
from bitcoin_village.persistence.canonical import canonical_json


def test_phase05_import_graph_has_no_gateway_wallet_or_behavior_runtime():
    for directory in ('domain', 'engine', 'persistence'):
        for path in (ROOT / 'src/bitcoin_village' / directory).glob('*.py'):
            tree = ast.parse(path.read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    names = [node.module or ''] + [alias.name for alias in node.names]
                elif isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                else:
                    continue
                assert not any(any(word in name.lower() for word in (
                    'bitcoin_gateway', 'actorwalletrepository', 'sparrow', 'electrum',
                    'wasabi', 'walletcontrolpolicy', 'wallet_policy', 'openrouter',
                    'economy', 'llm', 'subprocess',
                )) for name in names), path.name


def test_phase05_persistence_module_inventory_is_closed():
    assert {path.name for path in (ROOT / 'src/bitcoin_village/persistence').glob('*.py')} == {
        '__init__.py', 'canonical.py', 'database.py', 'migrations.py',
        'models.py', 'outbox.py', 'repository.py', 'snapshot.py',
    }


def test_closed_domain_executes_with_private_storage_and_network_access_forbidden(isolated_root, monkeypatch):
    imported = builtins.__import__
    file_open, io_open = builtins.open, io.open
    sql_connect = sqlite3.connect
    database_paths = []
    def reject_private_path(path):
        if isinstance(path, int):
            return
        value = str(path).lower()
        assert not any(marker in value for marker in (
            'phase-04', 'phase-04-private', 'actor-wallet', 'capability',
            '/var/lib/bitcoin', '/run/secrets',
        )), 'Phase 4 private access attempted'
    def guarded_import(name, *args, **kwargs):
        assert 'bitcoin_gateway' not in name, 'Phase 4 gateway import attempted'
        return imported(name, *args, **kwargs)
    def guarded_open(path, *args, **kwargs):
        reject_private_path(path)
        return file_open(path, *args, **kwargs)
    def guarded_io_open(path, *args, **kwargs):
        reject_private_path(path)
        return io_open(path, *args, **kwargs)
    def guarded_connect(path, *args, **kwargs):
        reject_private_path(path)
        assert 'phase-05/event-engine-v1.sqlite3' in str(path)
        database_paths.append(str(path))
        connection = sql_connect(path, *args, **kwargs)
        def authorize(action, arg1, arg2, database, trigger):
            assert action != sqlite3.SQLITE_ATTACH, 'Database attachment attempted'
            return sqlite3.SQLITE_OK
        connection.set_authorizer(authorize)
        return connection
    def no_network(*args, **kwargs):
        pytest.fail('Phase 5 domain attempted network/RPC access')
    monkeypatch.setattr(builtins, '__import__', guarded_import)
    monkeypatch.setattr(builtins, 'open', guarded_open)
    monkeypatch.setattr(io, 'open', guarded_io_open)
    monkeypatch.setattr(sqlite3, 'connect', guarded_connect)
    monkeypatch.setattr(socket, 'create_connection', no_network)
    monkeypatch.setattr(socket.socket, 'connect', no_network)
    run, live = test_run()
    with EngineWriter(run, live, **execution_inputs(run), create=True) as writer:
        closed_fixture(writer)
        assert writer.checkpoint.state.last_committed_sequence == 21
        raw = canonical_json([event.model_dump(mode='json') for event in writer._verified_events.values()])
        assert all(marker not in raw for marker in (b'capability', b'wallet_policy', b'psbt', b'sparrow'))
    assert database_paths


def test_wallet_container_identity_is_opaque_run_scoped_and_policy_neutral():
    containers = []
    for condition in (0, 1):
        run, live = test_run(condition=condition)
        try:
            actors = [live.principal('actor', ordinal) for ordinal in range(15)]
            refs = [live.wallet_container_ref(principal, ordinal) for principal in actors for ordinal in (0, 1)]
            assert len(set(refs)) == 30
            assert all(value.startswith('wallet_container_hmac256:') and len(value.split(':')[1]) == 64 for value in refs)
            assert refs[0] == live.wallet_container_ref(actors[0], 0)
            containers.append(set(refs))
            assert set(s.PrincipalV1.model_fields) == {'schema_version', 'run_id', 'principal_id', 'principal_kind', 'principal_ordinal'}
            assert all(principal.run_id == run.run_id for principal in actors)
        finally:
            live.close()
    assert containers[0].isdisjoint(containers[1])
