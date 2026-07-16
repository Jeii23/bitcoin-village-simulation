# Bitcoin Village Simulation Progress

Last updated: 2026-07-16

## Current state

- Project status: `ACTIVE`
- Approved design: `IMPLEMENTATION_PHASES.md`
- Current implementation phase: Phase 0 — `READY_FOR_REVIEW`
- Next phase: Phase 1 — `PENDING_APPROVAL`
- Runtime implementation: none
- Review rule: exactly one phase per run; never self-approve

Phase 0 created the independent project boundary, canonical documentation, dependency/test skeleton, evidence record, and nested Git repository. No Bitcoin Core, wallet, signing, LLM, persistence, economy, government, evaluator, administrator, or experiment behavior has been implemented.

## Phase status

| Phase | Title | Status |
| ---: | --- | --- |
| 0 | Project skeleton and canonical ownership | `READY_FOR_REVIEW` |
| 1 | Security and configuration foundation | `PENDING_APPROVAL` |
| 2 | Dockerized Bitcoin Core 30.3 | `PENDING` |
| 3 | Bitcoin gateway and deterministic bootstrap | `PENDING` |
| 4 | Actor wallet isolation | `PENDING` |
| 5 | Event engine and persistence | `PENDING` |
| 6 | Minimal economy kernel | `PENDING` |
| 7 | PSBT, signing, broadcast, mempool, and mining | `PENDING` |
| 8 | Scripted vertical-slice E2E | `PENDING` |
| 9 | OpenRouter adapter and action schemas | `PENDING` |
| 10 | LLM-backed vertical slice | `PENDING` |
| 11 | Snapshots, replay, clone, and core CLI | `PENDING` |
| 12 | Memory, beliefs, relationships, and communication | `PENDING` |
| 13 | Government observation and hypotheses | `PENDING` |
| 14 | Deterministic evaluator and TxPrivScore | `PENDING` |
| 15 | Administrator and daily summaries | `PENDING` |
| 16 | Full population, needs, production, and markets | `PENDING` |
| 17 | Taxes, welfare, and public spending | `PENDING` |
| 18 | Negotiation, loans, debt, gifts, and shared funds | `PENDING` |
| 19 | Village-centre requests | `PENDING` |
| 20 | Collaborative PSBTs and sealed backups | `PENDING` |
| 21 | Clustering, fingerprinting, and Boltzmann | `PENDING` |
| 22 | Experiment orchestration and validity controls | `PENDING` |
| 23 | Final security, reproducibility, and documentation audit | `PENDING` |

## 2026-07-16 — Phase 0 implemented

### Scope completed

- Created `bitcoin-village-simulation/` as an independent Python 3.12 project.
- Made the approved plan canonical at `IMPLEMENTATION_PHASES.md` and added a root pointer.
- Added stable project context, phase status, package/test skeleton, dependency inputs and lock, minimal repository hygiene, and Phase 0 evidence.
- Added the project to root `PROJECTS.md` and root `PROGRESS.md` because workspace structure and active-project state changed.
- Initialized and committed the nested repository.

### Protected boundaries

- `bitcoin-agent-project/` remains clean at commit `6bae34ebb68e8f2ea15c56e3bc39aad37e7ae5a4`.
- `tools/boltzmann/` remains at commit `ed0b649c6ca4abf0cecb69467de6c4e97e847904` with its same two pre-existing local modifications.
- `analysis/scoring/privacy_scorer_v2.py` remains an external read-only integration target with SHA-256 `9b473c2e73e3b536a0b4e467ca244474f13015b521996f10c77dde0432c7bb5b`.
- `TFM/fund_seed_utxo_set.py` remains untouched with SHA-256 `db0558427ed405074384c505c97307d670453f203ebae47218a8847d9307a971`.

### Verification

The exact commands and results are recorded in `docs/evidence/phase-00.md`.

### Gate

Phase 0 is `READY_FOR_REVIEW`. Do not begin Phase 1 until Jaume explicitly approves Phase 0 and requests continuation.
