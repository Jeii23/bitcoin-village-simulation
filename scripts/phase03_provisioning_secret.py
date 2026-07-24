#!/usr/bin/env python3
"""Owner-only encrypted Phase 3 provisioning-root boundary."""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import resource
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Final, Sequence

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
SECRETS_DIRECTORY: Final = REPOSITORY_ROOT / "secrets"
ARTIFACT_PATH: Final = SECRETS_DIRECTORY / "phase03-provisioning-root.gpg"
POLICY_ID: Final = "gpg_symmetric_aes256_s2k_v1"
S2K_COUNT: Final = "65011712"


class ProvisioningSecretError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)

    def __repr__(self) -> str:
        return f"ProvisioningSecretError(code={self.code!r})"


def _harden_process() -> None:
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.prctl(4, 0, 0, 0, 0) != 0:
            raise OSError(ctypes.get_errno(), "prctl")
    except (OSError, ValueError):
        raise ProvisioningSecretError("secret_process_hardening_failed") from None


def _verify_directory() -> None:
    try:
        metadata = os.lstat(SECRETS_DIRECTORY)
    except OSError:
        raise ProvisioningSecretError("secret_directory_invalid") from None
    if (
        not stat.S_ISDIR(metadata.st_mode)
        or stat.S_ISLNK(metadata.st_mode)
        or metadata.st_uid != os.geteuid()
        or stat.S_IMODE(metadata.st_mode) != 0o700
    ):
        raise ProvisioningSecretError("secret_directory_invalid")


