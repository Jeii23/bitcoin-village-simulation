# Bitcoin Village Simulation

- Status: `ACTIVE`
- Canonical architecture plan: `APPROVED`
- Phase 0 implementation: `APPROVED`
- Phase 1 implementation: `APPROVED`; plan `APPROVED`
- Phase 2 implementation: `APPROVED`; plan `APPROVED`
- Phase 3 implementation: `APPROVED`; plan `APPROVED`
- Phase 4 implementation: `APPROVED`; plan `APPROVED`
- Phase 5 — implementation `APPROVED`; phase-specific plan `APPROVED`
- Next phase: Phase 6 — implementation `NOT_STARTED`; phase-specific plan `NOT_STARTED`; eligible for a separate planning-only run

## Research objective

> How do privacy practices and on-chain transaction patterns emerge when LLM agents, without explicit prior instruction about Bitcoin privacy heuristics, autonomously manage a circular economy based exclusively on Bitcoin?

This project is an independent Python 3.12 research simulator for a Bitcoin-only village. Autonomous LLM agents propose communication and typed actions; a deterministic engine owns physical, economic, and accounting truth. The project is intended to support operational simulation, reproducible experiments, extensible Bitcoin research, and a possible independent paper.

## Security and project boundary

- This is a separate nested project and Git repository.
- `bitcoin-agent-project/` remains an xpub-only, watch-only, unsigned-PSBT system and is not a runtime dependency.
- Signing-capable Bitcoin operations exist only behind the reviewed gateway boundary. Phase 3 permits only its administrative bootstrap authority; actor-scoped ordinary signing remains a later review-gated phase.
- LLMs will not receive Bitcoin Core credentials, wallet passphrases, unrestricted RPC, shell access, evaluator-only truth, or routine wallet secrets. An owner-only plaintext backup inspection is allowed solely through a deliberately invoked and acknowledged high-risk action using fictitious regtest funds.
- Existing shared analysis code is read through narrow, pinned adapters; it is not modified as part of this project unless separately approved.

Phase 2 adds only the approved Dockerized Bitcoin Core 30.3 regtest foundation: verified official binaries, a reproducible local image, an internal-only Compose network, owner-only local RPC credentials, authenticated health/probes, a persistent development volume, disposable test lifecycles, and deterministic mock time.

Phase 3 implements the approved internal Python 3.12.13 gateway and deterministic closed-supply bootstrap. It creates only encrypted technical-mining and government-treasury administrative wallets, derives sixty final actor destinations transiently from fifteen isolated actor roots, pays them directly in one exact distribution transaction, and seals a private checkpoint at height 102 with `150,000,000` economic sats and behavioral measurement starting at height 103. The ordinary checkpoint surface remains aggregate/read-only, the provisioning root is never mounted, and no actor descriptor is imported into an administrative wallet. Phase 3 is `APPROVED`.

Phase 4 implements the approved actor-wallet isolation boundary without changing that checkpoint. Fifteen deterministic bearer capabilities authorize fifteen encrypted, normally locked default P2WPKH descriptor wallets; each wallet adopts only its actor's four existing outputs. Actor identity comes only from the authenticated capability. The gateway adds neutral wallet, balance, UTXO, history, address, additional-wallet, and exact reservation operations with strict ownership, idempotency, stable unlocked-plus-locked snapshots, persistent Core locks, and no input recommendation or automatic transaction behavior. Phase 4 is `APPROVED`. Phase 5 event-engine/persistence infrastructure is also `APPROVED`; later LLM, economy, cognition, government, evaluator, administrator, signing, Bitcoin transaction, and experiment runtime remain unimplemented.

The Phase 5-specific event-engine and persistence plan is `APPROVED`. It freezes payload-independent engine scheduling and semantic command slots, a closed synthetic event/projection registry, deterministic clock and HMAC randomness, immutable creation identities, a separately owned SQLite repository, incremental non-circular repository-transition hashing, atomic commits, append-only outbox-derived JSONL, separate full-state snapshot hashes, linear integrity/replay audits, the bounded Phase 5 migration pair, proportional local filesystem controls, validated reference IDs, and complete Phase 4 isolation. Future data-bearing runtime/schema changes require separate provenance and run-identity review. The user explicitly approved the complete amended plan on 2026-09-08 after independent external review. The implementation completed Checkpoints A–F and independent final technical review with no blocking finding; the operator explicitly approved it on 2026-09-29. Phase 6 plan and implementation remain `NOT_STARTED`, and a separate Phase 6 planning-only run is now permitted.

The 2026-09-08 amendment completed independent external review and is explicitly approved by the user. It separates complete execution provenance from matched-scenario/block identity, exogenous randomness context, and treatment identity. Exogenous keys, coordinates, and rank tie-breakers exclude treatment-bearing run IDs; authoritative principal/schedule/record IDs remain run-scoped. The plan defines closed synthetic contexts and R1–R7 test requirements without implementing Phase 5.

## Locked baseline research controls

