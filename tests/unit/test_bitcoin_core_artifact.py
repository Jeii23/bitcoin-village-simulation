from __future__ import annotations

import io
import os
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


@pytest.mark.parametrize("home_state", ["absent", "empty", "hostile"])
def test_key_inspection_ignores_user_gnupg_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, home_state: str
) -> None:
    if home_state == "absent":
        monkeypatch.delenv("HOME", raising=False)
    elif home_state == "empty":
        monkeypatch.setenv("HOME", "")
    else:
        hostile = tmp_path / "hostile-home"
        gnupg = hostile / ".gnupg"
        gnupg.mkdir(parents=True, mode=0o700)
        (gnupg / "gpg.conf").write_text(
            "this-option-must-never-be-read\n", encoding="ascii"
        )
        (gnupg / "pubring.kbx").write_bytes(b"unrelated-host-keyring")
        monkeypatch.setenv("HOME", os.fspath(hostile))

    signer = artifact.REQUIRED_SIGNERS[0]
    primary, fingerprints = artifact.inspect_key_fingerprints(ROOT / signer.key_path)
    assert primary == signer.primary_fingerprint
    assert signer.signing_fingerprint in fingerprints


def test_gpg_subprocess_has_explicit_private_home_and_no_home_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    homedir = tmp_path / "gnupg"
    homedir.mkdir(mode=0o700)
    captured: dict[str, object] = {}

    def run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        captured["command"] = command
        captured["environment"] = kwargs["env"]
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(artifact.subprocess, "run", run)
    monkeypatch.setenv("HOME", os.fspath(tmp_path / "hostile"))
    command = artifact._isolated_gpg_arguments("gpg", homedir, ["--version"])
    artifact._run_gpg(command)

    assert captured["command"] == command
    environment = captured["environment"]
    assert isinstance(environment, dict)
    assert "HOME" not in environment
    assert environment["GNUPGHOME"] == os.fspath(homedir)
    assert command[1:5] == ["--homedir", os.fspath(homedir), "--no-options", "--version"]


def test_signature_verification_uses_pinned_signature_time_and_rejects_expiry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    key = tmp_path / "key.gpg"
    key.write_bytes(b"synthetic-public-key")
    manifest = tmp_path / "SHA256SUMS"
    signatures = tmp_path / "SHA256SUMS.asc"
    manifest.write_bytes(b"manifest")
    signatures.write_bytes(b"signature")
    signing = "A" * 40
    primary = "B" * 40
    signer = artifact.RequiredSigner(
        name="synthetic",
        key_path=key.name,
        source_sha256=artifact.sha256_file(key),
        primary_fingerprint=primary,
        signing_fingerprint=signing,
        signature_created=1_700_000_000,
    )
    monkeypatch.setattr(artifact, "REQUIRED_SIGNERS", (signer,))
    commands: list[list[str]] = []

    def runner(arguments: list[str]) -> subprocess.CompletedProcess[str]:
        commands.append(arguments)
        if "--with-colons" in arguments:
            output = "\n".join(
                ("pub:::::::::", f"fpr:::::::::{primary}:", "sub:::::::::", f"fpr:::::::::{signing}:")
            )
            return subprocess.CompletedProcess(arguments, 0, output, "")
        if "--verify" in arguments:
            output = (
                f"[GNUPG:] VALIDSIG {signing} 20231114 1700000000 "
                f"0 4 0 1 8 00 {primary}\n"
            )
            return subprocess.CompletedProcess(arguments, 0, output, "")
        return subprocess.CompletedProcess(arguments, 0, "", "")

    records = artifact.verify_required_signatures(
        manifest, signatures, repository_root=tmp_path, runner=runner
    )
    verify_command = next(command for command in commands if "--verify" in command)
    assert records[0]["signature_created"] == "1700000000"
    assert verify_command[verify_command.index("--faked-system-time") + 1] == "1700000000!"
    assert all("--homedir" in command and "--no-options" in command for command in commands)
    inspection_home = commands[0][commands[0].index("--homedir") + 1]
    verification_home = verify_command[verify_command.index("--homedir") + 1]
    assert inspection_home != verification_home

    def expired_runner(arguments: list[str]) -> subprocess.CompletedProcess[str]:
        if "--with-colons" in arguments:
            output = "\n".join(
                ("pub:::::::::", f"fpr:::::::::{primary}:", "sub:::::::::", f"fpr:::::::::{signing}:")
            )
            return subprocess.CompletedProcess(arguments, 0, output, "")
        if "--verify" in arguments:
            return subprocess.CompletedProcess(
                arguments, 1, f"[GNUPG:] EXPKEYSIG {signing}\n", ""
            )
        return subprocess.CompletedProcess(arguments, 0, "", "")

    with pytest.raises(artifact.ArtifactError, match="required_signature_invalid"):
        artifact.verify_required_signatures(
            manifest, signatures, repository_root=tmp_path, runner=expired_runner
        )