def verify_artifact() -> dict[str, object]:
    _verify_directory()
    try:
        metadata = os.lstat(ARTIFACT_PATH)
    except OSError:
        raise ProvisioningSecretError("provisioning_artifact_missing") from None
    if (
        not stat.S_ISREG(metadata.st_mode)
        or stat.S_ISLNK(metadata.st_mode)
        or metadata.st_uid != os.geteuid()
        or stat.S_IMODE(metadata.st_mode) != 0o600
        or metadata.st_nlink != 1
        or not 64 <= metadata.st_size <= 4096
    ):
        raise ProvisioningSecretError("provisioning_artifact_invalid")
    home = Path(tempfile.mkdtemp(prefix="bvs-p3-gpg-", dir="/tmp"))
    os.chmod(home, 0o700)
    try:
        result = subprocess.run(
            [
                "gpg",
                "--batch",
                "--no-options",
                "--homedir",
                os.fspath(home),
                "--no-symkey-cache",
                "--list-packets",
                os.fspath(ARTIFACT_PATH),
            ],
            env={"PATH": os.environ.get("PATH", ""), "LANG": "C", "LC_ALL": "C"},
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        raise ProvisioningSecretError("gpg_packet_inspection_failed") from None
    finally:
        shutil.rmtree(home, ignore_errors=True)
    packet = result.stdout + result.stderr
    packet_lower = packet.lower()
    if (
        result.returncode not in {0, 2}
        or "symkey enc packet" not in packet
        or "cipher 9" not in packet
        or "s2k 3" not in packet
        or "hash 10" not in packet
        or "count 65011712" not in packet
        or "encrypted data packet" not in packet
        or "mdc_method: 2" not in packet
        or packet.count(":symkey enc packet:") != 1
        or packet.count(":encrypted data packet:") != 1
        or "invalid packet" in packet_lower
        or "unknown packet" in packet_lower
    ):
        raise ProvisioningSecretError("provisioning_artifact_policy_invalid")
    return {
        "schema_version": "phase03-provisioning-artifact-v1",
        "policy_id": POLICY_ID,
        "artifact_path": "secrets/phase03-provisioning-root.gpg",
        "mode": "0600",
        "owner_uid": metadata.st_uid,
        "link_count": metadata.st_nlink,
        "cipher": "AES256",
        "s2k_mode": 3,
        "s2k_digest": "SHA512",
        "s2k_count": int(S2K_COUNT),
        "integrity_protected": True,
    }


def _read_passphrase_fd(descriptor: int) -> bytearray:
    try:
        metadata = os.fstat(descriptor)
    except OSError:
        raise ProvisioningSecretError("passphrase_fd_invalid") from None
    if (
        descriptor < 0
        or os.isatty(descriptor)
        or not stat.S_ISFIFO(metadata.st_mode)
    ):
        raise ProvisioningSecretError("passphrase_fd_invalid")
    output = bytearray()
    while len(output) <= 1024:
        try:
            chunk = os.read(descriptor, min(256, 1025 - len(output)))
        except OSError:
            raise ProvisioningSecretError("passphrase_fd_invalid") from None
        if not chunk:
            break
        output.extend(chunk)
    if (
        not 1 <= len(output) <= 1024
        or b"\x00" in output
        or b"\n" in output
        or b"\r" in output
    ):
        for index in range(len(output)):
            output[index] = 0
        raise ProvisioningSecretError("passphrase_invalid")
    return output


def _gpg_with_passphrase(
    passphrase: bytearray,
    arguments: list[str],
    *,
    stdin: bytes | None,
) -> subprocess.CompletedProcess[bytes]:
    read_fd, write_fd = os.pipe()
    try:
        os.set_inheritable(read_fd, True)
        os.write(write_fd, bytes(passphrase) + b"\n")
        os.close(write_fd)
        write_fd = -1
        command = [
            "gpg",
            "--batch",
            "--no-options",
            "--pinentry-mode",
            "loopback",
            "--passphrase-fd",
            str(read_fd),
            "--no-symkey-cache",
            *arguments,
        ]
        try:
            return subprocess.run(
                command,
                input=stdin,
                env={"PATH": os.environ.get("PATH", ""), "LANG": "C", "LC_ALL": "C"},
                pass_fds=(read_fd,),
                capture_output=True,
                timeout=120,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            raise ProvisioningSecretError("gpg_operation_failed") from None
    finally:
        os.close(read_fd)
        if write_fd >= 0:
            os.close(write_fd)


def initialize_artifact(passphrase_fd: int) -> dict[str, object]:
    _harden_process()
    _verify_directory()
    if os.path.lexists(ARTIFACT_PATH):
        raise ProvisioningSecretError("provisioning_artifact_exists")
    passphrase = _read_passphrase_fd(passphrase_fd)
    root = bytearray(os.urandom(32))
    home = Path(tempfile.mkdtemp(prefix="bvs-p3-gpg-", dir="/tmp"))
    os.chmod(home, 0o700)
    temporary = ARTIFACT_PATH.with_name(".phase03-provisioning-root.gpg.part")
    previous_umask = os.umask(0o077)
    try:
        result = _gpg_with_passphrase(
            passphrase,
            [
                "--homedir",
                os.fspath(home),
                "--cipher-algo",
                "AES256",
                "--s2k-digest-algo",
                "SHA512",
                "--s2k-mode",
                "3",
                "--s2k-count",
                S2K_COUNT,
                "--compress-algo",
                "none",
                "--force-mdc",
                "--symmetric",
                "--output",
                os.fspath(temporary),
            ],
            stdin=bytes(root),
        )
        if result.returncode != 0:
            raise ProvisioningSecretError("provisioning_artifact_encryption_failed")
        os.chmod(temporary, 0o600)
        os.replace(temporary, ARTIFACT_PATH)
        return verify_artifact()
    finally:
        os.umask(previous_umask)
        temporary.unlink(missing_ok=True)
        shutil.rmtree(home, ignore_errors=True)
        for value in (passphrase, root):
            for index in range(len(value)):
                value[index] = 0
            value.clear()


def decrypt_artifact(passphrase_fd: int) -> bytearray:
    _harden_process()
    verify_artifact()
    passphrase = _read_passphrase_fd(passphrase_fd)
    home = Path(tempfile.mkdtemp(prefix="bvs-p3-gpg-", dir="/tmp"))
    os.chmod(home, 0o700)
    try:
        result = _gpg_with_passphrase(
            passphrase,
            [
                "--homedir",
                os.fspath(home),
                "--decrypt",
                os.fspath(ARTIFACT_PATH),
            ],
            stdin=None,
        )
        if result.returncode != 0 or len(result.stdout) != 32:
            raise ProvisioningSecretError("provisioning_unlock_failed")
        return bytearray(result.stdout)
    finally:
        shutil.rmtree(home, ignore_errors=True)
        for index in range(len(passphrase)):
            passphrase[index] = 0
        passphrase.clear()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    initialize = subparsers.add_parser("init")
    initialize.add_argument("--passphrase-fd", type=int, required=True)
    verify = subparsers.add_parser("verify")
    verify.set_defaults()
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        result = (
            initialize_artifact(arguments.passphrase_fd)
            if arguments.command == "init"
            else verify_artifact()
        )
    except ProvisioningSecretError as error:
        print(json.dumps({"status": "error", "code": error.code}, sort_keys=True))
        return 1
    print(json.dumps({"status": "ok", "result": result}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
