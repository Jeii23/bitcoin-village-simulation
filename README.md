# Bitcoin Village Simulation

- Status: `ACTIVE`
- Current implementation phase: Phase 0 — `READY_FOR_REVIEW`
- Next phase: Phase 1 — blocked until explicit approval

## Research objective

> How do privacy practices and on-chain transaction patterns emerge when LLM agents, without explicit prior instruction about Bitcoin privacy heuristics, autonomously manage a circular economy based exclusively on Bitcoin?

This project is an independent Python 3.12 research simulator for a Bitcoin-only village. Autonomous LLM agents propose communication and typed actions; a deterministic engine owns physical, economic, and accounting truth. The project is intended to support operational simulation, reproducible experiments, extensible Bitcoin research, and a possible independent paper.

## Security and project boundary

- This is a separate nested project and Git repository.
- `bitcoin-agent-project/` remains an xpub-only, watch-only, unsigned-PSBT system and is not a runtime dependency.
- Signing-capable Bitcoin operations will exist only behind the village's actor-scoped gateway in later approved phases.
- LLMs will not receive Bitcoin Core credentials, wallet passphrases, private keys, seed material, unrestricted RPC, shell access, or evaluator-only truth.
- Existing shared analysis code is read through narrow, pinned adapters; it is not modified as part of this project unless separately approved.

No simulator runtime, wallet, provider, persistence, Docker, or economy behavior has been implemented in Phase 0.

## Canonical documents

| File | Purpose |
| --- | --- |
| `README.md` | Stable project scope, boundaries, and entry point. |
| `PROGRESS.md` | Current phase state and chronological decisions. |
| `IMPLEMENTATION_PHASES.md` | Approved architecture and review-gated implementation plan. |
| `docs/evidence/phase-00.md` | Phase 0 verification evidence. |
| `requirements.in` | Direct development dependency input for the skeleton. |
| `requirements.lock` | Exact Phase 0 development environment pins. |

The root `BITCOIN_VILLAGE_SIMULATION_PLAN.md` is a pointer to the project-local canonical plan, not a second copy.

## Phase protocol

Execute exactly one phase from `IMPLEMENTATION_PHASES.md` per run. Each phase must:

1. stay inside its declared scope;
2. add or update its evidence under `docs/evidence/`;
3. update this project's `PROGRESS.md`;
4. verify protected legacy projects remain unchanged when relevant;
5. stop at `READY_FOR_REVIEW`;
6. wait for Jaume's explicit approval before beginning the next phase.

An agent must never self-approve a phase.

## Phase 0 development surface

The package currently exposes only import metadata so the independent package boundary can be tested. There are deliberately no runtime dependencies. The only locked direct development dependency is `pytest==8.4.1`; its transitive packages are pinned in `requirements.lock`.

Run the Phase 0 checks from this directory:

```bash
PYTHONPATH=src python3 -c "import bitcoin_village; print(bitcoin_village.__version__)"
PYTHONPATH=src python3 -m pytest -q
```

Later phases will add their own setup and operational commands only after review.
