# Bitcoin Village Simulation Progress

Last updated: 2026-09-08

## Current state

- Project status: `ACTIVE`
- Canonical plan status: `APPROVED`
- Approved design: `IMPLEMENTATION_PHASES.md`
- Phase 0 implementation: `APPROVED`
- Phase 1 implementation: `APPROVED`; plan `APPROVED`
- Phase 2 implementation: `APPROVED`; plan `APPROVED`
- Phase 3 implementation: `APPROVED`; plan `APPROVED`
- Phase 4 implementation: `APPROVED`; plan `APPROVED`
- Phase 5 implementation: `NOT_STARTED`; phase-specific plan `APPROVED`
- Phase 6 implementation: `NOT_STARTED`; phase-specific plan `NOT_STARTED`
- Runtime implementation: Phase 1 security/configuration, the isolated Phase 2 Bitcoin Core foundation, the Phase 3 internal gateway/deterministic bootstrap, and the Phase 4 actor capability/wallet-isolation boundary; no simulator runtime
- Review rule: phase-specific plan approval and preceding-phase approval are both required; exactly one implementation phase per run; never self-approve

Phase 0 created the independent project boundary, canonical documentation, dependency/test skeleton, evidence record, and nested Git repository. Phase 1 implemented the security/configuration boundary. Phase 2 implements the isolated Bitcoin Core 30.3 regtest foundation. Phase 3 implements the internal gateway and deterministic administrative bootstrap through a sealed height-102 closed-supply checkpoint. Phase 4 implements actor capabilities, isolated encrypted P2WPKH wallets, chain-neutral adoption, neutral wallet views, explicit addresses, and exact persistent reservations. Every simulator, LLM, world/event persistence, economy, cognition, government, evaluator, administrator, transaction/signing, and experiment behavior remains unimplemented.

## Phase status

| Phase | Title | Status |
| ---: | --- | --- |
| 0 | Project skeleton and canonical ownership | `APPROVED` |
| 1 | Security and configuration foundation | `APPROVED` — plan `APPROVED` |
| 2 | Dockerized Bitcoin Core 30.3 | `APPROVED` — plan `APPROVED` |
| 3 | Bitcoin gateway and deterministic bootstrap | `APPROVED` — plan `APPROVED` |
| 4 | Actor wallet isolation | `APPROVED` — plan `APPROVED` |
| 5 | Event engine and persistence | `NOT_STARTED` — plan `APPROVED` |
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
