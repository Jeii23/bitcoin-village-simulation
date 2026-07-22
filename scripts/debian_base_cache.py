#!/usr/bin/env python3
"""Acquire and verify the pinned Debian Phase 2 base as a local OCI layout."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import urllib.error
import urllib.request
from pathlib import Path
from typing import Final, Mapping
from urllib.parse import urlencode, urlsplit

BASE_REFERENCE: Final = (
    "debian:bookworm-20260713-slim@"
    "sha256:7b140f374b289a7c2befc338f42ebe6441b7ea838a042bbd5acbfca6ec875818"
)
BASE_INDEX_DIGEST: Final = (
    "sha256:7b140f374b289a7c2befc338f42ebe6441b7ea838a042bbd5acbfca6ec875818"
)
BASE_PLATFORM_DIGESTS: Final = {
    "amd64": "sha256:63a496b5d3b99214b39f5ed70eb71a61e590a77979c79cbee4faf991f8c0783e",
    "arm64": "sha256:9b67294679b30e5d6ab257b40594feeb4a4b81f7fcf4131f4decf0d6a212a9b0",
}
TOKEN_ROOT: Final = "https://auth.docker.io/token"
REGISTRY_ROOT: Final = "https://registry-1.docker.io/v2/library/debian"
REGISTRY_REPOSITORY: Final = "library/debian"
SCHEMA_VERSION: Final = "phase02-base-cache-v1"
MAX_TOKEN_BYTES: Final = 64 * 1024
MAX_INDEX_BYTES: Final = 4 * 1024 * 1024
MAX_MANIFEST_BYTES: Final = 4 * 1024 * 1024
MAX_CONFIG_BYTES: Final = 4 * 1024 * 1024
MAX_LAYER_BYTES: Final = 128 * 1024 * 1024
MAX_TOTAL_LAYER_BYTES: Final = 256 * 1024 * 1024
MAX_LAYERS: Final = 32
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


class BaseCacheError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class _RegistryRedirectHandler(urllib.request.HTTPRedirectHandler):
    _ALLOWED_HOSTS = frozenset(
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
        if parsed.scheme != "https" or parsed.hostname not in self._ALLOWED_HOSTS:
            raise BaseCacheError("base_registry_redirect_forbidden")
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None and parsed.hostname != urlsplit(req.full_url).hostname:
            redirected.remove_header("Authorization")
        return redirected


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
        raise BaseCacheError("unsupported_architecture") from None


def cache_directory(cache_root: Path, architecture: str) -> Path:
    return cache_root / normalize_architecture(architecture)


def oci_layout_directory(cache_root: Path, architecture: str) -> Path:
    return cache_directory(cache_root, architecture) / "oci"


def _require_directory_chain(path: Path, *, create: bool) -> None:
    absolute = path.absolute()
    current = Path(absolute.anchor)
    for component in absolute.parts[1:]:
        current /= component
        try:
            metadata = os.lstat(current)
        except FileNotFoundError:
            if not create:
                return
            try:
                os.mkdir(current, mode=0o700)
                metadata = os.lstat(current)
            except OSError:
                raise BaseCacheError("base_cache_path_invalid") from None
        except OSError:
            raise BaseCacheError("base_cache_path_invalid") from None
        if not stat.S_ISDIR(metadata.st_mode) or stat.S_ISLNK(metadata.st_mode):
            raise BaseCacheError("base_cache_path_invalid")


def _sha256(raw: bytes) -> str:
    return f"sha256:{hashlib.sha256(raw).hexdigest()}"


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode(
        "utf-8"
    )


def _read_http_response(
    url: str, *, maximum: int, headers: Mapping[str, str] | None = None
) -> tuple[bytes, Mapping[str, str]]:
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or parsed.hostname
        not in {"auth.docker.io", "registry-1.docker.io"}
    ):
        raise BaseCacheError("base_registry_source_forbidden")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "bitcoin-village-phase02/1", **dict(headers or {})},
        method="GET",
    )
    try:
        opener = urllib.request.build_opener(_RegistryRedirectHandler())
        with opener.open(request, timeout=30) as response:
            final = urlsplit(response.geturl())
            if (
                final.scheme != "https"
                or final.hostname not in _RegistryRedirectHandler._ALLOWED_HOSTS
            ):
                raise BaseCacheError("base_registry_redirect_forbidden")
            output = bytearray()
            while True:
                chunk = response.read(min(1024 * 1024, maximum + 1 - len(output)))
                if not chunk:
                    break
                output.extend(chunk)
                if len(output) > maximum:
                    raise BaseCacheError("base_registry_object_too_large")
            if not output:
                raise BaseCacheError("base_registry_object_empty")
            return bytes(output), dict(response.headers.items())
    except BaseCacheError:
        raise
    except (OSError, TimeoutError, urllib.error.URLError):
        raise BaseCacheError("base_registry_unavailable") from None


def _registry_token() -> str:
    query = urlencode(
        {
            "service": "registry.docker.io",
            "scope": f"repository:{REGISTRY_REPOSITORY}:pull",
        }
    )
    raw, _headers = _read_http_response(
        f"{TOKEN_ROOT}?{query}", maximum=MAX_TOKEN_BYTES
    )
    try:
        value = json.loads(raw)
        token = value.get("token") if isinstance(value, dict) else None
    except json.JSONDecodeError:
        raise BaseCacheError("base_registry_token_invalid") from None
    if not isinstance(token, str) or not 32 <= len(token) <= 16 * 1024:
        raise BaseCacheError("base_registry_token_invalid")
    return token


def _registry_object(
    token: str,
    category: str,
    digest: str,
    *,
    maximum: int,
    accept: str,
) -> bytes:
    if category not in {"manifests", "blobs"} or not _DIGEST_RE.fullmatch(digest):
        raise BaseCacheError("base_registry_request_invalid")
    raw, headers = _read_http_response(
        f"{REGISTRY_ROOT}/{category}/{digest}",
        maximum=maximum,
        headers={"Authorization": f"Bearer {token}", "Accept": accept},
    )
    if _sha256(raw) != digest:
        raise BaseCacheError("base_registry_digest_mismatch")
    declared = headers.get("Docker-Content-Digest") or headers.get(
        "docker-content-digest"
    )
    if declared is not None and declared != digest:
        raise BaseCacheError("base_registry_digest_mismatch")
    return raw


def _parse_json(raw: bytes, code: str) -> dict[str, object]:
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise BaseCacheError(code) from None
    if not isinstance(value, dict):
        raise BaseCacheError(code)
    return value


def _platform_descriptor(
    index: Mapping[str, object], architecture: str
) -> dict[str, object]:
    media_type = index.get("mediaType")
    manifests = index.get("manifests")
    if index.get("schemaVersion") != 2 or media_type not in _INDEX_MEDIA_TYPES:
        raise BaseCacheError("base_index_invalid")
    if not isinstance(manifests, list) or not manifests or len(manifests) > 64:
        raise BaseCacheError("base_index_invalid")
    matches: list[dict[str, object]] = []
    for item in manifests:
        if not isinstance(item, dict):
            raise BaseCacheError("base_index_invalid")
        platform = item.get("platform")
        if not isinstance(platform, dict):
            continue
        if platform.get("os") != "linux" or platform.get("architecture") != architecture:
            continue
        if architecture == "arm64" and platform.get("variant") not in {None, "v8"}:
            continue
        matches.append(item)
    if len(matches) != 1:
        raise BaseCacheError("base_platform_ambiguous")
    descriptor = matches[0]
    if descriptor.get("digest") != BASE_PLATFORM_DIGESTS[architecture]:
        raise BaseCacheError("base_platform_digest_mismatch")
    if descriptor.get("mediaType") not in _MANIFEST_MEDIA_TYPES:
        raise BaseCacheError("base_platform_media_type_invalid")
    size = descriptor.get("size")
    if not isinstance(size, int) or not 0 < size <= MAX_MANIFEST_BYTES:
        raise BaseCacheError("base_platform_size_invalid")
    return descriptor


def _image_descriptors(
    manifest: Mapping[str, object], architecture: str
) -> tuple[dict[str, object], list[dict[str, object]]]:
    if (
        manifest.get("schemaVersion") != 2
        or manifest.get("mediaType") not in _MANIFEST_MEDIA_TYPES
    ):
        raise BaseCacheError("base_manifest_invalid")
    config = manifest.get("config")
    layers = manifest.get("layers")
    if not isinstance(config, dict) or not isinstance(layers, list):
        raise BaseCacheError("base_manifest_invalid")
    if not 1 <= len(layers) <= MAX_LAYERS or not all(
        isinstance(item, dict) for item in layers
    ):
        raise BaseCacheError("base_layers_invalid")
    config_digest = config.get("digest")
    config_size = config.get("size")
    if (
        config.get("mediaType") not in _CONFIG_MEDIA_TYPES
        or not isinstance(config_digest, str)
        or not _DIGEST_RE.fullmatch(config_digest)
        or not isinstance(config_size, int)
        or not 0 < config_size <= MAX_CONFIG_BYTES
    ):
        raise BaseCacheError("base_config_descriptor_invalid")
    layer_values = list(layers)
    digests: set[str] = {config_digest}
    total = 0
    for layer in layer_values:
        digest = layer.get("digest")
        size = layer.get("size")
        if (
            layer.get("mediaType") not in _LAYER_MEDIA_TYPES
            or not isinstance(digest, str)
            or not _DIGEST_RE.fullmatch(digest)
            or digest in digests
            or not isinstance(size, int)
            or not 0 < size <= MAX_LAYER_BYTES
        ):
            raise BaseCacheError("base_layer_descriptor_invalid")
        digests.add(digest)
        total += size
        if total > MAX_TOTAL_LAYER_BYTES:
            raise BaseCacheError("base_layers_too_large")
    del architecture
    return config, layer_values


def _write_new(path: Path, raw: bytes) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(descriptor, "wb", closefd=False) as handle:
                handle.write(raw)
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            os.close(descriptor)
    except OSError:
        raise BaseCacheError("base_cache_write_failed") from None


def _read_regular(path: Path, maximum: int, code: str) -> bytes:
    try:
        metadata = os.lstat(path)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or metadata.st_nlink != 1
            or metadata.st_size <= 0
            or metadata.st_size > maximum
        ):
            raise BaseCacheError(code)
        return path.read_bytes()
    except BaseCacheError:
        raise
    except OSError:
        raise BaseCacheError(code) from None


def _blob_path(directory: Path, digest: str) -> Path:
    if not _DIGEST_RE.fullmatch(digest):
        raise BaseCacheError("base_blob_digest_invalid")
    return directory / "oci" / "blobs" / "sha256" / digest[7:]


def _expected_inventory(
    config: Mapping[str, object], layers: list[dict[str, object]], platform_digest: str
) -> tuple[set[str], set[str]]:
    digests = [platform_digest, str(config["digest"])] + [
        str(layer["digest"]) for layer in layers
    ]
    files = {
        "base.json",
        "source-index.json",
        "oci/oci-layout",
        "oci/index.json",
        *(f"oci/blobs/sha256/{digest[7:]}" for digest in digests),
    }
    directories = {"oci", "oci/blobs", "oci/blobs/sha256"}
    return files, directories


def _verify_cache_directory(directory: Path, architecture: str) -> dict[str, object]:
    source_index_raw = _read_regular(
        directory / "source-index.json", MAX_INDEX_BYTES, "base_source_index_invalid"
    )
    if _sha256(source_index_raw) != BASE_INDEX_DIGEST:
        raise BaseCacheError("base_index_digest_mismatch")
    source_index = _parse_json(source_index_raw, "base_index_invalid")
    platform_descriptor = _platform_descriptor(source_index, architecture)
    platform_digest = str(platform_descriptor["digest"])
    manifest_raw = _read_regular(
        _blob_path(directory, platform_digest),
        MAX_MANIFEST_BYTES,
        "base_manifest_blob_invalid",
    )
    if len(manifest_raw) != platform_descriptor["size"] or _sha256(
        manifest_raw
    ) != platform_digest:
        raise BaseCacheError("base_manifest_digest_mismatch")
    manifest = _parse_json(manifest_raw, "base_manifest_invalid")
    config, layers = _image_descriptors(manifest, architecture)

    config_digest = str(config["digest"])
    config_raw = _read_regular(
        _blob_path(directory, config_digest),
        MAX_CONFIG_BYTES,
        "base_config_blob_invalid",
    )
    if len(config_raw) != config["size"] or _sha256(config_raw) != config_digest:
        raise BaseCacheError("base_config_digest_mismatch")
    config_value = _parse_json(config_raw, "base_config_invalid")
    if config_value.get("architecture") != architecture or config_value.get("os") != "linux":
        raise BaseCacheError("base_config_platform_mismatch")

    layer_digests: list[str] = []
    for layer in layers:
        digest = str(layer["digest"])
        raw = _read_regular(
            _blob_path(directory, digest), MAX_LAYER_BYTES, "base_layer_blob_invalid"
        )
        if len(raw) != layer["size"] or _sha256(raw) != digest:
            raise BaseCacheError("base_layer_digest_mismatch")
        layer_digests.append(digest)

    layout_value = _parse_json(
        _read_regular(directory / "oci" / "oci-layout", 1024, "oci_layout_invalid"),
        "oci_layout_invalid",
    )
    if layout_value != {"imageLayoutVersion": "1.0.0"}:
        raise BaseCacheError("oci_layout_invalid")
    layout_index = _parse_json(
        _read_regular(directory / "oci" / "index.json", MAX_INDEX_BYTES, "oci_index_invalid"),
        "oci_index_invalid",
    )
    expected_layout_descriptor = {
        "digest": platform_digest,
        "mediaType": platform_descriptor["mediaType"],
        "platform": {
            "architecture": architecture,
            "os": "linux",
            **({"variant": "v8"} if architecture == "arm64" else {}),
        },
        "size": platform_descriptor["size"],
    }
    if layout_index != {
        "manifests": [expected_layout_descriptor],
        "mediaType": "application/vnd.oci.image.index.v1+json",
        "schemaVersion": 2,
    }:
        raise BaseCacheError("oci_index_invalid")

    computed = {
        "schema_version": SCHEMA_VERSION,
        "reference": BASE_REFERENCE,
        "index_digest": BASE_INDEX_DIGEST,
        "platform": f"linux/{architecture}",
        "platform_digest": platform_digest,
        "config_digest": config_digest,
        "layer_digests": layer_digests,
        "offline_verified": True,
    }
    metadata = _parse_json(
        _read_regular(directory / "base.json", MAX_INDEX_BYTES, "base_metadata_invalid"),
        "base_metadata_invalid",
    )
    if metadata != computed:
        raise BaseCacheError("base_metadata_mismatch")

    expected_files, expected_directories = _expected_inventory(
        config, layers, platform_digest
    )
    observed_files: set[str] = set()
    observed_directories: set[str] = set()
    try:
        for path in directory.rglob("*"):
            relative = path.relative_to(directory).as_posix()
            item = os.lstat(path)
            if stat.S_ISREG(item.st_mode):
                observed_files.add(relative)
            elif stat.S_ISDIR(item.st_mode):
                observed_directories.add(relative)
            else:
                raise BaseCacheError("base_cache_member_forbidden")
    except OSError:
        raise BaseCacheError("base_cache_inventory_invalid") from None
    if observed_files != expected_files or observed_directories != expected_directories:
        raise BaseCacheError("base_cache_inventory_invalid")
    return computed


def _quarantine_entry(cache_root: Path, entry: Path) -> Path | None:
    root = cache_root.resolve()
    candidate = entry.absolute()
    try:
        parent = candidate.parent.resolve(strict=True)
    except OSError:
        raise BaseCacheError("base_cache_quarantine_boundary_invalid") from None
    if candidate == root or (parent != root and root not in parent.parents):
        raise BaseCacheError("base_cache_quarantine_boundary_invalid")
    if not os.path.lexists(candidate):
        return None
    quarantine = root / "quarantine"
    try:
        quarantine.mkdir(mode=0o700, parents=True, exist_ok=True)
        metadata = os.lstat(quarantine)
    except OSError:
        raise BaseCacheError("base_cache_quarantine_failed") from None
    if not stat.S_ISDIR(metadata.st_mode) or quarantine.is_symlink():
        raise BaseCacheError("base_cache_quarantine_failed")
    relative = candidate.relative_to(root)
    token = hashlib.sha256(relative.as_posix().encode("utf-8")).hexdigest()[:16]
    stem = re.sub(r"[^A-Za-z0-9._-]", "_", relative.as_posix())
    destination = quarantine / f"{stem}.{token}.invalid"
    suffix = 0
    while os.path.lexists(destination):
        suffix += 1
        destination = quarantine / f"{stem}.{token}.{suffix}.invalid"
    try:
        os.rename(candidate, destination)
    except OSError:
        raise BaseCacheError("base_cache_quarantine_failed") from None
    return destination


def verify_base_offline(architecture: str, cache_root: Path) -> dict[str, object]:
    normalized = normalize_architecture(architecture)
    directory = cache_directory(cache_root, normalized)
    _require_directory_chain(cache_root, create=False)
    if not os.path.lexists(directory):
        raise BaseCacheError("base_cache_missing")
    try:
        _require_directory_chain(directory, create=False)
    except BaseCacheError:
        _quarantine_entry(cache_root, directory)
        raise
    try:
        return _verify_cache_directory(directory, normalized)
    except BaseCacheError:
        _quarantine_entry(cache_root, directory)
        raise


def acquire_base(architecture: str, cache_root: Path) -> dict[str, object]:
    normalized = normalize_architecture(architecture)
    _require_directory_chain(cache_root, create=True)
    try:
        return verify_base_offline(normalized, cache_root)
    except BaseCacheError as exc:
        if exc.code in {
            "base_cache_quarantine_boundary_invalid",
            "base_cache_quarantine_failed",
        }:
            raise

    staging = cache_root / f".acquire-{normalized}"
    if os.path.lexists(staging):
        _quarantine_entry(cache_root, staging)
    try:
        staging.mkdir(mode=0o700)
        token = _registry_token()
        index_raw = _registry_object(
            token,
            "manifests",
            BASE_INDEX_DIGEST,
            maximum=MAX_INDEX_BYTES,
            accept=", ".join(sorted(_INDEX_MEDIA_TYPES)),
        )
        index = _parse_json(index_raw, "base_index_invalid")
        platform_descriptor = _platform_descriptor(index, normalized)
        platform_digest = str(platform_descriptor["digest"])
        manifest_raw = _registry_object(
            token,
            "manifests",
            platform_digest,
            maximum=MAX_MANIFEST_BYTES,
            accept=", ".join(sorted(_MANIFEST_MEDIA_TYPES)),
        )
        if len(manifest_raw) != platform_descriptor["size"]:
            raise BaseCacheError("base_manifest_size_mismatch")
        manifest = _parse_json(manifest_raw, "base_manifest_invalid")
        config, layers = _image_descriptors(manifest, normalized)

        platform = {
            "architecture": normalized,
            "os": "linux",
            **({"variant": "v8"} if normalized == "arm64" else {}),
        }
        layout_index = {
            "manifests": [
                {
                    "digest": platform_digest,
                    "mediaType": platform_descriptor["mediaType"],
                    "platform": platform,
                    "size": platform_descriptor["size"],
                }
            ],
            "mediaType": "application/vnd.oci.image.index.v1+json",
            "schemaVersion": 2,
        }
        _write_new(staging / "source-index.json", index_raw)
        _write_new(
            staging / "oci" / "oci-layout",
            _json_bytes({"imageLayoutVersion": "1.0.0"}),
        )
        _write_new(staging / "oci" / "index.json", _json_bytes(layout_index))
        _write_new(_blob_path(staging, platform_digest), manifest_raw)

        config_digest = str(config["digest"])
        config_raw = _registry_object(
            token,
            "blobs",
            config_digest,
            maximum=MAX_CONFIG_BYTES,
            accept="application/octet-stream",
        )
        if len(config_raw) != config["size"]:
            raise BaseCacheError("base_config_size_mismatch")
        _write_new(_blob_path(staging, config_digest), config_raw)
        layer_digests: list[str] = []
        for layer in layers:
            digest = str(layer["digest"])
            raw = _registry_object(
                token,
                "blobs",
                digest,
                maximum=MAX_LAYER_BYTES,
                accept="application/octet-stream",
            )
            if len(raw) != layer["size"]:
                raise BaseCacheError("base_layer_size_mismatch")
            _write_new(_blob_path(staging, digest), raw)
            layer_digests.append(digest)
        metadata = {
            "schema_version": SCHEMA_VERSION,
            "reference": BASE_REFERENCE,
            "index_digest": BASE_INDEX_DIGEST,
            "platform": f"linux/{normalized}",
            "platform_digest": platform_digest,
            "config_digest": config_digest,
            "layer_digests": layer_digests,
            "offline_verified": True,
        }
        _write_new(staging / "base.json", _json_bytes(metadata))
        _verify_cache_directory(staging, normalized)
        final = cache_directory(cache_root, normalized)
        if os.path.lexists(final):
            raise BaseCacheError("base_cache_publish_collision")
        os.rename(staging, final)
    except BaseException:
        if os.path.lexists(staging):
            _quarantine_entry(cache_root, staging)
        raise
    return verify_base_offline(normalized, cache_root)
