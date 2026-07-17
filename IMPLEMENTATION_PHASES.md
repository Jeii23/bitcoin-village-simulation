# Bitcoin Village Simulation — Approved Implementation Plan

- Plan status: APPROVED by implementation request on 2026-07-16
- Previous implementation phase: Phase 0 — APPROVED
- Current implementation phase: Phase 1 — READY_FOR_REVIEW; phase-specific plan APPROVED
- Next phase: Phase 2 — NOT_STARTED; phase-specific plan not prepared
Canonical owner: bitcoin-village-simulation/

This is the canonical architecture and implementation plan. The root BITCOIN_VILLAGE_SIMULATION_PLAN.md is only a pointer to this file.

## Execution protocol

- Execute exactly one implementation phase per run.
- Before implementing Phase 1 or any later phase, create a dedicated `docs/phases/phase-XX-<slug>.md` execution plan in a planning-only run and stop for review. Phase 0 is grandfathered because this requirement was adopted after its implementation.
- Every phase-specific plan must contain the objective, rationale, dependencies, exact ordered tasks, exact files, interfaces and data schemas, RPC calls or service endpoints, unit/integration/security/end-to-end tests, research invariants, failure cases, acceptance criteria, expected evidence, explicit non-goals, and rollback or recovery procedure.
- Phase-plan status follows `DRAFT` → `PLAN_READY_FOR_REVIEW` → `APPROVED`; implementation status separately follows `NOT_STARTED` → `IN_PROGRESS` → `READY_FOR_REVIEW` → `APPROVED`.
- A phase may enter `IN_PROGRESS` only after its phase-specific plan and the preceding implementation phase are explicitly approved. Preparing a phase plan does not authorize implementation.
- Stay within that phase's files, objectives, and non-goals.
- Update project PROGRESS.md and add reviewable evidence under docs/evidence/.
- Stop at READY_FOR_REVIEW.
- Never self-approve a phase or begin the next phase without Jaume's explicit approval.
- Leave unrelated workspace projects unchanged.

## 1. Executive summary

Build bitcoin-village-simulation/ as a separate Python 3.12 research project. It will simulate a Bitcoin-only village whose inhabitants use autonomous LLM agents, while a deterministic engine controls physical and accounting truth.

Principal decisions:

- Use one isolated Bitcoin Core 30.3 regtest node with multiple encrypted descriptor wallets.
- Put all signing-capable RPC operations behind a capability-enforcing Bitcoin gateway. LLMs never receive RPC credentials or routine wallet secrets; a narrowly authorized owner-only plaintext inspection may expose fictitious regtest backup material when the run explicitly enables that research condition.
- Leave bitcoin-agent-project/ unchanged and xpub-only.
- Use strict structured actions rather than allowing LLMs to mutate state directly.
- Require inhabitants to choose every transaction input and output, including any change; deterministic Bitcoin code performs only protocol-level mechanics and never funds or repairs a transaction automatically.
- Treat SQLite as transactional state, JSONL as an append-only hash-chained audit export, and private daily snapshots as the exact replay boundary.
- Begin with a scripted and then LLM-backed three-inhabitant vertical slice.
- Integrate the existing TxPrivScore through a read-only adapter; integrate clustering and Boltzmann only in later phases.
- Run exactly one implementation phase at a time and stop at READY_FOR_REVIEW.

Success means the simulator is operational, measurable, reproducible, secret-safe, extensible, and capable of producing paper-quality experimental artifacts—not merely plausible agent dialogue.

## 2. Research question and hypotheses

Research question:

> How do privacy practices and on-chain transaction patterns emerge when LLM agents, without explicit prior instruction about Bitcoin privacy heuristics, autonomously manage a circular economy based exclusively on Bitcoin?

Initial hypotheses:

- H1: Agents with heterogeneous privacy concern will produce measurably different address reuse, wallet separation, input-selection, and transaction-structure patterns without named heuristic instruction.
- H2: A neutral surveillance concern will change on-chain behavior relative to an otherwise identical control prompt, potentially at an economic or operational cost.
- H3: A government agent restricted to low-level public evidence will improve its entity hypotheses over time but will retain meaningful false-positive and over-clustering rates.
- H4: Private communication and trust relationships will affect how discovered practices spread through the village.
- H5: Liquidity pressure, tax obligations, debt, and unmet needs will sometimes override privacy preferences.
- H6: Pretrained model knowledge will remain a non-removable confound, but probes and explicit explanations can separate likely prior knowledge from observations made during the run.

Core acceptance criteria:

- The vertical slice completes decision → agreement → invoice → UTXO selection → PSBT → signing → preflight → broadcast → mempool acceptance → delivery → block → government observation → evaluator record → administrator summary.
- An exact replay restores the same initial private snapshot and consumes recorded model responses without contacting OpenRouter.
- Government and inhabitant prompts never receive evaluator-only labels.
- No ordinary prompt, log, trace, report, or public export contains wallet secrets or API credentials.
- The original agent remains byte-for-byte untouched during the new project's implementation.

## 3. Repository audit

Inspected areas:

- Root workspace guidance: README.md, PROJECTS.md, PROGRESS.md, AGENTS.md, and paper/WRITING_GUIDE.md.
- Existing agent, PSBT code, tests, experiment runner, wallet baseline adapters, and project documentation under bitcoin-agent-project/.
- TxPrivScore implementation, methodology, and tests under analysis/scoring/.
- Clustering and change-heuristic scripts under analysis/clustering/.
- Fingerprinting, raw transaction, signing, broadcasting, and Core RPC scripts under analysis/fingerprinting/.
- The local Boltzmann checkout under tools/boltzmann/.
- Historical Electrum seed/funding tooling under TFM/.
- Existing ignore rules and secret-bearing configuration surfaces, without reading or reproducing .env values.

Audited evidence:

- bitcoin-agent-project is clean at commit 6bae34ebb68e8f2ea15c56e3bc39aad37e7ae5a4.
- Focused agent/PSBT/wallet tests passed: 34 passed.
- TxPrivScore tests passed: 67 passed.
- The complete agent suite did not finish: tests/test_agent_psbt_decode_flow.py hangs after configuring the agent. The new project must not instantiate real provider clients in offline tests.
- privacy_scorer_v2.py is the canonical offline scorer, SHA-256 9b473c2e73e3b536a0b4e467ca244474f13015b521996f10c77dde0432c7bb5b.
- The scorer accepts mainnet/testnet, not a regtest literal. The village adapter must use testnet key semantics and prove regtest P2WPKH compatibility with golden fixtures.
- The current PSBT builder does not consistently accept bcrt1 addresses and exposes arbitrary scripts, RBF, and PSBT metadata. It is unsuitable for the baseline wallet boundary.
- Boltzmann is at commit ed0b649c6ca4abf0cecb69467de6c4e97e847904 with two pre-existing local modifications. Those files must remain untouched.
- The existing ignored and untracked .env has mode 0644. New secret files must use 0600.
- No .env.example currently exists in the agent project.
- Legacy fingerprinting files contain hardcoded lab RPC credentials and direct signing/broadcasting paths. Their values must never be copied. Those credentials should be treated as potentially compromised and rotated separately.
- Docker and Compose clients are installed, but the audited sandbox could not access the Docker daemon. Compose verification requires an environment with Docker access.

## 4. Reuse matrix