def test_signature_valid_at_release_does_not_fail_after_later_key_expiry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    signature_time = 1_700_003_600
    fixture = ROOT / "tests" / "fixtures" / "gpg"
    key = fixture / "expired-later-public.asc"
    manifest = fixture / "expired-later-manifest.txt"
    signature = fixture / "expired-later-signature.asc"
    fingerprint, fingerprints = artifact.inspect_key_fingerprints(key)
    assert fingerprints == frozenset({fingerprint})

    current_home = tmp_path / "current-verification-home"
    current_home.mkdir(mode=0o700)
    imported = artifact._run_gpg(
        artifact._isolated_gpg_arguments(
            "gpg",
            current_home,
            ["--batch", "--quiet", "--no-autostart", "--import", os.fspath(key)],
        )
    )
    assert imported.returncode == 0
    current_status = artifact._run_gpg(
        artifact._isolated_gpg_arguments(
            "gpg",
            current_home,
            [
                "--batch",
                "--quiet",
                "--no-autostart",
                "--status-fd",
                "1",
                "--verify",
                os.fspath(signature),
                os.fspath(manifest),
            ],
        )
    )
    assert "[GNUPG:] EXPKEYSIG " in current_status.stdout

    signer = artifact.RequiredSigner(
        name="synthetic-expired-later",
        key_path=key.relative_to(ROOT).as_posix(),
        source_sha256=artifact.sha256_file(key),
        primary_fingerprint=fingerprint,
        signing_fingerprint=fingerprint,
        signature_created=signature_time,
    )
    monkeypatch.setattr(artifact, "REQUIRED_SIGNERS", (signer,))
    records = artifact.verify_required_signatures(
        manifest, signature, repository_root=ROOT
    )
    assert records[0]["status"] == "valid"
    assert records[0]["signature_created"] == str(signature_time)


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

    recovered = artifact.prepare_context("amd64", tmp_path)
    assert recovered["prepared_binaries"]["bitcoind"] == artifact.sha256_file(daemon)
    assert daemon.read_bytes() == b"verified-daemon"
    quarantined = list((tmp_path / "quarantine" / artifact.VERSION).glob("*invalid"))
    assert any("linux-amd64" in path.name for path in quarantined)


def test_invalid_manifest_is_quarantined_without_touching_unrelated_cache_data(
    tmp_path: Path,
) -> None:
    release = tmp_path / artifact.VERSION
    release.mkdir(parents=True)
    manifest = release / "SHA256SUMS"
    manifest.write_bytes(b"malformed manifest\n")
    sentinel = tmp_path / "unrelated-sentinel"
    sentinel.write_bytes(b"preserve")

    with pytest.raises(artifact.ArtifactError, match="manifest_line_invalid"):
        artifact.verify_offline("amd64", tmp_path)

    assert not manifest.exists()
    assert sentinel.read_bytes() == b"preserve"
    quarantined = list((tmp_path / "quarantine" / artifact.VERSION).glob("*invalid"))
    assert len(quarantined) == 1
    assert quarantined[0].read_bytes() == b"malformed manifest\n"


def test_invalid_signature_and_corrupt_archive_quarantine_only_exact_entries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    release = tmp_path / artifact.VERSION
    release.mkdir(parents=True)
    spec = artifact.artifact_spec("amd64")
    manifest = release / "SHA256SUMS"
    signature = release / "SHA256SUMS.asc"
    archive = release / spec.archive_name
    manifest.write_text(f"{spec.checksum}  {spec.archive_name}\n", encoding="ascii")
    signature.write_bytes(b"invalid-signature")
    archive.write_bytes(b"corrupt-archive")
    monkeypatch.setattr(
        artifact,
        "verify_required_signatures",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            artifact.ArtifactError("required_signature_invalid")
        ),
    )

    with pytest.raises(artifact.ArtifactError, match="required_signature_invalid"):
        artifact.verify_offline("amd64", tmp_path)
    assert manifest.exists()
    assert archive.exists()
    assert not signature.exists()

    signature.write_bytes(b"synthetic-valid-signature")
    monkeypatch.setattr(artifact, "verify_required_signatures", lambda *_args, **_kwargs: ())
    with pytest.raises(artifact.ArtifactError, match="archive_checksum_mismatch"):
        artifact.verify_offline("amd64", tmp_path)
    assert manifest.exists()
    assert signature.exists()
    assert not archive.exists()


