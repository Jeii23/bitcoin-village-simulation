import json
import os
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from paper01_durable.common import ATTESTATION_TAG, decode
from paper01_durable.derive import ATT_FIELDS, canon
from paper01_durable.seals import SLOTS
from paper01_live import CoreManager, LiveRefusal
from paper01_live.attestation import detect_fs_model, verify_live_process
from paper01_live.core_process import tree_digest
from paper01_live.live_runner import BITCOIND
from paper01_runtime.envelope import request_object


class Isolation(unittest.TestCase):
    def setUp(self):
        self.assertNotEqual(os.getuid(), 0)
        self.assertTrue(BITCOIND.is_file())

    def manager(self):
        manager = CoreManager(BITCOIND)
        self.addCleanup(self.cleanup_manager, manager)
        return manager

    def cleanup_manager(self, manager):
        if manager.root.exists():
            manager.cleanup()

    def refused(self, code, fn, *args):
        with self.assertRaises(LiveRefusal) as refusal:
            fn(*args)
        self.assertEqual(refusal.exception.code, code)

    def test_binary_and_work_root_refusals_precede_launch(self):
        with TemporaryDirectory() as temp, patch('paper01_live.core_process.subprocess.Popen') as popen:
            root = Path(temp)
            fake = root / 'fake'
            fake.write_bytes(b'not Core')
            fake.chmod(0o700)
            self.refused('BINARY_HASH', CoreManager, fake, root / 'uncreated')
            self.assertFalse((root / 'uncreated').exists())
            self.refused('WORK_ROOT', CoreManager, BITCOIND, root)
            link = root / 'link'
            link.symlink_to(root / 'absent')
            self.refused('WORK_ROOT', CoreManager, BITCOIND, link)
            self.assertEqual(set(root.iterdir()), {fake, link})
            popen.assert_not_called()

    def test_occupied_ipv4_and_ipv6_port_receive_no_bytes(self):
        for family, ip in ((socket.AF_INET, '127.0.0.1'), (socket.AF_INET6, '::1')):
            with self.subTest(ip=ip), socket.socket(family, socket.SOCK_STREAM) as server:
                server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                server.bind((ip, 19443))
                server.listen()
                server.setblocking(False)
                manager = self.manager()
                self.refused('PORT_BUSY', manager.start_preparation)
                self.assertIsNone(manager.proc)
                self.assertEqual(manager.launches, [])
                self.assertEqual(manager.probe_raw_trace, [])
                with self.assertRaises(BlockingIOError):
                    server.accept()
                manager.cleanup()

    def probe(self, manager, role, method=None, *, params=None, batch=None, override=None):
        _, user, pw = manager.auth[role]
        if override is not None:
            user, pw = override
        request = batch if batch is not None else request_object(99, method, params or {})
        return manager.transport.probe_raw(user, pw, '/', canon(request), identity_check=manager._identity)

    def test_attestation_auth_and_server_whitelists(self):
        manager = self.manager()
        manager.start_preparation()
        first = manager.attest('preparation', 0)
        self.assertEqual(manager.attest('preparation', 0), first)
        att = decode(ATTESTATION_TAG, first)
        self.assertEqual(set(att), set(ATT_FIELDS))
        self.assertIs(type(att['datadir_lock_inode']), int)
        self.assertGreater(att['datadir_lock_inode'], 0)
        self.assertEqual(att['socket_owner_uid'], os.getuid())
        self.assertEqual(manager.launches[0]['owned_listeners'], ['127.0.0.1:19443'])
        self.assertEqual(att['pid_ns_inode'], Path('/proc/self/ns/pid').stat().st_ino)
        self.assertEqual(att['net_ns_inode'], Path('/proc/self/ns/net').stat().st_ino)
        self.assertEqual(manager.launches[0]['network'], dict(
            version=300300, networkactive=False, connections=0))
        core, _ = manager._paths('preparation')
        self.refused('PID_REUSE', verify_live_process, manager.proc.pid, core, manager.exe_sha256,
                     att['pid_start_ticks'] + 1)
        self.assertFalse((core / 'regtest/.cookie').exists())
        for auth in (('unknown', 'invalid'), ('paper01_preparer', 'invalid'),
                     (None, None), ('__cookie__', 'invalid')):
            self.assertEqual(self.probe(manager, 'PREP', 'getnetworkinfo', override=auth)[0], 401)
        self.assertEqual(self.probe(manager, 'LIFE', 'getrawtransaction')[0], 403)
        batch = [request_object(0, 'getnetworkinfo', {}), request_object(1, 'getrawtransaction', {})]
        self.assertEqual(self.probe(manager, 'LIFE', batch=batch)[0], 403)
        status, raw = self.probe(manager, 'PREP', 'getblockhash', params={'height': -1})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)['error']['code'], -8)
        manager.stop()
        self.assertTrue(manager.launches[0]['clean_shutdown'])

    def test_nonroot_offline_freeze_restore_and_runtime_denials(self):
        manager = self.manager()
        manager.start_preparation()
        for name in ('technical', 'S1', 'S2', 'S3', 'S4'):
            status, raw = self.probe(manager, 'PREP', 'createwallet',
                                     params=dict(wallet_name=name, load_on_startup=False))
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(raw)['result']['name'], name)
        status, raw = self.probe(manager, 'PREP', 'getnewaddress')
        # Root routing is ambiguous with five wallets. Mine through the technical wallet.
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)['error']['code'], -19)
        address = manager._ready_call('getnewaddress', manager.deadline, route='/wallet/technical',
                                      params={'address_type': 'bech32'})
        blocks = manager._ready_call('generatetoaddress', manager.deadline,
                                    params=dict(nblocks=102, address=address))
        manager.prepare_quote('S1-c10')
        self.assertEqual(manager.tip_hash, blocks[-1])
        self.assertEqual(manager.frozen_digests['S1'], tree_digest(manager.frozen / 'S1'))
        _, wallets = manager._paths('S1-c10')
        self.assertEqual(os.listdir(wallets), ['S1'])
        self.assertEqual(wallets.stat().st_mode & 0o777, 0o700)
        self.assertEqual((wallets / 'S1/wallet.dat').stat().st_mode & 0o777, 0o600)
        self.assertEqual((manager.frozen / 'S1/wallets/S1/wallet.dat').stat().st_mode & 0o777, 0o400)
        status, raw = self.probe(manager, 'QUOTE', 'loadwallet',
                                 params=dict(filename='S2', load_on_startup=False))
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)['error']['code'], -18)
        for method in ('walletprocesspsbt', 'createwallet'):
            self.assertEqual(self.probe(manager, 'QUOTE', method)[0], 403)

        manager.prepare_clone(SLOTS[1])
        self.assertEqual(json.loads(self.probe(manager, 'VALID', 'listwallets')[1])['result'], [])
        for method in ('sendrawtransaction', 'generatetoaddress'):
            self.assertEqual(self.probe(manager, 'VALID', method)[0], 403)
        first = manager.auth['VALID']
        manager.prepare_clone(SLOTS[2])
        second = manager.auth['VALID']
        self.assertEqual(first[:2], second[:2])
        self.assertNotEqual(first[2], second[2])
        self.assertEqual(self.probe(manager, 'VALID', 'listwallets', override=first[1:])[0], 401)
        self.assertEqual(len(manager.passwords), len(set(manager.passwords)))
        self.assertTrue(manager.verify_frozen_unchanged())

        original = manager.frozen / 'S4/wallets/S4/wallet.dat'
        original.chmod(0o600)
        with original.open('ab') as file:
            file.write(b'tampered')
        original.chmod(0o400)
        self.refused('SNAPSHOT_MISMATCH', manager.prepare_clone, SLOTS[3])
        self.assertIsNone(manager.proc)
        self.assertEqual(len(manager.launches), 4)
        manager.cleanup()
        self.assertFalse(manager.root.exists())

    def test_unclean_shutdown_cannot_freeze(self):
        manager = self.manager()
        manager.start_preparation()
        manager.proc.kill()
        manager.proc.wait()
        self.refused('UNCLEAN_SHUTDOWN', manager.stop)
        self.refused('UNCLEAN_SHUTDOWN', manager.freeze_preparation, '0' * 64)
        self.assertFalse(manager.launches[0]['clean_shutdown'])

    def test_fs_detection(self):
        self.assertEqual(detect_fs_model('/dev/shm'), 'tmpfs')
        unsupported = next(
            (Path(parts[1]) for line in Path('/proc/mounts').read_text().splitlines()
             if len(parts := line.split()) >= 3
             and parts[2] not in ('ext4', 'xfs', 'tmpfs')
             and parts[1].startswith('/') and '\\' not in parts[1]
             and Path(parts[1]).is_dir()),
            None,
        )
        if unsupported is None:
            self.skipTest('No unsupported filesystem mount available on host')
        self.refused('FS_MODEL', detect_fs_model, unsupported)
