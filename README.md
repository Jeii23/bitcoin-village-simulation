# Bitcoin Village Simulation

- Status: `ACTIVE`
- Canonical architecture plan: `APPROVED`
- Phase 0 implementation: `APPROVED`
- Current implementation phase: Phase 1 — `NOT_STARTED`; plan `APPROVED`
- Next phase: Phase 2 — `NOT_STARTED`

## Research objective

> How do privacy practices and on-chain transaction patterns emerge when LLM agents, without explicit prior instruction about Bitcoin privacy heuristics, autonomously manage a circular economy based exclusively on Bitcoin?

This project is an independent Python 3.12 research simulator for a Bitcoin-only village. Autonomous LLM agents propose communication and typed actions; a deterministic engine owns physical, economic, and accounting truth. The project is intended to support operational simulation, reproducible experiments, extensible Bitcoin research, and a possible independent paper.

## Security and project boundary

- This is a separate nested project and Git repository.
- `bitcoin-agent-project/` remains an xpub-only, watch-only, unsigned-PSBT system and is not a runtime dependency.
- Signing-capable Bitcoin operations will exist only behind the village's actor-scoped gateway in later approved phases.
- LLMs will not receive Bitcoin Core credentials, wallet passphrases, unrestricted RPC, shell access, evaluator-only truth, or routine wallet secrets. An owner-only plaintext backup inspection is allowed solely through a deliberately invoked and acknowledged high-risk action using fictitious regtest funds.
- Existing shared analysis code is read through narrow, pinned adapters; it is not modified as part of this project unless separately approved.

No simulator runtime, wallet, provider, persistence, Docker, or economy behavior has been implemented in Phase 0.

## Locked baseline research controls

- Inhabitants manually choose every transaction input and ordered output, including the existence, value, address, and position of change. The Bitcoin service may estimate, validate, serialize, sign, finalize, and broadcast, but it may not select inputs, create or modify change, repair an invalid proposal, or fall back to an automatically funded wallet transaction.
- Manual construction concerns economic and observable transaction structure; the LLM does not serialize raw transactions, construct scripts, or perform cryptography.
- The initial wallet geometry is versioned as `four_split_40_30_20_10_v1`. Its downstream effect remains a validity consideration even when bootstrap transactions are excluded from reported metrics.
- Wallet seeds and private keys never enter prompts, memories, or routine tool responses automatically. The canonical private research baseline makes encrypted `sealed_export` and owner-only `inspect_plaintext` available, but no material is disclosed unless the owner deliberately invokes the high-risk action with ownership, actor-scoped authorization, and acknowledgement. Public or publishable scenarios may force access to `disabled`; any OpenRouter plaintext exposure is recorded in the run manifest and excluded from ordinary logs, summaries, memories, CLI output, and publishable datasets.
- The baseline remains P2WPKH-only on Core 30.3 regtest, with an exact 1 sat/vB fee target, unconfirmed-input spending, zero-confirmation commercial acceptance after mempool evidence, no RBF or CPFP, and a closed economic supply.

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

1. first receive a dedicated `docs/phases/phase-XX-<slug>.md` execution plan in a planning-only run;
2. stop that plan at `PLAN_READY_FOR_REVIEW` and wait for explicit plan approval;
3. stay inside its approved scope during a later implementation run;
4. add or update its evidence under `docs/evidence/`;
5. update this project's `PROGRESS.md`;
6. verify protected legacy projects remain unchanged when relevant;
7. stop implementation at `READY_FOR_REVIEW`; and
8. wait for explicit implementation approval before preparing the next phase.

Phase 0 is grandfathered because it was implemented before the phase-specific planning requirement. An agent must never self-approve a plan or implementation phase. Phase 0 and the Phase 1 plan have now received explicit user approval; Phase 1 implementation remains `NOT_STARTED` and requires a separate implementation run.

## Phase 0 development surface

The package currently exposes only import metadata so the independent package boundary can be tested. There are deliberately no runtime dependencies. The only locked direct development dependency is `pytest==8.4.1`; its transitive packages are pinned in `requirements.lock`.

Run the Phase 0 checks from this directory:

```bash
PYTHONPATH=src python3 -c "import bitcoin_village; print(bitcoin_village.__version__)"
PYTHONPATH=src python3 -m pytest -q
```

Later phases will add their own setup and operational commands only after review.