def test_interrupted_acquisition_is_quarantined_and_reacquired_atomically(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    release = tmp_path / artifact.VERSION
    release.mkdir(parents=True)
    spec = artifact.artifact_spec("amd64")
    interrupted = release / ".acquire-amd64"
    interrupted.mkdir()
    (interrupted / ".SHA256SUMS.part").write_bytes(b"partial")
    sentinel = tmp_path / "unrelated-sentinel"
    sentinel.write_bytes(b"preserve")
    payloads = {
        artifact.MANIFEST_URL: f"{spec.checksum}  {spec.archive_name}\n".encode("ascii"),
        artifact.SIGNATURE_URL: b"synthetic-signatures",
        f"{artifact.RELEASE_ROOT}/{spec.archive_name}": b"synthetic-archive",
    }

    def unavailable_then_valid(_architecture: str, _cache_root: Path) -> dict[str, object]:
        if (release / spec.archive_name).exists():
            return {"offline_verified": True}
        raise artifact.ArtifactError("manifest_unavailable")

    def download(url: str, destination: Path, *, maximum: int) -> None:
        assert len(payloads[url]) <= maximum
        destination.write_bytes(payloads[url])

    monkeypatch.setattr(artifact, "verify_offline", unavailable_then_valid)
    monkeypatch.setattr(artifact, "_download", download)
    monkeypatch.setattr(
        artifact,
        "_verify_release",
        lambda _spec, _release: {"offline_verified": True},
    )

    result = artifact.acquire("amd64", tmp_path)

    assert result == {"offline_verified": True}
    assert sentinel.read_bytes() == b"preserve"
    assert (release / "SHA256SUMS").read_bytes() == payloads[artifact.MANIFEST_URL]
    assert (release / "SHA256SUMS.asc").read_bytes() == payloads[artifact.SIGNATURE_URL]
    assert (release / spec.archive_name).read_bytes() == payloads[
        f"{artifact.RELEASE_ROOT}/{spec.archive_name}"
    ]
    assert not interrupted.exists()
    quarantined = list((tmp_path / "quarantine" / artifact.VERSION).glob("*invalid"))
    assert any("acquire-amd64" in path.name for path in quarantined)


def test_release_cache_symlink_is_quarantined_without_following_target(
    tmp_path: Path,
) -> None:
    cache = tmp_path / "cache"
    cache.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    sentinel = outside / "sentinel"
    sentinel.write_bytes(b"preserve")
    (cache / artifact.VERSION).symlink_to(outside, target_is_directory=True)

    with pytest.raises(artifact.ArtifactError, match="cache_path_invalid"):
        artifact.verify_offline("amd64", cache)

    assert sentinel.read_bytes() == b"preserve"
    assert not os.path.lexists(cache / artifact.VERSION)
    quarantined = list((cache / "quarantine" / artifact.VERSION).glob("*invalid"))
    assert len(quarantined) == 1
    assert quarantined[0].is_symlink()


def test_structurally_corrupt_archive_is_quarantined_during_preparation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    release = tmp_path / artifact.VERSION
    release.mkdir()
    spec = artifact.artifact_spec("amd64")
    archive = release / spec.archive_name
    archive.write_bytes(b"not-a-tar-archive")
    sentinel = tmp_path / "unrelated-sentinel"
    sentinel.write_bytes(b"preserve")
    monkeypatch.setattr(
        artifact,
        "verify_offline",
        lambda _architecture, _cache_root: {"offline_verified": True},
    )

    with pytest.raises(artifact.ArtifactError, match="archive_invalid"):
        artifact.prepare_context("amd64", tmp_path)

    assert not archive.exists()
    assert sentinel.read_bytes() == b"preserve"
    quarantined = list((tmp_path / "quarantine" / artifact.VERSION).glob("*invalid"))
    assert len(quarantined) == 1
    assert quarantined[0].read_bytes() == b"not-a-tar-archive"
