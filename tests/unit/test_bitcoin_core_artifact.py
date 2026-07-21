from __future__ import annotations

import io
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import bitcoin_core_artifact as artifact  # noqa: E402


def test_architecture_map_is_closed_and_exact() -> None:
    assert artifact.normalize_architecture("amd64") == "amd64"
    assert artifact.normalize_architecture("x86_64") == "amd64"
    assert artifact.normalize_architecture("arm64") == "arm64"
    assert artifact.normalize_architecture("aarch64") == "arm64"
    assert artifact.artifact_spec("amd64").archive_name == "bitcoin-30.3-x86_64-linux-gnu.tar.gz"
    assert artifact.artifact_spec("arm64").checksum == "a4687d825d8afa62b7b04dd6f3e53ac6bb1d12d8377979c27423c6746eca52f2"
    for value in ("", "386", "ppc64le", "AMD64", "linux/amd64"):
        with pytest.raises(artifact.ArtifactError, match="unsupported_architecture"):
            artifact.normalize_architecture(value)


def test_manifest_parser_requires_canonical_lowercase_unique_entries() -> None:
    expected = artifact.artifact_spec("amd64")
    payload = f"{expected.checksum}  {expected.archive_name}\n".encode("ascii")
    assert artifact.parse_manifest(payload) == {expected.archive_name: expected.checksum}
    with pytest.raises(artifact.ArtifactError, match="manifest_duplicate_filename"):
        artifact.parse_manifest(payload + payload)
    with pytest.raises(artifact.ArtifactError, match="manifest_line_invalid"):
        artifact.parse_manifest(payload.upper())
    with pytest.raises(artifact.ArtifactError, match="manifest_line_invalid"):
        artifact.parse_manifest(payload.replace(b"  ", b" "))
    with pytest.raises(artifact.ArtifactError, match="manifest_encoding_invalid"):
        artifact.parse_manifest(b"\xff")


def test_machine_readable_validsig_parser_tolerates_only_unknown_optional_keys() -> None:
    signing = "CFB16E21C950F67FA95E558F2EEB9F5CC09526C1"
    primary = "E777299FC265DD04793070EB944D35F9AC3DB76A"
    status = "\n".join(
        (
            "[GNUPG:] ERRSIG DEADBEEFDEADBEEF 1 10 00 1760000000 9 UNKNOWN",
            "[GNUPG:] NO_PUBKEY DEADBEEFDEADBEEF",
            f"[GNUPG:] VALIDSIG {signing} 20260714 1784000000 0 4 0 1 10 00 {primary}",
        )
    )
    assert artifact.parse_gpg_status(status) == ((signing, primary, "1784000000"),)
    for fatal in ("BADSIG", "REVKEYSIG", "EXPKEYSIG", "EXPSIG", "KEYREVOKED", "NODATA"):
        with pytest.raises(artifact.ArtifactError, match="required_signature_invalid"):
            artifact.parse_gpg_status(f"[GNUPG:] {fatal} DEADBEEF")


def test_machine_readable_validsig_rejects_malformed_fingerprints() -> None:
    with pytest.raises(artifact.ArtifactError, match="validsig_record_malformed"):
        artifact.parse_gpg_status("[GNUPG:] VALIDSIG ABC 1 2 3 4 5 6 7 8")


def test_tracked_builder_key_bytes_have_exact_primary_and_signing_fingerprints() -> None:
    for signer in artifact.REQUIRED_SIGNERS:
        key_path = ROOT / signer.key_path
        assert artifact.sha256_file(key_path) == signer.source_sha256
        primary, fingerprints = artifact.inspect_key_fingerprints(key_path)
        assert primary == signer.primary_fingerprint
        assert signer.signing_fingerprint in fingerprints


def _tar_bytes(entries: list[tuple[str, bytes, str]]) -> bytes:
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w:gz") as archive:
        for name, content, kind in entries:
            member = tarfile.TarInfo(name)
            if kind == "file":
                member.mode = 0o755
                member.size = len(content)
                archive.addfile(member, io.BytesIO(content))
            elif kind == "directory":
                member.type = tarfile.DIRTYPE
                member.mode = 0o755
                archive.addfile(member)
            elif kind == "symlink":
                member.type = tarfile.SYMTYPE
                member.linkname = "target"
                archive.addfile(member)
    return output.getvalue()


