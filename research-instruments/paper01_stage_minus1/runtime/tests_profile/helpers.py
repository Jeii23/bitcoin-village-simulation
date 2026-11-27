"""Scripted test inputs and fixture materialization, never production dispatch."""
import copy
import hashlib
import json
import os
from pathlib import Path
from paper01_durable import Ledger, Refused, recover
from paper01_durable.common import decode, enc, SEAL_TAG
from paper01_durable.journal import SIZES
from tests_durable.test_store import RecordingFS

HERE = Path(__file__).parent


def fixture(name):
    return json.loads((HERE / 'fixtures' / (name + '.json')).read_text())


HISTORIES = {h['id']: h for h in fixture('histories')['histories']}


def frame_bytes(body, previous):
    raw = enc('paper01_o9_journal_v1', body)
    return b'P9J1' + len(raw).to_bytes(4, 'big') + raw + hashlib.sha256(previous + raw).digest()


def store_data(desc):
    base = HISTORIES[desc['base']]['store'] if desc['base'] is not None else None
    old_rows, old_payloads = store_data(base) if base else ([], {})
    rows = old_rows[:desc['keep']] + desc['then']
    payloads = dict(old_payloads, **desc['payloads'])
    return rows, payloads


def materialize(root, desc, prefix=None):
    rows, payloads = store_data(desc)
    if prefix is not None:
        rows = rows[:prefix]
    root.chmod(0o700)
    for name in ('journal', 'private', 'sanitized'):
        (root / name).mkdir(mode=0o700)
    names = {'private/open.json'} | {r['body']['name'] for r in rows if r['body'].get('name') is not None}
    names |= set(desc.get('extra_files', {}))
    payloads.update(desc.get('extra_files', {}))
    for name in names:
        p = root / name
        p.write_bytes(payloads[name].encode('ascii'))
        p.chmod(0o600)
    previous = {name: bytes(32) for name in SIZES}
    journals = {name: bytearray() for name in SIZES}
    for n, row in enumerate(rows):
        name, body = row['file'], row['body']
        raw = frame_bytes(body, previous[name])
        previous[name] = raw[-32:]
        if n == len(rows) - 1 and desc['partial'] is not None:
            raw = raw[:desc['partial']['bytes']]
        journals[name].extend(raw)
    for name, size in SIZES.items():
        raw = journals[name]
        path = root / 'journal' / name
        with path.open('wb') as handle:
            handle.write(raw)
            handle.truncate(size)
        path.chmod(0o600)
    return rows, payloads


class Clock:
    def __init__(self, record):
        self.record = record
        self.fixed = tuple(record['anchor'][k] for k in ('wall_ns', 'mono_ns'))
        self.calls = 0

    def __call__(self):
        self.calls += 1
        return self.fixed


def steps_for(h):
    return (steps_for(HISTORIES[h['steps_base']])[:h['steps_keep']] if h['steps_base'] else []) + h['steps']


def arguments(args, payloads):
    result = copy.deepcopy(args)
    for k in ('attestation', 'payload', 'content'):
        if k in result:
            value = result[k]
            if type(value) is dict and set(value) == {'file'}:
                value = payloads[value['file']]
            if type(value) is str:
                value = value.encode('ascii')
            if k == 'content' and type(value) is bytes:
                value = decode(SEAL_TAG, value)
            result[k] = value
    if 'normalized_psbt_sha256' in result:
        result['psbt_hash'] = result.pop('normalized_psbt_sha256')
    return result


def fresh(root, h, profiled=True):
    _, payloads = store_data(h['store'])
    record = decode('paper01_o9_open_v1', payloads['private/open.json'].encode('ascii'))
    if not profiled:
        record.pop('profile')
    clock = Clock(record)
    store = Ledger(str(root), record, clock, RecordingFS())
    return store, clock, payloads


def call(store, clock, step, payloads):
    if step.get('clock') is not None:
        clock.fixed = step['clock']
    expect = step.get('expect', {})
    old_open, old_append = store.fs.open, store._append
    def fail_open(name, flags, mode=0o777, *, dir_fd=None):
        if type(name) is str and (name.startswith('out-') or name.startswith('ev-')):
            raise OSError(5, 'injected payload creation failure')
        return old_open(name, flags, mode, dir_fd=dir_fd)
    def append(fields, content=None, owner=None):
        if fields['type'] == expect['append_fails']:
            store._stop('JOURNAL_FAILURE')
            raise Refused('JOURNAL_FAILURE')
        return old_append(fields, content, owner)
    if 'payload_write_fails' in expect:
        store.fs.open = fail_open
    if 'append_fails' in expect:
        store._append = append
    try:
        return getattr(store, step['op'])(**arguments(step['args'], payloads))
    finally:
        store.fs.open, store._append = old_open, old_append


def drive(test, store, clock, payloads, steps):
    for step in steps:
        before = len(store.frames)
        expect = step['expect']
        if 'refused' in expect:
            with test.assertRaises(Refused) as caught:
                call(store, clock, step, payloads)
            test.assertEqual(caught.exception.code, expect['refused'], step['id'])
        else:
            value = call(store, clock, step, payloads)
            if 'returns' in expect:
                test.assertEqual(value, expect['returns'], step['id'])
        test.assertEqual([b['seq'] for b in store.frames[before:]], step['frames'], step['id'])


def expected_live(root, rows, actual_open):
    mapped = copy.deepcopy(rows)
    previous = {name: bytes(32) for name in SIZES}
    raw = {name: bytearray() for name in SIZES}
    for row in mapped:
        b, name = row['body'], row['file']
        if b['type'] == 'OPEN':
            for field in ('e_device', 'e_inode', 'block_size', 'attestation'):
                b[field] = actual_open[field]
        if b['type'] == 'STOP':
            b['last_dispatch_hash'] = previous['dispatch.log'].hex()
        encoded = frame_bytes(b, previous[name])
        raw[name].extend(encoded)
        previous[name] = encoded[-32:]
    return mapped, raw
