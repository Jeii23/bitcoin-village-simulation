from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.fspath(ROOT / "scripts"))

import debian_base_cache as base_cache  # noqa: E402


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def _digest(raw: bytes) -> str:
    return f"sha256:{hashlib.sha256(raw).hexdigest()}"


def _registry_fixture(
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[dict[str, bytes], dict[str, str]]:
    architecture = "amd64"
    layer_raw = b"synthetic-compressed-debian-layer"
    layer_digest = _digest(layer_raw)
    config_raw = _json_bytes(
        {
            "architecture": architecture,
            "os": "linux",
            "rootfs": {"diff_ids": ["sha256:" + "1" * 64], "type": "layers"},
        }
    )
    config_digest = _digest(config_raw)
    manifest_raw = _json_bytes(
        {
            "config": {
                "digest": config_digest,
                "mediaType": "application/vnd.docker.container.image.v1+json",
                "size": len(config_raw),
            },
            "layers": [
                {
                    "digest": layer_digest,
                    "mediaType": "application/vnd.docker.image.rootfs.diff.tar.gzip",
                    "size": len(layer_raw),
                }
            ],
            "mediaType": "application/vnd.docker.distribution.manifest.v2+json",
            "schemaVersion": 2,
        }
    )
    manifest_digest = _digest(manifest_raw)
    index_raw = _json_bytes(
        {
            "manifests": [
                {
                    "digest": manifest_digest,
                    "mediaType": "application/vnd.docker.distribution.manifest.v2+json",
                    "platform": {"architecture": architecture, "os": "linux"},
                    "size": len(manifest_raw),
                }
            ],
            "mediaType": "application/vnd.docker.distribution.manifest.list.v2+json",
            "schemaVersion": 2,
        }
    )
    index_digest = _digest(index_raw)
    objects = {
        index_digest: index_raw,
        manifest_digest: manifest_raw,
        config_digest: config_raw,
        layer_digest: layer_raw,
    }
    identities = {
        "index": index_digest,
        "manifest": manifest_digest,
        "config": config_digest,
        "layer": layer_digest,
    }
    monkeypatch.setattr(base_cache, "BASE_INDEX_DIGEST", index_digest)
    monkeypatch.setattr(base_cache, "BASE_PLATFORM_DIGESTS", {"amd64": manifest_digest})
    monkeypatch.setattr(base_cache, "_registry_token", lambda: "t" * 64)

    def registry_object(
        _token: str,
        _category: str,
        digest: str,
        *,
        maximum: int,
        accept: str,
    ) -> bytes:
        del accept
        raw = objects[digest]
        assert len(raw) <= maximum
        return raw

    monkeypatch.setattr(base_cache, "_registry_object", registry_object)
    return objects, identities


def test_acquire_and_verify_base_use_only_digest_verified_local_oci_layout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _objects, identities = _registry_fixture(monkeypatch)

    acquired = base_cache.acquire_base("amd64", tmp_path)
    monkeypatch.setattr(
        base_cache,
        "_registry_object",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("network used")),
    )
    verified = base_cache.verify_base_offline("amd64", tmp_path)

    assert acquired == verified
    assert verified["index_digest"] == identities["index"]
    assert verified["platform_digest"] == identities["manifest"]
    assert verified["config_digest"] == identities["config"]
    assert verified["layer_digests"] == [identities["layer"]]
    assert verified["offline_verified"] is True
    layout = base_cache.oci_layout_directory(tmp_path, "amd64")
    assert (layout / "index.json").is_file()
    assert (layout / "blobs/sha256" / identities["layer"][7:]).is_file()


def test_corrupt_base_blob_is_quarantined_and_reacquired_without_unrelated_deletion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    objects, identities = _registry_fixture(monkeypatch)
    base_cache.acquire_base("amd64", tmp_path)
    sentinel = tmp_path / "unrelated-sentinel"
    sentinel.write_bytes(b"preserve")
    layer = (
        base_cache.oci_layout_directory(tmp_path, "amd64")
        / "blobs"
        / "sha256"
        / identities["layer"][7:]
    )
    layer.write_bytes(b"corrupt")

    with pytest.raises(base_cache.BaseCacheError, match="base_layer_digest_mismatch"):
        base_cache.verify_base_offline("amd64", tmp_path)

    assert sentinel.read_bytes() == b"preserve"
    assert not base_cache.cache_directory(tmp_path, "amd64").exists()
    quarantined = list((tmp_path / "quarantine").glob("*invalid"))
    assert len(quarantined) == 1
    assert (quarantined[0] / "oci/blobs/sha256" / identities["layer"][7:]).read_bytes() == b"corrupt"

    reacquired = base_cache.acquire_base("amd64", tmp_path)
    assert reacquired["layer_digests"] == [identities["layer"]]
    assert layer.read_bytes() == objects[identities["layer"]]
    assert sentinel.read_bytes() == b"preserve"


def test_offline_verifier_rejects_extra_or_symlinked_cache_members(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _registry_fixture(monkeypatch)
    base_cache.acquire_base("amd64", tmp_path)
    directory = base_cache.cache_directory(tmp_path, "amd64")
    (directory / "unexpected").write_bytes(b"unexpected")

    with pytest.raises(base_cache.BaseCacheError, match="base_cache_inventory_invalid"):
        base_cache.verify_base_offline("amd64", tmp_path)
    assert not directory.exists()

    base_cache.acquire_base("amd64", tmp_path)
    directory = base_cache.cache_directory(tmp_path, "amd64")
    (directory / "link").symlink_to(directory / "base.json")
    with pytest.raises(base_cache.BaseCacheError, match="base_cache_member_forbidden"):
        base_cache.verify_base_offline("amd64", tmp_path)
    assert not directory.exists()


def test_interrupted_base_acquisition_is_quarantined_before_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _registry_fixture(monkeypatch)
    interrupted = tmp_path / ".acquire-amd64"
    interrupted.mkdir()
    (interrupted / "partial").write_bytes(b"partial")

    result = base_cache.acquire_base("amd64", tmp_path)

    assert result["offline_verified"] is True
    assert not interrupted.exists()
    quarantined = list((tmp_path / "quarantine").glob("*invalid"))
    assert any("acquire-amd64" in path.name for path in quarantined)


def test_platform_cache_symlink_is_quarantined_without_following_target(
    tmp_path: Path,
) -> None:
    cache = tmp_path / "base"
    cache.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    sentinel = outside / "sentinel"
    sentinel.write_bytes(b"preserve")
    (cache / "amd64").symlink_to(outside, target_is_directory=True)

    with pytest.raises(base_cache.BaseCacheError, match="base_cache_path_invalid"):
        base_cache.verify_base_offline("amd64", cache)

    assert sentinel.read_bytes() == b"preserve"
    assert not os.path.lexists(cache / "amd64")
    quarantined = list((cache / "quarantine").glob("*invalid"))
    assert len(quarantined) == 1
    assert quarantined[0].is_symlink()
