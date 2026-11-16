"""F2--F4: independently hashed histories, with paired legal controls."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from paper01_durable import recover
from tests_durable.helpers import fixture, tree_bytes


def history(root, bodies, payloads=None):
    e = fixture('e2e')
    for directory in ('journal', 'private', 'sanitized'):
        (root/directory).mkdir(mode=0o700)
    offsets, data = {}, {'dispatch.log': b'', 'failure.reserve': b''}
    hashes = {k: bytes(32) for k in data}
    names = {'private/open.json'}
    for b in bodies:
        name = 'failure.reserve' if b.get('type') in ('STOP', 'RECOVERY', 'CLOSE') else 'dispatch.log'
        raw = b'paper01_o9_journal_v1\x00' + json.dumps(b, sort_keys=True,
            separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')
        hashed = hashlib.sha256(hashes[name] + raw).digest()
        offsets[b['seq']] = {'file': name, 'offset': len(data[name])}
        data[name] += b'P9J1' + len(raw).to_bytes(4, 'big') + raw + hashed
        hashes[name] = hashed
        if type(b.get('name')) is str:
            names.add(b['name'])
    for name, size in (('dispatch.log', 15728640), ('failure.reserve', 1048576)):
        p = root/'journal'/name
        p.write_bytes(data[name] + bytes(size-len(data[name])))
        p.chmod(0o600)
    for name in names:
        value = e['payloads'].get(name)
        raw = bytes.fromhex(value['hex'] if type(value) is dict else value) if value else b''
        if payloads and name in payloads:
            raw = payloads[name]
        p = root/name
        p.write_bytes(raw)
        p.chmod(0o600)
    return offsets


def prefix(end):
    return copy.deepcopy([f['body'] for f in fixture('e2e')['frames'] if f['seq'] <= end])


def stop(seq, dispatch_seq, reason='FS_ERROR'):
    # history() fills its independently derived dispatch hash below in tests.
    return dict(seq=seq, type='STOP', reason=reason, detail=reason, evidence_sha256=None,
                last_dispatch_seq=dispatch_seq, last_dispatch_hash='0'*64)


class ReplayRepairTests(unittest.TestCase):
    def check_history(self, bodies, bad=None, payloads=None):
        with tempfile.TemporaryDirectory(prefix='durable-') as d:
            root = Path(d)
            offsets = history(root, bodies, payloads)
            before = tree_bytes(root)
            report = recover(d)
            if bad is None:
                self.assertIn(report['status'], ('RECOVERED', 'CLOSED'))
            else:
                self.assertEqual(report, dict(status='INTEGRITY_FAILURE', damage=offsets[bad]))
                self.assertEqual(tree_bytes(root), before)
            return report

    def test_recorded_clock(self):
        anchor = fixture('e2e')['open_record']['anchor']
        tolerance = fixture('e2e')['open_record']['tolerance_ns']
        for defect in ('wall', 'mono', 'drift', 'tip', 'reserve'):
            with self.subTest(defect=defect):
                end = 15 if defect == 'tip' else 1
                bodies = prefix(end)
                self.check_history(bodies)
                b = bodies[-1]
                if defect == 'wall':
                    b['wall_ns'] = anchor['wall_ns']-1
                elif defect == 'mono':
                    b['mono_ns'] = anchor['mono_ns']-1
                elif defect == 'drift':
                    b['wall_ns'] += tolerance+1
                elif defect == 'tip':
                    name = bodies[14]['name']
                    value = fixture('e2e')['payloads'][name]
                    raw = bytes.fromhex(value['hex'] if type(value) is dict else value)
                    content = json.loads(raw.split(b'\x00', 1)[1])
                    for stale in (False, True):
                        content['tip_time'] = b['wall_ns']//1000000000-86400+(0 if stale else 1)
                        raw = b'paper01_o9_seal_v1\x00'+json.dumps(content, sort_keys=True, separators=(',', ':')).encode()
                        bodies[14].update(size=len(raw), sha256=hashlib.sha256(raw).hexdigest())
                        self.check_history(bodies, end if stale else None, {name: raw})
                    continue
                else:
                    delta = 3599999999999
                    b.update(wall_ns=anchor['wall_ns']+delta, mono_ns=anchor['mono_ns']+delta)
                b['remaining_ns'] = anchor['mono_ns']+3600000000000-b['mono_ns']
                self.check_history(bodies, end)

    def test_outcome_clock_and_stop(self):
        bodies = prefix(2)
        anchor = fixture('e2e')['open_record']['anchor']
        bodies[-1]['wall_ns'] = anchor['wall_ns']-1
        # A durable OUTCOME before its STOP is a legitimate crash prefix.
        self.check_history(bodies)
        extra = copy.deepcopy(prefix(3)[-1])
        self.check_history(bodies+[extra], 3)
        # A STOP with the required reason is permitted; another completion after STOP is legal.
        for ending in ('stop', 'terminal'):
            legal = prefix(11 if ending == 'terminal' else 2)
            s = stop(12 if ending == 'terminal' else 3, legal[-1]['seq'])
            raw = b''
            previous = bytes(32)
            for b in legal:
                raw = b'paper01_o9_journal_v1\x00'+json.dumps(b, sort_keys=True, separators=(',', ':')).encode()
                previous = hashlib.sha256(previous+raw).digest()
            s['last_dispatch_hash'] = previous.hex()
            if ending == 'terminal':
                # STOP precedes the completion-generated TERMINAL (already in flight).
                o = dict(prefix(12)[-1], seq=13)
                o['name'] = 'private/out-13.json'
                payload = fixture('e2e')['payloads']['private/out-12.json']
                raw = bytes.fromhex(payload['hex'] if type(payload) is dict else payload)
                t = dict(prefix(13)[-1], seq=14, ref=13)
                self.check_history(legal+[s,o,t], payloads={'private/out-13.json': raw})
                t = dict(seq=14, type='TERMINAL', key='S1-c1 D no-change', triple=None,
                    bound_set=None, state='INCOMPLETE', reason='proposal_missing', ref=None)
                self.check_history(legal+[s,o,t], 14, {'private/out-13.json': raw})
            else:
                self.check_history(legal+[s])

    def test_manifest_close_sequence(self):
        bodies = prefix(137)
        self.check_history(bodies)
        self.check_history(bodies[:-1])  # valid manifest WRITE, no CLOSE
        # A correctly hashed intervening WRITE changes the snapshot and blocks CLOSE.
        extra = copy.deepcopy(bodies[-3])
        extra['seq'] = bodies[-1]['seq']
        extra['name'] = 'sanitized/s-%d.json' % extra['seq']
        close = dict(bodies[-1], seq=extra['seq']+1, last_dispatch_seq=extra['seq'])
        value = fixture('e2e')['payloads'][bodies[-3]['name']]
        raw = bytes.fromhex(value['hex'] if type(value) is dict else value)
        self.check_history(bodies[:-1]+[extra, close], extra['seq'], {extra['name']: raw})

    def test_outcome_metadata(self):
        base = prefix(2)
        for defect in ('hash_null', 'size_bool', 'size_negative', 'size_string', 'hash_bad', 'missing', 'oversize'):
            with self.subTest(defect=defect):
                self.check_history(base)
                bodies = copy.deepcopy(base)
                b = bodies[-1]
                payloads = None
                if defect == 'hash_null':
                    b.update(name=None, size=None, sha256='x')
                elif defect == 'size_bool': b['size'] = True
                elif defect == 'size_negative': b['size'] = -1
                elif defect == 'size_string': b['size'] = str(b['size'])
                elif defect == 'hash_bad': b['sha256'] = None
                elif defect == 'missing': b['name'] = 'private/out-999.json'
                else:
                    raw = b'x'*262145
                    b.update(size=len(raw), sha256=hashlib.sha256(raw).hexdigest())
                    payloads = {b['name']: raw}
                self.check_history(bodies, 2, payloads)
        for n in (None, 262145):
            bodies = copy.deepcopy(base)
            bodies[-1].update(name=None, size=n, sha256=None if n is None else 'a'*64)
            self.check_history(bodies)

    def test_malformed_bodies(self):
        for field, value, end in (('type', [], 1), ('type', {}, 1), ('context', [], 1),
                                 ('template', [], 17), ('key', {}, 17), ('attestation', [], 0)):
            with self.subTest(field=field, value=value, end=end):
                bodies = prefix(end)
                self.check_history(bodies)
                bodies[-1][field] = value
                self.check_history(bodies, end)

    def test_pending_stop_fresh_terminal(self):
        # G2: no signing TERMINAL obligation masks the pending-STOP defect.
        terminal = dict(seq=3, type='TERMINAL', key='S1-c1 D no-change',
            state='INCOMPLETE', reason='proposal_missing', triple=None, bound_set=None, ref=None)
        for stopped in (False, True):
            with self.subTest(stopped=stopped):
                bodies = prefix(2)
                if not stopped:
                    bodies[-1]['wall_ns'] = fixture('e2e')['open_record']['anchor']['wall_ns']-1
                else:
                    s = stop(3, 2)
                    previous = bytes(32)
                    for b in bodies:
                        raw = b'paper01_o9_journal_v1\x00'+json.dumps(b,
                            sort_keys=True, separators=(',', ':')).encode('ascii')
                        previous = hashlib.sha256(previous+raw).digest()
                    s['last_dispatch_hash'] = previous.hex()
                    bodies.append(s)
                self.check_history(bodies)  # legitimate crash prefix / STOP control
                bad_seq = 4 if stopped else 3
                self.check_history(bodies+[dict(terminal, seq=bad_seq)], bad_seq)
        # Removing the failed-clock OUTCOME makes this fresh TERMINAL legal.
        self.check_history(prefix(2)+[terminal])

    def test_numeric_replay_fields(self):
        # G3: independently hashed booleans must not alias integer 0/1.
        all_bodies = prefix(137)
        accept = next(b for b in all_bodies if b['type'] == 'ACCEPT')
        xd = next(b for b in all_bodies if b['type'] == 'INTENT' and b['d_outcome_seq'] is not None)
        cases = [(17, 'counter', True), (2, 'attempt', True),
                 (4, 'counter', True), (5, 'parent', True), (5, 'index', True),
                 (xd['seq'], 'd_outcome_seq', True), (13, 'ref', True),
                 (accept['seq'], 'outcome', True), (accept['seq'], 'generation', True)]
        for end, field, value in cases:
            with self.subTest(end=end, field=field):
                bodies = prefix(end)
                self.check_history(bodies)
                bodies[-1][field] = value
                self.check_history(bodies, end)
        for field in ('funding', 'signing', 'last_dispatch_seq', 'last_failure_seq'):
            for value in (True, False):
                with self.subTest(kind='CLOSE', field=field, value=value):
                    bodies = prefix(137)
                    self.check_history(bodies)
                    bodies[-1][field] = value
                    self.check_history(bodies, 137)
        # Make each recovery count equal to 1 in a valid control before using true.
        for field in ('attempts_unresolved', 'signing_incomplete', 'orphans'):
            with self.subTest(kind='RECOVERY', field=field), tempfile.TemporaryDirectory(prefix='durable-') as d:
                root = Path(d)
                bodies = prefix(4 if field == 'signing_incomplete' else 1 if field == 'attempts_unresolved' else 2)
                history(root, bodies)
                payloads = None
                if field == 'orphans':
                    (root/'sanitized/s-99.json').write_bytes(b'orphan')
                    (root/'sanitized/s-99.json').chmod(0o600)
                    payloads = {'sanitized/s-99.json': b'orphan'}
                report = recover(d)
                self.assertEqual(report['status'], 'RECOVERED')
                b = report['appended']['body']
                self.assertEqual(b['counts'][field], 1)
                if payloads:
                    # history() includes names referenced in frames; the orphan
                    # must be staged independently for each recovery history.
                    def check_orphan(body, bad):
                        with tempfile.TemporaryDirectory(prefix='durable-') as target:
                            r = Path(target)
                            offsets = history(r, bodies+[body])
                            p = r/'sanitized/s-99.json'
                            p.write_bytes(b'orphan')
                            p.chmod(0o600)
                            before = tree_bytes(r)
                            result = recover(target)
                            if bad:
                                self.assertEqual(result, dict(status='INTEGRITY_FAILURE', damage=offsets[body['seq']]))
                                self.assertEqual(tree_bytes(r), before)
                            else:
                                self.assertEqual(result['status'], 'RECOVERED')
                    check_orphan(b, False)
                    b['counts'][field] = True
                    check_orphan(b, True)
                else:
                    self.check_history(bodies+[b])
                    b['counts'][field] = True
                    self.check_history(bodies+[b], b['seq'])

    def test_zero_close_counters_and_stop_reference(self):
        # G3: these booleans are numerically equal to the expected 0/1 values,
        # so refusal cannot be explained by an unrelated equality mismatch.
        manifest = dict(counters={'funding': 0, 'signing': 0},
            last_seq={'dispatch.log': 0, 'failure.reserve': None},
            payloads=[['private/open.json',
                len(bytes.fromhex(fixture('e2e')['open_json_hex'])), prefix(0)[0]['open_sha256']]])
        raw = b'paper01_o9_manifest_v1\x00'+json.dumps(manifest,
            sort_keys=True, separators=(',', ':')).encode('ascii')
        h = hashlib.sha256(raw).hexdigest()
        write = dict(seq=1, type='WRITE', name='manifest.json', size=len(raw), sha256=h, purpose='manifest')
        close = dict(seq=2, type='CLOSE', manifest_sha256=h, funding=0, signing=0,
            last_dispatch_seq=1, last_failure_seq=None)
        for field, value in (('funding', False), ('signing', False), ('last_dispatch_seq', True)):
            with self.subTest(field=field):
                bodies = prefix(0)+[write, close]
                self.assertEqual(self.check_history(bodies, payloads={'manifest.json': raw})['status'], 'CLOSED')
                self.check_history(bodies[:-1]+[dict(close, **{field: value})], 2, {'manifest.json': raw})
        s = stop(1, 0)
        body = prefix(0)[0]
        encoded = b'paper01_o9_journal_v1\x00'+json.dumps(body,
            sort_keys=True, separators=(',', ':')).encode('ascii')
        s['last_dispatch_hash'] = hashlib.sha256(bytes(32)+encoded).hexdigest()
        self.check_history([body, s])
        s['last_dispatch_seq'] = False
        self.check_history([body, s], 1)