- In the approved initial manual-wallet condition, inhabitants choose every transaction input and ordered output, including the existence, value, address, and position of change. The Bitcoin service may estimate, validate, serialize, sign, finalize, and broadcast, but it may not select inputs, create or modify change, repair an invalid proposal, or fall back to an automatically funded wallet transaction.
- Manual construction concerns economic and observable transaction structure; the LLM does not serialize raw transactions, construct scripts, or perform cryptography.
- The initial wallet geometry is versioned as `four_split_40_30_20_10_v1`. Its downstream effect remains a validity consideration even when bootstrap transactions are excluded from reported metrics.
- Wallet seeds and private keys never enter prompts, memories, or routine tool responses automatically. The canonical private research baseline makes encrypted `sealed_export` and owner-only `inspect_plaintext` available, but no material is disclosed unless the owner deliberately invokes the high-risk action with ownership, actor-scoped authorization, and acknowledgement. Public or publishable scenarios may force access to `disabled`; any OpenRouter plaintext exposure is recorded in the run manifest and excluded from ordinary logs, summaries, memories, CLI output, and publishable datasets.
- The baseline remains P2WPKH-only on Core 30.3 regtest, with an exact 1 sat/vB fee target, unconfirmed-input spending, zero-confirmation commercial acceptance after mempool evidence, no RBF or CPFP, and a closed economic supply.

## Future evidence-grounded cognition

Future research must distinguish absence of explicit privacy instruction from absence of pretrained knowledge, and separate capability, observed behavior, articulation, adaptation, learning, social transmission, and social learning. Rich cognition/reflection is a treatment rather than an assumed neutral baseline. The complete economy/run is the primary replication unit; run counts and durations depend on pilots and analysis requirements. Frozen offline analysts must eventually complement the adaptive government as privacy measurement instruments. These requirements are recorded in roadmap Section 28 and add no cognition, evaluator, or experiment runtime.

Future wallet-control modularity separates payment intent, assigned wallet policy, wallet-specific adapter, normalized result evidence with retained raw provenance, and the Core 30.3 regtest backend. Manual construction remains a condition alongside later pinned Core/Sparrow/other wallet comparators and deterministic heterogeneous assignments. Roadmap Section 10 records the separate review requirement; no Sparrow automation approach or dependency is approved. Phase 5 keeps `wallet_container_ref` opaque and policy-neutral, with no wallet fact, policy registry, actor-visible implementation, adapter, or Phase 4 query/ownership change.

The approved general architecture now requires later agent/world phases to preserve a structured sequence from actor-visible observation through belief or hypothesis, plan, action, result, reflection, behavioural revision, and possible social transmission. Objective world truth, observed events, episodic memories, reflective insights, social/economic/blockchain beliefs, other actors' claims, government claims, and evaluator-only truth remain separate. An LLM may propose source-citing cognitive updates, but the deterministic engine validates identifiers, temporal visibility, ownership, ranges, evidence cycles, and feature flags.

Phase 12 is the dedicated cognitive-memory integration phase. Phase 16 later adds engine-owned need thresholds, hierarchical daily planning, explicit plan interruption, and replanning for the full economy. Government, evaluator, administrator, finance, collaborative-transaction, experiment, and final-audit phases receive scoped follow-on requirements. Future run manifests record cognitive feature flags for full and one-factor ablation conditions. These are planning commitments only: no cognitive schema, migration, prompt, LLM, database, economy, or future-phase runtime implementation exists, and Phases 0–3 remain outside this scope.

The future private researcher administrator is omniscient over non-secret world, economic, Bitcoin-ownership, model-call, private-message, cognitive, government, and evaluator evidence, but is strictly read-only and outside the causal simulation. Its private_researcher, research_summary, and public output profiles respectively return detailed authorized evidence, pseudonymized/aggregated internal results, or allowlisted publication-safe results. No profile returns seed, private-key, wallet-passphrase, RPC-credential, or OpenRouter-credential plaintext. Village-centre adjudication remains a separate non-omniscient component that cannot consume administrator results, evaluator-only truth, or private cognition.

## Canonical documents

| File | Purpose |
| --- | --- |
| `README.md` | Stable project scope, boundaries, and entry point. |
| `PROGRESS.md` | Current phase state and chronological decisions. |
| `IMPLEMENTATION_PHASES.md` | Approved architecture and review-gated implementation plan. |
| `docs/architecture/agent-cognitive-architecture.md` | Normative future cognitive schemas, truth/visibility boundaries, retrieval, reflection, ablations, metrics, tests, and phase ownership. |
| `docs/evidence/phase-00.md` | Phase 0 verification evidence. |
| `docs/phases/phase-01-security-configuration.md` | Approved Phase 1 execution specification. |
| `docs/evidence/phase-01.md` | Phase 1 implementation and validation evidence. |
| `docs/phases/phase-02-bitcoin-core-regtest.md` | Approved Phase 2 execution specification. |
| `docs/evidence/phase-02.md` | Phase 2 implementation and validation evidence. |
| `docs/phases/phase-03-bitcoin-gateway-bootstrap.md` | Approved Phase 3 gateway/bootstrap execution specification. |
| `docs/evidence/phase-03.md` | Phase 3 implementation, reproducibility, bootstrap, recovery, security, and validation evidence. |
| `docs/phases/phase-04-actor-wallet-isolation.md` | Approved Phase 4 actor-wallet isolation plan. |
| `docs/evidence/phase-04.md` | Phase 4 source, build, adoption, isolation, recovery, security, and validation evidence. |
| `docs/phases/phase-05-event-engine-persistence.md` | Approved amended Phase 5 event-engine and persistence plan. |
| `scenarios/profiles/` | Versioned public, research, and private non-secret policy profiles. |
| `requirements.in` | Direct runtime and development dependency inputs. |
| `requirements.lock` | Exact Python 3.12 Phase 1 dependency lock. |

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