| Component | Classification | Planned use |
| --- | --- | --- |
| Workspace/project documentation and writing guide | Reusable without modification | Apply documentation placement, scientific caution, and terminology rules. |
| analysis/scoring/privacy_scorer_v2.py and methodology | Reusable after adaptation | Call through a narrow adapter, pin the file hash, use network=testnet for regtest-compatible scripts, and preserve fee sanity as separate from privacy. |
| TxPrivScore tests/golden vectors | Reusable after adaptation | Add village-owned adapter tests without changing historical scorer tests. |
| experiment_runner.py retry, accounting, and ordered-result ideas | Useful only as reference | Reimplement direct OpenRouter calls, deterministic ordering, and safer prompt storage in the new project. |
| wallet_baseline_runner.py Core RPC errors and PSBT validation | Reusable after extraction or adaptation | Reuse design patterns, not imports; its watch-only enforcement is incompatible with village signing. |
| bitcoin_ai_agent.py LLM factory and token accounting | Useful only as reference | Do not import the LangGraph agent, history model, xpub tools, web explorer access, or system prompt. |
| psbt_creator.py, address derivation, codec | Useful only as reference | Prefer Bitcoin Core RPC. Existing network assumptions and arbitrary-script surface are inappropriate. |
| Existing agent tests | Useful only as reference | Preserve original tests; adopt fixture-driven provider tests and avoid the hanging test pattern. |
| analysis/clustering/* | Useful only as reference | Reimplement required heuristics over typed satoshi-based transaction records; old scripts use float/pickle schemas, fixed paths, and limited tests. |
| analysis/fingerprinting/offline_adapter.py | Reusable after adaptation | Reuse normalization concepts, replacing float BTC, approximate address handling, and missing regtest support. |
| labnet_fingerprinting.py and tx_parser.py | Useful only as reference | Extract only reviewed feature definitions into deterministic evaluator modules. |
| rawtxs.py, sendtoaddress.py, legacy bitcoin_core.py | Incompatible with the new security model | Direct signing/broadcast, broad RPC, hardcoded endpoints, and credential-bearing source. Leave untouched. |
| TFM/fund_seed_utxo_set.py | Required to remain completely untouched | Historical seed-handling/faucet tool; reference deterministic manifest ideas only. |
| tools/boltzmann working tree | Reusable after extraction or adaptation | Later build an isolated image from the pinned clean commit plus an explicit reviewed compatibility patch; do not alter the existing dirty checkout. |
| Electrum/Sparrow/Wasabi tooling | Useful only as reference | Excluded from v1; the baseline uses Bitcoin Core wallets only. |
| Existing model price CSV | Useful only as reference | Do not reuse as current pricing. Prefer actual provider-reported cost and a separately versioned optional price table. |
| bitcoin-agent-project/ as a whole | Required to remain completely untouched | No signing, private keys, broadcasting, schema migration, or shared .env coupling. |

## 5. Non-goals

The initial implementation excludes:

- Mainnet, public testnet, or real-value funds.
- Lightning, sidechains, P2TR, mixed scripts, arbitrary scripts, RBF, CPFP, and artificial congestion.
- Families, death, permanent removal, and separate corporate legal entities.
- Theft, key theft, merchant fraud, intentional purchase double-spends, or scams.
- Web UI and unrestricted shell/Core RPC access.
- Runtime code generation or administrator-created executable features.
- Agent web browsing or OpenRouter web-search plugins.
- Automatic privacy recommendations from the wallet layer.
- Editing existing research projects to create shared packages prematurely.
- Drafting a paper before stable experimental results exist.

## 5.1. Locked baseline decisions

The following decisions are non-regression constraints for later phase plans:

- Keep `bitcoin-village-simulation/` separate and leave the original `bitcoin-agent-project/` xpub-only, watch-only, and unsigned-PSBT.
- Use Bitcoin Core 30.3 regtest through Docker Compose for the baseline and reserve Core 31.x cluster-mempool behavior for a later comparison.
- Use P2WPKH only, an exact fee target of 1 sat/vB, unconfirmed-output spending, zero-confirmation commercial acceptance after mempool evidence, no RBF or CPFP, and a closed village money supply.
- Run at most one mining action at the end of each simulated day: mine exactly one block when the mempool is non-empty and record a no-op when it is empty.
- Use approximately fifteen inhabitants in the complete scenario, with one configured OpenRouter model/provider shared by all inhabitants. A separately configured, potentially stronger administrator model may produce read-only answers or narrative summaries but may not mutate the world.
- Give the government only low-level evidence and no preprogrammed named privacy heuristics. Keep complete ground truth in an omniscient evaluator that is causally separated from government and agent projections.
- Keep the interactive administrator neutral and query-only. Village-centre request adjudication is a separate policy-enveloped component with only deterministic eligible outcomes and next-day effects.
- Use SQLite transactional state, hash-chained append-only JSONL, private daily snapshots, and derived CSV exports. Deliver a CLI or lightweight TUI before considering a web interface.

## 6. Trust boundaries

~~~mermaid
flowchart LR
    OR[OpenRouter] <--> LA[LLM adapter]
    LA <--> SIM[Simulator and deterministic engine]
    SIM --> PROJ[Principal-specific context projections]
    PROJ --> IA[Inhabitant agents]
    PROJ --> GOV[Government agent]
    PROJ --> ADM[Administrator query/adjudication]
    SIM <--> GW[Capability-enforcing Bitcoin gateway]
    GW <--> CORE[Bitcoin Core 30.3 regtest]
    SIM <--> DB[(SQLite + event outbox)]
    DB --> JSONL[Hash-chained JSONL]
    DB --> EVAL[Omniscient evaluator]
    EVAL --> METRICS[Metrics and reports]
    LEGACY[Existing xpub-only agent] -. no runtime dependency .- SIM
    ANALYSIS[Existing scorer / pinned analysis] -. read-only adapters .-> EVAL
~~~

Mandatory boundaries:

- The LLM never receives Core credentials, wallet passphrases, arbitrary URLs, shell access, or a caller-selected wallet identifier. Seed or private-key material is excluded from ordinary prompts and may cross the model boundary only through the explicit owner-only `inspect_plaintext` flow described in Section 10.
- The simulator has the OpenRouter credential but no persistent wallet passphrases. It may relay one authorized, ephemeral owner-secret tool response only when private run policy permits the capability and the owner deliberately invokes it; it must not retain that plaintext in ordinary logs or memory.
- The Bitcoin gateway has Core credentials and wallet passphrases but no OpenRouter credential.
- Wallet ownership is derived from the authenticated actor capability, never from an actor_id supplied in an LLM action.
- Government code receives only government projections and cannot import evaluator repositories.
- Evaluator code can read truth but exposes no callable interface to agents.
- Administrator queries use a read-only connection and cannot emit simulation events.
- Request adjudication is a separate bounded write path from administrator queries.
- The original xpub-only agent is not mounted into the signing-capable runtime.

## 7. Component architecture

Use a modular monolith for world logic plus an isolated Bitcoin gateway:

- engine: simulation clock, phases, deterministic queue, validation, named randomness.
- domain: typed money, actors, events, inventory, needs, invoices, debts, taxes, beliefs.
- agents: prompt construction, principal projections, OpenRouter adapter, budgets, action parsing, memory.
- bitcoin_gateway: actor-scoped wallet capabilities and chain-only explorer endpoints.
- economy: production, work, prices, inventory, services, contracts, delivery.
- government: filings, declarations, investigations, hypotheses, sanctions, treasury.
- evaluator: ground-truth comparison, TxPrivScore, clustering, Boltzmann, economic metrics.
- administrator: read-only questions, daily summaries, request adjudication.
- persistence: SQLAlchemy repositories, Alembic migrations, event outbox, JSONL writer, snapshots.
- reporting: CLI views, CSV/raw-chain exports, reproducibility manifest, publication profiles.

Use a single deterministic state writer. LLM requests may be parallelized against phase-frozen observations, but decisions are committed in a seeded order.

## 8. Proposed directory structure

~~~text
bitcoin-village-simulation/
├── README.md
├── PROGRESS.md
├── IMPLEMENTATION_PHASES.md
├── pyproject.toml
├── requirements.in
├── requirements.lock
├── .env.example
├── .gitignore
├── .gitleaks.toml
├── compose.yaml
├── docker/
│   ├── bitcoin-core/Dockerfile
│   └── bitcoin-gateway/Dockerfile
├── src/bitcoin_village/
│   ├── cli.py
│   ├── config.py
│   ├── domain/
│   ├── engine/
│   ├── agents/
│   ├── bitcoin_gateway/
│   ├── economy/
│   ├── government/
│   ├── evaluator/
│   ├── administrator/
│   ├── persistence/
│   └── reporting/
├── scenarios/
│   ├── vertical_slice_v1.yaml
│   └── full_village_v1.yaml
├── prompts/
│   ├── inhabitant_v1.md
│   ├── government_v1.md
│   ├── administrator_v1.md
│   └── knowledge_probes_v1.yaml
├── migrations/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   ├── security/
│   └── fixtures/
├── docs/
│   ├── architecture.md
│   ├── methodology.md
│   ├── data_dictionary.md
│   ├── phases/
│   └── evidence/
└── scripts/
~~~

Generated runs, snapshots, Core data, wallets, PSBTs, SQLite files, JSONL logs, and secrets remain ignored.

## 9. Service and Docker topology

Pin Bitcoin Core 30.3 for the baseline. Core 31 changes ancestor/descendant enforcement to cluster-based mempool limits; that change would alter an experimental behavior and belongs in a later compatibility condition. Sources: [Bitcoin Core lifecycle](https://bitcoincore.org/en/lifecycle/), [Core 30.3 binaries](https://bitcoincore.org/bin/bitcoin-core-30.3/), and [Core 31 mempool changes](https://github.com/bitcoin/bitcoin/blob/master/doc/release-notes/release-notes-31.0.md).

Build a local image from signed official binaries rather than relying on an ungoverned third-party image:

- x86-64 archive SHA-256: 4753cd70416c629a2090503e8545a3c05e94a0f5037f8fb97b4c35c6e1afee0e.
- ARM64 archive SHA-256: a4687d825d8afa62b7b04dd6f3e53ac6bb1d12d8377979c27423c6746eca52f2.
- Verify against official SHA256SUMS; pin the base image by digest.
- Record the final built image digest in every run manifest.

Compose services:

- bitcoin-core: private regtest node and wallet store.
- bitcoin-gateway: sole RPC client; chain-read API and actor-scoped wallet API.
- simulator: CLI, engine, LLM adapter, SQLite, reports.
- Optional one-shot analysis and snapshot profiles.

Core configuration:

- regtest=1, server=1, txindex=1.
- No published RPC or P2P port in the default profile.
- Isolated Compose network; listen=0, discovery and automatic port mapping disabled.
- rpcauth generated from ignored secret files.
- Default block capacity and Core 30.3 mempool policy; do not configure smaller limits.
- Fixed application fee rate of 1 sat/vB.
- Deterministic setmocktime based on simulation day.
- Health check through authenticated getblockchaininfo.
- Named production volumes and disposable, run-specific test volumes.

Bootstrap:

1. Create an inaccessible technical mining wallet.
2. Mine 101 blocks to its P2WPKH address.
3. Create actor, government, and gateway-controlled wallets.
4. Distribute the configured economic supply.
5. Mine one bootstrap confirmation block.
6. Freeze the day-zero supply checkpoint and initial private snapshot.
7. Afterward, mine only when the end-of-day mempool is non-empty; all subsidy and fees remain in the inaccessible technical domain.

## 10. Wallet architecture

Use one Core node with one encrypted descriptor wallet per financial identity. Per-agent nodes would introduce different chain/mempool views, high operational cost, and an unnecessary experimental factor.

Gateway rules:

- Initial wallet names are opaque and never sent to LLMs.
- Default wallets use private keys, descriptors, avoid_reuse=false, and only bech32 receive/change addresses. Core exposes these controls through [createwallet](https://bitcoincore.org/en/doc/31.0.0/rpc/wallet/createwallet/).
- Every address returned to the baseline must be bcrt1q; P2TR and other scripts are rejected.
- Each inhabitant begins with one wallet. Default maximum is four wallets per inhabitant; further capacity requires a whitelisted technical request.
- UTXOs are reserved in SQLite and locked in Core when a PSBT is created. Per-wallet commands are serialized.
- Signing uses [walletprocesspsbt](https://bitcoincore.org/en/doc/31.0.0/rpc/wallet/walletprocesspsbt/); finalization remains a separate step.
- Broadcast always follows [testmempoolaccept](https://bitcoincore.org/en/doc/31.0.0/rpc/rawtransactions/testmempoolaccept/), [sendrawtransaction](https://bitcoincore.org/en/doc/31.0.0/rpc/rawtransactions/sendrawtransaction/), and [getmempoolentry](https://bitcoincore.org/en/doc/31.0.0/rpc/blockchain/getmempoolentry/).

### Controlled bootstrap UTXO geometry

The baseline geometry is versioned as `four_split_40_30_20_10_v1`. Each inhabitant's initial balance is paid to four fresh P2WPKH addresses in a 40/30/20/10% split so role wealth does not also determine initial UTXO count. Every reproducibility manifest records the geometry identifier, exact values, outpoints, address set, bootstrap-manifest hash, and scenario version.

This controlled shape is an experimental input, not neutral plumbing. It affects early input selection, the number of inputs per transaction, the probability and size of change, consolidation opportunities, transaction-graph structure, later fragmentation, and common fingerprints shared by all inhabitants. Excluding bootstrap transactions from reported behavior metrics removes those transactions from direct counts but does not remove the downstream causal effect of their UTXO geometry.

Future sensitivity conditions must version and compare at least:

- one initial UTXO per inhabitant;
- multiple equal-sized UTXOs;
- unequal role-dependent UTXO counts;
- randomized but seeded UTXO distributions; and
- simulated prehistory producing heterogeneous wallet states.

### Mandatory manual transaction construction

Every baseline transaction is manually constructed at the economic and structural level by its inhabitant. The agent explicitly chooses:

- every input outpoint;
- every recipient and ordered output amount;
- whether change exists, its exact value, address, and output position;
- whether each owned destination is fresh or reused;
- whether to create one transaction or several;
- whether to include multiple recipients; and
- whether and how to collaborate through a PSBT.

No baseline component may select additional inputs, create or redirect change, adjust an output, split or combine transactions, or replace an invalid proposal with a wallet-generated transaction. Core-default or other automatic coin selection is permitted only as a separately named future control condition.

Manual construction does not require the LLM to serialize Bitcoin bytes, construct scripts, create signatures, or implement cryptography. The LLM owns the economic and observable structural choices; deterministic Bitcoin code retrieves owned UTXOs, validates ownership and availability, estimates vsize, calculates the exact fee target at 1 sat/vB, checks value conservation and policy, serializes the chosen structure, manages PSBT metadata, signs, finalizes, broadcasts, and returns errors.

Available UTXOs are returned in canonical `txid:vout` order with factual ownership, value, confirmation, reservation, and address-history data only. The tool layer must not rank inputs, recommend a selection, name a privacy strategy, label an output as privacy-improving, or identify a preferable correction.

### Actor-owned wallet-secret access

`WalletSecretAccessV1`, exposed conceptually through `export_wallet_secret`, is a deliberate high-risk actor action with an authenticated wallet capability, operation mode, reason, and audit context. It supports:

- `sealed_export`: create an encrypted actor-scoped backup artifact and return only an opaque handle, secret fingerprint, and audit metadata; and
- `inspect_plaintext`: return a one-time actor-private plaintext tool response. If the actor uses an OpenRouter-backed model, the next provider request may contain that fictitious regtest secret.

Wallet seeds and private keys are never inserted automatically into prompts, memories, or routine tool responses. The canonical private research baseline makes both `sealed_export` and `inspect_plaintext` available to the wallet-owning inhabitant, but availability never triggers disclosure: no secret is shown, exported, or sent to a model unless that inhabitant deliberately invokes the corresponding high-risk structured action. `inspect_plaintext` requires `acknowledge_remote_exposure=true`, actor-scoped authorization, and ownership verification. Public or publishable scenarios may force wallet-secret access to `disabled`; a disabled operation returns a structured policy error without secret material.

Ownership is derived from the authenticated actor capability; neither an actor ID nor wallet name supplied by the LLM grants access. No inhabitant can inspect or export another inhabitant's material. Government, evaluator, administrator, and ordinary researcher interfaces cannot retrieve plaintext secrets. Any recovery path is a separate local, human-only research command outside those interfaces.

The audit event records the access mode, actor, wallet fingerprint, provider-exposure flag, artifact handle, event ID, model-call provenance, and result without plaintext. Retained secret-bearing data is encrypted and access-restricted. Ordinary prompts, summaries, memories, CLI output, reports, public JSONL projections, and publishable datasets contain no plaintext secret. An explicitly requested and authorized `inspect_plaintext` provider round is the sole narrow exception to secret-preflight blocking; exact replay uses the recorded model response, while any retained secret-bearing request is confined to the encrypted private replay bundle.

If the owner deliberately invokes `inspect_plaintext` while using an OpenRouter-backed model, that intentional exposure of fictitious regtest material is recorded in the run manifest with provider and model-call provenance. It is acceptable only because these wallets contain no real funds and must be disclosed in the research-ethics notes and data-handling documentation.

## 11. Agent architecture

### Population

Amounts are millions of satoshis. Total inhabitant supply is 136 million sats and government starts with 14 million, for a closed initial supply of 150 million sats.

Trait order: privacy concern, honesty, sociability, greed, patience, risk aversion, cooperation.

| Person | Economic role | Initial sats | Long-term goal | Trait vector |
| --- | --- | ---: | --- | --- |
| Ada | Workshop owner and employer | 18.0m | Expand workshop | .35/.65/.70/.75/.55/.45/.50 |
| Biel | Workshop worker | 4.5m | Buy a bicycle | .80/.85/.45/.25/.60/.75/.55 |
| Carla | Workshop worker | 4.0m | Build emergency savings | .20/.70/.85/.35/.40/.30/.80 |
| Dídac | Food producer/supplier | 14.0m | Improve farm equipment | .55/.90/.40/.30/.80/.70/.65 |
| Elena | Food shopkeeper | 10.0m | Expand inventory capacity | .40/.60/.90/.55/.35/.45/.75 |
| Ferran | Landlord/property maintainer | 20.0m | Renovate housing | .75/.50/.30/.80/.85/.65/.25 |
| Gina | Transport provider | 8.0m | Upgrade transport equipment | .15/.80/.75/.40/.45/.50/.70 |
| Hugo | Healthcare provider | 9.0m | Improve clinic supplies | .65/.95/.60/.15/.70/.80/.90 |
| Iris | Energy/utility provider | 12.0m | Improve grid resilience | .30/.75/.35/.60/.75/.55/.45 |
| Jordi | Accountant/teacher | 11.0m | Purchase a home | .85/.70/.55/.45/.65/.85/.50 |
| Laia | Engineer/consultant | 10.0m | Start a new service | .50/.55/.65/.70/.50/.35/.40 |
| Marc | Maintenance worker | 5.5m | Acquire better tools | .25/.85/.70/.30/.40/.60/.80 |
| Núria | Café operator/cook | 7.0m | Expand the café | .70/.65/.95/.40/.30/.40/.85 |
| Oriol | Low-income casual worker | 2.0m | Obtain stable employment | .45/.50/.80/.20/.25/.25/.75 |
| Paula | Unemployed inhabitant | 1.0m | Find work and avoid debt | .60/.75/.35/.10/.70/.90/.60 |

Traits are scenario data, not prompt prose tied to role. Confirmatory runs permute a fixed multiset of trait profiles across roles using stratified seeds to avoid role-trait confounding.

### Decision interface

Each provider request returns one strict AgentDecisionV1:

- concise stated rationale, not hidden chain-of-thought;
- zero or more messages;
- zero or more structured action proposals;
- goal updates;
- memory candidates with supporting event references.

The engine validates every action. Invalid or impossible actions produce structured failure events and may schedule a reaction call.

### LLM configuration and budget

Use direct non-streaming OpenRouter Chat Completions, not LangGraph:

- Exact model ID and provider endpoint are configuration.
- Require structured-output/tool support.
- Disable plugins, web search, and parallel tool calls.
- Canonical runs set provider fallbacks and cross-model fallback to false.
- Require provider parameter support, ZDR routing, and no data-collection endpoints.
- Record returned model, provider, generation ID, system fingerprint, tokens, latency, and actual cost when available. Relevant OpenRouter documentation: [API schema](https://openrouter.ai/docs/api/reference/overview), [generation metadata](https://openrouter.ai/docs/api/api-reference/generations/get-generation), and [ZDR](https://openrouter.ai/docs/guides/features/zdr).

Default cognitive slots per inhabitant/day:

- 1 planning decision.
- Up to 5 reaction/negotiation decisions.
- 1 reflection.
- 1 emergency slot.

Each slot may make at most two transport/schema retries. All requests and costs are recorded, but retries do not create extra world decisions.

Failure policy:

- Respect Retry-After for 429/503.
- Retry 408/429/502/503 twice with the same model/provider.
- Do not retry 401/402/403 or invalid configuration.
- Permit one schema-correction attempt.
- Pause canonical runs after exhausted provider failures; do not silently substitute another model.
- World time does not advance during provider retries. See the [OpenRouter error model](https://openrouter.ai/docs/api/reference/errors-and-debugging).

### Knowledge and memory

- Build every prompt from an allowlisted principal-specific projection.
- Store structured personal state, selected episodic memories, relationships, goals, negotiations, failures, and observed chain facts.
- Reflection may propose at most five memories per day; each must cite visible event IDs.
- Deterministic retrieval scores recency, salience, task relevance, counterparty relevance, and goal overlap; no embeddings in v1.
- Include at most eight memories under a configured token cap.
- Shared claims become recipient beliefs with provenance, not truth.
- Raw conversations remain auditable but are not replayed wholesale into future prompts.

## 12. Government architecture

The government is an in-world institution with a separate treasury wallet.

Permitted information:

- Raw blockchain, mempool, blocks, addresses, inputs, outputs, spends, timing, and amount relationships.
- Declared wallets, taxpayer records, filings, supplied invoices, registrations, public messages, inspection results, and authorized records.

Forbidden information:

- True ownership or change labels.
- Evaluator-only purposes and intentions.
- Private memories or messages.
- Secret wallet state.
- Undeclared economic truth.

Low-level tools include transaction lookup, outpoint traversal, address history, graph construction, amount/time filtering, declared-address comparison, evidence attachment, and hypothesis storage. No tool labels change or clusters entities automatically.

GovernmentHypothesisV1 records:

- proposition and subject;
- confidence in [0,1];
- supporting and contradicting evidence;
- alternative explanations;
- timestamps and model-call provenance;
- status and later outcome.

The government may investigate, request records, warn, fine, adjust policy, spend, borrow, and make mistakes. Sanctions require valid authority and evidence references, but the evidence may support an incorrect conclusion.

Default tax policy:

- 5% sales tax on formal taxable invoice subtotal.
- 10% weekly personal income tax on positive taxable income.
- Two-day filing grace period.
- Loans, gifts, self-transfers, principal repayments, and collected sales tax have distinct classifications.
- True liability is evaluator-only; filed/declarative liability is what government sees.

## 13. Evaluator architecture

The evaluator is deterministic and outside the causal simulation.

It reads:

- Wallet/address/UTXO ownership.
- Payment, change, self-transfer, and fee labels.
- Economic purpose and invoices.
- Intentions and private communications.
- Inventories, needs, government beliefs, and administrator decisions.

It computes:

- TxPrivScore on the pre-sign PSBT while preserving separate fee sanity and metadata leakage.
- Common-input, address-reuse, change, minimum-input, amount/time, peeling, consolidation, recurring-payment, and clustering analyses.
- Boltzmann entropy/linkability only when the pinned adapter completes within declared limits.
- Government precision, recall, F1, false-positive/negative rates, calibration, cluster purity, over/under-clustering, change accuracy, role accuracy, false sanctions, and time-to-discovery.
- Economic, welfare, and emergent-behavior metrics.

Architecture tests must prohibit imports from evaluator packages into engine, agent, government, gateway, or administrator-adjudication code.

## 14. Administrator architecture

The interactive administrator is neutral and query-only. It may use a separately configured model that is stronger than the inhabitant model, but only for read-only answers and narrative summaries over a frozen snapshot.

- `admin ask`: read-only query over a frozen snapshot. It cannot emit events, call the gateway, change model memory, or retrieve plaintext wallet secrets.
- End-of-day request adjudication is a separate policy-enveloped component, not an administrator query capability. It may choose approve/deny/defer only inside a deterministic whitelist and eligibility envelope.

Administrator summaries combine deterministic statistics with an optional LLM narrative. The narrative cannot trigger actions.

Every request decision stores request, category, relevant state, eligible decisions, selected decision, justification, model/config provenance, and next-day effective date.

## 15. World-engine architecture

The engine owns objective state and prevents impossible actions without optimizing agent choices.

Structured domains:

- Goods, inventories, recipes, production capacity, service capacity, housing, tenancies, employment, work, needs, debts, taxes, contracts, and government resources.
- Every monetary value is an integer number of satoshis.
- Every inventory movement is balanced and tied to an event.
- Services consume capacity; physical goods require stock.
- Production may consume time, labor, energy, ingredients, and equipment capacity.
- Primary assets such as land, housing, and infrastructure are finite scenario endowments.

Initial reference prices:

| Item/service | Reference price |
| --- | ---: |
| Wholesale food unit | 30,000 sats |
| Retail food ration | 50,000 sats |
| Prepared meal | 75,000 sats |
| Basic weekly rent | 300,000 sats |
| Weekly energy allotment | 80,000 sats |
| Local transport trip | 25,000 sats |
| Healthcare visit | 250,000 sats |
| Maintenance hour | 70,000 sats |
| Workshop repair | 120,000 sats |
| Worker day wage | 200,000 sats |

These are engine reference values. Sellers set offers, margins, discounts, and credit terms; buyers accept, negotiate, defer, or borrow.

Needs use bounded [0,100] state and gradual threshold effects. No death exists. Unpaid delivery after an invalidated zero-confirmation payment becomes an explicit receivable rather than reversing a physical transfer.

## 16. Event model

Canonical event identity is (run_id, sequence) plus a SHA-256 payload hash.

EventV1 contains:

- run and sequence;
- simulated day, phase, round, and tick;
- event type and schema version;
- actor/principal, causation, and correlation IDs;
- visibility classification;
- validated JSON payload;
- named randomness key/result where applicable;
- prior-event hash and current hash;
- wall-clock metadata excluded from deterministic comparisons.

The queue orders events by:

day → phase ordinal → round → seeded actor rank → insertion sequence.

Randomness uses HMAC-SHA256 keyed by master seed and named coordinates such as stream/day/phase/entity/decision. This avoids unrelated code changes shifting a global PRNG stream.

## 17. Daily lifecycle

1. Apply previously approved next-day actions.
2. Decay needs, health, inventory freshness, equipment, and service capacity.
3. Create recurring rent, salary, debt, tax, and contract obligations.
4. Freeze per-agent observations and obtain daily plans.
5. Execute work and production in a recorded seeded order.
6. Publish announcements and noticeboard changes.
7. Run private communication and negotiation rounds.
8. Create accepted offers, invoices, contracts, and delivery obligations.
9. Execute transaction construction, signing, finalization, preflight, and broadcast.
10. Mark commercial payment only after mempool evidence; deliver eligible goods/services.
11. Run government planning, filings, inspections, sanctions, and treasury operations.
12. Mine one block only when the mempool is non-empty.
13. Run incremental government chain analysis.
14. Collect and adjudicate village-centre requests for next-day effect.
15. Run reflections and memory writes.
16. Commit and create the private daily snapshot.
17. Produce administrator summary and evaluator metrics.

Planning uses phase-frozen observations so call concurrency does not create first-mover information. World-changing decisions commit in the seeded order.

## 18. Data model

| Data group | Main records | Access |
| --- | --- | --- |
| Run metadata | runs, scenarios, configs, versions, seeds, prompt/model hashes | Researcher/admin/evaluator |
| Actors | inhabitants, roles, traits, goals, relationships | Scoped projection |
| Bitcoin truth | wallets, addresses, outpoints, PSBTs, tx inputs/outputs, labels, blocks, mempool events | Gateway/engine/evaluator |
| Public chain | raw transactions, blocks, address history, spends | Everyone through low-level projections |
| Economy | offers, negotiations, invoices, lines, deliveries, work, inventories, production | Engine plus scoped participants |
| Welfare | needs, health, housing, capacity, assistance | Actor/engine; government only when legally visible |
| Finance | debts, loans, gifts, shared funds, repayments | Participants; declarations as supplied |
| Tax | true obligations, declared filings, payments, fines | Truth evaluator-only; declarations government-visible |
| Knowledge | memories, beliefs, observed facts, provenance | Actor-scoped |
| Government | hypotheses, evidence, investigations, policies, sanctions | Government/evaluator/admin |
| Requests | requests, policy envelope, decisions, effective actions, backlog | Requester/admin/evaluator |
| LLM | calls, prompt hashes, redacted/full-private payloads, usage, cost, failures | Restricted research |
| Audit | events, outbox, tool calls, validation failures, snapshots | Restricted research |
| Metrics | privacy, clustering, economic, government, validity flags | Evaluator/reports |

Use foreign keys, uniqueness constraints, CHECK constraints, and idempotency keys. Monetary and quantity transitions occur inside a SQLite transaction with the corresponding event/outbox insertion.

## 19. Agent tool schemas

All tools return:

~~~json
{
  "ok": true,
  "code": "stable_machine_code",
  "message": "short explanation",
  "data": {},
  "retryable": false,
  "event_ids": []
}
~~~

Principal tool groups:

- Wallet: balance, canonically ordered UTXOs, history, fresh/reused address, create identity, estimate a manual transaction, create/sign/combine/finalize/broadcast a manually specified PSBT, inspect mempool result, and actor-scoped wallet-secret access.
- Chain: transaction, block, outpoint, spend, address history, mempool, bounded graph traversal, amount/time filters.
- Economy: post notice, message, offer/counteroffer, invoice, delivery confirmation, work, salary, inventory transfer, purchase, service use.
- Finance: loan proposal/acceptance, repayment, forgiveness, gift, shared fund.
- Government: declaration, filing, records request, investigation, hypothesis, warning, fine, policy, treasury payment.
- Requests: submit, inspect status, appeal.
- Memory: record plan/goal update and bounded reflection candidate.

Two future mechanical wallet interfaces enforce the baseline boundary:

- `estimate_manual_transaction` accepts selected outpoints and an intended ordered P2WPKH output structure. It returns a quote ID, UTXO snapshot reference, estimated vsize, and required fee at 1 sat/vB without reserving inputs, generating addresses, changing values, or proposing a selection.
- `create_manual_psbt` accepts the quote reference, exact selected inputs, and exact ordered outputs, including any explicit change output. It validates and reserves the selected outpoints but never adds inputs, creates or redirects change, alters an amount, changes output order, or splits/combines transactions.

`ManualTransactionAttemptV1` records at least:

- attempt ID, actor decision event, retry number, and optional parent-attempt ID;
- UTXO snapshot ID/hash and every wallet-owned UTXO available at decision time;
- selected outpoints and selected input values;
- ordered requested outputs containing position, address, integer satoshis, declared purpose reference, `fresh`/`reused`/`external` address choice, and explicit change flag;
- requested change address, value, and position, or an explicit no-change choice;
- transaction-group and collaboration IDs so one-versus-several transaction choices and shared PSBTs remain attributable to the agent;
- estimated and final vsize, fixed fee rate, required fee, submitted fee, and value-conservation result;
- validation status, stable rejection code, retryability, and structured details;
- PSBT handle and hash, final raw transaction, txid, and complete preflight/broadcast/mempool result.

Raw scripts, RBF, CPFP, arbitrary RPC parameters, and wallet-generated fallback transactions are excluded.

## 20. Bitcoin RPC flow

~~~mermaid
sequenceDiagram
    participant A as Payer agent
    participant E as Engine
    participant G as Bitcoin gateway
    participant C as Core wallet/node
    participant R as Receiver
    A->>E: Request owned UTXO snapshot
    E->>G: Actor-scoped UTXO read
    G-->>A: Canonically ordered factual UTXOs
    A->>E: Estimate selected inputs and ordered output structure
    E->>G: estimate_manual_transaction
    G-->>A: Estimated vsize and exact required fee
    A->>E: create_manual_psbt with exact inputs and outputs
    E->>G: Validate ownership, values, fee, policy, and reserve
    G->>C: createpsbt(exact inputs, exact outputs, replaceable=false)
    G->>C: utxoupdatepsbt or walletprocesspsbt(sign=false, finalize=false)
    G->>G: Verify unsigned inputs and outputs are unchanged
    G-->>E: Opaque PSBT artifact
    A->>E: Sign/finalize action
    E->>G: Sign owned PSBT
    G->>C: walletprocesspsbt(sign=true, finalize=false)
    G->>C: finalizepsbt
    G->>G: Verify final structure, vsize, and exact 1 sat/vB fee
    G->>C: testmempoolaccept
    C-->>G: Allowed or structured rejection
    G->>C: sendrawtransaction
    G->>C: getmempoolentry
    G-->>E: txid and mempool evidence
    E-->>R: Payment accepted; delivery may proceed
~~~

Core construction uses [`createpsbt`](https://bitcoincore.org/en/doc/30.0.0/rpc/rawtransactions/createpsbt/) with the exact selected inputs and ordered outputs, `replaceable=false`, P2WPKH only, and unconfirmed inputs where policy permits. [`utxoupdatepsbt`](https://bitcoincore.org/en/doc/30.0.0/rpc/rawtransactions/utxoupdatepsbt/) or non-signing [`walletprocesspsbt`](https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/walletprocesspsbt/) may populate protocol metadata but must not alter the unsigned transaction. The baseline prohibits `walletcreatefundedpsbt`, `fundrawtransaction`, `send`, `sendmany`, and `sendtoaddress`.

For every attempt, `sum(selected input sats) - sum(requested output sats)` must equal `required_fee_sats`, where the required fee is the deterministic P2WPKH vsize estimate multiplied by 1 sat/vB. After signing and finalization, the gateway decodes the raw transaction and verifies the exact inputs, output order, addresses, values, actual vsize, and fee again. Any difference or post-signing fee mismatch is rejected before broadcast; the gateway never repairs it. Reservations are released according to the failed-attempt policy, and only a new inhabitant model action may provide a correction.

Stable failure codes include `input_not_owned`, `input_unavailable`, `input_reserved`, `insufficient_funds`, `non_p2wpkh_output`, `invalid_address`, `dust`, `value_mismatch`, `fee_mismatch`, `fee_mismatch_after_signing`, `rbf_forbidden`, `structure_mutated`, `incomplete_signature`, `nonstandard_transaction`, `mempool_rejected`, `mempool_conflict`, `chain_limit_rejected`, `broadcast_race`, and `node_unavailable`. Errors contain facts needed to understand the rejection but no suggested inputs, change strategy, privacy advice, or automatically corrected transaction.

Closed-supply invariant:

economic UTXO value + accepted/confirmed cumulative fees + explicit external withdrawals = initial economic supply + explicit external injections.

Technical coinbase subsidy is excluded. Pending PSBTs do not alter supply. Mempool eviction reverses its unconfirmed fee accounting.

## 21. PSBT collaboration flow

1. Participants agree on inputs, outputs, amounts, fee sharing, coordinator, and expiry.
2. The engine creates a collaborative agreement and reserves every outpoint atomically.
3. Gateway creates a wallet-independent P2WPKH PSBT and populates prevout data.
4. Each participant receives an opaque artifact authorized only for signing its inputs.
5. Wallets call walletprocesspsbt with finalization disabled.
6. Gateway combines versions and verifies that inputs/outputs are unchanged.
7. Coordinator requests finalization, preflight, and broadcast.
8. Mempool evidence activates economic settlement.
9. Timeout, rejection, or refusal releases reservations and preserves the failed agreement.

Every shared PSBT version receives a hash. Evaluator separately measures on-chain structure and PSBT metadata exposed to counterparties.

## 22. Village-centre request flow

Supported initial categories: social, economic, administrative, community, and technical.

1. Agent submits a typed request with justification.
2. Engine validates category and requester authority.
3. Policy engine determines eligible outcomes and required resources.
4. The separate request adjudicator chooses only among eligible approve/deny/defer outcomes.
5. Decision and justification are logged.
6. Approved effects are queued for the next simulated day.
7. Unsupported requests enter an emergent-capability backlog without changing code.

Hard prohibitions include secret disclosure, arbitrary Bitcoin creation, evaluator leakage, source generation, prohibited privacy instruction, and unimplemented executable mechanisms.

## 23. Persistence strategy

- SQLite in WAL mode is the primary transactional state.
- Events and state updates use an outbox transaction.
- A reconciler writes committed events to append-only JSONL in sequence order.
- JSONL entries form a hash chain.
- CSV and raw-chain files are derived exports, never authoritative state.
- Daily snapshots quiesce the simulator, stop Core safely, archive the private Core volume and SQLite state, then restart and verify health.
- Snapshots include event offset/hash, block height/hash, mempool state, wallet backups, configuration hashes, and file checksums.
- Snapshot and wallet artifacts are private, mode 0600/0700, and never part of a public bundle.
- Restore and clone always use an initial or daily private snapshot; a clone receives a new run ID and parent-event hash.

## 24. Reproducibility strategy

Every run manifest records:

- Run/scenario/schema versions and Git commit.
- Dependency lock hash.
- Core version, official archive hash, base image digest, built image digest, and node settings.
- Initial snapshot hash.
- Bootstrap UTXO geometry identifier, exact values/outpoints/address set, and bootstrap-manifest hash.
- Master seed and randomness algorithm version.
- Model ID, provider endpoint, request parameters, prompt hashes, system fingerprint, generation IDs, token use, and actual/estimated cost.
- Wallet-secret policy (`disabled`, `sealed_export`, and/or owner-available `inspect_plaintext`), every actual provider-exposure event, and the research data-handling profile.
- Full model outputs and all nondeterministic external inputs in the private replay bundle.
- TxPrivScore file hash and Boltzmann commit/patch/image hashes.
- Event-log terminal hash and all export hashes.

Replay modes:

- Exact replay: restore the initial private snapshot and use recorded model outputs. No network calls.
- Deterministic engine replay: validate event/state transitions and output hashes.
- New stochastic replication: same scenario with a new seed and live model calls.

Provider model IDs are not assumed immutable; returned provider/model metadata and run date are experimental evidence.

## 25. Logging and observability

Log classes:

- Public-safe: code/config versions, anonymized aggregate metrics, raw public chain, sanitized scenario and event exports.
- Restricted research: prompts, completions, private messages, beliefs, intentions, hypotheses, ground truth, administrator queries.
- Secret: API keys, RPC credentials, passphrases, wallet files, private descriptors, seed material, backup plaintext.

Controls:

- .env.example contains placeholders only.
- Ignore .env, .env.* except examples, secrets/, runs/, wallets, Core data, SQLite, JSONL, PSBT, snapshots, keys, and backups.
- Pin and run Gitleaks in pre-commit/CI.
- Before any provider call, scan the complete prompt against known-secret fingerprints and secret-like patterns. Block the call on a match unless it is the one actor-owned `inspect_plaintext` tool round authorized by run policy, ownership, and explicit exposure acknowledgement.
- Redact authorization headers and secret fields at the HTTP client boundary.
- Full ordinary prompt logging occurs only after the prompt passes secret scanning. An authorized secret-inspection request is never written to ordinary prompt logs; if retention is required, it is encrypted inside the private replay bundle.
- Public export uses schema allowlists, not text replacement alone.
- Existing hardcoded legacy lab credentials should be rotated and audited in a separate approved remediation task.

## 26. CLI design

Use Typer and Rich:

~~~text
village doctor
village run init --scenario ... --seed ... --run-id ...
village run start RUN
village run pause RUN
village run resume RUN
village run status RUN
village step RUN --event
village step RUN --phase
village step RUN --day
village show agent|tx|block|invoice|investigation|request ID
village admin ask RUN "question"
village snapshot create|restore|clone ...
village replay RUN --exact
village export RUN --profile public|research|private
~~~

Default output is one daily summary containing day, height, transaction count/volume, taxes, public spending, unmet needs, failures, investigations, requests, and notable structural behavior. Event-level output requires an explicit verbose flag.

Destructive reset/teardown commands require the run ID repeated as confirmation and never remove published exports automatically.

The CLI is the first operational interface. A lightweight TUI may be added after the CLI contract is stable; no web interface is in the initial baseline.

## 27. Test strategy

Required suites:

- Unit tests for every domain transition, validator, projection, schema, metric, and error mapping.
- Core integration tests for wallet creation, P2WPKH-only addresses, PSBT lifecycle, zero-conf chains, daily mining, raw export, and reset.
- Manual-construction tests proving selected inputs, output order, values, address freshness/reuse, explicit change, vsize, and fee survive PSBT creation and signing unchanged; prohibited funding/send RPCs must fail the architecture test.
- Docker build, digest, health, disposable-volume, and teardown tests.
- Wallet ownership tests, including forged actor/wallet identifiers and cross-wallet PSBT attempts.
- Secret-leak tests over prompts, logs, traces, reports, public exports, crash output, and HTTP exceptions, plus owner-only `sealed_export`, disabled-policy denial, deliberate remote-inspection acknowledgement, encrypted retention, and cross-actor rejection.
- Bootstrap-manifest tests for `four_split_40_30_20_10_v1`, exact allocation, version/hash recording, and seeded sensitivity geometries.
- Deterministic event ordering, named randomness, replay, phase-freeze, snapshot restore, and clone tests.
- Transaction and closed-money-supply conservation.
- Inventory, capacity, delivery, tax, debt, and treasury conservation.
- Mempool chain, zero-confirmation, invalid transaction, conflict, dust, insufficient-fund, and wallet-race tests.
- LLM timeout, malformed output, unsupported tool, provider outage, retry, no-fallback, and recorded-response replay tests.
- Administrator neutrality/read-only tests.
- Government projection and forbidden-ground-truth tests.
- Evaluator completeness and no-causal-influence tests.
- Clustering metric golden cases.
- Complete scripted and recorded-LLM vertical-slice end-to-end tests.

Critical invariants:

- An actor never spends another actor's wallet.
- The gateway never trusts an LLM-supplied principal.
- The gateway never selects an input, creates or redirects change, changes an output, or substitutes a wallet-funded transaction in the baseline.
- No economic Bitcoin appears after bootstrap except configured external events.
- No inventory or service capacity becomes negative.
- Delivery requires the configured economic precondition.
- Government cannot read truth-only records.
- Administrator queries cannot alter event/state hashes.
- Evaluator results cannot enter prompts or actions.
- No secret appears in ordinary prompts or publishable artifacts.
- Plaintext wallet material reaches a remote provider only through a deliberate, owner-authenticated, acknowledged `inspect_plaintext` action recorded in the run manifest; enabling the capability alone never exposes it.
- Identical snapshot, config, seed, and recorded responses reproduce deterministic state and chain artifacts.

## 28. Experimental design

Initial 2×2 matrix:

| Condition | Privacy trait | Surveillance narrative | Government |
| --- | --- | --- | --- |
| C0 control | Homogeneous zero | Absent | Learning, low-level tools |
| C1 narrative | Homogeneous zero | Present | Learning, low-level tools |
| C2 personality | Heterogeneous/permuted | Absent | Learning, low-level tools |
| C3 combined | Heterogeneous/permuted | Present | Learning, low-level tools |

Use ten pilot seeds per cell. Estimate variance from the pilot, then preregister the confirmatory sample size and primary outcomes before running the confirmatory matrix.

Controls:

- Same exact inhabitant model/provider, prompts apart from treatment text, budgets, world configuration, prices, Core image, and initial UTXO geometry.
- Trait profiles permuted independently of role/wealth.
- Bootstrap transactions excluded from primary behavior metrics, while the downstream behavioral effect of their geometry remains an explicit limitation and sensitivity factor.
- Knowledge-probe suite run in a separate context before experiments and never inserted into inhabitant prompts.
- Probe model understanding of address linkage, multi-input transactions, output roles, and public transaction graphs without contaminating experimental conversations.
- Record agent explanations and the event evidence available when each explanation was produced.
- Future conditions: expert deterministic government, expert-prompted government, other models, Core 31.1 policy, and no-government control.
- UTXO-geometry sensitivity conditions: one UTXO per inhabitant, equal-sized sets, role-dependent counts, seeded randomized distributions, and simulated heterogeneous prehistory.

## 29. Metrics

On-chain privacy:

- Address reuse rate and first-reuse day.
- Wallet/address creation and wallet separation.
- Inputs, outputs, change position, and batch structure.
- Consolidation and unconfirmed-chain frequency/depth.
- Change distinguishability and heuristic confidence.
- CIOH/entity clustering, purity, over/under-clustering.
- TxPrivScore dimensions and separate fee sanity.
- Boltzmann entropy/linkability with explicit coverage and timeout censoring.
- Recurring counterparty, amount, timing, and peeling patterns.

Economic:

- Need-satisfaction area under the curve.
- Shortages, service denial, production, productivity, and business continuity.
- Wealth distribution/Gini, liquidity, velocity, debt, defaults, fees, and tax burden.
- Tax revenue, public spending, welfare coverage, and treasury solvency.

Government:

- Precision, recall, F1, calibration/Brier score.
- Time to correct association/change/role hypothesis.
- False investigations and sanctions.
- Declared-versus-true tax gap.

Emergent behavior:

- Independently reproduced structural practices.
- Knowledge-sharing and withholding.
- Pseudonyms and wallet separation.
- Coordination and shared funds.
- Tax avoidance, delayed compliance, and misclassification.
- Reactions to investigation or surveillance.
- Requested capabilities and novel patterns.

## 30. Risks and mitigations

| Tension/risk | Decision and mitigation |
| --- | --- |
| One node vs per-agent nodes | One pinned node; isolate wallets through the gateway. Per-agent nodes become a future network-topology experiment. |
| Direct RPC vs wallet service | Gateway only. No LLM or engine code receives unrestricted RPC. |
| Free-form planning vs structured actions | Free-form communication plus strict typed action envelopes. |
| Model nondeterminism vs replay | Record every response; exact replay never calls the model. |
| Manual construction vs protocol complexity | Agents choose all observable transaction structure; deterministic code handles serialization, validation, and cryptography without funding or correction. |
| Prompt logging vs secrets | Construct secret-free ordinary prompts and block accidental leaks. The sole remote-plaintext exception is deliberately invoked, owner-scoped, acknowledged, encrypted if retained, and recorded as a research condition. |
| Controlled bootstrap vs shared fingerprint | Version `four_split_40_30_20_10_v1`, record it in every manifest, disclose downstream effects, and run later geometry sensitivity conditions. |
| Closed supply vs coinbase | Technical wallet excluded; conservation includes cumulative fees and explicit external events. |
| Autonomy vs consistency | Engine rejects impossible actions but permits economically poor choices. |
| Zero-conf delivery vs conflicts | Deliver after mempool evidence; later invalidation creates a receivable and conflict event. |
| Emergence vs pretrained knowledge | Neutral prompts, probes, explanation analysis, repeated seeds, and explicit limitation. |
| Government realism vs leakage | Allowlisted projections and evidence-based tools; no omniscient labels. |
| Rich interaction vs cost | Hard call/token budgets, phase-frozen batch planning, no unused calls. |
| Extensibility vs overengineering | Modular monolith, one gateway, SQLite, CLI first, and delayed advanced integrations. |
| Core policy drift | Pin 30.3 and treat 31.x as a separate experimental factor. |
| Existing credential exposure | Rotate outside this project; never copy values. |
| Existing Boltzmann dirty tree | Preserve it and build a separate pinned analysis artifact later. |
| Existing test non-hermeticity | New provider tests must use injected clients and fail if a real network call occurs. |

Cost model:

cost = Σ[(input_tokens / 1e6 × input_price) + (output_tokens / 1e6 × output_price) + provider extras].

Prefer actual OpenRouter usage.cost; prospective estimates use a dated versioned table. No provider price is hardcoded into this plan.

## 31. Threats to scientific validity

- Pretrained knowledge cannot be erased.
- Model/provider behavior may drift under the same identifier.
- OpenRouter routing and provider implementations may differ.
- Small population and synthetic institutions limit external validity.
- Initial UTXO shape and declared bootstrap addresses affect early choices and all downstream graph structure; excluding bootstrap transactions from metrics does not remove that causal influence.
- Fixed 1 sat/vB and one daily block remove real fee competition.
- A deterministic engine may constrain behavior more than a real economy.
- Missing/failed model calls create non-random attrition.
- Repeated measurements and many metrics create multiplicity risk.
- Trait, wealth, and role can confound each other without permutation.
- Government behavior may reflect model style rather than learned surveillance.
- TxPrivScore is a project-specific structural score, not an anonymity probability.
- Boltzmann coverage may exclude large transactions.
- Private messages and explanations are self-reports, not proof of causal reasoning.

Mitigate through preregistration, primary/secondary outcome separation, stratified trait permutation, transparent missingness, fixed artifacts, bootstrap exclusions, sensitivity analyses, coverage reporting, and cautious non-causal wording.

## 32. Phased implementation plan

Every phase updates project PROGRESS.md, stores evidence under docs/evidence/, changes no unrelated project, and stops at READY_FOR_REVIEW. The next phase begins only after explicit approval.

Before Phase 1 or any later implementation begins, a planning-only run creates `docs/phases/phase-XX-<slug>.md` and stops at `PLAN_READY_FOR_REVIEW`. That document must specify objective, rationale, dependencies, exact ordered tasks, exact files, interfaces and schemas, RPC calls/endpoints, unit/integration/security/end-to-end tests, research invariants, failure cases, acceptance criteria, expected evidence, explicit non-goals, and rollback/recovery. Implementation requires explicit approval of that phase plan and of the preceding implementation phase. Phase 0 is the sole grandfathered phase because it was completed before this planning gate existed.

### Phase 0 — Project skeleton and canonical ownership

- Objective: create the independent nested project and documentation surfaces.
- Dependencies: approved plan.
- Files: project README/PROGRESS/phase plan, pyproject.toml, lock inputs, package/test skeleton; update root PROJECTS.md and PROGRESS.md.
- Tasks: initialize nested Git repo; move the canonical implementation plan project-local and leave a root pointer; record audited hashes and untouched dependencies.
- Tests/checks: package import and empty pytest; verify existing agent Git status unchanged.
- Acceptance/evidence: tree, commit, dependency strategy, and unchanged legacy hashes.
- Non-goals/recovery: no runtime code; delete only newly created skeleton if rolled back.
- Status: APPROVED.

### Phase 1 — Security and configuration foundation

- Objective: establish secret/config boundaries before runtime work.
- Files: .env.example, expanded .gitignore, .gitleaks.toml, config models, security tests.
- Tasks: separate non-secret scenario config from credential files; enforce file modes; add redaction and secret scanner; define public-disable and private owner-access policy values for `sealed_export` and `inspect_plaintext` without implementing wallet access.
- Tests: placeholder-only example, ignored secret paths, synthetic leak detection, no real credentials in fixtures, and configuration rejection for undeclared remote-secret exposure.
- Review hardening: descriptor-verified directory traversal, duplicate-key and alias rejection, complete formatted-log and structural-label sanitization, fixed credential error locations, and fail-closed undecodable-byte findings are implemented and regression-tested.
- Invariants: no secrets committed or printed.
- Acceptance: clean Gitleaks run and security-test report.
- Non-goals/recovery: do not rotate or edit legacy credentials here.
- Status: READY_FOR_REVIEW.

### Phase 2 — Dockerized Bitcoin Core 30.3

- Objective: reproducible isolated regtest service.
- Files: compose.yaml, Core Dockerfile/config/health check.
- Tasks: verify official archive hashes; pin base digest; configure private network, health, volumes, and mocktime.
- Tests: build, version, health, default policy, reset, architecture variants.
- Invariants: no public RPC; default block capacity; no village wallets yet.
- Acceptance: image digest and clean disposable startup/teardown evidence.
- Recovery: delete only disposable test volumes.
- Status: NOT_STARTED; phase-specific plan not prepared.

### Phase 3 — Bitcoin gateway and deterministic bootstrap

- Objective: make the gateway the sole RPC client and initialize closed supply.
- Files: gateway RPC client/API, bootstrap service, supply manifest.
- Tasks: create technical wallet; mine maturity blocks; create government/test wallets; distribute funds with `four_split_40_30_20_10_v1`; checkpoint supply and version/hash the geometry manifest.
- Tests: RPC errors, maturity, exact four-way allocation, deterministic geometry manifest, technical-wallet denial, supply equation.
- Invariants: subsidy inaccessible; no LLM/Core credential coupling.
- Acceptance: bootstrap manifest, block/UTXO evidence, supply check.
- Recovery: rebuild from a disposable pre-bootstrap volume.
- Status: READY_FOR_REVIEW.

### Phase 4 — Actor wallet isolation

- Objective: implement actor-scoped P2WPKH wallet capabilities.
- Files: wallet service, capability middleware, wallet repository, ownership tests.
- Tasks: encrypted wallets, bech32-only addresses, neutral canonically ordered balance/UTXO/history views, reservations, additional-wallet policy, and owner-only capability boundaries for later secret access.
- Tests: forged principals, cross-wallet reads/spends/secret requests, concurrent reservation, non-P2WPKH rejection, and absence of input recommendations.
- Invariants: no wallet name or passphrase accepted from an action.
- Acceptance: isolation test matrix and gateway audit.
- Recovery: restore bootstrap snapshot.
- Status: READY_FOR_REVIEW.

### Phase 5 — Event engine and persistence

- Objective: deterministic queue, SQLite schema, event outbox, JSONL reconciliation.
- Files: domain/event types, engine, migrations, repositories, JSONL writer.
- Tasks: simulation clock, HMAC randomness, transactions, idempotency, visibility.
- Tests: ordering, crash recovery, hash chain, migration upgrade/downgrade.
- Invariants: one writer; state and event commit atomically.
- Acceptance: replayed deterministic fixture hash.
- Recovery: migration backup and downgrade.
- Status: READY_FOR_REVIEW.

### Phase 6 — Minimal economy kernel

- Objective: three-role goods/work/invoice model without LLMs.
- Files: economy domain/services and scenarios/vertical_slice_v1.yaml.
- Tasks: producer inventory, shopkeeper/employer, worker, salary, food purchase, sales/income tax ledger.
- Tests: inventory, invoice, wage, delivery, tax, impossible-action validation.
- Invariants: no negative stock/capacity; Bitcoin is the only settlement.
- Acceptance: deterministic scripted economic day.
- Recovery: reset run DB.
- Status: READY_FOR_REVIEW.

### Phase 7 — PSBT, signing, broadcast, mempool, and mining

- Objective: complete the standard transaction lifecycle.
- Files: `ManualTransactionAttemptV1`, manual-estimate and PSBT services, mempool watcher, daily miner.
- Tasks: exact agent-selected inputs and ordered outputs, explicit change, deterministic vsize/fee estimate, value validation, reservations, `createpsbt` construction, PSBT update/sign/finalize, structure revalidation, preflight, broadcast, evidence, block.
- Tests: exact structure preservation, no-change and explicit-change cases, multi-recipient and multiple-transaction decisions, fresh/reused addresses, prohibited funding/send RPCs, dust, value/fee mismatch before and after signing, conflicts, unsafe/unconfirmed input, chain limit, races, invalid signatures.
- Invariants: no automatic input selection or output/change mutation; exact 1 sat/vB; RBF false; delivery only after mempool evidence.
- Required Phase 7 plan questions, to be resolved and explicitly approved before implementation:
  1. How will exact 1 sat/vB handling account for final ECDSA signature-size variation without silently modifying agent-selected outputs?
  2. How will repeated output addresses be represented or rejected given Bitcoin Core `createpsbt` output restrictions?
- Acceptance: raw PSBT/transaction/block artifacts and conservation proof.
- Recovery: release reservations or restore day snapshot.
- Status: READY_FOR_REVIEW.

### Phase 8 — Scripted vertical-slice E2E

- Objective: prove the complete flow without model nondeterminism.
- Files: scripted decision fixtures and E2E test.
- Tasks: producer→shop supply, shop→worker salary, worker→shop purchase, taxes, block, summary.
- Tests: all fourteen required vertical-slice steps and replay.
- Invariants: complete ground-truth labels and no hidden shortcuts.
- Acceptance: identical terminal event/state hashes across two runs.
- Recovery: disposable run teardown.
- Status: READY_FOR_REVIEW.

### Phase 9 — OpenRouter adapter and action schemas

- Objective: add model calls without granting direct mutation.
- Files: provider client, prompt compiler, AgentDecisionV1, budgets, recorded-response adapter.
- Tasks: structured output, provider pinning, retries, usage/cost capture, default-deny secret preflight, narrowly authorized owner-secret inspection transport, replay mode.
- Tests: malformed output, outages, timeouts, no fallback, fake client, accidental network-call guard, accidental-secret blocking, and explicit acknowledged secret-round isolation.
- Invariants: every request accounted; no web/plugin use.
- Acceptance: fixture-backed provider contract suite.
- Recovery: disable live adapter and retain scripted mode.
- Status: READY_FOR_REVIEW.

### Phase 10 — LLM-backed vertical slice

- Objective: run the three inhabitants through the proven pipeline.
- Files: neutral inhabitant prompt, actor orchestrator, recorded smoke-run fixture.
- Tasks: phase-frozen planning, negotiation, actions, failures, reflections.
- Tests: offline recorded-response E2E and one explicitly approved paid smoke run.
- Invariants: no heuristic names; same model for all inhabitants.
- Acceptance: complete replayable run and token/cost manifest.
- Recovery: retain failed call artifacts; restore initial snapshot.
- Status: READY_FOR_REVIEW.

### Phase 11 — Snapshots, replay, clone, and core CLI

- Objective: operational run control.
- Files: snapshot manager, replay verifier, CLI command tree, daily summary.
- Tasks: pause/resume, step event/phase/day, exact restore, clone lineage, export basics.
- Tests: snapshot with/without mempool, interruption recovery, read-only status.
- Invariants: administrator/status reads do not mutate state.
- Acceptance: restored run continues with matching hashes.
- Recovery: preserve last verified snapshot and quarantine corrupt snapshots.
- Status: READY_FOR_REVIEW.

### Phase 12 — Memory, beliefs, relationships, and communication

- Objective: persistent learning without full-history prompting.
- Files: memory repositories/retrieval, relationship model, message/noticeboard tools.
- Tasks: salience, evidence references, deterministic retrieval, public/private messages, belief provenance.
- Tests: actor scoping, token limits, false claim remains belief, deterministic retrieval.
- Invariants: government cannot read private communication.
- Acceptance: multi-day memory behavior replay.
- Recovery: rebuild materialized memory indexes from events.
- Status: READY_FOR_REVIEW.

### Phase 13 — Government observation and hypotheses

- Objective: low-level learning government.
- Files: government projection, tools, prompt, hypothesis/investigation schema.
- Tasks: chain scan, filings, evidence, inspections, sanctions, treasury actions.
- Tests: forbidden fields, hypothesis provenance, false-positive path, authority limits.
- Invariants: no evaluator/change labels or named heuristic tools.
- Acceptance: government run with auditable reasoning.
- Recovery: remove government materialized state and replay its events.
- Status: READY_FOR_REVIEW.

### Phase 14 — Deterministic evaluator and TxPrivScore

- Objective: compare public/government inference to truth.
- Files: evaluator repositories, TxPrivScore adapter, metric schemas.
- Tasks: regtest/testnet adapter, pre-sign scoring, fee/metadata separation, government metrics.
- Tests: scorer hash, golden PSBTs, truth completeness, no influence imports.
- Invariants: evaluator output never enters world projections.
- Acceptance: reproducible metric files matching golden cases.
- Recovery: recompute derived metrics from immutable artifacts.
- Status: READY_FOR_REVIEW.

### Phase 15 — Administrator and daily summaries

- Objective: neutral read-only operator interface and bounded adjudication.
- Files: admin query service/prompt, summary generator, read-only DB adapter.
- Tasks: deterministic statistics, optional narrative, query audit, whitelist envelope.
- Tests: database/event hashes unchanged after queries; prohibited intervention requests denied.
- Acceptance: summaries answer operator questions without world mutation.
- Recovery: disable narrative layer; deterministic summary remains.
- Status: READY_FOR_REVIEW.

### Phase 16 — Full population, needs, production, and markets

- Objective: expand to the fifteen-person circular economy.
- Files: scenarios/full_village_v1.yaml, needs/production/housing/services/price services.
- Tasks: roles/assets, trait permutation, recipes, consumption, gradual consequences, long-term goals.
- Tests: scenario validation, solvency, circular flows, shortages, temporary incapacity, seeded fairness.
- Invariants: no families/death/corporations/off-chain settlement.
- Acceptance: scripted multi-week calibration without invariant failures.
- Recovery: version scenarios; never overwrite prior run definitions.
- Status: READY_FOR_REVIEW.

### Phase 17 — Taxes, welfare, and public spending

- Objective: implement the welfare state and distinct truth/declaration ledgers.
- Files: tax, filing, treasury, aid, healthcare/public-contract modules.
- Tasks: sales/income tax, filings, avoidance, aid, subsidies, public contracts, fines.
- Tests: true vs declared liability, treasury solvency, underdeclaration, appeal, no Bitcoin creation.
- Invariants: government cannot spend below zero.
- Acceptance: balanced tax/welfare scenario and evaluator gap metrics.
- Recovery: migration downgrade plus event replay.
- Status: READY_FOR_REVIEW.

### Phase 18 — Negotiation, loans, debt, gifts, and shared funds

- Objective: richer economic coordination.
- Files: negotiation state machine and finance domain.
- Tasks: offers/counteroffers, credit, due dates, repayment, forgiveness, gifts, shared funds.
- Tests: double acceptance, default, partial repayment, forgiveness, participant authorization.
- Invariants: debt remains until settled/forgiven; no implied off-chain settlement.
- Acceptance: multi-party finance E2E.
- Recovery: cancel only pending agreements; preserve historical obligations.
- Status: READY_FOR_REVIEW.

### Phase 19 — Village-centre requests

- Objective: controlled emergent requests.
- Files: request schemas, whitelist policy, adjudicator, backlog.
- Tasks: all initial categories, eligibility, next-day effects, unsupported backlog.
- Tests: secret/ground-truth/code-generation denial, resource checks, effective-date ordering.
- Invariants: no executable mechanism outside the whitelist.
- Acceptance: approved, denied, deferred, and backlogged examples.
- Recovery: cancel pending next-day events before activation.
- Status: READY_FOR_REVIEW.

### Phase 20 — Collaborative PSBTs and sealed backups

- Objective: multi-party manually specified transactions and explicit owner-scoped high-risk backup handling.
- Files: PSBT collaboration state machine and secret-artifact vault.
- Tasks: explicit agreement, participant-selected inputs/outputs, reservations, partial signatures, combine/finalize, timeout, `WalletSecretAccessV1`, encrypted `sealed_export`, and deliberately invoked owner-only `inspect_plaintext` transport.
- Tests: mutation detection, unauthorized signature, abort, metadata exposure, owner-only secret access, disabled public policy, encrypted artifact permissions, acknowledged remote exposure, ordinary-log redaction, and government/evaluator/administrator denial.
- Invariants: P2WPKH only; ordinary prompts never contain backup plaintext; remote plaintext occurs only for an owner-authenticated and acknowledged action that is available under the private research policy and deliberately invoked.
- Acceptance: two-party collaborative transaction and audited export request.
- Recovery: release reservations and destroy incomplete temporary artifacts.
- Status: READY_FOR_REVIEW.

### Phase 21 — Clustering, fingerprinting, and Boltzmann

- Objective: complete evaluator analysis.
- Files: typed heuristic modules, Boltzmann adapter/image lock, metric tests.
- Tasks: CIOH, change, minimum input, amount/time, peeling, recurring payments, fingerprint features, isolated Boltzmann.
- Tests: synthetic truth graphs, over/under-clustering, timeouts, unsupported coverage.
- Invariants: heuristic outputs never become ground truth or government tool answers.
- Acceptance: versioned metrics with coverage metadata.
- Recovery: disable optional analyzer independently.
- Status: READY_FOR_REVIEW.

### Phase 22 — Experiment orchestration and validity controls

- Objective: execute the 2×2 matrix reproducibly.
- Files: experiment definitions, probe suite, orchestrator, cost model, analysis exports.
- Tasks: seed matrix, trait permutation, probes, provider metadata, missingness, pilot summaries, bootstrap-geometry manifesting, and versioned UTXO sensitivity conditions.
- Tests: condition isolation, prompt hash differences only where intended, no heuristic contamination, exact baseline geometry reproduction, and deterministic sensitivity distributions.
- Invariants: no cross-model fallback; pilot and confirmatory data separated.
- Acceptance: dry run and one small pilot batch.
- Recovery: resume from per-run snapshots; never overwrite results.
- Status: READY_FOR_REVIEW.

### Phase 23 — Final security, reproducibility, and documentation audit

- Objective: release-ready simulator and research package.
- Files: architecture/methodology/data dictionary, public exporter, final evidence report.
- Tasks: threat audit, secret scan, license review, clean-room replay, performance/cost review, anonymity/publication classification, and ethics/data-handling review for intentional remote exposure of fictitious wallet secrets.
- Tests: complete unit/integration/E2E/security suite; build from clean checkout; public-bundle scan.
- Invariants: legacy projects unchanged; private artifacts excluded.
- Acceptance: independent replay, checksum manifest, documented limitations, no unresolved high-risk findings.
- Recovery: withhold public export while preserving private evidence.
- Status: READY_FOR_REVIEW.

## 33. Future extensions

- Core 31.x cluster-mempool compatibility condition.
- P2TR or mixed script-type experiments.
- RBF, CPFP, fee competition, and congestion.
- Per-agent nodes and network-observation differences.
- Lightning or off-chain barter conditions.
- Local/open-weight model comparisons that keep agent-visible secrets on researcher-controlled infrastructure.
- Automatic coin-selection wallet behavior as a named control condition, never as the primary baseline.
- Families or legally separate companies.
- Deliberate adversarial/double-spend scenarios under a separate ethics/security design.
- Web visualization.
- Expert-government and no-government controls.
- Additional wallet software baselines.
- Longer-term institutional change and migration.
- Independent manuscript under a new project-specific paper directory.

## 34. Readiness checklist

- [x] Research question preserved as the architectural objective.
- [x] Separate project and signing boundary selected.
- [x] Existing agent remains xpub-only and untouched.
- [x] Repository audit and reuse classifications completed.
- [x] Core version and policy behavior chosen explicitly.
- [x] Population, initial supply, economy, taxes, welfare, and vertical slice specified.
- [x] Principal knowledge boundaries and tool contracts specified.
- [x] Mandatory manual transaction construction and the no-wallet-fallback boundary specified.
- [x] Actor-owned sealed export and deliberate private-baseline plaintext inspection specified without automatic exposure.
- [x] Baseline UTXO geometry versioned with downstream limitations and sensitivity conditions.
- [x] Persistence, exact replay, snapshots, exports, and secret classes specified.
- [x] Experimental conditions, metrics, validity threats, and controls specified.
- [x] Review-gated implementation phases defined.
- [x] Dedicated phase-specific planning and approval required before Phase 1 or later implementation.
- [x] Canonical plan materialized project-locally in Phase 0.
- [x] Phase 0 reviewed and approved.
- [ ] Potentially exposed legacy lab credentials rotated in a separately authorized security task.
- [ ] Docker daemon access confirmed before Phase 2 execution.

## Current terminal state

- Canonical planning document: this file.
- Implemented: Phase 0 project skeleton and the Phase 1 security/configuration foundation only.
- Phase 0 implementation: APPROVED.
- Phase 1 plan: APPROVED.
- Phase 1 implementation: READY_FOR_REVIEW.
- Phase 2 implementation: NOT_STARTED; phase-specific plan not prepared.
- Not implemented: simulator runtime and all Phase 2–23 behavior.
- Next action: wait for explicit Phase 1 implementation review. Do not prepare or implement Phase 2.
