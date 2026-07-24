from __future__ import annotations

import os
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"

import sys

sys.path.insert(0, os.fspath(SCRIPTS))
import gateway_dependency_artifact as dependency  # noqa: E402
import phase03_gateway_gate as gate  # noqa: E402
import phase03_source_tree as source_tree  # noqa: E402


def _git(root: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", *arguments],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def _repository(tmp_path: Path) -> Path:
    root = tmp_path / "repository"
    root.mkdir(parents=True)
    _git(root, "init", "-q")
    _git(root, "config", "user.name", "Phase Three Test")
    _git(root, "config", "user.email", "phase3@example.invalid")
    (root / "alpha.txt").write_text("alpha\n", encoding="utf-8")
    executable = root / "script.sh"
    executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    executable.chmod(0o755)
    _git(root, "add", "alpha.txt", "script.sh")
    _git(root, "commit", "-q", "-m", "fixture")
    return root


def test_tree_inventory_and_clean_export_are_byte_identical(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _repository(tmp_path)
    monkeypatch.setattr(source_tree, "REPOSITORY_ROOT", root)
    tree = _git(root, "rev-parse", "HEAD^{tree}")
    inventory, canonical, digest = source_tree.source_inventory(tree)
    destination = tmp_path / "export"
    result = source_tree.export_tree(tree, destination)
    assert result["source_inventory_sha256"] == digest
    assert result["export_equal"] is True
    assert len(inventory["entries"]) == 2
    assert canonical
    assert not (destination / ".git").exists()


def test_source_inventory_rejects_symlinks_and_case_collisions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _repository(tmp_path)
    monkeypatch.setattr(source_tree, "REPOSITORY_ROOT", root)
    (root / "link").symlink_to("alpha.txt")
    _git(root, "add", "link")
    _git(root, "commit", "-q", "-m", "symlink")
    tree = _git(root, "rev-parse", "HEAD^{tree}")
    with pytest.raises(
        source_tree.SourceTreeError,
        match="source_tree_entry_forbidden",
    ):
        source_tree.source_inventory(tree)

    root = _repository(tmp_path / "case")
    monkeypatch.setattr(source_tree, "REPOSITORY_ROOT", root)
    (root / "ALPHA.txt").write_text("collision\n", encoding="utf-8")
    _git(root, "add", "ALPHA.txt")
    _git(root, "commit", "-q", "-m", "case collision")
    tree = _git(root, "rev-parse", "HEAD^{tree}")
    with pytest.raises(
        source_tree.SourceTreeError,
        match="source_tree_case_collision",
    ):
        source_tree.source_inventory(tree)


def test_source_inventory_rejects_gitlinks(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repository(tmp_path)
    monkeypatch.setattr(source_tree, "REPOSITORY_ROOT", root)
    commit = _git(root, "rev-parse", "HEAD")
    _git(root, "update-index", "--add", "--cacheinfo", f"160000,{commit},nested")
    _git(root, "commit", "-q", "-m", "gitlink")
    tree = _git(root, "rev-parse", "HEAD^{tree}")
    with pytest.raises(
        source_tree.SourceTreeError,
        match="source_tree_entry_forbidden",
    ):
        source_tree.source_inventory(tree)


def test_staged_path_gate_is_exact_and_rejects_dirty_canaries(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repository(tmp_path)
    monkeypatch.setattr(source_tree, "REPOSITORY_ROOT", root)
    monkeypatch.setattr(
        source_tree,
        "ALLOWED_RUNTIME_PATHS",
        frozenset({"alpha.txt", "script.sh"}),
    )
    monkeypatch.setattr(
        source_tree,
        "REQUIRED_RUNTIME_PATHS",
        frozenset({"alpha.txt"}),
    )
    base = _git(root, "rev-parse", "HEAD")
    (root / "alpha.txt").write_text("changed\n", encoding="utf-8")
    _git(root, "add", "alpha.txt")
    records = source_tree.inspect_staged_paths(base)
    assert records == [{"status": "M", "path": "alpha.txt"}]

    (root / "unexpected.txt").write_text("unexpected\n", encoding="utf-8")
    _git(root, "add", "unexpected.txt")
    with pytest.raises(
        source_tree.SourceTreeError,
        match="staged_path_set_invalid",
    ):
        source_tree.inspect_staged_paths(base)

    root = _repository(tmp_path / "unstaged")
    monkeypatch.setattr(source_tree, "REPOSITORY_ROOT", root)
    (root / "alpha.txt").write_text("unstaged\n", encoding="utf-8")
    with pytest.raises(
        source_tree.SourceTreeError,
        match="unstaged_source_forbidden",
    ):
        source_tree.inspect_staged_paths(_git(root, "rev-parse", "HEAD"))

    root = _repository(tmp_path / "untracked")
    monkeypatch.setattr(source_tree, "REPOSITORY_ROOT", root)
    (root / "untracked.canary").write_text("canary\n", encoding="utf-8")
    with pytest.raises(
        source_tree.SourceTreeError,
        match="untracked_source_forbidden",
    ):
        source_tree.inspect_staged_paths(_git(root, "rev-parse", "HEAD"))


def test_ignored_and_git_canaries_never_enter_export(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repository(tmp_path)
    monkeypatch.setattr(source_tree, "REPOSITORY_ROOT", root)
    (root / ".git" / "info" / "exclude").write_text(
        "ignored.canary\n",
        encoding="utf-8",
    )
    (root / "ignored.canary").write_text("private canary\n", encoding="utf-8")
    tree = _git(root, "rev-parse", "HEAD^{tree}")
    inventory, canonical, digest = source_tree.source_inventory(tree)
    assert canonical == json.dumps(
        inventory,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode()
    destination = tmp_path / "export"
    source_tree.export_tree(tree, destination)
    assert digest.startswith("sha256:")
    assert not (destination / "ignored.canary").exists()
    assert not (destination / ".git").exists()


def test_export_verifier_rejects_every_extra_or_nonregular_member(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repository(tmp_path)
    monkeypatch.setattr(source_tree, "REPOSITORY_ROOT", root)
    tree = _git(root, "rev-parse", "HEAD^{tree}")
    _inventory, canonical, digest = source_tree.source_inventory(tree)
    destination = tmp_path / "export"
    source_tree.export_tree(tree, destination)
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    inventory_path = state / "source-inventory.json"
    inventory_path.write_bytes(canonical + b"\n")
    inventory_path.chmod(0o600)
    (state / "source.json").write_text(
        json.dumps(
            {
                "implementation_base_commit": _git(root, "rev-parse", "HEAD"),
                "source_tree_oid": tree,
                "source_inventory_sha256": digest,
            },
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(gate, "REPOSITORY_ROOT", destination)
    monkeypatch.setattr(gate, "STATE_DIRECTORY", state)
    monkeypatch.setattr(gate, "SOURCE_INVENTORY", inventory_path)
    assert gate.verify_source_export()["export_equal"] is True

    extra = destination / "ignored.canary"
    extra.write_text("private canary\n", encoding="utf-8")
    with pytest.raises(
        gate.GateError,
        match="source_export_inventory_mismatch",
    ):
        gate.verify_source_export()
    extra.unlink()
    link = destination / "source-link"
    link.symlink_to("alpha.txt")
    with pytest.raises(
        gate.GateError,
        match="source_export_boundary_invalid",
    ):
        gate.verify_source_export()


def test_implementation_commit_tree_must_equal_frozen_tree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repository(tmp_path)
    monkeypatch.setattr(source_tree, "REPOSITORY_ROOT", root)
    commit = _git(root, "rev-parse", "HEAD")
    tree = _git(root, "rev-parse", "HEAD^{tree}")
    assert source_tree.verify_commit_tree(commit, tree)["equal"] is True
    (root / "alpha.txt").write_text("different\n", encoding="utf-8")
    _git(root, "add", "alpha.txt")
    _git(root, "commit", "-q", "-m", "different")
    with pytest.raises(
        source_tree.SourceTreeError,
        match="implementation_commit_tree_mismatch",
    ):
        source_tree.verify_commit_tree(_git(root, "rev-parse", "HEAD"), tree)


def test_gateway_lock_contains_every_verified_platform_hash() -> None:
    lock = (ROOT / "requirements.gateway.lock").read_text(encoding="utf-8")
    for architecture in ("amd64", "arm64"):
        for digest in dependency.WHEEL_SPECS[architecture].values():
            assert f"--hash=sha256:{digest}" in lock
    assert "--require-hashes" not in lock
    assert "http://" not in lock
    assert "https://" not in lock
