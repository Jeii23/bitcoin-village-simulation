"""Vector loading and independent binary decoding for tests."""
import base64
import copy
import json
from pathlib import Path
from paper01_runtime.records import Registry


def vector(name):
    return json.loads((Path(__file__).parent / 'vectors' / (name + '.json')).read_text())


def registry(name, ops=()):
    return Registry.from_dict(patch(vector('registries')['registries'][name], ops))


def patch(obj, ops):
    obj = copy.deepcopy(obj)
    for op in ops:
        parent = obj
        for key in op['path'][:-1]:
            parent = parent[key]
        key = op['path'][-1]
        if op['op'] == 'set':
            parent[key] = op['value']
        else:
            del parent[key]
    return obj


def independent_decode(encoded):
    """Independent test-only decoder: byte iterator, no production parser calls."""
    data = iter(base64.b64decode(encoded, validate=True))
    def take(n):
        return bytes(next(data) for _ in range(n))
    def number(n):
        return int.from_bytes(take(n), 'little')
    def size():
        first = number(1)
        if first < 253:
            return first
        count = {253: 2, 254: 4, 255: 8}[first]
        result = number(count)
        assert result >= {2: 253, 4: 65536, 8: 4294967296}[count]
        return result
    def mapping():
        pairs = []
        while True:
            length = size()
            if not length:
                return pairs
            key = take(length)
            assert key not in [k for k, _ in pairs]
            pairs.append((key, take(size())))
    assert take(5) == b'psbt\xff'
    global_map = mapping()
    unsigned = dict(global_map)[b'\x00']
    txdata = data
    data = iter(unsigned)
    version = number(4)
    inputs = []
    for _ in range(size()):
        txid, vout = take(32)[::-1].hex(), number(4)
        assert take(size()) == b''
        inputs.append((txid, vout, number(4)))
    outputs = [(number(8), take(size()).hex()) for _ in range(size())]
    locktime = number(4)
    assert next(data, None) is None
    data = txdata
    input_maps = [mapping() for _ in inputs]
    output_maps = [mapping() for _ in outputs]
    assert next(data, None) is None
    return version, inputs, outputs, locktime, global_map, input_maps, output_maps


def with_settings(name):
    from paper01_runtime.keys import SETTING_FIELDS
    r = registry(name)
    r.record['effective_settings'] = {field: (False if field in ('avoid_reuse', 'avoid_partial_spends') else 1000) for field in SETTING_FIELDS}
    if name.endswith('c10'):
        r.record['effective_settings']['consolidation'] = 10000
        r.record['effective_settings']['long_term'] = 10000
    return r
