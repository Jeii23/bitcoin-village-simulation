"""Fixture reader, scripted clock/dispatcher, and test-only staging helpers."""
import copy
import json
import os
from pathlib import Path
from paper01_durable import Ledger
from paper01_durable.journal import SIZES

HERE = Path(__file__).parent
RUNTIME = HERE.parent


def fixture(name):
    return json.loads((HERE / 'expected' / (name + '.json')).read_text())


class ScriptedClock:
    def __init__(self, record):
        self.record = record
        self.k = 0
        self.fixed = None

    def __call__(self):
        if self.fixed is not None:
            return self.fixed
        self.k += 1
        a = self.record['anchor']
        return a['wall_ns'] + self.k * 1000000000, a['mono_ns'] + self.k * 1000000000


def arguments(args):
    args = copy.deepcopy(args)
    if 'payload_hex' in args:
        text = args.pop('payload_hex')
        if text is None:
            payload = None
        elif text.startswith('repeat:'):
            _, byte, count = text.split(':')
            payload = bytes.fromhex(byte) * int(count)
        else:
            payload = bytes.fromhex(text)
        args['payload'] = payload
    if 'normalized_psbt_sha256' in args:
        args['psbt_hash'] = args.pop('normalized_psbt_sha256')
    return args


class ScriptedDispatcher:
    def __init__(self):
        self.events = []

    def step(self, store, step):
        op = step['op']
        before = len(store.frames)
        result = getattr(store, op)(**arguments(step['args']))
        if op.startswith('begin_') and store.frames[-1]['type'] == 'INTENT':
            self.events.append((op, result))
        return result, store.frames[before:]


def replay_to(path, after=None, fs=os):
    e = fixture('e2e')
    clock = ScriptedClock(e['open_record'])
    store = Ledger(str(path), e['open_record'], clock, fs)
    dispatcher = ScriptedDispatcher()
    if after != 'E000':
        for step in e['steps'][1:]:
            dispatcher.step(store, step)
            if step['id'] == after:
                break
    return store, clock, dispatcher


def tree_bytes(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}


def stage(root, row):
    e = fixture('e2e')
    root.chmod(0o700)
    if 'entries' in row:
        for entry in row['entries']:
            p = root / entry['path']
            if entry['type'] == 'dir':
                p.mkdir(mode=0o700)
            else:
                raw = bytearray(bytes(entry.get('zero_bytes', 0)) if 'hex' not in entry else bytes.fromhex(entry['hex']))
                if 'set_byte' in entry:
                    raw[entry['set_byte']['offset']] = entry['set_byte']['value']
                p.write_bytes(raw)
                p.chmod(0o600)
        return
    s = row['store']
    for name in ('journal', 'private', 'sanitized'):
        (root / name).mkdir(mode=0o700)
    for name, size in SIZES.items():
        raw = bytearray()
        for seq in s['frames'].get(name, []):
            f = next(f for f in e['frames'] if f['seq'] == seq)
            raw.extend(bytes.fromhex(f['hex']))
        for crafted in s.get('crafted', []):
            if crafted['file'] == name:
                raw.extend(bytes.fromhex(crafted['hex']))
        part = s.get('partial')
        if part and part['file'] == name and 'seq' in part:
            f = next(f for f in e['frames'] if f['seq'] == part['seq'])
            raw.extend(bytes.fromhex(f['hex'])[:part['bytes']])
        actual_size = s.get('dispatch_size', size) if name == 'dispatch.log' else size
        raw.extend(bytes(max(0, actual_size - len(raw))))
        if part and part['file'] == name and 'stray_offset' in part:
            raw[part['stray_offset']] = part.get('value', 1)
        p = root / 'journal' / name
        p.write_bytes(raw)
        p.chmod(0o600)
    for name in s.get('payloads', []):
        value = s.get('payload_copies', {}).get(name, e['payloads'].get(name))
        raw = bytes.fromhex(value['hex'] if type(value) is dict else value)
        p = root / name
        p.write_bytes(raw)
        p.chmod(0o600)
    for name, value in s.get('payload_copies', {}).items():
        raw = bytes.fromhex(value['hex'] if type(value) is dict else value)
        p = root / name
        p.write_bytes(raw)
        p.chmod(0o600)
