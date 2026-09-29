"""Independent literal vectors for the approved canonical byte contract."""

from decimal import Decimal

import pytest

from bitcoin_village.persistence.canonical import (
    Phase05Error, canonical_json, lp, parse_json, raw_digest, u16, u32, u64,
)


@pytest.mark.parametrize("value,expected", [
    ({"b": 2, "a": 1}, b'{"a":1,"b":2}'),
    ({"text": "café"}, b'{"text":"caf\\u00e9"}'),
    ({"text": "\n\t\0\"\\"}, b'{"text":"\\n\\t\\u0000\\\"\\\\"}'),
    ({"text": "😀"}, b'{"text":"\\ud83d\\ude00"}'),
    ([True, False, None, -(1 << 63), (1 << 63)-1],
     b'[true,false,null,-9223372036854775808,9223372036854775807]'),
    ({}, b'{}'), ([2, 1], b'[2,1]'),
])
def test_golden_canonical(value, expected):
    assert canonical_json(value) == expected
    assert parse_json(expected) == value


@pytest.mark.parametrize("value", [
    "cafe\u0301", "\ud800", 1.0, float("nan"), float("inf"), Decimal(1), b"x",
    (1,), {1}, frozenset(), {"Bad": 1}, {"a-b": 1}, {1: 1}, 1 << 63, -(1 << 63)-1,
])
def test_reject_noncanonical(value):
    with pytest.raises(Phase05Error, match="canonicalization_invalid"):
        canonical_json(value)


@pytest.mark.parametrize("raw", [b'{"a":1,"a":1}', b'{ "a":1}', b'{}\n', b'{"b":1,"a":2}', b'NaN'])
def test_reject_noncanonical_record_bytes(raw):
    with pytest.raises(Phase05Error):
        parse_json(raw)


def test_binary_vectors_and_bounds():
    assert u16(0x1234).hex() == "1234"
    assert u32(0x12345678).hex() == "12345678"
    assert u64(0x1234567890ABCDEF).hex() == "1234567890abcdef"
    assert lp(b"abc").hex() == "00000003616263"
    for encoder, maximum in [(u16, 65535), (u32, (1 << 32)-1), (u64, (1 << 64)-1)]:
        encoder(maximum)
        for invalid in [True, -1, maximum + 1, 1.0]:
            with pytest.raises(Phase05Error):
                encoder(invalid)
    assert raw_digest("sha256:" + "ab" * 32, "sha256:") == bytes.fromhex("ab" * 32)
    for invalid in ["sha256:" + "AB" * 32, "run_sha256:" + "ab" * 32, "sha256:a"]:
        with pytest.raises(Phase05Error):
            raw_digest(invalid, "sha256:")


def test_cycles_rejected():
    value = []
    value.append(value)
    with pytest.raises(Phase05Error):
        canonical_json(value)
@pytest.mark.parametrize('value',[{}, {'message':'line\nnext','value':1}, [True,None,'é']])
def test_standalone_framing_is_exact_and_excluded_from_content_hash(value):
    from bitcoin_village.persistence.canonical import (
        standalone_json, parse_standalone_json, canonical_json, content_hash, sha256,
    )
    frame=standalone_json(value)
    assert frame==canonical_json(value)+b'\n' and frame.count(b'\n')==1
    assert parse_standalone_json(frame)==value
    assert content_hash(value)==sha256(frame[:-1])!=sha256(frame)


@pytest.mark.parametrize('raw',[
    b'', b'{}', b'{}\n\n', b'{}\r\n', b'{\n', b'{"a":1,}\n',
    b'{"a":1,"a":1}\n', b'{ "a":1}\n', b'{}\n{}\n', b'{}\ntrailing',
])
def test_malformed_standalone_framing_is_rejected(raw):
    from bitcoin_village.persistence.canonical import parse_standalone_json, Phase05Error
    with pytest.raises(Phase05Error,match='canonicalization_invalid'):
        parse_standalone_json(raw)


def test_standalone_frame_size_bound_includes_lf():
    from bitcoin_village.persistence.canonical import parse_standalone_json, Phase05Error
    assert parse_standalone_json(b'{}\n',maximum=3)=={}
    with pytest.raises(Phase05Error): parse_standalone_json(b'{}\n',maximum=2)
