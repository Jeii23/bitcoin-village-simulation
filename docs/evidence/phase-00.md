# Phase 0 Evidence — Project Skeleton and Canonical Ownership

- Date: 2026-07-16
- Status: `READY_FOR_REVIEW`

## Scope

This evidence covers only Phase 0. It proves that the independent project, canonical plan, documentation, package/test skeleton, dependency strategy, and nested Git boundary exist. It does not claim any simulator runtime capability.

## Created project tree

The committed Phase 0 tree contains:

```text
bitcoin-village-simulation/
├── .gitignore
├── IMPLEMENTATION_PHASES.md
├── PROGRESS.md
├── README.md
├── docs/evidence/phase-00.md
├── pyproject.toml
├── requirements.in
├── requirements.lock
├── src/bitcoin_village/__init__.py
└── tests/unit/test_package_import.py
```

The root workspace also contains `BITCOIN_VILLAGE_SIMULATION_PLAN.md`, a pointer to the canonical project-local plan. Root `PROJECTS.md` and `PROGRESS.md` register the new active project.

## Dependency strategy

- Python is constrained to `>=3.12,<3.13`.
- There are no Phase 0 runtime dependencies.
- The setuptools build backend is pinned to `80.9.0`.
- `requirements.in` declares the single direct test dependency, `pytest==8.4.1`.
- `requirements.lock` pins the build backend, pytest, and its locally verified transitive dependencies.
- Later phases must add dependencies deliberately and regenerate/review the lock; Phase 0 does not import code from existing research projects.

## Protected baseline before and after Phase 0

| Protected surface | Baseline |
| --- | --- |
| `bitcoin-agent-project/` | Clean Git tree at `6bae34ebb68e8f2ea15c56e3bc39aad37e7ae5a4` |
| `bitcoin-agent-project/src/bitcoin_ai_agent.py` | SHA-256 `11069136ddc7df6be6830fdcbf2328e6eec7d77725602664042f7a365d1a3433` |
| `bitcoin-agent-project/src/psbt_creator.py` | SHA-256 `6dd2a41aaf576226269dd80bf4234e32ac0c0a36ed4c9016babba708ba4459d3` |
| `bitcoin-agent-project/experiments/experiment_runner.py` | SHA-256 `41adcff6787b4acbc4c7b5f1febf82cb941e7b6c189066042676a1213d64742e` |
| `bitcoin-agent-project/experiments/wallet_baseline_runner.py` | SHA-256 `ffbb961b2e638e956869f34a7b42fe474641555fe7b4dd352a47aeeae68298dd` |
| `analysis/scoring/privacy_scorer_v2.py` | SHA-256 `9b473c2e73e3b536a0b4e467ca244474f13015b521996f10c77dde0432c7bb5b` |
| `TFM/fund_seed_utxo_set.py` | SHA-256 `db0558427ed405074384c505c97307d670453f203ebae47218a8847d9307a971` |
| `tools/boltzmann/` | Commit `ed0b649c6ca4abf0cecb69467de6c4e97e847904`; same two pre-existing modified files |
| `tools/boltzmann/boltzmann/linker/txos_linker.py` | SHA-256 `72c7c713c8b8558deb444c9b266a6baceca2f6468c9e60fa455543a68d3b9072` |
| `tools/boltzmann/boltzmann/utils/bitcoind_rpc_wrapper.py` | SHA-256 `31c0feb98ed83f5ca6f8bca0e026420798621f9d0b2fba2b3263e7caa15c314f` |

No file under these protected surfaces is part of the Phase 0 commit.

## Verification commands

Run from `bitcoin-village-simulation/` unless noted otherwise:

```text
python3 -c 'import sys; sys.path.insert(0, "src"); import bitcoin_village; print(bitcoin_village.__version__)'
/home/jaume/feina/bitcoin-agent-project/.venv/bin/python -m pytest -q
git status --short
git rev-parse HEAD
```

The existing Python 3.12 virtual environment is used only as a test runner because it contains the exact locked Phase 0 build/test versions; no agent package is imported and it is not a project runtime dependency. Protected dependency checks are run from their own directories with `git status --short`, `git rev-parse HEAD`, and `sha256sum` over the files listed above.

## Results

- Package import: PASS; returned version `0.0.0`.
- Pytest with the locked test toolchain: PASS; `1 passed in 0.00s`.
- Locked dependency comparison: PASS for setuptools `80.9.0`, pytest `8.4.1`, iniconfig `2.1.0`, packaging `25.0`, pluggy `1.6.0`, and Pygments `2.19.2`.
- Nested Git repository: initialized on `main`; the final commit hash is reported in the handoff because a commit cannot contain its own object ID.
- Protected dependency comparison: PASS; Git states, commits, and every listed SHA-256 match the pre-edit baseline.

## Review gate

Phase 0 stops at `READY_FOR_REVIEW`. Phase 1 is not eligible until explicit user approval.