def test_archive_validation_accepts_regular_release_tree(tmp_path: Path) -> None:
    path = tmp_path / "archive.tar.gz"
    path.write_bytes(
        _tar_bytes(
            [
                ("bitcoin-30.3", b"", "directory"),
                ("bitcoin-30.3/bin", b"", "directory"),
                ("bitcoin-30.3/bin/bitcoind", b"binary-a", "file"),
                ("bitcoin-30.3/bin/bitcoin-cli", b"binary-b", "file"),
                ("bitcoin-30.3/README.md", b"metadata", "file"),
            ]
        )
    )
    with tarfile.open(path, "r:gz") as archive:
        members = artifact._validated_members(archive)
    assert "bitcoin-30.3/bin/bitcoind" in members
    assert "bitcoin-30.3/bin/bitcoin-cli" in members


@pytest.mark.parametrize(
    ("name", "kind", "code"),
    [
        ("../escape", "file", "archive_path_unsafe"),
        ("bitcoin-30.3/bin/link", "symlink", "archive_member_type_forbidden"),
        ("bitcoin-30.3/bin/../escape", "file", "archive_path_unsafe"),
        ("bitcoin-31.0/bin/bitcoind", "file", "archive_root_unexpected"),
    ],
)
def test_archive_validation_rejects_unsafe_members(
    tmp_path: Path, name: str, kind: str, code: str
) -> None:
    path = tmp_path / "unsafe.tar.gz"
    path.write_bytes(_tar_bytes([(name, b"payload", kind)]))
    with tarfile.open(path, "r:gz") as archive:
        with pytest.raises(artifact.ArtifactError, match=code):
            artifact._validated_members(archive)


def test_archive_validation_rejects_duplicate_member(tmp_path: Path) -> None:
    path = tmp_path / "duplicate.tar.gz"
    path.write_bytes(
        _tar_bytes(
            [
                ("bitcoin-30.3/bin/bitcoind", b"first", "file"),
                ("bitcoin-30.3/bin/bitcoind", b"second", "file"),
            ]
        )
    )
    with tarfile.open(path, "r:gz") as archive:
        with pytest.raises(artifact.ArtifactError, match="archive_duplicate_member"):
            artifact._validated_members(archive)


def test_key_inspection_rejects_ambiguous_primary_records(tmp_path: Path) -> None:
    key = tmp_path / "key.gpg"
    key.write_bytes(b"synthetic")
    fingerprint_a = "A" * 40
    fingerprint_b = "B" * 40

    def runner(_arguments: list[str]) -> subprocess.CompletedProcess[str]:
        output = "\n".join(
            (
                "pub:::::::::",
                f"fpr:::::::::{fingerprint_a}:",
                "pub:::::::::",
                f"fpr:::::::::{fingerprint_b}:",
            )
        )
        return subprocess.CompletedProcess([], 0, output, "")

    with pytest.raises(artifact.ArtifactError, match="builder_key_ambiguous"):
        artifact.inspect_key_fingerprints(key, runner=runner)


def test_prepared_context_is_revalidated_against_fresh_safe_extraction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    release = tmp_path / artifact.VERSION
    release.mkdir(parents=True)
    spec = artifact.artifact_spec("amd64")
    archive_path = release / spec.archive_name
    archive_path.write_bytes(
        _tar_bytes(
            [
                ("bitcoin-30.3/bin/bitcoind", b"verified-daemon", "file"),
                ("bitcoin-30.3/bin/bitcoin-cli", b"verified-client", "file"),
            ]
        )
    )
    monkeypatch.setattr(
        artifact,
        "verify_offline",
        lambda _architecture, _cache_root: {"offline_verified": True},
    )

    first = artifact.prepare_context("amd64", tmp_path)
    assert first["safe_extraction"] is True
    daemon = release / "linux-amd64/bin/bitcoind"
    daemon.chmod(0o755)
    daemon.write_bytes(b"tampered-daemon")
    daemon.chmod(0o555)

    with pytest.raises(artifact.ArtifactError, match="prepared_context_mismatch"):
        artifact.prepare_context("amd64", tmp_path)
