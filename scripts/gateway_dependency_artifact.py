#!/usr/bin/env python3
"""Freeze and verify the exact Phase 3 Python base and runtime wheels."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from typing import Final, Mapping, Sequence
from urllib.parse import urlencode, urlsplit

PYTHON_LOCATOR: Final = "python:3.12.13-slim-bookworm"
PYTHON_TAG: Final = "3.12.13-slim-bookworm"
PYTHON_REPOSITORY: Final = "library/python"
TOKEN_ROOT: Final = "https://auth.docker.io/token"
REGISTRY_ROOT: Final = "https://registry-1.docker.io/v2/library/python"
BASE_SCHEMA: Final = "phase03-python-base-cache-v1"
WHEEL_SCHEMA: Final = "phase03-gateway-wheel-cache-v1"
MAX_INDEX_BYTES: Final = 8 * 1024 * 1024
MAX_MANIFEST_BYTES: Final = 8 * 1024 * 1024
MAX_CONFIG_BYTES: Final = 8 * 1024 * 1024
MAX_LAYER_BYTES: Final = 256 * 1024 * 1024
MAX_TOTAL_LAYER_BYTES: Final = 768 * 1024 * 1024
_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
_INDEX_MEDIA_TYPES: Final = frozenset(
    {
        "application/vnd.oci.image.index.v1+json",
        "application/vnd.docker.distribution.manifest.list.v2+json",
    }
)
_MANIFEST_MEDIA_TYPES: Final = frozenset(
    {
        "application/vnd.oci.image.manifest.v1+json",
        "application/vnd.docker.distribution.manifest.v2+json",
    }
)
_CONFIG_MEDIA_TYPES: Final = frozenset(
    {
        "application/vnd.oci.image.config.v1+json",
        "application/vnd.docker.container.image.v1+json",
    }
)
_LAYER_MEDIA_TYPES: Final = frozenset(
    {
        "application/vnd.oci.image.layer.v1.tar+gzip",
        "application/vnd.oci.image.layer.v1.tar+zstd",
        "application/vnd.docker.image.rootfs.diff.tar.gzip",
    }
)
WHEEL_SPECS: Final = {
    "amd64": {
        "PyYAML-6.0.2-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl": "80bab7bfc629882493af4aa31a4cfa43a4c57c83813253626916b8c7ada83476",
        "annotated_types-0.7.0-py3-none-any.whl": "1f02e8b43a8fbbc3f3e0d4f0f4bfc8131bcb4eebe8849b8e5c773f3a1c582a53",
        "pydantic-2.11.7-py3-none-any.whl": "dde5df002701f6de26248661f6835bbe296a47bf73990135c7d07ce741b9623b",
        "pydantic_core-2.33.2-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl": "8f57a69461af2a5fa6e6bbd7a5f60d3b7e6cebb687f55106933188e79ad155c1",
        "typing_extensions-4.16.0-py3-none-any.whl": "481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8",
        "typing_inspection-0.4.2-py3-none-any.whl": "4ed1cacbdc298c220f1bd249ed5287caa16f34d44ef4e9c3d0cbad5b521545e7",
    },
    "arm64": {
        "PyYAML-6.0.2-cp312-cp312-manylinux_2_17_aarch64.manylinux2014_aarch64.whl": "1f71ea527786de97d1a0cc0eacd1defc0985dcf6b3f17bb77dcfc8c34bec4dc5",
        "annotated_types-0.7.0-py3-none-any.whl": "1f02e8b43a8fbbc3f3e0d4f0f4bfc8131bcb4eebe8849b8e5c773f3a1c582a53",
        "pydantic-2.11.7-py3-none-any.whl": "dde5df002701f6de26248661f6835bbe296a47bf73990135c7d07ce741b9623b",
        "pydantic_core-2.33.2-cp312-cp312-manylinux_2_17_aarch64.manylinux2014_aarch64.whl": "4e61206137cbc65e6d5256e1166f88331d3b6238e082d9f74613b9b765fb9025",
        "typing_extensions-4.16.0-py3-none-any.whl": "481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8",
        "typing_inspection-0.4.2-py3-none-any.whl": "4ed1cacbdc298c220f1bd249ed5287caa16f34d44ef4e9c3d0cbad5b521545e7",
    },
}
PACKAGE_VERSIONS: Final = {
    "annotated-types": "0.7.0",
    "pydantic": "2.11.7",
    "pydantic-core": "2.33.2",
    "pyyaml": "6.0.2",
    "typing-inspection": "0.4.2",
    "typing-extensions": "4.16.0",
}


class DependencyArtifactError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class _RedirectHandler(urllib.request.HTTPRedirectHandler):
    _ALLOWED = frozenset(
        {
            "auth.docker.io",
            "registry-1.docker.io",
            "production.cloudflare.docker.com",
            "production.cloudfront.docker.com",
            "docker-images-prod.6aa30f8b08e16409b46e0173d6de2f56.r2.cloudflarestorage.com",
        }
    )

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        parsed = urlsplit(newurl)
        if parsed.scheme != "https" or parsed.hostname not in self._ALLOWED:
            raise DependencyArtifactError("python_base_redirect_forbidden")
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None and parsed.hostname != urlsplit(req.full_url).hostname:
            redirected.remove_header("Authorization")
        return redirected


def _sha256(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _canonical(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
        + "\n"
    ).encode("utf-8")


def _require_directory(path: Path, *, create: bool) -> None:
    absolute = path.absolute()
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current /= part
        try:
            metadata = os.lstat(current)
        except FileNotFoundError:
            if not create:
                raise DependencyArtifactError("artifact_directory_missing") from None
            try:
                os.mkdir(current, 0o700)
                metadata = os.lstat(current)
            except OSError:
                raise DependencyArtifactError("artifact_directory_invalid") from None
        except OSError:
            raise DependencyArtifactError("artifact_directory_invalid") from None
        if not stat.S_ISDIR(metadata.st_mode) or stat.S_ISLNK(metadata.st_mode):
            raise DependencyArtifactError("artifact_directory_invalid")


def _write_new(path: Path, raw: bytes) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(descriptor, raw)
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except OSError:
        raise DependencyArtifactError("artifact_write_failed") from None


def _read_regular(path: Path, maximum: int, code: str) -> bytes:
    try:
        metadata = os.lstat(path)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or metadata.st_nlink != 1
            or not 0 < metadata.st_size <= maximum
        ):
            raise DependencyArtifactError(code)
        return path.read_bytes()
    except DependencyArtifactError:
        raise
    except OSError:
        raise DependencyArtifactError(code) from None


def _http(
    url: str,
    *,
    maximum: int,
    headers: Mapping[str, str] | None = None,
) -> tuple[bytes, Mapping[str, str]]:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in {
        "auth.docker.io",
        "registry-1.docker.io",
    }:
        raise DependencyArtifactError("python_base_source_forbidden")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "bitcoin-village-phase03/1", **dict(headers or {})},
        method="GET",
    )
    try:
        with urllib.request.build_opener(_RedirectHandler()).open(
            request, timeout=30
        ) as response:
            output = bytearray()
            while True:
                chunk = response.read(min(1024 * 1024, maximum + 1 - len(output)))
                if not chunk:
                    break
                output.extend(chunk)
                if len(output) > maximum:
                    raise DependencyArtifactError("python_base_object_too_large")
            if not output:
                raise DependencyArtifactError("python_base_object_empty")
            return bytes(output), dict(response.headers.items())
    except DependencyArtifactError:
        raise
    except (OSError, TimeoutError, urllib.error.URLError):
        raise DependencyArtifactError("python_base_registry_unavailable") from None


def _token() -> str:
    query = urlencode(
        {
            "service": "registry.docker.io",
            "scope": f"repository:{PYTHON_REPOSITORY}:pull",
        }
    )
    raw, _headers = _http(f"{TOKEN_ROOT}?{query}", maximum=64 * 1024)
    try:
        value = json.loads(raw)
        token = value.get("token") if isinstance(value, dict) else None
    except json.JSONDecodeError:
        token = None
    if not isinstance(token, str) or not 32 <= len(token) <= 16 * 1024:
        raise DependencyArtifactError("python_base_token_invalid")
    return token


def _registry_object(
    token: str,
    category: str,
    identity: str,
    *,
    maximum: int,
    accept: str,
) -> tuple[bytes, Mapping[str, str]]:
    if category not in {"manifests", "blobs"}:
        raise DependencyArtifactError("python_base_request_invalid")
    if category == "blobs" and not _DIGEST_RE.fullmatch(identity):
        raise DependencyArtifactError("python_base_request_invalid")
    if category == "manifests" and identity != PYTHON_TAG and not _DIGEST_RE.fullmatch(
        identity
    ):
        raise DependencyArtifactError("python_base_request_invalid")
    raw, headers = _http(
        f"{REGISTRY_ROOT}/{category}/{identity}",
        maximum=maximum,
        headers={"Authorization": f"Bearer {token}", "Accept": accept},
    )
    if _DIGEST_RE.fullmatch(identity) and _sha256(raw) != identity:
        raise DependencyArtifactError("python_base_digest_mismatch")
    declared = headers.get("Docker-Content-Digest") or headers.get(
        "docker-content-digest"
    )
    if declared is not None and declared != _sha256(raw):
        raise DependencyArtifactError("python_base_digest_mismatch")
    return raw, headers


def _json(raw: bytes, code: str) -> dict[str, object]:
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise DependencyArtifactError(code) from None
    if not isinstance(value, dict):
        raise DependencyArtifactError(code)
    return value


def _platforms(index: Mapping[str, object]) -> dict[str, dict[str, object]]:
    if (
        index.get("schemaVersion") != 2
        or index.get("mediaType") not in _INDEX_MEDIA_TYPES
        or not isinstance(index.get("manifests"), list)
    ):
        raise DependencyArtifactError("python_base_index_invalid")
    matches: dict[str, dict[str, object]] = {}
    for descriptor in index["manifests"]:
        if not isinstance(descriptor, dict) or not isinstance(
            descriptor.get("platform"), dict
        ):
            continue
        platform = descriptor["platform"]
        architecture = platform.get("architecture")
        if platform.get("os") != "linux" or architecture not in {"amd64", "arm64"}:
            continue
        if architecture == "arm64" and platform.get("variant") not in {None, "v8"}:
            continue
        if architecture in matches:
            raise DependencyArtifactError("python_base_platform_ambiguous")
        if (
            descriptor.get("mediaType") not in _MANIFEST_MEDIA_TYPES
            or not isinstance(descriptor.get("digest"), str)
            or not _DIGEST_RE.fullmatch(str(descriptor["digest"]))
            or not isinstance(descriptor.get("size"), int)
            or not 0 < int(descriptor["size"]) <= MAX_MANIFEST_BYTES
        ):
            raise DependencyArtifactError("python_base_platform_invalid")
        matches[str(architecture)] = descriptor
    if set(matches) != {"amd64", "arm64"}:
        raise DependencyArtifactError("python_base_platform_missing")
    return matches


def _manifest_descriptors(
    manifest: Mapping[str, object],
) -> tuple[dict[str, object], list[dict[str, object]]]:
    config = manifest.get("config")
    layers = manifest.get("layers")
    if (
        manifest.get("schemaVersion") != 2
        or manifest.get("mediaType") not in _MANIFEST_MEDIA_TYPES
        or not isinstance(config, dict)
        or not isinstance(layers, list)
        or not 1 <= len(layers) <= 32
        or not all(isinstance(layer, dict) for layer in layers)
    ):
        raise DependencyArtifactError("python_base_manifest_invalid")
    if (
        config.get("mediaType") not in _CONFIG_MEDIA_TYPES
        or not isinstance(config.get("digest"), str)
        or not _DIGEST_RE.fullmatch(str(config["digest"]))
        or not isinstance(config.get("size"), int)
        or not 0 < int(config["size"]) <= MAX_CONFIG_BYTES
    ):
        raise DependencyArtifactError("python_base_config_descriptor_invalid")
    total = 0
    seen = {str(config["digest"])}
    for layer in layers:
        assert isinstance(layer, dict)
        digest = layer.get("digest")
        size = layer.get("size")
        if (
            layer.get("mediaType") not in _LAYER_MEDIA_TYPES
            or not isinstance(digest, str)
            or not _DIGEST_RE.fullmatch(digest)
            or digest in seen
            or not isinstance(size, int)
            or not 0 < size <= MAX_LAYER_BYTES
        ):
            raise DependencyArtifactError("python_base_layer_invalid")
        seen.add(digest)
        total += size
        if total > MAX_TOTAL_LAYER_BYTES:
            raise DependencyArtifactError("python_base_layers_too_large")
    return config, list(layers)


def _blob(root: Path, digest: str) -> Path:
    if not _DIGEST_RE.fullmatch(digest):
        raise DependencyArtifactError("python_base_digest_invalid")
    return root / "oci" / "blobs" / "sha256" / digest[7:]


def _base_metadata(
    root: Path,
    source_index_raw: bytes,
) -> dict[str, object]:
    index_digest = _sha256(source_index_raw)
    index = _json(source_index_raw, "python_base_index_invalid")
    platforms = _platforms(index)
    records: list[dict[str, object]] = []
    for architecture in ("amd64", "arm64"):
        descriptor = platforms[architecture]
        manifest_digest = str(descriptor["digest"])
        manifest_raw = _read_regular(
            _blob(root, manifest_digest),
            MAX_MANIFEST_BYTES,
            "python_base_manifest_invalid",
        )
        if len(manifest_raw) != descriptor["size"] or _sha256(
            manifest_raw
        ) != manifest_digest:
            raise DependencyArtifactError("python_base_manifest_invalid")
        manifest = _json(manifest_raw, "python_base_manifest_invalid")
        config_descriptor, layers = _manifest_descriptors(manifest)
        config_digest = str(config_descriptor["digest"])
        config_raw = _read_regular(
            _blob(root, config_digest),
            MAX_CONFIG_BYTES,
            "python_base_config_invalid",
        )
        if len(config_raw) != config_descriptor["size"] or _sha256(
            config_raw
        ) != config_digest:
            raise DependencyArtifactError("python_base_config_invalid")
        config = _json(config_raw, "python_base_config_invalid")
        expected_architecture = architecture
        environment = (
            config.get("config", {}).get("Env", [])
            if isinstance(config.get("config"), dict)
            else []
        )
        if (
            config.get("architecture") != expected_architecture
            or config.get("os") != "linux"
            or not isinstance(environment, list)
            or "PYTHON_VERSION=3.12.13" not in environment
        ):
            raise DependencyArtifactError("python_base_config_identity_invalid")
        layer_digests: list[str] = []
        for layer in layers:
            digest = str(layer["digest"])
            raw = _read_regular(
                _blob(root, digest),
                MAX_LAYER_BYTES,
                "python_base_layer_invalid",
            )
            if len(raw) != layer["size"] or _sha256(raw) != digest:
                raise DependencyArtifactError("python_base_layer_invalid")
            layer_digests.append(digest)
        records.append(
            {
                "platform": (
                    "linux/arm64/v8" if architecture == "arm64" else "linux/amd64"
                ),
                "manifest_digest": manifest_digest,
                "config_digest": config_digest,
                "layer_digests": layer_digests,
            }
        )
    return {
        "schema_version": BASE_SCHEMA,
        "locator": PYTHON_LOCATOR,
        "index_digest": index_digest,
        "platforms": records,
        "offline_verified": True,
    }


def verify_python_base(cache_root: Path) -> dict[str, object]:
    root = cache_root
    _require_directory(root, create=False)
    source = _read_regular(
        root / "source-index.json",
        MAX_INDEX_BYTES,
        "python_base_index_invalid",
    )
    metadata = _base_metadata(root, source)
    stored = _json(
        _read_regular(
            root / "python-base.json",
            MAX_INDEX_BYTES,
            "python_base_metadata_invalid",
        ),
        "python_base_metadata_invalid",
    )
    if stored != metadata:
        raise DependencyArtifactError("python_base_metadata_mismatch")
    layout = _json(
        _read_regular(root / "oci" / "oci-layout", 1024, "python_base_layout_invalid"),
        "python_base_layout_invalid",
    )
    layout_index = _json(
        _read_regular(
            root / "oci" / "index.json",
            MAX_INDEX_BYTES,
            "python_base_layout_invalid",
        ),
        "python_base_layout_invalid",
    )
    expected_descriptors = []
    source_index = _json(source, "python_base_index_invalid")
    selected = _platforms(source_index)
    for architecture in ("amd64", "arm64"):
        descriptor = selected[architecture]
        expected_descriptors.append(
            {
                "digest": descriptor["digest"],
                "mediaType": descriptor["mediaType"],
                "platform": {
                    "architecture": architecture,
                    "os": "linux",
                    **({"variant": "v8"} if architecture == "arm64" else {}),
                },
                "size": descriptor["size"],
            }
        )
    if layout != {"imageLayoutVersion": "1.0.0"} or layout_index != {
        "manifests": expected_descriptors,
        "mediaType": "application/vnd.oci.image.index.v1+json",
        "schemaVersion": 2,
    }:
        raise DependencyArtifactError("python_base_layout_invalid")
    expected_files = {
        "source-index.json",
        "python-base.json",
        "oci/oci-layout",
        "oci/index.json",
    }
    for record in metadata["platforms"]:
        assert isinstance(record, dict)
        for digest in [
            record["manifest_digest"],
            record["config_digest"],
            *record["layer_digests"],
        ]:
            expected_files.add(f"oci/blobs/sha256/{str(digest)[7:]}")
    observed_files: set[str] = set()
    for path in root.rglob("*"):
        metadata_item = os.lstat(path)
        if stat.S_ISLNK(metadata_item.st_mode):
            raise DependencyArtifactError("python_base_inventory_invalid")
        if stat.S_ISREG(metadata_item.st_mode):
            observed_files.add(path.relative_to(root).as_posix())
        elif not stat.S_ISDIR(metadata_item.st_mode):
            raise DependencyArtifactError("python_base_inventory_invalid")
    if observed_files != expected_files:
        raise DependencyArtifactError("python_base_inventory_invalid")
    return metadata


def acquire_python_base(cache_root: Path) -> dict[str, object]:
    if cache_root.exists():
        return verify_python_base(cache_root)
    _require_directory(cache_root.parent, create=True)
    staging = cache_root.with_name(f".{cache_root.name}.acquire")
    if os.path.lexists(staging):
        raise DependencyArtifactError("python_base_staging_exists")
    staging.mkdir(mode=0o700)
    try:
        token = _token()
        index_raw, _headers = _registry_object(
            token,
            "manifests",
            PYTHON_TAG,
            maximum=MAX_INDEX_BYTES,
            accept=", ".join(sorted(_INDEX_MEDIA_TYPES)),
        )
        index = _json(index_raw, "python_base_index_invalid")
        platforms = _platforms(index)
        _write_new(staging / "source-index.json", index_raw)
        _write_new(staging / "oci" / "oci-layout", _canonical({"imageLayoutVersion": "1.0.0"}))
        layout_descriptors: list[dict[str, object]] = []
        written: set[str] = set()
        for architecture in ("amd64", "arm64"):
            descriptor = platforms[architecture]
            manifest_digest = str(descriptor["digest"])
            manifest_raw, _headers = _registry_object(
                token,
                "manifests",
                manifest_digest,
                maximum=MAX_MANIFEST_BYTES,
                accept=", ".join(sorted(_MANIFEST_MEDIA_TYPES)),
            )
            if len(manifest_raw) != descriptor["size"]:
                raise DependencyArtifactError("python_base_manifest_invalid")
            _write_new(_blob(staging, manifest_digest), manifest_raw)
            written.add(manifest_digest)
            manifest = _json(manifest_raw, "python_base_manifest_invalid")
            config, layers = _manifest_descriptors(manifest)
            for item, maximum in [(config, MAX_CONFIG_BYTES), *[(layer, MAX_LAYER_BYTES) for layer in layers]]:
                digest = str(item["digest"])
                if digest in written:
                    continue
                raw, _headers = _registry_object(
                    token,
                    "blobs",
                    digest,
                    maximum=maximum,
                    accept="application/octet-stream",
                )
                if len(raw) != item["size"]:
                    raise DependencyArtifactError("python_base_blob_size_invalid")
                _write_new(_blob(staging, digest), raw)
                written.add(digest)
            layout_descriptors.append(
                {
                    "digest": manifest_digest,
                    "mediaType": descriptor["mediaType"],
                    "platform": {
                        "architecture": architecture,
                        "os": "linux",
                        **({"variant": "v8"} if architecture == "arm64" else {}),
                    },
                    "size": descriptor["size"],
                }
            )
        _write_new(
            staging / "oci" / "index.json",
            _canonical(
                {
                    "manifests": layout_descriptors,
                    "mediaType": "application/vnd.oci.image.index.v1+json",
                    "schemaVersion": 2,
                }
            ),
        )
        metadata = _base_metadata(staging, index_raw)
        _write_new(staging / "python-base.json", _canonical(metadata))
        verify_python_base(staging)
        os.rename(staging, cache_root)
        return verify_python_base(cache_root)
    except BaseException:
        if staging.exists():
            quarantine = cache_root.parent / "quarantine"
            quarantine.mkdir(mode=0o700, exist_ok=True)
            os.rename(staging, quarantine / f"{cache_root.name}.invalid")
        raise


def normalize_architecture(value: str) -> str:
    mapping = {
        "amd64": "amd64",
        "x86_64": "amd64",
        "arm64": "arm64",
        "aarch64": "arm64",
    }
    try:
        return mapping[value]
    except (KeyError, TypeError):
        raise DependencyArtifactError("unsupported_architecture") from None


def _wheel_metadata(path: Path) -> tuple[str, str]:
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            if (
                not names
                or len(names) > 4096
                or any(
                    PurePosixPath(name).is_absolute()
                    or ".." in PurePosixPath(name).parts
                    for name in names
                )
            ):
                raise DependencyArtifactError("wheel_archive_invalid")
            metadata_names = [
                name for name in names if name.endswith(".dist-info/METADATA")
            ]
            if len(metadata_names) != 1:
                raise DependencyArtifactError("wheel_archive_invalid")
            raw = archive.read(metadata_names[0])
    except DependencyArtifactError:
        raise
    except (OSError, zipfile.BadZipFile, KeyError):
        raise DependencyArtifactError("wheel_archive_invalid") from None
    if len(raw) > 1024 * 1024:
        raise DependencyArtifactError("wheel_archive_invalid")
    name = version = None
    for line in raw.decode("utf-8", errors="strict").splitlines():
        if line.startswith("Name: "):
            name = line[6:].strip().casefold().replace("_", "-")
        elif line.startswith("Version: "):
            version = line[9:].strip()
    if name not in PACKAGE_VERSIONS or PACKAGE_VERSIONS[name] != version:
        raise DependencyArtifactError("wheel_metadata_invalid")
    return name, version


def verify_wheels(cache_root: Path, architecture: str) -> dict[str, object]:
    normalized = normalize_architecture(architecture)
    directory = cache_root / normalized
    _require_directory(directory, create=False)
    observed = {
        path.name
        for path in directory.iterdir()
        if path.is_file() and not path.is_symlink()
    }
    expected = set(WHEEL_SPECS[normalized])
    if observed != expected:
        raise DependencyArtifactError("wheel_inventory_invalid")
    records: list[dict[str, str]] = []
    packages: set[str] = set()
    for filename in sorted(expected):
        path = directory / filename
        raw = _read_regular(path, 16 * 1024 * 1024, "wheel_file_invalid")
        digest = hashlib.sha256(raw).hexdigest()
        if digest != WHEEL_SPECS[normalized][filename]:
            raise DependencyArtifactError("wheel_digest_mismatch")
        package, version = _wheel_metadata(path)
        if package in packages:
            raise DependencyArtifactError("wheel_package_duplicate")
        packages.add(package)
        records.append(
            {
                "filename": filename,
                "package": package,
                "version": version,
                "sha256": digest,
            }
        )
    if packages != set(PACKAGE_VERSIONS):
        raise DependencyArtifactError("wheel_package_set_invalid")
    return {
        "schema_version": WHEEL_SCHEMA,
        "architecture": normalized,
        "wheels": records,
        "offline_verified": True,
    }


def acquire_wheels(cache_root: Path, architecture: str) -> dict[str, object]:
    normalized = normalize_architecture(architecture)
    destination = cache_root / normalized
    if destination.exists():
        return verify_wheels(cache_root, normalized)
    destination.mkdir(mode=0o700, parents=True)
    platform_name = "manylinux2014_x86_64" if normalized == "amd64" else "manylinux2014_aarch64"
    command = [
        sys.executable,
        "-m",
        "pip",
        "download",
        "--disable-pip-version-check",
        "--no-deps",
        "--only-binary=:all:",
        "--platform",
        platform_name,
        "--python-version",
        "312",
        "--implementation",
        "cp",
        "--abi",
        "cp312",
        "--dest",
        os.fspath(destination),
        *(f"{name}=={version}" for name, version in PACKAGE_VERSIONS.items()),
    ]
    environment = {
        "PATH": os.environ.get("PATH", ""),
        "LANG": "C",
        "LC_ALL": "C",
        "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        "PIP_NO_INPUT": "1",
    }
    try:
        result = subprocess.run(
            command,
            env=environment,
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        raise DependencyArtifactError("wheel_acquisition_failed") from None
    if result.returncode != 0:
        raise DependencyArtifactError("wheel_acquisition_failed")
    return verify_wheels(cache_root, normalized)


def prepare_wheel_context(
    cache_root: Path,
    architecture: str,
    destination: Path,
) -> dict[str, object]:
    verified = verify_wheels(cache_root, architecture)
    if os.path.lexists(destination):
        raise DependencyArtifactError("wheel_context_exists")
    destination.mkdir(mode=0o700, parents=True)
    for record in verified["wheels"]:
        assert isinstance(record, dict)
        source = cache_root / normalize_architecture(architecture) / str(record["filename"])
        target = destination / str(record["filename"])
        _write_new(target, source.read_bytes())
    expected = {
        str(record["filename"]): str(record["sha256"])
        for record in verified["wheels"]
        if isinstance(record, dict)
    }
    observed = {
        path.name: hashlib.sha256(
            _read_regular(path, 16 * 1024 * 1024, "wheel_file_invalid")
        ).hexdigest()
        for path in destination.iterdir()
        if path.is_file() and not path.is_symlink()
    }
    if observed != expected:
        raise DependencyArtifactError("wheel_context_mismatch")
    return verified


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in ("acquire-python-base", "verify-python-base"):
        command = subparsers.add_parser(name)
        command.add_argument("--cache-root", type=Path, required=True)
    for name in ("acquire-wheels", "verify-wheels"):
        command = subparsers.add_parser(name)
        command.add_argument("--cache-root", type=Path, required=True)
        command.add_argument("--architecture", required=True)
    prepare = subparsers.add_parser("prepare-wheel-context")
    prepare.add_argument("--cache-root", type=Path, required=True)
    prepare.add_argument("--architecture", required=True)
    prepare.add_argument("--destination", type=Path, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        if arguments.command == "acquire-python-base":
            result = acquire_python_base(arguments.cache_root)
        elif arguments.command == "verify-python-base":
            result = verify_python_base(arguments.cache_root)
        elif arguments.command == "acquire-wheels":
            result = acquire_wheels(arguments.cache_root, arguments.architecture)
        elif arguments.command == "verify-wheels":
            result = verify_wheels(arguments.cache_root, arguments.architecture)
        else:
            result = prepare_wheel_context(
                arguments.cache_root,
                arguments.architecture,
                arguments.destination,
            )
    except DependencyArtifactError as error:
        print(json.dumps({"status": "error", "code": error.code}, sort_keys=True))
        return 1
    print(json.dumps({"status": "ok", "result": result}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