Phase 0 is grandfathered because it was implemented before the phase-specific planning requirement. An agent must never self-approve a plan or implementation phase. Phase 0 and the Phase 1–5 plans and implementations are `APPROVED`. Phase 6 plan and implementation are `NOT_STARTED`; its planning requires a separate run.

## Phase 1 security and configuration surface

The package now exposes strict non-secret scenario configuration, explicit scope-separated credential loaders, Linux/POSIX credential-file enforcement, structure-aware secret scanning, recursive redaction, and opt-in safe logging. The Phase 1 review hardening verifies directory components through `O_PATH | O_NOFOLLOW` descriptors, rejects duplicate keys and all YAML aliases, sanitizes complete formatted log output and structural keys, fixes credential error locations to known scope labels, and treats undecodable bytes as opaque sensitive material. Wallet-secret policy values are declarative only: Phase 1 does not access a wallet, export backup material, or transmit plaintext to OpenRouter.

Direct runtime dependencies are pinned to Pydantic `2.11.7` and PyYAML `6.0.2`; direct development dependencies are pytest `8.4.1` and pre-commit `4.6.0`. Gitleaks is independently pinned to native release `8.30.0`, installed under ignored `.tools/`, and accepted only after its directory/stdin finding canaries and clean controls pass.

Run the Phase 1 checks from this directory after installing the exact locked Python dependencies and the verified Gitleaks artifact recorded in `docs/evidence/phase-01.md`:

```bash
PYTHONPATH=src .venv/bin/python -c "import bitcoin_village; print(bitcoin_village.__version__)"
.venv/bin/python -m pytest -q
.venv/bin/python scripts/gitleaks_gate.py canary
.venv/bin/python scripts/gitleaks_gate.py repository
.venv/bin/python scripts/gitleaks_gate.py history
```

Credential loaders accept only an explicitly supplied path. They never search for `.env`, merge workspace configuration, or read process environment variables. Later phases will add operational commands only after their own reviewed plans.

## Phase 2 Bitcoin Core development surface

Phase 2 supports Linux/POSIX on native `amd64` or `arm64`. It requires Docker Engine, Buildx, Compose v2, the static internal subnet `172.30.30.0/29`, and the exact ignored artifact/credential paths described in `docs/phases/phase-02-bitcoin-core-regtest.md`. Credential initialization and verification are deliberately silent.

Run the approved gates from this directory:

```bash
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py doctor
.venv/bin/python scripts/bitcoin_core_artifact.py acquire --architecture amd64 --cache-root .tools/bitcoin-core
.venv/bin/python scripts/bitcoin_core_artifact.py verify-offline --architecture amd64 --cache-root .tools/bitcoin-core
.venv/bin/python scripts/bitcoin_core_artifact.py prepare-context --architecture amd64 --cache-root .tools/bitcoin-core
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py acquire-base --architecture amd64
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py verify-base-offline --architecture amd64
PYTHONPATH=src .venv/bin/python scripts/bitcoin_core_credentials.py init --secrets-dir secrets
PYTHONPATH=src .venv/bin/python scripts/bitcoin_core_credentials.py verify --secrets-dir secrets
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py render --project-name bvs-p2-dev
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py build-offline --architecture amd64
PYTHONPATH=src .venv/bin/python -m pytest -q
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py up --project-name bvs-p2-dev
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py wait-healthy --project-name bvs-p2-dev
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py verify --project-name bvs-p2-dev
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py stop --project-name bvs-p2-dev
```

Use `reset-test` only with an exact `bvs-p2-test-*` project name repeated in `--confirm`. `reset-dev` is a separate explicit action restricted to `bvs-p2-dev`; normal stop/down operations preserve the development volume. No Phase 2 command creates a wallet, mines, submits a transaction, exposes a host port, or starts Phase 3.

`acquire` and `acquire-base` are the only online supply-chain operations. After they finish, Core verification, base verification, both clean image builds, and the network-disabled image checks consume only the ignored, digest-verified local caches. Invalid cache bundles are failed closed and moved under the corresponding ignored quarantine directory; no command prunes Docker or deletes unrelated cache data.

For a source-only review archive, first commit the exact reviewed tree and then run this command from the repository root:

```bash
git archive --format=zip --output ../bitcoin-village-simulation-review.zip HEAD
```

This exports tracked `HEAD` only. It excludes `.git`, ignored `.tools/` caches and OCI images, ignored credentials and runtime data, existing local archives, and every untracked file. Do not use a filesystem-recursive archiver for review exports, and never add or export the existing ignored credential files.
