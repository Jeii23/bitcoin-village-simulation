# Bitcoin Village Simulation Progress

Last updated: 2026-09-30

## Current state

- Project status: `ACTIVE`
- Canonical plan status: `APPROVED`
- Approved design: `IMPLEMENTATION_PHASES.md`
- Phase 0 implementation: `APPROVED`
- Phase 1 implementation: `APPROVED`; plan `APPROVED`
- Phase 2 implementation: `APPROVED`; plan `APPROVED`
- Phase 3 implementation: `APPROVED`; plan `APPROVED`
- Phase 4 implementation: `APPROVED`; plan `APPROVED`
- Phase 4 repository concurrency correction: `APPROVED`; independent review confirmed the race and correction; explicit operator approval received on 2026-09-29
- Phase 5 implementation: `APPROVED`; phase-specific plan `APPROVED`; Checkpoints A–F complete; independent final technical review found no blocking issue; explicit operator approval received on 2026-09-29
- Phase 6 implementation: `NOT_STARTED`; phase-specific plan `NOT_STARTED`
- Runtime implementation: approved Phases 1–5; no later-phase runtime
- Review rule: phase-specific plan approval and preceding-phase approval are both required; exactly one implementation phase per run; never self-approve

Phase 0 created the independent project boundary, canonical documentation, dependency/test skeleton, evidence record, and nested Git repository. Phase 1 implemented the security/configuration boundary. Phase 2 implements the isolated Bitcoin Core 30.3 regtest foundation. Phase 3 implements the internal gateway and deterministic administrative bootstrap through a sealed height-102 closed-supply checkpoint. Phase 4 implements actor capabilities, isolated encrypted P2WPKH wallets, chain-neutral adoption, neutral wallet views, explicit addresses, and exact persistent reservations. Phase 5 event-engine/persistence infrastructure is committed and `APPROVED` after independent final technical review and explicit operator approval, as recorded in `docs/evidence/phase-05.md` and the latest entry below. Later-phase LLM, economy, cognition, government, evaluator, administrator, transaction/signing, and experiment behavior remains unimplemented.

## Phase status

| Phase | Title | Status |
| ---: | --- | --- |
| 0 | Project skeleton and canonical ownership | `APPROVED` |
| 1 | Security and configuration foundation | `APPROVED` — plan `APPROVED` |
| 2 | Dockerized Bitcoin Core 30.3 | `APPROVED` — plan `APPROVED` |
| 3 | Bitcoin gateway and deterministic bootstrap | `APPROVED` — plan `APPROVED` |
| 4 | Actor wallet isolation | `APPROVED` — plan `APPROVED` |
| 5 | Event engine and persistence | `APPROVED` — plan `APPROVED`; Checkpoints A–F complete; independent final technical review found no blocking issue; operator approved on 2026-09-29 |
| 6 | Minimal economy kernel | `NOT_STARTED` — plan `NOT_STARTED` |
| 7 | PSBT, signing, broadcast, mempool, and mining | `PENDING` |
| 8 | Scripted vertical-slice E2E | `PENDING` |
| 9 | OpenRouter adapter and action schemas | `PENDING` |
| 10 | LLM-backed vertical slice | `PENDING` |
| 11 | Snapshots, replay, clone, and core CLI | `PENDING` |
| 12 | Evidence-grounded cognition, memory, relationships, and communication | `PENDING` |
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

## 2026-07-16 — Phase 0 planning refinement

### Documentation decisions

- Preserved the canonical plan status as `APPROVED` and the Phase 0 implementation status as `READY_FOR_REVIEW`.
- Made manual transaction construction mandatory: inhabitants choose every input and ordered output, including exact change, while deterministic code performs only estimation, validation, serialization, signing, finalization, and broadcast.
- Replaced the planned funded-wallet flow with exact `createpsbt` construction and explicitly prohibited automatic coin selection, automatic change, transaction repair, and wallet-funded fallback in the baseline.
- Defined `ManualTransactionAttemptV1`, mechanical estimate/create interfaces, stable rejection codes, and post-signing structure/fee verification.
- Defined actor-owned `WalletSecretAccessV1` modes. The canonical private baseline makes encrypted `sealed_export` and deliberate owner-only `inspect_plaintext` available without automatic disclosure; public or publishable scenarios may force `disabled`; acknowledged OpenRouter exposure of fictitious regtest material is recorded in the run manifest.
- Versioned the baseline UTXO geometry as `four_split_40_30_20_10_v1`, documented its downstream effects, and added five future sensitivity conditions.
- Added a mandatory dedicated phase-specific plan and approval gate before Phase 1 or any later implementation. Phase 0 is grandfathered; Phase 1 has not started and has no phase-specific plan.
- Added a compact non-regression list preserving the approved Core, wallet, fee, zero-confirmation, supply, population, model, government/evaluator, administrator, persistence, export, and interface decisions.

### Scope and gate

Only `IMPLEMENTATION_PHASES.md`, `README.md`, this progress log, and `docs/evidence/phase-00.md` are part of the refinement. No dependency, package, test, Docker, Core, wallet, persistence, LLM, economy, or unrelated-project file is changed. Validation and Git evidence are recorded in the Phase 0 evidence addendum.

Phase 0 refinement is `READY_FOR_REVIEW`. After Phase 0 approval, the next permitted activity is a planning-only Phase 1 plan; Phase 1 implementation remains blocked until that plan is explicitly approved.

## 2026-07-16 — Phase 0 final wallet-secret clarification

- Clarified that private-baseline inhabitants have genuine access to their own simulated wallet backup material through both encrypted export and deliberate plaintext inspection.
- Confirmed that capability availability never causes automatic prompt, memory, tool-response, log, summary, CLI, or dataset disclosure.
- Preserved mandatory ownership, actor-scoped authorization, explicit acknowledgement, cross-actor and institutional denial, public-disable policy, encrypted retention, and run-manifest recording of intentional OpenRouter exposure.
- Added two questions that the future Phase 7-specific plan must resolve before approval: exact 1 sat/vB treatment under final ECDSA signature-size variation, and repeated output addresses under `createpsbt` restrictions.
- No Phase 1 plan, implementation, runtime code, dependency, or unrelated project was changed.

Phase 0 final refinement remains `READY_FOR_REVIEW`; Phase 1 remains `NOT_STARTED`.

## 2026-07-16 — Phase 1 security and configuration plan corrected

### Plan state

- Created `docs/phases/phase-01-security-configuration.md` as the required Phase 1-specific execution plan.
- Set the plan to `PLAN_READY_FOR_REVIEW`; Phase 1 implementation remains `NOT_STARTED` and no implementation approval is inferred.
- Corrected the initial Gitleaks selection to `v8.30.0`, prohibited `v8.30.1`, and required release-source and checksum evidence for the exact selected binary.
- Added a mandatory fail-closed installation canary covering both `gitleaks dir` and `gitleaks stdin`, exact finding/control statuses, configured rule identity, full redaction, and absence of synthetic plaintext from every output surface.
- Defined Linux with Python 3.12 and enforceable POSIX ownership/mode semantics as the supported Phase 1 platform; unsupported platforms must fail before credential content is read.

### Preserved decisions and gate

Pydantic `2.11.7`, PyYAML `6.0.2`, pre-commit `4.6.0`, explicit scope-separated credential loaders, no shared `.env` discovery, public/research/private profiles, owner-only explicit `inspect_plaintext`, recursive sanitization, and all Phase 1 non-goals remain unchanged.

This was a documentation-only planning run. No Phase 1 dependency, configuration, security module, script, test, runtime, Docker, Core, wallet, RPC, persistence, LLM, economy, or unrelated-project file was created or modified. The plan must receive explicit approval before Phase 1 implementation may begin.

## 2026-07-17 — Phase 0 explicitly approved

Jaume explicitly approved the complete Phase 0 implementation and its planning refinements. Phase 0 is now `APPROVED`. The earlier `READY_FOR_REVIEW` records above remain as dated chronology and do not describe the current state.

This approval synchronization changes documentation status only. It does not create or modify any Phase 1 implementation, dependency, configuration, security module, script, test, runtime, Docker, Core, wallet, RPC, persistence, LLM, economy, or unrelated-project file.

## 2026-07-17 — Phase 1 security and configuration plan explicitly approved

Jaume explicitly approved `docs/phases/phase-01-security-configuration.md` unchanged, including Gitleaks `v8.30.0`, the prohibition of `v8.30.1`, both mandatory installation canaries, Linux/POSIX fail-closed credential-file security, the pinned dependency versions, explicit credential scopes, no implicit `.env` discovery, the three profiles, deliberate owner-only `inspect_plaintext`, and every listed non-goal.

The Phase 1 plan is now `APPROVED`; Phase 1 implementation remains `NOT_STARTED`, Phase 2 is `NOT_STARTED`, and no Phase 1 implementation or evidence file exists. A separate implementation run is required.

## 2026-07-17 — Phase 1 security and configuration foundation implemented

### Scope completed

- Added strict immutable Pydantic scenario models, safe YAML loading, recursive credential-key rejection, and versioned public, research, and private policy profiles.
- Added explicit disjoint simulator and Bitcoin gateway credential loaders with no implicit `.env` or process-environment discovery, strict parsing, placeholder/unknown/cross-scope rejection, and descriptor-based Linux/POSIX ownership, mode, file-type, link-count, and symlink enforcement.
- Added a run-keyed secret registry, structure-aware scanner, recursive structure-preserving redaction, header/URL sanitization, sanitized exceptions and traces without frame locals, and explicitly installed logging sanitization.
- Added placeholder-only example files, comprehensive ignore rules, Gitleaks `8.30.0` configuration, a checksum-bound project-local gate, and a local pre-commit hook.
- Added unit, integration, and security coverage using generated synthetic values only. No real provider call, Bitcoin Core, RPC client, Docker service, wallet, database, secret transport, LLM adapter, or economy behavior was added.

### Validation and evidence

The package import, complete pytest suite, profile/configuration matrix, credential-scope and permission matrix, symlink/non-regular-file checks, redaction/log/exception/trace checks, ignore/example checks, Gitleaks version and both installation canaries, clean repository/history scans, pre-commit, dependency checks, protected-project comparisons, and Git whitespace/path inspections are recorded in `docs/evidence/phase-01.md`.

### Gate

Phase 1 stops at `READY_FOR_REVIEW`. Phase 2 implementation remains `NOT_STARTED`, its plan has not been prepared, and neither planning nor implementation of Phase 2 is authorized in this run.

## 2026-07-17 — Phase 1 review security boundaries hardened

### Corrections completed

- Replaced directory traversal based on `O_DIRECTORY | O_NOFOLLOW` with descriptor-relative `O_PATH | O_NOFOLLOW` traversal, `fstat` classification of every opened component, explicit symlink/non-directory rejection, fixed credential-scope error locations, and fail-closed handling when required primitives are absent.
- Replaced alias-tolerant YAML loading with an unambiguous safe loader that rejects duplicate keys at every level, rejects every alias before construction, and converts parser, constructor, recursion, and schema failures into sanitized `ScenarioConfigError` codes.
- Sanitized standard and custom `LogRecord` metadata plus the final formatted output; secret-bearing mapping, model/dataclass-field, header, query, and scanner-location labels now use deterministic safe placeholders.
- Classified every undecodable byte sequence as opaque sensitive material with keyed HMAC metadata only; redaction and `require_clean` therefore fail closed.
- Added deterministic regression coverage for the observed directory-`O_NOFOLLOW` behavior, no-read-before-rejection, ambiguous/recursive YAML, complete log metadata, secret-bearing structural labels and filenames, and undecodable bytes.

### Validation and gate

The package import and dependency check pass. The complete suite passes with `182 passed`: configuration `58`, credential/POSIX `50`, scanner/redaction/logging `31`, integration `20`, security/Gitleaks `22`, and the existing package-import test `1`. Gitleaks `8.30.0` canary, repository, history, staged, and pre-commit gates; whitespace checks; and exact changed-path inspection are recorded in `docs/evidence/phase-01.md`.

No dependency pin, lock file, profile, Gitleaks configuration, policy value, architecture decision, or Phase 1 non-goal changed. Phase 1 remains `READY_FOR_REVIEW` and is not approved. Phase 2 implementation remains `NOT_STARTED`; its plan has not been prepared, and this correction run neither plans nor begins it.

## 2026-07-17 — Phase 1 encoded-URL canonicalization hardened

### Correction completed

- Added shared strict UTF-8 canonicalization for URL authority text, user information, path components, query names and values, fragments, and nested URL values.
- Bounded percent decoding at four rounds and nested-URL inspection at three levels; malformed percent triplets, decoded non-UTF-8 bytes, oversized components, and inputs that continue changing beyond either bound fail closed as complete affected components.
- Scanned every decoded representation for registered values and recognizable credential patterns regardless of query-name sensitivity.
- Preserved clean URL structure by emitting only original raw encoded components. Unsafe decoded query names and authority text receive safe structural placeholders, while unsafe values, paths, fragments, and user information receive fixed redaction markers.
- Added 15 synthetic-only regressions covering single and repeated encoding, OpenRouter-shaped values, query names, paths, fragments, user information, authority text, nested URLs in headers and mappings, malformed and non-UTF-8 encodings, bounded failure, opaque structural names, `require_clean`, redaction, sanitized logging, and clean URL preservation.

### Validation and gate

The documented package import and dependency check pass under CPython `3.12.3` on Linux. The focused encoded-URL suite passes with `15 passed`, the combined scanner/redactor/security-focused run passes with `61 passed`, and the complete suite passes with `197 passed`. Gitleaks `8.30.0` installation canary, repository, history, staged, and pre-commit gates; whitespace checks; and exact five-path inspection are recorded in `docs/evidence/phase-01.md`.

No approved plan, dependency version, lock file, profile, credential loader, Gitleaks configuration, policy value, architecture decision, or Phase 1 non-goal changed. Phase 1 remains `READY_FOR_REVIEW` and is not approved. Phase 2 implementation remains `NOT_STARTED`; its plan has not been prepared, and this correction run neither plans nor begins it.

## 2026-07-17 — Phase 1 embedded encoded-URL sanitization hardened

### Correction completed

- Added shared case-insensitive extraction of embedded `http://` and `https://` candidates in log-like, exception, JSON-like, key-value, punctuation-delimited, and multi-URL strings.
- Bounded extraction at 64 candidates and 64 KiB per candidate. Ambiguous and oversized candidates fail closed as complete candidate redactions; candidate-count overflow redacts the remaining uninspected region.
- Reused the existing bounded URL-component canonicalizer for each span, preserved clean embedded URLs byte-for-byte, preserved surrounding non-sensitive text and punctuation, and rescanned every sanitized candidate before emission.
- Replaced candidate text in scanner locations with fixed numeric URL indexes, so neither raw nor decoded secret-bearing URL text enters finding metadata.
- Added 17 synthetic-only regressions covering ordinary prefixes and suffixes, JSON-like text, exceptions, f-string logs, multiple URLs, five trailing-punctuation forms, clean URL preservation, recognizable OpenRouter-shaped material, repeated encoding, ambiguous spans, oversized candidates, and candidate-count overflow.

### Validation and gate

The focused embedded-URL suite passes with `17 passed`, and the complete suite passes with `214 passed` under CPython `3.12.3` on Linux. The documented package import and dependency check pass. Gitleaks `8.30.0` installation canary, repository, history, staged, and pre-commit gates; whitespace checks; and exact five-path inspection are recorded in `docs/evidence/phase-01.md`.

No approved plan, dependency version, lock file, profile, credential loader, Gitleaks configuration, wallet-secret policy, architecture decision, or Phase 1 non-goal changed. Phase 1 remains `READY_FOR_REVIEW` and is not approved. Phase 2 implementation remains `NOT_STARTED`; its plan has not been prepared, and this correction run neither plans nor begins it.

## 2026-07-17 — Phase 1 implementation explicitly approved

Jaume explicitly approved the complete Phase 1 security and configuration implementation, including the original implementation and all review hardening through commit `63b134d` (`security: sanitize embedded encoded URLs`). The Phase 1 plan and implementation are now `APPROVED`. The earlier `READY_FOR_REVIEW` entries above remain dated historical chronology and do not describe the current state.

This approval synchronization changes documentation status only. It does not rewrite or squash the Phase 1 implementation history, prepare or implement Phase 2, create Docker or Bitcoin Core files, modify credentials, or change any unrelated project. Phase 2 implementation remains `NOT_STARTED`; its phase-specific plan has not yet been prepared.

## 2026-07-17 — Phase 2 Bitcoin Core regtest plan prepared

Created `docs/phases/phase-02-bitcoin-core-regtest.md` as the required Phase 2-specific execution plan. It fixes the official Bitcoin Core 30.3 acquisition and verification inputs, local image and Compose topology, internal RPC boundary, Phase 1-backed authentication, persistent and disposable volume lifecycles, authenticated readiness, deterministic mock time, compatibility boundary, exact implementation files and commands, tests, evidence, failure handling, non-goals, and rollback safeguards.

The Phase 2 plan is `PLAN_READY_FOR_REVIEW`; Phase 2 implementation remains `NOT_STARTED`. This was a documentation-only planning run: no Docker daemon access, artifact acquisition, credential generation, image build, container, network, volume, Phase 2 evidence, runtime code, dependency change, or Phase 3 work was performed. Explicit plan approval is required before Phase 2 implementation may begin.

## 2026-07-21 — Phase 2 Bitcoin Core regtest plan explicitly approved

Jaume explicitly approved `docs/phases/phase-02-bitcoin-core-regtest.md` unchanged from the reviewed version. The Phase 2 plan is now `APPROVED`; Phase 2 implementation remains `NOT_STARTED`, and no Phase 3 plan or implementation has begun.

## 2026-07-21 — Evidence-grounded inhabitant cognitive architecture planned

### Canonical refinement

- Added docs/architecture/agent-cognitive-architecture.md as the normative future design for CognitiveStateV1, actor observations, episodic memory, reflective insights, speculation, social/economic/blockchain beliefs, goals/plans, relationship revisions, explicit knowledge sharing, retrieval, reflection, causal links, access classification, ablations, metrics, tests, and validity limits.
- Integrated the design into IMPLEMENTATION_PHASES.md rather than treating it as a disconnected feature. Phase 12 remains the dedicated cognitive-memory phase; supporting responsibilities now appear in the future event, LLM schema/orchestration, replay, government, evaluator, administrator, needs/economy, finance, collaborative-transaction, experiment, and audit phases.
- Corrected the administrator boundary: authorized private_researcher queries are omniscient over non-secret ground truth, model records, private communications, cognition, government state, evaluator metrics, and traces but remain hash-proven read-only and causally isolated; research_summary/public outputs are profiled; village-centre adjudication remains separate and non-omniscient; every profile denies secret plaintext.
- Preserved the deterministic authority boundary: objective world state, observed events, memories, beliefs, inhabitant claims, government claims, and evaluator-only truth are separate. Model-proposed evidence references, ranges, visibility, ownership, temporal order, and cycles require engine validation.
- Replaced generic future daily planning with a documented obligation/need/goal hierarchy, engine-owned need thresholds, explicit interruption events, and bounded replanning. The full need/interruption implementation remains assigned to Phase 16, not Phase 12 or Phase 2.
- Added conceptual future records for observations, memories, insights/evidence, speculation, beliefs/evidence/revisions, goals/plans/steps/interruptions, relationships/revisions, knowledge transmission, unresolved questions, cognitive links, retrieval manifests, and cognitive feature flags. No migration or schema was implemented.
- Added the minimum full/no-reflection/no-episodic-memory/no-social-learning/no-long-term-goals/no-need-interruption/no-government/no-explicit-privacy-motivation ablation set, with every flag required in the run manifest.
- Added learning, social-diffusion, planning, need-pressure, provenance, and cognitive-to-privacy metrics plus future tests for invalid/invisible/fabricated/cyclic evidence, bounds, revisions, asymmetric relationships, deterministic retrieval budgets, interruptions, toggles, replay, and evaluator-truth exclusion.
- Extended threats to validity for pretrained knowledge, post-hoc rationalization, fabricated citations, retrieval dependence, reflection steering, mechanical need thresholds, social-network parameters, toggle side effects, and the limits of LLM explanations. The plan requires future papers to describe evidence-grounded reflection as traceable declared reasoning, not hidden reasoning or causal proof.

### Scope and gate

This refinement changes planning documentation only. It creates no runtime code, migration, prompt, test, database, model call, memory, economy, government, evaluator, or experiment implementation. It does not modify the Phase 2-specific plan, Docker, Core, credentials, wallets, RPC, Compose, PSBT, or transaction code.

Phase 0 implementation remains APPROVED; Phase 1 implementation and plan remain APPROVED; the Phase 2 plan is APPROVED; and Phase 2 implementation remains NOT_STARTED. Every cognitive and other affected future phase remains PENDING in this progress table and still requires its own reviewed phase-specific plan.

Jaume explicitly approved the evidence-grounded cognitive architecture refinement. The architecture status is now `APPROVED`; this approval does not implement or authorize any cognitive runtime and does not change Phase 12 or the other future phase ownership recorded above.

## 2026-07-21 — Phase 2 Dockerized Bitcoin Core implementation ready for review

Implemented the approved Phase 2 scope and stopped at `READY_FOR_REVIEW`. The implementation pins official Bitcoin Core `30.3` artifacts and three required builder identities, verifies the signed manifest and selected archive offline, safely extracts only `bitcoind` and `bitcoin-cli`, pins the dated Debian base by multi-platform and native-platform digest, and produces identical manifest/config/ordered-layer identities across two no-cache `--network=none` builds.

Added the initializer/Core/probe Compose topology with only the initializer running as root, strict positive decimal UID/GID validation, owner-only atomic RPC credential-pair publication, read-only non-root Core/probe containers, an internal fixed-subnet network with no host ports, exact secret grants, a persistent development volume, guarded disposable resets, authenticated semantic health, default-policy checks, positive/negative/source RPC authorization checks, and monotonic restart-stable mock time. The development service was cleanly stopped with exit code `0`; its volume remains preserved.

Updated the Phase 1 boundary assertion to permit only the newly approved Phase 2 surfaces. The WIF Gitleaks rule now requires a standalone or assignment delimiter so a Base58-like run inside the verbatim Sjors public OpenPGP key is not misclassified; the functional WIF canary still passes, and no suppression, baseline, or allowlist was added.

Validation passed with exact Core/RPC versions, regtest genesis at height `0`, synchronized txindex, zero wallets, zero mempool entries, the default `4,000,000` weight limit, P2P inactive, zero connections, and no mining or transaction operation. The complete suite passed `276` tests with zero failures/errors/skips. Package import, `pip check`, Compose render/config, offline artifact verification, reproducible builds, Gitleaks canary/repository/history/staged gates, pre-commit, diff checks, exact-path inspection, lifecycle isolation, credential/cookie absence scans, and documentation consistency are recorded in `docs/evidence/phase-02.md`.

Phase 2 is not self-approved. Phase 3 implementation remains `NOT_STARTED`; no Phase 3 plan, wallet/bootstrap, gateway, mining, transaction, PSBT, signing, finalization, broadcast, persistence, economy, LLM, or cognitive runtime was created.

## 2026-07-22 — Phase 2 offline-verification review hardening ready for review

Applied the explicitly requested Phase 2 corrections without changing the approved topology, runtime policy, credential model, cognition architecture, or Phase 3 state. Every builder-key inspection and release-signature verification now uses a new private mode-`0700` GnuPG home, explicit `--homedir` and `--no-options`, no inherited `HOME`, no user keyring/configuration, and the pinned signature timestamp for expiry/revocation validity. The real 30.3 release bundle remains valid for all three required identities at those release times.

Separated the online Debian acquisition from `verify-base-offline` and `build-offline`. `acquire-base` downloads the exact pinned Docker Hub index, platform manifest, config, and ordered layers into an ignored OCI layout and verifies the complete digest chain. Both no-cache builds consume that local layout through a digest-addressed named context, execute with network disabled, contain no pull/registry/imagetools path, and actively prove DNS denial during each build. The loaded image repeats the denial probe under `docker run --network none`. The two final builds are identical at manifest `sha256:ececbf98a5c6a47c0fcfc41703f6913d204b799e6fb1c31f8b84d8a658d59635` and config `sha256:19ad632fa678ba8ded5263ea4b16ce6a5d12ff43d72dd61255648d6e6bfe7df7`.

Replaced the delimiter-based Bitcoin private-key regex with bounded semantic Base58Check validation for compressed/uncompressed mainnet/testnet WIF and structurally valid `xprv`/`tprv`. Directory, stdin, working-tree, staged, and history gates all invoke it. The functional matrix detects six forms in thirteen arbitrary non-Base58 contexts (78 findings), exposes no canary plaintext, and keeps the three tracked public OpenPGP keys clean without an allowlist, baseline, or suppression.

Invalid Core manifest/signature/archive/prepared-context entries and invalid or interrupted platform-specific OCI bundles now fail closed into cache-local quarantine. Reacquisition repeats every trust check before atomic publication and preserves unrelated sentinels; no Docker prune, mirror/version substitution, mutable local tag, or broad deletion was added. The README now documents the exact source-only review command `git archive --format=zip --output ../bitcoin-village-simulation-review.zip HEAD` and its credential/cache/image exclusions.

The complete Docker-inclusive suite passes `303` tests with zero failures, errors, or skips. The final offline Core and base gates, two reproducible builds, build/runtime network probes, semantic secret-gate modes, recovery tests, Compose/runtime isolation, pre-commit, and exact changed-path checks are recorded in `docs/evidence/phase-02.md`.

Phase 2 implementation remains `READY_FOR_REVIEW` and is not self-approved. Phase 3 implementation remains `NOT_STARTED`; no Phase 3 plan or runtime surface was prepared.

## 2026-07-23 — Phase 2 implementation explicitly approved

Jaume explicitly approved the complete Phase 2 Dockerized Bitcoin Core 30.3 implementation, including the original implementation and all review hardening through commit `f9c8262` (`infrastructure: harden Phase 2 offline verification`). The Phase 2 plan and implementation are now `APPROVED`. The earlier `READY_FOR_REVIEW` entries above remain dated historical chronology and do not describe the current state.

This approval synchronization changes documentation status only. It preserves every implementation, validation, security, recovery, and Git evidence record; does not rewrite or squash history; and does not prepare or implement Phase 3. Phase 3 implementation remains `NOT_STARTED`, and its phase-specific plan has not yet been prepared.

## 2026-07-23 — Phase 3 Bitcoin gateway/bootstrap plan prepared

Created `docs/phases/phase-03-bitcoin-gateway-bootstrap.md` as the required planning-only Phase 3 specification. The plan makes the gateway the sole application-level Core RPC boundary, retains only the explicit Core health/Phase 2 probe/administrative exceptions, defines a closed typed operation allowlist and sanitized audit/error contracts, and keeps the gateway internal with no host port or OpenRouter credential.

The plan resolves the Phase 3/Phase 4 wallet dependency with a staged checkpoint. Phase 3 creates only encrypted technical-mining, government-treasury, and gateway-controlled actor-allocation-reserve wallets. It assigns exactly `14,000,000` sats to government and materializes the approved `136,000,000` inhabitant allocation as sixty reserve UTXOs using `four_split_40_30_20_10_v1`; Phase 4 retains ownership of general actor wallets and isolation. The checkpoint equation is exactly `14,000,000 + 136,000,000 + 0 = 150,000,000` economic sats, with subsidy, fees, and technical change excluded.

The specification fixes integer rounding/remainder handling, address/output/transaction/block order, per-block mock-time progression through height 102, encrypted descriptor-wallet/key policy, explicit input selection, exact fee convergence, manifest canonicalization/hashing, state transitions, idempotency, fail-closed recovery, reset boundaries, tests, evidence, and non-goals.

This planning run creates no gateway image/service, credential, wallet root, wallet, address, block, transaction, UTXO, manifest, runtime state, actor capability, economy, LLM, cognitive runtime, or Phase 4 implementation. The Phase 3 plan is `PLAN_READY_FOR_REVIEW`; Phase 3 implementation remains `NOT_STARTED`.

## 2026-07-23 — Phase 3 plan review refinement

Refined `docs/phases/phase-03-bitcoin-gateway-bootstrap.md` without approving or implementing it. The gateway baseline is now exactly Python `3.12.13` from `python:3.12.13-slim-bookworm`; the future implementation must acquire, verify, freeze, and evidence the official index, amd64 and arm64/v8 manifests, per-platform configurations, and ordered layers rather than copying unverified digest values into the plan.

The implementation workflow now derives image source identity from an inspected staged Git tree, a canonical source-inventory hash, and a clean exported build context. It explicitly separates the runtime/source commit from the evidence/status commit, keeps prospective commit hashes out of the sealed bootstrap manifest, and requires proof that no unstaged, untracked, ignored, or `.git` working-tree file entered the image.

The canonical manifest is now explicitly evaluator/researcher-private. The ordinary checkpoint route has an exact aggregate-only `BootstrapCheckpointViewV1`; bootstrap-history visibility, transaction classification, and the deferred behavioral-measurement start are versioned; and later government/evaluator work must separate bootstrap-excluded behavior from bootstrap-assisted inference and geometry effects. The sixty reserve outputs use the deterministic `reserve_hmac_slot_permutation_v1` baseline, with the logical actor mapping private and a grouped-order sensitivity retained as an explicit confound.

This correction is planning-only. It creates no Phase 3 runtime, evidence, image, service, wallet, block, transaction, manifest, Docker state, or Phase 4 plan. Phase 2 remains `APPROVED`; the Phase 3 plan remains `PLAN_READY_FOR_REVIEW`; Phase 3 implementation remains `NOT_STARTED`.

## 2026-07-23 — Phase 3 direct actor provisioning correction

Corrected the still-unapproved Phase 3 plan so the single bootstrap distribution pays all sixty final actor destinations directly. The earlier common-holding design recorded above remains historical chronology and is no longer canonical. The final checkpoint equation is government `14,000,000` + direct actors `136,000,000` + temporary/test `0` + administrative holding `0` = `150,000,000` sats. There is no common holding wallet, holding output, later allocation transaction, allocation fee, or successor bootstrap checkpoint.

Added conceptual `ActorProvisioningPolicyV1` with `deterministic_actor_roots_v1`: one approved encrypted provisioning boundary derives separate technical, government, actor-output-order, and fifteen actor domains; each actor root derives exactly four `40/30/20/10` P2WPKH keys. Phase 3 creates only the technical and government encrypted Core wallets. Actor private descriptors remain transient and unimported, while the evaluator/researcher-private manifest retains only the actor identifiers, logical slots, public fingerprints, addresses/scripts, values, and physical `vout` mapping needed for reconstruction and ground truth. The ordinary HTTP checkpoint exposes only the actor aggregate and no private mapping.

The checkpoint now fixes `behavioral_measurement_start_height = 103`: height 102 confirms the final bootstrap distribution and block 103 does not yet exist. Canonical government visibility remains full-chain without the private mapping; bootstrap-excluded behavioral metrics, bootstrap-assisted inference, geometry effects, and `government_bootstrap_prehistory_withheld_v1` remain distinct.

The Phase 3 handoff contract requires future actor-wallet adoption to reconstruct four matching descriptors/outpoints per actor, import and rescan without any chain, transaction, block, value, geometry, fee, or supply mutation, and deny every administrative or non-matching capability owned-wallet visibility/spend after adoption; public-chain visibility remains separate. This is a compatibility contract only, not a Phase 4 plan or implementation.

This correction is documentation-only. It derives no real key, creates no provisioning artifact, wallet, Docker resource, block, transaction, UTXO, manifest, runtime, evidence, or Phase 4 module. Phase 2 remains `APPROVED`; the Phase 3 plan remains `PLAN_READY_FOR_REVIEW`; Phase 3 implementation remains `NOT_STARTED`.

## 2026-07-23 — Phase 3 Bitcoin gateway/bootstrap plan explicitly approved

Jaume explicitly approved `docs/phases/phase-03-bitcoin-gateway-bootstrap.md`, including direct final actor outputs with no allocation reserve, `deterministic_actor_roots_v1`, `four_split_40_30_20_10_v1`, `actor_hmac_slot_permutation_v1`, the exact `14,000,000 + 136,000,000 + 0 + 0 = 150,000,000`-sat supply equation, and `behavioral_measurement_start_height = 103` with no block 103 at checkpoint sealing.

The approval includes the evaluator/researcher-private actor/output mapping, aggregate-only HTTP checkpoint, immutable staged Git-tree source identity and two-commit implementation workflow, exact Python `3.12.13` gateway runtime, and the Phase 4 descriptor-adoption handoff without chain mutation. The Phase 3 plan is now `APPROVED`; Phase 3 implementation remains `NOT_STARTED`.

This synchronization is documentation-only. It creates no gateway runtime, image, service, credential, provisioning artifact, wallet, address, block, transaction, UTXO, manifest, evidence, actor capability, economy, LLM, cognitive runtime, or Phase 4 plan or implementation.

## 2026-07-24 — Phase 3 Bitcoin gateway/bootstrap implementation ready for review

Implemented the approved Phase 3 scope and stopped at `READY_FOR_REVIEW`. Runtime/source commit `1adea45596be94b110147cd1059166ab6e356ce2` has tree `e46dae177d531a2dbd044ae5365bf66f5f10d226`, exactly equal to the frozen staged source tree. Its canonical source-inventory SHA-256 is `sha256:8a32c8e3e3d617e9f5a9395b74e7e4f957de9557bc27aa052ef04a24dd5be02d`.

Added the internal Python `3.12.13` gateway with a closed typed Core RPC transport, stable sanitized errors, bootstrap authorization/audit/journal state, aggregate-only liveness/readiness/checkpoint HTTP routes, exact operator gates, a private mode-`0600` manifest export, two internal networks, and a separately initialized persistent gateway-state volume. The provisioning root remains encrypted at rest and crosses only an anonymous bootstrap pipe; no provisioning artifact is mounted into the gateway.

The deterministic bootstrap creates only encrypted technical-mining and government-treasury descriptor wallets. Fifteen isolated actor roots produce four transient P2WPKH destinations each, none imported into an administrative wallet. One explicit matured coinbase input funds the exact `14,000,000 + 136,000,000 + 0 + 0 = 150,000,000`-sat economic checkpoint in one version-2, non-RBF, sixty-two-output transaction with `vsize=2001` and fee `2001` sats. Height 102 confirms it, the checkpoint seals with sixty-one economic UTXOs, and behavioral measurement begins at nonexistent block 103.

Two clean offline gateway builds from the verified export produced identical image manifest `sha256:246481843bf965930163debd3ef8de6ffd497d0ad96fdbebfa46e63bbcbf5aad`. The final complete exported-tree suite passed `369` tests in `633.45` seconds with zero failures, errors, or skips. Coverage includes the complete Phase 2 compatibility matrix, two-volume deterministic equality, sealed idempotency, Core restart, partial wallet/prepared/mempool/confirmed recovery, conflicting spend and timestamp rejection, altered wallet and manifest failures, exact reset isolation, secret scans, and the fifteen-wallet/sixty-outpoint Phase 4 reconstruction compatibility fixture without chain or mempool mutation.

Core 30.3 does not accept labels on the inactive single-key descriptor imports used here, so the implementation omits those labels while retaining deterministic slots and exact public descriptor fingerprints. Compose supplies a general Core health check because the frozen Phase 2 image embeds its historical height-zero/no-wallet assertion; the exact fresh Phase 2 baseline remains separately enforced by the Phase 2 gate. Restart mock time is derived from the verified gateway journal and atomically advanced by the isolated Core initializer without modifying the Phase 2 image or mounting the Core volume into the gateway.

The complete source, build, bootstrap, recovery, security, compatibility, limitation, and validation record is in `docs/evidence/phase-03.md`. Phase 3 is not self-approved. Phase 4 implementation remains `NOT_STARTED`; no Phase 4 plan, actor capability, actor wallet runtime, owner UTXO API, economy, simulator, LLM, cognitive, government, evaluator, administrator, or experiment implementation was created. No commit was pushed.

## 2026-07-27 — Phase 3 implementation explicitly approved

Jaume explicitly approved the complete Phase 3 Bitcoin gateway and deterministic bootstrap implementation after independent review. The Phase 3 plan and implementation are now `APPROVED`. The earlier `READY_FOR_REVIEW` entry remains dated historical chronology and does not describe the current state.

The review accepted two non-blocking robustness observations for the trusted local operator environment: an exclusive bootstrap/recovery process lock could later protect against accidental concurrent invocation, and stricter local path validation could later strengthen defensive handling. Neither is required by the current local regtest threat model, and neither creates an implementation task in this approval run.

This approval synchronization is documentation-only. It does not change Phase 3 runtime code, bootstrap state, supply, wallets, transactions, locking, path handling, or any unrelated project. Phase 4 implementation remains `NOT_STARTED`; its phase-specific plan has not yet been prepared.

## 2026-07-27 — Phase 4 actor-wallet isolation plan prepared

Created `docs/phases/phase-04-actor-wallet-isolation.md` as the required Phase 4-specific planning document. It defines chain-neutral adoption of the sixty existing actor outputs into fifteen isolated encrypted wallets, capability-derived actor identity, neutral wallet/address/UTXO/history views, a four-wallet limit, explicit reservations, deterministic recovery, exact interfaces and models, reproducibility, tests, evidence, completion criteria, risks, and later-phase deferrals.

The plan preserves the Phase 3 checkpoint, supply, bootstrap classification, height-103 measurement boundary, sole Core RPC gateway, actor-driven future transaction choices, no automatic coin selection/change, secret isolation, engine authority, government/evaluator separation, read-only future administrator, and cognitive phase ownership.

The Phase 4 plan is `PLAN_READY_FOR_REVIEW`; Phase 4 implementation remains `NOT_STARTED`. This planning run changes documentation only. It creates no actor capability, wallet, address, descriptor, reservation, database, Docker resource, runtime, evidence file, LLM integration, cognition, economy, government, evaluator, administrator, or Phase 5 functionality.

## 2026-07-27 — Phase 4 restricted plan corrections

Corrected only the still-unapproved `docs/phases/phase-04-actor-wallet-isolation.md`. Actor-facing wallet, UTXO, history, balance, and address schemas now exclude bootstrap/behavioral origin and evaluator classifications while the private Phase 3 manifest, Phase 4 adoption state, and future research infrastructure retain the scientific classification.

The plan now derives balance and UTXO responses from one exact unlocked-plus-locked UTXO snapshot and fixes integer-satoshi equations for confirmed, unconfirmed, reserved, available, total, and zero immature balances, including trusted/unsafe unconfirmed, reservation, release, spend, mixed, and no-double-counting tests. It also freezes every deterministic identifier/fingerprint byte formula, explicit repository sequence, exact private container/host path and mount boundary, and same-root/different-root vector requirement.

`ActorAuthorizationContextV1` is now explicitly an internal token-free non-serializable object rather than a public Pydantic schema. The accepted capability-derived key design now explicitly records that the raw capability cryptographically enables derivation of that actor's Phase 4 wallet material, that API scopes do not attenuate the token, and that this is accepted only under the local trusted-host boundary with no LLM exposure.

The Phase 4 plan remains `PLAN_READY_FOR_REVIEW`; Phase 4 implementation remains `NOT_STARTED`. These corrections create no runtime, source, test, scenario file, evidence, secret, wallet, database, manifest, Docker resource, cache, ignored artifact, Phase 5 work, stage, commit, or push.

## 2026-07-27 — Phase 4 final restricted authorization and mempool-snapshot corrections

Corrected the two remaining contradictions in the still-unapproved Phase 4 plan. Actor-level `POST /v1/actor/wallets` now uses `require_actor_principal(context)` because its target wallet does not yet exist, while address creation, reservation list/create/release, scoped wallet reads, and all future existing-wallet operations retain `require_owned_wallet(context, wallet_handle)`. The plan fixes the wallet-create order from bearer authentication through principal authorization, per-actor serialization, idempotency, committed-wallet ordinal allocation, maximum-four enforcement, capability-derived wallet material, single-wallet persistence, and mandatory secret-buffer clearing. Caller identity/ordinal/handle/Core-name/passphrase/root/scope influence, duplicate concurrent ordinals, non-exact replay, and cross-actor access are explicitly rejected and tested.

The shared unlocked-plus-locked wallet snapshot now drains Core's validation-interface queue and requires three identical unsigned mempool-sequence reads in addition to matching repository terminals and `lastprocessedblock` pairs. The plan adds only the closed typed `syncwithvalidationinterfacequeue()` and `get_mempool_sequence()` operations; the latter calls exactly `getrawmempool(false, true)`, discards transaction IDs inside the transport, and exposes no actor or generic RPC surface. Every unstable partial attempt is discarded, retry is bounded to three attempts, and the required test/evidence matrix covers stable empty/non-empty mempools, addition/removal/RBF, callback lag, chain-only and mempool-only changes, retry success, bounded failure, and no mixed response.

All earlier restricted corrections, exact identifiers and paths, integer balance equations, confirmed/trusted-unconfirmed/unsafe UTXO handling, capability-derived-key consequence, local trusted-host threat model, scope, and non-goals remain unchanged. The Phase 4 plan remains `PLAN_READY_FOR_REVIEW`; Phase 4 implementation remains `NOT_STARTED`. This correction changes planning/status documentation only and creates no source, test, configuration, dependency, Compose, Docker, secret, wallet, database, manifest, evidence, cache, runtime artifact, stage, commit, or push.

## 2026-07-27 — Phase 4 actor-wallet isolation plan explicitly approved

Jaume explicitly approved `docs/phases/phase-04-actor-wallet-isolation.md` in its reviewed form, including the principal-versus-owned-wallet authorization split, exact additional-wallet creation order, validation-interface and three-mempool-sequence snapshot boundary, integer balance equations, neutral actor-facing views, frozen identifiers and paths, non-serializable authorization context, capability-derived wallet-material security contract, local trusted-operator threat model, and every Phase 4 non-goal.

The Phase 4 plan is now `APPROVED`. Phase 4 implementation remains `NOT_STARTED` until implementation work begins, and Phase 5 remains `NOT_STARTED`. This approval synchronization changes planning/status documentation only; it creates no runtime source, test, evidence, secret, wallet, database, manifest, Docker artifact, cache, Phase 5 work, or push.

## 2026-07-28 — Phase 4 actor-wallet isolation implementation ready for review

Implemented exactly the approved Phase 4 actor capability and wallet-isolation boundary and stopped at `READY_FOR_REVIEW`. Runtime/source commit `ab747675a6e37f058f386ac2d9c8d187d8b50667` has tree `aaf74da634315fd03543f966462b1a97634ee075`, exactly equal to the immutable staged source tree. Its canonical source-inventory SHA-256 is `sha256:8fd1140e85990093c16402b7fffda3f79667b322ad3c02c624ce4a13e355b0d2`.

Phase 4 creates exactly fifteen unique deterministic capabilities and fifteen encrypted, normally locked default P2WPKH descriptor wallets. A fresh bounded operator unlock reconstructs and imports only each actor's four matching Phase 3 bootstrap descriptors. The final two-project E2E found exactly sixty unique actor outpoints totaling `136,000,000` sats, no administrative or cross-actor ownership, and byte/identity-equal Phase 3 and Phase 4 manifests across the same-root runs. Adoption preserved height `102`, best block, zero mempool, distribution transaction and fee, Phase 3 manifest bytes, output geometry, and the exact `150,000,000`-sat economic supply.

Actor identity now comes only from bearer authentication. The internal authorization context is token-free and non-serializable; actor-level wallet creation uses `require_actor_principal(context)`, while every existing-wallet operation uses `require_owned_wallet(context, wallet_handle)`. Strict routes expose neutral wallet, balance, UTXO, history, address, and exact reservation facts. They accept no caller identity, wallet ordinal/name/passphrase/root/descriptor/scope/RPC selection and provide no automatic selection, ranking, recommendation, transaction construction, PSBT, signing, finalization, broadcast, fee behavior, or mining.

The shared wallet snapshot drains the validation-interface queue, requires three equal unsigned mempool sequences plus matching chain and repository terminals, reconstructs the unlocked-plus-locked UTXO union, and discards unstable partial attempts. Both integer balance equations passed confirmed, trusted-unconfirmed, unsafe-unconfirmed, reserved, released, spent, and mixed fixtures. Concurrent wallet creation produced distinct committed ordinals; exact replay did not allocate again. Concurrent reservation of one outpoint now produces exactly one `active` result and one `input_reserved` result, with one Core lock and one repository reservation. Interrupted wallet, address, lock, and release operations reconcile exactly.

Four offline builds from the same export reproduced gateway image `sha256:ecd0ce864c5302eec166c5960ef8162e245943a86982b54f30c4be437e049c1d`. The final complete suite ran with exact Python `3.12.13` and Core `30.3` and passed `438` tests in `961.35` seconds. The collected inventory is `351` unit, `30` integration, `51` security, and `6` E2E tests. Dependency checks, Compose/runtime isolation, source/archive equality, Gitleaks canary/repository/history/staged scans, pre-commit, diff checks, deterministic vectors, same-root reproduction, different-root separation, recovery, exact reset, and secret-surface checks all passed.

The complete sanitized record is in `docs/evidence/phase-04.md`. Raw capabilities, the capability-bundle hash and mappings, wallet secrets, private descriptors/addresses, RPC credentials, private manifest rows, and repository rows are excluded. Possessing a raw capability is explicitly treated as possession of all Phase 4-derived actor wallet material; API scopes are not cryptographic attenuation, and no model-facing component receives the capability.

Phase 4 is not self-approved. Phase 5 has no phase-specific plan and remains `NOT_STARTED`; no event engine, world persistence, outbox, JSONL, migration framework, simulator, economy, LLM, cognition, government, evaluator, administrator, transaction/signing, or later-phase implementation was added. No commit was pushed.

## 2026-07-28 — Phase 4 implementation explicitly approved

Jaume explicitly approved the complete reviewed Phase 4 package at evidence commit `e95f26d0f3ea0e94221122c13d1d8c2d2cdd0eea`, including runtime/source commit `ab747675a6e37f058f386ac2d9c8d187d8b50667`, implementation tree `aaf74da634315fd03543f966462b1a97634ee075`, and final reviewed evidence tree `528cec5f22323a6c3cc3aff0fcdcb5c6ce2bc305`. The Phase 4 plan and implementation are now `APPROVED`. Earlier `NOT_STARTED` and `READY_FOR_REVIEW` entries remain dated historical records and do not describe the current state.

The approval covers the complete reviewed boundary:

- fifteen deterministic actor capabilities and fifteen encrypted, normally locked default actor wallets;
- chain-neutral adoption of sixty Phase 3 actor outpoints totaling exactly `136,000,000` sats, with no administrative or cross-actor ownership;
- principal-only actor identity, `require_actor_principal` for actor-level wallet creation, and `require_owned_wallet` for every existing-wallet operation;
- deterministic additional-wallet creation with a maximum of four wallets per actor, plus actor-requested receive and change addresses;
- explicit caller-selected reservations, persistent Core locks, and deterministic reconciliation;
- stable repository/chain/mempool wallet snapshots, exact integer balance equations, and neutral visibility of confirmed and trusted or unsafe unconfirmed UTXOs; and
- no automatic coin selection or transaction recommendation.

The approved implementation contains no transaction construction, PSBT, signing, broadcast, mining, economy, LLM, cognition, government, evaluator, administrator, or Phase 5 functionality.

Independent review also identified two non-blocking future integration constraints. They are not Phase 4 defects, do not create immediate implementation work, and are preserved only as prerequisites for the future reviewed Phase 7 plan:

1. Before Phase 7 enables outgoing payments, the history projection must accept normal `send` entries whose address is an external recipient rather than an actor-owned address.
2. Before Phase 7 exposes behavioral transaction decisions, `receive_count`, `spend_count`, `first_block_height`, and `last_block_height` must be derived or updated from factual chain history rather than remaining fixed at Phase 4 adoption/address-creation values.

This approval synchronization is documentation-only. It does not alter the approved Phase 4 runtime, the Phase 3 checkpoint, Core wallets, addresses, UTXOs, reservations, locks, or the blockchain; it does not plan or implement Phase 7. Phase 5 plan and implementation remain `NOT_STARTED`.

## 2026-07-28 — Phase 5 event-engine and persistence plan prepared

Created `docs/phases/phase-05-event-engine-persistence.md` as the planning-only Phase 5 specification. It freezes the deterministic simulation clock, HMAC-SHA256 randomness, capability-independent principal and immutable source identifiers, the separate SQLAlchemy/Alembic SQLite repository, exact event/observation/visibility/evidence/link schemas, one-writer atomic commits, transactional outbox and append-only JSONL, logical snapshots, migration/replay recovery, read-only research projections, tests, evidence, and completion criteria.

The plan keeps the Phase 4 gateway repository separately owned and forbids reading, mounting, attaching, migrating, or copying it. Phase 3 bootstrap and Phase 4 adoption remain distinct non-behavioral prehistory anchors. No raw capability or capability-derived secret may enter Phase 5 persistence or outputs, and no Phase 4 wallet, address, UTXO, reservation, Core lock, or blockchain state may change.

The Phase 5 plan is `PLAN_READY_FOR_REVIEW`; Phase 5 implementation remains `NOT_STARTED`. This planning run adds no dependency, migration, database, source, test, runtime artifact, Docker resource, Core operation, Bitcoin transaction, economy, LLM, cognition, government, evaluator, administrator, Phase 6 plan, or later-phase implementation. The plan and this minimal status synchronization remain uncommitted for independent review.

## 2026-07-28 — Phase 5 restricted determinism, migration, registry, and terminal-hash corrections

Corrected only the still-unapproved Phase 5 planning contract. `CommitReceiptTerminalProjectionV1` now includes every immutable receipt field except the redundant `repository_terminal_after` copy, so the logical repository terminal is computed in one pass and the final receipt/head copies are stored atomically without a hash fixed point. Receipt/request/event/outbox/snapshot identities cannot feed the resulting terminal back into its own input, and exact recomputation, mutation, mismatch, and idempotent-replay tests are mandatory.

The plan now separates immutable `run_creation_schema_revision` and `run_creation_migration_manifest_sha256` from mutable reviewed `current_schema_revision` and `current_schema_manifest_sha256`. Historical event/JSONL anchors and identifiers remain bound to creation identity. Migration publication is fixed to checkpoint source and candidate WAL state into their own main files, publish only a sidecar-free candidate main, reject stale destination WAL/SHM, validate database generations around the atomic replacement, and exercise every checkpoint/publication crash boundary without mixing generations.

Only the engine coordinator may derive batches, command IDs, expected-set identities, per-principal command ordinals, seeded ranks, requests, and event intents; only the writer assigns insertion ordinals after complete ordering. The migration-owned Phase 5 registries are closed to seven minimal synthetic substrate events and six commands with exact payloads, state transitions, projections, visibility, evidence/link permissions, and recovery semantics. Every identifier now has a full prefix/domain/canonical-model/exclusion contract, observations bind their grant and complete content, same-time causal order uses sequence as a tie-breaker, actor links remain assertions rather than truth, and `wallet_container_ref` no longer claims to identify a time-specific wallet fact.

Planning-only validation retained branch `main` at committed HEAD `076bdb0b5a88c7a94d860be066aa92ad04b72e49` and tree `7c434abbd79e47fb05064f1229124ef54b18c2d6`, with `origin/main` still `75fd82c2f3dc47958a13b1d81cacacab3c25b5b7`. The required status, whitespace, name-status, complete diff, cached diff, and tracked-file inventory commands were run and inspected. The index is empty, and the only uncommitted paths are `IMPLEMENTATION_PHASES.md`, `PROGRESS.md`, `README.md`, and `docs/phases/phase-05-event-engine-persistence.md`.

Phase 4 plan and implementation remain `APPROVED`. The Phase 5 plan remains `PLAN_READY_FOR_REVIEW`; Phase 5 implementation remains `NOT_STARTED`. Phase 6 plan and implementation remain `NOT_STARTED`. These corrections create no dependency, source, test, migration, fixture, database, JSONL, snapshot, replay candidate, run artifact, Docker/Core/wallet state, stage, commit, or push.

## 2026-09-08 — Phase 5 scheduling and persistence plan corrected

Corrected the unapproved Phase 5 plan from committed baseline `2f3d9b8527b3620b15d549ed920b137b697705b0`. Scheduling now freezes an engine-owned coordinate/slot identity and semantic per-principal command slots before payload collection. Principal ranks exclude payloads, expected command sets, content-addressed batch/command/request IDs, model output, and arrival order. Required tests A–E cover payload invariance, cross-actor rank stability, semantic local order, thread/process arrival permutations, and seed sensitivity.

Replaced full-repository terminal recomputation with typed initialization, commit, and migration transitions. Each terminal extends the verified previous terminal using only the current canonical delta, with receipt/event/source/outbox identities independent of terminal-after. Full open/replay audits validate the chain and row coverage in a forward pass; operation-count tests must prove current-delta-only ordinary terminal work and linear audit work. A separate full logical-state hash remains at explicit snapshot, integrity, and replay/evidence gates. Prior transitions and receipts remain immutable, including idempotent retries after later commits or migration.

Migration is limited to the reviewed `p05_0001_event_store` ↔ `p05_0002_append_only_guards` boundary with unchanged runtime/source, dependency, and registry provenance. Future data-bearing continuation requires separate provenance, historical-registry, and run-identity review. Filesystem requirements follow the trusted local operator model with fixed paths, owner/mode checks, protected symlink rejection, bounded reads, and required atomic/fsync publication; general hardlink and ancestor descriptor-walking requirements are removed. Registered existing reference IDs remain valid only after exact type/run/existence/ownership/visibility/time checks; producers cannot supply authority-bearing self-identities or scheduling values. The six-command/seven-event registry and dependency proposal are unchanged.

Section 27 now recognizes that the original plan was already committed; dated uncommitted-planning entries above remain historical. The correction commit does not approve the plan. Phase 4 plan and implementation remain `APPROVED`; Phase 5 plan remains `PLAN_READY_FOR_REVIEW` and implementation `NOT_STARTED`; Phase 6 plan and implementation remain `NOT_STARTED`. Only the Phase 5 plan and necessary project-local summaries/history change. No Phase 5 implementation, dependency, migration, runtime artifact, Docker operation, or Phase 6 work is introduced.

Validation: the existing non-Docker suite passed `413` tests with `25` Docker-dependent tests deselected in `16.22` seconds under the available `.venv` CPython `3.12.3` and pytest `8.4.1`. A temporary checkout matched all `117` tracked working-tree files byte-for-byte and used only empty private-file metadata fixtures, copied scanner tooling, and temporary test/cache paths; no project credentials were copied or runtime state accessed. This does not reproduce the recorded CPython `3.12.13` Docker runtime validation. The complete corrected plan and diff were reviewed; structural checks verified the independent rank and incremental terminal formulas, tests A–E and operation-count requirements, all phase gates, and unchanged command/event/payload/projection registries, dependency proposal, and Phase 3/4 boundaries. `git diff --check`, Gitleaks `8.30.0` canary/repository/history gates, pre-commit configuration validation, and the existing all-files pre-commit check passed. No Docker command was invoked.

## 2026-09-08 — Bounded Phase 5 research-design amendment ready for external review

Verified start: branch `main`, clean working tree and empty index at `1d030e7bd8702b11069bfb9847c43d349c85c32d` (`docs: correct Phase 5 event engine persistence plan`). The user reports that the preceding Phase 5 plan completed external review; local documents had not recorded plan approval. This material normative amendment requires renewed review and leaves Phase 5 plan `PLAN_READY_FOR_REVIEW`, implementation `NOT_STARTED`. Phases 0–4 and the future cognitive architecture retain their approvals; Phase 6 plan and implementation remain `NOT_STARTED`. The older workspace summaries are stale relative to these project-local phase records and were not changed in this bounded task.

The previous randomness key included the treatment-bearing run digest; principal/schedule draw coordinates and principal-digest rank tie-breaking also depended on the execution. The amended `phase05-hmac-sha256-v2` contract keeps complete execution provenance and separates typed matched-scenario/block, exogenous, and treatment contexts. Exogenous principal ranking uses stable semantic kind/ordinal and frozen lifecycle/schedule slots, including semantic collision tie-breaking. The existing synthetic occurrence remains explicitly treatment-specific and command-dependent. The closed six-command/seven-event registry remains intact, with only that draw's context/class contract clarified. Embedded run metadata, exact canonical inputs/hash/HMAC formulas, failure rules, seedless replay bindings, required evidence, R1–R7 acceptance tests, and independently calculated public known-answer vectors are documented; no runtime/test module is created.

Roadmap and cognitive documentation preserve payment intent → assigned wallet-control policy → wallet-specific adapter → normalized result evidence → Bitcoin regtest, with wallet-specific raw/provenance evidence and future reproducible per-actor assignments. Manual construction remains the approved initial condition alongside future conventional-wallet comparators. No Sparrow automation approach, policy registry, adapter, or dependency is approved. `wallet_container_ref` remains policy-neutral and asserts no wallet fact; principal identity, Phase 4 ownership, and node/backend boundaries remain intact.

The directly relevant research constraints are recorded: no explicit privacy instruction does not erase pretrained knowledge; capability, observed behavior, articulation, adaptation, learning, social transmission, and social learning require distinct claims; the complete run is the primary replication unit; frozen offline analysts must later complement adaptive government measurement; full reflection is a treatment; and run counts/durations, including pilot allocation, remain subject to pilots and analysis requirements. The earlier fixed ten-seed instruction is removed. This does not create experimental methodology or plan Phase 6.

Validation used temporary arithmetic/static scripts and caches under `/tmp`, with the available CPython `3.12.3`; it does not claim the approved `3.12.13` runtime was exercised. R1–R6 derivation-level assertions passed, including all 16 semantic principal slots, forced rank ties, changed source/dependency provenance, and a second HMAC construction. All 21 published digest/output cells matched recomputation. Static checks passed for exact Git base/scope, empty index, no untracked repository files, balanced Markdown fences, phase gates, exogenous dependency exclusions, and byte-identical migration, visibility/link, outbox, repository hashing/snapshot, crash, rollback, command-payload, actor-projection, wallet/principal identity formulas, and Phase 6 roadmap sections. Full Phase 5 fixture/replay tests, including R7, are specified for later approved implementation and were not run. No Python regression suite or Docker command was run because this amendment changes documentation only.

The initial working-tree Gitleaks check flagged ordinary prose after a colon as labelled seed material (`bitcoin-village-labelled-seed-v1`); the redacted report identified the exact new replay sentence. Replacing that colon with a sentence boundary preserves the meaning without changing scanner rules. Final `git diff --check`, static/vector consistency checks, Gitleaks `8.30.0` canary/repository/history gates, pre-commit configuration validation, and the existing all-files pre-commit hook passed. The hook scans the index, which remains empty; the separate repository gate scanned the amended working-tree content. The complete five-file diff was reviewed and retained as `/tmp/phase05-amendment.diff` for external review.

Only `docs/phases/phase-05-event-engine-persistence.md`, `IMPLEMENTATION_PHASES.md`, `README.md`, `docs/architecture/agent-cognitive-architecture.md`, and this log are amended. No source, migration, dependency, Compose/Core/gateway/actor-wallet configuration, Phase 4 test or evidence, blockchain/wallet state, runtime artifact, LLM/cognition, economy, transaction behavior, wallet integration, or Phase 6 work is created or modified. The earlier mandatory correction commit belonged to the completed correction run; this amendment remains uncommitted with no staging, approval claim, or push, for external review.

## 2026-09-08 — Amended Phase 5 plan explicitly approved

The user explicitly approved the complete 2026-09-08 five-file amendment after independent external review, including independent recalculation of the published randomness known-answer vectors, and authorized Phase 5 implementation. The reviewed base is `1d030e7bd8702b11069bfb9847c43d349c85c32d`; the complete amendment diff was rechecked with an empty index and no untracked implementation. Earlier review-pending entries remain historical.

Phase 4 plan and implementation remain `APPROVED`. Phase 5 plan is `APPROVED`; implementation remains `NOT_STARTED` at this documentation-only approval boundary. Phase 6 plan and implementation remain `NOT_STARTED`. The approval commit contains only the reviewed five-file amendment and minimal approval wording; implementation must follow Section 24 and stop at `READY_FOR_REVIEW`, without self-approval or Phase 6 work.

## 2026-09-09 — Interrupted Checkpoint A resumed within the user’s bounded scope

The latest user instruction permits completion and fresh verification of Checkpoint A only. Checkpoints B–D already contain partial uncommitted work from the interrupted execution; this continuation preserves it and uses replay/migration only as required by R7. B–D remain incomplete. E (full compatibility/security validation, source freeze and implementation commit) and F (committed-tree validation and final evidence/status commit) are not started. Phase 5 is not ready for review and is not approved; Phase 6 remains not started.

Reconstruction ran `git status --short --branch`, `git log --oneline --decorate -n 15`, `git diff --check`, `git diff`, `git diff --cached`, and `git ls-files`. HEAD remains `f35c6b1e85cc574ce616f125288d8057911397ea` (`docs: approve amended Phase 5 event engine persistence plan`), tree `a07823473a3ee900695e9841f5bdee6373754631`, parent `1d030e7bd8702b11069bfb9847c43d349c85c32d`. There was no unexpected commit or staged content. The implementation and evidence commits do not exist. No commit, history rewrite or push is performed in this continuation.

The interrupted tracked changes were `pyproject.toml`, `requirements.in`, and `requirements.lock`. The exact 31 untracked implementation files were:

```text
migrations/alembic.ini
migrations/env.py
migrations/script.py.mako
migrations/versions/p05_0001_event_store.py
migrations/versions/p05_0002_append_only_guards.py
scenarios/events/phase05_deterministic_fixture_v1.yaml
src/bitcoin_village/domain/__init__.py
src/bitcoin_village/domain/event_schemas.py
src/bitcoin_village/engine/__init__.py
src/bitcoin_village/engine/clock.py
src/bitcoin_village/engine/randomness.py
src/bitcoin_village/engine/replay.py
src/bitcoin_village/engine/writer.py
src/bitcoin_village/persistence/__init__.py
src/bitcoin_village/persistence/canonical.py
src/bitcoin_village/persistence/database.py
src/bitcoin_village/persistence/migrations.py
src/bitcoin_village/persistence/models.py
src/bitcoin_village/persistence/outbox.py
src/bitcoin_village/persistence/repository.py
src/bitcoin_village/persistence/snapshot.py
tests/e2e/test_phase05_event_persistence.py
tests/integration/test_phase05_atomic_writer.py
tests/integration/test_phase05_migrations.py
tests/integration/test_phase05_outbox_recovery.py
tests/integration/test_phase05_snapshot_replay.py
tests/unit/test_phase05_canonical.py
tests/unit/test_phase05_clock_randomness.py
tests/unit/test_phase05_repository.py
tests/unit/test_phase05_schemas.py
tests/unit/test_phase05_visibility_evidence.py
```

The correction already in the interrupted tree required the original typed fixture and Phase 1 base configuration at live initialization. Review confirmed canonical fixture hashing and the unchanged Phase 1 configuration commitment (including its explicitly set-valued mode semantics), rather than hashing YAML presentation bytes. The fixture’s matched scenario, treatment and prehistory hashes must agree with the run. The existing run-ID formula and exogenous/treatment context definitions are unchanged. No filesystem enumeration determines an input identity.

Review found a second pre-mutation gap: the live randomness owner’s seed commitment and contexts were not explicitly bound to the run before storage creation. `Randomness.verify_run` now checks the execution, commitment, exogenous/treatment context IDs and epoch. `EngineWriter` validates this binding, the complete principal bijection, and the existing creation-transition provenance checks before creating paths or applying a migration. The checks release and clear live material on failure. New tests cover mismatched fixture value/configuration/prehistory, seed/block/treatment substitution, a forced full-digest principal collision, and changed source/dependency claims with no repository creation.

Seedless replay remains separate. It consumes committed typed records and retained trusted terminals, requires the reviewed implementation provenance, and does not invoke live initialization or load the original mutable fixture/profile files. Tests disable those live input paths and successfully replay; eight additional cases corrupt context/class/coordinates/output in rank or occurrence records, refresh physical checksums, and demonstrate that semantic auditing rejects each copied snapshot before creating a replay candidate. Original snapshots remain unchanged. An initial version of the corruption test supplied noncanonical inventory framing and was corrected to reach the semantic audit; it was not a runtime regression.

This continuation changes `engine/randomness.py`, `engine/writer.py`, the schema/randomness/repository unit tests, the atomic-writer/snapshot-replay integration tests, the matched-treatment E2E test, and this progress log. The exact identifier constants use an independent literal standard-library reference. Scheduling tests additionally cover complete semantic tie order across treatments, contradictory same-coordinate output, and rejection of producer authority fields. The supplemental collision test injects changed canonical content after identifier derivation and confirms zero writes for all populated repository record families; input/schema validation is tested separately.

Fresh final validation passed under CPython `3.12.13`, SQLite `3.45.1`, SQLAlchemy `2.0.51`, Alembic `1.18.5`, Pydantic `2.11.7`, and pytest `8.4.1`. It used the exact runtime at `/tmp/bvs-phase05-runtime/venv/bin/python` with `LD_LIBRARY_PATH=/tmp/bvs-phase05-runtime/usr/local/lib`. Pytest supplies `src` through project configuration; standalone Python inspection additionally needs `PYTHONPATH=src`. The working-tree implementation inventory is `sha256:e234bdc4110c1dbbcd4bc7d76a036218f5f36a8dbf1d3d38417d436db6566701`; the dependency lock is `sha256:a3021ce0073ef54aa62de48e7776767ff26834938b9d7784552202ec6a6f1763`. These identify the tested uncommitted source, not a source freeze or implementation commit.

The main fresh invocation selected the five Phase 5 unit files (canonical, clock/randomness, schemas, repository, visibility/evidence), atomic-writer and snapshot-replay integration files, and the matched-treatment E2E file, with `-q -s --tb=short --junitxml=/tmp/phase05-checkpoint-a-final.xml`: **229 passed in 1044.29 seconds; 0 failures, 0 errors, 0 skipped**. The supplemental `tests/unit/test_phase05_schemas.py -k full_identifier_reuse` invocation passed after the same final runtime correction (**1 passed in 28.12 seconds**, 132 deliberately deselected). Both temporary JUnit reports were inspected. Across these invocations, **230 distinct tests passed**, with no unavailable Checkpoint A test. Results printed before the final runtime correction do not support this completion claim. No raw experimental seed or key is recorded in this log.

| Fresh validation group | Passed |
| --- | ---: |
| Canonical bytes, primitive bounds and rejection | 29 |
| Clock, context/HMAC vectors, semantic mappings and rejection sampling | 27 |
| All 117 V1 models, independent ID calculations/exclusions, 30 identifier/hash constants and collision check | 133 |
| Initialization provenance, reopen and actual N/2N work counts | 13 |
| Complete closed fixture registry, projections, sources and grant identity | 4 |
| Scheduling A–E, forced semantic ties, admission failures, rollback and single writer | 13 |
| Seedless replay, interruption/resume, original-input absence and eight draw-tampering cases | 10 |
| Full matched-treatment R1–R7 committed fixture | 1 |

R1 reproduces the complete same-input fixture and historical-request retries. R2 compares every recorded exogenous draw at all 16 relevant semantic principal slots across treatments. R3 verifies distinct configuration/treatment/run/principal/schedule/command identities and independent chains. R4 separates the independent block in committed runs and the valid scenario-input arithmetic vector. R5 verifies the treatment-context vectors with fixed mathematical coordinates and exact run-scoped subject/command ownership in live events. R6 checks source/dependency identity separation, forbidden authority coordinates, context/slot/class substitution, bijections and complete semantic ordering under forced equal ranks. R7 separately replays A, B and the independent block, each before and after the approved migration round trip, with interruption/resume, later commits and exact historical receipts; complete logical records, draws, identities, schedules, state, terminals and JSONL match each run’s own snapshot. Tampered contexts/classes/coordinates/outputs fail against retained trusted evidence.

Checkpoint A is complete. The final working tree remains intentionally dirty: no staged files, four modified tracked files (`PROGRESS.md` and the three dependency/package files), and the 31 untracked Phase 5 files above. HEAD is unchanged; no implementation or evidence commit exists. `git diff --check` and separate whitespace checks for all 31 untracked files pass. This progress entry is a checkpoint report, not final Phase 5 evidence or phase approval. Execution stops here without beginning Checkpoint B.

Environment and remaining boundaries: R1–R7 uses a fresh anonymous operator input and the retained sanitized approved Phase 4 verification artifact; it is not a new Core/Docker compatibility gate. There are no newly tracked debug/runtime artifacts. Private test databases, snapshots and temporary reports remain under pytest’s temporary root or `/tmp`; earlier ignored tool/runtime material is preserved. Phase 1–4 compatibility, full security/isolation, all persistence crash boundaries, and final evidence remain deferred. In particular, Checkpoint C must finish the standalone-JSON LF framing contract, and Checkpoint D must finish the operational-record/publication/crash matrices. No protected Phase 1–4 source/test, Compose/Docker file, gateway lock, wallet or capability surface is modified by this continuation.

## 2026-09-10 — Checkpoint B domain semantics and bounded validation

The user authorized Checkpoint B only, continuing the intentionally dirty Phase 5 tree after A. At the B start, HEAD was `f35c6b1e85cc574ce616f125288d8057911397ea`, tree `a07823473a3ee900695e9841f5bdee6373754631`, on `main` two commits ahead of cached `origin/main`. The four tracked modifications were `PROGRESS.md`, `pyproject.toml`, `requirements.in`, and `requirements.lock`; the preceding A entry lists the 31 untracked Phase 5 files. Nothing was staged. The required Git reconstruction commands, complete approved plan, and all partial Phase 5 implementation surfaces were reviewed. Existing B work supplied the closed handlers, invocation coordinator, projections and source/reference interfaces; C/D supplied partial storage, outbox, migration, snapshot and replay machinery needed to exercise those semantics.

The state kernel now rejects a payload whose exact registered type does not match its event, including the three sequence-only event types. Visibility construction validates run membership, source time/sequence, grant basis, recipient and exact projection eligibility before constructing an actor projection. Source registration/resolution checks the underlying type/identifier prefix and run, and visibility also checks the principal's run. The in-memory reference interface now rejects evidence/causal cycles and repeated correlation pairs; committed graph checks retain the existing recursive CTE, and full audits retain their single full-graph traversal. Producer submission preserves stable domain/secret rejection codes and suppresses external exception text. No V1 schema, identifier formula, registry, randomness process or scheduling algorithm changed.

| Area | Implemented contract and targeted evidence |
| --- | --- |
| B1 | Closed six-command/seven-event lifecycle, exact tentative state transitions, contiguous event ordinals/sequences, receipts, immutable sources, grants, observations and structural links; complete fixture coverage. |
| B2 | Producers submit registered payloads only through pre-bound ports. Tests reject authoritative identifiers, coordinates, ordering fields, foreign invocation ownership and wrong emitter kind for every command schema. |
| B3 | Claims change only sequence/state-hash bookkeeping, retain claim classification in both actor projections, and never set the objective fixture counter. Evidence and typed links remain structural assertions. |
| B4 | All seven projections use direct field allowlists. Source-access traps reject every non-allowlisted field and any full-event/payload serialization before an actor projection can be built. |
| B5 | Existence, source type, run, principal ownership, information class, future-reference and grant/observation agreement checks; private observations and raw events cannot be cited by unauthorized actors. |
| B6 | Causal order uses simulation time then authoritative sequence. Equal endpoints, reversed sequence/time, future references and evidence/causal cycles fail; correlation endpoints are canonical and unique per typed pair, while correlation cycles remain permitted. |
| B7 | Two nonbehavioral prehistory anchors remain at sequence zero and the epoch. Initialization creates the first behavioral event at sequence one; no Phase 3/4 behavioral history is fabricated. |
| B8 | B consumes A's frozen schedules. Three valid committed payload variants preserve mixed-schema semantic order against alphabetical sorting, and A–E exercise payload/hash reversals and shuffled/reversed/thread/process arrival. |
| B9 | Exact historical retries return the original receipt and terminal without running handlers or inserting rows, including after later commits/reopen. Valid changed content for the same committed schedule and forged reuse of an existing request ID fail before insertion. |
| B10 | Missing, malformed, unauthorized, late, duplicate, conflicting, invalid-reference and impossible-transition failures remain distinct fixed codes. Rejected decisions remain unchanged in their pending invocation/request; no repair or synthetic success is inserted. |
| B11 | The entire closed fixture runs with Phase 4 imports/private-file reads, database attachment and network connections forbidden. Static imports remain free of the gateway, wallet adapters and behavioral runtimes. |
| B12 | Wallet containers remain opaque, distinct by run/principal/wallet ordinal, with no wallet software or policy in principal identity and no Core/Sparrow/manual policy runtime. |

Changes made during B are limited to `src/bitcoin_village/engine/clock.py`, `src/bitcoin_village/engine/writer.py`, the `SourceView` domain interface in `src/bitcoin_village/persistence/repository.py`, `tests/unit/test_phase05_visibility_evidence.py`, `tests/integration/test_phase05_atomic_writer.py`, new `tests/security/test_phase05_isolation.py`, and this log. The grant-identity test now compares two permitted explicit grants, rather than constructing a grant to an actor excluded by the granting event. The earlier baseline comparison verified 47 schema/randomness/Phase 4/C/D/scenario/test files byte-for-byte and verified that `repository.py` is unchanged outside `SourceView`. No standalone-JSON framing, migration, outbox, transition, snapshot or replay implementation was extended.

Fresh validation completed against source inventory `sha256:bbeceb92133f09b95ecbf6249fda0faf5423d8b1a44b4e4f0158d7c8af7c7af6` and unchanged dependency lock `sha256:a3021ce0073ef54aa62de48e7776767ff26834938b9d7784552202ec6a6f1763`. A session reset removed the earlier `/tmp` runtime, baseline copy and reports and invalidated the running R7 handle; that interrupted execution is not counted as fresh completion evidence. The approved Python OCI manifest/layers were verified again and only `usr/local` was restored under ignored `.tools/phase-05/checkpoint-b-runtime/`; all 26 packages were installed offline from the exact hash-locked wheels. Current reports and a tested-file inventory are retained under ignored `.tools/phase-05/checkpoint-b-validation/` so completed evidence survives a session reset. This is local checkpoint validation, not the final implementation source freeze or Phase 5 evidence artifact.

The current `b.xml` report records **87 passed in 55.22 seconds**, comprising 76 visibility/reference/event-domain cases, eight invocation/idempotency/ordering cases and three isolation/neutrality cases. The current `a-foundations.xml` report records **65 passed in 56.34 seconds**, comprising 29 canonicalization cases, 27 clock/randomness/vector cases and nine scheduling A–E, semantic-tie and draw-conflict cases. Both reports have zero failures, errors or skips. These are fresh results from the restored runtime; the interrupted execution's reports are not included. `pip check`, `git diff --check`, untracked Python parsing and whitespace checks passed. CPython is `3.12.13`, SQLite `3.45.1`, SQLAlchemy `2.0.51`, Alembic `1.18.5`, Pydantic `2.11.7`, PyYAML `6.0.2`, and pytest `8.4.1`.

The current `a-r7.xml` report records **10 passed in 851.63 seconds**, with zero failures, errors or skips: one complete matched-treatment R1–R7 fixture plus nine seedless-replay/tampering cases. A, B and the independent block each replay their own complete state, identifiers, draws, schedules, events, transitions, receipts, terminals, logical state and JSONL before and after the reviewed migration round trip. Exact retries remain unchanged after later commits and migration; interrupted replay resumes. Same-input reproduction matches, matched treatments retain identical exogenous draws at all 16 semantic slots and distinct authoritative identities/chains, and the independent block separates its exogenous context. The eight context/class/coordinate/output corruptions fail against trusted retained terminals; seedless replay succeeds with original mutable fixture/configuration access disabled.

Across the three final reports, **162 distinct tests passed: 87 B tests and 75 A regressions; zero failures, errors, skips or unavailable required B/A regression tests**. Earlier interrupted/development results are excluded. Report SHA-256 values are `7ed425d837643d3d7e04dbf5f6aa70f85de3c2a74c1e4461bb71a3d84a572c95` (`b.xml`), `ea2f521ed63a516f2ef19821a9034beb268df57d370bbc4b8b00011df4836c2f` (`a-foundations.xml`), and `e219ac8e903f1fac304a9be9a026e6b3da0553341b6955d95dfe3b10cb190d7a` (`a-r7.xml`). The inspected local `results.json` deduplicates test identities and records these report hashes. The final file inventory proves all tested runtime/test inputs stayed byte-identical; only this progress entry changed after test capture.

All three invocations used `LD_LIBRARY_PATH=.tools/phase-05/checkpoint-b-runtime/usr/local/lib .tools/phase-05/checkpoint-b-runtime/venv/bin/python -m pytest`, with separate local cache basetemps, `--tb=short`, and the named JUnit reports. B selected visibility/evidence, isolation and atomic-writer files with `-k 'not test_every_atomic and not test_one_writer and not test_d_arrival and not test_a_b_c and not test_e_seed and not test_r6 and not test_same_coordinate'` (11 unrelated/regression cases deselected). A foundations selected canonical, clock/randomness and atomic-writer files with `-k 'not test_b_ and not test_every_atomic and not test_one_writer and not test_missing_duplicate and not test_payload_port'` (10 cases deselected). R7 selected the E2E and snapshot-replay files with `-k r7` (one broader replay case deselected). No Docker command or expensive unrelated full-suite gate ran. Phase 2/3/4 Docker/Compose compatibility, complete persistence/crash matrices, full Gitleaks/pre-commit and final committed-tree gates remain deferred to their checkpoints; no historical Docker result is counted as fresh validation.

Checkpoint B is complete. Ground truth, allowlist-built observations, actor claims and nonbehavioral prehistory remain separate; availability introduces no claim that a future LLM saw the information. No Phase 4 repository access, actor-wallet adapter, Core/Sparrow/manual wallet policy, transaction construction or later behavioral runtime was added. C remains partial and still needs standalone-JSON LF framing and its complete persistence gates; D remains partial and still needs its operational/publication/crash matrices; E's complete compatibility/security/Docker gates and F's source freeze, implementation commit, committed-tree validation and evidence/status commit remain unstarted. Phase 5 implementation is not `READY_FOR_REVIEW`.

Final Git state remains intentionally dirty: HEAD and its tree are unchanged, no files are staged, the same four tracked files are modified, and there are 32 untracked Phase 5 files (the prior 31 plus `tests/security/test_phase05_isolation.py`). No implementation/evidence commit, history rewrite, push, phase self-approval or Phase 6 work occurred. This execution stops after Checkpoint B.

## 2026-09-10 — Checkpoint C persistence and transactional publication

The user authorized Checkpoint C only from the existing dirty implementation. Reconstruction independently confirmed HEAD `f35c6b1e85cc574ce616f125288d8057911397ea`, tree `a07823473a3ee900695e9841f5bdee6373754631`, parent `1d030e7bd8702b11069bfb9847c43d349c85c32d`, `main` two commits ahead of cached `origin/main`, four tracked modifications (`PROGRESS.md`, `pyproject.toml`, `requirements.in`, `requirements.lock`), 32 untracked Phase 5 files and an empty index. The required Git commands and complete 1,901-line approved phase-specific plan were reviewed. A C-start inventory and exact file copies were retained in ignored `.tools/phase-05/checkpoint-c-start/` to check scope. No temporary/debug file was present among tracked or untracked project inputs.

Existing C work already provided typed SQLite storage, the complete atomic writer, transition/audit machinery, two manual Alembic migrations, SQL guards, a transactional outbox and persistence helpers. Existing partial D work included private migration journals/candidates/backups and generation publication, snapshot publication, and resumable recorded replay. Those workflows remain in place. C changes their standalone JSON framing and minimum persistence validation only; the broader D operational/publication/crash matrices remain deferred.

`canonical_json` and every content/identifier hash retain their existing bytes without LF. New `standalone_json` and `parse_standalone_json` require exactly those canonical bytes plus one `0x0a` LF. Snapshot logical files, manifests/inventories, migration journals/active pointers and replay checkpoints/manifests/attempt pointers now use that framing. JSONL retains one exact canonical bundle plus LF per row. Artifact byte lengths/checksums include the physical LF; logical/content hashes exclude it unless their formula explicitly hashes line bytes. No V1 schema, registry, identity formula or dependency changed.

Outbox materialization rejects an active SQLite transaction without rolling it back. It validates every committed outbox payload, sequence, export-chain link and acknowledgement before modifying an existing file. Only an exact incomplete prefix of the next pending append is truncated and republished; malformed bytes, extra tails, missing records and missing LF from acknowledged history fail while preserving the file and delivery rows. A complete unacknowledged line is recognized without duplication. Repeated delivery leaves an acknowledged row unchanged. An absent JSONL file is rebuilt from SQLite after transactionally resetting its derived delivery bookkeeping, so an interrupted regeneration can resume. Explicit trusted rebuild preserves the damaged materialization under its digest before recreating it.

SQLite backup remains the source of snapshots/candidates, including committed frames still present in WAL. Main-only snapshot validation now requires no sidecars and a persisted DELETE-mode header before an immutable read. Migration publication checks the expected DELETE/WAL header at the existing persistence boundaries. A SQLite connection also closes cleanly when a fixed-code validation error occurs during setup. Broader journal/crash algorithms were not extended.

| Requirement | Implemented contract and validation scope |
| --- | --- |
| C1 | SQLite alone owns authoritative state; JSONL is derived from committed rows. |
| C2 | Event outbox entries are inserted inside the event transaction; an injected publication attempt during that transaction sees no committed event/outbox through a reader and publishes nothing. |
| C3 | Exact standalone JSON/LF framing; empty, single/multiple, missing-LF, truncated, malformed and corrupted-tail cases, including real snapshot read boundaries. |
| C4 | Existing typed initialization, commit and migration deltas/records retain their non-circular terminal construction; independent standard-library hash assertions verify it. |
| C5 | Normal commits consume the cached terminal, three current control projections and current delta. History enumeration and full logical hashing are forbidden in the operation-count test. |
| C6 | One transition traversal, one inventory coverage pass and one graph pass; actual N/2N counters are retained in the C JUnit report. |
| C7 | Explicit logical snapshots/hashes remain separate from transitions, receipts and ordinary open/commit work; delivery bookkeeping does not alter the logical hash. |
| C8 | Fault injection covers every insertion/control-write stage in a mixed engine/actor commit, checking zero partial rows across every table before retry. |
| C9 | A competing process cannot acquire the writer; projections set SQLite `query_only` and reject even operational-field writes. |
| C10 | Exact retries preserve the original receipt, rows and terminal without handlers/inserts, including after reopen; changed content fails before insertion; uncertain post-commit results require reopen. |
| C11 | All 26 append-only tables reject SQL UPDATE/DELETE/REPLACE and ORM mutation. Outbox/control identity guards and completed-journal guards are tested separately from permitted operational bookkeeping. |
| C12 | Only manual `p05_0001_event_store` and `p05_0002_append_only_guards` exist. Revision graph, exact script/SQL manifest hashes, empty upgrades/downgrades and data-loss rejection are checked. |
| C13 | The reviewed data-bearing downgrade/re-upgrade appends migration transitions, preserves history and creation identity, and replays afterward; ordinary commits require the guarded head. |
| C14 | Tests leave committed events in WAL while main bytes remain unchanged, then verify backup/snapshot inclusion; immutable live-WAL reads and stale final-name sidecars fail. |
| C15 | Committed-but-unpublished, complete-but-unacknowledged, incomplete-pending-tail, historical-corruption and absent-materialization recovery cases are exercised. |
| C16 | Published bytes must exactly equal canonical committed bundle bytes, stored line bytes and line hashes; platform newline/format variations fail. |
| C17 | Existing open audit validates schema, provenance, run, chain, control heads and complete row coverage before continuation, without full logical-state hashing. |
| C18 | Event, included receipt fields, excluded receipt terminal copy, transition, outbox, heads, run/request and migration-provenance mutations are rejected after exact SQL guards are restored. JSONL corruption is independently rejected. |
| C19 | Explicit Phase 4 import/file/attachment/network isolation checks and the tested source inventory preserve the independent Phase 5 repository. |
| C20 | Wallet containers remain opaque and policy-neutral; no wallet adapter, transaction/PSBT/signing/broadcast or future behavioral runtime is added. |

C changes are limited to six runtime files (`persistence/canonical.py`, `database.py`, `outbox.py`, `snapshot.py`, `migrations.py`, and `engine/replay.py`), six existing test files (`test_phase05_canonical.py`, `test_phase05_repository.py`, `test_phase05_atomic_writer.py`, `test_phase05_migrations.py`, `test_phase05_outbox_recovery.py`, `test_phase05_snapshot_replay.py`), new `tests/integration/test_phase05_persistence_contract.py`, and this log. Both migration scripts, A/B runtime code, closed schemas/registries, dependency inputs/lock, and all tracked Phase 1–4 inputs remain byte-identical to the C start. The snapshot tamper helper's physical inventory framing was updated so its existing R7 negative tests still reach semantic verification.

Development validation first passed 39 existing canonical/outbox tests. The next run passed 101 cases and found one new test setup error: its request-tamper case named a nonexistent field. The case now mutates the actual committed expected-command-set hash. A subsequent migration/persistence/snapshot/audit run passed 58 selected cases. These development runs are not counted as the final fresh C/A/B results.

Fresh final `c.xml` records **98 passed in 319.61 seconds**, and `regression-ab.xml` records **149 passed in 110.68 seconds**, both with zero failures, errors or skips. The C run includes 144 injected atomic failure stages and all 26 append-only tables through each of four mutation paths. The A/B run covers canonicalization, clock/randomness, scheduling A–E, semantic retries, claims, observations and visibility/reference boundaries. Report SHA-256 values are `8139fb1ba33d70d39ab18dfb7bffc134002beb0fff62d315daa4460521527a92` (`c.xml`) and `abed2bc4892cb386c197d997c5ec97477935f68732554470972ac609cb4bcbee` (`regression-ab.xml`).

The final coverage review added one focused test for retrying the exact uncertain request after SQLite commit and before caller acknowledgement. After restart it returns the stored receipt without a handler, insertion, sequence allocation, duplicate JSONL or terminal advance; conflicting content fails without mutation. `c-retry.xml` records **1 passed in 4.05 seconds**, SHA-256 `2a7ecda9aeed354fac9edc1559b2f24f04fc5e84e9d3ec653ee99c8b6258c4e1`. Existing test definitions were byte-preserved when this single test was appended; no runtime input changed during validation.

`regression-r7.xml` records **10 passed in 867.83 seconds**, SHA-256 `39280bd4b0e46e29991bf8488245860d2d28c347f9412e2cab965e626d8683ff`. The matched-treatment fixture verifies same-input reproduction, matched exogenous draws with distinct authoritative identities, an independent block, seedless interrupted/resumed replay, and exact replay before/after the reviewed migration round trip. The nine further R7 cases cover recorded draw corruption and replay without loading original mutable inputs. The retained sanitized approved Phase 4 verification artifact is the only Phase 4 runtime artifact read; no Phase 4 database, capability bundle or wallet data is accessed/copied.

The four inspected reports contain **258 distinct passing tests: 99 C tests and 159 A/B regressions; zero failures, errors, skips or unavailable required tests**. `results.json` checks unique test identities and report hashes. Invocations use `LD_LIBRARY_PATH=.tools/phase-05/checkpoint-b-runtime/usr/local/lib .tools/phase-05/checkpoint-b-runtime/venv/bin/python -m pytest`, separate C/A/B/R7 basetemps, `--tb=short`, `-o junit_family=xunit1`, and the named JUnit reports. C selects its new persistence contract/outbox tests, the three standalone-framing functions, initialization/N2N audit tests, atomic rollback/one-writer tests, minimum migration/sidecar cases, interrupted snapshot replay, and isolation checks. A/B selects canonical, clock/randomness, visibility/evidence and atomic-writer files with `-k 'not standalone and not test_every_atomic and not test_one_writer'`; R7 selects the E2E and snapshot-replay files with `-k r7`. The supplemental invocation selects only `test_retry_of_uncertain_committed_request_after_restart`. No broader D journal-boundary test or Checkpoint E compatibility matrix is included.

The measured full-audit counters use N=3 and 2N=6 additional ordinary occurrence commits after the same initialization baseline. The complete baseline/N/2N values are:

| Actual operation counter | Baseline | N=3 | 2N=6 |
| --- | ---: | ---: | ---: |
| Authoritative rows | 137 | 491 | 845 |
| Transitions | 2 | 5 | 8 |
| Receipts checked | 1 | 4 | 7 |
| Reference edges | 0 | 87 | 174 |
| Canonical row bytes | 348,339 | 2,005,677 | 3,664,115 |
| Canonical transition bytes | 158,825 | 868,838 | 1,579,342 |
| SHA calls | 254 | 878 | 1,499 |
| Bytes actually hashed | 1,091,974 | 4,319,138 | 7,547,668 |

After subtracting fixed initialization work, rows, transitions, receipts and edges double exactly; byte/hash counters meet the test's 1.9–2.1 ratio tolerance. The plan requires measured linear scaling and does not specify this numerical tolerance. Each audit has one coverage pass and zero full logical hashes. Equally sized ordinary commits at N and 2N both consume 118 new rows, three current control projections and 953 SHA calls, with zero historical rows serialized and zero full logical hashes. They hash 1,586,987 and 1,588,270 bytes respectively; the small difference is current coordinate/sequence encoding, within the tested 0.98–1.02 ratio bound. Complete counters remain machine-readable JUnit properties.

The pinned environment is CPython `3.12.13`, SQLite `3.45.1`, SQLAlchemy `2.0.51`, Alembic `1.18.5`, Pydantic `2.11.7`, PyYAML `6.0.2`, pytest `8.4.1`; all 26 installed package versions match the approved artifact manifest, and `pip check` passed. Tested runtime source inventory: `sha256:188194e929d18ac5bc6bcf798693061c7af45e4cd0e29d2abc5a2505d083d23c`. Unchanged dependency lock: `sha256:a3021ce0073ef54aa62de48e7776767ff26834938b9d7784552202ec6a6f1763`. Local JUnit reports, environment and tested-file inventory are retained in ignored `.tools/phase-05/checkpoint-c-validation/`; these are checkpoint validation records, not final Phase 5 evidence or a committed source freeze.

The current schema manifest is `sha256:3efe3193273749bbe45fca3b51f083eb58015a27894670a7467089eaa0228707`. The unchanged manual migration hashes are:

| Revision | Script SHA-256 | Upgrade SQL SHA-256 | Downgrade SQL SHA-256 |
| --- | --- | --- | --- |
| `p05_0001_event_store` (parent: base) | `4330467c6b116afa106cd2dd3377aa5836db7bc4bd56d270feee87e8c145307f` | `89ac946a5928a1d6282e4ad4e37cc9d0c91a96b367c5f572e801e88289e4c645` | `20acb545df24fe6a6ab5a3bbe5ecd0f8cfeb6981c53770c54959d691c28b683c` |
| `p05_0002_append_only_guards` (parent: 0001) | `d27c43f82d73d58e38c22eb72cab77d3bcdb4a637189165a1967e35943121b06` | `8acad4f43d63ab8233dff973202fa27e731c917f0012230217bd8a4a3409d556` | `2ef1e338b4666181580d1fb864f4907a2f7c2821db8df45c2be47c11e8974fb2` |

Final Git/source checks confirm the same HEAD/tree, no staged files, the same four tracked modifications, and 33 untracked Phase 5 files (the prior 32 plus the new persistence-contract test). All runtime/migration/dependency/fixture inputs stayed byte-identical during the final tests; only this log and the separately tested appended retry case changed afterward. Untracked Python syntax/whitespace checks and `git diff --check` passed. The A/B implementation and all tracked Phase 1–4 files remain unchanged from the C-start inventory.

Checkpoint C is complete. No Docker command, complete project compatibility matrix, D journal-boundary matrix, implementation/evidence commit, staging, history rewrite, push or final Phase 5 evidence has been performed. D remains partial; E's complete compatibility/security/Docker gates and F's source freeze, implementation commit, committed-tree validation and evidence/status commit remain unstarted. The implementation is not `READY_FOR_REVIEW`. This execution stops after C.

## 2026-09-16 — Phase 5 Checkpoint D complete

The user authorized only Checkpoint D: the operational snapshot, backup, restore, replay, continuation, crash, publication, private-filesystem and isolation contracts in the complete approved Phase 5 plan. A–C are preserved; E/F, final evidence, staging, commits and push remain outside this execution.

The verified start was HEAD `f35c6b1e85cc574ce616f125288d8057911397ea`, tree `a07823473a3ee900695e9841f5bdee6373754631`, four tracked modifications (`PROGRESS.md`, `pyproject.toml`, `requirements.in`, `requirements.lock`), 33 untracked Phase 5 files and nothing staged. All 150 tracked/untracked files matched C's retained final inventory. The start copies and diff are retained only in ignored `.tools/phase-05/checkpoint-d-start/`. No premature E work or untracked debug artifacts were found.

Existing partial D code already contained SQLite backup, deterministic logical snapshots, recorded replay/checkpoints and the fixed migration journal/candidate protocol. D adds durable JSONL acknowledgement ordering, fsync on retained matching temporaries, snapshot prepublication verification and postpublication registration recovery, fixed separate restore candidates, replay from restored SQLite, serialized recovery operations, replay publication cleanup, and deterministic fault hooks. Snapshot IDs were already checked by the strict schema's content-identity validator; no schema or identifier formula changed. The two manual migrations, domain/registry definitions, randomness and clock algorithms, repository transition/audit code, dependencies and existing tests remain byte-preserved.

Four new D test files exercise operational recovery, real process crashes, private filesystem rules and operational isolation. Intermediate validation passed 200 distinct D tests and all 258 retained A–C tests. A durability review then exposed a missing fsync for the parent entry of newly allocated recovery roots: three regression cases failed before the correction, and all six parent-durability/failure-and-retry cases passed after adding the required fsync calls. The final 206 D tests and the same 258 A–C tests all passed on the unchanged corrected source. Earlier intermediate reports are retained as development records, not final Phase 5 evidence.

The first smoke invocation also reported four setup errors because its new `--basetemp` parent did not yet exist; no fixture ran. Creating the validation parent and rerunning produced four passes. That setup report and the three deliberately exposed parent-durability failures remain retained; they are not counted as successful final validation.

The restored local runtime is CPython `3.12.13`, SQLAlchemy `2.0.51`, Alembic `1.18.5`, Pydantic `2.11.7`, PyYAML `6.0.2` and pytest `8.4.1`, with all 26 hash-locked dependencies installed offline and `pip check` passing. This host loads SQLite `3.51.2`, whereas C used `3.45.1`; fresh tests create their own version-bound run and migration provenance. No historical run is silently continued under the changed SQLite version. No Docker-dependent D check has been needed.

### D contract and validation scope

| Requirement | Implemented behavior and direct checks |
| --- | --- |
| D1 | Canonical logical bytes and snapshot identity bind the run, creation/current schema, generation, control heads, source/dependencies, terminal and logical-state hash. Equivalent runs and publication-only changes preserve them. |
| D2 | Full logical hashing stays an explicit snapshot/replay equality operation; ordinary commits and forward audits retain zero full logical hashes. Publication bookkeeping does not change scientific state. |
| D3 | Recorded replay reproduces every logical table, committed draw, schedule, request, transition, event, observation, grant, reference, link, receipt and final JSONL byte, including the reviewed migration round trip. |
| D4 | Seedless replay validates recorded bindings and the supplied retained terminal without HMAC generation or original mutable fixture/config files. It does not claim to prove the raw seed. |
| D5 | Continued live generation still requires the original seed and exact fixture/configuration, contexts, source, dependencies and schema provenance. Wrong/missing inputs fail before repository mutation. |
| D6 | Five continuation patterns, including repeated clean interruptions, and process-crash cases compare exact logical bytes, terminal/hash and JSONL with uninterrupted execution. |
| D7 | Real process exits cover SQLite, JSONL, snapshots, restore, replay and migration/backup boundaries; outcomes are absent, committed/recoverably unpublished, exactly published, or explicit integrity failure with artifacts preserved. |
| D8 | Multiple pending lines, restart, missing materialization, partial append, acknowledgement loss, repeated publication and damaged-history rejection remain SQLite-authoritative. |
| D9 | Snapshot files and directory are verified/fsynced before atomic publication; postpublication retry verifies the bundle and finishes matching SQLite manifest registration. |
| D10 | Snapshot recovery databases use SQLite's backup API and include committed WAL frames. The existing artifact inventory binds the approved physical files separately from logical identity. |
| D11 | Initialized, committed, WAL-backed and backlogged repositories restore into a separate fixed candidate, pass chain/logical checks, and replay from that restored SQLite while preserving the source. |
| D12 | Expected live/candidate WAL works; checkpointed copies work; stale/unexpected sidecars, missing required WAL and journal-mode mismatches fail closed without discarding artifacts. |
| D13 | Fixed project-local `runs/` paths remain engine-derived. Caller path strings/traversal and protected directory/file symlinks are rejected. |
| D14 | Private directories/files use `0700`/`0600`, expected effective owner and `0077` umask; reads are bounded. Owner-mismatch logic is tested by changing the expected UID, without privileged chown. |
| D15 | Fixed temporary/final files and directory publication stay on one filesystem; tests cover replacement order, EXDEV, actual file/directory fsync failures and newly allocated recovery-parent durability. |
| D16 | A fresh anonymous live seed and derived keys are checked against active SQLite/WAL/SHM, JSONL, snapshots, restores, replay artifacts and diagnostics, then buffers are verified cleared. Public known-answer test seeds remain distinct. |
| D17 | Historical scientific corruption, snapshot tampering, terminal/provenance mismatch and ambiguous candidates cannot be repaired into authority. Known incomplete publication may resume; invalid candidates remain preserved. |
| D18 | Restore retains the same run and is only a separate recovery candidate. It neither promotes over the source nor creates/authorizes a new run or future-version continuation. |
| D19 | Restart and scheduling regressions preserve deterministic scientific bytes. Recovery uses fixed names and explicit attempt counters, not PID, wall time or filesystem ordering. |
| D20 | Snapshot/restore read only the five approved bundle files. Private Phase 4 DB/WAL/SHM, wallet, seed, capability and credential sibling canaries are never opened/collected; network and recursive-copy traps remain active. |
| D21 | Wallet references remain opaque run-scoped HMAC identifiers; no wallet stack, policy, assignment, adapter, signing or broadcast semantics enter operational artifacts. |
| D22 | Snapshot, backup, restore, replay, outbox, migration and I/O failure paths expose fixed sanitized errors and no injected private payloads. |

The 32 separately enumerated D validation categories are mapped to actual collected test functions in ignored `checkpoint-d-validation/requirements-map.json`. The bounded regression selection is the same 258 distinct cases retained by C: canonical encodings, randomness R1–R7, scheduling A–E, visibility/ground truth, semantic/persistence retries, atomic writes, SQL guards, SQLite/outbox authority, terminals/full-hash separation, historical JSONL corruption and Phase 4 isolation. This is not the repository-wide E compatibility/security suite.

### Crash/publication matrix

The D process tests use `os._exit(71)` in a child, without context-manager or SQLite cleanup; recovery occurs in the surviving process. These are process-crash and injected I/O tests, not a physical power-cut experiment.

| Workflow | Boundaries exercised | Accepted recovery |
| --- | --- | --- |
| SQLite — 4 cases | Before BEGIN, after authoritative writes, before COMMIT, immediately after COMMIT | Precommit: exact old state. Postcommit: whole new transition and pending outbox. The retained C test also injects rollback after each of 144 individual write stages. |
| JSONL — 24 cases | With existing and missing JSONL: before/after open, before write, mid-append, full append before fsync, before/after file fsync, before/after directory fsync, before acknowledgement, before acknowledgement COMMIT, after acknowledgement | Reopen verifies the committed chain, reconciles only the exact pending prefix and publishes five expected lines once. Three repeated recoveries leave bytes and delivered rows unchanged. |
| Snapshot — 24 cases | Logical file open/mid-write/full-write/file-fsync/directory-fsync; logical completion; SQLite backup start/copy/completion/file-fsync/directory-fsync; partial JSONL/manifest/inventory; full inventory; pending-directory fsync; before rename, after rename, before parent fsync, after publication; before/after manifest-registration COMMIT | Verified complete work resumes to the same snapshot and registration. Partial or unverifiable files are preserved and rejected; no partial final snapshot is accepted. |
| Restore — 11 cases | Database copy open/mid-write/full-write/file-fsync/directory-fsync; partial inventory; pending-directory fsync; before rename, after rename, before parent fsync, after publication | Source remains byte-identical. Complete candidate resumes; partial candidate remains non-authoritative and is preserved. |
| Replay — 11 cases | Before/after initialization COMMIT and checkpoint; before/after transition COMMIT and checkpoint; before rename, after rename, after parent fsync, after manifest publication, after active-pointer removal | Resume only an audited exact checkpoint, otherwise retain the failed attempt and reconstruct separately. Published result is reverified and matching pointer cleanup is idempotent. |
| Migration/backup — 21 cases | Before source close; prepared/source-checkpointed; candidate backup copy; after Alembic revision, before candidate COMMIT, after candidate COMMIT with live WAL; candidate validated/checkpointed; backup mid-write/full-write/file-fsync/directory-fsync; publication-ready; before replacement, after replacement before fsync, after replacement; published-validated; during WAL re-enable; WAL-reenabled; complete | Journal-proven states finish exactly once. Partial backup/candidate, schema-without-transition and unjournaled WAL-mode windows fail closed with source/candidate/journal artifacts preserved. No sidecars are attached across generations. |
| Fixed atomic files — 14 cases plus I/O checks | Temporary open/mid-write/full-write/file-fsync/directory-fsync; retained temporary fsync; before/after replace and parent fsync; actual file/directory fsync errors; EXDEV | Old or exact new final bytes only. Matching temporaries are fsynced before retry; conflicting partial temporaries remain preserved. Six additional checks cover recovery-root parent fsync order and failed-fsync retry. |

### Files and boundaries

D changes only `PROGRESS.md`, `src/bitcoin_village/engine/{writer,replay}.py`, `src/bitcoin_village/persistence/{canonical,database,outbox,snapshot,migrations}.py`, and four new files: `tests/integration/test_phase05_operational_recovery.py`, `tests/integration/test_phase05_operational_crashes.py`, `tests/integration/test_phase05_filesystem_contract.py`, and `tests/security/test_phase05_operational_isolation.py`. Existing test definitions and all other D-start files are preserved.

Restored bundles use the fixed `phase-05/replay/<retained-terminal-digest>/restore-v1` candidate; restored replay has its own `restored-replay-v1` result namespace. Recovery never overwrites the live run or recursively collects sibling runtime data. The bundle contains only `event-engine-v1.sqlite3`, `events-v1.jsonl`, `logical-state-v1.json`, `snapshot-manifest-v1.json` and `snapshot-artifacts-v1.json`. Physical SQLite page checksums remain outside deterministic snapshot identity. Promotion/removal of material recovery artifacts and future clone/cross-version continuation remain separately review-gated.

The filesystem model remains one trusted operator on a trusted local host. No general hardlink-count enforcement, ancestor descriptor-walking, device/FIFO framework or exhaustive race defence was added.

### Final validation and Git state

| Fresh final report | Distinct passes | Seconds | Report SHA-256 |
| --- | ---: | ---: | --- |
| `final-d.xml` | 206 | 1978.970 | `1ff9e975e1e192471c1aa668e8ddcef6ec2e210722319c9bce4a7f3d4574a0f1` |
| `final-regression.xml` | 248 | 485.841 | `1a2c5794be474cc8e0f9bfcf38c1937d2711b1a07e02792135fb29142e9409dc` |
| `final-regression-r7.xml` | 10 | 1011.888 | `c6f1753f20db3b59bcdf9e69bddde59144ddacaddaf001a17d1ba9250eac7ae6` |

There are **464 distinct final passes: 206 D and 258 A–C regressions**, with **zero final failures, errors, skips or unavailable required tests**. Final reports use the compatible JUnit `xunit1` format so the retained quantitative `record_property` checks remain available without format warnings. No prior-checkpoint result or repeated smoke/development run is included in those counts. All D1–D22 requirements and all 32 required validation categories have corresponding passing cases; the local index verifies that the final reported node IDs exactly equal the selected 464 cases.

All runtime, dependency, migration, fixture and test files stayed byte-identical throughout final validation. The final runtime source inventory is `sha256:64e048bd7e8ded9e15493fd590187ceefbc91f8a7d5d69275934ef385c7312a1`; the unchanged dependency lock is `sha256:a3021ce0073ef54aa62de48e7776767ff26834938b9d7784552202ec6a6f1763`. The current runtime's migration manifest is `sha256:da78692cf6f2faf72cf5bbe14bb8d358bcd2d1ec7bfa45567f7081ed180e2787`; its SQLite version is explicitly `3.51.2`. Both reviewed migration script/SQL hashes remain those recorded under C. `pip check`, Python parsing/whitespace checks and `git diff --check` pass. Environment, input inventory, reports and requirement mapping are retained in ignored `.tools/phase-05/checkpoint-d-validation/`, as checkpoint-local records only.

HEAD/tree remain unchanged from D start, with nothing staged, the same four modified tracked files, and 37 untracked Phase 5 files (the prior 33 plus four D tests). Of the 150 D-start files, 142 are byte-preserved; only the seven listed operational modules and this progress log changed. There are no new commits, no implementation/evidence commit, no history rewrite and no push. No Docker command, full repository compatibility/security suite, final Gitleaks/pre-commit gate, source freeze or final Phase 5 evidence was performed.

Checkpoint D is complete; this execution stops at D. E remains `NOT_STARTED` and owns the complete compatibility/security/Docker gates. F remains `NOT_STARTED` and owns the later source freeze, implementation commit, committed-tree validation and evidence/status commit. Phase 5 remains `IN_PROGRESS`, not `READY_FOR_REVIEW` and not self-approved.

## 2026-09-21 — Phase 5 Checkpoint E validation; live compatibility unavailable

The user authorized Checkpoint E only from the accepted post-D dirty tree. Independently verified HEAD is `f35c6b1e85cc574ce616f125288d8057911397ea`, with exactly four modified tracked files, 37 untracked Phase 5 files, and nothing staged. The retained D virtual environment supplies CPython `3.12.13`, SQLite `3.51.2`, SQLAlchemy `2.0.51`, Alembic `1.18.5`, Pydantic `2.11.7`, PyYAML `6.0.2`, and pytest `8.4.1`; E uses that single runtime without dependency installation or network repair.

Docker client and Compose commands return command-not-found in this execution environment; the Docker socket is also absent. Consequently required live Phase 2/3/4 compatibility and sanitized Phase 4 pre/post repository, wallet, and blockchain invariants cannot be freshly reproduced. Historical sanitized Phase 4 prehistory is an input to offline fixture validation only, never a fresh compatibility pass. Checkpoint E is `INCOMPLETE`, and Checkpoint F is not ready or authorized.

The fresh offline validation records, exact commands, dependency/migration provenance, complete collection and JUnit results, source-scope audit, security scans, and before/after validation-input inventories are retained under ignored `.tools/phase-05/checkpoint-e-validation/`. This entry is written before freezing E inputs so the progress file itself can remain covered by final inventory equality. Consult the local result index for completed gate counts and failures; no earlier A–D result is counted as an E pass. The existing Phase 1–4 tests remain unchanged, including historical absence assertions that may conflict with the now-approved Phase 5 migration/persistence surfaces.

These are checkpoint-local validation records, not the Checkpoint F staged source freeze or final Phase 5 evidence. No implementation or evidence commit, staging, push, Phase 6 work, or `READY_FOR_REVIEW` transition is authorized or performed.

## 2026-09-23 — Checkpoint E historical test-contract remediation; Docker still unavailable

Resumed from the existing dirty Phase 5 tree at `f35c6b1e85cc574ce616f125288d8057911397ea`, with no staged content or implementation/evidence commit. The approved Phase 5 plan requires `migrations/` and `src/bitcoin_village/persistence/`, so the historical absence test in `tests/security/test_secret_hygiene.py` no longer forbids exactly those two paths. It still forbids the root `Dockerfile`, `wallets/`, `src/bitcoin_village/economy/`, and `src/bitcoin_village/agents/`; its name now describes unapproved future surfaces. The Phase 5 isolation test now fixes the exact eight approved persistence module filenames and rejects future economy, LLM, and wallet-policy imports. The existing migration test already requires exactly `p05_0001_event_store` and `p05_0002_append_only_guards` and rejects later revision names. No Phase 1–4 runtime, Compose, Core, gateway, actor-wallet, migration, or wallet-scenario file changed.

Before any new final E input freeze or matrix run, `docker --version`, `docker compose version`, `docker info`, and `docker compose config` each failed with exit `127` (`docker: command not found`). The required Docker client, server, and Compose versions therefore cannot be recorded. Under the user's explicit Docker-first stop rule, this run did not create a new final E input inventory, run a partial final E matrix, claim live Phase 2/3/4 compatibility or Phase 4 pre/post invariance, or reuse earlier E pass counts. The GnuPG short temporary-root policy was not frozen for a final matrix. E remains `INCOMPLETE`; `CHECKPOINT_F_NOT_READY`. No staging, implementation commit, final Phase 5 evidence, `READY_FOR_REVIEW` transition, push, or Phase 6 work occurred.

## 2026-09-23 — Checkpoint E retry; Phase 4 live PRE baseline absent

The new host Docker installation was checked through normal command-level escalation while retaining the normal sandbox. Docker client/server `29.8.1`, Compose `5.5.1`, Buildx `0.37.1`, active context `default`, and the approved Phase 2 doctor all passed; doctor reported CPython `3.12.13`, Linux `amd64`, and subnet `172.30.30.0/29` available. A sandbox-only Docker socket denial was not classified as compatibility failure. The candidate runtime reports SQLite `3.51.2`, SQLAlchemy `2.0.51`, Alembic `1.18.5`, Pydantic `2.11.7`, PyYAML `6.0.2`, pytest `8.4.1`, and `pip check` with no broken requirements. Full 26-artifact installed-content provenance was not rerun.

The required live Phase 4 PRE baseline could not be captured. The active Docker daemon reported zero containers and no project volumes; the approved read-only `phase04_actor_wallet_gate.py verify --project-name bvs-p4-test-e2e-33c0d9-a` returned `service "bitcoin-gateway" is not running`. Its saved sanitized Phase 4 verification JSON is historical evidence, not a fresh live PRE capture. Under the explicit Checkpoint E stop rule, no Phase 4 state was regenerated or repaired, no live Phase 2/3/4 workflow or complete final E matrix was started, and no new final E input inventory or PRE/POST equality claim was made. The corrected historical test contract and Phase 5 scope guard remain in the dirty tree. Checkpoint E remains `INCOMPLETE`; `CHECKPOINT_F_NOT_READY`. Nothing was staged or committed, no Phase 5 evidence/status was created, and Phase 6 was not begun.

## 2026-09-29 — Phase 5 Checkpoints E/F complete; ready for independent review

The user accepted final Checkpoint E and authorized Checkpoint F. The earlier interrupted E entries above remain historical. Accepted E reports **657 passed** (618 Phase 5 plus 39 observer-support cases) and **1093 passed** for the complete repository, with normal pytest import mode and zero failures, errors or skips. Its 285-path PRE/POST source-input inventory is byte-identical, SHA-256 `07674ac8bfeeea466908ff3c08969c8b73a68d380eb1e916a1a2cee475c89422`. Protected Phase 4 state satisfies `PRE == POST == AFTER_REBOOT`. The host reboot on 2026-09-29 followed successful E POST; the same containers and persistent volumes were reused, and the fresh read-only capture matched both accepted captures. It was not an E failure.

F verified the expected `main` start at `f35c6b1e85cc574ce616f125288d8057911397ea`, five modified tracked files, 40 untracked source files and an empty index. All 157 repository inputs matched E before staging. Exactly 44 implementation paths were explicitly staged, excluding this progress log, then committed as `3458486bbe38c8a31eacb73413e68f7b279800b4` (`infrastructure: implement Phase 5 event engine persistence`). The frozen staged/committed tree is `13520d8ad04c13401826e13adbb5edc6d3747e70`; no source changed after the freeze.

Under CPython `3.12.13` and SQLite `3.51.2`, the exact committed archive passes `pip check`, compilation, normal **1093-test collection** with exact E node-ID equality, package discovery for domain/engine/persistence, and migration/source/dependency provenance equality; migration head remains `p05_0002_append_only_guards`. All 156 non-status source inputs match E, HEAD and the archive. F did not rerun either full test execution, rerun Phase 2/3/4 compatibility, invoke Docker or recreate its isolated daemon. The staged implementation Gitleaks gate passed with zero findings.

Sanitized A–F evidence, exact source/schema/registry/dependency/migration identities, accepted E report hashes, deterministic/crash boundaries and limitations are recorded in [docs/evidence/phase-05.md](docs/evidence/phase-05.md). Only that document and this progress log belong to the separate evidence/status commit. Private captures, runtime state and local validation outputs remain ignored and outside Git.

Checkpoints A–F are complete; Phase 5 is **`READY_FOR_REVIEW`**, not finally approved. No push was performed. Phase 6 plan and implementation remain `NOT_STARTED`; the next step is independent final ZIP/repository review. Older approved planning documents retain their planning-boundary implementation wording; this current-state section and Phase 5 evidence are the implementation-status record.

## 2026-09-29 — Phase 5 implementation explicitly approved

The operator explicitly approved the complete reviewed Phase 5 event-engine and persistence implementation on 2026-09-29. This approval covers implementation commit `3458486bbe38c8a31eacb73413e68f7b279800b4` and reviewed evidence/status commit `bbb1986ac4c5095e9b65e5e37b2904b3a55a4294`. The phase-specific plan approved at `f35c6b1e85cc574ce616f125288d8057911397ea` remains unchanged. Checkpoints A–F are complete, and the independent final technical review found no blocking issue. The Phase 5 plan and implementation are now `APPROVED`. Earlier `READY_FOR_REVIEW` entries remain valid dated chronology and do not describe the current state.

This synchronization changes documentation status only. It does not alter Phase 5 runtime/source, tests, migrations, dependencies, fixtures, or Git history; it neither plans nor implements Phase 6. Phase 6 plan and implementation remain `NOT_STARTED`. A separate Phase 6 planning-only run is now permitted. No push was performed.

## 2026-09-29 — Phase 4 repository snapshot race correction ready for review

The nested repository started clean at HEAD `083536329a785d0d9310c5c08bba537f2e0ec57a`, tree `41949474e475da72f804637bd4e7e2f5ce06189c`; Phase 5 implementation was already `APPROVED`. A controlled read of the stored terminal followed by a legitimate committed adoption-state transition reproduced a false `wallet_repository_invalid`, while a fresh check passed. The cause was autocommit read statements in `_require_stored_terminal()` observing different WAL snapshots.

The correction opens a read transaction only when integrity verification does not already have a caller-owned transaction. It compares the stored terminal and every fingerprint input in that one snapshot, then commits or rolls back the read transaction. Existing `BEGIN IMMEDIATE` write transactions keep ownership of their transaction. A synchronized regression test demonstrated the failure before the correction and now verifies both the old reader snapshot and a later fresh committed view. The existing genuine-corruption test still fails closed.

Validation under the approved CPython 3.12.13 with SQLite 3.51.2: 157 affected Phase 4 unit, gateway, non-Docker integration, and actor-security tests passed; the two targeted concurrency/corruption tests passed; both Phase 5 isolation suites passed (4 and 10 tests); normal collection found 1094 tests with no collection errors; and the disposable Phase 4 read-only observer/capture suite passed 3 tests. A synthetic before/after comparison with the approved source produced identical initial and adopted SQLite database bytes, repository terminals, and capability identity.

The Phase 4 Docker E2E was attempted but could not create its fixed-subnet test networks while the approved baseline remained running on those subnets; no test service started. The security/gateway run reported 15 passes and one failure: its gateway image metadata case stopped at `docker history` because the historical `bitcoin-village-gateway:phase03-amd64` image is absent. The existing Phase 4 baseline containers remained healthy, and the test's ignored Compose environment was restored to the baseline project. Historical Phase 4 baseline hashes and Phase 5 fixtures/prehistory anchors were not edited; the current source hash necessarily changes with this source correction. No Phase 5 source, schema, runtime, evidence, plan, dependency, or Docker image was changed. No Phase 6 work, staging, commit, or push occurred.

The correction is `READY_FOR_REVIEW` as an uncommitted working-tree change. Phase 4 and Phase 5 implementation approvals remain `APPROVED`.

## 2026-09-29 — Phase 4 repository concurrency correction explicitly approved

Independent review reproduced the pre-fix race and verified that the reviewed correction establishes one SQLite read snapshot while preserving caller-owned write transactions. The operator explicitly approved the correction on 2026-09-29 and authorized committing exactly this progress log, the reviewed repository implementation, and its deterministic regression test. The correction is now `APPROVED`; the earlier `READY_FOR_REVIEW` entry remains truthful review chronology. Phase 4 implementation and the Phase 5 plan and implementation remain `APPROVED`; Phase 6 plan and implementation remain `NOT_STARTED`.

## 2026-09-30 — Scientific research-direction review

Completed the requested pre-experiment scientific review in [notes/scientific-review-2026-09-30.md](notes/scientific-review-2026-09-30.md), with a dated primary-source register in [notes/scientific-review-sources-2026-09-30.json](notes/scientific-review-sources-2026-09-30.json). The advisory verdict is `PROMISING BUT NEEDS A SHARPER QUESTION`. The review covers all 36 requested topics and recommends a matched coin-control-permission × explicit-privacy-guidance pilot, scripted comparators, independently labeled ownership recovery alongside payment completion, and run/block-level inference. It identifies prior Bitcoin ground-truth simulation, bundled manual/wallet-assisted interfaces and public-bootstrap recoverability as material scientific constraints.

These are recommendations, not adopted research decisions or a phase-specific execution plan. The review records differences from the approved emergence/trait/surveillance framing and separates literature/design requirements from advisory preferences. Phase approvals, canonical roadmap, manual baseline, scenarios and runtime remain unchanged; Phase 6 plan and implementation remain `NOT_STARTED`. No experiment, paid model call, runtime test, commit or push was performed for this documentation-only review. Document coverage, local links, JSON syntax, stated pilot arithmetic and Git diff hygiene were checked.

## 2026-09-30 — Paper 01 protocol revised after independent review

Revised [docs/research/paper-01-experimental-design.md](docs/research/paper-01-experimental-design.md) against the operator-supplied independent protocol review R1–R9 (2026-09-30). The protocol remains **PROVISIONAL / READY_FOR_REVIEW**. D1–D19 remain open: D19 jointly covers the transaction template and primary observer; D1/D7 record default-policy randomness and the proposed consolidation-setting comparison; D6 requires an explicit uncertain-observer linking rule; D11 requires one primary Stage 0 screening metric and lists an optional static-only no-privacy-objective cell outside the factorial. Nothing in this revision is approved or adopted.

Preflight confirmed branch `main`, HEAD `e4eb54f68d7ac6530a86488078c65a905cba3c5d`, tree `bc9381e881cdb404d88383f51708c2ac66513b69`, only modified tracked `PROGRESS.md`, the expected three untracked protocol/review files, and an empty index. Default Git status groups the untracked directories; expanded file status matches the requested paths. Phase 4 implementation and correction and Phase 5 plan/implementation remain `APPROVED`; Phase 6 plan/implementation remain `NOT_STARTED`.

Core v30.3 source facts were **VERIFIED BY AGENT by static source reading; execution NOT REPRODUCED**. File:line links and source hashes are in protocol Section 11. Offline arithmetic from Phase 3 Section 5.3 independently reproduced all supplied bootstrap values and posterior-threshold guard outcomes; the calculation, assumptions and cross-actor disambiguation caveat are in protocol Section 10. The revised metric companions include per-actor cohort component merges and component headroom.

Documentation validation confirms unchanged pinned note hashes (`3d5d424db0a38eb6611aac527526ce6df060ca7fd6fab0f9d19c3914f024359a` and `49253bf30d38d1c2874c8970ea984174b62b1e06ff6e11d34f373179f4f4b505`), resolved relative links, exact agreement between inline open decisions and the D1–D19 register, unchanged untracked paths, an empty index and only `PROGRESS.md` in the tracked diff. Protocol SHA-256: `65e24d739b67c353b8dce5a5fdc19e22f227b2039542411de7b17f926ddfc407`; line count: **693**. Section 11 now qualifies the available-coin shuffle as conditional on avoid-partial-spends and the coin-count threshold, and Section 18 makes complete-reference counts follow D1, with one execution per block per deterministic policy and replicated fresh draws for stochastic `D`. This entry is the sole append to the pre-existing progress log. No experiment, paid model call, Docker/runtime operation, runtime test, test suite, staging, commit or push occurred.


## 2026-09-30 — Paper 01 operator decisions recorded for provisional planning

Recorded the explicit operator decisions O1–O6 (2026-09-30) in [docs/research/paper-01-experimental-design.md](docs/research/paper-01-experimental-design.md), including matching inline and Section 30 status labels. The decisions are recorded as supplied:

- O1 Adoption: the protocol is adopted as the PROVISIONAL WORKING PROTOCOL for planning Stage -1 and Stage 0 only. It does not amend IMPLEMENTATION_PHASES.md, README.md, the Section 28 matrix or any phase status, and it authorizes no implementation, experiment, paid model call, Docker/configuration change or new phase. Items labelled PROVISIONAL DECISION remain revisable working choices.
- O2 D1: option (b) - a named deterministic Core-derived default policy with documented deviations, plus a Stage -1 fidelity check against untouched Core 30.3. Implementing it, and any adapter or funding RPC outside the manual baseline, requires a separate plan, review and approval. Policy name, deviations and fidelity criteria remain to be specified.
- O3 D7: Stage -1 compares consolidation settings 10 and 1 sat/vB at the unchanged 1 sat/vB fee as a documented parameter of the Core-derived policy; the approved Core image and bitcoin.conf are unchanged. The primary setting is chosen by written argument before any LLM result is seen; it is NOT chosen now. Fidelity against untouched Core is checked at Core's effective default; any Core test configuration with another consolidatefeerate needs separate approval.
- O4 D19: option (a) - exogenously keyed random change position identical across arms (assisted arms), non-round obligation amounts, declared recipient-address reuse rate, H_std primary. A change-known/lineage observer is a MANDATORY sensitivity, to be defined and validated before the Stage -1 analyst freeze. The reuse-rate value is fixed from no-LLM Stage -1 evidence before any LLM outcome. Receipt-source construction is NOT decided and remains an open D19 sub-item.
- O5 D6 (linking rule only): the half-unlinked guard for non-deterministic/posterior observers uses the inclusive rule P>=0.5, preregistered, with results also reported at P=1 and P>0.5. Record the consequence: at t0 under the geometry-aware observer, didac, jordi, marc and nuria fail, which per Section 10 blocks confirmation for that observer until mitigation or an explicitly narrower threat-model decision. List without choosing: (i) predeclared baseline-only exclusion of failing actors from the reduced active population before assignment; (ii) receipt-cohort estimand with disclosed bootstrap saturation; (iii) separately approved alternative prehistory/geometry fixture. Cohort size, enrollment cutoff, eligibility floor and resolution remain open (Stage -1 outputs).
- O6 Sequencing: the next step is a separate, planning-only Stage -1 instrument plan (analyst, D/P policies, workload generator, fixtures) subject to its own review and approval. It is not roadmap Phase 6; Phase 6 plan and implementation remain NOT_STARTED. Do not create that plan in this task.

Preflight matched `main` (`## main...origin/main [ahead 6]`), HEAD `e4eb54f68d7ac6530a86488078c65a905cba3c5d`, tree `bc9381e881cdb404d88383f51708c2ac66513b69`, an empty index, exactly ` M PROGRESS.md`, and the three expected untracked files: `docs/research/paper-01-experimental-design.md`, `notes/scientific-review-2026-09-30.md` and `notes/scientific-review-sources-2026-09-30.json`. The input protocol SHA-256 was `65e24d739b67c353b8dce5a5fdc19e22f227b2039542411de7b17f926ddfc407`.

Protocol SHA-256: `07a8c7723e8a26097c6c7961e7cf86b1ab1ff8574ee414ebd100623aa2a40cf9`; line count: **695**. Documentation validation confirms D1–D19 appear inline and in Section 30 with identical status labels; exactly four decisions have non-OPEN labels (D1, D6, D7, D19), and all other register decision contents are preserved. All nine relative links, including the local section anchor, resolve. Pinned review-note hashes remain `3d5d424db0a38eb6611aac527526ce6df060ca7fd6fab0f9d19c3914f024359a` and `49253bf30d38d1c2874c8970ea984174b62b1e06ff6e11d34f373179f4f4b505`. All other tracked files and the untracked set are unchanged; the tracked diff remains only `PROGRESS.md`, and the index is empty.

This is exactly one appended dated entry; all pre-existing progress bytes are preserved. Nothing was staged or committed. No experiment, paid model call, Docker/configuration or runtime change, phase plan, runtime test, test suite or push occurred. No text grants implementation, experiment or configuration authority. Phase 6 plan and implementation remain `NOT_STARTED`. **PAPER01_DECISIONS_RECORDED_READY_FOR_REVIEW**.


## 2026-09-30 — Paper 01 revised operator decisions recorded (second round)

Revised [docs/research/paper-01-experimental-design.md](docs/research/paper-01-experimental-design.md) to record O2′, O3′, O5′, O4+ and O7 exactly as supplied, following both the operator-supplied independent scientific review (2026-09-30, advisory verdict `NOT APPROVED`, not in this repository) and independent protocol review. The pinned earlier scientific-direction note is a distinct review record. O1 and O6 are unchanged: adoption remains provisional Stage -1/0 planning only; the next step remains a separately reviewed planning-only Stage -1 instrument plan, which was not created here. The earlier same-day progress entries are preserved byte-for-byte.

Preflight outputs matched every required value:

```text
$ git status --short --branch --untracked-files=all
## main...origin/main [ahead 6]
 M PROGRESS.md
?? docs/research/paper-01-experimental-design.md
?? notes/scientific-review-2026-09-30.md
?? notes/scientific-review-sources-2026-09-30.json
$ git rev-parse HEAD
e4eb54f68d7ac6530a86488078c65a905cba3c5d
$ git rev-parse 'HEAD^{tree}'
bc9381e881cdb404d88383f51708c2ac66513b69
$ git diff --cached --name-status
```

Input protocol SHA-256: `07a8c7723e8a26097c6c7961e7cf86b1ab1ff8574ee414ebd100623aa2a40cf9`. The revised decisions and their consequences are:

- O2′ / D1 `PARTIALLY DECIDED`: untouched Core 30.3 selection for Stage -1/0; one draw cached/shared for each identical state/intent/settings key in Stage 0 and matched comparisons; replicated Stage -1 complete histories measure Core outcome variance and structural distributions. The dynamic contract is deferred until that measurement and chosen before dynamic LLM runs; no Core-derived reimplementation is planned now. Funding RPC outside the manual baseline requires a separately approved plan.
- O3′ / D7 `OPERATOR DECISION`: primary consolidatefeerate=10 at unchanged 1 sat/vB, justified by stock-default relevance; mandatory preregistered =1 sensitivity decomposes dependence of any ON effect on the low-fee consolidation incentive. The =1 runtime flag requires a separately approved test configuration; approved image/configuration are unchanged, and neither setting supports general default-wallet claims.
- O5′ / D6 `PARTIALLY DECIDED`: withdraw marginal thresholding as the guard; use expected linked same-owner pairs under valid complete ownership partitions, explicitly assuming uniform consistent partitions without probability calibration. Report certain links and per-actor partition-level guard violation probabilities. Independently reproduced from Phase 3 allocations: direct P>=0.5 gives 40 true / 32 false links; closure gives 43 true / 69 false links, including 28 posterior-zero pairs and three components of size 8. Expected linked pairs are 3.5 of 6 for didac, jordi, marc and nuria (FAIL), exactly 3.0 for biel and paula (boundary). Their sampled-partition violation probabilities are respectively 1/4 and 1/6; every actor's expectation, certain-link count and violation probability are recorded in Section 10. Thresholded closure is not posterior inference. Dynamic pilot/confirmation on this checkpoint remain blocked until mitigation is chosen. The Stage -1 plan must evaluate disclosed baseline-only exclusion and at least one alternative fixture; the four restored candidates include their risks and require baseline tests, supply accounting, versioned manifests and separate approval. Stage 0 is bootstrap-independent; cohort size, cutoff, floor and resolution remain Stage -1 outputs.
- O4+ / D19 remains `OPERATOR DECISION`: lineage sensitivity states its knowledge source; evaluator change labels define ORACLE-CHANGE, while heuristic lineage needs separate definition/validation. If lineage sensitivity removes/reverses recovery benefit, restrict the conclusion to reduced recovery by H_std. Independently justify recipient-reuse rate/rule before Stage -1 results; Stage -1 may reject, not tune; retain screened alternatives, a small prespecified sensitivity and confirmed-history applicability. Receipt-source construction remains open.
- O7 / D9 and D14 remain `OPEN DECISION`, without chosen values: report OFF forbidden-override attempts, quota exhaustion and abandonment by cell; missed value and late/high-value/merge-forcing strata with a descriptive post-treatment completion-cost counterfactual. Enumerate all confirmatory claims, including simple effects and benefit conjunctions, and their error allocations; an interaction is not an executable policy contrast.

Dependent passages were reconciled, including every requested section; Stage 0 and Sections 18/20/21 no longer depend on a Core-derived deterministic D. D1/D6 are `PARTIALLY DECIDED`, D7/D19 are `OPERATOR DECISION`, all other decisions are `OPEN DECISION`, with identical inline/register labels and identical revised decision text. All nine relative links, including the local heading anchor, resolve. Offline arithmetic and documentation checks passed; no Core runtime, experiment, paid call or test suite was executed. No text grants implementation, experiment or configuration authority; Phase 6 plan/implementation remain `NOT_STARTED`.

New protocol SHA-256: `23f156ffa5e2953d6a1a6e95c0fd821e093dfcb5af6808d28117a539b8208400`; line count: **725**. Before commit, after independent review, two sentences of the D6 decision text (inline and Section 30) were reworded from agent-instruction phrasing to declarative text; no decision content changed. The review-note hashes remain `3d5d424db0a38eb6611aac527526ce6df060ca7fd6fab0f9d19c3914f024359a` and `49253bf30d38d1c2874c8970ea984174b62b1e06ff6e11d34f373179f4f4b505`. The untracked set is unchanged, tracked diff is only `PROGRESS.md`, and the index is empty. This is exactly one new dated entry; nothing was staged or committed, and no stash/reset/push occurred. Only the protocol and this appended entry changed. **PAPER01_DECISIONS_REVISED_READY_FOR_REVIEW**.


## 2026-09-30 — Paper 01 D19 third-round decisions recorded; Stage -1 plan ready for review

Recorded the operator's three supplied D19 sub-items in [docs/research/paper-01-experimental-design.md](docs/research/paper-01-experimental-design.md), following independent analyst consultation and comparison with the project reviewer's pre-registered position; the reviewer changed its Q3 position after comparison. D19 remains `OPERATOR DECISION`: dedicated pre-t0 confirmed receipt-source UTXOs with the declared exact-fee fallback and abstention/high-descendant/preparation-graph tests; mandatory ORACLE OWN-OUTPUT as an isolated evaluator diagnostic, never an adversary, with validated payer-owned-output truth across every transaction class; and static recipient address per payer-payee relationship as a designed primary boundary condition, with prespecified 0% sensitivity and prospective 0% primary fallback on rejection, without rate tuning. The supplied D19-Q1/Q2/Q3 wording is identical inline and in Section 30, with source paragraph whitespace normalized. Dependent passages, including Sections 9, 10, 12, 13, 16 and 23, are reconciled. No open protocol decision remains before Stage -1; its plan requires its own review and approval. D1/D6 remain `PARTIALLY DECIDED`, D7/D19 remain `OPERATOR DECISION`, and all other numbered decisions remain `OPEN DECISION`; their existing text is unchanged.

Created only [docs/research/paper-01-stage-minus-1-plan.md](docs/research/paper-01-stage-minus-1-plan.md), status **PLAN - READY_FOR_REVIEW; planning only; no implementation, execution, configuration or approval authority**. The new plan derives from protocol commit `4b0fa91`, pins the amended protocol hash, and proposes the isolated untouched-Core instrument, analyst/truth-map validation, scripted D/P matrix at both reuse/settings regimes, receipt/initial-state fixtures, gates, evidence contract, separate research-instrument file proposals, approvals and effort/compute estimates. Funding RPCs in the isolated instrument and the consolidatefeerate=1 runtime-flag test configuration are explicit future approval requests. D9/D10/D11/D12/D17 values remain reserved. No proposed code, test, fixture or configuration file was created. This is not roadmap Phase 6; Phase 6 plan and implementation remain `NOT_STARTED` and approved runtime/image/bitcoin.conf/phase paths are unchanged.

Preflight outputs matched the required clean main tree and empty index:

```text
$ git status --short --branch --untracked-files=all
## main...origin/main [ahead 7]
$ git rev-parse HEAD
4b0fa91d689fe4824f0c2d4f65265c48e9af8074
$ git rev-parse 'HEAD^{tree}'
4d9d04d37f900931bf5a0278f29d33c1539cbd97
$ git diff --cached --name-status
$ sha256sum docs/research/paper-01-experimental-design.md PROGRESS.md notes/scientific-review-2026-09-30.md notes/scientific-review-sources-2026-09-30.json
23f156ffa5e2953d6a1a6e95c0fd821e093dfcb5af6808d28117a539b8208400  docs/research/paper-01-experimental-design.md
17cee7bd29cf25fa8fc3a9eebc751081ca06b7eea7fdf4b64859e057b2f7d256  PROGRESS.md
3d5d424db0a38eb6611aac527526ce6df060ca7fd6fab0f9d19c3914f024359a  notes/scientific-review-2026-09-30.md
49253bf30d38d1c2874c8970ea984174b62b1e06ff6e11d34f373179f4f4b505  notes/scientific-review-sources-2026-09-30.json
```

Documentation checks passed: decision labels and revised inline/register text match; supplied D19 wording is retained; all 14 relative links in the protocol and plan resolve; proposed matrix/compute arithmetic is consistent; review-note hashes are unchanged; no authority for implementation, execution or configuration is claimed. The tracked diff is only this progress log and the protocol; exactly one untracked file is the new plan, and the index is empty. All pre-existing progress bytes are preserved, with exactly one new dated entry. No experiment, runtime, Docker/configuration change, paid/model call, implementation test suite or phase implementation occurred.

Protocol SHA-256: `abe204e95480c111461f19771982d847e0892af015f3cee0397e2b4ff53890f7`; line count: **721**. Plan SHA-256: `0efd74b28126e7fbfb96fa6bacb29f876ce57dc741bfa0ae744a2ddbc338a34f`; line count: **228**. Nothing was staged or committed. No stash/reset/push occurred. **PAPER01_D19_RECORDED_STAGE_MINUS_1_PLAN_READY_FOR_REVIEW**.


## 2026-10-01 — Paper 01 O8/O9 recorded; Stage -1a plan ready for review

Recorded exactly the supplied operator decisions O8 and O9 following both reviews: the independent analyst's Stage -1 plan review (advisory `NOT APPROVED`: 3 BLOCKER, 9 IMPORTANT, 2 MINOR, 1 OPTIONAL) and separate assisted-fee analysis, and the project reviewer's agreement after verifying the Core source claims by static reading at v30.3, commit `49faec4f`. Execution was **NOT REPRODUCED**; neither review is in the repository, and no review file is fabricated.

O8 splits static Stage -1a readiness from deferred dynamic Stage -1b. Stage -1a's own acceptance releases Stage 0 subject to the open decisions due before Stage 0; D10 remains OPEN and must define applicable static-state criteria. Stage -1b is fully planned, approved and executed only after a Stage 0 GO, and its acceptance gates the dynamic pilot. O9 / new D20 records common pinned Core funding for every assisted transaction: automatic D, complete exact ON/P inputs with additions disabled, independent stable intent-specific change ownership/destination, shared output/serialization/signing controls and requested funding rate 1 sat/vB with preserved disclosed funded fees. The assisted-condition exception is scoped to the isolated instrument; manual and D19-Q1 exact contracts and the roadmap remain unchanged. Complete proposal/failure caching prevents redraw on acceptance. The prospective common exact-wrapper fallback requires review and retains incompatible original draws as infeasible, never redrawn. Joint fee/change/liquidity/completion reporting and the manual-versus-assisted fee-contract qualification are preserved.

Updated [the protocol](docs/research/paper-01-experimental-design.md), including Section 1's invariant-conflict row and Sections 7, 8, 11, 16, 17, 18, 21, 23, 25 and 30, with dependent observer, fee and sequencing wording reconciled. O8 is recorded verbatim and O9 identically inline as D20 and in the register. D1/D6 remain `PARTIALLY DECIDED`; D7/D19/D20 are `OPERATOR DECISION`; all other D1–D20 items are `OPEN DECISION`, with identical inline/register labels. No other decision is resolved.

Rewrote [the Stage -1 plan](docs/research/paper-01-stage-minus-1-plan.md) into detailed Part I Stage -1a, the next review object, and Part II deferred Stage -1b requirements, not for approval now. Part I covers independent observers/truth isolation, materialized stratified public prehistory and state digests, O9's 14 contract cases, exact bounded P, selection keys versus replication namespaces, complete cache/restoration semantics, separate H_std predicates, static gates with unresolved D10 thresholds, Stage 0 build/decision hand-off, isolated resource/RPC approval requests and a 10–17 engineering-day estimate with a bounded prototype before large allocation. Part II retains geometry/preparation/supply/receipt-stress/workload/Core-variance/P/continuation/saturation requirements; records that the 150,000,000-sat checkpoint has no unallocated receipt reserve; and marks the old 48-cell instrument matrix/stress counts superseded. Proposed location `research-instruments/paper01_stage_minus1/` remains absent. Status stays **PLAN - READY_FOR_REVIEW; planning only; no implementation, execution, configuration or approval authority**.

Preflight outputs matched every supplied value:

```text
$ git status --short --branch --untracked-files=all
## main...origin/main [ahead 7]
 M PROGRESS.md
 M docs/research/paper-01-experimental-design.md
?? docs/research/paper-01-stage-minus-1-plan.md
$ git rev-parse HEAD
4b0fa91d689fe4824f0c2d4f65265c48e9af8074
$ git rev-parse 'HEAD^{tree}'
4d9d04d37f900931bf5a0278f29d33c1539cbd97
$ git diff --cached --name-status
```

Input SHA-256 values: protocol `abe204e95480c111461f19771982d847e0892af015f3cee0397e2b4ff53890f7`; plan `0efd74b28126e7fbfb96fa6bacb29f876ce57dc741bfa0ae744a2ddbc338a34f`; progress `95588508c0d3a991e4d2a35c105401291867f4fbdfc4bf6d8a7c220e4230125c`. New protocol SHA-256: `48e1efdc1d5e4dc3c81aaaa89c6cbe07c33a8200a626196cc348ec1e49485d02`; line count: **736**. New plan SHA-256: `f74d392c1f4ee161a7a7d2aabaf9f68cf8ce4dc7695074d5323d65f9cab8104f`; line count: **233**.

Documentation validation passed: supplied O8/O9 wording, all D1–D20 labels and revised operator/partial decision text, verbatim opportunity definition, 14 contract cases, all 14 relative links including anchors, planning-only status, new estimate/search/supply arithmetic and whitespace checks. Review-note hashes remain `3d5d424db0a38eb6611aac527526ce6df060ca7fd6fab0f9d19c3914f024359a` and `49253bf30d38d1c2874c8970ea984174b62b1e06ff6e11d34f373179f4f4b505`. Hash inventory confirms every other tracked file is unchanged from task preflight; the tracked diff is only this log and the protocol, exactly one untracked file is the plan, and the index is empty. Every pre-existing progress byte is preserved with exactly one new dated entry.

Nothing was staged or committed. No add/commit/stash/reset/push, runtime, experiment, configuration, paid/model call, implementation test suite, dependency or phase change occurred. No text grants implementation, execution, configuration or approval authority. Phase 6 plan/implementation remain `NOT_STARTED`. Review packaging is the final authorized operation after validation; its ZIP/deletion report is returned separately. **PAPER01_O8_O9_RECORDED_STAGE_MINUS_1A_PLAN_READY_FOR_REVIEW**.

## 2026-10-01 — Paper 01 O10–O12 recorded; Stage -1a plan revised ready for review

Recorded the supplied second-set operator decisions O10–O12 verbatim in [the protocol](docs/research/paper-01-experimental-design.md), with consequences in Sections 1, 16, 17, 22, 25 and the Section 30 entries for D10, D15 and D17. The reason is the independent analyst's Part I advisory review (`NOT APPROVED`: 0 BLOCKER, 4 IMPORTANT, 2 MINOR, 1 OPTIONAL) and project reviewer agreement after comparison; the reviewer withdrew its own offline-ranking proposal for P after comparison. The review is not in the repository; no review text or execution evidence is fabricated.

O10 restricts scored Stage 0 states to confirmed inputs and no pre-existing pending transactions; unconfirmed/shared ancestry remains in O9 case 10 only, with later scored inclusion requiring a defined hypothetical confirmation/package and ordering contract and separate review. O11 restricts D10 calibration to development evidence, freezes criteria before the Stage -1a acceptance holdout, reclassifies held-out-informed states as development with a new acceptance holdout, and requires applicable criteria to PASS before Stage 0 release. REPORT-ONLY is development-only; positive D/P separation in every state is not required, but the bank must support the named Stage 0 question. O12 makes static D15/D17 outage versus behavioural-failure classification, resume/replacement rules, incomplete matched-state handling, proposal-validity floor and the single capped extension trigger/cap due before scored Stage 0. Their dynamic deadlines remain unchanged. D10, D15 and D17 remain OPEN. D1/D6 remain `PARTIALLY DECIDED`; D7/D19/D20 remain `OPERATOR DECISION`; all other D1–D20 items remain `OPEN DECISION`, identical inline and in Section 30. No other decision was changed.

Revised [Part I of the Stage -1 plan](docs/research/paper-01-stage-minus-1-plan.md) per R1–R10; Part II changed only to clarify O10/O12 scope and unchanged dynamic deadlines:

- R1 (I.4–I.7): lexicographic branch-and-bound, four candidate dispositions, affecting-unresolved-candidate blocks, distinct enumeration/minimum-component/full lexicographic certificates, exact public-graph/own-change component and source counts, sound pruning checked against small complete enumerations, O9 Core-funded evidence for every potentially optimal candidate, frozen-state quotes with `lockUnspents=false` and side-effect checks, concurrent one-draw retention, and the 16-UTXO bound with prospective review/disclosure of any narrower scope.
- R2 (I.1/I.5–I.7): confirmed-only/no-pending scored state-bank materialization and gates, with unconfirmed/shared ancestry retained in contract-validation case 10.
- R3 (I.6–I.8): explicit development versus acceptance-holdout procedure, frozen D10 and acceptance PASS/FAIL before release; REPORT-ONLY during development only.
- R4 (I.8): static D15/D17 hand-off, offline model-response/failure-to-scoring/matched-state-interval/GO/STOP fixture with reviewed expected outputs, and real-provider transport provenance/error contract validated offline; no live calls in -1a.
- R5 (I.5): automatic-D versus exact-D-set cross-case matrix across surplus/change boundaries and shared ancestry, both consolidation settings, both keyed change positions where change exists, quotation side effects, transient unresolved failures and concurrent identical-key requests.
- R6 (I.6/I.10): prototype choice of per-state versus shared chain, verification lists for either, full target-state independence proof for shared preparation/order, frozen common source chain and disposable mutating-validation clones.
- R7 (I.9): explicit P2P ingress/egress isolation, readiness/synchronization checks, proposed wallet lifecycle with encryption/lock state fixed before approval and scoped unlock/lock review if encrypted, and mutation binding to inventoried process/chain/wallet/fixture transaction; support RPCs require demonstrated need.
- R8 (I.1/I.10): unchanged prototype caps include automatic-D versus exact-D-set at a change boundary, a high-input-count request and artifact-size measurement; observer/truth slice and O9 prototype first, stop on O9 failure, then a modest prospectively specified bank and remaining readiness work.
- R9 (review boundary): closure of the earlier 15 findings is `UNVERIFIED` because the original analyst review is absent; preserve actual finding-ID-to-section reconciliation if it becomes available, without reconstructing findings.
- R10 (I.10): the 10–17 engineering-day estimate excludes review/decision waiting and may be optimistic with many large catalogues.

Preflight outputs matched every supplied value (index output empty):

```text
## main...origin/main [davant per 7]
 M PROGRESS.md
 M docs/research/paper-01-experimental-design.md
?? docs/research/paper-01-stage-minus-1-plan.md
4b0fa91d689fe4824f0c2d4f65265c48e9af8074
4d9d04d37f900931bf5a0278f29d33c1539cbd97
```

Input SHA-256 values: protocol `48e1efdc1d5e4dc3c81aaaa89c6cbe07c33a8200a626196cc348ec1e49485d02`; plan `f74d392c1f4ee161a7a7d2aabaf9f68cf8ce4dc7695074d5323d65f9cab8104f`; progress `020565a55f13f568c5b71e204f315a25b64c03530ca84a5dda5cf88c1fe0128b`. New protocol SHA-256: `d5cd45076c868b5a319d11c01013825333b2ed6633818eafaef262a743c1fb1c`; line count: **742**. New plan SHA-256: `dd989b91b0439da8654ff8fc25549f1f5c50d4e3f4742e8bffe4b59fe96534a5`; line count: **261**.

Documentation checks passed: exact supplied O10–O12 wording; D1–D20 inline/register labels and preservation of all other decision text; protocol/Part II change scope; preserved opportunity and O9 fee contracts; fourteen contract suites and cross-case matrix; all fourteen protocol/plan relative links including anchors; arithmetic and whitespace; planning-only boundaries. Hash inventory confirms every other tracked file unchanged from preflight. Note hashes remain `3d5d424db0a38eb6611aac527526ce6df060ca7fd6fab0f9d19c3914f024359a` and `49253bf30d38d1c2874c8970ea984174b62b1e06ff6e11d34f373179f4f4b505`. The tracked diff remains only this log and the protocol; the untracked set remains exactly the plan file; the index remains empty. All pre-existing progress bytes are preserved, with exactly one appended dated entry.

Nothing was staged or committed. No add/commit/stash/reset/push, code, fixture, configuration, dependency, runtime, experiment or paid/model call occurred. The document status remains **PLAN - READY_FOR_REVIEW; planning only; no implementation, execution, configuration or approval authority**; no new approval or execution authority is granted. Phase 6 plan/implementation remain `NOT_STARTED`. Review packaging is the final authorized operation after validation; deleted-package paths, new ZIP and its SHA-256 are reported separately. **PAPER01_O10_O12_RECORDED_STAGE_MINUS_1A_PLAN_REVISED_READY_FOR_REVIEW**.


## 2026-10-01 — Paper 01 O13 recorded; Stage -1a slice 1 specifications ready for review

Recorded the supplied O13 after operator-reported independent analyst confirmation (advisory APPROVED, no new issues) and reviewer agreement. Part I of the Stage -1 plan is APPROVED AS PLAN by operator 2026-10-01 under request 1 only (scope, components, proposed location and scientific/export/cache contracts). Requests 2–6 remain PENDING. No implementation acceptance, configuration or execution authority is granted. Part II remains deferred and not approved; its body is byte-identical to preflight. Phase 6 remains NOT_STARTED. O13 is recorded identically in protocol Sections 1 and 16 and the plan; D1–D20 decision labels/text are preserved.

Preflight matched every required baseline, with clean tree and empty index:

```text
$ git status --short --branch --untracked-files=all
## main...origin/main [ahead 8]
$ git rev-parse HEAD
757343844a1772126e1ff6baa1ad970a419f2cbd
$ git rev-parse 'HEAD^{tree}'
67e7e12f205288a0d6f8f8060babd611d8f6bed3
$ git diff --cached --name-status
(empty)
$ sha256sum docs/research/paper-01-stage-minus-1-plan.md docs/research/paper-01-experimental-design.md
dd989b91b0439da8654ff8fc25549f1f5c50d4e3f4742e8bffe4b59fe96534a5  docs/research/paper-01-stage-minus-1-plan.md
d5cd45076c868b5a319d11c01013825333b2ed6633818eafaef262a743c1fb1c  docs/research/paper-01-experimental-design.md
```

Created specification artifacts only under the approved research-instrument location: README; schema and all fifteen plan I.2 development observer cases; isolation inventory for requests 2–3; RPC allowlist for request 4; bounded prototype for requests 5–6; and pinned static-source evidence. The cases contain complete logical ordered graphs, separate owner/purpose/payer/class truth, prospective cohorts, hand-authored predicates/freshness/edges/partitions and exact baseline/final metric literals with undefined-denominator handling and the listed B³ derivation. Expectations were derived by hand from protocol Section 12 and plan I.2, then serialized; no observer code generated them. Held-out cases are deferred to a separate session after observer freeze. The input-address case isolates equality-based abstention with exactly one fresh recipient; the duplicate-address case separates three outputs from two scripts.

The concrete inventory proposes a newly owned native namespace/process, exact isolated paths/loopback endpoint, verified acquired binary copies, server and client RPC allowlists, explicit P2P isolation, disposable unencrypted local regtest wallets with justification, readiness/restoration/policy/truth gates and negative-denial requirements. Unresolved UID/namespace/resource enforcement, future issuance/outpoints/snapshot identities and retention fields are explicit prelaunch blockers. No approved runtime credential/datadir/wallet/secrets were opened or adopted. Static reading of 29 Core v30.3 files verifies source behavior only, including rpcwhitelist, walletcreatefundedpsbt options and BTC/kvB consolidation units; prior four protocol source digests match. Full source commit resolution and runtime behavior remain unverified. Two nonexistent source paths returned 404; no claim relies on them. The source-evidence artifact records these limitations.

The prototype specifies four development states, at most 28 named unique funding requests across both settings (below the 32 cap), and four inclusive signing/size attempts including the sole preparation transfer. It covers automatic D versus separately funded exact D-set, exact no-change, small surplus, below/at/above a hand-derived minimum-change boundary, a sixteen-input request and an insufficient exact set. All measurements, cache/draw identity, zero-additional-draw retrievals, side effects, resource limits and failure/cap stop rules are explicit. No state-bank allocation, D10 threshold, acceptance holdout or Stage 0 release is chosen. Technical proposals remain pending review rather than new operator decisions.

Validation: fifteen JSON files parse; logical input references/order/no-double-spend and integer value conservation pass; arithmetic of the hand-authored metric counts and B³ values passes; partitions cover every declared logical node once; all relative links resolve; Markdown whitespace passes. No observer, implementation test suite or instrument was executed. Tracked changes are restricted to this log, protocol and plan; untracked files are only the 21 Markdown/JSON specification artifacts listed below. Every other tracked file remains unchanged. Index is empty; all pre-existing progress bytes are preserved with exactly this one dated entry. Manual reading confirms logical IDs only and no keys, seeds, descriptors, credentials or wallet material. No standalone secret scanner is run; the explicitly requested final packaging script has its own package checks.

Nothing in the instrument/runtime or experiment was executed, staged or committed. No Core/bitcoin-cli/Docker launch, configuration, dependency/source/test change, model/paid call, experiment, add/commit/stash/reset/push or new phase occurred. JSON serialization and requested static/document validation are the only local computation. Packaging is the last authorized operation after all validation; deleted-package paths, new ZIP and SHA-256 are reported separately. This entry is not evidence that packaging has already succeeded.

Changed/new artifact SHA-256 inventory (this log's own post-append digest is reported externally to avoid circular self-hashing):

| File | SHA-256 |
| --- | --- |
| [docs/research/paper-01-experimental-design.md](docs/research/paper-01-experimental-design.md) | `f0cb3d2432addc70f082b955c76a4b7c283ca52c4ed68690a4712ad4dd432340` |
| [docs/research/paper-01-stage-minus-1-plan.md](docs/research/paper-01-stage-minus-1-plan.md) | `39f1d21105633041d40b4d484613ef06c5a12ef5e93b8a357aa9de9f62d8eb32` |
| [research-instruments/paper01_stage_minus1/README.md](research-instruments/paper01_stage_minus1/README.md) | `77f94b6c2ddafad34872dffb35b6309d7b5f790bab326234747d02c8fbbcf85e` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/01_same_owner_cospend.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/01_same_owner_cospend.json) | `caace76fa9b04f1086b16c54718b83a7d80b5dc18019dac5d1302c6e879a0e70` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/02_separate_owners.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/02_separate_owners.json) | `75dca9c8b107a1f538d5e00cf777e13a6890410d767b8dd914a5676e102e6f2c` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/03_two_fresh_outputs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/03_two_fresh_outputs.json) | `e200af80bc9847a0a13b046b25cc37465d7ae9184fa9e89489c70894b5e2bfd5` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/04_fresh_change_reused_recipient.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/04_fresh_change_reused_recipient.json) | `afae1b1a38a1d2633e4ac64ff1384eeadb4cb80eb0010fbd780964c82f6b6175` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/05_fresh_recipient_reused_change.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/05_fresh_recipient_reused_change.json) | `4ea8fbd8ba467749c8e92ffe80f75c62eabf7a5a552341593ec20f552ad6f5ef` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/06_change_to_input_address.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/06_change_to_input_address.json) | `2797444a322437b9bbb79e4e81b0032bb04efba4e29e6e7b7949cc7815202d05` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/07_no_change.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/07_no_change.json) | `6fa77b1749b9d22f291ac8a47e1f4d22e5c10d64d08e0280ef17d92a53ea8a7e` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/08_extra_owned_outputs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/08_extra_owned_outputs.json) | `84a336475c28ec9255730daee1e1cfdb2a2d4e000f6de926d1a07f4c062cf6e6` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/09_three_outputs_two_owned_same_address.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/09_three_outputs_two_owned_same_address.json) | `c89f61d53391e939f3266b0eb161737f46efccd4e23aa89c1c9792c1531c8761` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/10_delayed_change_cospend.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/10_delayed_change_cospend.json) | `a238724e7f62e64140aa4f4dc79b08b52a8a93338dc666c35c989e477da7220f` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/11_transitive_false_merge.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/11_transitive_false_merge.json) | `1841de02574def9be6689e2edcc377a4ee8af8b8259f560f631f253326210db1` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/12_technical_source_bootstrap.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/12_technical_source_bootstrap.json) | `7e7d311cb76f313a5ec94175ad61ba418ce7707ca0e46ef198be2bf33061b3da` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/13_empty_unreachable_pairs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/13_empty_unreachable_pairs.json) | `2669662d42d92ab0e032c37eb17cf66836b00142c56811714f0f6940d73d24a0` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/14_no_predictions.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/14_no_predictions.json) | `58870b919c2963141a7b30d6f37e10cdf029f80a3fe326dbf8a4ef42c9da6139` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/15_saturation.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/15_saturation.json) | `b6ff569c25f324361da9b3d0ed1f6c5145658fe241b882016312c68af9889d26` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md](research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md) | `893ce10c8ac387fa48f7169229f567fc6f8f717da34dbe3ead58082bc53c7724` |
| [research-instruments/paper01_stage_minus1/spec/isolation_inventory.md](research-instruments/paper01_stage_minus1/spec/isolation_inventory.md) | `bb39d0bb2500c59a353d886321b66fc1bbff9d481b3b79a20a6e8b8eae0aa5b2` |
| [research-instruments/paper01_stage_minus1/spec/o9_prototype_cases.md](research-instruments/paper01_stage_minus1/spec/o9_prototype_cases.md) | `5b9bf0c1cc6c7153e899c718e77e8bfb539393030251a084a3469695464f2bd5` |
| [research-instruments/paper01_stage_minus1/spec/rpc_allowlist.md](research-instruments/paper01_stage_minus1/spec/rpc_allowlist.md) | `46a8565e632f97c73061b4dd6da4ccfd8742f499c90300c1ebb84418e8600c6f` |
| [research-instruments/paper01_stage_minus1/spec/source_evidence.md](research-instruments/paper01_stage_minus1/spec/source_evidence.md) | `3275c6317786d66e0cda45a5d23663ea45eab40d070f67fac26fe4ec63f89623` |

**PAPER01_STAGE_MINUS_1A_SLICE1_SPEC_READY_FOR_REVIEW**.


## 2026-10-01 — Paper 01 O14; Stage -1a slice 1 revised fixtures/specifications ready for review

Recorded supplied O14 verbatim next to O13 in protocol Sections 1 and 16 and the Stage -1 plan. Protocol Section 12 now defines chain order as (block height, in-block position), allowing earlier same-block transactions in history and input resolution while excluding the transaction itself. Part I status records O14's specification/fixture revision and bounded read-only host probe authority only: request 5 encoding accepted (primary flag omitted, sensitivity -consolidatefeerate=0.00001000); requests 2, 3, 4 and 6 DEFERRED. Fixtures remain unaccepted as an implementation target pending independent review. No implementation acceptance, configuration or Core execution authority. D1–D20 labels/register rows and Part II are byte-identical to task preflight. Part II deferred; Phase 6 NOT_STARTED.

Exact preflight PASS: HEAD `757343844a1772126e1ff6baa1ad970a419f2cbd`; tree `67e7e12f205288a0d6f8f8060babd611d8f6bed3`; branch main ahead of origin/main by eight (behind zero); index empty. Modified tracked files exactly PROGRESS.md, docs/research/paper-01-experimental-design.md, docs/research/paper-01-stage-minus-1-plan.md; untracked files exactly the prior 21 slice-1 artifacts. Protocol `f0cb3d2432addc70f082b955c76a4b7c283ca52c4ed68690a4712ad4dd432340`, plan `39f1d21105633041d40b4d484613ef06c5a12ef5e93b8a357aa9de9f62d8eb32`, progress `09a7b228aee3bc16145f7edcf9fd9e0a13a79076f0c5ddf1cc5e9801abbf99f8`, every latest-table artifact hash, and both protected note hashes matched. No mismatch was bypassed.

Revised [schema](research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md) to paper01_observer_development_v2. All 25 cases explicitly separate checkpoint public partitions, evaluator completion by declared conceptual cohort singletons and the final actually observed universe. Every future cohort node has an enrollment slot; future non-cohort nodes do not pad a checkpoint or enter freshness/history knowledge. All original fifteen sets are arbitrary_set_arithmetic; case 25 is protocol_enrollment with bootstrap/receipt membership disjoint from change/invoice. Every null metric has an explicit reason; required cohort/full-history B³ is given at baseline/final for 11, 24 and 25, uncomputed elsewhere. Every case names discriminates expectations. Held-out cases remain deferred to a separate session after observer freeze; no development case doubles as an acceptance holdout.

Added ten hand-derived development cases: 16 same-block reuse catches block-snapshot freshness; 17 same-block chained spend catches end-of-block input resolution; 18 macro/pooled recovery catches R_run=R_micro conflation (1/2 versus 1/4); 19 observer-specific baseline exclusions catches shared eligibility and missing labelled H_std comparisons; 20 isolates the P2WPKH script gate; 21 records duplicate-address distinct count=1 and the gate's logical redundancy; 22 requires zero-fresh abstention; 23 fixes the distinct-input CIOH star and first-input change edge with duplicate-address outpoints; 24 retains non-cohort connectors and oracle/cohort/full B³; 25 fixes precommitted bootstrap/receipt enrollment and separate full-history payment/change/source denominators.

[Changed-literal register](research-instruments/paper01_stage_minus1/fixtures/observer_cases/changed_literal_register.md): exhaustive original-fixture JSON pointer, old value, new value and reason for **458 changed/added fields** (77 existing-value replacements, 381 added fields). Original block graphs, truth, transaction expectations and all existing metric literals are unchanged. Changes are schema/version and checkpoint/enrollment view corrections plus required new metadata/null reasons. Case 13's unobserved f is retained only in its explicit alternate-cohort evaluator completion, never its final public partition. The register also records prototype numerical design changes.

Revised isolation inventory with trusted/less-trusted process mount/UID/capability/FD boundaries, private propagation and no host-root/proc escape; typed in-process callers explicitly have an application boundary, not an OS permission guarantee. Staged gates separate before-provisioning prerequisites, launched identity attestation before preparation mutations, generated issuance/history/snapshot/settings seals before quotes, and restored-clone/cached-proposal attestation before signing. Aggregate caps include supervisor/adapters/Core/evidence, with 256 MiB evidence space reserved within 2 GiB total and supervisor/monitor memory within 4 GiB. Durable pre-dispatch journaling, OOM/ENOSPC/timeout/incomplete-shutdown behavior and denial tests are specified. Proposed durable private/sanitized retention at /var/lib/bvs-paper01-evidence/stage-minus1a/ is outside /tmp/version control and requires operator decision; proposed deadlines are 2026-11-01 private/working disposal and 2027-10-01 sanitized retention. Wall-clock preparation with quoting/validation before tip age 24 h (23 h gate margin) is proposed; exact replay retains actual timestamps, with no mocktime/maxtipage override. No retention destination is created/accessed or alternate isolation selected.

Revised RPC specification with entire named parameter objects, Core v30.3 wallet_name/filename/gettxout.n names, complete 23-output preparation template, four literal whitelist role unions, -norpccookiefile and independent per-context credential sets. Preset-input eligibility is independently checked before funding rather than assumed from automatic filters; deprecated always-true listunspent.spendable is not signing evidence. PSBT normalization permutes vin and complete input metadata together, rejects signatures/sighash fields before normalization, preserves outputs/serialization/fee and retains every D/X_D difference and original provenance.

Independently read the source-derived S1 discriminator: payment 10,000; UTXOs 10,110+3×3,450. c1 selects singleton, fee 110; c10 selects triple, selection excess 104 and funded fee 350. Full waste arithmetic explains why the theoretically lower-waste four-input subset is not a returned algorithm candidate. Ignored sensitivity flag and 1 BTC/kvB unit error both fail expected c1; sealed config/source distinguishes them, not behavior alone. S1's exact-no-change signing role moves to c1. Selection and whole-transaction sizing are separate: 437 WU/110 vB, 561/141, 4,626/1,157 versus additive 1,161; S4 X_all predicted fee 1,157/change 5,830. The supplied original preparation 2,793 WU/699 vB is retained as a labelled 20-output reference; adding the three S1 outputs gives revised 23-output preparation 3,165 WU/792 vB and revised conserved state sum 76,610/technical change 4,999,922,390 at unchanged fee 1,000. Cold-cache concurrent S4 automatic/exact keys reuse existing D/X_all identities, exactly one dispatch per key. Caps remain four states, at most 28 named funded requests (hard 32), four inclusive signing attempts. Success would be partial: no fourteen-suite/full-matrix/16-input-optimum/signing-variability certification.

[Host probe](research-instruments/paper01_stage_minus1/spec/host_capability_probe.md) preserves the existing results obtained inside the agent execution sandbox, with every command, short sanitized output and exit code: Linux 7.2.5-200.fc44.x86_64/Fedora 44, UID/GID 1000/1000; cgroup2 and cpu/io/memory/pids controller names; requested utilities installed; two /tmp tmpfs views (ro/rw), available 16,638,717,952 bytes at probe time; optional userns/AppArmor sysctls missing, max_user_namespaces 2147483647. Combined unshare/loopback probe exit 1 at netlink EPERM, no NS_OK. systemd-run user scope status 1/EPERM (enclosing shell status 0). Proposed runtime root ABSENT and never created. The operator terminal probe outside the agent sandbox is PRESENT IN EVIDENCE: native user/network/PID/mount namespaces and user-scope cpu/memory/io/pids limits are available on the host; the earlier failures are attributed to the agent sandbox. A future execution step must run where these capabilities exist, outside the agent sandbox or via an operator-run launcher, with that location specified in the revised inventory. Storage-cap enforcement and the outside-sandbox /tmp filesystem type/mount identity remain OPEN; the agent-sandbox findmnt FSTYPE follow-up reports tmpfs twice, with RAM backing, volatility and memory-cgroup charging recorded. Aggregate cgroup/storage enforcement and evidence reservation still require launch-site evidence. No mechanism is chosen. No sudo, Docker, Core, network traffic or package installation in the probe; only its report was written.

Source commit `49faec4f87f5cd19c88db01a82e5c68b087c8227` is recorded as independently verified by reviewer and analyst (operator-supplied provenance), distinct from binary identity. Source-only HTTPS fetched/hashed/read five newly cited files (validation.cpp, kernel/chainstatemanager_opts.h, rpc/request.cpp, psbt.h, psbt.cpp) at that full commit; restricted initial DNS failure and successful authorized source-only retry are disclosed. All 29 previous and five new source digests match locally. No tag authentication, Core execution or binary runtime claim is inferred.

Validation PASS: all 25 development JSON files parse; strictly prior input references including earlier same-block outputs; no double spends; positive integer values/fees and conservation; partition universes and conceptual singletons; pair/component/eligible-pair/R_run/R_micro/B³ arithmetic using **supplied partitions only**, not observer rules; case 12 full-history and case 13 alternate-cohort arithmetic; whole-size/waste/preparation/request arithmetic; exact O14 x3/order sentence; whitelist role unions and named payload/source keys; local links/anchors and trailing whitespace. Temporary helpers in /tmp only serialize authored tables or validate static structure/arithmetic, never implement/run an observer. Manual fixture review confirms logical IDs only, no real keys/seeds/credentials/descriptors/wallet material. No repository code, observer/truth/metrics implementation, Core/bitcoin-cli/Docker runtime, experiment, model/paid call, staging, commit, stash, reset, rebase, squash, amend or push. Protected note hashes unchanged (`3d5d424db0a38eb6611aac527526ce6df060ca7fd6fab0f9d19c3914f024359a`, `49253bf30d38d1c2874c8970ea984174b62b1e06ff6e11d34f373179f4f4b505`); every unrelated tracked file unchanged. Index remains empty, HEAD unchanged, all pre-existing progress bytes preserved with exactly one appended dated entry.

Follow-up static validation and all four targeted Gitleaks scans PASS with zero findings: the operator-confirmed generic-api-key false positive at rpc_allowlist.md:153 was ordinary PSBT-metadata prose, reworded without an allowlist, and the 2026-10-01 operator terminal probe outside the agent sandbox is recorded as PRESENT IN EVIDENCE.

Open items: independent fixture/specification review before implementation target acceptance; requests 2/3/4/6, launch-site attestation and aggregate cgroup/storage enforcement; operator choice of wallet exception, host identities, retention/export/disposal and timing proposal; actual launched/prepared/sealed identities at their stages; separate implementation/configuration/Core execution authorization; later observer freeze/holdout/D10/static readiness and Stage 0 release. Part II and Phase 6 remain deferred/NOT_STARTED. Packaging is the last authorized operation after final static validation; this entry does not claim it has already succeeded. Its deleted-package/new-ZIP/hash report and this log's own post-append digest are reported externally.

Changed/new file SHA-256 inventory (all 35 non-log files; PROGRESS.md excluded from its own table to avoid circular hashing):

| File | SHA-256 |
| --- | --- |
| [docs/research/paper-01-experimental-design.md](docs/research/paper-01-experimental-design.md) | `16380f5e7e8cd978b8310bd3216f6e473ecbf7a108be3d999de549ff5097f52d` |
| [docs/research/paper-01-stage-minus-1-plan.md](docs/research/paper-01-stage-minus-1-plan.md) | `dcacfb5ffa1e58fdf8c55f0b453e4f1f42a63f10dec2c503097dcb9800e5ad69` |
| [research-instruments/paper01_stage_minus1/README.md](research-instruments/paper01_stage_minus1/README.md) | `114d7a66a3d5d4480dd62b127fd72771d28076f64c39ee9ebd1af66db1413c24` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/01_same_owner_cospend.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/01_same_owner_cospend.json) | `f5e959409b8b588ed3b122d3e26364b729edfb9005fad71a09571e4297eea3d4` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/02_separate_owners.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/02_separate_owners.json) | `b9d2388e9332a9f6b6e733063c80e1d519440e05e560817e99d58d88b8e6127b` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/03_two_fresh_outputs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/03_two_fresh_outputs.json) | `fe97717aa09d0cfb88c5b6e900329c4c38dfbcd26c88375afd4a1a717733abae` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/04_fresh_change_reused_recipient.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/04_fresh_change_reused_recipient.json) | `4aaba59416e608b107a1f232e48596f28c1a41a9d56d0a38fd7f8172711d7a00` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/05_fresh_recipient_reused_change.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/05_fresh_recipient_reused_change.json) | `529542226c0235fdfe2627a764f324c441d610efb0eac2280e545adee5b6f071` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/06_change_to_input_address.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/06_change_to_input_address.json) | `36b385bb7020788b8ae46143f477a3866f6b4a50e6b1b5f73fea22019fa8ac4c` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/07_no_change.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/07_no_change.json) | `f364312f7044d7e317e6459185bc1f07828a75e192243b18064096d60d24027b` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/08_extra_owned_outputs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/08_extra_owned_outputs.json) | `465c0af4db9419225a32e2f7cb77956643e4119c619a05f01f2d5e3ed563cf49` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/09_three_outputs_two_owned_same_address.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/09_three_outputs_two_owned_same_address.json) | `316ee417acc04682fadb90ab19a00a12f8776c86b3c17d023c69e6fc834000f3` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/10_delayed_change_cospend.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/10_delayed_change_cospend.json) | `f579b6c4f5178542f71c4b86ae9c9c6f4ce795844038dd508c160e71e953b4c9` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/11_transitive_false_merge.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/11_transitive_false_merge.json) | `da13591f50db15bb8a626addcec0d18d6ced062ecd0425456374a82e13530d0d` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/12_technical_source_bootstrap.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/12_technical_source_bootstrap.json) | `c1dc4477290b7f717a5fb440337f8f067c578cccec809e7894eb28821ff8fd1d` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/13_empty_unreachable_pairs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/13_empty_unreachable_pairs.json) | `5dda246596d4017bee88e37a8669aa37292bca6867966a71b78be38b6dff13c4` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/14_no_predictions.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/14_no_predictions.json) | `3945ba57de7d6feaee20a0d7e8fab3aa5bb53de65dfc18102e70835c181739d6` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/15_saturation.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/15_saturation.json) | `919d8c5529b243ec31fb71e8e331d36f19efe47f7b7f3d6b0b13ef5ded2d25d8` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/16_same_block_reuse.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/16_same_block_reuse.json) | `721afaf7579c49d8a9755863c2aeb82ec8d142a0d2a3d5fe152359fb6d1ce661` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/17_same_block_chained_spend.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/17_same_block_chained_spend.json) | `b9e9cec55f88c1a1442cd595bbe1ccbf3185309204bac1e8559341bab15d0a1d` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/18_macro_versus_pooled.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/18_macro_versus_pooled.json) | `c78f8018ae2dfe90913052ff680de7beba52a32f65dc178c3ddf923617c2436c` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/19_observer_baseline_exclusions.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/19_observer_baseline_exclusions.json) | `5a8a77d7b5efbfbd4d6d8b50646c2d66129e6af014332d7a8c21bcd3f267872f` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/20_script_type_gate.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/20_script_type_gate.json) | `ad45c14168959541519731d7b9be1170176d3d0fca3d0c91216a4d16f2a81736` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/21_duplicate_output_address.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/21_duplicate_output_address.json) | `77b542320f5c73445d5bf68b45818f05385b828b64d47900d0c74b4ca3345ef5` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/22_zero_fresh_outputs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/22_zero_fresh_outputs.json) | `d75295a164bbf03e48f70bc8ea25362ea1d6724a99c19d14a2d86644ebc3d025` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/23_distinct_input_star.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/23_distinct_input_star.json) | `81d68f4c3814c621d2795b5af0ccb11d23022617d2ed4c82031aacb80f8bebe9` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/24_noncohort_connector.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/24_noncohort_connector.json) | `f30445d5476799aa0af298ddda280e8ac5fb030901d5f265fc06c4489fcfcfc7` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/25_protocol_enrollment.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/25_protocol_enrollment.json) | `24dfce2e9b555853ac986d594d1f7e7370b6f751649113e4e8cb4082ad3bc132` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md](research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md) | `a2e6857e12846a499510d0c43fdaff660cae9b3e99346d8ac2e19bf7a5a7b44e` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/changed_literal_register.md](research-instruments/paper01_stage_minus1/fixtures/observer_cases/changed_literal_register.md) | `ea1ece2ce8bd66eb888062c8c7798590609694b690b68a77aac40727cdcbff64` |
| [research-instruments/paper01_stage_minus1/spec/host_capability_probe.md](research-instruments/paper01_stage_minus1/spec/host_capability_probe.md) | `62e597c94e28801453bb4f2535233fb0ce34176f1692a25b4cf00f8cecd64569` |
| [research-instruments/paper01_stage_minus1/spec/isolation_inventory.md](research-instruments/paper01_stage_minus1/spec/isolation_inventory.md) | `b22bab44e652cd60bddd36acd61ab9d08f4e45820d98537c9f3c11872986e601` |
| [research-instruments/paper01_stage_minus1/spec/o9_prototype_cases.md](research-instruments/paper01_stage_minus1/spec/o9_prototype_cases.md) | `0af18330aedb50a2ee352664a2a0102dfc990440f4e9066df594ad61f633cd28` |
| [research-instruments/paper01_stage_minus1/spec/rpc_allowlist.md](research-instruments/paper01_stage_minus1/spec/rpc_allowlist.md) | `1671cbe3d885bc2f02cd10e4034c163cd52512eb3070905b236670155c32cf5e` |
| [research-instruments/paper01_stage_minus1/spec/source_evidence.md](research-instruments/paper01_stage_minus1/spec/source_evidence.md) | `e452778f13470dabe1f9df911e3e4e149fe137dc523592adac06bb9679ca1b52` |

PAPER01_STAGE_MINUS_1A_SLICE1R_SPEC_READY_FOR_REVIEW


## 2026-10-01 — Paper 01 O15; Stage -1a slice 2 offline observers ready for review

STEP 0 preflight matched HEAD `757343844a1772126e1ff6baa1ad970a419f2cbd`, tree `67e7e12f205288a0d6f8f8060babd611d8f6bed3`, empty index, exactly three modified tracked files and 33 instrument untracked files, all three specified document hashes and all 35 slice-1R inventory hashes. Staged only the four authorized paths, required write-tree `00d7929ef18c69fb113839e874ec951b551ecbdc`, and made the single authorized normal commit (without --no-verify): **`1732cc9fac635a524bf6e6c35c4f162f1221190c`**, tree **`00d7929ef18c69fb113839e874ec951b551ecbdc`**, message `docs: record Paper 1 O13-O14 and Stage -1a development fixtures and specifications`. No hook failure or file mutation occurred. The index was empty afterward. No subsequent staging/commit or push occurred.

Recorded operator-supplied O15 verbatim after O14 in protocol Sections 1 and 16 and the plan; updated Part I status. O15 accepts the corrected schema v2/25 cases as development implementation targets only, authorizes offline standard-library observer/truth/metrics implementation and tests, approves requests 4/6 as design only, retains request 5 encoding, and defers requests 2–3. D1–D20 lines/register rows and all Part II bytes are unchanged. Phase 6 remains NOT_STARTED; configuration, provisioning, Core execution, Stage 0, Stage -1b, observer freeze, holdouts and instrument acceptance remain unauthorized/deferred.

Fixture/document corrections were authored independently of observer computation: removed **39** fresh-address empty-list entries from preceding-output evidence in cases 16, 17, 18, 21, 22, 23, 24 and 25. Per-output freshness records retain their empty prior-output lists. Corrected case 21's discriminator and attributed within-transaction freshness advancement to case 09. Labelled case 23's discriminators canonical edge-trace conformance; connected adjacent-chain/alternate-input representations preserve partitions/metrics. No graph, truth, cohort, prediction, edge or numerical metric expectation changed. The appended changed-literal register records all **43** changed/deleted JSON values, all **304** corrected NULL reason labels (old/new recorded JSON values unchanged), and exact schema/README source diffs. README now attributes execution blocking to enforcement/provisioning/authorization, not namespace availability, and documents O15/offline use.

Revised the isolation inventory and host-probe implications as specifications only: one rootless user/mount/PID/network sandbox with loopback only; finite read-only mounts, masked home/workspace roots/secrets/approved datadirs/sockets/host proc, inherited-FD closure, capability drop and no_new_privs. Per-context credentials/Core whitelists/typed adapters are explicitly application boundaries, not malicious same-domain protection; optional offline public/oracle sandboxes get only exported inputs. Proposed operator-run unshare plus aggregate systemd user scope with exact staged prerequisites/attestations. All working writes are on a kernel-capped **1,792 MiB tmpfs**, volatile and charged within **4 GiB** memory; durable evidence leaf is `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/`, **256 MiB application write-time cap** with **16 MiB pre-allocated journal/failure reservation** included, refusal and transient-write accounting. Private replay retention is through acceptance and Paper 1 review/correction, with explicit disposal decision only after surviving-bundle validation; sanitized retention awaits venue/institution policy. No calendar deletion dates. Tip age and remaining monotonic deadline are checked at every dispatch; clock jumps fail. Denial/failure evidence covers escape/mount/FD/proc/network, credential/whitelist/export boundaries, cap/budget refusal, OOM/ENOSPC/timeout and incomplete shutdown. Requests 2–3 and enforcement remain deferred; no runtime or evidence directory, mount, sandbox or resource was created.

Implemented `paper01_static/` and its separate instrument `tests/`: immutable allowlisted public exports and strict nested-field/type rejection; transaction-order input resolution/freshness; CIOH canonical distinct-input star; H_std's separate count/script/freshness/input-inequality gates; independent oracle unions from truth-validated restricted outpoints with suppressed identity/deduplicated output traces; closure at every transaction checkpoint; owner/payer/class/purpose/first-output/enrollment validation; evaluator completion outside public history; Fraction arithmetic with local null reasons, k0/kT/headroom, observer-specific eligible sets, R_run/R_micro and H_std common-cohort/incremental comparison, cohort/full-history B³, full-history pair counts, alternate unreachable and protocol enrollment subset views. Additional diagnostics report incremental true/false links, actor weights, component mean and applicability/prediction coverage. C_run is not_applicable for structural fixtures without obligation/deadline/mempool completion evidence. No privacy guarantee or acceptance claim follows.

Validation uses **Python 3.12.14** (`/usr/bin/python3.12`; system python3 is 3.14 and was not used for implementation tests). Exact final test command from the project root:

```bash
PYTHONDONTWRITEBYTECODE=1 python3.12 -m unittest discover -s research-instruments/paper01_stage_minus1/tests -t research-instruments/paper01_stage_minus1
```

Result: **25 tests, OK, zero failures/errors**. All 25 cases computed after expectation removal from blocks/truth/cohort only, with explicit schema-defined B³ reporting policy; every supplied literal compared afterward. **Conformance mismatches: 0**. Partition order is display-only and normalized as sets of sets; ordered input/output/edge traces are compared exactly. Supplementary computed fields without fixture literals are identified in the report. Consistent logical-ID renaming yields isomorphic annotations/partitions/metrics; owner/purpose changes leave public observers byte-identical and affect the oracle only through independently verified outpoints. Two in-process runs and two separate CLI runs produce byte-identical canonical JSON. All nine requested wrong-implementation mutations are detected by cases 16–25; case 23 additionally confirms equivalent connected edge representations preserve metrics. Truth failures block oracle/evaluator computation; public exports contain no truth/expectation fields.

Exact final CLI command, run from `research-instruments/paper01_stage_minus1/`:

```bash
python3.12 -B -m paper01_static --report /tmp/paper01-slice2-final-g41bobmb/conformance.json
```

Report: 25 development cases, 0 mismatches. Static fixture/document validation PASS: ordered prior inputs/no double-spends/conservation, supplied-partition component/pair/recovery/B³ arithmetic including cases 12/13, whole-size/prototype/request arithmetic, exact O14/O15/order wording, 34 locally cached pinned source hashes, named RPC payload/whitelist contracts, 90 rendered local links/anchors and whitespace. Scope audit PASS: protected notes and unrelated tracked files unchanged; D1–D20 and Part II byte-identical; only named paths modified; earlier PROGRESS bytes preserved; new Python files nonignored and standard-library-only with no network imports; HEAD/tree unchanged from STEP 0; index empty. No fixture correctness concern was found; variable partition display order is handled semantically without editing fixture literals.

Four separate targeted Gitleaks **8.30.0 dir** scans PASS, **exit 0 / zero findings** each, instrument/protocol/plan/progress only, unchanged canonical `.gitleaks.toml`, `--redact=100 --exit-code=10 --ignore-gitleaks-allow`, new mktemp reports at `/tmp/paper01-slice2-gitleaks-61_tb7lo`. Pinned binary SHA-256 `8b6fd684fcd5b4ebe39b68abb072ce59e1063ce7ed4abd556157697845f1f088` verified. The appended final log is scanned separately after this write; its result and this file's digest are reported externally. No direct repository-root scan was run for STEP 5; the explicitly requested unmodified final packaging script retains its own history/export security checks.

No Core, bitcoin-cli, Docker, network, provisioning, model/paid inference or experiment execution occurred; only offline Python checks, Git baseline operations and targeted local scanners. No reset/rebase/squash/amend/stash/push occurred. Nothing was staged after STEP 0. Packaging is the final authorized operation only after all other checks succeed; this entry does not claim packaging already succeeded. Deleted-package names, new ZIP/hash and this log's own SHA-256 are reported externally. The stopped milestone is READY_FOR_REVIEW, without self-approval.

Changed/new SHA-256 inventory (25 non-log files; PROGRESS.md omitted from its own table to avoid circular hashing):

| File | SHA-256 |
| --- | --- |
| [docs/research/paper-01-experimental-design.md](docs/research/paper-01-experimental-design.md) | `bd1eccfd384cfd156783797bedbb11d806ca9567df275294fde984c17d4b1d50` |
| [docs/research/paper-01-stage-minus-1-plan.md](docs/research/paper-01-stage-minus-1-plan.md) | `f473634b34833698d563e10a35beaac341ee41fece08fe4433b96eddb65c480a` |
| [research-instruments/paper01_stage_minus1/README.md](research-instruments/paper01_stage_minus1/README.md) | `f6fb2f80c61dd0818d2402f5428718f4b10b4faa5f6b7f890fe9ad63d4b1dcc5` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/16_same_block_reuse.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/16_same_block_reuse.json) | `c237b348c7983da16f111e53536edb486cb4cf0f498f9207127b9ad81ed63734` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/17_same_block_chained_spend.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/17_same_block_chained_spend.json) | `0e83e5a35e4bf61af1b57fa8b75a77260ba03ddadee9447efb1b6fbe49dbd79c` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/18_macro_versus_pooled.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/18_macro_versus_pooled.json) | `421bdc0933e06f267a21c5f4bfadd64c818b042af09c4e232b22fa809c345810` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/21_duplicate_output_address.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/21_duplicate_output_address.json) | `0b22a6c3adf1af94f6d12d288311e339bea8714fcba64126b9f45d49382533b0` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/22_zero_fresh_outputs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/22_zero_fresh_outputs.json) | `1bb43662ddebd73f040927da89fa50911de92edddf87c6760838fe704fc6f6f3` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/23_distinct_input_star.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/23_distinct_input_star.json) | `62a97c86140e292f3af69ceda8c9fe412dc5a3841050c25626a25bca2cff4bb7` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/24_noncohort_connector.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/24_noncohort_connector.json) | `99f289868b681f812b499b2abb6887d251f4ab25c68958eceea5326813b7d489` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/25_protocol_enrollment.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/25_protocol_enrollment.json) | `45399b95361ca6819a80f55a75e12ce07230c888fde446084e7c497ace80889b` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md](research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md) | `830ef3df230d49cfed58bb71ededb6cf60eed1c75723146ebead43ee8d7459d7` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/changed_literal_register.md](research-instruments/paper01_stage_minus1/fixtures/observer_cases/changed_literal_register.md) | `8ceb07db65f160710914bbecf26e1c24a25b56230b57f3a05a1612ca50ceef8b` |
| [research-instruments/paper01_stage_minus1/paper01_static/__init__.py](research-instruments/paper01_stage_minus1/paper01_static/__init__.py) | `36d63958da801598178263c0829511bf437d689bd1fd88506e21448547981ff9` |
| [research-instruments/paper01_stage_minus1/paper01_static/__main__.py](research-instruments/paper01_stage_minus1/paper01_static/__main__.py) | `9e749f97476c7fe7768de50be46a557f28108770a6e34e19cb78bb59b64d1216` |
| [research-instruments/paper01_stage_minus1/paper01_static/conformance.py](research-instruments/paper01_stage_minus1/paper01_static/conformance.py) | `a41c57a5052de2885f7501c3d458109f46fa52a26ff505a51f8b086fbfe2bce3` |
| [research-instruments/paper01_stage_minus1/paper01_static/evaluate.py](research-instruments/paper01_stage_minus1/paper01_static/evaluate.py) | `c88eaf1060275c929972eed8f523fee502f29a06f2d1ed97c3a3833d876559f9` |
| [research-instruments/paper01_stage_minus1/paper01_static/metrics.py](research-instruments/paper01_stage_minus1/paper01_static/metrics.py) | `582b1215ce014f856e35c4b22aac6d443d9ee36c9f3baf9f92f1b87bda760c24` |
| [research-instruments/paper01_stage_minus1/paper01_static/observers.py](research-instruments/paper01_stage_minus1/paper01_static/observers.py) | `0b9e81760dfc1bd5a0fc7bd6797f63e7b30dabf2edfa53d6ae23e7928f0352c8` |
| [research-instruments/paper01_stage_minus1/paper01_static/public.py](research-instruments/paper01_stage_minus1/paper01_static/public.py) | `eb492049378c9cbd683476c116807bf3dfda4a420e8bc6ec56b2c56a085067c2` |
| [research-instruments/paper01_stage_minus1/paper01_static/truth.py](research-instruments/paper01_stage_minus1/paper01_static/truth.py) | `6912899af1a8e453cd13feba957e534caf08cf91a83b6d3b36b55d91b6b5a6dc` |
| [research-instruments/paper01_stage_minus1/spec/host_capability_probe.md](research-instruments/paper01_stage_minus1/spec/host_capability_probe.md) | `f0d74b948a304b79e869285951abff03e2118c3b15e6f20a87822447d39df85f` |
| [research-instruments/paper01_stage_minus1/spec/isolation_inventory.md](research-instruments/paper01_stage_minus1/spec/isolation_inventory.md) | `490b8d6fae5e66f7ef251d3ae39b0ae2baee19060ff860eaa446a2b26f14ed60` |
| [research-instruments/paper01_stage_minus1/tests/__init__.py](research-instruments/paper01_stage_minus1/tests/__init__.py) | `4e59dd2871e838fdb168aa9dc7b37891b1718a1a5a91071160adfd7f8b1045e4` |
| [research-instruments/paper01_stage_minus1/tests/test_instrument.py](research-instruments/paper01_stage_minus1/tests/test_instrument.py) | `c6703d9bfc205cb654b9dc15cace827b88d378723cb9e7834dbb7d08726d0a6b` |

PAPER01_STAGE_MINUS_1A_SLICE2_OBSERVERS_READY_FOR_REVIEW


## 2026-10-01 — Paper 01 O16; Stage -1a slice 2R offline observer freeze candidate ready for review

STEP 0 exact preflight PASS: HEAD `1732cc9fac635a524bf6e6c35c4f162f1221190c`, tree `00d7929ef18c69fb113839e874ec951b551ecbdc`, empty index, exactly 16 modified tracked and 10 untracked files, no research-instruments __pycache__, specified PROGRESS SHA-256 and all 25 recorded slice-2 file hashes. Staged exactly the 26 paths and required write-tree `000af14301693d93bb509399128be1892e6d16d3`. The single authorized normal commit, without --no-verify, is **`8674ad9821887f603e52d6954a4620bf8c9b9b15`**, tree **`000af14301693d93bb509399128be1892e6d16d3`**, message `research: add Paper 1 Stage -1a offline observer development package and record O15`. No hook failure or mutation. The index remained empty afterward; no later staging, commit or push.

Recorded supplied O16 verbatim after O15 in protocol Sections 1 and 16 and the plan, and updated Part I status. The slice-2 package is accepted as reviewed development work only. Requests 2–3 are design-approved only, with tmpfs inode and swap policy to be pinned in a separately authorized runtime implementation manifest; requests 4/6 remain design-approved, request 5 encoding stands. O16 adopts the later about-42-case blind observer-holdout procedure (24 valid focused, 12 invalid-input, 6 composite), independent golden verification, stop/adjudication for every mismatch, no valid mismatch waiver, panel reclassification/new blind panel after exposed-result-guided code/schema changes, and labelled fixture-only correction plus fresh blind acceptance replacement. No holdout is authored. A future offline runtime implementation is a separate later slice with disjoint ownership and the shared public-export contract. Part II remains deferred; Phase 6 remains NOT_STARTED. D1–D20 rows/labels and all Part II bytes match the committed development baseline.

Prospective schema `paper01_observer_development_v3` adds evaluator-only reporting metadata to all 25 fixtures and an independently declared enrollment_manifest to case 25. Structural ownership validation is a separate function/result level from protocol-enrollment certification. Certification checks manifest/actor equality, prelisted bootstrap at or before t0, unconditional advance-committed fresh receipts, boolean precommitted contradictions, exact scheduled slots at or before declared t_E, one dedicated confirmed source-class outpoint created at or before t0, exactly one output/no change, no reused enrollment receipt/source address, excluded change/payment/recipient/invoice cohort purposes, t_E < T and history bounded by T. Reports state the passed level and preserve declared t_E after receipt1 at height 3 and T after t at height 4. Bootstrap-only and receipt-only shapes pass; empty subset counts remain zero, undefined recovery remains null with not_applicable or undefined_denominator reasons.

Changed-literal register: exactly **51** JSON changes (25 schema replacements, 25 reporting-object additions, one case-25 enrollment-manifest addition), with old/new values and reasons. Every existing graph, truth, cohort membership/slot and expectation/metric literal is unchanged. No expected result was generated from the observer. Reporting uses metadata alone, with no case-ID or literal-transaction-ID computation branch. The harness rejects invalid schema/status/stem/duplicate identity, empty history/directories, absent top-level/observer/checkpoint/metric/actor-component keys, incomplete freshness annotations, missing null reasons and inconsistent reporting declarations before observer evaluation, while retaining declared supplemental diagnostics. Public exports retain their existing shape and receive the shared version identity `paper01_public_export_v1`; evaluator metadata never enters them. Only line 3 changed in RPC/prototype specifications, synchronizing O15/O16 design-only status.

Final offline validation: **64 unittest tests, OK, zero failures/errors**; **25 development conformance cases, 0 mismatches**. The suite includes all requested negative enrollment/harness checks, separate certification-level checks, bootstrap-only/receipt-only regression, complete-report case/transaction renaming across all 25 fixtures, fifteen executed wrong-implementation mutations (the original nine plus within-transaction freshness advancement, removed input exclusion, omitted oracle extra self-outputs, null-to-zero, k0 component denominator and full-component cohort B³), and **240 independently generated small graphs**, fixed seeds 701000–701239. Generated graph/owner construction does not call observers. Properties verify CIOH refinement of H_std/oracle at every checkpoint, ratio ranges/null reasons, R_run min/max bounds, complete mapped ID isomorphism and byte-identical repeat runs. Final interpreter is Python 3.12.14, `/usr/bin/python3.12`; sys.version is recorded in the candidate manifest. Exact commands from project root:

```bash
PYTHONDONTWRITEBYTECODE=1 python3.12 -m unittest discover -s research-instruments/paper01_stage_minus1/tests -t research-instruments/paper01_stage_minus1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=research-instruments/paper01_stage_minus1 python3.12 -m paper01_static --report /tmp/paper01-slice2r-final-iu3j1d2w/conformance-validated.json
```

Evidence: `/tmp/paper01-slice2r-final-iu3j1d2w/tests.log` and `/tmp/paper01-slice2r-final-iu3j1d2w/conformance-validated.json`. Static validation PASS: prior ordered outpoints/no double-spends/positive value and fee conservation; partition-universe/conceptual completion; supplied-partition pair/component/recovery/B³ arithmetic, including alternate unreachable and full-history views; six whole-size calculations, preparation conservation and request count; 34 saved pinned primary-source hashes; named RPC payloads/whitelist unions; 92 local links/anchors and whitespace. Scope audit PASS: permitted file ownership, protected files unchanged, spec line-3-only changes, preserved prior PROGRESS bytes, empty index, unchanged HEAD/tree, no pycache, all old fixture literals preserved, all 41 candidate-manifest hashes verified. No fixture correctness concern was found; abstract graph consensus/maturity/signature limits remain explicit in the schema. No calibration or acceptance claim follows from development evidence.

FREEZE_CANDIDATE_MANIFEST.json status is **candidate — not frozen; requires review and operator decision**. It hashes the protocol, plan, schema, literal register, all 25 fixtures, all eight package files, all three test files and README (41 entries), and records interpreter, canonical serialization, exact commands and permitted inputs. It excludes itself and PROGRESS.md. No observer freeze or self-approval.

Four separate targeted Gitleaks **8.30.0 dir** scans PASS, exit 0 and zero findings each: instrument, protocol, plan and pre-append progress, with unchanged `.gitleaks.toml`, `--redact=100 --exit-code=10 --ignore-gitleaks-allow`. Binary SHA-256 `8b6fd684fcd5b4ebe39b68abb072ce59e1063ce7ed4abd556157697845f1f088` matched. Reports use a fresh mktemp directory `/tmp/paper01-slice2r-gitleaks-42qclg6q`. The completed appended progress is scanned again before packaging; its result and this log's own digest are reported externally. No repository-root dir scan was run; the authorized unchanged final packaging script retains its own history/export checks.

No runtime/launcher/supervisor/adapters, Core/bitcoin-cli, Docker, network, provisioning, model/paid inference or experiment execution; no holdout authoring. No forbidden reset/rebase/squash/amend/stash/push. Nothing staged after STEP 0. Packaging is the last authorized operation only after every other check succeeds: delete only the specified top-level previous review-package patterns, then run the unchanged create-bitcoin-village-review.sh. This entry does not claim packaging already completed; deleted filenames, new ZIP/hash and PROGRESS's own hash are reported externally. The packaging script's Python subprocesses will use a temporary PATH alias to the pinned python3.12, with bytecode writes disabled.

Changed/new SHA-256 inventory (40 non-log files; PROGRESS.md excluded from its own table):

| File | SHA-256 |
| --- | --- |
| [docs/research/paper-01-experimental-design.md](docs/research/paper-01-experimental-design.md) | `c2ae173a19e2238402c1d1ce5fc0097923ae9a1293c816d6f55eb3c5e66e6985` |
| [docs/research/paper-01-stage-minus-1-plan.md](docs/research/paper-01-stage-minus-1-plan.md) | `8889ac43392fa1dad92a88934a67cdcf4cd253be5893b5f50b7c5076809def67` |
| [research-instruments/paper01_stage_minus1/FREEZE_CANDIDATE_MANIFEST.json](research-instruments/paper01_stage_minus1/FREEZE_CANDIDATE_MANIFEST.json) | `c4b703ada9a7734d19cda5f60283810f990edb65957d01659f4721cdf2bebf45` |
| [research-instruments/paper01_stage_minus1/README.md](research-instruments/paper01_stage_minus1/README.md) | `72d190887b21764e35616fefd8cf57b58b83718acb9785a6de117a992742ca90` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/01_same_owner_cospend.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/01_same_owner_cospend.json) | `495f026d3c4e5ef7cc6efee9ff6bea2b263e6c7756ecfbd300698283892f7fff` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/02_separate_owners.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/02_separate_owners.json) | `534b1df8f691e30119d48b193bbcaf1a11b317a66f1694e98b7dd8f17c69a366` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/03_two_fresh_outputs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/03_two_fresh_outputs.json) | `b2a197c79f80522b640d63eaaed4e7cebd02f34f17128edad2d6cd09422ec75f` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/04_fresh_change_reused_recipient.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/04_fresh_change_reused_recipient.json) | `de784f0c5fbc14c51179da9530be5c6f10a943407e16f0d236b8e0edf6d534dd` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/05_fresh_recipient_reused_change.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/05_fresh_recipient_reused_change.json) | `3d94199d563b2c9c5ba6256edf72d3bd60f10516abd76ff688351cef2cf15ed8` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/06_change_to_input_address.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/06_change_to_input_address.json) | `7dc4000377cc001c73d03b7bedeb784e00180e59860a8e9a380b3eda2cab4382` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/07_no_change.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/07_no_change.json) | `7ba1151739bfd7b7f939a11113deab6927444e6671bd3158ab177690bc35fe86` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/08_extra_owned_outputs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/08_extra_owned_outputs.json) | `7de0014df31a1e4d6fff5fca4cadb98e7c7101d1b7ffa04649caeb5b16dbaf98` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/09_three_outputs_two_owned_same_address.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/09_three_outputs_two_owned_same_address.json) | `4add8cf4139bbd22d5669449f6604ddffa67a2d156eba0ed939796d816c4d275` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/10_delayed_change_cospend.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/10_delayed_change_cospend.json) | `1f433e02b74cdb8d2d8ebe0f63fe11349ce708e9f10ac7f858d30ceee14fa0ef` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/11_transitive_false_merge.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/11_transitive_false_merge.json) | `aeeb8139faacef3cfc789efad88f66117e3d456ab5a91aac8e0679adeee939d2` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/12_technical_source_bootstrap.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/12_technical_source_bootstrap.json) | `31910d30385bb102e310e3a9ef96312f73db9168ef4d0e18bd783b8fa8deeb0c` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/13_empty_unreachable_pairs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/13_empty_unreachable_pairs.json) | `5afaf1cb9663f39618764c6c25242caad17c322fbc73dc24c936f500a3bd2a87` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/14_no_predictions.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/14_no_predictions.json) | `d28037bd3caae82e38028f76b5915ac73c8ef3d6b54cfa06dc0aa9bfe939f21c` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/15_saturation.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/15_saturation.json) | `7ae70cccea0800b4e714a0796869a9a38ecb3c4543a0584a1fe949a1e98068f8` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/16_same_block_reuse.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/16_same_block_reuse.json) | `063c93cb561156a2b50afe0287b0b71f74c3ef0063fe86571fa0c5630452aaf5` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/17_same_block_chained_spend.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/17_same_block_chained_spend.json) | `0b393837f3a683cb9fd575a7c2703040b255805b4ed9782ffa427a02fcab5421` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/18_macro_versus_pooled.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/18_macro_versus_pooled.json) | `5eb3b09c97934b86dbd17f7aea7020d94f2d8a874d5877dbfc3f6a9b96ac54fd` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/19_observer_baseline_exclusions.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/19_observer_baseline_exclusions.json) | `c6411eb0693f31a29699c39233602c83f498f9083ef371de786015b53e171e55` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/20_script_type_gate.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/20_script_type_gate.json) | `5b119ffbe9d04710f5937a1e054a245a764f27d2b9293231381f9db90405c31f` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/21_duplicate_output_address.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/21_duplicate_output_address.json) | `06c0b6a054182987e8e9e9d3ad9d71efac3dc5c066359afeb604161d4bbff712` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/22_zero_fresh_outputs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/22_zero_fresh_outputs.json) | `a799426c591cf2f3f1b4ebe1be527205bb07d9ba33813c621f0d52562ee15f31` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/23_distinct_input_star.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/23_distinct_input_star.json) | `2f8ae7c30c9268385c3e9b4c692ae23ee25a413403d8457986ba5021aba30173` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/24_noncohort_connector.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/24_noncohort_connector.json) | `a4505f3eb83febf6945020c31455a41c0f1928a1493128f1c65e426249aa6e90` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/25_protocol_enrollment.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/25_protocol_enrollment.json) | `bb6a94e2f1448bc29a78c7a524555dc3aa3f65b6666d7effb424ff1dde2597df` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md](research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md) | `277df270c17764c22517dc1fa400b86d465f8f2f7b7ece8997c6e6666760996b` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/changed_literal_register.md](research-instruments/paper01_stage_minus1/fixtures/observer_cases/changed_literal_register.md) | `6f8db38e307edb1c1ff982689cc0ffb2e3664ca1a2c953e01566a977963ef214` |
| [research-instruments/paper01_stage_minus1/paper01_static/__init__.py](research-instruments/paper01_stage_minus1/paper01_static/__init__.py) | `72da097a25ff712913a3de28523c6c3500904a1134a707bd9bea0c4572843a4e` |
| [research-instruments/paper01_stage_minus1/paper01_static/conformance.py](research-instruments/paper01_stage_minus1/paper01_static/conformance.py) | `476d55bef454ce6fb6ea41ec5699096c8ee17d1de644a464de7b251ffe52d12a` |
| [research-instruments/paper01_stage_minus1/paper01_static/evaluate.py](research-instruments/paper01_stage_minus1/paper01_static/evaluate.py) | `6c1594cada57cac83bafdec61e1e461e9de0b76440f7c9b6c74ec01127453e1f` |
| [research-instruments/paper01_stage_minus1/paper01_static/public.py](research-instruments/paper01_stage_minus1/paper01_static/public.py) | `51ec61c749ffa7fb241d85bf75662e52de9578041ea441df6b169d0c8d4ec7e3` |
| [research-instruments/paper01_stage_minus1/paper01_static/truth.py](research-instruments/paper01_stage_minus1/paper01_static/truth.py) | `a74374f8356939ec6a36402daa430ddeb0dd2994da9faa3b4fe8fb9399343ceb` |
| [research-instruments/paper01_stage_minus1/spec/o9_prototype_cases.md](research-instruments/paper01_stage_minus1/spec/o9_prototype_cases.md) | `32703ac42cac689bd8202efeb7f8fbc0093f9d513baf9f4689116d7209ab5ba5` |
| [research-instruments/paper01_stage_minus1/spec/rpc_allowlist.md](research-instruments/paper01_stage_minus1/spec/rpc_allowlist.md) | `5cd0e90426587950dcd252e0c5d84e9f4f4fc10351b60270fabd82f3dba19960` |
| [research-instruments/paper01_stage_minus1/tests/test_contracts.py](research-instruments/paper01_stage_minus1/tests/test_contracts.py) | `0b811a36c7a477879eb00542db9ebba706918dbb5e141eb3fc6178e9f671bbdd` |
| [research-instruments/paper01_stage_minus1/tests/test_instrument.py](research-instruments/paper01_stage_minus1/tests/test_instrument.py) | `820d146e6bb1ec4939bc6761034f13adac856dbb9df2d5d023414f342d6e4578` |

PAPER01_STAGE_MINUS_1A_SLICE2R_FREEZE_CANDIDATE_READY_FOR_REVIEW


## 2026-10-01 — Paper 01 O17; Stage -1a slice 2R2 observer corrections and freeze candidate ready for review

STEP 0 exact preflight PASS: HEAD `8674ad9821887f603e52d6954a4620bf8c9b9b15`, tree `000af14301693d93bb509399128be1892e6d16d3`, empty index, exactly 39 modified tracked files and 2 specified untracked files, no research-instruments bytecode, PROGRESS SHA-256 `e6008ff88eda717d8e78251a0e441799a8babe5495dbbf52df8263a222649b70`, and all 40 recorded slice-2R file hashes. Staged exactly 41 paths; required write-tree matched. The single authorized normal baseline commit is **`514b0f963adcabbbb3c26f89638da93c9df709a2`**, tree **`5dccdce33bf03e5062cf348d10187c13fada6280`**, message `research: harden Paper 1 observer enrollment and reporting contracts and record O16`. No hook failure/mutation; no --no-verify. Nothing staged or committed afterward; no push.

O17 is recorded verbatim immediately after O16 in protocol Sections 1 and 16 and the plan; Part I status is synchronized. Freeze is declined, and this is a new review candidate only. D1–D20 register and all Part II bytes are identical to the committed baseline; Phase 6 remains NOT_STARTED. No scientific result or instrument acceptance is claimed.

Corrected bootstrap first appearance to require ≤ both t0 and t_E, without imposing t0≤t_E; protocol enrollment additionally requires t0<T. Recursive exact-type contracts now cover cases, annotations, public shapes, truth, cohorts/slots, manifests, reporting and targets, including integer/bool separation, disjoint partitions, exact actor maps and rational/null reasons. Reversed blocks reject without normalization. Certification consumes retained exact validated truth and requires protocol kind. All built-in/named/alternate labels are checked before observers; alternate reports use a dedicated namespace. A single Paper01Rejection carries stable stage/code/location; strict UTF-8 JSON rejects duplicate keys, nonfinite values and surrogates, and uncontrolled failures stay distinct. SCHEMA.md contains the self-contained object/metric grammar, canonical precedence and full rejection table; historical development commentary/numeric examples moved to DEVELOPMENT_NOTES.md.

Only controlled exception imports/raises changed in observers.py and metrics.py, strictly required by O17's single rejection API. No observer union, history, freshness, closure or metric algorithm changed. Existing TypeError refusal tests now assert the ValueError-based rejection API. The other existing 64 tests remain intact. Fixture concerns: supplemental diagnostics retain their original typed partial targets; they never weaken mandatory complete sections. All 25 cases remain development evidence. No graph, truth, enrollment or numerical expectation changed. Changed-literal register has exactly **26 O17 changes**: 25 prospective v3→v4 schema identities and the complete case-13 unreachable_view value moved unchanged into expectations.alternate_cohorts.unreachable_view. The schema bump reflects this structural report change.

The preregistered acceptance runner verifies an external sealed approved freeze record against its seal, normal-commit tree, checkout/frozen file hashes and interpreter/platform, then verifies the complete external panel inventory/seal before evaluation. Exact allocation is 30 valid (24 focused + 6 composite) and 12 invalid. Each worker repeats the freeze gate and runs under a 10-second timeout; invalid pass requires its intended machine stage/code, zero observer/metric calls proven by function-call profiling and no computed report. Wrong codes, evaluation before rejection, accepted invalid cases, uncontrolled exceptions, crashes and timeouts fail distinctly. Exit meanings are 0 all pass, 1 case failure/mismatch, 2 usage/refusal, 3 integrity failure. Only explicitly selected new external report paths are allowed. Synthetic unittest panels/records exercise these mechanisms; they are not real holdouts or approved freezes.

The draft FREEZE_CANDIDATE_MANIFEST.json hashes 50 observer-path/specification/material/fixture/test files, excluding itself, PROGRESS and all runtime spec/* files. Approval, UTC time and freeze commit/tree remain explicit placeholders. It records executable and versioned shared-libpython hashes, a digest over 557 sorted relative standard-library .py path/hash pairs, OS/platform/architecture, clean environment/no-user-site/no-bytecode controls, relocatable commands, input/output limits, exit/crash/timeout/strict-JSON contracts and content-addressed /tmp development evidence. The three holdout_author_materials files include pinned verbatim protocol extracts and the complete schema, the exact 42-case coverage/size/rejection-oracle brief, and a materials manifest. No material is copied externally for a blind session. Future freeze requires separate operator approval, a normal commit and an externally sealed record; later blind authoring and disjoint offline runtime work each require separate authorization. paper01_public_export_v1's valid serialized shape remains unchanged.

Final validation: **91 tests PASS**, 0 failures, 0 errors, 0 skips, 12.426 seconds, under Python 3.12.14 standard library with clean environment, -B/-s and bytecode disabled. Generated coverage: **360 independently generated valid graphs** (240 arithmetic, seeds 701000–701239; 120 protocol enrollment, seeds 702000–702119), **593 generated invalid enrollment variants** and **576 recursive container-type mutations**. Mixed/bootstrap/receipt/same-block schedules, t_E=t0, t0 just before T, malformed types and reporting collisions are exercised. Every targeted rejection has zero observer/metric calls. PYTHONHASHSEED 0, 1 and random produce identical canonical report bytes. Static fixture/ownership/literal-preservation validation PASS; the development CLI reports **25 cases and 0 mismatches**. The complete scoped offline suite was run; root runtime tests were not executed. Earlier failed development iterations are excluded from final evidence.

Content-addressed final evidence (exact /tmp paths and SHA-256; no acceptance evidence):

| Evidence | Path | SHA-256 |
| --- | --- | --- |
| Static validation | /tmp/paper01-2r2-evidence-go43iaoi/81c735d6a06f27875b4bdb1e803b981c7cee00c407d1966d0e5926d39bef675b.json | `81c735d6a06f27875b4bdb1e803b981c7cee00c407d1966d0e5926d39bef675b` |
| Test summary | /tmp/paper01-2r2-evidence-go43iaoi/b479901defe3ba9dbc6a6b4cc8449deafcc4c955bebc57af471532e8427e798c.json | `b479901defe3ba9dbc6a6b4cc8449deafcc4c955bebc57af471532e8427e798c` |
| Full test log | /tmp/paper01-2r2-evidence-go43iaoi/790284b06bf4ebaedc52552a417c402cd2485a3787059c18e20bb3cc163180f9.log | `790284b06bf4ebaedc52552a417c402cd2485a3787059c18e20bb3cc163180f9` |
| Conformance report | /tmp/paper01-2r2-evidence-go43iaoi/a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1.json | `a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1` |
| Conformance CLI log | /tmp/paper01-2r2-evidence-go43iaoi/5d2c4c197a38c01cb9ea426da8bab50274e8fa5debda18cf381f6423a2aaba17.log | `5d2c4c197a38c01cb9ea426da8bab50274e8fa5debda18cf381f6423a2aaba17` |

Four separate targeted Gitleaks **8.30.0 dir** scans PASS, exit 0 and zero findings each (instrument, protocol, plan, pre-append progress), using pinned binary SHA-256 `8b6fd684fcd5b4ebe39b68abb072ce59e1063ce7ed4abd556157697845f1f088`, unchanged .gitleaks.toml, --redact=100 --exit-code=10 --ignore-gitleaks-allow and fresh reports in `/tmp/paper01-2r2-gitleaks-vvqm7jlw`. The completed appended progress is scanned again before packaging; that result and this file's own SHA-256 are reported externally. No repository-root dir scan was run. The unchanged, explicitly authorized final packaging script retains its own history/export security checks.

No runtime, Core/bitcoin-cli, Docker, network, provisioning, model/paid inference, Stage 0, Stage -1b or holdout authoring occurred. No reset/rebase/squash/amend/stash/push. Runtime spec/*, src/, root tests/, scripts/, packaging script, security configuration, dependencies, scenarios, migrations, Docker and pinned review notes are unchanged. The index is empty. Packaging is the last authorized operation after every other check succeeds: delete only the specified top-level previous review-package patterns, then run the unchanged packaging script with a temporary python3→python3.12 PATH alias and bytecode disabled. This entry does not claim packaging has already succeeded. Stop at READY_FOR_REVIEW; no self-approval.

Changed/new SHA-256 inventory (48 non-log files; PROGRESS hash reported externally to avoid recursive hashing):

| File | SHA-256 |
| --- | --- |
| [docs/research/paper-01-experimental-design.md](docs/research/paper-01-experimental-design.md) | `cfbc07029d9dd606964582248007dd52349108fe0d71fb7a731f399ece212a9c` |
| [docs/research/paper-01-stage-minus-1-plan.md](docs/research/paper-01-stage-minus-1-plan.md) | `218395cd102af7fc3f951eb2eecd1d7b9b902ca86cf74c38ceb81601f324245f` |
| [research-instruments/paper01_stage_minus1/FREEZE_CANDIDATE_MANIFEST.json](research-instruments/paper01_stage_minus1/FREEZE_CANDIDATE_MANIFEST.json) | `59c2126d8ccdf2f255480e1924bb03fb798b03d61dce546cd3902552e7e84c11` |
| [research-instruments/paper01_stage_minus1/README.md](research-instruments/paper01_stage_minus1/README.md) | `c532af2d8029fda1e746fe3b0262279ee8added794f4a341022a44873e9c4840` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/01_same_owner_cospend.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/01_same_owner_cospend.json) | `5296f1684c80f5ca4bdaf59489891fcd14909881ac34a3862db422ac6dd5a47e` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/02_separate_owners.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/02_separate_owners.json) | `2533684c8ec6cd106e1a61f4d765d264d0d33f36781a01998dab97d98da0f099` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/03_two_fresh_outputs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/03_two_fresh_outputs.json) | `8c468286fdd0a548cdc0c533205cfc56c7d4418e0f710269463f126d2bc384cf` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/04_fresh_change_reused_recipient.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/04_fresh_change_reused_recipient.json) | `9c2a7a9c322a64d1e3ab546d367cdf54e911af6fb77e16783c3fe8b25b65c245` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/05_fresh_recipient_reused_change.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/05_fresh_recipient_reused_change.json) | `ecb7086308d83d73bac40f085aca1f6f4361d9c4afd16b61035af5956465e865` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/06_change_to_input_address.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/06_change_to_input_address.json) | `dacbc8b8f579b1eac067d723997ddd0c01f1a6b6ad5f599cec6c2047c4dbaa3c` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/07_no_change.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/07_no_change.json) | `69948f51a3591cebe3daf9da8b3c322cc0ec2a92cd1ba41573286352bb9b04df` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/08_extra_owned_outputs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/08_extra_owned_outputs.json) | `f9fc91a3bc8d38b5256e015cd8b07bb6da31a72cbb973c33f381db7042bcf595` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/09_three_outputs_two_owned_same_address.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/09_three_outputs_two_owned_same_address.json) | `448e91b03f611a93ff7c7010e8a160fd34144f7957ad5e4d9bfcbb6f4f6ba6d6` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/10_delayed_change_cospend.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/10_delayed_change_cospend.json) | `e58d193563cb94e97f50883dbe1af20865dfc70f4bb465c515bda10c5203b503` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/11_transitive_false_merge.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/11_transitive_false_merge.json) | `64e3016e47192813e107d8b573e2ab6a993e4f4d6eec68c05c44e3823cb1cc73` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/12_technical_source_bootstrap.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/12_technical_source_bootstrap.json) | `9779546647bd2e9c0c6796bd0c0e11d8e51bf9bc38ef328788b2e8bfcca41423` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/13_empty_unreachable_pairs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/13_empty_unreachable_pairs.json) | `51bb31ee442f557e53bf2c772a86677a8fd77872d224e7338499e6603a37a306` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/14_no_predictions.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/14_no_predictions.json) | `73f2bc3642f71175b340c814d54c19fcae24a00188d98e98e5a2bdaa51b0590d` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/15_saturation.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/15_saturation.json) | `fec18c6c4a8af258a2be021f4f8ef3ee64f0388ac6fe4a87c361a10e77ba4716` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/16_same_block_reuse.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/16_same_block_reuse.json) | `1e9846371cd5f80f7745c11b4b82a4e5300bde8ed7a30d0d33d5afad1995dfb8` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/17_same_block_chained_spend.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/17_same_block_chained_spend.json) | `9a8c2b842070e0a80b909b0d2c58a6442463e500fae0f69bd31a01f00c15d7c5` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/18_macro_versus_pooled.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/18_macro_versus_pooled.json) | `805562ac77b0a711d6ed6abb6af20f393dc2cba8e5743c20c9a66ebc31b1a63b` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/19_observer_baseline_exclusions.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/19_observer_baseline_exclusions.json) | `16e35e75b8d0b7fbcc628e6c5ea994e177fb6467216e73f672735cc57c5b5e64` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/20_script_type_gate.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/20_script_type_gate.json) | `71d2e24198a6b7e056ff3f7a22b74b71258c431db40c01a13092edbb3ea6fa8e` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/21_duplicate_output_address.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/21_duplicate_output_address.json) | `99e94dd4fbad16fae2961a054e06d74677f7b15cd57a9b85c20c6aaf53b7737b` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/22_zero_fresh_outputs.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/22_zero_fresh_outputs.json) | `8c3260952e449d54a326edda5c618ea61836a4ce7ddc756ef453b2c0f418ba6a` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/23_distinct_input_star.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/23_distinct_input_star.json) | `49a4efaa70e192a13f003f5cf59bc72f42fe1fd17c52b97fc7b8916a2b6be9d5` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/24_noncohort_connector.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/24_noncohort_connector.json) | `e7f2d6bc18eb4aafe6f1d41948c466bc0d590f66f4af037222767890dc340d1a` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/25_protocol_enrollment.json](research-instruments/paper01_stage_minus1/fixtures/observer_cases/25_protocol_enrollment.json) | `c93e4bfac7fc4eabcd232eba56cc5115e0f63952a331f1d3e32032cf3a473c20` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/DEVELOPMENT_NOTES.md](research-instruments/paper01_stage_minus1/fixtures/observer_cases/DEVELOPMENT_NOTES.md) | `26809239884cedbe9f1b71f856458d47f3a270e2c53d5a74757136d457a075df` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md](research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md) | `6e31d2488958c6b1942fd65e37a9e6ae911bf950fc729716fe082a47c1353807` |
| [research-instruments/paper01_stage_minus1/fixtures/observer_cases/changed_literal_register.md](research-instruments/paper01_stage_minus1/fixtures/observer_cases/changed_literal_register.md) | `d7284ca2b0b8fa7f6c2b104d76c13668cbac5ff696dd09b5045bebf50b2d8460` |
| [research-instruments/paper01_stage_minus1/holdout_author_materials/coverage_and_rejection_contract.md](research-instruments/paper01_stage_minus1/holdout_author_materials/coverage_and_rejection_contract.md) | `3749f096d97c00cce8a5f08e40bfdce3df5a4dd9af5a353b0d01f98dd98a6b61` |
| [research-instruments/paper01_stage_minus1/holdout_author_materials/materials_manifest.json](research-instruments/paper01_stage_minus1/holdout_author_materials/materials_manifest.json) | `9636679a636eae19a876e99ccf5ac2685fce6fb2f98969b9fa1d8a410ec00de2` |
| [research-instruments/paper01_stage_minus1/holdout_author_materials/protocol_extracts.md](research-instruments/paper01_stage_minus1/holdout_author_materials/protocol_extracts.md) | `d8cee2e19050010c2fe6fa90941ce3f65894e99574a3b0db3e08221f3e093e6f` |
| [research-instruments/paper01_stage_minus1/paper01_static/__init__.py](research-instruments/paper01_stage_minus1/paper01_static/__init__.py) | `2672d40e82419d871224061398d86cc20b1dd21087d8dc679a434f6b68a2b3d0` |
| [research-instruments/paper01_stage_minus1/paper01_static/acceptance.py](research-instruments/paper01_stage_minus1/paper01_static/acceptance.py) | `85d83dcd98c51f900dea1a2bc91c98e8fb53a0419da7c272761810d06889e9e4` |
| [research-instruments/paper01_stage_minus1/paper01_static/conformance.py](research-instruments/paper01_stage_minus1/paper01_static/conformance.py) | `42c884e9fc5a75eaf703764cb4d5dbd705e746e5ea85f5ee3b2507c87577e1da` |
| [research-instruments/paper01_stage_minus1/paper01_static/contracts.py](research-instruments/paper01_stage_minus1/paper01_static/contracts.py) | `b96684f65144565ad82ea64e37356230925d827d927dc16d291a93ff2c255006` |
| [research-instruments/paper01_stage_minus1/paper01_static/evaluate.py](research-instruments/paper01_stage_minus1/paper01_static/evaluate.py) | `afc7088d319a51d6ba893ac44440f28aa11f7e3f00335ed2ebcc99fd8907e419` |
| [research-instruments/paper01_stage_minus1/paper01_static/metrics.py](research-instruments/paper01_stage_minus1/paper01_static/metrics.py) | `8989c94c2afb846713bc1c92c69616e59ce39d9b391782818e7b8852da512752` |
| [research-instruments/paper01_stage_minus1/paper01_static/observers.py](research-instruments/paper01_stage_minus1/paper01_static/observers.py) | `ca8a590ff6ede26a890a7fabe92b934cf69106b9dfc3d957e07222beb5260a2b` |
| [research-instruments/paper01_stage_minus1/paper01_static/public.py](research-instruments/paper01_stage_minus1/paper01_static/public.py) | `1cb733dcedce8482a2264c4306562e744c1264a287aa444957dafa454e38bfb2` |
| [research-instruments/paper01_stage_minus1/paper01_static/rejection.py](research-instruments/paper01_stage_minus1/paper01_static/rejection.py) | `f60fefeead9e07437ab38b1672363a81ab73b328f13ab67347ccbc4c47ee9763` |
| [research-instruments/paper01_stage_minus1/paper01_static/rejection_contract.json](research-instruments/paper01_stage_minus1/paper01_static/rejection_contract.json) | `3fe90122ca566aa7828b09b0ca3571f0efd81d3b7a33b65afd5a7683201aa939` |
| [research-instruments/paper01_stage_minus1/paper01_static/truth.py](research-instruments/paper01_stage_minus1/paper01_static/truth.py) | `da82f593f14daf29939a5228cd82231591996302912154f8fafffab1e31a6f2d` |
| [research-instruments/paper01_stage_minus1/tests/test_instrument.py](research-instruments/paper01_stage_minus1/tests/test_instrument.py) | `050d71b45475909a4e2208976fe23ed42acc81cec4c089abf6c63c88f2959826` |
| [research-instruments/paper01_stage_minus1/tests/test_o17.py](research-instruments/paper01_stage_minus1/tests/test_o17.py) | `f6390d55ec8779f680876e31d6cc09965f97991bd150c060cc3a128c90fa17eb` |

PAPER01_STAGE_MINUS_1A_SLICE2R2_FREEZE_CANDIDATE_READY_FOR_REVIEW


## 2026-10-01 — Paper 01 O18; slice 2R3 pre-freeze hardening ready for review

O18 — 2026-10-01. Freeze of slice 2R2 is declined. Approved: (1) commit the reviewed slice-2R2 working tree as a non-frozen baseline (expected tree cca32c19e79239ccd95b8344a8eacb37309a702b); (2) slice 2R3, pre-freeze hardening: a complete rejection registry; a curated normative rejection taxonomy with payload JSON-pointer locations and a separate internal-API class; executable stage precedence matching the documented precedence; bounded JSON parsing and validated entry-point envelopes; per-field nullability; certification-manifest membership validated before dereference; exact golden-annotation and coverage-map completeness; evaluation bound to the verified panel bytes; an exact frozen scope; a gating execution identity separated from diagnostic environment metadata; (3) the 12 invalid holdout families are redefined as invariant classes without pre-assigned codes: the blind author selects the concrete violation and derives stage and code from the normative taxonomy; stage and code gate acceptance, location is reported as a diagnostic; the panel's coverage limits are stated explicitly and broad adversarial validation is deferred to a separately reviewed allocation; (4) observers.py and metrics.py remain byte-identical; (5) no freeze, no holdout authoring, no runtime work and no push are authorized.

STEP 0 PASS: main; prior HEAD 514b0f963adcabbbb3c26f89638da93c9df709a2 and tree 5dccdce33bf03e5062cf348d10187c13fada6280; real index empty; temporary-index working tree cca32c19e79239ccd95b8344a8eacb37309a702b. The only authorized baseline commit is **ac5d899a6532c040b84775ff4004fa73bd974f2a**, tree **cca32c19e79239ccd95b8344a8eacb37309a702b**, parent **514b0f963adcabbbb3c26f89638da93c9df709a2**. No later staging or commit, and no push. All slice-2R3 work remains unstaged.

The rejection contract is v2: 150 identities (126 normative, 24 internal), 175 literal construction sites, zero unregistered or nonliteral constructions, and every registered identity exercised by an actual instrument construction during tests. Stable curated names and the complete old/new reconciliation are in paper01_static/rejection_change_register.json. Internal identities retain their names, use api: locations and are refused by validate_oracle. Normative pointers carry complete nesting and RFC 6901 escaping; syntax/global bounds use the empty root pointer. Unreachable branches were removed where preceding exact grammar owns their failure.

Validated entry envelopes and stage passes enforce documented precedence. Certification membership is checked before dereference. JSON bounds are 4 MiB, depth 64, integer digits 256 and rational numerator/denominator digits 256. Nullability is field-specific. Golden annotations equal transaction IDs exactly. Sealed-panel v2 requires exact focused/composite/invalid family allocation and mandatory paths; empty comparison objects refuse. Hash-verified panel bytes are cached once and passed to workers. Freeze-record v3 requires exactly the 53 preregistered scope paths and exact external-record fields. Execution gates include native standard-library digest, with platform/kernel diagnostics separated. Isolated -I -B workers record explicit paths and loaded-module hashes; deterministic output does not assume -I honors PYTHONHASHSEED.

Validation PASS: **121 complete offline tests**, including file-creating harness tests, zero failures/errors (42.447 seconds). Conformance: **25 cases / 0 mismatches**; every fixture JSON byte unchanged. Both baseline and working canonical compute aggregate SHA-256 are **de6372c65ddb7257796d9c8c31145cbfa2316b835134ec206a47f2983439236c**. observers.py SHA-256 **ca8a590ff6ede26a890a7fabe92b934cf69106b9dfc3d957e07222beb5260a2b**; metrics.py SHA-256 **8989c94c2afb846713bc1c92c69616e59ce39d9b391782818e7b8852da512752**. Protected review notes are byte-identical.

Precedence property: 127 single-violation mutants and 261 cross-stage combinations, zero exclusions. Includes invalid cohort kind plus malformed actor array, and JSON-stage combinations. Adversarial seed 718003: 7131 mutations, zero uncontrolled exceptions and zero accepted invalid-by-construction inputs. Optional/selected deletions and structural nulls are classified separately; any well-formed wrong targets remain mismatches. Counts per entry point/category are in content-addressed adversarial evidence; category totals follow.

| Category | Tested | Controlled rejection | Accepted permitted | Uncontrolled | Accepted invalid |
| --- | ---: | ---: | ---: | ---: | ---: |
| envelope_type_key | 29 | 29 | 0 | 0 | 0 |
| excess_depth | 6 | 6 | 0 | 0 | 0 |
| extra_keys | 498 | 498 | 0 | 0 | 0 |
| grammar_permitted | 5 | 0 | 5 | 0 | 0 |
| input_size | 6 | 6 | 0 | 0 | 0 |
| missing_keys | 1813 | 1730 | 83 | 0 | 0 |
| null_swaps | 2364 | 2339 | 25 | 0 | 0 |
| oversize_numbers | 6 | 6 | 0 | 0 | 0 |
| parallel_map_asymmetries | 40 | 40 | 0 | 0 | 0 |
| type_swaps | 2364 | 2364 | 0 | 0 | 0 |

Identity hashing wall time: 0.049770 seconds, 0.498% of the 10-second case timeout. Worker reports retain actual full freeze-gate time when a separately approved freeze exists; no real frozen record is created here.

Regression mapping: membership KeyError → test_certification_membership_before_dereference; 5,000-digit integer → test_5000_digit_integer; 1,100 nesting → test_1100_nested_arrays; 5,000-digit numerator/denominator → test_5000_digit_rational; empty compute envelope → test_compute_empty_envelope; TP null → test_mandatory_count_null_with_local_reason; change-rule null → test_mandatory_change_rules_not_null; cohort-kind precedence → test_invalid_cohort_kind_before_malformed_actor_array; extra/missing annotations → test_extra_and_missing_golden_annotation; empty alternate target → test_empty_alternate_comparison; 41-of-50 historical scope counterexample (now 53 exact paths) → test_exact_scope_41_of_50_and_extra_record_fields_refused. Additional tests cover escaped duplicate locations, root oracle location diagnostics, allocation, mandatory paths, disk mutation after byte verification, native identity and isolated loaded modules. Synthetic scaffolding is development-only, never a freeze or holdout.

Blind author materials retain 24 focused and six composite valid cases; twelve invalid families are invariant classes with no pre-assigned oracle identity. Stage/code gate; location is diagnostic. The 42-case panel is a bounded conformance gate, not arbitrary-input robustness; broad blind adversarial validation is deferred to a separately reviewed allocation. No authoring or copying outside the repository occurred.

OPEN ITEMS: no field remains permissive because of a conflict with an existing development fixture. Typed optional diagnostic selections at /expectations/closure_pairs, /expectations/full_history_pair_counts and /expectations/alternate_cohorts/{label}/all_observers_metrics remain explicitly partial; they do not replace mandatory acceptance targets. Freeze approval, UTC time and normal-freeze identity remain placeholders. Broad blind adversarial allocation and any consumer of future acceptance evidence require separate review. No runtime/Core/network/holdout/freeze/seal/push occurred.

FREEZE_CANDIDATE_MANIFEST.json is draft; all 53 listed file hashes and author-material hashes verify. It excludes itself and this append-only log to avoid circular hashing. SHA-256 of every changed/new repository file follows. This log's pre-append digest is 4ca5e84d0717b822477ec27acbca0fc9a0e502688bce7baf9ed7d163e13746b4; its final post-append digest is reported externally because it cannot be embedded in its own bytes.

| Changed/new file | SHA-256 |
| --- | --- |
| docs/research/paper-01-experimental-design.md | d941d8df19292fe897c87bcc79948402cb9ca9e5ca7a0484490fc284f1b32476 |
| docs/research/paper-01-stage-minus-1-plan.md | 1948348724187b6f2170dbcaf2682e6116babc8488dffe6710b200d11f85c8bd |
| research-instruments/paper01_stage_minus1/FREEZE_CANDIDATE_MANIFEST.json | 37d27381d045ac7cc51ad752382e79cb55eb02e61f125e8a9f70e600d8cd8bc0 |
| research-instruments/paper01_stage_minus1/README.md | d7f3f2e88819a7e67cbb6980325f38b26df68ae62c566db26c5c1da9a0583f92 |
| research-instruments/paper01_stage_minus1/fixtures/observer_cases/DEVELOPMENT_NOTES.md | c3dafc97663881c37ae6397517c445b2cdbbe2c01c5d6e151a7a9fda9810cc58 |
| research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md | 9842acbadb8a851ac5124d8992c977675ecc9100e188e20aaa325e309bcf3e4a |
| research-instruments/paper01_stage_minus1/holdout_author_materials/coverage_and_rejection_contract.md | 0277a103635f7083256a3d3737cff8be2c3df065cd7c86c69d969f77436e138f |
| research-instruments/paper01_stage_minus1/holdout_author_materials/materials_manifest.json | 71af1df5002eaaaede60cca4834f080fb60c396b31e7b0c115d6bf7a65f4caf8 |
| research-instruments/paper01_stage_minus1/holdout_author_materials/protocol_extracts.md | 19c169a572b15721728fc764225b058b0d95421f171fd111ed76d14412a0f19d |
| research-instruments/paper01_stage_minus1/paper01_static/acceptance.py | 89fd85a5e5cf650adf59c01598a8a9ad0f50199b2be5bc1f2531135e5deeafc9 |
| research-instruments/paper01_stage_minus1/paper01_static/conformance.py | 3836864dd6a8491f8cd17327d567f37d126cedc270466a529ef9665cc4c251bc |
| research-instruments/paper01_stage_minus1/paper01_static/contracts.py | 212c5cba88e036c4e14dcb80ec55b6f71d48baa40d893491dc25c171dbc8f422 |
| research-instruments/paper01_stage_minus1/paper01_static/coverage_contract.json | 1a159cfaaf746b5db68442b22aa876276adeb69648ca67c4c11c40c888aab362 |
| research-instruments/paper01_stage_minus1/paper01_static/evaluate.py | 1ccadc84e318138397850fd2ac519156df11ba7ccfa1e248d4b48ef0a9a9de30 |
| research-instruments/paper01_stage_minus1/paper01_static/public.py | 355e3946c6d02ff1f8aeedb90dcf6904e1d28709099829c275fb56033793ea49 |
| research-instruments/paper01_stage_minus1/paper01_static/rejection.py | ce05fc9961c2f9d4bcbbaf9818ab766bd8db4e16bcf5a04733ab006a6c95b2a0 |
| research-instruments/paper01_stage_minus1/paper01_static/rejection_change_register.json | fff69d6ca01afcd269aab87f8827bc497b218c65b6b8ed90ec7aa5147a258010 |
| research-instruments/paper01_stage_minus1/paper01_static/rejection_contract.json | 9a7728cc88a1b66a54b13dd42cf8d32235335bed90fafe0b185da9c24578f272 |
| research-instruments/paper01_stage_minus1/paper01_static/truth.py | 27e46553e5076100393b066703a80855db0875f489926d766f637282fb768a2d |
| research-instruments/paper01_stage_minus1/tests/test_o17.py | 538586fa4e32d58666020093a1e0e23a9f18b9ffc2699d6fd4d12f54a5408386 |
| research-instruments/paper01_stage_minus1/tests/test_o18.py | bf9be1a564d95fac1de317623cd87e4e4b1de63af4086445e4160b534d781356 |

Packaging is the final operation after all other checks. The operator clarified that the no-root-scan constraint applies to agent-run scans, and expressly authorized the sanctioned packaging script unchanged. No other Gitleaks scan is run. Only the requested prior top-level review-package patterns may be deleted; the package path/hash and any script failure are reported externally. This entry does not claim packaging already succeeded.

Slice 2R3 is READY_FOR_REVIEW. Nothing is frozen.


### Slice 2R3 evidence transcription correction

The exact AST result is **178 literal rejection construction sites**, not the 175 transcribed in the preceding entry. There are still exactly 150 distinct registered/exercised identities (126 normative, 24 internal), with zero nonliteral or unregistered constructions. This corrects the site count only; registry-static.json and the external review summary contain the exact result. The post-manifest metadata checks also passed: three targeted tests for exact frozen scope, complete synthetic hash verification and schema/material equality.


## 2026-10-01 — Paper 01 O19; slice 2R4 final pre-freeze corrections

O19 — 2026-10-01. Freeze of slice 2R3 is declined. Approved: (1) commit the reviewed slice-2R3 working tree as a non-frozen baseline (expected tree ac8b8c67e8a9c141c935c80e0414980343ce4258); (2) slice 2R4, final pre-freeze corrections: bounded worker transport framing so that payload-bound violations reach their intended rejection through the actual worker; worker startup without site processing, with enforced interpreter flags, an effective fixed hash seed and import audits before and after evaluation; disclosure in the sealed author materials of every runner-enforced panel constraint; disjoint, semantic invalid-family identity sets with a dispatch-reachability witness for every allowed identity; set semantics for mandatory targets; frozen scope and required record fields read from the frozen commit; RFC 6901 escaping at every location site and envelope locations matching the taxonomy; a single normative bounded-input section in SCHEMA.md; (3) observers.py, metrics.py and the 25 development fixtures remain byte-identical; (4) no freeze, no holdout authoring, no runtime work and no push are authorized.


STEP 0 PASS: branch main; prior HEAD ac5d899a6532c040b84775ff4004fa73bd974f2a, tree cca32c19e79239ccd95b8344a8eacb37309a702b, empty index; temporary-index working tree ac8b8c67e8a9c141c935c80e0414980343ce4258. The sole authorized normal baseline commit is **c659041b49a1a55f90f6fdde5a3a09163039720a**, tree **ac8b8c67e8a9c141c935c80e0414980343ce4258**, parent **ac5d899a6532c040b84775ff4004fa73bd974f2a**. No subsequent staging, commit or push. All 2R4 edits remain unstaged and uncommitted.

Worker transport now uses a four-byte big-endian header length, a strict-JSON header capped at 64 KiB and declared-length raw payload bytes capped at 8 MiB. Every panel file above 8 MiB fails integrity verification. Actual subprocess/main-worker regressions, including the production subprocess_case launcher with only its unavailable freeze gate explicitly mocked, confirm that 4 MiB + 1 byte reaches json_input/INPUT_SIZE with zero observer/metric calls; a valid exactly-4-MiB payload evaluates; malformed/oversized headers yield transport_failure. No hex wrapping remains.

Workers launch exactly with -s -S -B -P, without -I/-E, and a fresh six-key environment (PATH, LANG, LC_ALL and the three declared PYTHON settings). Before evaluation they assert all registered flags, effective hash_randomization=0, the exact declared PYTHON variables, no site/sitecustomize imports and exact registered sys.path roots. Loaded-module audits run before and after evaluation; failures yield worker_integrity_failure. A disposable Python 3.12 installation contains an active .pth canary: the control processes it, the real -S worker does not. No host installation was modified. The host also has system .pth files. README and draft manifest describe the enforced controls.

The twelve invalid-family sets contain **96 disjoint, semantic identities**, each with an exact zero-evaluation dispatch witness. Families 04–12 exclude generic grammar codes. INVALID_COHORT_KIND belongs only to 08; receipt construction including source creation after t0 belongs only to 10; protocol COHORT_DISJOINT and alternate-enrollment restrictions belong to 09; 11 retains only commitment/unconditionality/certification/temporal identities. No allowed identity lacks a dispatch witness. The change register retains the full old/new family reconciliation; the full 150-identity rejection registry is preserved. Invalid check_case dispatch now passes inventory case_id as file_stem. Mandatory targets compare as exact sets, rejecting duplicates. Generated/tested author tables disclose entry points, exact identity sets, allocation counts, target sets, composite unions and all panel/transport constraints, with an explicit empty-root-pointer exemption.

verify_record loads frozen_scope and required_record_fields by git show from the frozen commit, never from the working-tree declaration. A reduced working-tree declaration cannot make an incomplete record or extra-field record acceptable. Every constructed payload location uses the RFC 6901 helper; malformed known envelope members report their actual member pointer. The taxonomy includes /blocks, /truth, /cohort, /reporting, /expectations and /certification_address_truth. SCHEMA.md has exactly one bounded-input section; protocol_extracts.md embeds the final schema verbatim, and all material/source hashes and line provenance verify.

Validation PASS: **133 complete offline tests, zero failures/errors, 169.967 seconds**. The prior complete run found one outdated late-rejection test double that did not accept the newly enforced file-stem argument; it was corrected and the full suite rerun. Earlier targeted checks identified and resolved pointer-helper/test-renaming errors. One test-command repeat with an undeclared PYTHON environment typo was interrupted and is not passing evidence. The final suite uses only the declared environment and -s -S -B -P.

Conformance is **25 cases / 0 mismatches**. Every development fixture JSON and every canonical compute output is byte-identical to the committed baseline. Both canonical filename-to-computed-object aggregate SHA-256 digests are **de6372c65ddb7257796d9c8c31145cbfa2316b835134ec206a47f2983439236c**. observers.py remains **ca8a590ff6ede26a890a7fabe92b934cf69106b9dfc3d957e07222beb5260a2b**; metrics.py remains **8989c94c2afb846713bc1c92c69616e59ce39d9b391782818e7b8852da512752**. Protected review notes remain byte-identical. Pointer tests rename every logical identifier in four development fixtures to slash/tilde strings and verify **7,013** single-violation locations resolve to existing nodes or missing-member parents, including **422** distinct escaped locations.

| Finding | New or updated regression |
| --- | --- |
| Transport and panel-file cap | test_actual_worker_input_size_and_maximum_legitimate_payload; test_actual_worker_malformed_and_oversized_transport_headers; test_verify_panel_refuses_file_above_cap_before_parsing |
| Startup flags, hash seed, pre/post audits and .pth refusal | test_actual_worker_startup_and_pre_post_import_audits; test_no_site_prevents_pth_processing_in_synthetic_installation |
| Disjoint semantic family identities and dispatch reachability | test_family_dispatch_witnesses_disjoint_semantic (96 exact family/identity pairs) |
| Inventory file-stem identity | test_case_id_dispatch_uses_inventory_file_stem |
| Mandatory target set equality and duplicate refusal | test_mandatory_targets_exact_sets_and_duplicates_refused |
| All registered runner panel constraints disclosed | test_runner_constraints_equal_sealed_material_tables |
| Frozen-commit scope and required record fields | test_scope_and_required_fields_anchored_to_frozen_commit; updated test_exact_scope_41_of_50_and_extra_record_fields_refused |
| RFC 6901 locations and envelope /reporting | test_escaped_identifiers_locations_resolve_through_dispatch (7,013 checked mutants, fixtures 1/13/16/25; 422 distinct escaped locations) |
| One bounded-input section and verbatim sealed schema | test_schema_uniqueness_and_verbatim_extract; test_schema_table_exact_and_embedded_verbatim |

OPEN ITEMS: separate operator review/approval is required for any freeze. Freeze approval, UTC time and normal-commit/tree identity remain placeholders; the candidate status remains draft_for_review_not_frozen. Blind holdout/panel authoring, sealing, runtime/Core/Docker/network/model work, Stage 0/Stage -1b and push remain unauthorized. Broad blind adversarial allocation and future acceptance consumers still require separate review. No 2R4 implementation finding remains unresolved, and no scientific/numerical result changed.

The exact frozen candidate scope has 55 hashed paths (the prior 53 plus the O19 tests and development witness catalogue); every listed file hash and all material/source hashes verify. Current development evidence is content-addressed under /tmp/paper01-2r4-evidence and pinned in the draft candidate. The candidate and append-only progress log remain excluded from their own file_hashes to prevent circular hashing. Changed/new file hashes follow; the final progress hash is reported externally.

| Changed/new file | SHA-256 |
| --- | --- |
| docs/research/paper-01-experimental-design.md | d85a2e92c205f60a32d8329f716cb64421094f5d9589b6919a6068410643c377 |
| docs/research/paper-01-stage-minus-1-plan.md | 8d9c2c3367e55ba593fce69e239f96d9db8fde232411d88cfaf1032f31250e64 |
| research-instruments/paper01_stage_minus1/FREEZE_CANDIDATE_MANIFEST.json | c6150ea4938c82d03d1d479dbe25973398777497b0406c899b36af2226c538fd |
| research-instruments/paper01_stage_minus1/README.md | f478db9ab8fdf027d100545bfe0671124fbfef3dc8e4fa2fe07201ab97d3474a |
| research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md | 6ee9a53a9c6d4e50f7737ca2296f80179eee0489e30f811c72bf29e59a0c8e9d |
| research-instruments/paper01_stage_minus1/holdout_author_materials/coverage_and_rejection_contract.md | b1ca49a1b687adaed33b91c003cd0c0ef995522a38af4af9f6176e1579401c42 |
| research-instruments/paper01_stage_minus1/holdout_author_materials/materials_manifest.json | f3277da119fbe1b783a617267891e7a5d00ecb2035927e4aa3f71f06c3809dd9 |
| research-instruments/paper01_stage_minus1/holdout_author_materials/protocol_extracts.md | ffdf1d68d6a688eab045b975a0deb0144ff1fd7ceb86175ad3b865f2759e7e37 |
| research-instruments/paper01_stage_minus1/paper01_static/acceptance.py | 9a6848e77ed1e94d30a1f607e20b1d8b425c162a2e7367242e2741b29581d199 |
| research-instruments/paper01_stage_minus1/paper01_static/conformance.py | 507c7a0986da55c212632b55f86870ad847ec1e8a492db301ba7f67fe0d5ec2e |
| research-instruments/paper01_stage_minus1/paper01_static/contracts.py | 2a4b97de9d524ed2da33bbe10e0e0838601a2406e02d5ef710635d9f9f69ffc3 |
| research-instruments/paper01_stage_minus1/paper01_static/evaluate.py | 08c9b56b661a91b6bf4805e31ddd0310cf4ae3691c86f8e08b5da3ab5041edf7 |
| research-instruments/paper01_stage_minus1/paper01_static/public.py | 4c33c7f93265bc489025b19d8b57c264cb41bce2648dab6c3ce1e24a0e98246b |
| research-instruments/paper01_stage_minus1/paper01_static/rejection_change_register.json | 0738c0e944d5d822fcf9e7a3cbde35ae92190f6de44fa4c32b0744c1a6991321 |
| research-instruments/paper01_stage_minus1/paper01_static/rejection_contract.json | 1e70c19e5e0c3ab006626918d1d112e760291b77b9c7f8089eac5f116485f0f8 |
| research-instruments/paper01_stage_minus1/paper01_static/truth.py | a0ec7d5a03b074162a8f37b30eabcee86944492e3b81b9f0e70fafd3940b1176 |
| research-instruments/paper01_stage_minus1/tests/invalid_family_witnesses.json | 993350bf828918c94cd5045f7e807e8d48a6f8a0d1cb93e3e765c664bfc2cc44 |
| research-instruments/paper01_stage_minus1/tests/test_o17.py | 08e7effa11b156adc360b28860dfe138488d17e1fbaf6857a62337167d810ad9 |
| research-instruments/paper01_stage_minus1/tests/test_o18.py | 6fb3856d93b685353e87ec98c9e332d0da36ca7e9256dd922993e22acd1b51bf |
| research-instruments/paper01_stage_minus1/tests/test_o19.py | 753e7cc941b31ecc7dceb35d3683b082638975bed37460ce669305defe58cf0b |

Packaging is the final authorized operation after all remaining metadata/integrity checks pass: delete only the named prior top-level review ZIP patterns and run /home/jeii/feina/create-bitcoin-village-review.sh unchanged. Its own scans are the only sanctioned Gitleaks executions. This entry does not claim packaging already succeeded; deleted files, new package path/hash and any failure are reported externally. The packaging-script SHA-256 is f87b4d99523d3af9fcd5c2a19ce43b4072cc176024480b2982e0519cbb25107f. Nothing is staged or pushed; no reset/rebase/squash/amend/stash/restore/checkout command occurred.

Slice 2R4 is READY_FOR_REVIEW. Nothing is frozen.


## Paper 1 Stage −1a slice 2R5 — O20, 2026-10-04

O20 — 2026-10-04. Freeze of slice 2R4 is declined. Approved: (1) commit the reviewed slice-2R4 working tree as a non-frozen baseline (expected tree 788d06fa4b03c475790702bfce9dcc813b730ebf); (2) slice 2R5, final pre-freeze corrections: execution that never reads bytecode caches, enforced and audited in tests, conformance, evidence and acceptance, with a stale-cache regression; order-independent tests without fixed /tmp paths; removal of the host .pth presence requirement; one authoritative command set with identical startup controls for tests, conformance, evidence and acceptance; worker git lookup independent of the interpreter location; transport preflight before any evaluation; SCHEMA status refresh with author extracts and hashes; a preregistered post-freeze continuation rule (frozen documents never edited; later decisions in PROGRESS.md and versioned addenda under docs/research/paper-01-addenda/; addenda cannot change frozen measurement semantics; acceptance from a clean checkout of the freeze commit); development evidence regenerated, content-addressed, in the O15 evidence store instead of /tmp. Observer, metric, public-export and rejection semantics, the 25 fixtures and all compute outputs stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or network execution is authorized.


STEP 0 PASS (verification only): branch main; HEAD 4e615f2b747aeda2d95f6747ac89afc547c2ca2b; HEAD^{tree} 788d06fa4b03c475790702bfce9dcc813b730ebf; HEAD^ c659041b49a1a55f90f6fdde5a3a09163039720a; commit message "Paper 1 Stage -1a: reviewed slice 2R4 baseline (not frozen)". git status --porcelain and the staged diff were empty. The operator had already committed this non-frozen baseline. No git write operation was performed in this run; all 2R5 changes remain uncommitted and unstaged.

The interpreter identity matches the host baseline: CPython 3.12.14; executable SHA-256 3d585b127a6fc88525560c544348226a8d96a026672e399146d604d27dbb6658; libpython SHA-256 5fc77810923339733798abd1e9c08bd41cf77b0872a7b5c5ef71acc651b3d197; standard-library source digest 072712f38048f36feeb5dd624ce5d3cc0df5985e8b6d978ebb7f41e4ec95df71; native-extension digest 86dc261db8b63994de052806f0d92b8f6fb33cef5d96b0415145463dd8b79588; Linux x86_64. All 25 development JSON fixtures are byte-identical to HEAD.

The four authoritative commands share the exact clean six-key environment, -s -S -B -P, explicit registered sys.path roots and cache controls. The stdlib-only launcher uses -X pycache_prefix=/dev/null/paper01-bootstrap: a character device is not a directory, so no cache can exist below it; -B prevents writes. Every command child and worker instead uses a fresh empty owned TemporaryDirectory outside the checkout, via -X pycache_prefix. Assertions next to assert_startup_controls require this prefix before and after evaluation. Module audits reject an existing spec cache file or a .pyc/.pyo origin, and the prefix must remain empty. This covers the standard library as well as instrument modules. The deliberately uncontrolled stale-cache positive control is confined to a temporary instrument copy and proves the original exploit before the controlled commands defeat it. Synthetic .pth suppression has its own disposable installation; no host .pth presence is required.

Workers and their git subprocesses use the registered PATH=/usr/bin:/bin independently of the interpreter location. verify_panel encodes every case frame, including the actual record path, before any case is evaluated. SCHEMA status and verbatim extracts, source-section line numbers, author-material hashes and candidate hashes are refreshed. The protocol and Part I preregister immutable frozen documents, later verbatim decisions in PROGRESS.md and versioned docs/research/paper-01-addenda/, no addendum changes to frozen measurement semantics, and new instrument version/fresh blind acceptance for semantic changes. Acceptance enforces a clean checkout of the freeze commit. PROGRESS.md and addenda remain outside frozen scope. Existing decision records, D1–D20 rows and all deferred Part II bytes are preserved.

Development evidence is regenerated by the registered evidence command in the O15 store /home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r5/. Tests themselves write only to owned per-test temporary directories; the command harness collects their outputs in memory and, after a successful audited run, persists a content-addressed bundle in the O15 store. The evidence command verifies the fresh default/reverse bundles against every current frozen-source hash before rebuilding the catalogue. Mutable receipt references and diagnostics are explicitly unpinned; bundles and stable witness/result artifacts are pinned. Absolute checkout paths and measured timings are excluded from pinned bytes. No retained development evidence is under /tmp. All temporary files are created under tempfile-owned directories.

The initial full-suite attempt ran 145 tests with zero failures and one error: the F2 reverse-order subprocess exceeded its 180-second whole-suite bound (538.012 seconds overall). This failed attempt is not passing evidence. The regression's whole-suite bound is now 900 seconds; the preregistered 10-second case timeout is unchanged. Final default/reverse results and durable evidence are recorded below.

| Finding | New regression in tests/test_o20.py |
| --- | --- |
| F1 | test_F1_stale_cache_worker_tests_and_conformance; test_F1_worker_without_cache_control_refuses; test_F1_loaded_module_cache_audit |
| F2 | test_F2_default_and_reverse_order_owned_directories |
| F3 | test_F3_synthetic_pth_independent_of_host_presence |
| F4 | test_F4_every_registered_command_identical_startup |
| F5 | test_F5_git_independent_of_interpreter_location |
| F6 | test_F6_last_frame_refused_before_any_evaluation |
| F7 | test_F7_schema_status_extract_and_hashes |
| F8 | test_F8_continuation_excluded_from_frozen_scope; test_F8_acceptance_requires_clean_freeze_checkout |
| F9 | test_F9_durable_content_addressed_evidence_contract |

| Protected file | Verified SHA-256 |
| --- | --- |
| notes/scientific-review-2026-09-30.md | 3d5d424db0a38eb6611aac527526ce6df060ca7fd6fab0f9d19c3914f024359a |
| notes/scientific-review-sources-2026-09-30.json | 49253bf30d38d1c2874c8970ea984174b62b1e06ff6e11d34f373179f4f4b505 |
| research-instruments/paper01_stage_minus1/paper01_static/observers.py | ca8a590ff6ede26a890a7fabe92b934cf69106b9dfc3d957e07222beb5260a2b |
| research-instruments/paper01_stage_minus1/paper01_static/metrics.py | 8989c94c2afb846713bc1c92c69616e59ce39d9b391782818e7b8852da512752 |


Final verification PASS: no directory containing paper01 existed under /tmp before either declared full-suite run, and none remains after verification. The declared tests command and the same command with --reverse each ran 145 tests with zero failures, errors or skips. The independent runs used owned scratch directories; every F1–F9 regression passed, including the planted timestamp-valid cache, refusal without cache controls, reverse discovery and final-case transport preflight. The separate final metadata run passed four focused regressions (F4, F7, F8 scope, F9) after evidence pins were populated. Conformance reports exactly 25 cases and zero mismatches.

| Module | Default tests | Reverse tests | Failures (each) | Errors (each) |
| --- | ---: | ---: | ---: | ---: |
| tests.test_contracts | 39 | 39 | 0 | 0 |
| tests.test_instrument | 25 | 25 | 0 | 0 |
| tests.test_o17 | 27 | 27 | 0 | 0 |
| tests.test_o18 | 30 | 30 | 0 | 0 |
| tests.test_o19 | 12 | 12 | 0 | 0 |
| tests.test_o20 | 12 | 12 | 0 | 0 |

Both required numerical invariants match:

- SHA-256 of concatenated canonical_json(compute(**remove_expectations(fixture))) for the 25 fixtures in sorted order: 5cdd62d58ea0faef109b12083147a225d0474e3b5bf3295cd718281cc93ecac8.
- SHA-256 of canonical_json(paper01_static.conformance.report()): a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1.

All 60 frozen_scope paths and all 15 content-addressed evidence entries verify against disk, with matching recorded sizes. Pinned evidence contains no absolute checkout path or measured timing. The interpreter identity is unchanged. Author-material file/source hashes and verbatim schema verify. No protected source, public-export or rejection contract was edited.

Development timing uses the real worker startup, transport, dispatcher and pre/post audits on the 25 development fixtures, with its test-only unavailable freeze gate substituted by interpreter_identity(). These are interpreter-identity measurements, not a frozen-record or blind-acceptance claim. The case timeout remains 10 seconds. Timing values and paths are unpinned diagnostics.

Standalone interpreter identity verification: 0.052622 s. Case wall time: minimum 0.405047 s, mean 0.416211 s, maximum 0.450204 s. Per-worker identity verification: minimum 0.052232 s, mean 0.052985 s, maximum 0.055123 s.

| Development case | Identity verification (s) | Case wall (s) |
| --- | ---: | ---: |
| 01_same_owner_cospend | 0.052886 | 0.408138 |
| 02_separate_owners | 0.054125 | 0.411494 |
| 03_two_fresh_outputs | 0.052848 | 0.409772 |
| 04_fresh_change_reused_recipient | 0.052232 | 0.414480 |
| 05_fresh_recipient_reused_change | 0.052623 | 0.418042 |
| 06_change_to_input_address | 0.052800 | 0.417557 |
| 07_no_change | 0.052626 | 0.428694 |
| 08_extra_owned_outputs | 0.053084 | 0.419291 |
| 09_three_outputs_two_owned_same_address | 0.052666 | 0.410610 |
| 10_delayed_change_cospend | 0.055123 | 0.422268 |
| 11_transitive_false_merge | 0.054047 | 0.424085 |
| 12_technical_source_bootstrap | 0.052788 | 0.420060 |
| 13_empty_unreachable_pairs | 0.052946 | 0.407631 |
| 14_no_predictions | 0.052966 | 0.409986 |
| 15_saturation | 0.052643 | 0.414086 |
| 16_same_block_reuse | 0.052586 | 0.416657 |
| 17_same_block_chained_spend | 0.053077 | 0.421248 |
| 18_macro_versus_pooled | 0.052594 | 0.411824 |
| 19_observer_baseline_exclusions | 0.052322 | 0.413051 |
| 20_script_type_gate | 0.052584 | 0.411183 |
| 21_duplicate_output_address | 0.052535 | 0.405047 |
| 22_zero_fresh_outputs | 0.052469 | 0.406900 |
| 23_distinct_input_star | 0.052484 | 0.411634 |
| 24_noncohort_connector | 0.052859 | 0.421342 |
| 25_protocol_enrollment | 0.054725 | 0.450204 |

Evidence-store listing (all files under /home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r5/; the filename of every pinned object is its SHA-256 plus .json):

| Artifact / filename | Bytes | SHA-256 | Pin status |
| --- | ---: | --- | --- |
| startup-controls.json / 0b55dbb69cc1db6bc44e64aa44bf9484a36713774d689a7687bb59c88ba023ef.json | 17287 | 0b55dbb69cc1db6bc44e64aa44bf9484a36713774d689a7687bb59c88ba023ef | pinned |
| precedence.json / 688b5e182722a42a8baad3f72a439d76b1036db411a42155856af002792962a8.json | 256 | 688b5e182722a42a8baad3f72a439d76b1036db411a42155856af002792962a8 | pinned |
| tests-reverse.json / 6dc18a65b31be1ca14cc0235961c8a3118b42722ad44f0f364be62e512d3dc77.json | 429 | 6dc18a65b31be1ca14cc0235961c8a3118b42722ad44f0f364be62e512d3dc77 | pinned |
| tests-default.json / 95b59059ccb22ff33e87d6c3ae01063556f749d4f522d4c226ceb93581d11c7d.json | 429 | 95b59059ccb22ff33e87d6c3ae01063556f749d4f522d4c226ceb93581d11c7d | pinned |
| conformance.json / a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1.json | 3891 | a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1 | pinned |
| family-witnesses.json / aa87fc43de2b474e49f999164b82772c17c66245e44361ad6ee0e75df73088ea.json | 22655 | aa87fc43de2b474e49f999164b82772c17c66245e44361ad6ee0e75df73088ea | pinned |
| registry-static.json / ad8aa8326baec9253a1b64236acb4a42e6fa1ea16c00caee40788de9589a1231.json | 61 | ad8aa8326baec9253a1b64236acb4a42e6fa1ea16c00caee40788de9589a1231 | pinned |
| pointer-witnesses.json / c22941ab552ceeeefda8da9a7af26991aeb0f16cca2b0446d0c57806499fa538.json | 29401 | c22941ab552ceeeefda8da9a7af26991aeb0f16cca2b0446d0c57806499fa538 | pinned |
| byte-identity.json / c9ef58179158c304dfccd09265e58c6e0a201edcaf3a3a38c9f65e50ac79a4d6.json | 4701 | c9ef58179158c304dfccd09265e58c6e0a201edcaf3a3a38c9f65e50ac79a4d6 | pinned |
| registry-exercised.json / cfa491caaca77dd5cc52d3a4b1b088e436dd2afeaa4d9028d61d155c41f364a2.json | 204 | cfa491caaca77dd5cc52d3a4b1b088e436dd2afeaa4d9028d61d155c41f364a2 | pinned |
| isolated-modules.json / d38fbc325bfb8a13a1a5d2eeeb862b46eeae0b4e2fd83c7295611adb3b506415.json | 14713 | d38fbc325bfb8a13a1a5d2eeeb862b46eeae0b4e2fd83c7295611adb3b506415 | pinned |
| diagnostics.json / diagnostics.json | 3909 | b401647381d5690642365c220741ac0f08427900913852aaa8f751b285707fc4 | explicitly unpinned |
| test-bundle-reverse.json / e1dc95f98efe01276b6651f6babcda865900d09d6d89d38fe81280aa3cd7f0bd.json | 93118 | e1dc95f98efe01276b6651f6babcda865900d09d6d89d38fe81280aa3cd7f0bd | pinned |
| adversarial.json / e1e76ca41a5a2771d35fc50b00794e2b89bc884c4908b169b67f7794cf5d84cf.json | 16208 | e1e76ca41a5a2771d35fc50b00794e2b89bc884c4908b169b67f7794cf5d84cf | pinned |
| test-bundle-default.json / e405b133cd84cb7ed5f3198f34817d49b34597cf8ebbc568bdc68f858ae1fe1e.json | 93118 | e405b133cd84cb7ed5f3198f34817d49b34597cf8ebbc568bdc68f858ae1fe1e | pinned |
| numerical-invariants.json / eb678c83afd319c370bc39cd766efaadc4e62d9d587511f12701bd5d49c6318a.json | 188 | eb678c83afd319c370bc39cd766efaadc4e62d9d587511f12701bd5d49c6318a | pinned |
| tests-default-receipt.json / tests-default-receipt.json | 232 | a135a66bb6c86ab79647244a8505216d2e39424a766337c46788be09e3417b07 | explicitly unpinned |
| tests-reverse-receipt.json / tests-reverse-receipt.json | 232 | 51c59a5f5f425626fbaf18c61e5641216401e5c46f68f55354f1ef203b823a68 | explicitly unpinned |

Evidence total: **301032 bytes across 18 files**, below 256 MiB. diagnostics.json and the two mutable test-receipt references are explicitly unpinned; both referenced bundles are pinned.

Changed/new file inventory (PROGRESS.md is append-only and excluded from its own hash inventory; its final SHA-256 is reported externally):

| Changed/new file | SHA-256 |
| --- | --- |
| docs/research/paper-01-experimental-design.md | e905bdfe631b54bfd4a870a67917b38265f1492648cbe062299b8b5b48f1ba0d |
| docs/research/paper-01-stage-minus-1-plan.md | fd04ac5f54f2d9c486b3df694c9a1e6b88fe850594a6c857921ca9c646ebe803 |
| research-instruments/paper01_stage_minus1/FREEZE_CANDIDATE_MANIFEST.json | 000f20ca33cd8e3d6777a5565cbcb673cf53b764dad424a2a3bb29c0870902a0 |
| research-instruments/paper01_stage_minus1/README.md | c1a9f8e6603c692d21ca8f4585abd9e39d5d33f79113ec6ef45dfbf8f8345e1f |
| research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md | eafaf51315c42885620a31c519ca2ffb6e3211ec2e1f81cb2efc7b0154231696 |
| research-instruments/paper01_stage_minus1/holdout_author_materials/materials_manifest.json | 261de59f0673120da9fb9d657de97475913102aa005f9937ae9c7de8a079e965 |
| research-instruments/paper01_stage_minus1/holdout_author_materials/protocol_extracts.md | b9db037cc8f8de0773bda5a66b7545979ce1bbb2dad43643b61ca4540ad71c24 |
| research-instruments/paper01_stage_minus1/paper01_static/__main__.py | 8b4da493b5f004a7f4ac58d59514e9b495fd4245207703a1e5a84fd2fc1459e1 |
| research-instruments/paper01_stage_minus1/paper01_static/acceptance.py | 858ca7f2f9f4838fa35b5c0ad0012103bd914b8593d16828cdf92eed362da7ef |
| research-instruments/paper01_stage_minus1/paper01_static/commands.py | 8a8665ea0fc7825e8179f195980adcf03fea290adbeeb3ed1190de0d11fe6f77 |
| research-instruments/paper01_stage_minus1/paper01_static/evidence.py | 6fb3d49e979f73712b7592d76a840934df159ddfbbe7998cb92a09b75670511a |
| research-instruments/paper01_stage_minus1/run_controlled.py | 63cc7ba92b74502db5fde58efcecb4865a52cfe4ddd2dd720d2773da0b0b9f66 |
| research-instruments/paper01_stage_minus1/tests/support.py | eb928ba21129b7d4803ca52b031000d2f143e160457b1d596315c5746eda92ec |
| research-instruments/paper01_stage_minus1/tests/test_instrument.py | 22af7f086b0386111b51c939aa568d093d26d0f56cdc449a2e3cf3d2e44cbb67 |
| research-instruments/paper01_stage_minus1/tests/test_o17.py | 67bdd430896ff2194846d8ba9cb7dc0233addc8e5bde1576a74d1532769711c1 |
| research-instruments/paper01_stage_minus1/tests/test_o18.py | 1d1a405a55c85ed6a9c48f4c30adec4018c22f0b34ad5284e1d6eb926a429a6a |
| research-instruments/paper01_stage_minus1/tests/test_o19.py | e9e05a76ae898f52e478011bb7bea60faa7ea841c0b12ac86f0545b680c2d68f |
| research-instruments/paper01_stage_minus1/tests/test_o20.py | 7003e708c59545a41e57ff1ec76893a1ad5c2f55e6f90e4e710d52543fa9e958 |

O20 is recorded verbatim at PROGRESS.md:1433; docs/research/paper-01-experimental-design.md:35 and :472; docs/research/paper-01-stage-minus-1-plan.md:33. Its derived verbatim author extract is holdout_author_materials/protocol_extracts.md:139. All preceding decision-record bytes are preserved.

Git status summary: 14 tracked modified files and five untracked new instrument files; no staged changes. HEAD remains 4e615f2b747aeda2d95f6747ac89afc547c2ca2b on main. All changes are uncommitted and unstaged. git diff --check passes. No git write, push, freeze, seal, holdout/panel authoring, blind-author session, runtime/Core/Docker or network execution occurred. Development-fixture mutants in temporary tests are not an acceptance panel.

OPEN ITEMS: separate operator review and a later freeze decision remain required. Approval, UTC timestamp and normal freeze commit/tree remain placeholders; candidate status remains draft_for_review_not_frozen. Later blind authoring, sealing and fresh acceptance require separate authorization and a clean checkout of the freeze commit. Existing scientific decisions, runtime enforcement/provisioning, Stage 0, Part II/Stage -1b and Phase 6 retain their previous unresolved or deferred status. No F1–F9 implementation finding remains open. No scientific result or instrument acceptance is claimed.

Packaging is the final authorized operation: delete only the specified previous top-level review-package patterns, then run /home/jeii/feina/create-bitcoin-village-review.sh unchanged (SHA-256 f87b4d99523d3af9fcd5c2a19ce43b4072cc176024480b2982e0519cbb25107f). Its own scans are the only sanctioned Gitleaks executions. This entry does not claim packaging already succeeded; deleted files, new ZIP/hash or any exact error are reported externally.

Slice 2R5 is READY_FOR_REVIEW. Nothing is frozen.


## Paper 1 Stage −1a slice 2R6 — O21, 2026-10-04

O21 — 2026-10-04. Freeze of slice 2R5 is declined. Approved: (1) the operator commits the reviewed slice-2R5 working tree as a non-frozen baseline (expected tree e51cb23a5e12a6da0ba636c66763f404d6892430); (2) slice 2R6, last pre-freeze corrections: a sanitized blind-author packet with only operative normative clauses (each with a provenance reference), the complete schema, coverage and rejection requirements, the panel allocation and current runner constraints, without decision records, review or development history or result claims, with regression checks; decisions from O21 on are recorded verbatim in PROGRESS.md and the protocol and plan, not in the author packet; a preregistered interpreter preservation and restoration procedure, with interpreter-identity status reported by the tests and conformance commands and enforced by the evidence command; documented disposable checkouts for evidence regeneration; a corrected validation summary; development evidence regenerated in a new 2r6 evidence leaf; (3) the operator locks python3.12 and python3.12-libs 3.12.14-1.fc44 with dnf versionlock from now until Paper 1 instrument acceptance. Observer, metric, public-export and rejection semantics, the 25 fixtures and all compute outputs stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or network execution is authorized.

STEP 0 PASS (verification only): branch main; HEAD 1b4a39181fb191071216ff9a7897da703ae6f8c2; HEAD^{tree} e51cb23a5e12a6da0ba636c66763f404d6892430; HEAD^ 4e615f2b747aeda2d95f6747ac89afc547c2ca2b; exact message "Paper 1 Stage -1a: reviewed slice 2R5 baseline (not frozen)". The index and git status --porcelain were empty. The operator baseline already existed. No Git write operation was performed.

F1 replaces decision-record extracts with operative scope, cohort, observer, metric and complete normative schema clauses. Every prose clause, table row and fenced grammar has a short source reference. Candidate-status prose is omitted from the schema delivery; every normative schema byte remains recoverable after removing provenance markup and blank lines. The packet contains no O21 record. The coverage brief removes verification claims while retaining all allocation, coverage, rejection, independent verification and adjudication requirements. Existing tests compare normative content, preserving exact schema and coverage-table checks.

F2 synchronizes the stated six-value environment, PATH=/usr/bin:/bin, registered flags, per-invocation cache prefix and startup/final audits. F3 documents operator preservation/restoration for both exact RPM versions, optional archives with SHA-256 fields, no repinning on mismatch and frozen-reproduction identity requirements. Tests and conformance report the comparison on stderr; test JSON summaries and content-addressed bundles retain it. Evidence refuses any mismatch before side effects. Acceptance enforcement remains unchanged. No package or versionlock operation was executed by this agent; the operator owns O21's host lock procedure.

F4 requires disposable evidence checkouts and explicitly gated candidate rewriting. Both working and committed manifests must be unapproved drafts, --pre-freeze-development must be supplied, and HEAD must equal the authorized O21 baseline. A later freeze commit refuses even if the candidate still retains draft placeholders. Tests/conformance remain available in later clean or disposable freeze checkouts; evidence never rewrites an acceptance checkout.

F5 corrects the candidate test count from 133 to 157 and replaces the stale aggregate fields with the two registered numerical digests. The only STORE constant points to the new 2r6 leaf; historical 2r5 bytes are untouched. Historical earlier progress counts remain dated history. Interpreter identity remains exactly the host-computed manifest identity, including source/native standard-library hashes.

An initial development trial found the F2 test parser consuming a sentence-ending period as part of PYTHONNOUSERSITE; its nested stale-cache suite exposed the same test-parser failure. That unsuccessful trial is not passing evidence. The parser was corrected, and the mocked tests-command regression now isolates ARTIFACTS/COLLECT so it cannot clear outer-suite witnesses. Twelve focused O21 regressions then passed. Final default/reverse validation and evidence regeneration are recorded below after completion.

Regression mapping (all names in tests/test_o21.py):

| Finding | Tests |
| --- | --- |
| F1 | test_F1_packet_rejects_decision_and_history_markers, test_F1_every_normative_clause_has_provenance, test_F1_complete_schema_and_material_pins |
| F2 | test_F2_brief_environment_flags_and_cache_controls |
| F3 | test_F3_tests_command_reports_mocked_identity_mismatch_in_bundle, test_F3_conformance_command_reports_mocked_identity_mismatch, test_F3_evidence_command_refuses_mocked_identity_mismatch, test_F3_direct_evidence_refuses_mismatch_before_receipts, test_F3_preservation_and_restoration_preregistered |
| F4 | test_F4_evidence_requires_explicit_development_rewrite, test_F4_committed_or_current_frozen_manifest_refuses |
| F5 | test_F5_new_evidence_leaf_and_summary |

Protected-file SHA-256, verified before editing:

| File | SHA-256 |
| --- | --- |
| notes/scientific-review-2026-09-30.md | 3d5d424db0a38eb6611aac527526ce6df060ca7fd6fab0f9d19c3914f024359a |
| notes/scientific-review-sources-2026-09-30.json | 49253bf30d38d1c2874c8970ea984174b62b1e06ff6e11d34f373179f4f4b505 |
| research-instruments/paper01_stage_minus1/paper01_static/observers.py | ca8a590ff6ede26a890a7fabe92b934cf69106b9dfc3d957e07222beb5260a2b |
| research-instruments/paper01_stage_minus1/paper01_static/metrics.py | 8989c94c2afb846713bc1c92c69616e59ce39d9b391782818e7b8852da512752 |

All 25 JSON fixtures are byte-identical to HEAD (read-only git show comparison). No observer, metric, public-export or rejection semantic file changed. The canonical conformance JSON already reproduces a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1; final evidence also recomputes both numerical invariants below.

Sanitized packet section list, full text:

protocol_extracts.md:

```text
# Normative protocol clauses for blind authoring
## Scope and permitted knowledge
## Treatment-invariant cohort
## Observer rules
## Metrics
## Complete normative schema
# Normative Paper 01 observer case schema v4
## Input and exact types
## Public history
## Independent truth
## Cohort structure and enrollment
## Observer annotations
## Reporting names and expectation grammar
## Metrics and comparison
## Bounded input and entry-point envelopes
## Controlled rejection and canonical precedence
```

coverage_and_rejection_contract.md:

```text
# Blind-author coverage, size and rejection-oracle contract
## Fixed allocation and focused coverage
## Twelve invalid invariant classes
## Coverage limits
## File layout and payloads
## Sealing, provenance and acceptance
## Acceptance-required coverage paths
## Normative invalid-family dispatch and identity sets
## Panel-file cap and worker transport
```

materials_manifest.json source-section labels and references, full list:

- Scope — Protocol §5
- Cohort — Protocol §10
- Observers — Protocol §12
- Metrics — Protocol §13
- Complete normative schema, excluding candidate status paragraph — SCHEMA v4
- rejection_contract.json — rejection_contract v2
- coverage_contract.json — coverage_contract v2
- Confirmed-history ordering — O14(1)
- Enrollment, panel allocation and adjudication — O16(2,4)
- Schema, rejection and isolated author access — O17(2–5)
- Input bounds and invariant-class allocation — O18(2–3)
- Runner transport and panel constraints — O19(2)
- Startup and bytecode-cache controls — O20(2)

F1 marker list (case-insensitive regular expressions), with the exact one-line justification from the test:

- `OPERATOR DECISION`: A decision-record heading exposes operator deliberations.
- `\bO\d+\s*[—–-]\s*\d{4}-\d{2}-\d{2}`: A dated O-number introduces a verbatim decision record.
- `\b(?:PROVISIONAL|OPEN) DECISION`: Decision-status labels disclose deliberation rather than operative clauses.
- `\badvisory\s*:`: Advisory dispositions identify review history.
- `\b(?:analyst|reviewer) (?:review|confirmation|agreement|disposition)`: Reviewer activity discloses development review history.
- `\b(?:NOT APPROVED|APPROVED WITH NON-BLOCKING OBSERVATIONS)`: These phrases are review dispositions.
- `\bfreeze (?:of .*? )?is declined`: Freeze-decline language is an operator disposition.
- `\bslice[- ]*2r?\d*`: Slice names disclose the implementation chronology.
- `\b(?:expected tree|non-frozen baseline|reviewed .*? working tree)`: Baseline descriptions expose development identities.
- `\b[0-9a-f]{40}\b`: A standalone Git object identity exposes a baseline; source SHA-256 pins remain allowed.
- `fix the bootstrap-only crash`: This phrase exposes a development defect diagnosis.
- `\b(?:development mutation witness|tested for exact equality)`: These phrases claim development verification results.
- `\b(?:tests?|conformance|witnesses?) (?:PASS|passed|results?|found)`: These phrases claim observed verification results.
- `\b(?:defect|correction|development) history`: Explicit retrospective history is excluded from the packet.

Modified/new frozen-file SHA-256 (final source bytes; manifest and PROGRESS self-hashes are reported separately after evidence generation):

| File | SHA-256 |
| --- | --- |
| docs/research/paper-01-experimental-design.md | da5749034eab170c6aac3a1d0d53dbac588c166016785f85c89569d4dec6d848 |
| docs/research/paper-01-stage-minus-1-plan.md | 56ba0806618ec9e2d3c91d06d12657ab39bc9023918a2f70abf3827d66d41060 |
| research-instruments/paper01_stage_minus1/README.md | 28ac053c032a7ea0507fd1f3869add01b59068366ea5a213c49818bc211d8ad1 |
| research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md | 9c5b4213e1ecba6ce446e0ab100d57bae169e9ecb3f5232f6e63f3c785c6c1bb |
| research-instruments/paper01_stage_minus1/holdout_author_materials/coverage_and_rejection_contract.md | 0dfa16b7330c30587ab45482208b4f5f7903121b4ad4485e40fb4200a4bd910b |
| research-instruments/paper01_stage_minus1/holdout_author_materials/materials_manifest.json | 6d72e0f50a1bd1719d585bd56c95ea07e9d4043c1f6757fef7d5b9083e579ba0 |
| research-instruments/paper01_stage_minus1/holdout_author_materials/protocol_extracts.md | f974253de49e43113c79c977f2df10888f20eb077abb6ae157a31e9398f0b71c |
| research-instruments/paper01_stage_minus1/paper01_static/commands.py | 90caea7366b9495568ed7813c19bc757f0934e020c7ca6a8fd3034519f603189 |
| research-instruments/paper01_stage_minus1/paper01_static/evidence.py | 23a6e763e14fc66a79f5cb7ad980e438a3c06d5675edc9aa978659efb3efe315 |
| research-instruments/paper01_stage_minus1/tests/support.py | 77a983873336bc9477a3f8ef24c29aa1a79fcac6c7fde9c1eb4fe32a0db41091 |
| research-instruments/paper01_stage_minus1/tests/test_o18.py | d29780580ed215af74f05194e34c8dda98dd14a4d05fe2e43a4cda39897ad861 |
| research-instruments/paper01_stage_minus1/tests/test_o19.py | c1000002dd63b9e87d32bf38c81ef5a31b1aabadd6e8eadca1c2c8a906d7e890 |
| research-instruments/paper01_stage_minus1/tests/test_o20.py | cecbd78940f55dd4b71f7a0bb6f33fbf6a216a95f9fea5384dfb746930389152 |
| research-instruments/paper01_stage_minus1/tests/test_o21.py | 6eff07605d588bc089eb93b6d095ae35a7bd2369ff97dbae30f88bdd129524fd |

The final default-order registered command passed 157 tests with zero failures, errors or skips in 582.291 seconds. Interpreter status: match, differing_fields={}. Its durable bundle verifies all 61 current frozen-source hashes and retains the comparison in summary.interpreter_identity. Reverse-order validation is reported below after completion. The pre-run /tmp scan returned no paper01 directories.

Final verification PASS: default and reverse registered commands each ran 157 tests with zero failures, errors and skips. Reverse elapsed time was 627.189 seconds. Both pre-run /tmp scans and the final scan found no paper01 directories. Expected draft/tamper refusal diagnostics come from synthetic negative tests and are not suite failures. All 61 frozen_scope hashes and 16 content-addressed evidence pins (including recorded sizes) verify against disk. Both bundles have exactly the current 61 source hashes and interpreter status match with no differing fields. Protected-file hashes still equal the preflight values, and all 25 fixtures remain byte-identical to HEAD.

| Module | Default | Reverse | Failures (each) | Errors (each) | Skips (each) |
| --- | ---: | ---: | ---: | ---: | ---: |
| tests.test_contracts | 39 | 39 | 0 | 0 | 0 |
| tests.test_instrument | 25 | 25 | 0 | 0 | 0 |
| tests.test_o17 | 27 | 27 | 0 | 0 | 0 |
| tests.test_o18 | 30 | 30 | 0 | 0 | 0 |
| tests.test_o19 | 12 | 12 | 0 | 0 | 0 |
| tests.test_o20 | 12 | 12 | 0 | 0 | 0 |
| tests.test_o21 | 12 | 12 | 0 | 0 | 0 |

Numerical invariants, regenerated by the registered evidence command:

- Concatenated canonical_json(compute(**remove_expectations(fixture))) for sorted 25 fixtures: 5cdd62d58ea0faef109b12083147a225d0474e3b5bf3295cd718281cc93ecac8.
- canonical_json(paper01_static.conformance.report()): a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1.

Registered conformance: 25 cases, zero mismatches, interpreter status match. Registered evidence: interpreter status match; generated only in a tempfile-owned disposable checkout, using a temporary .git text pointer for read-only baseline queries, then copied only the generated candidate manifest back. No write to the original .git or any Git write command occurred. The disposable checkout was removed on context exit. The candidate remains draft_for_review_not_frozen with placeholder freeze approval/time/commit/tree.

Evidence leaf listing, complete (/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r6/):

| File | Artifact | Bytes | SHA-256 | Pin status |
| --- | --- | ---: | --- | --- |
| 2025def98f7d1747a66a25fd77a46e654aea59581242bd084c8794c9b8c9c607.json | tests-default.json | 631 | 2025def98f7d1747a66a25fd77a46e654aea59581242bd084c8794c9b8c9c607 | pinned |
| 543d0764876dd5cbe6f3fac314a5f4215ff65db5681b1bfba00b22bc36b6427f.json | test-bundle-reverse.json | 93449 | 543d0764876dd5cbe6f3fac314a5f4215ff65db5681b1bfba00b22bc36b6427f | pinned |
| 688b5e182722a42a8baad3f72a439d76b1036db411a42155856af002792962a8.json | precedence.json | 256 | 688b5e182722a42a8baad3f72a439d76b1036db411a42155856af002792962a8 | pinned |
| 6fe69d96cf9c36a05bcc652641c4e801adbacbcb7af4d5e2efe6bdbe61edf31c.json | test-bundle-default.json | 93449 | 6fe69d96cf9c36a05bcc652641c4e801adbacbcb7af4d5e2efe6bdbe61edf31c | pinned |
| a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1.json | conformance.json | 3891 | a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1 | pinned |
| aa87fc43de2b474e49f999164b82772c17c66245e44361ad6ee0e75df73088ea.json | family-witnesses.json | 22655 | aa87fc43de2b474e49f999164b82772c17c66245e44361ad6ee0e75df73088ea | pinned |
| ad8aa8326baec9253a1b64236acb4a42e6fa1ea16c00caee40788de9589a1231.json | registry-static.json | 61 | ad8aa8326baec9253a1b64236acb4a42e6fa1ea16c00caee40788de9589a1231 | pinned |
| bfadd210c158fb85dbbc1413dea7c68e2a8d1e06850bf7b915bd1a70210699b3.json | tests-reverse.json | 631 | bfadd210c158fb85dbbc1413dea7c68e2a8d1e06850bf7b915bd1a70210699b3 | pinned |
| c22941ab552ceeeefda8da9a7af26991aeb0f16cca2b0446d0c57806499fa538.json | pointer-witnesses.json | 29401 | c22941ab552ceeeefda8da9a7af26991aeb0f16cca2b0446d0c57806499fa538 | pinned |
| c9ef58179158c304dfccd09265e58c6e0a201edcaf3a3a38c9f65e50ac79a4d6.json | byte-identity.json | 4701 | c9ef58179158c304dfccd09265e58c6e0a201edcaf3a3a38c9f65e50ac79a4d6 | pinned |
| cfa491caaca77dd5cc52d3a4b1b088e436dd2afeaa4d9028d61d155c41f364a2.json | registry-exercised.json | 204 | cfa491caaca77dd5cc52d3a4b1b088e436dd2afeaa4d9028d61d155c41f364a2 | pinned |
| d38fbc325bfb8a13a1a5d2eeeb862b46eeae0b4e2fd83c7295611adb3b506415.json | isolated-modules.json | 14713 | d38fbc325bfb8a13a1a5d2eeeb862b46eeae0b4e2fd83c7295611adb3b506415 | pinned |
| d3d54704e880efcb3aa1f26c4be4e1e456f7f559b335465d67a8daab04e2545e.json | interpreter-identity.json | 41 | d3d54704e880efcb3aa1f26c4be4e1e456f7f559b335465d67a8daab04e2545e | pinned |
| diagnostics.json | mutable receipt/diagnostic | 3892 | 0181948892c57af1dd10bf5e72a0b5166f0d51d9f063991fccd2f3910436a842 | unpinned |
| e1e76ca41a5a2771d35fc50b00794e2b89bc884c4908b169b67f7794cf5d84cf.json | adversarial.json | 16208 | e1e76ca41a5a2771d35fc50b00794e2b89bc884c4908b169b67f7794cf5d84cf | pinned |
| eb678c83afd319c370bc39cd766efaadc4e62d9d587511f12701bd5d49c6318a.json | numerical-invariants.json | 188 | eb678c83afd319c370bc39cd766efaadc4e62d9d587511f12701bd5d49c6318a | pinned |
| ecbbc901634950f5f7150674511948629438e37266f3563bd369e919ea467af8.json | startup-controls.json | 17287 | ecbbc901634950f5f7150674511948629438e37266f3563bd369e919ea467af8 | pinned |
| tests-default-receipt.json | mutable receipt/diagnostic | 232 | c687215be269bb55fd9fceca781635e6334082c375ea9308e3e60276d9206c58 | unpinned |
| tests-reverse-receipt.json | mutable receipt/diagnostic | 232 | 1355ab807ee7fc0ec621b1aa59b5129cebfdddc02d12ea6930d36a6568666436 | unpinned |

Total evidence-leaf size: **302,122 bytes**, below 256 MiB. No retained evidence is under /tmp. Historical 2r5 evidence was never opened for writing.

FREEZE_CANDIDATE_MANIFEST.json SHA-256: 76681606ec16f3f61e30b98afbc2b9c1996d03df400fa758fcaab05c465945e9. PROGRESS.md self-hash is reported in the final response after this append-only entry is complete. The preceding modified/new frozen-file inventory remains current; these two excluded files complete the changed-file inventory.

O21 verbatim locations: PROGRESS.md:1579; docs/research/paper-01-experimental-design.md:37 and :476; docs/research/paper-01-stage-minus-1-plan.md:35. No O21 decision text is in the author packet. Every preceding operator decision record and the original PROGRESS.md byte prefix are unchanged.

Git status --porcelain (complete):

```text
 M PROGRESS.md
 M docs/research/paper-01-experimental-design.md
 M docs/research/paper-01-stage-minus-1-plan.md
 M research-instruments/paper01_stage_minus1/FREEZE_CANDIDATE_MANIFEST.json
 M research-instruments/paper01_stage_minus1/README.md
 M research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md
 M research-instruments/paper01_stage_minus1/holdout_author_materials/coverage_and_rejection_contract.md
 M research-instruments/paper01_stage_minus1/holdout_author_materials/materials_manifest.json
 M research-instruments/paper01_stage_minus1/holdout_author_materials/protocol_extracts.md
 M research-instruments/paper01_stage_minus1/paper01_static/commands.py
 M research-instruments/paper01_stage_minus1/paper01_static/evidence.py
 M research-instruments/paper01_stage_minus1/tests/support.py
 M research-instruments/paper01_stage_minus1/tests/test_o18.py
 M research-instruments/paper01_stage_minus1/tests/test_o19.py
 M research-instruments/paper01_stage_minus1/tests/test_o20.py
?? research-instruments/paper01_stage_minus1/tests/test_o21.py
```

Git summary: 15 tracked modified files and one untracked new tests/test_o21.py; no staged changes. HEAD remains 1b4a39181fb191071216ff9a7897da703ae6f8c2 on main. All changes remain uncommitted and unstaged. No push, freeze, seal, panel/holdout authoring, blind-author session, runtime/Core/Docker, network access, package installation or download occurred.

OPEN ITEMS: separate operator review and a later freeze decision remain required. The operator maintains both O21 dnf versionlocks through instrument acceptance; no optional RPM archive is claimed. Later freeze/seal/blind authoring/acceptance, runtime enforcement/provisioning, Stage 0, Part II/Stage -1b and Phase 6 retain their previous unauthorized, unresolved or deferred status. No F1–F5 correction remains open. Packaging is the final authorized operation after this verification; deleted-package paths, new ZIP and checksum are reported separately.

Slice 2R6 is READY_FOR_REVIEW. Nothing is frozen.

## Paper 1 Stage −1a slice 2R7 — O22, 2026-10-04

O22 — 2026-10-04. Freeze of slice 2R6 is declined. Approved: (1) the operator commits the reviewed slice-2R6 working tree as a non-frozen baseline (expected tree d6a51718680ed63a021247c18caee077c07bc5d8); (2) slice 2R7, final pre-freeze corrections: the normative annotation-output vocabulary (every exact abstention reason, change rule, edge-rule tag and status string that goldens must reproduce, their precedence, and the applicability definitions) disclosed in the schema and the blind-author packet, with a regression that every compared literal is disclosed; weight-map membership defined as exactly the eligible actors, with the empty map permitted, and validation aligned, without changing observer or metric code; retrospective sentences removed from the schema and the packet, with regressions; the O21 records corrected to the exact approved text; a frozen-reproduction evidence mode that verifies the sealed freeze identity and writes only to an explicit external destination; registration of the operator-archived interpreter RPMs with SHA-256 and a preservation period through the end of Paper 1 review and reproduction; development evidence regenerated in a new 2r7 evidence leaf; (3) before the slice, the operator archives the exact python3.12 and python3.12-libs 3.12.14-1.fc44 RPMs in the durable evidence store and keeps the versionlock through the end of Paper 1 review and reproduction. Observer, metric, public-export and rejection semantics, the 25 fixtures and all compute outputs stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or developer network execution is authorized.

STEP 0 PASS (verification before changes): branch main; HEAD 7113a62acf7aa5099cea0da183f1455317551ddd; HEAD^{tree} d6a51718680ed63a021247c18caee077c07bc5d8; HEAD^ 1b4a39181fb191071216ff9a7897da703ae6f8c2; exact commit message "Paper 1 Stage -1a: reviewed slice 2R6 baseline (not frozen)"; empty index and empty git status --porcelain. Both archived interpreter RPMs existed and matched their supplied SHA-256 values. Python 3.12.14 executable/libpython matched the required identity. No Git write operation was performed.

F1 discloses the complete computed annotation/report literal vocabulary, abstention precedence, observer applicability and every compared-array ordering rule in the normative schema and packet. The regression resolves literals from observer/evaluator/metric code and all 25 supplied/computed fixtures; mention-only text and new literal branches, helper arguments, constructors and assignments do not satisfy the table. Alternate-cohort membership arrays explicitly retain supplied actor-address order.

F2 defines equal_actor_weights keys as exactly eligible_actors, permits the empty map and aligns contracts.py without changing metrics.py. Every other actor-keyed output map was checked: count/component/recovery/resolution/pair-set maps retain every applicable actor; bootstrap/receipt membership and subset maps use actors with nonempty subset membership. Mixed, empty and all-25 exact computed weight targets pass.

F3 removes retrospective corpus, unchanged-target and code-change-history sentences while preserving bounds and operative rules; marker regressions cover all examples. F4 corrects only the four O21 records to the approved text and records O22 verbatim at the same operator-document locations, never in the author packet.

F5 registers --frozen-reproduction with an explicit new absolute external destination. It reuses verify_record and assert_clean_freeze_checkout before writes, reads evidence pins from the sealed commit, regenerates both test bundles and every pinned object, compares exact object sets/SHA-256/sizes, and checks the checkout remains clean. It never rewrites the checkout or manifest. Synthetic temporary repositories use a read-only fake Git backend, exercising the real seal/record/clean-checkout gates without any Git write. Only expensive suite collection and small synthetic evidence generation are substituted in these regression tests; no real study freeze, seal, panel or blind-author session exists.

F6 registers both operator archives and their supplied provenance. Archives and both operator-maintained versionlocks are preserved through the end of Paper 1 review and reproduction. Restoration uses these verified archives on a disposable host, with no repinning; no package or versionlock operation was executed by this agent.

F7 uses one STORE constant for the new 2r7 leaf. Current host diagnostics: Linux-7.2.8-200.fc44.x86_64-x86_64-with-glibc2.43; kernel 7.2.8-200.fc44.x86_64. Historical 2r5/2r6 leaves, RPM archives, workspace-level PROGRESS.md/PROJECTS.md and unrelated files were not modified.

Final verification PASS: registered tests in default and reverse order each ran 174 tests with zero failures, errors and skips. Both pre-run /tmp scans and the final scan found no paper01 directories. Registered conformance reports 25 cases / 0 mismatches. The registered pre-freeze-development evidence command succeeded in a tempfile-owned disposable checkout; its verified manifest alone was copied back. Every one of the 62 frozen-scope hashes and 16 evidence pins, including sizes, verifies against disk. Both bundles match all current frozen-source hashes. Protected bytes and all 25 fixture JSON files remain identical to HEAD. Expected draft/tamper messages are synthetic negative-test diagnostics. Earlier passing bundles superseded by the strengthened regressions and ordering clause were removed only from this run's new leaf; the listed final evidence uses the current source snapshot.

Interpreter-identity status for both test orders, conformance and evidence: **match**, differing_fields={}.

Compute concatenation SHA-256: `5cdd62d58ea0faef109b12083147a225d0474e3b5bf3295cd718281cc93ecac8`.

Canonical conformance SHA-256: `a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1`.

Interpreter identity:

```json
{
  "implementation": "CPython",
  "version": "3.12.14",
  "executable_sha256": "3d585b127a6fc88525560c544348226a8d96a026672e399146d604d27dbb6658",
  "libpython_sha256": "5fc77810923339733798abd1e9c08bd41cf77b0872a7b5c5ef71acc651b3d197",
  "stdlib_py_digest": "072712f38048f36feeb5dd624ce5d3cc0df5985e8b6d978ebb7f41e4ec95df71",
  "stdlib_native_digest": "86dc261db8b63994de052806f0d92b8f6fb33cef5d96b0415145463dd8b79588",
  "system": "Linux",
  "machine": "x86_64"
}
```

### Test counts and F1–F7 regression mapping

| Module | Tests in each order | Failures | Errors | Skips |
| --- | ---: | ---: | ---: | ---: |
| tests.test_contracts | 39 | 0 | 0 | 0 |
| tests.test_instrument | 25 | 0 | 0 | 0 |
| tests.test_o17 | 27 | 0 | 0 | 0 |
| tests.test_o18 | 30 | 0 | 0 | 0 |
| tests.test_o19 | 12 | 0 | 0 | 0 |
| tests.test_o20 | 12 | 0 | 0 | 0 |
| tests.test_o21 | 12 | 0 | 0 | 0 |
| tests.test_o22 | 17 | 0 | 0 | 0 |
| TOTAL | 174 | 0 | 0 | 0 |

| Finding | tests/test_o22.py test names |
| --- | --- |
| F1 | `test_F1_every_emitted_literal_has_contract_table_entry`; `test_F1_new_literal_and_mention_only_refuse`; `test_F1_applicability_precedence_and_array_rules_disclosed` |
| F2 | `test_F2_mixed_eligibility_weight_membership`; `test_F2_zero_eligible_empty_weight_map_passes`; `test_F2_exact_computed_weights_and_other_actor_maps` |
| F3 | `test_F3_retrospective_markers_removed_and_detected` |
| F4 | `test_F4_O21_and_O22_records_exact` |
| F5 | `test_F5_reproduction_identical_pins_and_read_only_checkout`; `test_F5_dirty_checkout_refuses_before_output`; `test_F5_wrong_commit_refuses_before_output`; `test_F5_repository_destination_refuses`; `test_F5_bad_seal_refuses_before_output`; `test_F5_different_pin_refuses`; `test_F5_registered_command_routes_external_mode` |
| F6 | `test_F6_registered_archives_hashes_provenance_and_period` |
| F7 | `test_F7_evidence_leaf_diagnostics_and_baseline_registration` |

Additional existing O20/O21 regressions were updated for current status/leaf, the archive registration and the new baseline. Rejection dispatch witnesses: 96; single-violation pointer checks: 7013.

### Complete annotation-output contract as delivered in the packet


The following table defines the finite literal vocabulary of computed annotation and report values. Identifiers (addresses, actors, transaction IDs, outpoints and declared labels) are copied from validated inputs, and ratios use reduced Fraction strings. Golden comparison is literal; a well-formed alternative string is a mismatch rather than a new output value. <!-- Provenance: SCHEMA v4 -->

| Compared field | Exact literal | Production condition | <!-- Provenance: SCHEMA v4 -->
| --- | --- | --- |
| observer identity | `H_std` | Public CIOH plus the defined change predicate. | <!-- Provenance: SCHEMA v4 -->
| observer identity | `CIOH_only` | Public CIOH without change prediction. | <!-- Provenance: SCHEMA v4 -->
| observer identity | `ORACLE_OWN_OUTPUT` | CIOH plus independently verified payer-owned outputs. | <!-- Provenance: SCHEMA v4 -->
| freshness and output_freshness.status | `fresh` | Address has no strictly preceding output. | <!-- Provenance: SCHEMA v4 -->
| freshness and output_freshness.status | `seen` | Address has at least one strictly preceding output. | <!-- Provenance: SCHEMA v4 -->
| H_std.abstention_reason | `coinbase` | Coinbase; first precedence. | <!-- Provenance: SCHEMA v4 -->
| H_std.abstention_reason | `output_count_not_two` | Ordinary transaction with output count other than two; second precedence. | <!-- Provenance: SCHEMA v4 -->
| H_std.abstention_reason | `distinct_address_script_count_not_two` | Two outputs but other than two distinct address/script pairs; third precedence. | <!-- Provenance: SCHEMA v4 -->
| H_std.abstention_reason | `script_type_predicate_fails` | Two distinct pairs but at least one script type is not P2WPKH; fourth precedence. | <!-- Provenance: SCHEMA v4 -->
| H_std.abstention_reason | `both_outputs_fresh` | All previous gates pass and both outputs are fresh; fifth precedence. | <!-- Provenance: SCHEMA v4 -->
| H_std.abstention_reason | `zero_fresh_outputs` | All previous gates pass and neither output is fresh; fifth precedence, mutually exclusive with both_outputs_fresh. | <!-- Provenance: SCHEMA v4 -->
| H_std.abstention_reason | `output_equals_current_input_address_despite_exactly_one_fresh` | All previous gates pass, exactly one output is fresh, and either output address equals a current input address; sixth precedence. | <!-- Provenance: SCHEMA v4 -->
| CIOH_only.change_rule | `disabled` | Always; predicted_change is null. | <!-- Provenance: SCHEMA v4 -->
| ORACLE_OWN_OUTPUT.change_rule | `not_used` | Always; predicted_change is null. | <!-- Provenance: SCHEMA v4 -->
| union_edges rule | `CIOH` | Star edge from first distinct input address to each later distinct input address of an ordinary transaction. | <!-- Provenance: SCHEMA v4 -->
| union_edges rule | `change_prediction` | H_std passes all abstention gates; first distinct input address to the fresh output address. | <!-- Provenance: SCHEMA v4 -->
| union_edges rule | `verified_own_output` | Oracle verified output address differs from the first distinct input address and has not already produced an owned-output edge in this transaction. | <!-- Provenance: SCHEMA v4 -->
| metric null_reasons value | `undefined_denominator` | Ratio denominator is zero, including no eligible actors/pairs, no component headroom, empty B3 universe or no largest cluster; used for every otherwise undefined metric. | <!-- Provenance: SCHEMA v4 -->
| metric null_reasons value | `not_computed` | reporting.b3 is false: cohort B3 and both full-history B3 sections are null. Overrides the generic null reason. | <!-- Provenance: SCHEMA v4 -->
| metric null_reasons value | `not_applicable` | C_run in this structural instrument; change_prediction_count and change_prediction_coverage for CIOH_only and ORACLE_OWN_OUTPUT; null recovery values of an empty enrollment subset. Overrides the generic null reason. | <!-- Provenance: SCHEMA v4 -->
| alternate_cohorts.*.opportunity_status | `unreachable; development only; D10 eligibility unresolved` | Every declared arithmetic alternate-cohort report; this literal is an output label, not an authoring-history claim. | <!-- Provenance: SCHEMA v4 -->
| H_std_common_cohort_comparison.definition | `Final linkage evaluated on H_std baseline eligible pairs; includes pairs already linked by a compared observer at baseline. Separate observer-incremental count is also retained.` | Always in the common-cohort comparison report. | <!-- Provenance: SCHEMA v4 -->
| validation.level | `structural_ownership` | Valid arbitrary_set_arithmetic cohort. | <!-- Provenance: SCHEMA v4 -->
| validation.level | `protocol_enrollment` | Valid protocol_enrollment cohort, after certification. | <!-- Provenance: SCHEMA v4 -->

H_std applicable is true exactly when a change prediction is emitted; then predicted_change is the fresh output address and abstention_reason is null. Otherwise applicable is false, predicted_change is null and the first matching abstention reason in the precedence above is emitted. CIOH_only applicable is bool(cioh): true exactly when there are at least two distinct input addresses on an ordinary transaction. ORACLE_OWN_OUTPUT applicable is bool(cioh or verified_payer_owned_outpoints): a verified output suffices even if every proposed own-output edge is suppressed or deduplicated. Coinbase has no CIOH or owned-output merges and all three applicability flags are false. Applicability coverage counts these flags on ordinary transactions only; H_std change_prediction_count equals its applicable count. <!-- Provenance: SCHEMA v4 -->

Compared arrays use these rules: output_freshness follows output/vout order; each prior_outputs array and each strictly_preceding_output_evidence value follows confirmed transaction order then output/vout order. Distinct input addresses retain first occurrence in input order. union_edges lists the CIOH star in that order, followed by the H_std change edge or Oracle owned-output edges in output order; redundant closure edges remain. verified_payer_owned_outpoints, local suppressed_identity_edges and local deduplicated_own_output_edges follow output order; report-level suppressed/deduplicated triples concatenate transaction order then output order, with triples [first input address, output address, outpoint]. Identity suppression precedes duplicate suppression. All address universes, conceptual_singletons, namespace arrays, receipt_completed_before_t0, precommitted_future_receipts_at_t0, subset addresses and eligible_actors are lexical. Each eligible_pair_sets actor array enumerates combinations of lexically sorted addresses, excluding baseline-linked pairs. Each closure_pairs true/false array filters the combinations of all lexically sorted cohort addresses without reordering; pair members are lexical. Partition members and groups are emitted lexically but compare as sets of sets. Bootstrap/receipt membership address arrays are lexical. The alternate_cohorts.*.cohort actor-address arrays copy the supplied actor-address order exactly. Input block, transaction, input, output, receipt, purpose and explanatory arrays retain supplied order under their input grammar; object member order has no comparison significance. Every remaining compared array contains input identifiers under one of these rules; no unspecified array ordering is permitted. <!-- Provenance: SCHEMA v4 -->

### Protected bytes and fixture identities

| Protected file | SHA-256 |
| --- | --- |
| notes/scientific-review-2026-09-30.md | `3d5d424db0a38eb6611aac527526ce6df060ca7fd6fab0f9d19c3914f024359a` |
| notes/scientific-review-sources-2026-09-30.json | `49253bf30d38d1c2874c8970ea984174b62b1e06ff6e11d34f373179f4f4b505` |
| research-instruments/paper01_stage_minus1/paper01_static/metrics.py | `8989c94c2afb846713bc1c92c69616e59ce39d9b391782818e7b8852da512752` |
| research-instruments/paper01_stage_minus1/paper01_static/observers.py | `ca8a590ff6ede26a890a7fabe92b934cf69106b9dfc3d957e07222beb5260a2b` |

All 25 fixtures are byte-identical to HEAD:

| Fixture | SHA-256 |
| --- | --- |
| 01_same_owner_cospend.json | `5296f1684c80f5ca4bdaf59489891fcd14909881ac34a3862db422ac6dd5a47e` |
| 02_separate_owners.json | `2533684c8ec6cd106e1a61f4d765d264d0d33f36781a01998dab97d98da0f099` |
| 03_two_fresh_outputs.json | `8c468286fdd0a548cdc0c533205cfc56c7d4418e0f710269463f126d2bc384cf` |
| 04_fresh_change_reused_recipient.json | `9c2a7a9c322a64d1e3ab546d367cdf54e911af6fb77e16783c3fe8b25b65c245` |
| 05_fresh_recipient_reused_change.json | `ecb7086308d83d73bac40f085aca1f6f4361d9c4afd16b61035af5956465e865` |
| 06_change_to_input_address.json | `dacbc8b8f579b1eac067d723997ddd0c01f1a6b6ad5f599cec6c2047c4dbaa3c` |
| 07_no_change.json | `69948f51a3591cebe3daf9da8b3c322cc0ec2a92cd1ba41573286352bb9b04df` |
| 08_extra_owned_outputs.json | `f9fc91a3bc8d38b5256e015cd8b07bb6da31a72cbb973c33f381db7042bcf595` |
| 09_three_outputs_two_owned_same_address.json | `448e91b03f611a93ff7c7010e8a160fd34144f7957ad5e4d9bfcbb6f4f6ba6d6` |
| 10_delayed_change_cospend.json | `e58d193563cb94e97f50883dbe1af20865dfc70f4bb465c515bda10c5203b503` |
| 11_transitive_false_merge.json | `64e3016e47192813e107d8b573e2ab6a993e4f4d6eec68c05c44e3823cb1cc73` |
| 12_technical_source_bootstrap.json | `9779546647bd2e9c0c6796bd0c0e11d8e51bf9bc38ef328788b2e8bfcca41423` |
| 13_empty_unreachable_pairs.json | `51bb31ee442f557e53bf2c772a86677a8fd77872d224e7338499e6603a37a306` |
| 14_no_predictions.json | `73f2bc3642f71175b340c814d54c19fcae24a00188d98e98e5a2bdaa51b0590d` |
| 15_saturation.json | `fec18c6c4a8af258a2be021f4f8ef3ee64f0388ac6fe4a87c361a10e77ba4716` |
| 16_same_block_reuse.json | `1e9846371cd5f80f7745c11b4b82a4e5300bde8ed7a30d0d33d5afad1995dfb8` |
| 17_same_block_chained_spend.json | `9a8c2b842070e0a80b909b0d2c58a6442463e500fae0f69bd31a01f00c15d7c5` |
| 18_macro_versus_pooled.json | `805562ac77b0a711d6ed6abb6af20f393dc2cba8e5743c20c9a66ebc31b1a63b` |
| 19_observer_baseline_exclusions.json | `16e35e75b8d0b7fbcc628e6c5ea994e177fb6467216e73f672735cc57c5b5e64` |
| 20_script_type_gate.json | `71d2e24198a6b7e056ff3f7a22b74b71258c431db40c01a13092edbb3ea6fa8e` |
| 21_duplicate_output_address.json | `99e94dd4fbad16fae2961a054e06d74677f7b15cd57a9b85c20c6aaf53b7737b` |
| 22_zero_fresh_outputs.json | `8c3260952e449d54a326edda5c618ea61836a4ce7ddc756ef453b2c0f418ba6a` |
| 23_distinct_input_star.json | `49a4efaa70e192a13f003f5cf59bc72f42fe1fd17c52b97fc7b8916a2b6be9d5` |
| 24_noncohort_connector.json | `e7f2d6bc18eb4aafe6f1d41948c466bc0d590f66f4af037222767890dc340d1a` |
| 25_protocol_enrollment.json | `c93e4bfac7fc4eabcd232eba56cc5115e0f63952a331f1d3e32032cf3a473c20` |

### Interpreter archives

Provenance: Verified by the orchestrator 2026-10-04: Fedora Koji signed copies (key 6d9f90a6); rpm -K digests and signatures OK; SHA256HEADER equal to the installed packages; rpm --dump file lists identical; extracted /usr/bin/python3.12 and libpython3.12.so.1.0 match the manifest identity. SHA256SUMS is alongside the RPMs. The operator archives and maintains both RPMs and versionlocks through the end of Paper 1 review and reproduction.

| Package NEVRA | Durable path | SHA-256 |
| --- | --- | --- |
| python3.12-3.12.14-1.fc44.x86_64 | /home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/python3.12-3.12.14-1.fc44.x86_64.rpm | `93e6c00596cdb5fb19747d80382a34039ff7bdf64c342175e248f51661d3531c` |
| python3.12-libs-3.12.14-1.fc44.x86_64 | /home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/python3.12-libs-3.12.14-1.fc44.x86_64.rpm | `eac23f6d96051e1c41ad72e332e5a58a43590ec6259248b794ef46ced28f8b59` |

### Changed/new file inventory

| File | SHA-256 |
| --- | --- |
| PROGRESS.md | Final SHA-256 reported in the task response after this append; a self-containing digest is not embedded here. |
| docs/research/paper-01-experimental-design.md | `d9471de8647c1ba7609a6af362da31277b9756f515f129f67b1f12254b1e2e54` |
| docs/research/paper-01-stage-minus-1-plan.md | `916c95d1d3712d344620b5735f4eeb24e6a2ddb97b8f9207aa7a746ab97ca043` |
| research-instruments/paper01_stage_minus1/FREEZE_CANDIDATE_MANIFEST.json | `5f984cb9cd2d02d27c021a44b9360b03ff42a9a03022f01dd7f0083baba0eb41` |
| research-instruments/paper01_stage_minus1/README.md | `f3eda32ee7e159a01168001bcce82100a6a3d15957b88e55c66f745881c9761c` |
| research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md | `ef8c029d8e41253e7da0bbd7fe2ebae8c8083166e9a883988c7050d81d6d1c69` |
| research-instruments/paper01_stage_minus1/holdout_author_materials/materials_manifest.json | `509b5d34395a480cc039ace047dd41bc0947e164b3dd82fdc145424ed1317578` |
| research-instruments/paper01_stage_minus1/holdout_author_materials/protocol_extracts.md | `d1e82cc45a4f8fa1f7f554d6f11fa5bc232546390ba2a81d3b415c8881e1ff33` |
| research-instruments/paper01_stage_minus1/paper01_static/commands.py | `2fd4c495ba00fa15a776fde82f0a1c98a3979a1d89a373ef9b9fb85522d24210` |
| research-instruments/paper01_stage_minus1/paper01_static/contracts.py | `0719f20482223f431110fa6b0ee4b1b4e9e28473c0f29aa11b70d009ac35c393` |
| research-instruments/paper01_stage_minus1/paper01_static/evidence.py | `fd488ed04569dfaa6b5aa4227390af888d19374c3d4baebcc4a1961751a6557b` |
| research-instruments/paper01_stage_minus1/tests/test_o20.py | `6d40a265013c27a1c4406860d509cab3da50e5c2be78f1d026e8c8217fcb50dd` |
| research-instruments/paper01_stage_minus1/tests/test_o21.py | `8b0f90a63df2966b6ba2a6040c52c1b173fda0191d3eaef382392968e0317689` |
| research-instruments/paper01_stage_minus1/tests/test_o22.py | `a36ceb194ecd246b689c7a698c439f430afb1b2529b7c509b770491b602397dd` |

### Complete 2r7 evidence-leaf listing

Leaf: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r7/`.

| File | Evidence name | Size (bytes) | SHA-256 | Pin status |
| --- | --- | ---: | --- | --- |
| 1d290c27f44acb3e0b9bd46fc286acb06658293bb9ecc26710d23b999c504685.json | isolated-modules.json | 14713 | `1d290c27f44acb3e0b9bd46fc286acb06658293bb9ecc26710d23b999c504685` | pinned |
| 3f7dcd31e1ce67c8802e3674b97d2c130c09335a7548bf05bcaad3efc1df6f3e.json | test-bundle-default.json | 93644 | `3f7dcd31e1ce67c8802e3674b97d2c130c09335a7548bf05bcaad3efc1df6f3e` | pinned |
| 52cd5ce3114ae7287246571b57e7e4393e222a3cde577b49a675e64eb75bf8d9.json | test-bundle-reverse.json | 93644 | `52cd5ce3114ae7287246571b57e7e4393e222a3cde577b49a675e64eb75bf8d9` | pinned |
| 688b5e182722a42a8baad3f72a439d76b1036db411a42155856af002792962a8.json | precedence.json | 256 | `688b5e182722a42a8baad3f72a439d76b1036db411a42155856af002792962a8` | pinned |
| 72caf65477e967dbf01a12488fe649c4dee669418140c645a27353062cb000f1.json | startup-controls.json | 17696 | `72caf65477e967dbf01a12488fe649c4dee669418140c645a27353062cb000f1` | pinned |
| 750dcb7d732a048f2e5a28ef8ee9de512cab6f64d24aa9215cfd9392efacc7a6.json | tests-default.json | 697 | `750dcb7d732a048f2e5a28ef8ee9de512cab6f64d24aa9215cfd9392efacc7a6` | pinned |
| 8524b7626c00fa0a65e9462914c0c5b49c2f89818189c3acfef32bad6703ef3f.json | tests-reverse.json | 697 | `8524b7626c00fa0a65e9462914c0c5b49c2f89818189c3acfef32bad6703ef3f` | pinned |
| a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1.json | conformance.json | 3891 | `a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1` | pinned |
| aa87fc43de2b474e49f999164b82772c17c66245e44361ad6ee0e75df73088ea.json | family-witnesses.json | 22655 | `aa87fc43de2b474e49f999164b82772c17c66245e44361ad6ee0e75df73088ea` | pinned |
| ad8aa8326baec9253a1b64236acb4a42e6fa1ea16c00caee40788de9589a1231.json | registry-static.json | 61 | `ad8aa8326baec9253a1b64236acb4a42e6fa1ea16c00caee40788de9589a1231` | pinned |
| c22941ab552ceeeefda8da9a7af26991aeb0f16cca2b0446d0c57806499fa538.json | pointer-witnesses.json | 29401 | `c22941ab552ceeeefda8da9a7af26991aeb0f16cca2b0446d0c57806499fa538` | pinned |
| c9ef58179158c304dfccd09265e58c6e0a201edcaf3a3a38c9f65e50ac79a4d6.json | byte-identity.json | 4701 | `c9ef58179158c304dfccd09265e58c6e0a201edcaf3a3a38c9f65e50ac79a4d6` | pinned |
| cfa491caaca77dd5cc52d3a4b1b088e436dd2afeaa4d9028d61d155c41f364a2.json | registry-exercised.json | 204 | `cfa491caaca77dd5cc52d3a4b1b088e436dd2afeaa4d9028d61d155c41f364a2` | pinned |
| d3d54704e880efcb3aa1f26c4be4e1e456f7f559b335465d67a8daab04e2545e.json | interpreter-identity.json | 41 | `d3d54704e880efcb3aa1f26c4be4e1e456f7f559b335465d67a8daab04e2545e` | pinned |
| diagnostics.json | receipt/diagnostic | 3886 | `a780af1a58c1c9fbe6aa72fc2692134a9336db65ea44a2ebb0fb619f5ed88425` | unpinned |
| e1e76ca41a5a2771d35fc50b00794e2b89bc884c4908b169b67f7794cf5d84cf.json | adversarial.json | 16208 | `e1e76ca41a5a2771d35fc50b00794e2b89bc884c4908b169b67f7794cf5d84cf` | pinned |
| eb678c83afd319c370bc39cd766efaadc4e62d9d587511f12701bd5d49c6318a.json | numerical-invariants.json | 188 | `eb678c83afd319c370bc39cd766efaadc4e62d9d587511f12701bd5d49c6318a` | pinned |
| tests-default-receipt.json | receipt/diagnostic | 232 | `0b9ad8d8da11975714adf4948d9ba7604d84011ec6c306932ff1c58da8b23628` | unpinned |
| tests-reverse-receipt.json | receipt/diagnostic | 232 | `173710c57e5995e54fd91ffdd75344b78ede8ff5229192140babce749ea9fa5c` | unpinned |

Total leaf size: **303,047 bytes**, below 256 MiB. Receipts and diagnostics are explicitly unpinned; their final hashes above describe observed bytes.

### Exact decision records

Line SHA-256 values use UTF-8 logical line bytes, excluding the LF terminator. Each O21/O22 row was checked against the exact test-embedded approved string.

| Record | Location | Line SHA-256 |
| --- | --- | --- |
| O21 | PROGRESS.md:1579 | `89a9c60f17104aaba465e03580348eb694bd01de2e4c55c7a4ef6b19883ca04a` |
| O22 | PROGRESS.md:1783 | `9d8c81ad4639dc53c37b0276791c3783b015ee34782b6999ec535543e5b6eb25` |
| O21 | docs/research/paper-01-experimental-design.md:37 | `89a9c60f17104aaba465e03580348eb694bd01de2e4c55c7a4ef6b19883ca04a` |
| O22 | docs/research/paper-01-experimental-design.md:39 | `9d8c81ad4639dc53c37b0276791c3783b015ee34782b6999ec535543e5b6eb25` |
| O21 | docs/research/paper-01-experimental-design.md:478 | `89a9c60f17104aaba465e03580348eb694bd01de2e4c55c7a4ef6b19883ca04a` |
| O22 | docs/research/paper-01-experimental-design.md:480 | `9d8c81ad4639dc53c37b0276791c3783b015ee34782b6999ec535543e5b6eb25` |
| O21 | docs/research/paper-01-stage-minus-1-plan.md:35 | `89a9c60f17104aaba465e03580348eb694bd01de2e4c55c7a4ef6b19883ca04a` |
| O22 | docs/research/paper-01-stage-minus-1-plan.md:37 | `9d8c81ad4639dc53c37b0276791c3783b015ee34782b6999ec535543e5b6eb25` |

### Git state and open items

git status --porcelain summary: 13 modified tracked files and one new untracked test file; all unstaged, none committed. HEAD/branch and the empty index remain unchanged.

```text
 M PROGRESS.md
 M docs/research/paper-01-experimental-design.md
 M docs/research/paper-01-stage-minus-1-plan.md
 M research-instruments/paper01_stage_minus1/FREEZE_CANDIDATE_MANIFEST.json
 M research-instruments/paper01_stage_minus1/README.md
 M research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md
 M research-instruments/paper01_stage_minus1/holdout_author_materials/materials_manifest.json
 M research-instruments/paper01_stage_minus1/holdout_author_materials/protocol_extracts.md
 M research-instruments/paper01_stage_minus1/paper01_static/commands.py
 M research-instruments/paper01_stage_minus1/paper01_static/contracts.py
 M research-instruments/paper01_stage_minus1/paper01_static/evidence.py
 M research-instruments/paper01_stage_minus1/tests/test_o20.py
 M research-instruments/paper01_stage_minus1/tests/test_o21.py
?? research-instruments/paper01_stage_minus1/tests/test_o22.py
```

OPEN ITEMS: separate operator review and a later freeze decision remain required; the operator preserves both archived RPMs and versionlocks through the end of Paper 1 review and reproduction. Freeze/seal, blind authoring/acceptance, runtime enforcement/provisioning, Core/Docker/network execution, Stage 0, Part II/Stage -1b and Phase 6 retain their prior unauthorized, unresolved or deferred status; D10 eligibility remains unresolved as disclosed. No F1–F7 correction remains open. Packaging is the final authorized operation after these checks; deleted packages, the new ZIP and its SHA-256 are reported in the task response.

Slice 2R7 is READY_FOR_REVIEW. Nothing is frozen.


## Paper 1 Stage −1a slice 2R8 — O23, 2026-10-05

O23 — 2026-10-05. Freeze of slice 2R7 is declined. Approved: (1) the operator commits the reviewed slice-2R7 working tree as a non-frozen baseline (expected tree 0adf13c53614dbccb1cab117ee12a0167f2f4ba4); (2) slice 2R8, last pre-freeze corrections: path-independent startup-control evidence so that the frozen-reproduction mode reproduces every pinned evidence object, demonstrated by a full unmocked frozen reproduction in a temporary freeze clone; acceptance requiring the external record, the frozen candidate pin and the live interpreter identity to agree; the candidate decision field updated; the runtime dependency set of the pinned interpreter registered together with its archived dependency RPMs; development evidence regenerated in a new 2r8 evidence leaf; (3) before the slice, the orchestrator archives and verifies the exact installed runtime dependency RPMs from Fedora Koji. Observer, metric, public-export and rejection semantics, the 25 fixtures and all compute outputs stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or developer network execution is authorized.
O24 — 2026-10-05. The slice-2R8 developer run under O23 was interrupted by the model provider ("Selected model is at capacity") during the full frozen reproduction, before its final report and packaging; its uncommitted work remains in the project working tree. Approved: one completion run of slice 2R8 on that working tree, with no new corrections: record this decision, verify the interrupted state, rerun both registered test orders, conformance and the pre-freeze development evidence into the existing 2r8 leaf, perform the full unmocked frozen reproduction in a new temporary freeze clone, report and package. The candidate decision field stays O23. Observer, metric, public-export and rejection semantics, the 25 fixtures and all compute outputs stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or developer network execution is authorized.
O25 — 2026-10-05. The O24 completion run stopped before running any test because its task text required both that no paper01 directory exist under /tmp and that the earlier run's leftover temporary freeze clone /tmp/tmpp5fmkr86, which contains such directories, be left untouched; it had only recorded O24 and refreshed the hashes that depend on it. Approved: that leftover is archived outside /tmp (gzip tar SHA-256 2adf869b5d5f923aea880a22dbdfee2b47d92afccf9cce2c866041b001ca405d) and removed; then one further completion run of slice 2R8 on the same working tree, with no new corrections, records this decision and performs the remaining O24 steps unchanged. The candidate decision field stays O23. Observer, metric, public-export and rejection semantics, the 25 fixtures and all compute outputs stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or developer network execution is authorized.
O26 — 2026-10-05. The O25 completion run stopped at its first step without changing anything, because its task text required a search of the whole /tmp tree, and the developer cannot read root-owned /tmp/systemd-private-* directories or the Codex sandbox's own /tmp/codex-daemon-* directory. Approved: record O25 and this decision; then one further completion run of slice 2R8 on the same working tree, with no new corrections, in which the clean-/tmp check passes when no directory with paper01 in its name is found and the only unreadable entries are root-owned /tmp/systemd-private-* directories and /tmp/codex-daemon-* directories owned by the invoking user; it performs the remaining O24 steps unchanged. The candidate decision field stays O23. Observer, metric, public-export and rejection semantics, the 25 fixtures and all compute outputs stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or developer network execution is authorized.
O27 — 2026-10-05. The O26 completion run stopped at its first step without changing anything, because inside the developer sandbox the root-owned /tmp/systemd-private-* directories appear as owned by UID 65534, so O26's ownership condition could not be verified. Correction to O25: the O24 completion run did start the default test run after its failed precondition and interrupted it (exit 130); no result of that partial run is used. Approved: record O25, O26 and this decision; then one further completion run of slice 2R8 on the same working tree, with no new corrections, whose preconditions and clean-/tmp checks are fixed scripts supplied in the task text, generated from a structured contract and executed by the orchestrator inside the developer's sandbox before launch; the clean-/tmp check also runs after each test order and after the reproduction cleanup. The run performs the remaining O24 steps unchanged. The candidate decision field stays O23. Observer, metric, public-export and rejection semantics, the 25 fixtures and all compute outputs stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or developer network execution is authorized; the scratch commit in a temporary clone and the synthetic record used only to demonstrate frozen reproduction are neither a freeze nor a seal.
O28 — 2026-10-05. Slice 2R8 is accepted as reviewed (review ZIP SHA-256 150f04db11d00fe5f7cdf8763919046c780f39cb22027c3664ca807769354d4a; working-tree tree 5959c06677dc77ea2f9a29fc021b9afbc13ac003). Approved, in this order, each step stopping on any failure: (1) the orchestrator downloads from Fedora Koji, verifies (signature, header digest equal to the installed package, file list) and stores read-only the remaining installed RPM requirement closure of python3.12 (43 packages, with glibc-minimal-langpack in place of glibc-all-langpacks), and demonstrates an offline restoration from the archived packages alone: interpreter identity equal to the candidate pin, both registered test orders, conformance and frozen reproduction; (2) the operator makes the freeze commit and the external record with runs/freeze-O28/operator-freeze.sh and keeps the record hash outside this computer; (3) the operator runs runs/freeze-O28/operator-reproduce.sh, a full frozen reproduction from a standalone clone, which must pass before any blind authoring; (4) the extended preservation closure, the restoration demonstration and a correction of the python-pip-wheel sentence in the candidate's dependency derivation are registered in a post-freeze addendum in the next documents-only slice, and this decision is recorded verbatim in PROGRESS.md and in that addendum. Observer, metric, public-export and rejection semantics stay frozen. Blind authoring, panel sealing, acceptance, runtime, Core, Docker and paid model calls remain unauthorized.
O29 — 2026-10-05. The O28 step-1 restoration demonstration stopped: from the archived packages alone the interpreter identity differed from the candidate pin, because the pinned standard-library digests include the 146 files of python3.12-tkinter-3.12.14-1.fc44 (same source build as python3.12), which was not archived; with those files added the identity matched exactly. The registered commands also need git, which is outside the python3.12 closure. Approved: the orchestrator additionally downloads from Fedora Koji, verifies in the same way and stores read-only python3.12-tkinter-3.12.14-1.fc44.x86_64 and git-core-2.55.0-1.fc44.x86_64, without their remaining RPM requirements (graphical and network functions the instrument does not use, listed in the addendum), and completes the offline restoration demonstration by extracting the archived packages into an isolated root: interpreter identity equal to the candidate pin, both registered test orders, conformance and frozen reproduction. O28 steps 2–4 follow unchanged; the addendum also records this decision and the extraction-based restoration procedure.
O30 — 2026-10-05. Option A. Freeze O28 steps 2–4 are held. The operator commits the reviewed 2R8 working tree (full tree 5959c06677dc77ea2f9a29fc021b9afbc13ac003) as a normal baseline commit, not a freeze. A pre-freeze slice 2R9 makes the author-facing normative text determinate for findings 019-1 to 019-8 and the rejection corners listed in runs/019-spec-gaps/comparison.md. It describes current instrument behaviour where that is scientifically neutral, and corrects in code only defects for which no valid golden or oracle can exist (at least 019-7), each with a regression test and regenerated development evidence. The developer prompt is presented separately with its contract and preflight PASS. The archived interpreter RPMs and the O29 restoration procedure remain valid.
O31 — 2026-10-06. Approved: one developer run of pre-freeze slice 2R9 under O30, on the reviewed 2R8 baseline commit 049bdcd2bdb02b6e4a0c9a6b5e0edb0317f9cba5. The determinate derivation rules reviewed in 020, 020b and 020c (with the corrections from 020c and 021 folded in) are added verbatim to SCHEMA.md and to the blind author's protocol extracts, and the earlier sentences they contradict are amended, including the zero-link-coverage sentence of the protocol's metric clause and its extract. The code changes are limited to the following target serialization, validation and comparison corrections: shared full-history alias null reasons; the H_std prediction-coverage reason and the actor-map reason policy; completeness of registered enrollment subsets; target grammar, null-reason policies and partition comparison selected by structural position, never by the spelling of an identifier; the optional computed metric counts and Oracle annotation arrays; and the structural role of addresses. Each correction has a regression test. The compute and conformance digests change to f73f8d89ff76ddb14ca154e2a797d843b7c25b839ec3480812a00b5753128643 and 35ea700df8da134b871116a901ac9bde1fe05fb2fe873b0413bde60918add200, by the shared-alias null reasons only. Development evidence is regenerated in a new 2r9 leaf, and O28, O29, O30 and this decision are recorded. Observer inference, metric formulas, public export, the rejection taxonomy and the 25 fixtures stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or developer network execution is authorized; the scratch commit in a temporary clone and the synthetic record used only to demonstrate frozen reproduction are neither a freeze nor a seal.
O32 — 2026-10-06. Approved: one completion run of pre-freeze slice 2R9 under O30 and O31, from the state left by the stopped O31 run (HEAD 049bdcd2bdb02b6e4a0c9a6b5e0edb0317f9cba5 with the 18 applied O31 edits and the untracked tests/test_o30.py), with the amendments reviewed after the stop: determinate derivation rules R10 (actor-key sets at the case-contract stage) and R11 (ordinary report objects) and the amended R6 are added to SCHEMA.md and to the blind author's protocol extracts, the earlier sentences they refine are amended, and the coverage contract states the resulting precedence dependencies; a declared checkpoint name that is not built-in and lacks the _partitions suffix is validated as an ordinary report object whatever its spelling; the worker transport-header cap becomes 4 MiB (4194304 bytes), the strict-JSON bound the worker applies to the header, and the coverage contract, README.md, the candidate manifest and the author-materials manifest are updated accordingly; tests/test_o30.py receives the corrected and added regression tests, and tests/test_o19.py and tests/test_o20.py are adapted to the new cap. The compute and conformance digests stay f73f8d89ff76ddb14ca154e2a797d843b7c25b839ec3480812a00b5753128643 and 35ea700df8da134b871116a901ac9bde1fe05fb2fe873b0413bde60918add200. The stopped run's o31- reports in the 2r9 evidence leaf are preserved, development evidence is completed in that leaf, and this decision is recorded after O31. Observer inference, metric formulas, public export, the rejection taxonomy and the 25 fixtures stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or developer network execution is authorized; the scratch commit in a temporary clone and the synthetic record used only to demonstrate frozen reproduction are neither a freeze nor a seal.
O33 — 2026-10-07. The O32 completion run stopped at its first step without changing any repository file, because a systemd service directory created after its task contract was built (/tmp/systemd-private-30f9b88c6cc3496aa6ef15e2ddb5faf3-systemd-hostnamed.service-bQ7R8J) was not on the exact list of unreadable /tmp entries that its clean-/tmp check accepted; it left five o32- report files in the 2r9 evidence leaf. Approved: record O32 and this decision, in that order, directly after the O31 record; then one further completion run of slice 2R9 with the O32 scope and amendments unchanged, in which the clean-/tmp check (version 4) accepts an unreadable /tmp entry only when it is the invoking user's /tmp/codex-daemon-<uid> directory, listed exactly, or a directory named /tmp/systemd-private-<32 hex digits>-<unit> that is not a symbolic link, has mode 0700, has owner and group either root or the overflow identity 65534 under which root and every user other than the developer appear inside the developer sandbox (accepted only while that identity is unmapped there), and is not owned by the checking user. The two new decision records shift the line ranges in the author-materials manifest by two lines; nothing else in the author materials changes. The stopped runs' o31- and o32- reports in the 2r9 evidence leaf are preserved, and this run's reports start with o33-. The compute and conformance digests stay f73f8d89ff76ddb14ca154e2a797d843b7c25b839ec3480812a00b5753128643 and 35ea700df8da134b871116a901ac9bde1fe05fb2fe873b0413bde60918add200. Observer inference, metric formulas, public export, the rejection taxonomy and the 25 fixtures stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or developer network execution is authorized; the scratch commit in a temporary clone and the synthetic record used only to demonstrate frozen reproduction are neither a freeze nor a seal.
O34 — 2026-10-26. The O33 completion run stopped at its STEP 4.5 without any failing check of the instrument: after both registered test orders (227 tests), the conformance command (35ea700df8da134b871116a901ac9bde1fe05fb2fe873b0413bde60918add200), the evidence command and the convergence check had passed, the run's own verification helper parsed the multi-line standard error of the registered tests command as one JSON document and raised an exception; it left its fixed STEP 1 edits, its candidate-manifest bookkeeping and the evidence command's rewrite of the candidate manifest in the working tree, and o33- report files, receipts and new content-addressed objects in the 2r9 evidence leaf. Approved: record this decision directly after the O33 record; then one further completion run of slice 2R9 from that state with the O32 scope and amendments unchanged, in which the candidate-manifest bookkeeping, the evidence verification, the frozen reproduction, the final allowed-change verification and the facts for the report come from fixed scripts run by path, the registered commands are run again, and this run's reports start with o34-. For the new record, the author-materials manifest changes only in the design-document hash and in the line ranges of the four sections after the first O33 record, which move down by one line; the protocol extracts and the coverage contract do not change. The stopped runs' o31-, o32- and o33- reports and every content-addressed object already in the 2r9 evidence leaf are preserved. The compute and conformance digests stay f73f8d89ff76ddb14ca154e2a797d843b7c25b839ec3480812a00b5753128643 and 35ea700df8da134b871116a901ac9bde1fe05fb2fe873b0413bde60918add200. Observer inference, metric formulas, public export, the rejection taxonomy and the 25 fixtures stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or developer network execution is authorized; the scratch commit in a temporary clone and the synthetic record used only to demonstrate frozen reproduction are neither a freeze nor a seal.
O35 — 2026-10-28. The independent dual review of the slice-2R9 package of the O34 run (review ZIP SHA-256 f32e356f682bf488bb7b0ceb49fc02193466553e939b35c57998a36d0eee4a14) found it ready for review but not for freeze: the acceptance check of mandatory golden targets refused a golden whose cohort_subsets or cohort_subsets_all_observers section is an empty object, although SCHEMA.md rule D7 permits either section to be empty and check_case accepts it; and rule R7 did not state that a missing or extra member of an unreachable declaration is cohort_structure/REQUIRED_KEYS or UNKNOWN_KEYS, not UNREACHABLE_SLOT. Approved: record this decision directly after the O34 record; then one correction run of slice 2R9 from the state the O34 run left, in which: for the mandatory target /expectations/cohort_subsets*, an empty object is accepted only when another matched section is not empty, any other empty mandatory comparison object stays refused, and check_case still requires bootstrap_only and receipt_only; rule D7 in SCHEMA.md and in the protocol extracts and the subset-path sentence of the coverage contract state that one section may be empty or absent when the other holds both labels; D7 also states that the acceptance check refuses an empty section if and only if the other section is also empty or absent, and the two empty-object sentences of the coverage contract name an empty /expectations/cohort_subsets* section beside a section that is not empty as an exception; rule R7 in SCHEMA.md and in the protocol extracts states the exact codes of a missing member, an extra member and a wrong value; tests/test_o30.py receives the regression witnesses and tests for both, raising the registered test count from 227 to 232 and the tests.test_o30 count in validation_summary from 46 to 51; the status lines of README.md and SCHEMA.md name O35 and say that freeze status is stated only by the external freeze record, replacing the statements that the edits are uncommitted and that nothing is frozen, the README statement of what is not authorized is limited to O30–O35, and README.md names the 2r9 evidence leaf; the candidate manifest file hashes, the author-materials manifest (the hashes of the three author files and of the design document, and the line ranges of the four sections after the first O34 record, which move down by one line) and the development evidence in the 2r9 leaf are regenerated, and this run's reports start with o35-. The stopped runs' o31-, o32- and o33- reports, the o34- reports and every content-addressed object already in the 2r9 evidence leaf are preserved. The compute and conformance digests stay f73f8d89ff76ddb14ca154e2a797d843b7c25b839ec3480812a00b5753128643 and 35ea700df8da134b871116a901ac9bde1fe05fb2fe873b0413bde60918add200. Observer inference, metric formulas, public export, the rejection codes and their precedence, the rejection contract and the 25 fixtures stay unchanged. No freeze, seal, holdout authoring, runtime, Core, Docker or developer network execution is authorized; the scratch commit in a temporary clone and the synthetic record used only to demonstrate frozen reproduction are neither a freeze nor a seal.
O36 — 2026-10-30. Slice 2R9 is accepted as reviewed (review ZIP SHA-256 bf16395876ca4cc4fa1077aac5cf742755c29aab599d72cd15b4c25ffe688c88; working-tree tree 5f346d5a8e759846925e273d77012a16b736f44c; dual delta review 204), with the MINOR items M1–M4 of D-205-1 A accepted as errata. Approved, in this order, each step stopping on any failure: (1) the operator makes the freeze commit of exactly the 22 reviewed paths and the external freeze record with runs/206-freeze-2R9/operator-freeze.sh (SHA-256 64e3a2535ff6d97c9aac958acb4d0f408c64297d0a2142179f9d238e6338a07a, with runs/206-freeze-2R9/summary_check.py SHA-256 15acae10e920ec8ba20973f2924abd94b94746ce85393093d2c2a41871c4ab11), and keeps the record hash outside this computer; (2) the operator runs runs/206-freeze-2R9/operator-reproduce.sh (SHA-256 ba0a200196a7e79943c215a36bbeae938caaa10a7d1423f7bf867a4c9e645244), a full frozen reproduction from a standalone clone, which must pass before any blind authoring; (3) the next documents-only slice records in a versioned post-freeze addendum under docs/research/paper-01-addenda/: this decision verbatim; errata M1 (validation_summary pointer_single_violation_checks 7013, pinned artifact 7031), M2 (the D7 sentence for invalid goldens), M3 (provenance comments of the O35 clauses) and M4 (README "not frozen" line); the O28(4)/O29 preservation closure, the python-pip-wheel correction and the restoration procedure, with the 2R9 restoration rerun from the 65 archived packages and the timed synthetic acceptance dry run; and the post-freeze rules (registered tests only with an explicit --evidence-destination outside the store; evidence store kept at its path; archived packages and their SHA256SUMS never edited; acceptance only from a clean checkout of the freeze commit; exactly the three author files delivered to the blind author). This decision is also recorded verbatim in PROGRESS.md in that slice. Observer, metric, public-export and rejection semantics stay frozen. Blind authoring, panel sealing, acceptance, runtime, Core, Docker and paid model calls remain unauthorized.
O37 — 2026-10-30. Approved: one developer run of the documents-only post-freeze slice of O36 step (3), on the freeze commit 48f391b5fbe9977004b19d96cb7d9a03b5e79b5e (tree 5f346d5a8e759846925e273d77012a16b736f44c) with a clean working tree. The run adds exactly one file, the versioned post-freeze addendum docs/research/paper-01-addenda/paper-01-addendum-A1.md, and changes exactly one file, PROGRESS.md, in which O36 and this decision are recorded verbatim directly after the O35 record and one dated entry is appended at the end; both files receive the exact bytes supplied in the task, written by a fixed script. The addendum records O28, O29, O36 and this decision verbatim, the errata M1–M4, the interpreter preservation closure, the python-pip-wheel correction, the restoration procedure with the 2R8 demonstration and the 2R9 restoration rerun, the timed synthetic acceptance dry run and the post-freeze rules of O36. No registered command, test, evidence or reproduction command is run, and nothing is written to the evidence store. Every frozen file, the observer, metric, public-export and rejection semantics and the 25 fixtures stay unchanged. The result stays uncommitted until its review; committing it is a separate operator decision. Blind authoring, panel sealing, acceptance, runtime, Core, Docker, developer network execution and paid model calls remain unauthorized.
O38 — 2026-11-04. Decision D-236-1, answered by the operator with the words "fem el recomenat", which select its recommended option A with the proposed decision text of the orchestration memo runs/236-226-ADJUDICATION-MEMO-r2.md: "D-236-1 A: prepare the documents-only post-freeze addendum A2 described in runs/236-226-ADJUDICATION-MEMO-r2.md option A (readings at T1, T2, PO and LB equal to the frozen instrument; T3, RS, T4 and T5 recorded as instrument errata that the author must not target; LO and RN noted; an author section delivered with the three frozen author files, amending A1 rule 5 for that delivery; disclosure text), through the normal process: contract and prompt, preflight, my approval of the prompt, one developer run, dual review and an operator commit. Then one verifier alignment round with a closure-only check. No instrument change and no frozen file edited."
O39 — 2026-11-05. Approved: one developer run of the documents-only post-freeze slice of O38, on commit 4d010cc148244bd489329eaede4567a2e2ee2894 (addendum A1, O37; tree cc90ae36bc314d5080be828acb97cd95f7267fd3) with a clean working tree. The run adds exactly two files, the versioned post-freeze addendum docs/research/paper-01-addenda/paper-01-addendum-A2.md and its author section docs/research/paper-01-addenda/paper-01-addendum-A2-author-section.md, and changes exactly one file, PROGRESS.md, in which O38 and this decision are recorded verbatim directly after the O37 record and one dated entry is appended at the end; the three files receive the exact bytes supplied in the task, written by a fixed script. The addendum records O38 and this decision verbatim, the binding readings B1–B3 (order of the partition checks, a null member of an expectation object, integer lower bounds), the instrument errata E1–E4 with the rule that no case uses those constructs, the notes on report-label order and on an actor identifier spelled null_reasons, the delivery of the author section to the blind author together with the three frozen author files, as an operator exception to a frozen procedural provision and not as an open decision, superseding for that delivery only the three-file limit of rule 5 of addendum A1 and of every statement limiting the delivery or the author's access to three files (protocol_extracts.md line 3, coverage_and_rejection_contract.md line 3, the delivery and blindness members of materials_manifest.json, the blind_author and scope.blindness members of the candidate manifest and README.md line 73), with every other condition of those statements in force and without editing any file, and the disclosure text for the paper, which states this deviation. No registered command, test, evidence or reproduction command is run, and nothing is written to the evidence store. Every frozen file, the observer, metric, public-export and rejection semantics and the 25 fixtures stay unchanged. The result stays uncommitted until its review; committing it is a separate operator decision. Blind authoring, panel sealing, acceptance, runtime, Core, Docker, developer network execution and paid model calls remain unauthorized.
O40 — 2026-11-10. Approved: one developer run of slice R1a of the O9 runtime (O16 point 5 as narrowed by operator decisions D-260-1 A, D-262-1 A, D-264-1 B and D-266-1 A: pure stateless rules in the Python 3.12 standard library, no state, no disk writes, no Bitcoin Core), on commit 8341cade612f87b6af0093dc0f38956006d396c9 (addendum A2, O39; tree 1bc754501144fc14a66b3c3cbbad9636272c4a1b) with a clean working tree. A fixed script records this decision in PROGRESS.md directly after the O39 record and installs, with exact bytes, the contract as research-instruments/paper01_stage_minus1/runtime/R1A_CONTRACT.md and the orchestrator's test vectors T4 to T7 with their FORMAT.md under research-instruments/paper01_stage_minus1/runtime/tests/vectors/, including the details those vectors pin (single SHA-256 hashes, ascending key-byte order in PSBT maps, unknown and proprietary fields kept, v2-only fields refused, coinbase maturity at depth 101, closed check names). The developer writes the package paper01_runtime and its tests in that runtime directory, a report R1A_REPORT.md there with the seeded-defect table, and one dated entry at the end of PROGRESS.md; nothing else in the repository changes. No frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its review; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O41 — 2026-11-10. Approved: one developer repair run of slice R1a of the O9 runtime under operator decision D-274-1 A (closed fix list R1a-fix X1 to X7 of review pair 272, with contract amendment A1), on commit 8341cade612f87b6af0093dc0f38956006d396c9 (tree 1bc754501144fc14a66b3c3cbbad9636272c4a1b) with the uncommitted O40 result of review package a84627af4aa5424b40ae9efa5a96d6a2fb410133476d8f762584ab3464bcd213 in the working tree, checked byte for byte before any change. A fixed script records this decision in PROGRESS.md directly after the O40 record and replaces, with exact bytes, research-instruments/paper01_stage_minus1/runtime/R1A_CONTRACT.md by the contract with amendment A1 (each registry history entry carries the hash of its containing block; issuance_id and mining_counts are optional registry fields; these fields are not key fields; getrawtransaction accepts only a txid and block hash from one history entry) and tests/vectors/FORMAT.md and tests/vectors/registries.json by their amended versions; the T4 to T7 vectors are unchanged. The developer repairs the package paper01_runtime and its tests for fix items X1 to X6 only (keys of bound X_D identities and catalogue-derived submitted sets, exact outpoint types and duplicate observations, registry-bound RPC slots and typed registry refusals, bounded exact amount conversion and integer response ids, validation of every recognized PSBT field, and independent test expectations), within at most 50 percent more bytes of package and test code and at most five new files, updates R1A_REPORT.md with the repeated seeded-defect table, and appends one dated entry at the end of PROGRESS.md; nothing else in the repository changes. No frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its closure check; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O42 — 2026-11-10. Approved: one developer finishing run of repair round R1a-fix of slice R1a of the O9 runtime under operator decision D-274-1 A, after the O41 run stopped at its STEP 4 because the tool rejected an over-long report-writing command, on commit 8341cade612f87b6af0093dc0f38956006d396c9 (tree 1bc754501144fc14a66b3c3cbbad9636272c4a1b) with the uncommitted O41 state in the working tree, checked byte for byte before any change. A fixed script records this decision in PROGRESS.md directly after the O41 record. The developer changes no package, test, contract or vector file: it runs the tests, repeats the seeded-defect table on the repaired package, rewrites research-instruments/paper01_stage_minus1/runtime/R1A_REPORT.md for the repaired result, writing it in parts small enough for the tool, appends one dated entry at the end of PROGRESS.md, runs the final check and packages the result; nothing else in the repository changes. No frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its closure check; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O43 — 2026-11-10. Approved: one developer finishing run of repair round R1a-fix of slice R1a of the O9 runtime under operator decision D-274-1 A, after the O42 finishing run stopped at its STEP 4 because its own seeded-defect harness failed while extracting a failure excerpt, on commit 8341cade612f87b6af0093dc0f38956006d396c9 (tree 1bc754501144fc14a66b3c3cbbad9636272c4a1b) with the uncommitted O42 state in the working tree, checked byte for byte before any change. A fixed script records this decision in PROGRESS.md directly after the O42 record. The developer changes no package, test, contract or vector file: it runs the tests, runs the fixed seeded-defect script, which repeats the seeded-defect table on a temporary copy and writes it into research-instruments/paper01_stage_minus1/runtime/R1A_REPORT.md, completes the other sections of that report in parts small enough for the tool, appends one dated entry at the end of PROGRESS.md, runs the final checks and packages the result; nothing else in the repository changes. No frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its closure check; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O44 — 2026-11-10. Approved: one developer run of the narrow repair R1a-fix2 of slice R1a of the O9 runtime under operator decision D-282-1 B, limited to the closed fix list Y1 to Y3 from closure check 276, on commit 8341cade612f87b6af0093dc0f38956006d396c9 (tree 1bc754501144fc14a66b3c3cbbad9636272c4a1b) with the uncommitted state delivered by the O43 run in the working tree, checked byte for byte before any change. A fixed script records this decision in PROGRESS.md directly after the O43 record. The developer changes only research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py, so that the T8 module-state guard also inspects definition-time expressions (Y1), with its controls; it runs the tests, runs the fixed seeded-defect script, which regenerates the seeded-defect section of research-instruments/paper01_stage_minus1/runtime/R1A_REPORT.md in place with the corrected and added rows (Y2), updates the other report sections for this repair, appends one dated entry at the end of PROGRESS.md, runs the final checks and packages the result; nothing else in the repository changes. No package module, contract, vector, frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its closure check; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O45 — 2026-11-11. Approved under the project owner’s standing delegation for implementation runs, following independent consultation: one developer run of slice R1b-1 of the O9 runtime, its durable core (evidence store with budget and reservation, journal, seals, attempt ledger, clock guard, stop, close and recovery) in the Python 3.12 standard library, tested against a scripted fake dispatcher and sending nothing, under operator decisions D-286-1 A, D-288-1 A, D-290-1 D, D-294-1 B and D-296-1 to D-296-4, with the six rulings of section 11 of its contract applied provisionally for implementation and tests only, on commit 2f89b50f5879f3b4ed4f0e4d326cc7f2e7e09cd2 (slice R1a, O40 to O44; tree e8bea99d321609f40aead9bb6ae5f554d5294950) with a clean working tree. The authority cited is the recorded standing instruction, “HE FET 20 90 segueix fent el recomenat per el supervisor que no hi sere”; this record does not assert a new personal approval or scientific adoption by the absent owner. Adoption of the six rulings is reserved to the owner’s later decision on committing the independently reviewed result; this implementation approval authorizes no scientific use under those rulings. A fixed script records this decision in PROGRESS.md directly after the O44 record and installs, with exact bytes, the contract as research-instruments/paper01_stage_minus1/runtime/R1B1_CONTRACT.md and the orchestrator's expected values with their FORMAT.md under research-instruments/paper01_stage_minus1/runtime/tests_durable/expected/, including the details those values pin. The developer writes the package paper01_durable and its tests in tests_durable in that runtime directory, a list of seeded mutations, a report R1B1_REPORT.md whose seeded-defect table a fixed script writes, and one dated entry at the end of PROGRESS.md; paper01_runtime, its tests and every other file of the repository stay unchanged. No frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its review; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O46 — 2026-11-11. Approved under the project owner’s standing delegation for implementation runs, following independent consultation (decision D-298-1 A): one developer continuation run of slice R1b-1 of the O9 runtime, after the O45 run stopped at its STEP 2 because the orchestrator's expected procedure P4 contradicted the contract, on commit 2f89b50f5879f3b4ed4f0e4d326cc7f2e7e09cd2 (tree e8bea99d321609f40aead9bb6ae5f554d5294950) with the uncommitted O45 state in the working tree, checked byte for byte before any change. A fixed script records this decision in PROGRESS.md directly after the O45 record and replaces, with exact bytes, research-instruments/paper01_stage_minus1/runtime/tests_durable/expected/procedures.json (procedures P1, P3, P4 and P5 corrected to the unchanged contract) and its checksum list SHA256SUMS; the contract and every other expected value are unchanged. The developer completes the package paper01_durable and its tests in tests_durable, keeping, rewriting or replacing the partial modules of the O45 run, writes the seeded-mutation list, rewrites R1B1_REPORT.md with the seeded-defect table that a fixed script writes, and appends one dated entry at the end of PROGRESS.md; paper01_runtime, its tests and every other file of the repository stay unchanged. The six rulings of section 11 of the contract remain applied provisionally for implementation and tests only; their adoption is reserved to the owner’s later decision on committing the independently reviewed result. The authority cited is the recorded standing instruction, “HE FET 20 90 segueix fent el recomenat per el supervisor que no hi sere”; this record does not assert a new personal approval or scientific adoption by the absent owner. No frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its review; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O47 — 2026-11-11. Approved under the project owner’s standing delegation for implementation runs, following independent consultation (decision D-299-1 A): one second developer continuation run of slice R1b-1 of the O9 runtime, after the O46 continuation stopped at its STEP 2 because the orchestrator's staged recovery fixtures K05 and K13 required different statuses for the same store contents, on commit 2f89b50f5879f3b4ed4f0e4d326cc7f2e7e09cd2 (tree e8bea99d321609f40aead9bb6ae5f554d5294950) with the uncommitted O46 state in the working tree, checked byte for byte before any change. A fixed script records this decision in PROGRESS.md directly after the O46 record and replaces, with exact bytes, research-instruments/paper01_stage_minus1/runtime/tests_durable/expected/cuts.json (K13 corrected to a content-observable negative), FORMAT.md (item 12: entry-list order is not evidence of creation order) and the checksum list SHA256SUMS; the contract and every other expected value are unchanged. The developer completes the package paper01_durable and its tests in tests_durable, keeping, rewriting or replacing the partial modules and tests of the O45 and O46 runs, writes the seeded-mutation list, rewrites R1B1_REPORT.md with the seeded-defect table that a fixed script writes, and appends one dated entry at the end of PROGRESS.md; paper01_runtime, its tests and every other file of the repository stay unchanged. The six rulings of section 11 of the contract remain applied provisionally for implementation and tests only; their adoption is reserved to the owner’s later decision on committing the independently reviewed result. The authority cited is the recorded standing instruction, “HE FET 20 90 segueix fent el recomenat per el supervisor que no hi sere”; this record does not assert a new personal approval or scientific adoption by the absent owner. No frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its review; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O48 — 2026-11-11. Approved under the project owner’s standing delegation for implementation runs, following independent consultation (decision D-300-1 A): one third developer continuation run of slice R1b-1 of the O9 runtime, after the O47 continuation completed the package and its tests and passed the fixed test script, then stopped at its STEP 4 on one of its own seeded mutations under instructions that both forbade and allowed fixing it, on commit 2f89b50f5879f3b4ed4f0e4d326cc7f2e7e09cd2 (tree e8bea99d321609f40aead9bb6ae5f554d5294950) with the uncommitted O47 state in the working tree, checked byte for byte before any change. A fixed script records this decision in PROGRESS.md directly after the O47 record and changes no other installed file; the contract and the expected values are unchanged. The developer may fix its own package, tests or seeded-mutation list after a failed fixed test or seeded-defect run, with at most three runs of each script, every run reported in full, and no change or retry from STEP 5 on. The developer completes the package paper01_durable and its tests in tests_durable, keeping or correcting the package and tests of the earlier runs, writes the seeded-mutation list, rewrites R1B1_REPORT.md with the seeded-defect table that a fixed script writes, and appends one dated entry at the end of PROGRESS.md; paper01_runtime, its tests and every other file of the repository stay unchanged. The six rulings of section 11 of the contract remain applied provisionally for implementation and tests only; their adoption is reserved to the owner’s later decision on committing the independently reviewed result. The authority cited is the recorded standing instruction, “HE FET 20 90 segueix fent el recomenat per el supervisor que no hi sere”; this record does not assert a new personal approval or scientific adoption by the absent owner. No frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its review; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O49 — 2026-11-11. Approved under the project owner’s standing delegation for implementation runs, following independent consultation (decision D-301-1 A): one fourth developer continuation run of slice R1b-1 of the O9 runtime, after the O48 continuation passed the fixed test script three times and stopped at its last allowed STEP 4 run because the fixed seeded-defect script rejected a mutation that a test had caught, as its failure excerpt parser did not accept the description line that unittest prints for a test with a docstring, on commit 2f89b50f5879f3b4ed4f0e4d326cc7f2e7e09cd2 (tree e8bea99d321609f40aead9bb6ae5f554d5294950) with the uncommitted O48 state in the working tree, checked byte for byte before any change. A fixed script records this decision in PROGRESS.md directly after the O48 record and changes no other installed file; the contract and the expected values are unchanged, and the seeded-defect script is replaced by a version whose excerpt parser accepts that description line, with its other checks unchanged. The developer may fix its own package, tests or seeded-mutation list after a failed fixed test or seeded-defect run, with at most three runs of each script, every run reported in full, and no change or retry from STEP 5 on. The developer reruns the checks on the package paper01_durable, its tests in tests_durable and the seeded-mutation list as left by the earlier runs, correcting them only after a failed run, rewrites R1B1_REPORT.md with the seeded-defect table that a fixed script writes, and appends one dated entry at the end of PROGRESS.md; paper01_runtime, its tests and every other file of the repository stay unchanged. The six rulings of section 11 of the contract remain applied provisionally for implementation and tests only; their adoption is reserved to the owner’s later decision on committing the independently reviewed result. The authority cited is the recorded standing instruction, “HE FET 20 90 segueix fent el recomenat per el supervisor que no hi sere”; this record does not assert a new personal approval or scientific adoption by the absent owner. No frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its review; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O50 — 2026-11-11. Approved under the project owner’s standing delegation for implementation runs, following independent consultation (decision D-302-1 A): one fifth developer continuation run of slice R1b-1 of the O9 runtime, after the O49 continuation stopped at its first fixed test run because it wrote its own report while that script was running, which its instructions had not forbidden, although all tests passed, on commit 2f89b50f5879f3b4ed4f0e4d326cc7f2e7e09cd2 (tree e8bea99d321609f40aead9bb6ae5f554d5294950) with the uncommitted O49 state in the working tree, checked byte for byte before any change. A fixed script records this decision in PROGRESS.md directly after the O49 record and changes no other installed file; the contract, the expected values and the corrected seeded-defect script are unchanged, and the instructions add that each fixed script runs alone, with no other command or file write while it runs. The developer may fix its own package, tests or seeded-mutation list after a failed fixed test or seeded-defect run, with at most three runs of each script, every run reported in full, and no change or retry from STEP 5 on. The developer reruns the checks on the package paper01_durable, its tests in tests_durable and the seeded-mutation list as left by the earlier runs, correcting them only after a failed run, rewrites R1B1_REPORT.md with the seeded-defect table that a fixed script writes, and appends one dated entry at the end of PROGRESS.md; paper01_runtime, its tests and every other file of the repository stay unchanged. The six rulings of section 11 of the contract remain applied provisionally for implementation and tests only; their adoption is reserved to the owner’s later decision on committing the independently reviewed result. The authority cited is the recorded standing instruction, “HE FET 20 90 segueix fent el recomenat per el supervisor que no hi sere”; this record does not assert a new personal approval or scientific adoption by the absent owner. No frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its review; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O51 — 2026-11-11. Approved under the project owner’s standing delegation for implementation runs, following independent consultation (decision D-305-1 A): one repair run of slice R1b-1 of the O9 runtime, after the O50 run completed every step except packaging (its secret scan refused one test-fixture line, a disposition reserved to the owner) and two independent result reviews of the content bound to that run both concluded NOT APPROVED, on commit 2f89b50f5879f3b4ed4f0e4d326cc7f2e7e09cd2 (tree e8bea99d321609f40aead9bb6ae5f554d5294950) with the uncommitted reviewed O50 state in the working tree, checked byte for byte before any change. A fixed script records this decision in PROGRESS.md directly after the O50 record and changes no other installed file; the contract, the expected values and the fixed test and seeded-defect scripts are unchanged. The repair covers exactly the closed fix list F1 to F11 (runs/306-R1b1-FIXLIST.md, SHA-256 77debb3a12ae7a6b48a761cd8445524a5ef7a61c80739c2f8ff18620810b2fb7), each item with its regression tests; the deferred items stay deferred. In section 7 of the contract, the phrase “X_D whose D ended without PROPOSAL” is read as the consultation stated it: it includes a D ending in a non-PROPOSAL funding OUTCOME or in a pre-attempt TERMINAL INELIGIBLE or UNRESOLVED_VALIDATION; this is a clarification, not an amendment, and its adoption is reserved to the owner together with the six rulings. The developer may fix its own package, tests or seeded-mutation list after a failed fixed test or seeded-defect run, with at most three runs of each script, every run reported in full, each fixed script run alone, and no change or retry from STEP 5 on. The developer rewrites R1B1_REPORT.md with the seeded-defect table that a fixed script writes, and appends one dated entry at the end of PROGRESS.md; paper01_runtime, its tests and every other file of the repository stay unchanged. The six rulings of section 11 of the contract remain applied provisionally for implementation and tests only; their adoption is reserved to the owner’s later decision on committing the independently reviewed result. The authority cited is the recorded standing instruction, “HE FET 20 90 segueix fent el recomenat per el supervisor que no hi sere”; this record does not assert a new personal approval or scientific adoption by the absent owner. No frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its review; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O52 — 2026-11-16. Approved under the project owner’s standing delegation for implementation runs, following independent consultation 311 and the owner’s decision D-311-1 A2: one second repair run of slice R1b-1 of the O9 runtime, after the O51 repair run completed every step except packaging (its secret scan refused the same test-fixture line, which the owner has since disposed of under decision D-311-2 A with a narrow scan exception for that single public digest, committed as 915ee6c82136c84b20e8c83a0e254df9471b64f8 on top of 2f89b50f5879f3b4ed4f0e4d326cc7f2e7e09cd2) and two independent closure reviews of the content bound to that run both concluded NOT APPROVED, on commit 915ee6c82136c84b20e8c83a0e254df9471b64f8 (tree 665c9bc748caa2b9f4239ef32d7f5cdc6640f221) with the uncommitted reviewed O51 state in the working tree, checked byte for byte before any change. A fixed script records this decision in PROGRESS.md directly after the O51 record and changes no other installed file; the contract, the expected values and the fixed test and seeded-defect scripts are unchanged. The repair covers exactly the closed fix list G1 to G6 (runs/312-R1b1-FIXLIST2.md, SHA-256 0ff70710df8fbbdfae454534b92eb1e9dac298a42c9de42b9c41e2db4fc9b423), each item with its regression tests; the deferred items stay deferred, and the items, clarifications and regression tests of the earlier fix list F1 to F11 stay in force. Implementation code under paper01_durable may grow to at most 80,736 bytes, with no new implementation file. The developer may fix its own package, tests or seeded-mutation list after a failed fixed test or seeded-defect run, with at most three runs of each script, every run reported in full, each fixed script run alone, and no change or retry from STEP 5 on. The developer rewrites R1B1_REPORT.md with the seeded-defect table that a fixed script writes, and appends one dated entry at the end of PROGRESS.md; paper01_runtime, its tests and every other file of the repository stay unchanged. Packaging must pass with the unchanged packaging script. The six rulings of section 11 of the contract remain applied provisionally for implementation and tests only; their adoption is reserved to the owner’s later decision on committing the independently reviewed result. The authority cited is the owner’s decision of 2026-11-13, “fem recomenat”, choosing option A2 of D-311-1, under the owner’s renewed standing delegation; this record does not assert a personal approval of this prompt or a scientific adoption by the owner. No frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its review; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O53 — 2026-11-19. Approved for one developer run of slice R1b-2a1 of the O9 runtime, the durable amendments for the O9 quote path (a store profile; durable gate, observation, eligibility and evidence frames; outcomes, observation status, readiness, attestation checks, eligibility and comparisons derived from stored response bytes, live and on replay; derived records; quote stops with verifiable evidence; a repaired replay of owed frames and owed stops), in the Python 3.12 standard library, tested against a scripted fake dispatcher and sending nothing, under the owner's decisions D-315-1 B+, D-316-1 (split, recommended by independent consultation 317) and D-318-1 E (“fem el E”: the essential findings of the second contract review repaired in the contract without a further contract review, the remaining findings recorded as limits in its section 17, the result review of this implementation being the check of that repair), on commit f56581ecd00551dba42e3159ab3b24ce38ecded6 (slice R1b-1, O45 to O52; tree cbb40b000b027511d778bb54d5f858eb4cc3d5f3) with a clean working tree. The words approving this prompt, and whether they were given personally by the owner or under the owner's standing delegation for implementation runs, are recorded verbatim in the orchestration workspace (runs/dev-R1b2a1/APPROVAL.md); this record asserts no scientific adoption. The five rulings of section 14 of the contract are applied provisionally for implementation and tests only; their adoption is reserved to the owner's later decision on committing the independently reviewed result. A fixed script records this decision in PROGRESS.md directly after the O52 record and installs, with exact bytes, the contract as research-instruments/paper01_stage_minus1/runtime/R1B2A1_CONTRACT.md and the orchestrator's fixtures with their FORMAT.md and SHA256SUMS under research-instruments/paper01_stage_minus1/runtime/tests_profile/fixtures/. The developer adds paper01_durable/derive.py and paper01_durable/profile.py, changes only common.py, journal.py, store.py, clock.py, ledger.py and recovery.py of paper01_durable, within at most 8 implementation files and 112,000 bytes, writes the tests in tests_profile, a list of seeded mutations, a report R1B2A1_REPORT.md whose seeded-defect table a fixed script writes, and one dated entry at the end of PROGRESS.md; paper01_runtime, its tests, tests_durable, the other paper01_durable files and every other file of the repository stay unchanged, and the R1a and R1b-1 suites must still pass unchanged. No frozen file, observer, metric, fixture or evidence-store file changes, and no registered instrument command is run. The result stays uncommitted until its review; committing it is a separate operator decision. Configuration, provisioning, Bitcoin Core, Docker, network use, model calls, blind authoring, freeze and acceptance remain unauthorized.
O54 — 2026-11-19. Approved for one developer run continuing slice R1b-2a1 of the O9 runtime (dev-R1b2a1b) after the O53 run (dev-R1b2a1) passed STEP 0 and STEP 1 (O53 recorded, the R1b-2a1 contract and fixtures installed) and then ended on the model provider's usage limit before writing any code; the same contract, fixtures, fixed test and seeded-defect scripts, scope and budget as O53, on the same commit f56581ecd00551dba42e3159ab3b24ce38ecded6 with the O53 STEP 1 files as its only working-tree changes. The words approving this prompt, and whether they were given personally by the owner or under the owner's standing delegation for implementation runs, are recorded verbatim in the orchestration workspace (runs/dev-R1b2a1b/APPROVAL.md); this record asserts no scientific adoption, and the five rulings of section 14 of the contract stay provisional as under O53. A fixed script records this decision in PROGRESS.md directly after the O53 record and changes nothing else. The result stays uncommitted until its review; committing it is a separate operator decision.
O55 — 2026-11-20. Approved for one developer run continuing slice R1b-2a1 of the O9 runtime (dev-R1b2a1c) after the O54 run (dev-R1b2a1b) recorded O54, implemented the slice, passed its test script and was running its seeded-defect script when the session ended on the model provider's capacity error; the same contract, fixtures, fixed test and seeded-defect scripts, scope, budget and invocation limits as O53 and O54, on the same commit f56581ecd00551dba42e3159ab3b24ce38ecded6 with the files the O54 run left as its only working-tree changes, which this run takes over and finishes from the seeded-defect script on. The words approving this prompt, and whether they were given personally by the owner or under the owner's standing delegation for implementation runs, are recorded verbatim in the orchestration workspace (runs/dev-R1b2a1c/APPROVAL.md); this record asserts no scientific adoption, and the five rulings of section 14 of the contract stay provisional as under O53. A fixed script records this decision in PROGRESS.md directly after the O54 record and changes nothing else. The result stays uncommitted until its review; committing it is a separate operator decision.

F1 uses one registered fresh controlled startup-capture subprocess in both modes and preserves all live pre/post module audits. Reproduction reports all object-set, SHA-256 and size comparisons before refusing, including test summaries and bundles. F2 binds record, committed candidate interpreter pin and live interpreter. F3 updates the decision to O23/slice 2R8. F4 registers all 18 exact installed runtime dependency archives, derivation and orchestrator provenance, and extends restoration guidance and archive checks. F5 uses the sole STORE constant for the new 2r8 leaf. Earlier evidence leaves and RPM archives remain untouched. The author text is unchanged; its materials manifest refreshes source hashes and line references only. New tests/test_o23.py maps regressions F1–F5; prior scaffolding now includes the candidate pin and current status/baseline. Full verification and temporary-clone reproduction results follow below.

Registered default and reverse test commands each PASS: 181 tests, zero failures, errors and skips; interpreter identity match. Registered conformance PASS: 25 cases, zero mismatches. Registered pre-freeze evidence was regenerated in an owned disposable checkout and all 63 frozen-scope hashes and 16 evidence pins verify. The protected observer, metric, notes and all 25 JSON fixtures retain their baseline bytes. Numerical digests remain 5cdd62d58ea0faef109b12083147a225d0474e3b5bf3295cd718281cc93ecac8 and a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1.

The final working tree is copied into a temporary local clone for the required full unmocked registered frozen reproduction, with a scratch commit and complete synthetic sealed record only there. Its exact commit/tree, record digest, destination listing and result JSON are retained in /home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r8/frozen-reproduction-verification.json. The complete review report (including file hashes, decision line hashes and evidence inventory) is /home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r8/review-report.md. Readiness requires this reproduction and the final checks to pass; no actual freeze or seal is claimed. OPEN ITEMS: independent review and a separate operator freeze decision; actual sealing/holdout authoring and acceptance remain unauthorized; D10 stays open, Part II deferred and Phase 6 NOT_STARTED. All project changes remain unstaged and uncommitted; never pushed.


## Paper 1 Stage −1a slice 2R8 completion — O24, O25, O26 and O27, 2026-10-05

This completion run recorded O25, O26 and O27 verbatim immediately after their corresponding O24 records in the operator documents. It made only the required materials source-hash/line-reference and frozen-file hash refreshes, registered-command evidence changes, and this appended completion entry. Earlier document bytes, the candidate decision O23, the Part I status, instrument README status and SCHEMA status remain unchanged.

The fixed STEP 0 script passed all 102 checks. Registered default and reverse orders each passed 181 tests across nine modules with zero failures, errors and skips; interpreter identity was match for every registered command. Conformance passed all 25 cases with zero mismatches. The compute concatenation SHA-256 remains 5cdd62d58ea0faef109b12083147a225d0474e3b5bf3295cd718281cc93ecac8; canonical conformance SHA-256 remains a482dc6bfc2d426dc7e851b3753d4d9f9153fc125ee301652fc4cba5343f49c1. Development evidence was regenerated; both test-bundle source_hashes converge to the current 63 frozen files without a repeat, and all 16 evidence pins verify. Protected observers, metrics and notes retain their pinned bytes; all 25 fixture JSON files remain byte-identical to HEAD.

F1d full unmocked frozen reproduction passed in a new Python TemporaryDirectory under /tmp. All 15 working-tree paths were copied byte-identically and the clone status matched exactly before its scratch-only commit. The scratch commit was f5d748ee45cb22697e2278e00d949b9be6ba038c, tree 1867ff393f509b8cad80a96356f91776c8109473; the complete synthetic record SHA-256 was 4c6a2affb8e5a4a52e7d202605b445aaf25730e9b5320cb53f393531166e2886. Both internal orders passed 181 tests with zero failures, errors and skips and identity match. All 16 objects reproduced byte-identically, with object-set, SHA-256 and size comparisons passing. The temporary clone, synthetic record and destination were removed. All five fixed clean-/tmp checks passed, including checks after each standalone test order and after reproduction cleanup; PASS is limited to the inspected area, with exactly the allowlisted permission denials.

The full report is /home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r8/o27-review-report.md. Complete check outputs, exact commands, test-module counts, F1–F5 regression mapping, every object comparison, clone verification, decision locations and line hashes, changed-file hashes and evidence inventory are retained in the o27- report files there. The result JSON and destination listing are o27-reproduction-result.json and o27-reproduction-listing.txt. These results come from this completion run; no partial or earlier-run test result was used. Packaging is the final authorized operation and its outcome is reported separately.

OPEN ITEMS: independent review and a separate operator freeze decision remain pending; actual freeze/seal, holdout or panel authoring, a blind-author session and acceptance remain separately unauthorized. D10 remains unresolved; Part II/Stage −1b is deferred and Phase 6 is NOT_STARTED. Runtime enforcement/provisioning, Stage 0, Core, Docker and developer network execution retain their prior unauthorized or unresolved status. Nothing is frozen. All project changes remain unstaged and uncommitted; HEAD, branch and index are unchanged and no push occurred.


## Paper 1 Stage −1a slice 2R9 completion — O30, O31, O32, O33 and O34, 2026-10-27

The first run under O31 stopped at STEP 2 after applying its fixed edits and adding tests/test_o30.py. The completion run under O32 stopped at STEP 0 on its clean-/tmp check without changing repository files. The completion run under O33 applied the O32 amendments, passed its registered commands and convergence check, then stopped at STEP 4.5 when its own helper parsed the registered tests command's multi-line standard error as one JSON document. This dev-2R9d run completed the remaining development verification under O34 from that preserved state. It used the fixed scripts by path after verifying their SHA-256 values, recorded only O34 through the fixed STEP 1 edit script, refreshed the candidate manifest through the fixed bookkeeping script and registered evidence command, and preserved the stopped runs' reports and all existing content-addressed objects.

The scientific and implementation scope remains the “Determinate derivation rules” section in fixtures/observer_cases/SCHEMA.md and the blind author's protocol extracts, the O31 correction list, and the O32 amendments described in the instrument README's “O31 determinate derivation rules (slice 2R9)”. The O31 corrections cover shared full-history alias null reasons, H_std prediction-coverage and actor-map reason policies, enrollment-subset completeness, structural grammar/null-policy/partition comparison, optional metric counts and Oracle arrays, and the structural role of addresses. O32 adds R10 and R11, amends R6 and the coverage precedence note, treats declared non-built-in checkpoint names without the suffix as ordinary report objects regardless of spelling, and aligns the worker header cap with the 4 MiB strict-JSON bound. Those earlier fixed edits are unchanged here. This run's O34 record changes only the four files written by apply_edits.py; inside frozen_scope, bookkeeping changes exactly the three resulting hashes. Observer inference, metric formulas, public export, rejection taxonomy, protected notes and all 25 JSON fixtures retain their required bytes and semantics.

Regression mapping rule → test names (all in tests.test_o30.O30Regressions; the mapping is preserved from the O33 report and its names were checked against the unchanged current test file):

```json
{
  "D1": [
    "tests.test_o30.O30Regressions.test_D1_truth_address_namespaces"
  ],
  "D2": [
    "tests.test_o30.O30Regressions.test_D2_all_transaction_output_predicates"
  ],
  "D3": [
    "tests.test_o30.O30Regressions.test_D3_prior_outputs_all_fixtures",
    "tests.test_o30.O30Regressions.test_D3_opaque_address_comparison_W5",
    "tests.test_o30.O30Regressions.test_D3_opaque_address_control_C5",
    "tests.test_o30.O30Regressions.test_D3_opaque_addresses_complete_goldens_and_rotation",
    "tests.test_o30.O30Regressions.test_D3_checkpoint_grammar_W6",
    "tests.test_o30.O30Regressions.test_D3_alternate_null_policy_W7",
    "tests.test_o30.O30Regressions.test_D3_alternate_null_control_C7",
    "tests.test_o30.O30Regressions.test_D3_subset_labels_W8",
    "tests.test_o30.O30Regressions.test_D3_subset_label_control_C8",
    "tests.test_o30.O30Regressions.test_D3_checkpoint_prefix_W11",
    "tests.test_o30.O30Regressions.test_D3_checkpoint_control_C11",
    "tests.test_o30.O30Regressions.test_D3_alternate_and_partition_order"
  ],
  "D4": [
    "tests.test_o30.O30Regressions.test_D4_common_cohort_actor_counts_and_ratios"
  ],
  "D5": [
    "tests.test_o30.O30Regressions.test_D5_shared_alias_null_reasons_W1"
  ],
  "D6": [
    "tests.test_o30.O30Regressions.test_D6_local_null_reasons_every_computed_expectation"
  ],
  "D7": [
    "tests.test_o30.O30Regressions.test_D7_subset_completeness_W4",
    "tests.test_o30.O30Regressions.test_D7_registered_subset_placement_and_extra_labels"
  ],
  "D8": [
    "tests.test_o30.O30Regressions.test_D8_optional_counts_W9_metric",
    "tests.test_o30.O30Regressions.test_D8_optional_oracle_W9_annotation",
    "tests.test_o30.O30Regressions.test_D8_all_25_complete_goldens",
    "tests.test_o30.O30Regressions.test_D8_metric_count_types_and_definitions",
    "tests.test_o30.O30Regressions.test_D8_oracle_array_shapes_and_order"
  ],
  "D9": [
    "tests.test_o30.O30Regressions.test_D9_one_address_link_coverage"
  ],
  "R1": [
    "tests.test_o30.O30Regressions.test_R1_numeric_token_precedence_and_envelopes"
  ],
  "R2": [
    "tests.test_o30.O30Regressions.test_R2_addresses_structural_role_W10",
    "tests.test_o30.O30Regressions.test_R2_integer_addresses_outside_registered_subsets"
  ],
  "R3": [
    "tests.test_o30.O30Regressions.test_R3_public_shape_before_semantics"
  ],
  "R4": [
    "tests.test_o30.O30Regressions.test_R4_diagnostics_coverage_W2",
    "tests.test_o30.O30Regressions.test_R4_actor_policy_W3",
    "tests.test_o30.O30Regressions.test_R4_actor_control_C3",
    "tests.test_o30.O30Regressions.test_R4_opaque_actor_complete_goldens_and_B3_order",
    "tests.test_o30.O30Regressions.test_R4_annotation_validation_order"
  ],
  "R5": [
    "tests.test_o30.O30Regressions.test_R5_pair_and_edge_item_precedence"
  ],
  "R6": [
    "tests.test_o30.O30Regressions.test_R6_named_views_alternates_and_B3",
    "tests.test_o30.O30Regressions.test_R6_checkpoint_names_without_suffix_W12",
    "tests.test_o30.O30Regressions.test_R6_checkpoint_name_control_C12"
  ],
  "R10": [
    "tests.test_o30.O30Regressions.test_R10_undeclared_alternate_targets",
    "tests.test_o30.O30Regressions.test_R10_declaration_edits_check_case_and_compute"
  ],
  "R11": [
    "tests.test_o30.O30Regressions.test_R11_ordinary_report_objects"
  ],
  "O32": [
    "tests.test_o30.O30Regressions.test_O32_header_cap_W13",
    "tests.test_o30.O30Regressions.test_O32_header_cap_control_C13"
  ],
  "R7": [
    "tests.test_o30.O30Regressions.test_R7_cohort_and_owner_corners"
  ],
  "R8": [
    "tests.test_o30.O30Regressions.test_R8_manifest_receipt_traversal"
  ],
  "R9": [
    "tests.test_o30.O30Regressions.test_R9_transaction_expectations_ignored_by_compute"
  ]
}
```

STEP 0 passed all 303 checks, including the exact resumed state, protected files, archived packages, interpreter bytes and clean-/tmp condition. Its initial complete output was displayed, and the audit was repeated before repository edits to archive the same passing output. STEP 1 passed all 12 checks and wrote exactly four files. STEP 2's fixed witness checks each passed 26 observations with zero differences for the explicitly specified HEAD and candidate outcomes. The diagnostic HEAD unittest exited 1 (46 tests; 77 failures and 4 errors); the working-tree unittest exited 0 (46 tests, OK). The HEAD temporary directory was removed and its clean-/tmp check passed. STEP 3 passed all 11 checks, with exactly three frozen_scope file hashes changed.

In STEP 4 both newly run registered test orders exited 0. The fixed evidence check verified 227 tests per order across ten modules, zero failures, errors and skips, interpreter identity match, all 64 frozen_scope hashes, all 16 evidence pins, receipt equality and bundle-source convergence without a rerun. The registered conformance and pre-freeze development evidence commands exited 0. STEP 4's evidence check passed all 319 checks and the first post-check passed all 244 checks. The compute concatenation SHA-256 is f73f8d89ff76ddb14ca154e2a797d843b7c25b839ec3480812a00b5753128643; canonical conformance SHA-256 is 35ea700df8da134b871116a901ac9bde1fe05fb2fe873b0413bde60918add200. Python 3.12.14 retains executable SHA-256 3d585b127a6fc88525560c544348226a8d96a026672e399146d604d27dbb6658 and libpython SHA-256 5fc77810923339733798abd1e9c08bd41cf77b0872a7b5c5ef71acc651b3d197. The command streams were saved unchanged and no agent-written output parser was used.

STEP 5's full unmocked frozen reproduction passed all 11 checks: the 22 changed paths were copied byte-identically, the scratch-only clone commit was 7b35089052f0a5fdb0b89a969bf6703b99741270 (tree 0f80d3df20f3c022f39d0b1542cf28dff329bd0b), the synthetic demonstration record SHA-256 was e48828a82d423e19b19abab9afa31bc5b9a4e42b38a80f3393df8c5d5574e1e9, the registered frozen reproduction exited 0, and all 16 evidence comparisons equalled their expected objects. Its four o34-reproduction- reports preserve the raw command streams, destination listing, exact record text and sidecar, command, working directory and status. The temporary directory was removed; the subsequent clean-/tmp check and second 244-check post-check passed. All six standalone clean-/tmp checks passed, in addition to STEP 0's embedded check; their PASS applies to the inspected area at each scan. STEP 5b's fixed final allowed-change check passed all 356 checks, confirming exactly 21 modified paths and untracked tests/test_o30.py, with nothing staged. This single entry is appended only after that check; the fixed after6 check follows it before packaging.

The complete report, exact command/status records, fixed-script identities and raw outputs, O27–O34 line numbers and line hashes, witness table, per-module counts, reproduction report hashes, changed-file hashes and the fixed after6 leaf inventory are retained in /home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r9/o34-review-report.md and its o34- report files. Packaging is the final authorized operation and its outcome is reported separately; this entry makes no packaging-completion claim.

OPEN ITEMS: independent operator review and a separate freeze decision remain pending, with O28 freeze steps 2–4 held. Actual freeze/seal, holdout or panel authoring/sealing, a blind-author session and acceptance remain separately unauthorized. D10 remains unresolved; Part II/Stage −1b is deferred and Phase 6 is NOT_STARTED. Runtime enforcement/provisioning, Stage 0, Core, Docker and developer network execution retain their prior unauthorized or unresolved status. The archived interpreter packages and O29 restoration procedure remain valid and must be preserved. The scratch commit and synthetic demonstration record are neither a freeze nor a project seal. Nothing is frozen. Project changes remain unstaged and uncommitted; no project git write or push was performed.

## 2026-10-28 — Paper 1 Stage −1a slice 2R9 O35 correction run (dev-2R9e)

The independent review of the O34 package found two author-facing defects: mandatory golden-target acceptance refused an empty enrollment subset section beside a complete section even though the schema and check_case permitted it, and R7 omitted the exact rejection identities for a missing or extra unreachable-declaration member. This run corrected both under O35 from the uncommitted O34 state at HEAD 049bdcd2bdb02b6e4a0c9a6b5e0edb0317f9cba5, tree 5959c06677dc77ea2f9a29fc021b9afbc13ac003. The fixed STEP 1 script recorded O35 directly after O34 in the four authorized locations; no decision record was edited manually and no decision was added to the blind-author packet.

The acceptance rule now permits an empty object for /expectations/cohort_subsets* only when another matched section is non-empty. Other empty mandatory comparison objects remain refused, and check_case still requires bootstrap_only and receipt_only. D7 in SCHEMA.md and the protocol extracts clarifies the empty/absent section placement and the acceptance refusal condition. R7 in both files states cohort_structure/REQUIRED_KEYS for a missing member, cohort_structure/UNKNOWN_KEYS for an extra member, and cohort_structure/UNREACHABLE_SLOT for a wrong value. The subset-path sentence and both empty-object sentences of the coverage contract were clarified. README.md and SCHEMA.md name O35 and defer freeze status to the external freeze record; README.md limits its authorization statement to O30–O35 and names the 2r9 evidence leaf. The fixed edit script regenerated the author-materials hashes and the four shifted design-document section ranges. STEP 3 regenerated the nine changed frozen_scope file hashes and updated validation_summary to 232 tests and 51 tests.test_o30 tests; the evidence command then regenerated its pins without changing other manifest values.

The new regression mapping in tests.test_o30.O30Regressions is:

- W14-shared-empty and W14-separate-empty, exercised by test_D7_empty_enrollment_section_accepted_W14, cover D7 acceptance with each enrollment section empty beside the non-empty other section.
- C14-both-complete and C14-both-empty, exercised by test_D7_enrollment_section_controls_C14, retain acceptance of both complete sections and refusal of both empty sections.
- test_D7_other_empty_mandatory_objects_still_refused covers the limited D7 exception, other mandatory empty objects, other wildcard targets and empty/absent enrollment combinations.
- test_D7_empty_section_beside_complete_section_matches covers check_case agreement for both empty-section orientations under D7.
- test_R7_unreachable_declaration_codes covers R7's exact missing-member, extra-member and wrong-value rejection identities.

STEP 0 passed all 372 resume checks, including the exact 22-path starting state, all 153 pre-existing leaf files, protected files, 25 unchanged fixtures, archived files, interpreter and clean-/tmp condition. STEP 1 passed all 30 checks and wrote exactly ten files. Both fixed STEP 2 witness checks passed all 30 observations with zero differences. W14's two cases are refused on HEAD and accepted by the candidate; C14's controls keep their stated outcomes. The diagnostic HEAD unittest exited 1 (51 tests, 81 failures and 4 errors); the working-tree unittest exited 0 (51 tests, OK). The HEAD extract was removed by its tempfile context manager and the following clean-/tmp check passed. STEP 3 passed all 17 checks with exactly nine frozen_scope file hashes changed.

Both registered test orders, registered conformance and registered pre-freeze development evidence commands exited 0. STEP 4's fixed evidence check passed all 451 checks without a convergence rerun: each test bundle holds 232 passing tests across ten modules with zero failures, errors and skips, interpreter identity match, and source hashes equal to the 64 frozen_scope files. All 16 pins and both receipt equalities passed. The compute concatenation SHA-256 remains f73f8d89ff76ddb14ca154e2a797d843b7c25b839ec3480812a00b5753128643; canonical conformance SHA-256 remains 35ea700df8da134b871116a901ac9bde1fe05fb2fe873b0413bde60918add200. Python 3.12.14 retains executable SHA-256 3d585b127a6fc88525560c544348226a8d96a026672e399146d604d27dbb6658 and libpython SHA-256 5fc77810923339733798abd1e9c08bd41cf77b0872a7b5c5ef71acc651b3d197. Registered streams were saved unchanged and no agent-written output verification helper was used.

STEP 5's full unmocked frozen reproduction passed all 11 checks. All 22 copied paths were byte-identical, the scratch-only clone commit was 443f3d984de484ff948f5aafffa96a62cad31746 (tree 2e4c7d8c39dc2ed94da2f85909b97289979a047a), the synthetic demonstration record SHA-256 was f1fc502c490d85ff2be1ecafd2bb6ea925055a70d027d1eee2ef314b7f9a7f6a, the registered frozen reproduction exited 0, and all 16 evidence comparisons equalled their expected objects. The four o35-reproduction- reports preserve the raw streams, listing, exact record text and sidecar, clone verification, command, working directory and exit status. The temporary directory was removed. Both 309-check post-checks passed. All six standalone clean-/tmp checks passed, in addition to STEP 0's embedded check; these results apply to the inspected area at the time of each scan. The unchanged 2r8 leaf, the o31-, o32-, o33- and o34- reports, every pre-existing content-addressed 2r9 object, protected observer/metric/notes bytes, all fixtures and all 69 archived files were preserved. STEP 5b passed all 490 checks, confirming exactly 21 modified paths and untracked tests/test_o30.py with nothing staged. This single completion entry follows that check; the fixed after6 check follows this append before packaging.

The complete report, fixed-script identities, exact commands and statuses, raw outputs, O27–O35 locations and line hashes, witness table, per-module counts, reproduction hashes, final changed-file hashes and fixed after6 leaf inventory are retained in /home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r9/o35-review-report.md and its o35- report files. Packaging is the final authorized operation and its outcome is reported separately; this entry makes no packaging-completion claim.

OPEN ITEMS: independent review and a separate operator freeze decision remain pending, with O28 freeze steps 2–4 held. Actual freeze/seal, holdout or panel authoring/sealing, a blind-author session and acceptance remain separately unauthorized. D10 remains unresolved; Part II/Stage −1b is deferred and Phase 6 is NOT_STARTED. Runtime enforcement/provisioning, Stage 0, Core, Docker and developer network execution retain their unauthorized or unresolved status. Preserve the archived interpreter packages and O29 restoration procedure. The scratch commit and synthetic demonstration record are neither a freeze nor a project seal. Nothing is frozen. All project changes remain unstaged and uncommitted; no project git write or push was performed.

## 2026-10-30 — Paper 1 Stage −1a slice 2R9 freeze (O36) and post-freeze addendum A1 (O37, dev-A1)

The operator froze slice 2R9 under O36: freeze commit 48f391b5fbe9977004b19d96cb7d9a03b5e79b5e, tree 5f346d5a8e759846925e273d77012a16b736f44c (the reviewed working-tree tree of the O35 package), parent 049bdcd2bdb02b6e4a0c9a6b5e0edb0317f9cba5, exactly the 22 reviewed paths. The external freeze record is kept outside the repository and, as the operator reports, its SHA-256 outside this computer; freeze status is stated only by that record. The operator reports that the full frozen reproduction from a standalone clone of the freeze commit reproduced all 16 pinned objects (2026-10-30).

Under O36 step (3) and O37, this documents-only run added docs/research/paper-01-addenda/paper-01-addendum-A1.md and recorded O36 and O37 verbatim after the O35 record, with the exact bytes written by a fixed script. The addendum records the errata M1–M4, the interpreter preservation closure of O28 and O29, the python-pip-wheel correction, the restoration procedure with its 2R8 demonstration and its 2R9 rerun, the timed synthetic acceptance dry run and the post-freeze rules. No frozen file changed, no registered command was run and nothing was written to the evidence store.

OPEN ITEMS: review of this slice and its commit by the operator. Blind authoring, panel sealing, a blind-author session, acceptance, runtime enforcement/provisioning, Stage 0, Core, Docker, developer network execution and paid model calls remain separately unauthorized. D10 remains unresolved; Part II/Stage −1b is deferred and Phase 6 is NOT_STARTED. The project changes of this run remain unstaged and uncommitted.

## 2026-11-05 — Paper 1 Stage −1a post-freeze addendum A2: rejection-precedence readings, instrument errata and author section (O38, O39, dev-A2)

Under O38 (decision D-236-1, option A) and O39, this documents-only run added docs/research/paper-01-addenda/paper-01-addendum-A2.md and its author section docs/research/paper-01-addenda/paper-01-addendum-A2-author-section.md, and recorded O38 and O39 verbatim after the O37 record, with the exact bytes written by a fixed script. The addendum fixes three binding readings of rejection precedence where the frozen text admits more than one code (order of the partition checks, a null member of an expectation object, integer lower bounds), each chosen to match the frozen instrument; records four instrument errata (a protocol-enrollment subset section that is not an object, a missing conditional section together with an unknown name, a local null_reasons member where the text and the instrument disagree, an export_blocks transaction carrying expectation) with the rule that no case uses those constructs; and sets the blind-author delivery to the three frozen author files plus the author section, as an operator exception to a frozen procedural provision, disclosed in the addendum, superseding for that delivery only the three-file limit of rule 5 of addendum A1 and of every statement limiting the delivery or the author's access to three files (protocol_extracts.md line 3, coverage_and_rejection_contract.md line 3, the delivery and blindness members of materials_manifest.json, the blind_author and scope.blindness members of the candidate manifest and README.md line 73), with every other condition of those statements in force and without editing any file. No frozen file changed, no registered command was run and nothing was written to the evidence store.

OPEN ITEMS: review of this slice and its commit by the operator; the alignment of the independent oracle verifier with B1–B3 and X1–X4, with a closure-only check. Blind authoring, panel sealing, a blind-author session, acceptance, runtime enforcement/provisioning, Stage 0, Core, Docker, developer network execution and paid model calls remain separately unauthorized. D10 remains unresolved; Part II/Stage −1b is deferred and Phase 6 is NOT_STARTED. The project changes of this run remain unstaged and uncommitted.

## 2026-11-10 — Paper 1 Stage −1a pure O9 rules, slice R1a (O40, dev-R1a2)

Slice R1a of the O9 runtime was implemented under O40 in the new runtime directory. The fixed STEP 1 script installed the contract and unchanged orchestrator vectors and recorded O40. The addition comprises paper01_runtime components C1–C8, shared record helpers, offline tests, and R1A_REPORT.md with contract limits and the 51-row seeded-defect table.

STEP 0 passed 349 checks. STEP 1 passed 36 checks and wrote eight files. The initial STEP 3 passed 16 tests for seeds 0, 1 and 726928196. After adding registry/context binding and missing-structure guards with two tests, the repeated fixed STEP 3 passed all 11 checks with 18 tests for each of seeds 0, 1 and 1445872674. STEP 4's unmodified temporary control passed the same 18 tests; all 51 one-line seeded defects were caught, with failures retained in the report. All four standalone clean-/tmp checks so far passed, as did STEP 0's embedded check; both temporary copies were removed by their context managers. No installed vector changed and no vector was omitted.

OPEN ITEMS: independent review and operator disposition remain pending. R1a makes no isolation or Core-behaviour claim; the fee/size constants and depth-101 wallet maturity rule remain static predictions, not execution evidence. R1b state, adapters, cache and journal, R2 enforcement/provisioning/transport, Core, Docker, network, model calls, authoring, acceptance and any further freeze require separate authorization. D10 remains unresolved. No registered instrument command, evidence-store write or project git write was performed. All changes remain unstaged and uncommitted. Final verification and packaging follow this append and are reported separately.

## 2026-11-10 — Paper 1 Stage −1a repair round R1a-fix completed under O43 (dev-R1a6)

Repair round R1a-fix of slice R1a was carried out under O41 and completed under O43. The preserved O41 changes implement X1 materialized X_D keys and identity-derived submitted sets, X2 exact outpoint types and duplicate-observation refusal, X3 amendment A1 registry bindings and key projections with typed missing-field refusals, X4 exact bounded amounts and JSON integer-token response ids, X5 recognized PSBT value validation, and X6 independent request/key expectations, signing refusal controls, route-kind checks and stronger module-state AST checks. Amendment A1 is installed. This finishing run rewrote R1A_REPORT.md with the contract limits, module and closed-name mappings, repair coverage and the fixed script's full seeded-defect section; no package, test, contract or vector bytes changed.

The O41 run stopped at its STEP 4 on the tool's argument-length limit. The O42 finishing run stopped at its STEP 4 on its own seeded-defect harness while extracting a failure excerpt. In this O43 run, STEP 0 passed all 375 precondition checks, STEP 1 passed all 37 checks and recorded O43, and STEP 2 read the existing implementation, tests and contract without code changes. STEP 3 passed all 11 checks with 26 tests for each seed 0, 1 and the recorded random seed 89156701. STEP 4 passed all 270 checks with an unmodified 26-test control and 69 of 69 seeded defects caught; the 69-row section has 83530 bytes and SHA-256 8a94e2b6b215929090c4ff6cef388cb26785406686a975eec31300a7a5b73243. The standalone clean-/tmp checks after STEPS 3 and 4 and STEP 0's embedded check passed. The temporary copy was removed. The final checks and packaging follow this append and their actual outputs are delivered in the final developer message.

OPEN ITEMS: independent review, closure and a separate operator commit decision remain pending. R1a makes no isolation or Core-behaviour claim; size/fee and depth-101 wallet maturity rules remain static predictions. R1b state/adapters/cache/journal and proposal binding, R2 enforcement/provisioning/transport, registry sealing, configuration, Bitcoin Core, Docker, network use, model calls, holdout/panel or blind authoring, further freeze and acceptance require separate authorization. D10 remains unresolved; Part II/Stage −1b is deferred and Phase 6 is NOT_STARTED. No registered instrument command, evidence-store write, protected observer/metric/fixture or pinned-note change, project git write or push was performed. All repository changes remain unstaged and uncommitted.

## 2026-11-10 — Paper 1 Stage −1a narrow repair R1a-fix2 under O44 (dev-R1a7)

The narrow repair R1a-fix2 of slice R1a was carried out under O44 after the independent closure check of the R1a-fix result. Y1 changes only Rules.check_module_state and Rules.test_x6_ast_controls in runtime/tests/test_rules.py: the T8 guard now inspects function and lambda defaults, function decorators, class decorators/bases/keywords and complete nested class bodies while excluding function and lambda bodies, with passing and refusing subtest controls. The fixed seeded-defect script regenerated the report section with C8-b corrected to disable materialized identity coalescing and three added Y1 rows for lambda defaults, function defaults and class bodies. R1A_REPORT.md records Y1–Y3 coverage and the updated results; no package, contract, vector or other test bytes changed.

STEP 0 passed all 376 checks of the delivered O43 state. STEP 1 passed all 37 checks and recorded O44. STEP 3 passed all 11 checks with 26 tests for each seed 0, 1 and the recorded random seed 3592370238. STEP 4 passed all 280 checks with an unmodified 26-test control and 72 of 72 seeded defects caught; its 72-row section is 86581 bytes with SHA-256 272aa9de525b5148104995009345abecf386b65e65317a2db843b84174f33c0c. STEP 0's embedded clean-/tmp check and the standalone checks after STEPS 3 and 4 passed, and the temporary copy was removed. Final checks and packaging follow this append; their actual results are delivered in the final developer message, with complete fixed-script outputs available to the orchestrator in the protected developer log.

OPEN ITEMS: independent closure review of R1a-fix2, operator disposition and a separate commit decision remain pending. R1a makes no isolation or Core-behaviour claim; fee/size constants and depth-101 maturity remain static predictions. R1b state/adapters/cache/journal and proposal binding, R2 enforcement/provisioning/transport, registry sealing, configuration, Core, Docker, network, model calls, holdout/panel or blind authoring, further freeze and acceptance require separate authorization. D10 remains unresolved; Part II/Stage −1b is deferred and Phase 6 is NOT_STARTED. No registered instrument command, evidence-store write, protected-file change, project git write or push was performed. All repository changes remain unstaged and uncommitted.

2026-11-11 — Paper 1 Stage −1a, dev-R1b1f: slice R1b-1 of the O9 runtime was implemented under O50, continuing the O45, O46, O47, O48 and O49 runs that stopped before completion. The delivery comprises paper01_durable (C1 through C6 and shared helpers), tests_durable, the installed R1B1_CONTRACT.md and nine expected-value files, seeded_mutations.json and the rewritten R1B1_REPORT.md. The inherited package, tests and mutation list passed unchanged; this continuation recorded O50 through the fixed STEP 1 script and rewrote the report with the fixed script's seeded-defect table.

STEP 0 passed all 388 checks with the exact stopped state, protected files, evidence and clean /tmp verified; STEP 1 passed all 41 checks and wrote only the O50 record. STEP 3 passed on its first invocation, all 20 checks: 26 unchanged R1a tests and 20 durable tests per seed, for seeds 0, 1 and recorded random seed 1258456047, with no skips, expected failures or runtime changes. Its clean-/tmp check passed. STEP 4 passed on its first invocation, all 344 checks: the unmodified 20-test control passed and all 47 of 47 seeded defects were caught in one invocation; its clean-/tmp check passed. The generated seeded-defect section has 47 rows and SHA-256 9c523cbf72dd1edd2b5600301982c43fc28034159b5cb998d9c37487594080df. No package, test or mutation-list repair or retry was required. Every fixed script ran alone; complete outputs, identities and exit statuses are preserved in the session transcript.

Open items remain the owner's adoption of the six provisional section 11 rulings after independent review and a separate commit decision; supported target selection and measured allocation evidence at provisioning (the inventory's btrfs target is unsupported); R1b-2 verification of caller-declared hashes and selected sets against dispatch content; and later lifecycle, preparation, gate and continuation work in R1b-2/R2. No additional expected-value contradiction was identified by these checks. This is synthetic offline evidence, with no isolation, Core or power-loss claim and no operational cap measurement. Nothing is frozen or accepted; all repository changes remain unstaged and uncommitted for review. No frozen file, observer, metric, fixture, R1a file or evidence-store file was changed, and no registered instrument command was run.

## 2026-11-12 — O51 R1b-1 repair run dev-R1b1g (begun 2026-11-11)

Slice R1b-1 of the O9 runtime was repaired under O51 for the closed fix list F1 to F11, after the O50 result was not approved by its two independent reviews. The package now owns caller-input snapshots, validates available clock and lifecycle evidence during replay, enforces coherent payload metadata and admission forms, preflights complete frames, retains refused-call clock observations without mutating final states, recognizes D pre-attempt terminal endings for X_D, rechecks identity on write retries, normalizes OPEN filesystem errors, preserves reserve STOP recording after dispatch failure, and completes local payload-stop cases where further recording is safe. The tests gained paired live, replay, host-observation, persistence-order and fault-injection regressions; the mutation list was updated for changed anchors and the report was rewritten with the generated seeded-defect section.

STEP 0 exited 0 with 389 checks passed, and STEP 1 exited 0 with 41 checks passed and only the prescribed O51 insertion. Both fixed STEP 3 invocations exited 0 with 20 checks passed: each ran 34 durable tests and the unchanged 26 R1a tests per seed, first for 0, 1 and 604436517, then for 0, 1 and 313546598 after the pending manifest obligation was discharged at CLOSE. An earlier development run had one test-setup error among 34 tests, corrected before fixed STEP 3. STEP 4 exited 0 on its first invocation with 347 checks passed, a passing 34-test control and all 47 seeded defects caught. Its 47-row section SHA-256 is 0edeec06abe74c0614a791de12901d6871f4df98989b6f89d1096059144ffc59. Every prescribed clean-/tmp check through STEP 4 passed. Complete outputs and verified fixed-script identities are in the developer session transcript.

Open items remain as disclosed in R1B1_REPORT.md: 20 Python files total 153647 bytes, above the 146087-byte scope threshold, so the result waits for the owner before any review; diagnostic valid-prefix reporting, recovery without frame room, further malformed-caller handling, remaining coverage and per-step e2e assertions, host-dependent seeded excerpts, the earlier runner/packaging failure and owner-controlled staging disposal, and deferred optional observations remain unresolved except for required overlaps. The six rulings and X_D clarification await owner adoption. No isolation, Core, power-loss or measured allocation claim is made; operational provisioning, R1b-2 parameter checks and later continuation remain outside this run. The existing fixture scan finding is reserved to the owner. The package, tests, mutation list and report are now unchanged from the start of this append; final-check and packaging outcomes will be reported only in the session transcript and final response. Nothing is frozen or accepted, and all changes remain unstaged and uncommitted.


## 2026-11-16 — Paper 1 Stage −1a, dev-R1b1h second repair under O52

Slice R1b-1 of the O9 runtime was repaired under O52 for the closed fix list G1 to G6, after the O51 repair was not approved by its two independent closure reviews. The package now retains component-wise clock maxima through semantic refusals, rejects fresh pre-attempt TERMINALs while STOP is pending, validates integer counters and sequence references before replay comparisons or lookups, records supplied completions with absent-payload metadata before an overwrite STOP when the journal is safe, and refuses invalid sanitized payload types with PAYLOAD_FORM. The tests add paired regression controls, exact integrity offsets and unchanged-evidence assertions, and supply the correct intervening WRITE payload to isolate the manifest/CLOSE sequencing regression. The existing F1 to F11 regressions remain. All 47 mutation anchors still match, so seeded_mutations.json is unchanged. R1B1_REPORT.md was rewritten with the G1 to G6 evidence, the fixed script's 47-row seeded-defect section, scope sizes and deferred limitations.

STEP 0 exited 0 with STEP0_CHECK PASS (0 failures of 393 checks). STEP 1 exited 0 with APPLY_R1B1H PASS (0 failures of 44 checks; files written: 1 of 1), inserting O52 through the fixed script. Development runs against the unchanged O51 package exposed the required regressions (39 tests with 10 failures and 3 errors, then 40 tests with 13 failures and 3 errors); the repaired development suite passed all 40 tests. STEP 3's first and only invocation exited 0 with RUN_TESTS PASS (0 failures of 20 checks; tests per seed: tests 26, tests_durable 40; seeds: 0 1 647555792). STEP 4's first and only invocation exited 0 with SEEDED_DEFECTS PASS (0 failures of 347 checks; 47 of 47 seeded defects caught; control 40 tests). Its generated section has SHA-256 f9823ec5ee5202afd4652b495fdc90bb5666c273682d8a89aab4629f59e57908. Both prescribed clean-/tmp checks after STEPS 3 and 4 passed. Complete outputs and verified fixed-script hashes are in the session transcript. No package, test or mutation-list change followed the STEP 3 pass.

The implementation remains eight Python files and 66,023 bytes, within O52's 80,736-byte limit; the twelve test Python files total 103,476 bytes, with per-file sizes and growth reported. Open items remain the deferred closure m-3 to m-6 and o-1 to o-5, optional short-write controls, and all earlier deferred findings not resolved by the closed lists. These include stricter replay after unwritable STOP or failed CLOSE, deeply nested JSON, failed OPEN behavior, diagnostic-prefix reporting, RECOVERED without frame room, further malformed-caller handling, remaining procedure and per-step e2e coverage, host-dependent seeded excerpts, historical runner/packaging and process deviations, and staging-directory disposition reserved to the owner. The owner's narrow scan exception disposed of the single public digest finding; unchanged packaging still must pass on this result. Allocation remains declared rather than measured; isolation, Core and power-loss claims are excluded. The six rulings remain provisional for implementation and tests, with adoption and any commit reserved to the owner after independent review. The contract, expected values, R1a package and tests, frozen files and evidence store remain unchanged. No registered instrument command, network use, provisioning, provider call, Docker or Bitcoin Core execution occurred. The result remains uncommitted and unstaged; final checks and packaging results belong only in the session transcript and final response.


## 2026-11-27 — Paper 1 Stage −1a, Slice R1b-2a1 closure (Pair 321 review & repairs)

Slice R1b-2a1 (quote-profile durable amendments over `paper01_durable`, base `f56581ec`, initial implementation committed at `bd31266e`) completed independent dual result review in parallel under Orchestration v5 on T3 Code: Claude Opus 5.5 (`xhigh`, access audit CLEAN, 0 code BLOCKERs, 45/45 mutations + 3 seeds + 400-run differential fuzz PASS) and Gemini 4 Neon (`xhigh`, access audit CLEAN, 0 code BLOCKERs, 45/45 mutations PASS). Both reviews raised one shared delivery-evidence BLOCKER (missing STEP 4 table, changed-file hashes and `PROGRESS.md` entry) and converged on minor/important edge-case fixes.

Seven bounded closure repairs were applied (`derive.py`, `profile.py`, `ledger.py`, `recovery.py`; 8 implementation modules total 112,169 bytes) with five discriminating regression tests in `tests_profile/test_closure_repairs.py`: requiring `'result'` presence in `derive.projection('gettxout', ...)`, limiting increasing-`seq` ordering in `_reads()` to `_observe()`, validating `template_value(key)` before `_profile_terminal`, validating `tip.hash`/`tip.height` in `_restore()`, rejecting non-`None` `d_outcome_seq` on `record_terminal(..., 'INCOMPLETE', ...)`, locking `outcome_of()`/`unreferenced_reads()` with integer-only key checks, and matching `intent['key']` in `derive.record()`.

Host verification confirmed: `tests` 26/26 OK, `tests_durable` 40/40 OK, `tests_profile` 21/21 OK across seeds `0`, `1` and `20261127`; all 8 fixture `SHA256SUMS` match; all 45/45 `tests_profile/seeded_mutations.json` anchors match and are caught; protected files (`observers.py`, `metrics.py`, 25 observer fixtures, `paper01_runtime/`, `tests/`, `tests_durable/`) are byte-identical. Slice R1b-2a1 is CLOSED with the five §14 rulings and §17 recorded limits; downstream obligations (§15) carry into Slice R1b-2a2.


## 2026-11-27 — Paper 1 Stage −1a, Slice R1b-2a2 implementation & closure (Pair 323)

Implemented the offline O9 quote runner (`paper01_quote/`, 6 modules) and the locked read-only durable query amendment (`paper01_durable/{ledger.py,profile.py}`). Independent dual result review (Pair 323: Claude Opus 5.5 `high` and Gemini 4 Neon `xhigh`, both access audits CLEAN) unanimously returned `APPROVED WITH NON-BLOCKING OBSERVATIONS` (0 BLOCKER, 0 IMPORTANT). Applied the bounded non-blocking closure refinements (`run_incomplete` blocker on non-stop `run_all()` aborts, `run_all(close=True)` hook for R1b-2b, `Dispatch.sent` pre-send `INTERNAL` observation guard, direct-`fund()` in-flight guards, 3 regression tests, and 3 minor contract-text errata). Isolated 3-seed verification (`0`, `1`, `20261127`) passed 132/132 tests per seed (`tests` 26, `tests_durable` 40, `tests_profile` 21, `tests_quote` 45), all 45 mutation anchors matched (`bad=0`), and protected static/runtime files remain unchanged. The runner reproduces pinned P2 byte-for-byte through frame 1174 (`gate_done`), persists the 51,562-byte coverage report, and closes with 28 dispositions, 24 prediction matches, 13 mechanical accepts, and 0 unreferenced reads. Scientific acceptance remains blocked by `signing_checks_not_implemented` pending Slice R1b-2b. Slice R1b-2a2 is CLOSED.


## 2026-11-27 — Paper 1 Stage −1a, Slice R1b-2b1 implementation & closure (Pair 325)

Implemented the opt-in signing durable profile (`paper01_o9_signing_profile_v1`, `derive_signing.py` 17,972 B <= 18,000 B, five amended durable modules 97,294 B <= 97,429 B, +17,865 B growth, 1-line `INVENTORY` addition in `tests_profile/test_inventory.py`, and `tests_signing_durable/`). Pair 325 dual independent result review (Claude Opus 5.5 `high`: APPROVED WITH NON-BLOCKING OBSERVATIONS; Gemini 4 Neon `xhigh`: 1 IMPORTANT replay-integrity fix at `recovery.py:236-237` + 1 MINOR test-coverage gap) closed by deleting the two overly broad `failed_append` override lines in `recovery.py` (-65 B) and adding 3 regression tests. Isolated 3-seed verification (`0`, `1`, `20261127`) passed 165/165 tests per seed (`tests` 26, `tests_durable` 40, `tests_profile` 21, `tests_quote` 45, `tests_signing_durable` 33), 45/45 mutation anchors matched (`bad=0`), AST purity passed, and protected files remain unchanged. Report SHA-256: `f562ff240c00a880b738296458812be38a9fa697f479ce25948a5d6511723c17`. Slice R1b-2b1 is CLOSED.


## 2026-11-27 — Paper 1 Stage −1a, Slice R1b-2b2 implementation & closure (Pair 327)

Implemented the offline signing and preparation runner (`paper01_signing/`, 6 modules, 36,175 B ≤ 38,000 B) and the in-memory Core mock suite (`tests_signing/`, 4 modules, 46,465 B, 23 tests). Independent dual result review (Pair 327: Claude Opus 5.5 `high` and Gemini 4 Neon `high`, both access audits clean) unanimously returned `APPROVED WITH NON-BLOCKING OBSERVATIONS` (0 BLOCKER, 0 IMPORTANT). Applied the bounded closure refinements (`close_failed` returning `persisted=False`, optional validated `evidence_kind` kwarg on `SigningRunner.__init__` for Slice R2 forward compatibility, regression tests for `proposal_failed`, `close_failed`, `getblock` bad preparation inspection, and full `._*` private-attribute AST verification). Isolated 3-seed verification (`0`, `1`, `20261127`) passed 188/188 tests per seed (564 total executions: `tests` 26, `tests_durable` 40, `tests_profile` 21, `tests_quote` 45, `tests_signing_durable` 33, `tests_signing` 23), all 45 mutation anchors matched (`bad=0`), and protected paths have zero diff. The clean mock run produced 28 quote dispositions, 13 mechanical accepts, four signed slots, exact F4 measurements, and `{'accepted': True, 'blockers': []}`; recovery returned `CLOSED` with zero orphans.

The full-file SHA-256 of `research-instruments/paper01_stage_minus1/runtime/R1B2B2_REPORT.md` is `efdf22316b795b5c9a412a25f8ba286a944adddc916d8e506d055bbf6993f5be`. Slice R1b-2b2 is CLOSED.


## 2026-11-27 — Paper 1 Stage −1a, Slice R2 live O9 implementation & closure (Pair 329)

Implemented the five-module `paper01_live` adapter (44,936 B ≤ 45,000 B) with pre-authentication Linux process and socket attestation, per-role Core whitelists, verified offline snapshot restores, and `tmpfs` ledger recording with byte-verified evidence export. The authoritative pinned Bitcoin Core v30.3 host-loopback run (`code_digest` `cb61be32…`, exported to `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-authoritative`) produced 12 clean launches, 11 verified restores, 28 quote dispositions, 24 prediction matches, 13 mechanical accepts, and 4 signed checks (`3165/792`, `437/110`, `561/141`, `4626/1157`, all `allowed=True`, 0 validation broadcasts). Live scientific acceptance was true and export recovery was `CLOSED` with zero orphans. Both `X_short` attempts returned Core HTTP 200 error `-4`. The report retains the pre-freeze run and the different S4 automatic input sets across the two draws, plus explicit `P-FROZEN` (28/28 unchanged `getwalletinfo` checks) and host-loopback scope boundaries.

Independent dual result review (Pair 329: Claude Opus 5.5 `high` and Gemini 4 Neon `high`, both access audits clean) unanimously returned `APPROVED WITH NON-BLOCKING OBSERVATIONS` (`0 BLOCKER`, `0 IMPORTANT`). Closure hardened `tests_live/test_isolation.py:test_fs_detection` against `$HOME` on `tmpfs` and added reporting clarifications while keeping all five `paper01_live/*.py` modules byte-identical to the authoritative `code_digest`. All 7 real-Core live tests and all 188 earlier tests per seed (`0`, `1`, `20261127`) passed, all 45 mutation anchors matched (`bad=0`), the contract copy is byte-identical, and protected paths have zero diff. The full-file SHA-256 of `research-instruments/paper01_stage_minus1/runtime/R2_REPORT.md` is `36dc874497d62c3553b5cf1c19994da0e897fce78bb3f0f6338268a57b4f0dab`. Slice R2 is CLOSED.


## 2026-11-27 — Paper 1 Stage −1a, Slice R3 live O9 14-case validation & closure (Pair 331)

Implemented the full §I.5 14-case O9 contract-validation suite and seven-axis cross-case matrix (`paper01_o9_cases/`, six modules, 71,965 B ≤ 72,000 B) and `tests_o9_cases/test_o9_14cases.py` against pinned Bitcoin Core v30.3 regtest. Independent dual result review (Pair 331: Claude Opus 5.5 `high` — `APPROVED WITH NON-BLOCKING OBSERVATIONS` including independent raw PSBT/SegWit re-derivation and unexported live reproduction; Gemini 4 Neon `high` — `NOT APPROVED` solely on 1 `IMPORTANT` formula typo; both access audits clean) converged on a `-1` sat SegWit non-input header typo in `R3_CONTRACT.md:74` / `suites.py:99` (`68*n + 10 + 31*m` vs Core's `68*n + 11 + 31*m`). Closure applied the 1-character `+10 -> +11` fix in `suites.py:99` (0 net bytes), added deterministic mechanical-invariant assertions in `test_o9_14cases.py`, folded all report clarifications, kept the pre-closure `r3-o9-14cases/` bundle untouched, and exported the authoritative closure bundle to `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r3-o9-14cases-authoritative/` (`code_digest` `56339bdf258e9a8620117ddda5321c3ac9443a1da3cee3281af4341ddbf207ff`, 1,589 verified manifest files, `0700`/`0600` modes, zero disclosure leaks).

The authoritative Core v30.3 run (29 attested clean launches, 23 verified restores, 0 validation broadcasts, 51.6 s) passed mechanical integrity across 238/238 prospective cells: confirmed `D`/`X_D` parity passed **52/52**; C03 verified exact `bnb` (`710/711`) → `knapsack` (`712`) and live `979` → `980` change transitions; C08 confirmed 6/6 protected adapter refusals while raw Core returned `-4` only on foreign and proposed the other five; C14 verified `110` sat / `110` vB (`437` WU) `MANUAL_OK` and 3/3 negative rejections including the Core-allowed `111`-sat near miss; and unconfirmed C10-B shared-parent funding diverged **4/4** (`279` vs `350` sats, `+71` sat parent deficit consistent with `SetBumpFeeDiscount` on automatic but not preset funding), recorded honestly as isolated Case 10 contract-invalidation evidence supporting confirmed-only Stage 0 (O10). Full verification passed `tests_o9_cases`, 7/7 R2 `tests_live` (`PAPER01_R2_EXPORT` unset), 564/564 offline regression executions across seeds `0`, `1`, `20261127`, and 45/45 mutation anchors (`bad=0`), with zero diff on protected paths. Slice R3 is CLOSED. See [R3_REPORT.md](research-instruments/paper01_stage_minus1/runtime/R3_REPORT.md).

## 2026-11-27 — Paper 1 Stage −1a, Slice R4 preliminary development bank & closure (Pair 333)

Implemented the ten-state preliminary development bank (`paper01_bank/`, 6 modules, 87,387 B ≤ 100,000 B, authoritative `code_digest` `5f4c3fc1a14083b894e2fce59703afc5bb3ba783a36f80938fee1b90e8054e43`), shared-base 3-arm chain-independence comparison, exact bounded `P` solver up to 16 UTXOs (65,535 subsets) with proof catalogues and certificates, and frozen `paper01_static` metric evaluation (`REPORT-ONLY`, D2 & D10 open). The authoritative Bitcoin Core v30.3 export (`/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/`, manifest SHA-256 `a569eb67d44394105ac8b85e9a33743cbad7133b81935316024d10297e2494fc`, 7,666 files) verified 20 searches across 142,080 disjoint subset dispositions (including 264 direct exhaustive controls), established 16 present / 4 absent / 0 unresolved immediate decision opportunities, demonstrated `P` reducing components vs `D` in 12/18 jointly funded cells with 24/24 `D`/`X_D` structural parity (`diffs == []`), confirmed shared-base preparation order alters tips/confirmations/quote keys (grounding `per_state_isolated`), and passed all **11 mechanical gates** (plus 5 `REPORT-ONLY (D10 OPEN)` rows and 1 `NOT_EVALUATED` acceptance-holdout row). Independent dual result review (Pair 333: Claude Opus 5.5 `high` and Gemini 4 Neon `high`, both `APPROVED WITH NON-BLOCKING OBSERVATIONS`, 0 blockers, 0 importants, both access audits clean) independently re-proved all 142,080 masks, 7,666 manifest hashes, and 162/162 observer records directly from raw PSBTs. Closure fixed the prose gate count (`12 -> 11`), documented the `DEV-06..DEV-09` prep-signing deviation (`21..37` vs `<= 15` contract note, within the 40-signing hard cap), `DEV-04` single-state own-change coverage, `DEV-07` L3 tie-break, `320 -> 317` content-addressed raw dedup, and Stage 0 gate-hardening items without touching `paper01_bank/*.py`. Verification passed 6/6 bank tests, 1/1 R3 live test, 7/7 R2 live tests, 564/564 seeded offline executions, and 45/45 mutation anchors (`bad=0`), with zero diff on protected paths. Slice R4 is CLOSED (D2 & D10 remain open pending operator scientific decision). See [R4_REPORT.md](research-instruments/paper01_stage_minus1/runtime/R4_REPORT.md).

## 2026-11-28 — Paper 1 Stage −1a, O40 & Addendum A3: D2 adoption and D10 static acceptance criteria (Pair 334)

Recorded operator decision **O40** verbatim (*"Fem el recomenat i per el D10 discuteix amb els models a veure quin penseu que es els millors vvalors tu tens la ultima paraula ara m'en vaig a dormir aixi que vull que segueixis fent com fins ara que no has necesitat de la meva presencia devant del dubte fes el recomenat i el que pensis que es millor"*) and completed blind three-family scientific consultation (Pair 334: Gemini 4 Neon sealed pre-discussion position `seals=316`, Codex `gpt-6.2-sol` `high`, and Claude `claude-opus-5-5` `high`; all access audits clean). Published versioned post-freeze addendum [paper-01-addendum-A3.md](docs/research/paper-01-addenda/paper-01-addendum-A3.md) outside the frozen scope (zero frozen files edited; zero acceptance-holdout states evaluated under O11), adopting D2's actor-local receipt-tag + own-change contract (with `information_matched_under_D2` gated on Slice R5 render-then-recompute parity, zero non-actor `H_std` bridging, and in-run metamorphic truth relabeling), freezing all five D10 static `PASS`/`FAIL` acceptance rows across `c10` and `c1` (including R3 C03's `0 <= E <= 1,100` sat surplus ceiling, `E == 0` with change, non-dominance clean-range floors at both `c10` and `c1`, observer-ladder confirmation, and leave-one-out `Δc` guards), and specifying the 32-state (64-cell, 2-batch) prospective Stage 0 acceptance-holdout bank including a dedicated 5-state tag-discordant anti-shortcut stratum, 5 own-change states, and fee-boundary/multi-UTXO-single-component negative controls. One-shot acceptance-holdout execution remains held for operator review; proceeding autonomously to §I.8 Stage 0 offline readiness (Slice R5).

## 2026-11-28 — Paper 1 Stage −1a, Slice R5 offline interface readiness CLOSED (Pair 336)

Implemented and closed the Stage 0 offline interface readiness package (`paper01_readiness/`, 6 modules, 71,455 / 72,000 bytes; `tests_readiness/`, 18 tests × 3 seeds = 54/54 PASS) covering the copy-only observation renderer, D2 parity/zero-bridging/metamorphic/tag-mirroring audits, D3 exogenous display-permutation audit, D4 6-arm stimulus framing & neutrality audit, and D5 read-only manual calculator & exact-path validator. Independent Pair 336 dual result review (Claude Opus 5.5 `high`: `APPROVED WITH NON-BLOCKING OBSERVATIONS`; Gemini 4 Neon `high`: `NOT APPROVED` for 1 `IMPORTANT` manual-validator edge case; 0 `BLOCKER`s across both) converged on two `IMPORTANT` items and four `MINOR` tightenings, all resolved and re-verified before local closure: (1) `_output_shape()` now requires `isinstance(address, str)` and `integer(value_sats, 1)`, rejecting non-positive satoshis and non-string addresses at `SCHEMA_INVALID` with `arithmetic` populated on `OUTPUT_DUST`; (2) `audit_d2_metamorphic()` now projects a fresh `ObservationInput` from each `prepare_bundle(..., source_aliases=...)` run (with a negative-control leaky builder verified to fail) and imports `prepare_bundle` lazily; (3) `manual_exact_fee_sat_vb` is enforced against `manual_mode` in both `_read_policy` and `assemble_arm_context`; (4) `verify_ref_manifest` fails closed on `owned_destinations=None` in manual mode; (5) `_text_pattern` catches underscore-prefixed forbidden tokens (`state_A00`, `my_owner`); (6) `_render_default` cross-checks feasible obligation payment, owned change, and conservation while rejecting actor-owned recipients; and (7) `test_tag_mirroring_directions` also runs `audit_d2_parity` across all synthetic tag-discordant fixtures. The read-only R4 audit passed 20/20 cells (`4f848d4a…114f`) and matched 36/36 archived modeled sizes with `r4-dev-bank/` untouched (`a569eb67…94fc`). Stage 0 and D2 matching (`richer_information_reference_d2_matching_unresolved`) remain open pending the holdout. See [R5_REPORT.md](research-instruments/paper01_stage_minus1/runtime/R5_REPORT.md).

## 2026-11-28 — Paper 1 Stage −1a, Slice R6 offline Stage 0 readiness CLOSED (Pair 338)

Implemented and closed the offline Stage 0 simulator and decision harness (`paper01_stage0_sim/`, 8 modules, 109,647 / 112,000 bytes; `tests_stage0_sim/`, 20 tests × 3 seeds = 60/60 PASS with scoped `sys.addaudithook` `DENIED=[]`) covering the closed D8 attempt/quote/tool ledger with two-step O9 override quote disclosure (`override_inputs` → `accept_override_quote`), offline fake/request-bound replay transport with lossless raw byte capture, D15 recorded-input resume and whole-quartet replacement with attrition logging, unmodified `paper01_static` hypothetical scoring, replicate-matched Manski bounds and stratified whole-state bootstrap, static D17 decision engine exercising all five provisional verdicts (`GO`, `EXTEND_ONCE`, `STOP_EQUIVALENT`, `NO_GO_INCONCLUSIVE`, `REDESIGN`) across seven exact scenarios, prospective balanced manual subset selection, and read-only 14-cell R4 compatibility audit (`DEV-02..06`, `DEV-09`, `DEV-10` × `c10`/`c1`, `manifest.json` unchanged at `a569eb67…94fc`). Independent Pair 338 dual result review (Claude Opus 5.5 `high` and Gemini 4 Neon `high`; 0 `BLOCKER`s across both, both access audits clean) converged on five surgical `IMPORTANT` fixes — all resolved, formatted cleanly under the 112,000 B cap, and regression-tested before local closure: (1) scoped `PARTIAL_AMBIGUOUS_DELIVERY` recoding in `provider.py` strictly to retryable/truncated transport errors so non-retryable `SNAPSHOT_CORRUPT`, `PROVIDER_4XX_TRANSPORT`, `PROVIDER_VERSION_DRIFT`, and `RESOLUTION_UNVERIFIABLE` preserve exact attribution under default `safe_replay_verified=False` (removing `safe_replay_verified=True` from `fixtures.py:CORRUPT`); (2) normalized manual output addresses via decoded Bech32 P2WPKH script in `ledger.py` and `scoring.py` while preserving raw `submitted_address` verbatim so valid uppercase Bech32 proposals label payment/change correctly and score end-to-end; (3) changed `QUOTE_QUOTA_EXHAUSTED` in `ledger.py` to emit `quote_error` feedback without consuming a submission, preserving `first_submission_valid` and permitting `accept_default`/`abandon` on remaining submissions; (4) added fail-closed `ORDER_EVIDENCE_MISSING` in `missingness.py` whenever `paired_arm_count == 0` or `missing_order_pairs_count > 0`; and (5) bound per-state `retained_state_digests` (`planned_replicate_id`, scores, session IDs, response SHA-256s) into `extension_record` and verified them inside `_extension()` against silent retained-state tampering. Two non-blocking minor notes are documented in `R6_REPORT.md` for Slice R7 reconciliation (mapping `R6_CONTRACT.md`'s provisional `A3_STRATA` labels to Addendum A3 §3's verbatim 7 strata, and the read-only `paper01_static.metrics.complete` import). Stage 0, D2 matching (`richer_information_reference_d2_matching_unresolved`), and acceptance-holdout evaluation (`acceptance_holdout_evaluated = False`) remain open. See [R6_REPORT.md](research-instruments/paper01_stage_minus1/runtime/R6_REPORT.md).

## 2026-11-28 — Paper 1 Stage −1a, Slice R7 offline Stage 0 bank CLOSED (Pair 340)

Implemented and closed the offline prospective Stage 0 bank specification, analytical preflight verifier, Addendum A3 §2 exact-rational D10 evaluator, 12 hardened mechanical gates, allowlisted read-only R4 archive audit, and synthetic verification suite (`paper01_stage0_bank/`, 8 modules, 118,157 / 120,000 bytes; `tests_stage0_bank/`, 19 tests × 3 seeds = 57/57 PASS with scoped `sys.addaudithook` `DENIED=[]`). Registered all 32 prospective Stage 0 acceptance-holdout states in two 16-state batches (`registry_sha256` `47dad698b9e9d6bae46f909d84e091721276cc7b8010970b51e993c2f68becf9`, seed `20261128`, 0 structural overlap with R4) and verified all 32 states offline: 30 certified lexicographic optima, 2 certified infeasible controls, 28 present / 4 absent / 0 unresolved decision opportunities, 1,056 projected exact funding calls (peak 130/state ≤ 192; bank-wide ≤ 2,500), peak 25 prep signings (≤ 38 vs 40 hard cap), and 32/32 D2 parity, zero-bridging, split/merge metamorphic, D3, D4, and tag-discordance passes. The fixed synthetic test bank passed all 32 enumerated D10 sub-clauses (`SYNTHETIC_PASS`; contract prose states 27 while enumerating 32 IDs `1a..5e`, all 32 verified) and all 12 mechanical gates (`disclosure_scan_clean=True`). The read-only R4 archive audit (`manifest.json` unchanged at `a569eb67d44394105ac8b85e9a33743cbad7133b81935316024d10297e2494fc`, 33 allowlisted files verified without touching `restricted/`) reproduced the expected A3 §5 sanity-check outcomes (`DEVELOPMENT_SANITY_FAIL`, exact substantive fail set `{1d, 1e, 2d, 2e, 2g, 3b, 3e, 3f, 4a, 5d}`, legacy set `{2f, 4f_baseline, 4g, 5d_signing}`, 10/10 prep-signing matches, and 288/288 exact funder rows) **except 3h (`4/9` observed on `DEV-04, DEV-05, DEV-08, DEV-09` vs `3/9` stated in frozen Addendum A3 §5; disclosed in `R7_REPORT.md`)**. Independent Pair 340 dual result review (Claude Opus 5.5 `high` and Gemini 4 Neon `high`, both `APPROVED WITH NON-BLOCKING OBSERVATIONS`, 0 `BLOCKER`s, both access audits 100% clean) surfaced nine surgical defensive tightenings — all implemented, trimmed cleanly under the 120,000 B cap, and regression-tested (`test_pair340_closure_regressions`) before local closure: (1) `_witnesses()` now re-derives feasible L1 levels from the checksum-verified catalogue for every status (`present`/`absent`/`unresolved`), blocking post-hoc `absent` relabeling after a lost `D` quote; (2) `DEVELOPMENT_SANITY_CHECK` mode now refuses `verdict_scope='ACCEPTANCE_HOLDOUT'`, requires `DEV-01..DEV-10` development-only registries/states and pinned `r4_manifest_sha256` on both registry and report, closing the O40/O11 holdout-lock bypass; (3) `SYNTHETIC_FIXTURE_ONLY` mode now enforces full `GOVERNANCE` parity, `report/state/cell` `simulated=True`, and `D['simulated_test_vector'] is True`; (4) `4e` requires `bool(funded_d)` to prevent vacuous `PASS`; (5) `_proposal_bounds()` (`5b`) and `_validation()` (`5d`) validate `integer(modeled_weight, 1)` and `(modeled_weight + 3) // 4 == modeled_vsize`; (6) `1a` (`L1_components`) and `2a` (`H_std_common_cohort`) reject bool-as-int values; (7) `_eligible()` enforces fail-closed UTXO flags and binds eligible outpoints/values to `catalogue['bit_order']` + `catalogue_sha256` in `5b`/`5e`; (8) `scan_stage0_bundle()` rejects empty `passwords=()`; and (9) `_chain_design()` enforces cross-launch PID uniqueness across both state launches and `validation_clones`. Post-fix 3-seed verification passed **186/186** (`tests_stage0_bank` 57/57, `tests_readiness` 54/54, `tests_stage0_sim` 60/60, `OfflineControls` 15/15; `DENIED=[]`, 0 bytecode files, 0 Core launches, 0 holdout evaluations). Slice R7 is CLOSED; live acceptance-holdout execution, D2 matching (`richer_information_reference_d2_matching_unresolved`), Stage 0 freeze, and release authorization remain held for operator sign-off. See [R7_REPORT.md](research-instruments/paper01_stage_minus1/runtime/R7_REPORT.md).
