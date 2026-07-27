# Phase 3 Plan — Bitcoin Gateway and Deterministic Bootstrap

- Plan status: `APPROVED`
- Implementation status: `APPROVED`
- Runtime/source implementation commit: `1adea45596be94b110147cd1059166ab6e356ce2`
- Implementation evidence: `docs/evidence/phase-03.md`
- Canonical architecture: `IMPLEMENTATION_PHASES.md`
- Approved cognitive architecture: `docs/architecture/agent-cognitive-architecture.md`
- Preceding implementation phases: Phase 0 `APPROVED`; Phase 1 `APPROVED`; Phase 2 `APPROVED`
- Phase 2 approval commit: `4b1c763` (`docs: approve Phase 2 Bitcoin Core foundation`)
- Phase 2 implementation boundary: commits `44c9e33` and `f9c8262`
- Baseline Bitcoin Core release: `30.3`
- Gateway Python baseline: exactly `3.12.13`, preserving the project requirement `>=3.12,<3.13`
- Supported implementation platform: Linux, Python 3.12, Docker Engine with BuildKit, Docker Compose v2, GnuPG with batch/loopback and disabled-symkey-cache support, and enforceable POSIX ownership/mode semantics
- Planning-run boundary: the approved-plan commit created no gateway image, service, wallet, address, block, transaction, UTXO, manifest, credential, secret, container, network, volume, or Phase 4 runtime

## 1. Canonical objective and rationale

> Make the Bitcoin gateway the controlled RPC boundary and create a deterministic closed-supply bootstrap.

Phase 3 introduces exactly two tightly bounded runtime components:

1. an internal Bitcoin gateway that is the only application-level component allowed to invoke Bitcoin Core RPC; and
2. an administrative bootstrap state machine that starts from the approved empty Phase 2 baseline and freezes a verified day-zero closed-supply checkpoint.

The gateway is administrative/bootstrap infrastructure in this phase. It does not expose inhabitant wallet tools, owner-facing balances, actor capabilities, agent-selected transactions, an economy, an LLM, or a simulator runtime. General actor wallet isolation remains Phase 4 work.

The separate gateway boundary is necessary because Bitcoin Core RPC can create wallets, access private wallet state, sign transactions, mine blocks, and mutate the chain. Neither a future simulator nor an LLM may receive the Core URL or credentials, choose a Core RPC method, submit arbitrary parameters, select a wallet name, or obtain raw Core errors.

The bootstrap is deterministic with respect to the approved bootstrap configuration, the encrypted private provisioning root, the pinned code and image inputs, and the Phase 2 genesis baseline. Repeating bootstrap on the same completed state returns the same manifest bytes and hash without mutation. Rebuilding a disposable state with the same approved inputs and decrypted provisioning root must reproduce addresses, block sequence, transaction, UTXOs, and manifest. A newly generated provisioning root intentionally defines a different bootstrap instance and therefore a different address/manifest identity.

## 2. Dependencies, source of truth, and approval gates

- Phase 2 plan and implementation are explicitly `APPROVED`.
- The implementation base commit is the clean reviewed descendant that contains the explicitly approved version of this plan. The implementation run records that exact commit before changing any source.
- This plan must be explicitly approved before any Phase 3 implementation status may enter `IN_PROGRESS`.
- Preparing this plan does not authorize Phase 3 implementation, Docker mutation, provisioning-root generation, Core startup, or bootstrap execution.
- The implementation must start from a new Phase 3 Compose project and volume. It must not reuse, reset, or delete the preserved `bvs-p2-dev_bitcoin_core_data` volume, whose validation-time mock-time marker is not the pristine bootstrap epoch.
- The pristine Phase 2 baseline is exact: Core `30.3`, regtest genesis at height `0`, no loaded or on-disk wallet, empty mempool, synchronized txindex, no peer activity, and mock time `1767225600`.
- The exact Phase 2 image identity is `sha256:ececbf98a5c6a47c0fcfc41703f6913d204b799e6fb1c31f8b84d8a658d59635`.
- The exact Phase 2 base digest is `sha256:7b140f374b289a7c2befc338f42ebe6441b7ea838a042bbd5acbfca6ec875818`.
- The gateway infrastructure credential loader remains exactly `load_bitcoin_gateway_credentials`, whose Phase 1 scope contains only `BITCOIN_CORE_RPC_USER` and `BITCOIN_CORE_RPC_PASSWORD`.
- The gateway must not call `load_simulator_credentials`, read `OPENROUTER_API_KEY`, load a workspace `.env`, or inspect the process environment for credentials.
- The gateway runtime is exactly Python `3.12.13`, while project metadata remains `>=3.12,<3.13`. Phase 3 adds no application framework and uses the standard-library HTTP server/client plus the already pinned Pydantic and PyYAML dependencies.
- No implementation file may be created until the implementation run reconfirms a clean nested tree, this plan is `APPROVED`, and Phase 3 remains `NOT_STARTED`.

Primary RPC contracts are the versioned Bitcoin Core 30 documentation and source:

- [Core 30 JSON-RPC interface](https://github.com/bitcoin/bitcoin/blob/v30.0/doc/JSON-RPC-interface.md)
- [createwallet](https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/createwallet/)
- [importdescriptors](https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/importdescriptors/)
- [getdescriptorinfo](https://bitcoincore.org/en/doc/30.0.0/rpc/util/getdescriptorinfo/)
- [deriveaddresses](https://bitcoincore.org/en/doc/30.0.0/rpc/util/deriveaddresses/)
- [createpsbt](https://bitcoincore.org/en/doc/30.0.0/rpc/rawtransactions/createpsbt/)
- [walletprocesspsbt](https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/walletprocesspsbt/)
- [finalizepsbt](https://bitcoincore.org/en/doc/30.0.0/rpc/rawtransactions/finalizepsbt/)
- [testmempoolaccept](https://bitcoincore.org/en/doc/30.0.0/rpc/rawtransactions/testmempoolaccept/)
- [sendrawtransaction](https://bitcoincore.org/en/doc/30.0.0/rpc/rawtransactions/sendrawtransaction/)
- [gettxout](https://bitcoincore.org/en/doc/30.0.0/rpc/blockchain/gettxout/)
- [`generatetoaddress` implementation at the Core 30 tag](https://github.com/bitcoin/bitcoin/blob/v30.0/src/rpc/mining.cpp)
- [GnuPG symmetric encryption](https://gnupg.org/documentation/manuals/gnupg/Operational-GPG-Commands.html)
- [GnuPG passphrase and S2K options](https://www.gnupg.org/documentation/manuals/gnupg/GPG-Esoteric-Options.html)

## 3. Exact Phase 3 boundary

### 3.1 Included

- A reproducible, internal-only Python 3.12 gateway image.
- A private Core RPC transport with a closed operation enum and per-operation response validation.
- A small read-only internal HTTP surface for liveness, readiness, and checkpoint inspection.
- A local operator-only administrative command executed inside the exact gateway container.
- Encrypted descriptor wallets for technical mining and government treasury only.
- `ActorProvisioningPolicyV1`, with domain-separated deterministic actor roots and exactly four P2WPKH destinations per actor.
- An ignored encrypted provisioning-root artifact whose plaintext, actor private keys, and private descriptors exist only inside the approved in-memory provisioning boundary.
- A deterministic 101-block maturity sequence.
- One explicitly constructed bootstrap distribution transaction with no automatic coin selection.
- One confirmation block.
- A hash-chained bootstrap journal, supply checkpoint, and canonical manifest.
- Exact idempotency, restart, interruption, verification, recovery, and disposable-reset behavior.
- Unit, integration, security, and end-to-end tests for this boundary.

### 3.2 Excluded

- General inhabitant or owner-facing wallet APIs.
- One wallet per inhabitant, actor capabilities, principal authentication, reservations, or cross-actor authorization.
- Actor-selected inputs, outputs, change, transaction count, or wallet creation.
- General PSBT collaboration or the Phase 7 transaction lifecycle.
- Full village scenario/economy state, event engine, SQLite, JSONL, snapshots, replay, agents, LLMs, prompts, memory, cognition, government investigations, evaluator metrics, or administrator runtime.
- Daily mining or a scheduler.
- External money injection, faucet, automatic replenishment, or supply mutation.
- A common actor holding wallet/output, second allocation transaction, allocation fee, or successor bootstrap checkpoint.
- Core 31.x, mainnet, public testnet, signet, P2TR, mixed scripts, RBF, CPFP, or artificial congestion.
- Phase 4 planning or implementation.

## 4. Phase 3 / Phase 4 wallet dependency resolution

Phase 4 canonically owns actor wallets, capabilities, and isolation. Phase 3 must nevertheless create the final actor-owned bootstrap outpoints directly, because inserting an administrative holding identity would add avoidable graph history, fees, and authority.

Phase 3 creates exactly these production identities:

| Identity/domain | Core wallet in Phase 3 | Economic class | Phase 3 purpose | Post-checkpoint authority |
| --- | --- | --- | --- | --- |
| `technical_mining_v1` | encrypted descriptor wallet | excluded technical | receives every coinbase subsidy and distribution change; signs only the bootstrap distribution | no economic-spend capability; future mining/fee operations require a later bounded capability |
| `government_treasury_v1` | encrypted descriptor wallet | economic | receives exactly `14,000,000` sats | locked; no treasury API in Phase 3 |
| fifteen deterministic actor roots | none | actor economic | each supplies four final bootstrap destinations with logical `40,30,20,10` ownership | no Phase 3 spend route; Phase 4 imports only the matching actor's reconstructed private descriptors behind its capability |

No common holding identity, administrative actor wallet, production temporary-test identity, or second allocation transaction exists. Disposable integration tests may create test-only wallets under a `bvs-p3-test-*` project with zero economic classification; those wallets and volumes never enter a production manifest.

The selected direct-provisioning approach is:

1. Phase 3 applies `ActorProvisioningPolicyV1` with `actor_provisioning_policy_id = "deterministic_actor_roots_v1"`.
2. It deterministically derives fifteen mutually isolated private actor roots from the encrypted provisioning root. Each actor root derives exactly four private P2WPKH keys for the logical `40,30,20,10` split.
3. The one Phase 3 distribution transaction pays those sixty final actor destinations directly. Each private-manifest record binds an actor identifier, logical split position, exact satoshi value, physical `vout`, and public address/script fingerprints.
4. Actor WIFs and private descriptors are never imported into any Phase 3 Core wallet and never persist. The private manifest contains no private key material and no government-visible mapping.
5. Phase 4 creates encrypted actor wallets and actor capabilities without mining a block, creating a transaction, changing a value, changing geometry, injecting funds, paying a fee, or duplicating an actor descriptor into an administrative wallet. After an operator unlocks the same approved provisioning boundary, Phase 4 reconstructs each actor's four private descriptors, imports them with a full bootstrap rescan, and verifies exactly the four matching outpoints.
6. The future isolation invariant is: after actor-wallet adoption, a bootstrap actor outpoint is visible as an owned wallet UTXO and spendable only through the capability for its matching actor. No government, technical, bootstrap-administrative, or other actor capability may expose it as owned/spendable or spend it. This ownership-view rule does not hide the public output from canonical government full-chain observation.

The Phase 3 economic equation is final:

```text
government-controlled economic UTXOs
+ actor-controlled economic UTXOs
= 150,000,000 sats
```

Phase 4 may realize wallet/capability ownership of the already existing actor scripts, but it does not extend or replace the Phase 3 chain checkpoint.

## 5. Canonical closed supply and exact UTXO geometry

### 5.1 Approved totals

All monetary values are integer satoshis:

```text
government allocation          14,000,000
direct actor allocations      136,000,000
temporary/test allocation               0
administrative holding                  0
                              -----------
total economic supply         150,000,000
```

The Phase 3 checkpoint equation is:

```text
economic supply
= government-controlled economic UTXOs
+ actor-controlled economic UTXOs
+ temporary/test economic UTXOs

150,000,000
= 14,000,000
+ 136,000,000
+ 0
```

There is no unallocated economic term and no later allocation transaction.

The longer-run canonical conservation equation remains distinct:

```text
economic UTXO value
+ accepted/confirmed cumulative economic fees
+ explicit external withdrawals
= initial economic supply
+ explicit versioned external injections
```

Phase 3 has no external withdrawal or injection. Its distribution fee is paid and re-received wholly inside the excluded technical domain, so the day-zero economic supply remains exactly `150,000,000` sats.

### 5.2 Integer split and remainder policy

For an inhabitant balance `B`:

```text
split_40 = floor(B * 40 / 100)
split_30 = floor(B * 30 / 100)
split_20 = floor(B * 20 / 100)
split_10 = B - split_40 - split_30 - split_20
```

Any integer remainder is assigned to the logical `split_10` output. Each actor's private logical split order is always `split_40`, `split_30`, `split_20`, `split_10`. This value rule is versioned as `four_split_40_30_20_10_v1`; it does not define consecutive on-chain `vout` positions. Every approved balance is divisible so no remainder occurs in the canonical scenario, but unit tests cover non-divisible values.

### 5.3 Exact direct actor allocations

Canonical inhabitant order follows the approved roadmap, not locale sorting:

| Index | Identifier | Total sats | 40% | 30% | 20% | 10%/remainder |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 0 | `ada` | 18,000,000 | 7,200,000 | 5,400,000 | 3,600,000 | 1,800,000 |
| 1 | `biel` | 4,500,000 | 1,800,000 | 1,350,000 | 900,000 | 450,000 |
| 2 | `carla` | 4,000,000 | 1,600,000 | 1,200,000 | 800,000 | 400,000 |
| 3 | `didac` | 14,000,000 | 5,600,000 | 4,200,000 | 2,800,000 | 1,400,000 |
| 4 | `elena` | 10,000,000 | 4,000,000 | 3,000,000 | 2,000,000 | 1,000,000 |
| 5 | `ferran` | 20,000,000 | 8,000,000 | 6,000,000 | 4,000,000 | 2,000,000 |
| 6 | `gina` | 8,000,000 | 3,200,000 | 2,400,000 | 1,600,000 | 800,000 |
| 7 | `hugo` | 9,000,000 | 3,600,000 | 2,700,000 | 1,800,000 | 900,000 |
| 8 | `iris` | 12,000,000 | 4,800,000 | 3,600,000 | 2,400,000 | 1,200,000 |
| 9 | `jordi` | 11,000,000 | 4,400,000 | 3,300,000 | 2,200,000 | 1,100,000 |
| 10 | `laia` | 10,000,000 | 4,000,000 | 3,000,000 | 2,000,000 | 1,000,000 |
| 11 | `marc` | 5,500,000 | 2,200,000 | 1,650,000 | 1,100,000 | 550,000 |
| 12 | `nuria` | 7,000,000 | 2,800,000 | 2,100,000 | 1,400,000 | 700,000 |
| 13 | `oriol` | 2,000,000 | 800,000 | 600,000 | 400,000 | 200,000 |
| 14 | `paula` | 1,000,000 | 400,000 | 300,000 | 200,000 | 100,000 |

The table sums to `136,000,000` sats and sixty direct actor outputs. Its actor and split order defines private logical slot indices only.

### 5.4 Deterministic physical output ordering

Consecutively placing all four outputs for each inhabitant would disclose an intended grouping directly in transaction position. The canonical baseline therefore uses:

```text
economic_output_ordering_policy_id = "actor_hmac_slot_permutation_v1"
```

For each logical actor slot, define:

```text
logical_slot_index = 4 * actor_index + split_index
logical_slot_id = actor_identifier + ":" + split_label

ordering_key = HMAC-SHA256(
    key=actor_output_order_root,
    message=ASCII("bvs-phase03-output-order-v1")
            || 0x00 || scenario_id
            || 0x00 || actor_identifier
            || 0x00 || split_label
)
```

The sixty slots are sorted by the unsigned lexicographic bytes of `ordering_key`, with `logical_slot_index` as the deterministic collision tie-breaker. Physical actor outputs occupy `vout` 1 through 60 in that sorted order. The government output remains `vout` 0 and excluded technical change remains `vout` 61. Modulo reduction, runtime randomness, host ordering, locale sorting, and nondeterministic shuffling are prohibited.

The ordering keys, actor-output-order root, provisioning root, actor roots, and private keys are never stored in the manifest. The canonical private manifest records the policy identifier and, for each output, the logical slot index, actor identifier, split label, physical `vout`, value, and public address/script fingerprints. That mapping is evaluator/researcher-only and is never returned to government or through the ordinary checkpoint HTTP route. The public amounts and graph may still support imperfect government hypotheses; withholding the private mapping is not a claim that grouping is impossible to infer.

Future sensitivity experiments must compare this canonical policy with the explicitly confounded deterministic policy:

```text
actor_grouped_v1
```

Under that sensitivity only, the sixty actor outputs are physically grouped by canonical actor order and private logical split order. Both conditions preserve identical logical allocations, record the ordering-policy identifier in their private manifests and run manifests, and keep the actor mapping unavailable to government.

### 5.5 Excluded technical domain

Regtest subsidy is `5,000,000,000` sats for each of heights 1–102. At the final height:

```text
total subsidy issued                   510,000,000,000
- economic supply                         150,000,000
                                         ---------------
excluded technical UTXO balance        509,850,000,000
```

The bootstrap transaction fee is paid from a technical coinbase and is received by the technical mining address in the confirmation block. It therefore does not alter either side of the economic equation. The manifest separately records mature, immature, change, fee, and total excluded-technical values.

Future subsidies and mining fees remain excluded. No hidden faucet, balance top-up, automatic injection, or administrative refill exists. Any later economic-supply change requires a named versioned experimental event and a revised conservation equation.

## 6. Service topology and permitted RPC exceptions

### 6.1 Compose services

Phase 3 Compose contains:

1. `bitcoin-core-init`: approved Phase 2 data-volume initializer; no network or secret.
2. `bitcoin-core`: approved Core 30.3 service.
3. `bitcoin-core-probe`: approved opt-in Phase 2 authentication probe.
4. `bitcoin-gateway-init`: one-shot root-only initializer for the gateway state volume; no network or secret.
5. `bitcoin-gateway`: non-root gateway service at the reserved Core-network address.

No simulator, actor, LLM, database, economy, evaluator, administrator, or Phase 4 service is added.

### 6.2 Networks

| Network | Subnet | Members | Purpose |
| --- | --- | --- | --- |
| `bitcoin_rpc` | `172.30.30.0/29`, internal | Core `.2`, gateway `.3`, opt-in Phase 2 probe `.4` | Core RPC only |
| `gateway_api` | `172.30.31.0/29`, internal | gateway `.2`; future simulator `.3` reserved | bounded gateway API only |

The gateway binds its API only to `172.30.31.2:8080`. It publishes no host port. Core is never attached to `gateway_api`; a future simulator is never attached to `bitcoin_rpc`. The doctor gate rejects a collision on either subnet and never chooses another automatically.

### 6.3 Sole-client rule and exact exceptions

The application rule is:

```text
future simulator -> bounded gateway API -> private CoreRpcClient -> Bitcoin Core
```

Only `src/bitcoin_village/bitcoin_gateway/core_rpc.py` may implement application-level Core JSON-RPC transport or load the Phase 1 gateway credential model.

The limited non-application exceptions are:

- the Core container's own authenticated health/readiness script using its owner-only cookie;
- the approved `bitcoin-core-probe` and the one-off wrong-source probe used only by Phase 2 authentication/security tests;
- the approved Phase 2 gate's baseline, mock-time, and clean-stop checks, which remain local administrative validation scripts and are not installed in a simulator image; and
- the Phase 3 bootstrap authority, which runs inside the exact gateway container and uses the same closed typed gateway operations, never a separate raw client.

No exception provides a generic RPC proxy, a host endpoint, a simulator import, or an LLM path. Architecture tests enumerate these exact paths and fail on any additional Core URL, `bitcoin-cli`, RPC credential loader, Basic-auth construction, or raw method transport.

## 7. Gateway image and runtime contract

### 7.1 Pinned Python base

The approved gateway language and image locator are:

```text
Python 3.12.13
python:3.12.13-slim-bookworm
```

The tag is an online acquisition locator only, not a frozen build identity. This plan deliberately contains no guessed index, platform-manifest, configuration, or layer digest. During the approved implementation, the acquisition helper must resolve only the Docker Official Image repository `docker.io/library/python`, reject arbitrary registries/repositories/tags, and obtain and validate:

- the exact multi-platform image-index digest;
- the exact `linux/amd64` platform-manifest digest;
- the exact `linux/arm64/v8` platform-manifest digest;
- each selected platform manifest's configuration digest; and
- each selected platform manifest's ordered layer digests.

Acquisition verifies media types, index membership, platform/architecture metadata, blob sizes, every content digest, configuration identity, and ordered layer closure before atomically freezing an ignored OCI layout and a sanitized acquisition record. The exact identities are written to implementation evidence before the first offline build. Any changed tag resolution, missing platform, foreign/unexpected layer, digest mismatch, or incomplete artifact is quarantined and fails closed.

All subsequent verification and builds consume the frozen OCI layout through its acquired index and native platform digest with networking disabled. They never resolve the mutable tag again, use a daemon-local tag as identity, or substitute a mirror. The build must fail unless the base reports exactly `Python 3.12.13`.

The gateway build installs only the existing locked runtime dependencies from a hash-locked ignored wheelhouse with `--no-index`, `--require-hashes`, and network disabled. It does not add FastAPI, Uvicorn, Requests, HTTPX, a Bitcoin library, or an LLM/provider package.

### 7.2 Container contract

- `python --version`, `sys.version_info`, and the internal runtime evidence probe report exactly Python `3.12.13`; any other patch release fails the image gate.
- Project metadata preserves `requires-python = ">=3.12,<3.13"`.
- The image copies only `src/bitcoin_village/`, the gateway entry point, and validated runtime dependency wheels.
- Source-tree, source-inventory, wheel, base index/platform/config/layer, and final image digests are recorded.
- Default user is numeric non-root `10001:10001`; Compose uses the explicit validated host UID/GID.
- Root filesystem is read-only; all capabilities are dropped; `no-new-privileges` and bounded PIDs apply.
- Writable locations are only `/var/lib/bitcoin-gateway` and explicit mode-`0700` tmpfs mounts.
- The gateway state volume is initialized by `bitcoin-gateway-init`; that root process has no network and mounts no secret.
- The gateway mounts only `secrets/bitcoin-gateway.env`, read-only. The encrypted provisioning artifact and its unlock passphrase are never mounted into a service.
- It receives no `bitcoin-core-rpcauth.conf`, Core cookie, OpenRouter file, Docker socket, host namespace, arbitrary bind mount, or second secret scope.
- Credentials and wallet material never enter Dockerfile arguments, image layers, labels, environment, argv, health output, or Compose interpolation.
- The service uses fixed sanitized logging installed through the Phase 1 security package.

### 7.3 Immutable source identity and two-commit implementation workflow

Phase 3 must never build from the mutable working directory or claim that a sealed bootstrap corresponds to a commit that did not exist when the image was built. The selected workflow is explicitly two-commit:

1. a runtime/source commit containing the exact reviewed implementation tree; then
2. an evidence/status commit containing sanitized evidence and the `READY_FOR_REVIEW` status transition.

Before any implementation edit, record the clean approved-plan `HEAD` as `implementation_base_commit`. After the reviewed runtime, configuration, build helpers, tests, and compatibility changes are complete:

1. Stage exactly the approved runtime/source payload, excluding `docs/evidence/phase-03.md` and the final status update.
2. Inspect `git diff --cached --name-status`, compare it with the plan's exact path allowlist, run staged secret and whitespace gates, and fail on any missing, extra, renamed, deleted, untracked source, or unstaged source path.
3. Create the immutable staged tree with `git write-tree` and record the full object ID as `source_tree_oid`.
4. Generate a canonical source inventory from `git ls-tree -r -z --full-tree <source_tree_oid>`. For every regular blob it records the UTF-8 path, Git mode, blob object ID, byte length, and SHA-256; entries are sorted by raw path bytes and encoded as canonical JSON. Reject submodules, symlinks, non-regular modes, duplicate/invalid paths, and case-fold collisions. Hash the canonical bytes as `source_inventory_sha256`.
5. Export exactly `source_tree_oid` with `git archive` into a newly created mode-`0700` temporary directory, extract without links or path traversal, and recompute the complete inventory from exported bytes. The export must match the tree-derived inventory byte-for-byte.
6. Build and test only from that exported directory. The source build context must not resolve, mount, copy, or traverse the repository working directory, `.git`, untracked files, ignored files, or host-relative parent paths.
7. Re-publish the previously verified Python OCI blobs and wheel artifacts by content digest into fresh mode-`0700` temporary artifact contexts outside the repository, then re-verify them. Docker receives no repository `.tools/` path. BuildKit mounts the wheel context read-only for installation without copying wheel archives into the final layer; these are explicit recorded supply-chain inputs, never ignored working-tree inputs.
8. Build twice with `--network=none`, inspect image configuration and every layer, and prove that every source-derived file maps to the exported inventory and every dependency-derived file maps to a verified artifact. Provenance, context-transfer logs, and negative canaries must show that no unstaged, untracked, ignored, `.git`, secret, cache, or sentinel working-tree file entered either image.
9. Record `implementation_base_commit`, `source_tree_oid`, `source_inventory_sha256`, Python base identities, wheel hashes, and final `gateway_image_digest` in sanitized build evidence.
10. Create the runtime/source commit directly from the unchanged index and require its commit tree to equal `source_tree_oid`. This commit is the final Phase 3 implementation commit named in `docs/evidence/phase-03.md` and the progress record.
11. Create and stage only the sanitized evidence/status payload in a second commit. It may name the already existing runtime/source implementation commit; neither it nor the bootstrap manifest attempts to include the evidence/status commit's own hash.

The private bootstrap manifest records exactly `implementation_base_commit`, `source_tree_oid`, and `source_inventory_sha256` for source identity, plus `gateway_image_digest`. It does not contain a terminal or prospective Git commit, a dirty-tree boolean, or an evidence/status commit. The tracked implementation evidence separately proves that the runtime/source commit tree equals `source_tree_oid` and records that already existing implementation commit. The final review handoff records the evidence/status commit after it exists; the tracked document does not try to contain its own hash.

## 8. Exact implementation files

### 8.1 Files to create during an approved implementation

- `docker/bitcoin-gateway/Dockerfile`
- `requirements.gateway.lock`
- `scenarios/bootstrap/closed_supply_150m_v1.yaml`
- `src/bitcoin_village/bitcoin_gateway/__init__.py`
- `src/bitcoin_village/bitcoin_gateway/api.py`
- `src/bitcoin_village/bitcoin_gateway/audit.py`
- `src/bitcoin_village/bitcoin_gateway/auth.py`
- `src/bitcoin_village/bitcoin_gateway/bootstrap.py`
- `src/bitcoin_village/bitcoin_gateway/config.py`
- `src/bitcoin_village/bitcoin_gateway/core_rpc.py`
- `src/bitcoin_village/bitcoin_gateway/errors.py`
- `src/bitcoin_village/bitcoin_gateway/keys.py`
- `src/bitcoin_village/bitcoin_gateway/manifest.py`
- `src/bitcoin_village/bitcoin_gateway/schemas.py`
- `src/bitcoin_village/bitcoin_gateway/service.py`
- `src/bitcoin_village/bitcoin_gateway/state.py`
- `scripts/gateway_dependency_artifact.py`
- `scripts/phase03_gateway_gate.py`
- `scripts/phase03_source_tree.py`
- `scripts/phase03_provisioning_secret.py`
- `tests/unit/test_gateway_api.py`
- `tests/unit/test_gateway_bootstrap.py`
- `tests/unit/test_gateway_config.py`
- `tests/unit/test_gateway_core_rpc.py`
- `tests/unit/test_gateway_keys.py`
- `tests/unit/test_gateway_manifest.py`
- `tests/unit/test_gateway_source_identity.py`
- `tests/unit/test_gateway_state.py`
- `tests/integration/test_gateway_compose.py`
- `tests/security/test_gateway_isolation.py`
- `tests/e2e/test_phase03_bootstrap.py`
- `docs/evidence/phase-03.md`, only after real approved implementation evidence exists

### 8.2 Files to modify during implementation

- `.dockerignore`, as defense in depth for the exported source context; verified base/wheel artifacts use separate digest-bound contexts and no repository `.tools/` path enters the source context.
- `.gitignore`, only if a new generated Phase 3 state/manifest suffix is not already covered.
- `compose.yaml`, to add the gateway services, state volume, and `gateway_api` network.
- `docker/bitcoin-core/healthcheck.sh`, to retain semantic Core readiness while removing only the Phase 2-specific height-zero/empty-wallet assertions.
- `scripts/phase02_core_gate.py`, to preserve an explicit fresh-baseline check outside the general Core health check and to recognize the reviewed Phase 3 status boundary.
- `tests/integration/test_bitcoin_core_compose.py`, to keep the Phase 2 fresh-baseline assertions on a disposable Phase 2 project.
- `tests/security/test_bitcoin_core_isolation.py`, to enforce the new exact secret/network grants and sole-client exceptions.
- `pyproject.toml`, only to register a `phase3_docker` marker; no application dependency version changes.
- `README.md`, `PROGRESS.md`, and `IMPLEMENTATION_PHASES.md`, only for implemented commands/evidence and the `READY_FOR_REVIEW` gate.

### 8.3 Ignored runtime material

- `.tools/phase-03/` for verified base/wheel caches, build state, OCI archives, sanitized evidence input, and generated manifests.
- `secrets/phase03-provisioning-root.gpg`, an integrity-protected GnuPG symmetric-encryption artifact with owner-only mode `0600`; no plaintext counterpart is permitted.
- `bitcoin_gateway_state` Compose volumes.
- Core wallets, blocks, chainstate, PSBTs, raw transactions, and journals inside named volumes or ignored Phase 3 state.

No secret, wallet file, Docker archive, cache, runtime state, ignored credential, generated private manifest, or private source artifact may be staged. Only the sanitized reviewed evidence document may enter the evidence/status commit.

## 9. Credential, provisioning, key, and wallet policy

### 9.1 Infrastructure credential scope

The gateway loads exactly `secrets/bitcoin-gateway.env` through `load_bitcoin_gateway_credentials`. Unknown, simulator, or OpenRouter fields remain rejected. The Core user/password are placed only in an in-memory HTTP Basic header inside `CoreRpcClient`; they are registered with Phase 1 secret scanning and never serialized.

`secrets/phase03-provisioning-root.gpg` is provisioning key material, not an added environment or infrastructure credential field. `phase03_provisioning_secret.py` is the only host-side interface to it:

- it accepts only that fixed descriptor-relative path, rejects symlinks/non-regular files/wrong ownership/wrong mode/wrong link count, and refuses overwrite;
- `init` generates exactly 32 bytes with the operating-system CSPRNG and immediately symmetrically encrypts them with integrity protection and GnuPG AES-256 under `provisioning_secret_boundary_policy_id = "gpg_symmetric_aes256_s2k_v1"`;
- GnuPG runs in batch/loopback mode with a private temporary home, no option files, SHA-512 iterated-and-salted S2K mode 3, exact requested S2K count `65011712`, and the symmetric-key cache disabled;
- the operator supplies the unlock passphrase through a protected inherited file descriptor or an interactive no-echo prompt, never through argv, environment, config, repository files, logs, or evidence;
- no command prints the root, its digest, derived private material, or the passphrase; and
- the helper and bootstrap command require disabled core dumps and non-dumpable secret-processing processes; plaintext exists only in bounded process memory and a one-way anonymous pipe, never in a temporary file, mount, named volume, manifest, journal, or crash artifact.

For `bootstrap`, the host helper verifies the encrypted artifact, decrypts exactly 32 bytes, and streams those bytes through stdin to the label-verified short-lived internal bootstrap command. The command rejects short, long, trailing, repeated, or terminal-origin plaintext, best-effort overwrites its bounded mutable secret buffers, releases references, and exits on every path. The provisioning artifact itself is not mounted into Core or the gateway. Recovery and future Phase 4 provisioning require a fresh operator unlock of the same artifact; failure to unlock never causes regeneration or fallback.

### 9.2 `ActorProvisioningPolicyV1` and deterministic key derivation

The policy identifier is:

```text
actor_provisioning_policy_id = "deterministic_actor_roots_v1"
```

No mnemonic, xprv, WIF, private descriptor, private scalar, actor root, domain root, or passphrase is stored in config, source, logs, API responses, manifests, journals, evidence, or production test fixtures.

The exact domain roots are:

```text
technical_root = HMAC-SHA256(
    key=provisioning_root,
    message=ASCII("bvs-phase03-technical-root-v1")
            || 0x00 || scenario_id
)

government_root = HMAC-SHA256(
    key=provisioning_root,
    message=ASCII("bvs-phase03-government-root-v1")
            || 0x00 || scenario_id
)

actor_root(actor_identifier) = HMAC-SHA256(
    key=provisioning_root,
    message=ASCII("bvs-phase03-actor-root-v1")
            || 0x00 || scenario_id
            || 0x00 || actor_identifier
)

actor_output_order_root = HMAC-SHA256(
    key=provisioning_root,
    message=ASCII("bvs-phase03-actor-output-order-root-v1")
            || 0x00 || scenario_id
)
```

The canonical actor list produces exactly fifteen unique actor roots. Technical, government, actor, and actor-output-order domains are disjoint by construction; a key coordinate valid in one domain cannot select material in another.

For each required P2WPKH slot, derive a compressed regtest/testnet private key by rejection sampling:

```text
candidate = HMAC-SHA256(
    key=identity_domain_root,
    message=ASCII("bvs-phase03-p2wpkh-key-v1")
            || 0x00 || purpose
            || 0x00
            || uint32_be(index)
            || uint32_be(counter)
)
```

The first candidate in `[1, secp256k1_order - 1]` is encoded only in memory as compressed testnet WIF (`0xef || key || 0x01`, Base58Check). Technical purposes are `mining/0` and `change/0`; the government purpose is `receive/0`; each actor root has exactly `split_40/0`, `split_30/0`, `split_20/0`, and `split_10/0`.

Inside the provisioning boundary, Core `getdescriptorinfo` converts each transient `wpkh(WIF)` input to its public canonical descriptor/checksum and `deriveaddresses` returns the address. The actor private input and private descriptor may exist only in gateway/Core request-processing memory and are never imported. Phase 3 retains for each actor slot only its public descriptor fingerprint, public address, decoded scriptPubKey, script fingerprint, logical coordinates, value, and `vout`. Every result must be a unique `bcrt1q` P2WPKH address with script type `witness_v0_keyhash`.

For technical and government slots only, `importdescriptors` imports the checksummed private descriptor into the matching encrypted wallet. Their wallet passphrases use a distinct purpose under their respective domain roots:

```text
base64url_no_padding(
    HMAC-SHA256(
        key=identity_domain_root,
        message=ASCII("bvs-phase03-wallet-passphrase-v1")
                || 0x00 || identity_id
    )
)
```

Passphrases exist only in memory. Administrative wallets are unlocked for at most five seconds immediately around the exact private-key import or signing operation and are locked in a `finally` path. A failed lock is a hard error and blocks checkpoint sealing.

### 9.3 Deterministic wallet names

Wallet names are internal and never returned through the HTTP API or manifest:

```text
"w_" + first_24_hex(
    SHA256(
        ASCII("bvs-phase03-wallet-name-v1")
        || 0x00 || scenario_id
        || 0x00 || identity_id
    )
)
```

Identity IDs are exactly:

- `technical_mining_v1`
- `government_treasury_v1`

The gateway percent-encodes wallet names in Core wallet RPC paths. No caller supplies a wallet name.

### 9.4 Wallet creation and descriptor slots

Every production wallet uses:

```text
createwallet(
    wallet_name=<derived internal name>,
    disable_private_keys=false,
    blank=true,
    passphrase=<derived in memory>,
    avoid_reuse=false,
    descriptors=true,
    load_on_startup=true,
    external_signer=false
)
```

Required administrative key slots and address order:

1. technical mining receive: `technical_mining_v1 / mining / 0`;
2. government receive: `government_treasury_v1 / receive / 0`;
3. technical distribution change: `technical_mining_v1 / change / 0`.

Actor destinations are derived transiently from the fifteen actor roots in canonical actor order and logical `40,30,20,10` split order. They do not belong to a Phase 3 Core wallet. Section 5.4's versioned HMAC permutation maps each private logical actor slot to one physical `vout`.

Administrative imports use `timestamp="now"`, `active=false`, and exact safe labels for non-internal destinations. The technical change descriptor uses `internal=true` and no label. Actor descriptors are not imported in Phase 3. The code never calls `getnewaddress`, `getrawchangeaddress`, or relies on a mutable keypool index.

Wallet fingerprints are SHA-256 hashes of canonical JSON arrays of public descriptors ordered by their fixed administrative key-slot identifiers. Actor public-descriptor fingerprints are SHA-256 hashes of canonical public descriptor text; address/script fingerprints are SHA-256 hashes of decoded scriptPubKey bytes. None is a hash of a secret.

## 10. Gateway API, authorization, and safe errors

### 10.1 Phase 3 HTTP endpoints

The only HTTP routes are:

| Method and path | Input | Output | Authorization | Mutation |
| --- | --- | --- | --- | --- |
| `GET /v1/health/live` | none | `GatewayLivenessV1` | internal network | none; no Core call |
| `GET /v1/health/ready` | none | `GatewayReadinessV1` | internal network | none |
| `GET /v1/bootstrap/checkpoint` | none | `BootstrapCheckpointViewV1` | internal network | none |

Every other method/path returns a fixed `route_not_found` response. Phase 3 exposes no mutating HTTP endpoint. In particular there is no `/rpc`, method parameter, wallet parameter, raw transaction endpoint, debug endpoint, OpenAPI UI, metrics dump, shell, or arbitrary JSON passthrough.

The complete bootstrap manifest is not an HTTP resource. The administrative commands are available only through:

```text
phase03_gateway_gate.py bootstrap --project-name <exact> --scenario scenarios/bootstrap/closed_supply_150m_v1.yaml
phase03_gateway_gate.py export-private-manifest --project-name <exact>
```

The gate resolves and label-verifies the exact running gateway container, then uses `docker compose exec` to run the internal bootstrap entry point. Docker-daemon control is the local administrative authorization boundary. The entry point mints a non-serializable `BootstrapAuthority` object; HTTP payloads and ordinary Python callers cannot construct it.

`export-private-manifest` is a local evaluator/researcher-only capability. It verifies the sealed checkpoint, copies the exact manifest without writing it to stdout, and atomically publishes it mode `0600` only below the ignored `.tools/phase-03/private/<project-name>/` directory. It refuses arbitrary destinations, symlinks, an unsealed state, wrong labels, or a manifest/hash mismatch. Future evaluator ingestion uses this private artifact path or an equivalent reviewed local capability; no simulator, government, inhabitant, ordinary gateway caller, or HTTP client receives it.

### 10.2 `BootstrapCheckpointViewV1` information boundary

`GET /v1/bootstrap/checkpoint` returns an error until the checkpoint is sealed. Its successful `data` object has exactly this allowlist and no extension map:

```text
BootstrapCheckpointViewV1 {
  schema_version: "bootstrap-checkpoint-view-v1",
  checkpoint_state: "SEALED",
  scenario_id: "closed_supply_150m_v1",
  bootstrap_policy_id: "closed_supply_bootstrap_v1",
  geometry_id: "four_split_40_30_20_10_v1",
  actor_provisioning_policy_id: "deterministic_actor_roots_v1",
  actor_output_classification: "direct_actor_economic_v1",
  economic_output_ordering_policy_id: "actor_hmac_slot_permutation_v1",
  behavioral_measurement_start_height: 103,
  behavioral_measurement_start_height_policy_id:
      "after_last_bootstrap_confirmation_v1",
  bootstrap_history_visibility:
      "government_full_chain_no_private_mapping_v1",
  bootstrap_transaction_classification:
      "exclude_bootstrap_from_behavioral_metrics_v1",
  final_height: integer,
  best_block_hash: lowercase_hex_64,
  manifest_hash: "sha256:" + lowercase_hex_64,
  total_economic_supply_sats: integer,
  government_economic_sats: integer,
  actor_economic_sats: integer,
  validity_status: "verified"
}
```

At the Phase 3 checkpoint, `final_height` is `102`, totals are `150000000`, `14000000`, and `136000000`, and `behavioral_measurement_start_height` is exactly `103`. Block 103 does not exist at checkpoint sealing; `103` is the first possible behavioral block after the final bootstrap-classified transaction confirms at height 102. Actor outputs are final, so no successor allocation checkpoint or intervening setup transaction is needed.

The route must never return, directly or nested:

- an actor or intended-future-actor identifier;
- a logical-slot-to-`vout` or output-to-actor mapping;
- an individual address, script, outpoint, output, value record, transaction detail, or block inventory;
- a Core wallet name, internal wallet identifier, descriptor, wallet fingerprint, address fingerprint, or script fingerprint;
- a private economic classification, technical-domain breakdown, journal entry, source inventory, or Git/source identity;
- raw or partially filtered manifest content; or
- a generic metadata/details/extensions object that could bypass the field allowlist.

Tests construct a private-manifest fixture with unique canaries in every forbidden field, serialize the real HTTP response recursively, and prove exact-key equality plus absence of every forbidden key and value. The same negative assertions apply to success and error responses.

### 10.3 Common response envelopes

Successful HTTP responses:

```text
GatewayResponseV1 {
  schema_version: "gateway-response-v1",
  ok: true,
  code: <closed success code>,
  data: <route-specific schema>
}
```

Errors:

```text
GatewayErrorV1 {
  schema_version: "gateway-error-v1",
  ok: false,
  code: <closed stable code>,
  message: <fixed sanitized sentence>,
  retryable: bool,
  operation_id: <safe deterministic identifier or null>,
  state: <closed bootstrap state or null>,
  details: <allowlisted non-secret scalar fields only>
}
```

Core numeric error codes may inform internal mapping but Core error messages, HTTP bodies, traces, wallet names, descriptors, credentials, passphrases, WIFs, PSBTs, raw transactions, and attacker-supplied text never enter responses or ordinary logs.

Stable error codes include:

- `core_unavailable`
- `core_timeout`
- `core_protocol_invalid`
- `core_version_mismatch`
- `wrong_chain`
- `txindex_not_ready`
- `phase2_baseline_mismatch`
- `provisioning_secret_invalid`
- `authorization_denied`
- `bootstrap_state_conflict`
- `bootstrap_sealed`
- `wallet_state_mismatch`
- `wallet_locked`
- `descriptor_rejected`
- `address_type_rejected`
- `maturity_sequence_mismatch`
- `coinbase_not_mature`
- `bootstrap_input_mismatch`
- `bootstrap_fee_fixed_point_unavailable`
- `bootstrap_structure_mismatch`
- `mempool_rejected`
- `broadcast_conflict`
- `confirmation_mismatch`
- `utxo_mismatch`
- `supply_mismatch`
- `manifest_missing`
- `manifest_invalid`
- `manifest_chain_mismatch`
- `recovery_ambiguous`
- `reset_target_rejected`

### 10.4 Safe audit metadata

`GatewayAuditEventV1` contains only:

- schema version and deterministic audit event ID;
- operation ID and closed operation name;
- authorization scope;
- prior and resulting bootstrap states;
- scenario/bootstrap identifiers;
- administrative-wallet public fingerprints or an aggregate actor-destination count/set fingerprint when relevant, never an individual actor address, actor identifier, or logical/physical mapping;
- txid, vout, block hash, height, counts, and integer satoshi values when relevant;
- stable result/error code and retryable flag;
- previous audit hash and current audit hash; and
- bounded duration class, with wall time excluded from deterministic manifest comparison.

It never contains a credential, cookie, wallet name, passphrase, root secret, WIF, private/public descriptor text, PSBT, raw transaction, HTTP authorization value, Core error body, seed, or private key.

## 11. Closed typed Core operations

`CoreRpcClient` has a private `_execute(CoreOperation, ValidatedParams)` method. `CoreOperation` is a closed enum; no public `call_rpc(method, params)` or string-selected method exists. Every operation validates its request before transport and validates the exact response shape before returning.

Allowed Core RPC methods are limited to:

- readiness/chain: `getnetworkinfo`, `getblockchaininfo`, `getindexinfo`, `getmempoolinfo`, `getblockcount`, `getblockhash`, `getblockheader`, `getblock`, `getrawtransaction`, `gettxout`, `getmempoolentry`, `getblocktemplate`;
- wallet administration: `listwallets`, `listwalletdir`, `createwallet`, `loadwallet`, `getwalletinfo`, `importdescriptors`, `listdescriptors`, `getaddressinfo`, `getbalances`, `listunspent`, `gettransaction`, `walletpassphrase`, `walletlock`;
- descriptor/address: `getdescriptorinfo`, `deriveaddresses`, `validateaddress`;
- bootstrap-only block/time: `setmocktime`, `generatetoaddress`;
- bootstrap-only transaction: `createpsbt`, `decodepsbt`, `walletprocesspsbt`, `finalizepsbt`, `decoderawtransaction`, `testmempoolaccept`, `sendrawtransaction`.

Explicitly forbidden methods include `walletcreatefundedpsbt`, `fundrawtransaction`, `send`, `sendall`, `sendmany`, `sendtoaddress`, `signrawtransactionwithwallet`, `signrawtransactionwithkey`, `sethdseed`, `dumpprivkey`, `listdescriptors true`, backup/export RPCs, network-management RPCs, and every unlisted method.

All BTC-denominated Core values are serialized as exact eight-decimal strings and parsed with `Decimal`; binary floating point is prohibited. Conversion to sats rejects more than eight decimal places, negative values where forbidden, overflow, and non-integral satoshis.

## 12. Exact internal operation contracts

Every operation below requires an internal `AuthorizationContextV1` with a closed scope, safe operation ID, bootstrap ID, and expected prior state. The context is engine-created; no caller-supplied principal, actor ID, wallet name, or RPC method grants authority.

| Operation | Inputs | Outputs | Scope and state | Idempotency | Safe audit/recovery |
| --- | --- | --- | --- | --- | --- |
| `read_core_readiness` | none | version, chain, height/hash, txindex, mempool count, mock time | `readiness`; any state | read-only | records versions/heights/codes; retry on unavailable |
| `verify_phase2_baseline` | expected genesis/version/epoch | `Phase2BaselineV1` | `bootstrap_admin`; `EMPTY` only | repeated exact check equal | mismatch fails without mutation |
| `ensure_admin_wallet` | internal technical/government identity policy | `WalletRefV1` with public fingerprint only | `bootstrap_admin`; `ROOT_READY`/`ADMIN_WALLETS_READY` | create or exact-verify existing | unknown/altered wallet fails closed |
| `ensure_admin_address` | internal wallet ref, purpose, index | address and script fingerprint | `bootstrap_admin`; before distribution | derive/import or exact-verify | private descriptor never leaves operation |
| `derive_actor_destinations` | canonical actor list and `ActorProvisioningPolicyV1` | sixty public destination records | `bootstrap_admin`; `ADMIN_WALLETS_READY` through `CONFIRMED` | first derivation or read-only exact verification | actor private material remains transient; no wallet import |
| `set_bootstrap_mock_time` | expected prior epoch, target epoch | applied epoch/template epoch | `bootstrap_admin`; mining states | same epoch is no-op | decrease/mismatch fails |
| `generate_bootstrap_block` | expected height, target epoch, mining address ref | one `BlockRefV1` | `bootstrap_admin`; `MATURITY_IN_PROGRESS` or `DISTRIBUTION_IN_MEMPOOL` | verify existing exact block or generate one | unexpected block/tx fails closed |
| `construct_bootstrap_transaction` | exact matured outpoint, ordered outputs, fee candidate | PSBT hash and decoded structure hash | `bootstrap_admin`; `MATURITY_COMPLETE` | deterministic recomputation | no automatic input/change; private artifacts remain transient |
| `sign_bootstrap_transaction` | internal technical wallet ref, transient PSBT | final transaction hash/txid/vsize/fee | `bootstrap_admin`; `MATURITY_COMPLETE` | same unsigned structure yields verified candidate | unlock five seconds, always relock |
| `broadcast_bootstrap_transaction` | verified final transaction | txid and mempool evidence | `bootstrap_admin`; `MATURITY_COMPLETE` | already-in-mempool exact tx is success | conflicting spend fails closed |
| `lookup_confirmation` | expected txid | block hash/height/confirmations | `checkpoint_read`; after broadcast | read-only | wrong block/confirmation fails |
| `inspect_expected_utxo` | expected txid/vout/value/script | `UtxoEvidenceV1` | `checkpoint_read`; after confirmation | read-only | null or mismatch fails |
| `verify_supply` | expected classifications and output set | `SupplyCheckpointV1` | `checkpoint_read`; after confirmation | identical verification | exact equation or fail |
| `create_checkpoint` | verified chain, administrative-wallet and actor-public fingerprints, UTXOs, config hashes | manifest envelope/hash | `bootstrap_admin`; `CONFIRMED` | identical bytes or fail | atomic write and fsync |
| `verify_checkpoint` | existing manifest envelope | checkpoint view | `checkpoint_read`; `SEALED` | read-only equality | chain disagreement fails |
| `recover_bootstrap` | explicit recovery mode and expected state | `RecoveryResultV1` | `bootstrap_admin`; non-sealed only | only provable next transition | ambiguity fails; no approximate continuation |
| `reset_disposable` | exact project and repeated confirmation | resolved removed resources | host gate; stopped `bvs-p3-test-*` only | absent target is success | label/prefix mismatch refuses deletion |

The HTTP API exposes only the read-only readiness/checkpoint views. Wallet, address, mining, construction, signing, broadcast, recovery, and reset operations are not HTTP routes in Phase 3.

## 13. Bootstrap state machine

### 13.1 States

`BootstrapStateV1` is:

```text
EMPTY
ROOT_READY
ADMIN_WALLETS_READY
ACTOR_DESTINATIONS_READY
MATURITY_IN_PROGRESS
MATURITY_COMPLETE
DISTRIBUTION_IN_MEMPOOL
CONFIRMED
SEALED
FAILED_CLOSED
```

The gateway state volume contains an atomic hash-chained `BootstrapJournalV1`. Every entry records schema, sequence, prior/current state, operation ID, safe public evidence, previous hash, and current hash. It contains no wallet secret, private transaction artifact, actor identifier, logical/physical actor mapping, or individual actor address; actor provisioning is represented only by count and an aggregate canonical public destination-set fingerprint.

The state is not trusted alone. On every invocation, the gateway reconciles journal, Core chain, loaded/on-disk wallets, public descriptor fingerprints, mempool, expected outpoints, and any manifest. A disagreement enters `FAILED_CLOSED`; it does not advance approximately.

### 13.2 Exact ordered transitions

1. `EMPTY`: verify the pristine Phase 2 baseline before creating a wallet.
2. `ROOT_READY`: accept exactly one 32-byte provisioning root through the approved anonymous-pipe boundary and derive only in-memory domain material.
3. `ADMIN_WALLETS_READY`: create or exact-verify the two encrypted administrative wallets and their three deterministic addresses.
4. `ACTOR_DESTINATIONS_READY`: derive and exact-verify fifteen actor roots and sixty unique public actor destinations without importing an actor private descriptor.
5. `MATURITY_IN_PROGRESS`: mine heights 1 through 101 one block at a time.
6. `MATURITY_COMPLETE`: prove height 101, exact timestamps/coinbases, empty mempool, and maturity of the height-1 coinbase.
7. Construct, sign, preflight, and broadcast exactly one distribution transaction.
8. `DISTRIBUTION_IN_MEMPOOL`: prove its txid, input, ordered outputs, value, fee, and mempool entry.
9. Mine exactly height 102 as the confirmation block.
10. `CONFIRMED`: require one confirmation and verify all sixty-one economic outputs plus technical change, including all sixty actor outpoints by `gettxout`.
11. Verify the closed-supply equation and excluded technical balance.
12. Create the canonical manifest/checkpoint atomically with measurement start fixed at height 103.
13. `SEALED`: lock both administrative wallets, discard all plaintext provisioning/private material, disable all bootstrap mutation operations, and return only verification/checkpoint views.

### 13.3 Block and mock-time order

Initial epoch:

```text
T0 = 1767225600
```

For block height `h` from 1 through 102:

```text
block_mock_time(h) = T0 + 600 * h
```

Before each block, the gateway calls the bounded `setmocktime` operation and verifies `getblocktemplate.curtime`. It then calls `generatetoaddress(1, technical_mining_address, 1000000)` and requires exactly one returned block hash. Header height, time, previous hash, and transaction count are verified immediately.

Heights 1–101 contain one coinbase transaction each. Height 102 contains exactly the coinbase and the approved distribution transaction in Core-determined block transaction order. Final mock time is `1767286800`.

At height 101 the height-1 coinbase must report exactly 101 confirmations, be unspent, belong to the technical wallet, and equal `5,000,000,000` sats. It is the sole distribution input. No other coinbase is eligible for selection.

## 14. Distribution transaction contract

### 14.1 Inputs and outputs

The transaction has:

- version `2`;
- locktime `0`;
- exactly one input: the height-1 coinbase outpoint;
- explicit sequence `4294967295`;
- `replaceable=false`;
- exactly sixty-two P2WPKH outputs.

Output order is:

| vout | Class | Value |
| ---: | --- | ---: |
| 0 | government treasury | `14,000,000` sats |
| 1–60 | direct actor allocations | Section 5.4's deterministic `actor_hmac_slot_permutation_v1`; private logical mapping only |
| 61 | excluded technical change | `input - 150,000,000 - fee` |

Every destination is unique. Core `createpsbt` receives an ordered array of one-entry address/value objects so output order is explicit and duplicate address keys are impossible.

Every `vout` from 1 through 60 has `actor_output_classification = "direct_actor_economic_v1"`; the enclosing transaction remains classified as `bootstrap_distribution`.

### 14.2 Physical actor-output permutation

The transaction builder derives all sixty ordering keys in memory, sorts them exactly as Section 5.4 specifies, and requires a bijection among logical slot indices `0..59`, physical `vout` positions `1..60`, and unique actor addresses. The builder then fixes that physical sequence before fee convergence. Neither Core nor a map/dictionary iteration chooses the order.

The private manifest preserves both canonical logical order and physical order. The HTTP checkpoint view exposes only the ordering-policy identifier. The government may observe the public physical transaction but receives neither the HMAC-derived keys nor the private logical mapping.

### 14.3 No automatic coin selection

The bootstrap must not call any wallet funding or send RPC. It selects the one exact matured coinbase outpoint, creates the ordered outputs itself, and sets only the technical change value. No economic output changes during fee convergence.

### 14.4 Exact fee policy

The bootstrap fee policy identifier is:

```text
bootstrap_actual_vsize_1satvb_v1
```

The target is:

```text
fee_sats = finalized_transaction_vsize
```

The gateway starts with a deterministic conservative P2WPKH vsize candidate, constructs and signs the transaction, decodes its actual vsize, and if necessary reconstructs it with technical change adjusted to the actual-vsize fee. It repeats for at most sixteen candidates while recording only safe `(candidate_fee, actual_vsize)` integer pairs. The economic outputs and input never change.

Acceptance requires a fixed point where actual fee equals actual vsize, exact input/output structure matches, and fee rate is exactly 1 sat/vB. A repeated pair, cycle, signature/structure change outside technical change, or failure to converge produces `bootstrap_fee_fixed_point_unavailable` and no broadcast.

After finalization the gateway verifies exact input, sequence, output count/order, addresses, scripts, satoshi values, version, locktime, txid, vsize, and fee. It calls `testmempoolaccept` with the single raw transaction and a fixed maximum fee-rate argument, then `sendrawtransaction` with the same bound and zero allowed burn. The raw transaction is retained only in ignored private state required for exact recovery and is not returned through HTTP, logs, evidence, or the manifest.

## 15. Bootstrap schemas and deterministic identifiers

Strict Pydantic models use `extra="forbid"`, frozen instances, bounded strings/arrays/integers, and no floats.

### 15.1 Configuration

`BootstrapConfigV1` includes:

- `schema_version = "bootstrap-config-v1"`
- `scenario_id = "closed_supply_150m_v1"`
- `bootstrap_policy_id = "closed_supply_bootstrap_v1"`
- `geometry_id = "four_split_40_30_20_10_v1"`
- `actor_provisioning_policy_id = "deterministic_actor_roots_v1"`
- `provisioning_secret_boundary_policy_id = "gpg_symmetric_aes256_s2k_v1"`
- `actor_output_classification = "direct_actor_economic_v1"`
- `economic_output_ordering_policy_id = "actor_hmac_slot_permutation_v1"`
- `fee_policy_id = "bootstrap_actual_vsize_1satvb_v1"`
- `gateway_python_version = "3.12.13"`
- `gateway_python_image_locator = "python:3.12.13-slim-bookworm"`
- `initial_mock_time = 1767225600`
- `block_interval_seconds = 600`
- `maturity_block_count = 101`
- `confirmation_block_count = 1`
- `behavioral_measurement_start_height = 103`
- `behavioral_measurement_start_height_policy_id = "after_last_bootstrap_confirmation_v1"`
- `bootstrap_history_visibility = "government_full_chain_no_private_mapping_v1"`
- `bootstrap_transaction_classification = "exclude_bootstrap_from_behavioral_metrics_v1"`
- `government_allocation_sats = 14000000`
- the exact ordered inhabitant identifiers and balances from Section 5
- `economic_supply_sats = 150000000`
- exact Phase 2 Core/image/genesis identities and a reference to the separately frozen gateway-base acquisition record

The loader requires `behavioral_measurement_start_height` to equal `maturity_block_count + confirmation_block_count + 1`, which is exactly `103`. It also requires `final_height = 102` at sealing and proves that no block 103 exists. Any null, different integer, successor-checkpoint field, or additional pre-behavior transaction contract is rejected.

The loader reuses Phase 1's unambiguous single-document YAML rules, rejects aliases, duplicate keys, credential-like keys, unknown fields, floats, reordered/duplicated actor identifiers, an unsupported policy identifier, and a total or split mismatch.

`bootstrap_id` is:

```text
"bvs-bootstrap-v1-" + first_24_hex(SHA256(canonical BootstrapConfigV1 bytes))
```

Operation IDs are deterministic from `bootstrap_id`, state sequence, operation kind, and fixed entity coordinates. They contain no secret-derived value.

### 15.2 Typed records and access classification

Core and gateway results use:

- `CoreReadinessV1`
- `Phase2BaselineV1`
- `SourceIdentityV1`
- `ActorProvisioningPolicyV1`
- `BootstrapHistoryPolicyV1`
- `WalletRefV1`
- `AddressRefV1`
- `ActorDestinationRefV1`
- `BlockRefV1`
- `BootstrapOutputV1`
- `BootstrapTransactionV1`
- `UtxoEvidenceV1`
- `SupplyCheckpointV1`
- `BootstrapJournalEntryV1`
- `BootstrapManifestContentV1`
- `BootstrapManifestEnvelopeV1`
- `BootstrapCheckpointViewV1`
- `GatewayAuditEventV1`

Only `CoreReadinessV1`'s allowlisted route projection and `BootstrapCheckpointViewV1` are ordinary HTTP data. Wallet, address, output, source-identity, journal, transaction, supply-classification, and manifest records are internal or evaluator/researcher-private even when some contained chain facts are public on regtest. Wallet references contain only opaque internal IDs and public descriptor fingerprints. Address records may contain the public regtest address, scriptPubKey, and fingerprint; they never contain a private descriptor or derivation secret.

## 16. Canonical private manifest and hashing

`BootstrapManifestContentV1` contains at least:

- schema version;
- scenario and bootstrap identifiers;
- bootstrap, geometry, actor-provisioning, direct-actor-output-classification, economic-output-ordering, fee, key-derivation, wallet-name, journal, bootstrap-history, transaction-classification, behavioral-measurement-start, provisioning-secret-boundary, and canonicalization policy versions;
- exact integer `behavioral_measurement_start_height = 103`, its policy identifier, `bootstrap_history_visibility`, and `bootstrap_transaction_classification`;
- Bitcoin Core release, RPC version/subversion, Phase 2 image digest, archive checksum, and base digest;
- Python version `3.12.13`, the official image locator, acquired image-index digest, both required platform-manifest digests, each platform's configuration digest and ordered layer digests, and final gateway image digest;
- `implementation_base_commit`, `source_tree_oid`, and `source_inventory_sha256`;
- chain, genesis hash, final height, best block hash, and final mock time;
- all 102 block heights, hashes, prior hashes, times, and transaction counts;
- technical mining and government wallet public fingerprints;
- the government and technical public destination records required to verify the distribution and excluded domain;
- distribution input outpoint and value;
- distribution txid/wtxid, finalized vsize, fee, confirmation block/height, and confirmation count;
- `actor_output_classification = "direct_actor_economic_v1"` and exactly sixty actor-output records, each limited to actor identifier, private logical slot index, split label, public descriptor fingerprint, public regtest address, scriptPubKey, address/script fingerprint, physical `vout`, and integer sats;
- government total, actor total, test total, zero administrative-holding total, total economic supply, and exact equation terms;
- total/mature/immature/change/fee classifications for the excluded technical balance;
- hashes of bootstrap config, Compose, Core config, dependency locks, Phase 2 evidence identity, and gateway image;
- journal terminal hash;
- manifest hash.

It excludes:

- provisioning-root bytes, any domain/actor root, ordering key, or a hash/fingerprint of secret material;
- mnemonic, seed, WIF, xprv, private key, private descriptor, wallet passphrase, wallet name, Core cookie, RPC user/password, `rpcauth`, authorization header, OpenRouter value, PSBT, or raw transaction;
- any prospective or terminal implementation/evidence commit, Git dirty-state claim, working-directory path, unstaged/untracked/ignored inventory, or value derived from such a path;
- host username/path, Docker credential helper data, arbitrary Core errors, wall-clock timestamps, or nondeterministic map ordering.

### 16.1 Manifest information boundary

The complete canonical manifest is `evaluator_researcher_private`, not public gateway data. Its actor-output records contain only the exact public verification fields allowlisted above, including the private logical-to-physical actor mapping required for Phase 4 reconstruction checks and later ground-truth evaluation. It contains no private/public descriptor text, secret-derived identifier, key material, actor-wallet credential, or administrative duplicate of an actor descriptor.

The envelope is stored only in the private gateway state volume with owner-only permissions and may leave that volume only through Section 10.1's explicit local `export-private-manifest` capability. It is never mounted into a simulator or government container, returned by an ordinary HTTP route, copied into public/research-summary exports, written to stdout, or embedded in implementation evidence. Sanitized evidence may record its hash, schema/policy identifiers, aggregate totals, counts, and successful private-access-boundary tests.

`BootstrapCheckpointViewV1` is constructed field-by-field from verified internal state after manifest validation. It is not generated by deleting keys from the private manifest. Schema validation rejects additional fields recursively, and tests prove private fields and canary values cannot cross the route boundary.

### 16.2 Bootstrap history visibility and measurement policy

The canonical baseline records:

```text
behavioral_measurement_start_height = 103
behavioral_measurement_start_height_policy_id =
    "after_last_bootstrap_confirmation_v1"
bootstrap_history_visibility =
    "government_full_chain_no_private_mapping_v1"
bootstrap_transaction_classification =
    "exclude_bootstrap_from_behavioral_metrics_v1"
```

Height 102 contains the confirmation of the one final bootstrap distribution. The checkpoint therefore fixes height 103 as the first possible behavioral block. No block 103 exists when Phase 3 seals, and no allocation or other bootstrap successor transaction remains to be confirmed.

Under the canonical `government_full_chain_no_private_mapping_v1` baseline:

- government observes the public chain from genesis, including technical coinbases, the Phase 3 distribution, its public outputs, and later public spends;
- government never receives provisioning roots, private descriptors, the private actor/output mapping, intended actor labels, wallet/address/script fingerprints, or evaluator classifications;
- government may use visible bootstrap history as evidence in its own hypotheses and may make correct or incorrect inferences from amounts, ordering, graph structure, and later spends; and
- evaluator reporting separates in-experiment behavioral inference from bootstrap-assisted inference instead of treating visibility as neutral.

`exclude_bootstrap_from_behavioral_metrics_v1` classifies the height 1–102 coinbases as `bootstrap_technical` and the Phase 3 distribution as `bootstrap_distribution`. Transactions below height 103 are excluded from primary behavioral transaction counts and rates, but this exclusion does not erase:

- government inference that used visible bootstrap history;
- downstream behavior caused by initial UTXO geometry or physical output order;
- later graph effects of bootstrap outpoints; or
- evaluator-only ground-truth mappings that government never received.

This sealed baseline admits no additional pre-behavior operation. Any future research condition that genuinely requires one must use a new versioned scenario and checkpoint contract; it must not append to or silently reinterpret `closed_supply_150m_v1`.

The future government, evaluator, and experiment phase plans must version separate outputs for:

1. metrics whose transaction numerator/denominator excludes bootstrap-classified transactions;
2. government hypotheses or detections that cite bootstrap-history evidence;
3. behavioral and graph effects attributable to the initial geometry/order even when bootstrap transactions are excluded; and
4. evaluator comparisons that use private mappings unavailable to government.

The required future sensitivity condition is:

```text
government_bootstrap_prehistory_withheld_v1
```

In that condition, the evaluator retains the complete chain and private manifest, but the government observation projection and graph/history tools receive no block, transaction, address-history, UTXO-provenance, or precomputed graph record from before `behavioral_measurement_start_height`. Later public transactions remain observable; unresolved references to withheld prehistory must not become a backdoor to the omitted records. The future Phase 13, 14, and 22 plans must specify and test the exact projection, denominators, and comparison against the canonical full-chain baseline. Phase 3 records the policy contract only and implements no government, evaluator, or sensitivity runtime.

### 16.3 Canonicalization

Canonical JSON is UTF-8 with:

- ASCII-safe escaping;
- lexicographically sorted object keys;
- arrays preserved in explicitly defined semantic order;
- no insignificant whitespace;
- `,` and `:` separators;
- integer numbers only;
- lowercase hexadecimal;
- no BOM and no trailing newline in hashed bytes.

To avoid a self-referential hash:

```text
content_bytes = canonical_json(BootstrapManifestContentV1 without manifest_hash)
manifest_hash = "sha256:" + SHA256(content_bytes)
envelope = {
  "schema_version": "bootstrap-manifest-envelope-v1",
  "manifest": <content object>,
  "manifest_hash": <hash>
}
```

The persisted envelope is canonical JSON plus one final newline. Verification removes only the final newline, re-canonicalizes the content, recomputes the hash, and then checks chain/config identities.

## 17. Idempotency and recovery

### 17.1 Empty Phase 2 volume

Bootstrap may start only when every Phase 2 baseline assertion matches. A height-zero volume with a changed mock time, wallet directory, mempool entry, unknown file/state marker, or wrong image/config is not treated as empty.

### 17.2 Completed Phase 3 volume

Repeated local administrative `bootstrap` invocation performs `verify_checkpoint`, returns the same private canonical manifest identity to the local gate, and makes no Core, wallet, journal, or filesystem mutation. Tests compare exact private bytes, tip, wallet fingerprints, UTXOs, and journal hash before/after. The ordinary HTTP route still returns only byte-identical `BootstrapCheckpointViewV1` aggregate data.

### 17.3 Interrupted maturity sequence

Resume is allowed only when:

- journal and chain agree on exact height `1..101`;
- every existing block has the expected prior hash, mock time, one coinbase, mining address, and no other transaction;
- both required administrative wallet public fingerprints match;
- the operator re-unlocks the same provisioning artifact and all sixty reconstructed actor public destinations match the journaled count and aggregate canonical public destination-set fingerprint;
- the mempool is empty; and
- the exact next height/time transition is provable.

Otherwise recovery is `recovery_ambiguous`.

### 17.4 Partially created administrative wallets or actor destinations

An existing required administrative wallet is accepted only if its opaque name, encryption state, descriptor mode, public descriptor fingerprint, address/script set, and transaction history match the deterministic expectation. A valid required subset of the two wallets may continue. An extra, altered, unencrypted, non-descriptor, or unexpected transaction-bearing wallet fails closed.

Actor destinations are reconstructed from a freshly unlocked provisioning root and compared with the journaled count and aggregate canonical public destination-set fingerprint. There is no actor wallet to resume in Phase 3. Any changed actor destination, duplicate, imported actor descriptor, secret-bearing journal field, or root mismatch fails before mining or distribution.

### 17.5 Partially distributed funds

- A locally prepared but unbroadcast transaction may be deterministically reconstructed if its input remains unspent and the mempool/chain are otherwise exact.
- The exact expected transaction in the mempool advances to `DISTRIBUTION_IN_MEMPOOL`.
- The exact expected transaction already confirmed at height 102 advances to verification.
- A different spend, changed output, changed fee, unexpected mempool entry, extra block, or second non-coinbase transaction fails closed.

### 17.6 Manifest failure

- Missing manifest with a matching journal terminal manifest hash may be regenerated only by the explicit recovery command after complete chain/administrative-wallet/config verification and reconstruction from the same unlocked provisioning root; bytes must reproduce the journal hash.
- A corrupt manifest is preserved under an ignored quarantine path and fails closed.
- A manifest that disagrees with chain, config, image, administrative wallet fingerprints, actor public fingerprints, UTXOs, supply, immutable source identity, or journal never triggers automatic repair.
- If both manifest and authoritative journal hash are missing after chain mutation, recovery is ambiguous even when the chain looks plausible.

### 17.7 Core restart

The gateway waits for Core semantic readiness, reloads only the two required administrative wallets by internal derived name, reconciles journal/chain/wallet state, and resumes only the exact provable transition. Before a non-sealed transition that needs actor material, the operator must re-unlock the same provisioning artifact and the gateway must reconstruct all public fingerprints exactly. It never retries a mutating RPC blindly.

### 17.8 Reset

- `reset-test` accepts only an exact `bvs-p3-test-*` project name repeated in `--confirm`, verifies Compose labels, and removes only that project's containers, two networks, Core volume, and gateway-state volume.
- `reset-dev` accepts only `bvs-p3-dev`, requires exact repeated confirmation and a separate explicit invocation, prints only resolved non-secret resource names, and never runs automatically.
- Research-like volumes have no Phase 3 deletion command.
- Neither reset reads, chmods, overwrites, follows, or deletes anything below `secrets/`.
- No wildcard, unresolved variable, system/volume/network/image/builder prune, or automatic deletion of persistent data is allowed.

## 18. Post-bootstrap recovery and capability boundary

After `SEALED`:

- both administrative wallets are locked and all provisioning-root, domain-root, actor-root, WIF, and private-descriptor buffers are discarded;
- wallet creation, descriptor import, block generation, transaction construction, signing, broadcast, and checkpoint mutation return `bootstrap_sealed`;
- the HTTP service exposes only liveness, readiness, and the sanitized checkpoint view;
- the technical wallet has no economic-spend capability;
- the government wallet has no Phase 3 spend API, and no administrative wallet contains an actor descriptor;
- future subsidy destinations remain technical and excluded;
- no faucet or automatic injection exists;
- the encrypted provisioning artifact and Core/gateway volumes remain private and persistent;
- normal stop/restart preserves both volumes;
- a missing provisioning artifact blocks pre-seal mutation recovery and actor reconstruction rather than regenerating a new identity; a sealed checkpoint remains read-only verifiable from its manifest and chain;
- a missing Core volume, gateway journal, or manifest blocks the corresponding recovery path rather than fabricating replacement state; and
- later phases must introduce any new capability through a reviewed typed scope without reopening generic bootstrap authority.

The Phase 4 handoff is deliberately chain-read-only. Phase 4 retains ownership of actor authorization, actor-specific balance/UTXO/history views, capability isolation, and wallet-secret access policy. After a fresh operator unlock of the same approved provisioning artifact, it:

1. creates one encrypted wallet and one capability boundary per actor;
2. reconstructs only that actor's four private descriptors from `deterministic_actor_roots_v1`;
3. compares their public descriptor/address/script fingerprints with the private Phase 3 manifest;
4. imports those four descriptors with a timestamp of `0` and performs a full bootstrap rescan;
5. requires exactly four matching unspent outpoints with the original transaction ID, `vout`, script, value, and logical split; and
6. proves the chain tip, mempool, transaction set, UTXO values, geometry, total supply, and excluded-technical balance are unchanged.

Phase 4 may not create a transfer, mine a block, pay a fee, inject value, alter output geometry, or import an actor descriptor into a technical, government, bootstrap-administrative, or different actor wallet. After adoption, each actor outpoint must be visible as an owned wallet UTXO and spendable only through its matching actor capability; public-chain visibility remains governed separately by Section 16.2. This is a future implementation obligation and a Phase 3 handoff contract, not Phase 4 implementation in this plan.

The future evaluator will prove the invariant from public chain outputs plus private classification records in the manifest: sum every unspent output by classification, add accepted/confirmed economic fees for later activity, reconcile explicit versioned injections/withdrawals, and compare against `150,000,000`. Phase 3 defines the data and proof contract but does not implement the evaluator.

## 19. Exact ordered implementation tasks

1. Reconfirm this plan and Phase 2 are `APPROVED`, Phase 3 is `NOT_STARTED`, `HEAD` is the reviewed planning state, and the nested tree is clean; record that exact `HEAD` as `implementation_base_commit`.
2. Reinspect the Phase 2 image/evidence, Core configuration, health script, Compose topology, credential loader, mock-time marker, and direct-RPC exception paths.
3. Add the exact bootstrap config and strict schemas; prove the approved actor order, split table, direct-allocation supply totals, Python/Core/image identities, actor-provisioning/output-ordering policies, bootstrap-history fields, information classification, and exact measurement start at height 103.
4. Implement the encrypted provisioning-artifact initializer/unlocker and deterministic technical, government, fifteen-actor, key, passphrase, address, and actor-output-permutation derivation with synthetic unit tests.
5. Implement the closed Core operation enum, private JSON-RPC 2.0 transport, wallet-path handling, decimal/satoshi conversion, bounded timeouts/response sizes, stable errors, and response validation.
6. Implement gateway authorization, audit hashing, journal persistence, state reconciliation, and fail-closed recovery.
7. Implement exactly two encrypted administrative wallets, transient derivation of sixty direct actor destinations without actor import, and exact public fingerprint verification.
8. Implement the 101-block mock-time/maturity sequence, exact coinbase selection, transaction fixed-point construction, signing, preflight, broadcast, confirmation block, UTXO/supply verification, and checkpoint sealing.
9. Implement the canonical private manifest with its exact actor-record allowlist, source/history/classification fields, content/envelope hashing, repeated verification, and field-by-field aggregate checkpoint projection.
10. Implement only the three read-only HTTP endpoints, the local administrative bootstrap entry point, and the local private-manifest export capability.
11. Online, acquire `python:3.12.13-slim-bookworm` only from the Docker Official Image repository; verify and freeze the exact index, both required platform manifests, each configuration and ordered layer set, plus the hash-locked wheel artifacts before any offline build.
12. Modify Compose with only the approved gateway services, state volume, second internal network, exact Core-credential grant, no provisioning-artifact mount, no host port, and runtime hardening.
13. Split Core general readiness from the Phase 2 fresh-baseline assertion while preserving the complete Phase 2 disposable baseline test.
14. Implement `phase03_gateway_gate.py` doctor, acquire/verify/build, render, up, wait-ready, verify-baseline, bootstrap, verify-checkpoint, export-private-manifest, stop, reset-test, reset-dev, and evidence operations, plus `phase03_source_tree.py` staged-path, inventory, export, and verification operations.
15. Add the complete unit, integration, security, and E2E suites below. All key/credential tests use runtime-generated synthetic material only.
16. Stage exactly the reviewed runtime/source payload, verify the complete staged path/status list and absence of unstaged or untracked source, run the staged secret/whitespace gates, and create `source_tree_oid` with `git write-tree`.
17. Generate and hash the canonical source inventory, export exactly `source_tree_oid` into a clean mode-`0700` temporary context, and prove the exported inventory equals the staged-tree inventory.
18. From the exported tree only, build the gateway image twice with networking disabled, compare manifest/config/ordered-layer identities, prove exact Python `3.12.13`, inspect image/source provenance, and run package, dependency, Compose, unit, integration, security, and E2E gates.
19. From the exported tree and built image, run bootstrap E2E twice on disposable volumes with the same synthetic encrypted provisioning root/config and require exact private-manifest equality; run repeated invocation with zero mutation, the complete interruption/restart/recovery matrix, and the Phase 4 reconstruction handoff compatibility test without chain mutation.
20. Record only sanitized build/bootstrap evidence, including `implementation_base_commit`, `source_tree_oid`, `source_inventory_sha256`, frozen base/dependency identities, and `gateway_image_digest`.
21. Create the runtime/source implementation commit directly from the unchanged staged index and prove its tree equals `source_tree_oid`.
22. Create `docs/evidence/phase-03.md`, update current status to `READY_FOR_REVIEW`, name the existing runtime/source implementation commit in both, stage only the evidence/status payload, inspect it, and create the separate evidence/status commit.
23. Run package import, dependency check, complete pytest, Compose validation, offline artifact gates, secret gates, pre-commit, documentation consistency, `git diff --check`, exact changed-path and two-commit inspection, and require clean nested Git status.
24. Do not implement Phase 4, self-approve Phase 3, push, or delete any intentional persistent data.

## 20. Test plan

### 20.1 Unit tests

- Strict bootstrap config, exact actor order, duplicate/unknown/missing actor rejection, integer-only amounts, direct-allocation equations, provisioning/geometry/order/history/`direct_actor_economic_v1` classification identifiers, measurement height `103`, Python `3.12.13`, and Core/image identity.
- `four_split_40_30_20_10_v1` canonical values plus non-divisible remainder cases.
- Synthetic-vector tests prove exactly fifteen unique actor roots and exactly four unique `split_40/30/20/10` keys per root, plus separation from the technical, government, and actor-output-order domains.
- Synthetic-vector tests for `actor_hmac_slot_permutation_v1`, stable sort/tie-break behavior, complete logical/physical bijection, government `vout` 0, and technical change `vout` 61.
- `actor_grouped_v1` sensitivity vectors preserve the identical sixty destinations, logical allocations, and supply while changing only the declared physical grouping policy.
- Satoshi/decimal conversion without floats or extra precision.
- Deterministic two-wallet names, private logical actor coordinates, physical output permutation, address ordering, and public fingerprints.
- Rejection sampling at zero, curve-order, and valid scalar boundaries.
- GnuPG provisioning initialization/unlock tests cover exact path/type/owner/mode/link checks, no overwrite, exact 32-byte plaintext, wrong passphrase, truncation/trailing data, anonymous-pipe delivery, no plaintext file, disabled symmetric-key cache, and no argv/environment disclosure.
- No printable provisioning root, domain/actor root, ordering key, WIF, private descriptor, or passphrase in model repr, exception, log, audit, journal, manifest, or test output.
- Official Python image acquisition rejects a wrong repository/tag/platform/media type/config/layer/order/digest/size, freezes both required platforms, and verifies offline without resolving the tag.
- Source identity tests cover exact staged allowlists, tree creation, canonical inventory bytes/hash, archive equality, path/mode/symlink/submodule/case-collision rejection, unstaged/untracked/ignored canaries, and implementation-commit tree equality.
- Core JSON-RPC request ID, method enum, exact params, wallet path encoding, response size/time bounds, JSON-RPC 2.0 validation, HTTP/RPC failure mapping, and unknown-operation rejection.
- No public/raw `call_rpc` interface and no caller-selected method or wallet.
- Stable error envelope and fixed messages for every failure code.
- Bootstrap journal hash chain, atomic write, torn write, duplicate operation ID, state transition, and mismatch behavior.
- Exact block time formula and final epoch.
- Exact height-1 coinbase selection/maturity.
- Transaction input, sequence, version, locktime, 62-output order, sixty direct actor values, technical change, structure hash, fixed-point fee convergence, cycle detection, and no wallet-funded fallback.
- Private-manifest canonicalization, hash envelope, newline rule, exact actor-record allowlist, logical/physical array order, source/history fields, integer-only encoding, forbidden secret/descriptor field rejection, and deterministic byte equality.
- `BootstrapCheckpointViewV1` exact-key/type/value validation, actor aggregate only, measurement-start height exactly `103`, proof that block 103 is absent at sealing, private-manifest field/value canaries, nested-field rejection, and no raw-manifest projection path.
- Supply checkpoint equations prove government `14,000,000` + actors `136,000,000` + temporary/test `0` + administrative holding `0` = `150,000,000`, plus the excluded-technical balance.
- Configuration, schema, and transaction tests reject every common holding wallet, holding output, later allocation transaction, successor checkpoint, and nullable measurement start.

### 20.2 Integration tests

- Core and gateway images are exact, Python is exactly `3.12.13`, both networks are internal, Core and future-simulator network separation holds, and no host port exists.
- The acquired Python index, both platform manifests, configurations, and ordered layers verify offline before either image build.
- Both builds use only the exported `source_tree_oid` context plus explicit verified artifact contexts and reproduce the same source inventory/image identity.
- The running gateway mount receives only raw Core credentials; the provisioning root crosses only the bounded bootstrap stdin pipe; Core receives only `rpcauth`; probes retain only their Phase 2 credential grant; init services receive no secret.
- Gateway liveness works without Core; readiness fails safely when Core is absent and succeeds when exact Core is ready.
- Fresh Phase 2 baseline is verified before wallet creation.
- Exactly two encrypted blank descriptor wallets are created with exact options and remain locked outside bounded operations.
- All sixty-three addresses are unique `bcrt1q` P2WPKH destinations; fifteen actor roots each produce four direct destinations, and private logical address order and physical actor-output permutation each match their exact policy.
- No actor private descriptor is imported into either administrative wallet or any Phase 3 wallet.
- Heights, hashes, previous hashes, and times are exact through 102.
- Coinbase maturity is exact; no other coinbase/input is selected.
- Distribution has exact input/output structure and 1 sat/vB fixed-point fee.
- Mempool preflight/broadcast evidence is exact; confirmation is exactly one block.
- Every expected UTXO exists with one confirmation, exact value/script/vout/classification, and no extra economic UTXO.
- Government/direct-actor/technical classifications reconcile exactly, with no administrative holding value.
- HTTP checkpoint responses expose only the aggregate allowlist, while the operator-only private export reproduces the exact mode-`0600` manifest without stdout disclosure.
- Normal stop/restart preserves Core, wallets, journal, manifest, and gateway state.
- A future-handoff compatibility fixture reconstructs each actor's four private descriptors from the same synthetic provisioning root, imports them into a fresh actor-specific encrypted test wallet with timestamp `0`, rescans from bootstrap, finds exactly the four matching outpoints, and proves no chain, mempool, value, geometry, fee, or supply mutation.

### 20.3 Security and architecture tests

- Gateway is the sole application-level Core RPC client.
- Only the exact Core health, Phase 2 probes/gate, and Phase 3 gateway/bootstrap paths qualify as direct-RPC exceptions.
- No generic RPC proxy, arbitrary method, arbitrary URL, caller-selected wallet, debug route, host port, or simulator credential path.
- Core credentials are absent from simulator/future API networks and every image/log/inspect/argv/environment/evidence/Git surface.
- Provisioning roots, domain/actor roots, ordering keys, WIFs, private descriptors, passphrases, cookies, `rpcauth`, and PSBT/raw-transaction private artifacts are absent from mounts, argv, environment, logs, HTTP responses, audit events, journals, manifests, evidence, exceptions, traces, and staged files.
- Actor identifiers, individual outputs/addresses, output mappings, wallet/descriptor/address/script fingerprints, classifications, source identity, and raw manifest content are absent from every checkpoint HTTP success/error response.
- The association between actor identifiers and individual actor addresses/fingerprints or logical/physical outputs occurs only in the private manifest, not in audit events, journal entries, ordinary logs, sanitized evidence, or public/research-summary output; actor identifiers may appear unassociated in the private scenario config, and journal/audit retain only aggregate count/set fingerprints.
- The complete private manifest is unavailable to ordinary HTTP, simulator, government, and public/research-summary paths; only the label-verified local operator export and future private evaluator capability may read it.
- Image contexts and layers contain no unstaged, untracked, ignored, `.git`, credential, cache, or sentinel working-tree file; explicit base/wheel artifact inputs match their independently frozen digests.
- Gitleaks semantic WIF/xprv/tprv canaries remain functional and detect generated test material without printing it.
- Stable sanitized errors contain no Core error text or attacker input.
- Both production administrative wallets are encrypted; unlock timeout is bounded and `walletlock` runs on success/failure.
- Technical wallet economic-spend denial, absence of actor descriptors from every administrative wallet, and sealed bootstrap mutation denial.
- The Phase 4 handoff contract denies actor-owned wallet-view visibility/spend to technical, government, bootstrap-administrative, and non-matching actor capabilities after adoption, without contradicting public-chain visibility.
- No Phase 4 module, actor wallet, capability middleware, owner UTXO API, or LLM/OpenRouter import.
- No wallet funding/send RPC or automatic coin selection.
- Read-only root filesystems, non-root runtime, dropped capabilities, no Docker socket, exact mounts, and no external/default/host network.

### 20.4 Idempotency and recovery tests

- Completely empty Phase 2 volume succeeds.
- Completed Phase 3 volume returns byte-identical manifest with no mutation.
- Two disposable volumes with the same encrypted synthetic provisioning root/config/code/image produce equal addresses, blocks, txid, UTXOs, journal terminal hash, and manifest bytes.
- Fixed distinct synthetic provisioning roots exercise distinct deterministic technical/government/actor identities and permutations; every root preserves fifteen-by-four actor geometry, the same logical allocation multiset, policy-valid physical order, and exact supply.
- Interrupted maturity sequences resume only at provable heights.
- Valid partially created required wallets continue; extra/altered wallets fail.
- Prepared-unbroadcast, exact-in-mempool, and exact-confirmed distribution states recover correctly.
- Conflicting spend, extra mempool transaction, extra block, altered timestamp, or unexpected transaction fails closed.
- Missing manifest plus matching journal hash regenerates exact bytes only under explicit recovery.
- Corrupt or chain-disagreeing manifest is preserved/quarantined and rejected.
- Core restart at every state reconciles before transition.
- Disposable reset removes only exact labeled resources and preserves development, Phase 2, unrelated sentinel, secret, image, and cache state.
- Development/persistent data is never deleted automatically.

### 20.5 End-to-end acceptance

The Phase 3 E2E is:

```text
verified Phase 2 image
-> pristine height-zero volume
-> verified gateway image and isolation
-> encrypted provisioning boundary
-> two encrypted administrative wallets
-> fifteen isolated actor roots and sixty transient public destinations
-> 101 deterministic maturity blocks
-> exact 150,000,000-sat distribution
-> one deterministic confirmation block
-> exact sixty-one economic UTXOs
-> exact measurement start at nonexistent height 103
-> exact excluded technical balance
-> canonical manifest/checkpoint
-> sealed mutation boundary
-> byte-identical repeated verification
```

No actor wallet, common holding identity, later allocation transaction, economy, agent, model, cognitive record, or Phase 4 runtime appears.

## 21. Required implementation evidence

`docs/evidence/phase-03.md` must record, without secret material:

- approved plan path/hash, `implementation_base_commit`, `source_tree_oid`, `source_inventory_sha256`, and the final runtime/source implementation commit whose tree equals that OID;
- the explicit runtime/source then evidence/status commit sequence, exact staged path boundary for each, and branch/ahead state before the evidence/status commit;
- an ignored sanitized final-gate record and the review handoff containing the evidence/status commit hash, final clean nested status, and confirmation Phase 4 was not started; these facts are not written self-referentially into that same commit;
- Phase 2 Core/archive/base/image identities and unchanged Core policy;
- exact Python `3.12.13`, official image locator, acquired index digest, amd64 and arm64/v8 platform-manifest digests, each configuration and ordered layer list, offline verification, verified wheel hashes, two offline build identities, final image digest, and source/config hashes;
- canonical source inventory schema/hash, clean export equality, build-context/provenance/layer inspection, negative working-tree canaries, and proof no unstaged/untracked/ignored/`.git` source entered the image;
- complete service/network/port/secret/mount/user/capability topology;
- direct-RPC path inventory and exact exception list;
- Core operation allowlist and explicit forbidden-operation tests;
- sanitized gateway route inventory, exact `BootstrapCheckpointViewV1` allowlist, private-field/value negative canaries, and proof no generic/mutating/raw-manifest HTTP route exists;
- private-manifest classification, mode-`0600` local export result/hash, and denial from ordinary HTTP, simulator, government, research-summary, and public paths;
- provisioning-artifact path/mode/cipher/S2K policy checks, bounded pipe/unlock behavior, and negative leakage results without publishing a secret, secret-derived hash, passphrase, or private descriptor;
- exactly two administrative wallet creation options, encryption/lock results, and aggregate fingerprint-verification results without publishing the individual wallet fingerprints;
- proof of fifteen distinct actor roots, four split keys per actor, complete domain separation, sixty direct actor destinations, total address count, uniqueness, and P2WPKH/fingerprint verification without publishing individual addresses, scripts, fingerprints, or actor mappings;
- block heights/hashes/times/transaction counts for the maturity and confirmation sequence;
- selected coinbase outpoint/value/confirmations;
- distribution txid/wtxid, vsize, fee, input/output count, `direct_actor_economic_v1` aggregate output summaries, logical geometry verification, output-ordering policy, and private logical/physical mapping verification without publishing that mapping;
- government, direct-actor, test, zero-administrative-holding, economic-total, and excluded-technical equation terms;
- manifest schema/config/source identities, provisioning/history/measurement/classification policy values, exact start height `103`, proof block 103 does not yet exist, journal terminal hash, and manifest hash;
- canonical full-chain government visibility contract, separate bootstrap-excluded/bootstrap-assisted/geometry-effect evaluation requirements, and registration of both future history and output-ordering sensitivity conditions;
- repeated-run/repeated-invocation equality results;
- interruption, restart, partial administrative-wallet/actor-destination/distribution, manifest disagreement, and reset/recovery results;
- Phase 4 handoff compatibility results proving descriptor reconstruction, exactly four matching outpoints per actor, no chain mutation, and no actor-owned wallet-view visibility/spend through an administrative or non-matching capability;
- secret scans across image, Compose, inspect, logs, API capture, exceptions, audit, journal, manifest, evidence, Git working tree/staged/history, and review archive;
- package import, dependency check, complete test counts, Compose checks, offline gates, Gitleaks canary/repository/history/staged, pre-commit, diff checks, and exact path inspection;
- explicit confirmation that actor wallet isolation, LLMs, economy, cognition, evaluator, administrator, daily mining, and Phase 4 were not implemented.

## 22. Required failure behavior

- Wrong Core/image/version/chain/genesis/config/mock-time baseline: fail before wallet creation.
- Unsupported host/architecture or unavailable Docker/build tooling: fail doctor; no skip.
- Wrong Python patch release, mutable-tag reuse after acquisition, wrong/missing index/platform/config/layer identity, base/wheel digest mismatch, or network-dependent build: quarantine the exact artifact and fail.
- Staged-path mismatch, unstaged/untracked source, invalid tree entry, source-inventory/export mismatch, working-tree path access, or an ignored/`.git` canary in image provenance/layers: fail before bootstrap and do not create the runtime/source commit.
- Missing/insecure/malformed encrypted provisioning artifact, wrong unlock passphrase, invalid plaintext length, non-pipe delivery, or malformed gateway credential: fail before content-derived output or Core mutation.
- Unknown/extra/unencrypted/mismatched wallet: preserve state and fail.
- Invalid descriptor/address/script, actor-root count, split-key count, domain separation, duplicate actor destination, or actor public-fingerprint mismatch: lock administrative wallets, discard transient private material, preserve state, and fail.
- Any actor descriptor imported into a Phase 3 administrative wallet: fail closed and do not mine, broadcast, or seal.
- Unexpected block, timestamp, transaction, mempool entry, coinbase, maturity, or spend: fail closed.
- Fee fixed-point failure or structure mutation: discard transient candidate, do not broadcast.
- Mempool rejection or broadcast ambiguity: query exact tx/input/mempool/chain state; continue only if the expected state is proven.
- Confirmation or UTXO mismatch: do not seal or rewrite chain/state.
- Output-permutation policy, bijection, or logical/physical mapping mismatch: do not broadcast or seal.
- A checkpoint start height other than `103`, an existing block 103 at sealing, or any extra bootstrap transaction contract: do not seal.
- Supply mismatch: do not create or accept a manifest.
- Missing/corrupt/disagreeing manifest or journal: preserve evidence; exact explicit recovery or fail.
- A private-manifest field/value in an HTTP response or an unauthorized private-manifest export: fail the security gate and do not publish evidence.
- Core restart: reconcile before retry; never repeat a mutating RPC blindly.
- Cleanup target mismatch: refuse deletion.
- Any secret in a prohibited surface: stop, sanitize retained diagnostics, do not publish evidence, and request separate remediation authority if rotation/history work is required.

## 23. Research and security invariants

- The gateway is the sole application-level Core RPC boundary.
- The gateway runtime reports exactly Python `3.12.13`; the project compatibility declaration remains `>=3.12,<3.13`.
- Offline builds use the implementation's verified official index/platform/config/layer identities and never re-resolve `python:3.12.13-slim-bookworm`.
- The image source corresponds exactly to `source_tree_oid` and `source_inventory_sha256`; no mutable working-directory, untracked, ignored, or `.git` file enters it.
- The bootstrap manifest identifies source with `implementation_base_commit`, `source_tree_oid`, and `source_inventory_sha256`, never a prospective terminal commit.
- The running gateway mounts only the Phase 1 Core credential scope; plaintext provisioning material crosses only the bounded bootstrap pipe and is discarded. It receives no OpenRouter credential.
- The simulator and LLM receive neither Core credentials nor a Core network route.
- No unrestricted raw RPC proxy exists.
- Every operation is typed, allowlisted, authorized, idempotent, audited safely, and state-bounded.
- Exactly two production Phase 3 wallets exist; both are encrypted and descriptor-based.
- Every bootstrap destination is P2WPKH.
- No Core automatic coin selection determines experimental geometry.
- `deterministic_actor_roots_v1` produces exactly fifteen isolated actor roots and four unique split keys per actor, separately from technical, government, and ordering domains.
- `four_split_40_30_20_10_v1` has exactly sixty direct actor UTXOs with the approved logical values; `actor_hmac_slot_permutation_v1` deterministically defines their physical order without exposing the private actor mapping.
- No Phase 3 administrative wallet contains an actor descriptor, and no common holding output or later allocation transaction exists.
- The economic supply is exactly `150,000,000` sats at the checkpoint.
- Technical subsidy, fees, and change are excluded; the technical wallet cannot spend economic UTXOs.
- Future subsidy and fees cannot enter the village economy automatically.
- No faucet or hidden injection exists.
- Every later economic-supply change is an explicit versioned event.
- The complete bootstrap manifest is evaluator/researcher-private; the ordinary checkpoint route exposes only `BootstrapCheckpointViewV1`.
- Canonical government observation includes the full chain from genesis but excludes the private actor/output mapping; bootstrap-assisted inference remains distinct from bootstrap-excluded behavioral metrics.
- The behavioral measurement start is exactly height `103`, immediately after the final bootstrap confirmation at height 102; no block 103 exists when the checkpoint seals.
- The Phase 4 handoff reconstructs each actor's four private descriptors and imports/rescans them without chain mutation; after adoption, only the matching actor capability may expose them as owned wallet UTXOs or spend them.
- A repeated completed bootstrap is read-only and manifest-identical.
- Recovery never continues approximately after ambiguity.
- Intentional persistent data is never deleted automatically.
- General actor wallets and every Phase 4 capability remain unimplemented.

## 24. Acceptance criteria

The future implementation may stop at `READY_FOR_REVIEW` only when:

- exact Core and gateway images build and verify reproducibly offline, and the gateway reports Python `3.12.13`;
- the official Python index, both required platform manifests, both configurations, and both ordered layer sets are acquired, verified, frozen, and recorded without any digest invented by this plan;
- staged runtime/source paths produce an immutable tree and canonical inventory, both builds/tests use only its verified clean export plus explicit artifact contexts, and the runtime/source implementation commit tree equals `source_tree_oid`;
- the two-network topology proves simulator/Core route separation and no host ports;
- direct-RPC architecture tests admit only the reviewed exceptions;
- the encrypted provisioning boundary passes its path, cipher/S2K, pipe, passphrase, and leakage gates;
- exactly two production administrative wallets are encrypted, deterministic, P2WPKH-only, and safely locked;
- fifteen isolated actor roots produce exactly four unique split destinations each, with no actor descriptor imported into an administrative wallet;
- height, timestamp, maturity, transaction, confirmation, and UTXO sequences match exactly;
- the distribution transaction uses one explicit matured input, sixty-two ordered outputs, no automatic funding, and exact 1 sat/vB;
- the sixty direct actor outputs exactly implement the approved private logical geometry and deterministic physical permutation, with no holding output or later allocation transaction;
- government/direct-actor/test/administrative-holding terms equal `14,000,000 + 136,000,000 + 0 + 0 = 150,000,000` sats;
- the excluded technical balance and classifications reconcile;
- canonical private manifest/journal/config/source/image hashes verify;
- the checkpoint HTTP response matches its exact aggregate allowlist and contains no private manifest field or canary value;
- history visibility, bootstrap classification, exact measurement start at nonexistent block height `103`, evaluator distinctions, and both required future sensitivity contracts are present and tested as schemas/policy data;
- repeated invocation and same-provisioning-root disposable rebuilds yield exact equality;
- the Phase 4 compatibility test reconstructs exactly four matching outpoints per actor without a transaction, block, value, geometry, fee, injection, or supply change and proves administrative/non-matching capability denial;
- all interruption/recovery/disagreement/reset cases pass;
- no secret occurs in a prohibited surface;
- complete tests and validation gates pass;
- implementation evidence contains the required facts;
- Phase 4 remains unstarted; and
- implementation stops for explicit review without self-approval or push.

## 25. Rollback and recovery

1. Stop through the exact Phase 3 gate and require clean Core/gateway exits.
2. Preserve the Core volume, gateway-state volume, manifest, journal, and encrypted provisioning artifact by default.
3. Remove only an exact disposable `bvs-p3-test-*` project after prefix, confirmation, and label verification.
4. Use `reset-dev` only as a separate explicit human action for `bvs-p3-dev`.
5. Never delete, replace, or regenerate the provisioning artifact to make an existing volume start; require the same artifact and a fresh operator unlock for private reconstruction.
6. Never overwrite a manifest or journal that disagrees with chain state.
7. Revert the future evidence/status commit and runtime/source implementation commit in reverse order with normal Git revert; do not rewrite or squash approved history.
8. Do not inspect, print, stage, or include ignored secrets/caches/volumes/archives during Git rollback.
9. Preserve failed build/cache/state artifacts only under bounded ignored quarantine paths.
10. Any change to supply, geometry, wallet identities, key derivation, Core/Python base, source-identity workflow, manifest/checkpoint information boundary, history/measurement policy, RPC allowlist, output ordering, block timing, fee policy, or recovery semantics requires a reviewed plan amendment.

## 26. Validation for this planning run

Run:

```text
git diff --check
git diff --name-only
git diff --cached --name-only
git status --short --branch --untracked-files=all
```

Also run documentation/status consistency checks, inspect the exact changed paths, prove every requested refinement appears, prove obsolete common-holding/later-allocation/nullable-checkpoint terminology and every superseded Python patch/digest or grouped-`vout` contract are absent from the canonical Phase 3 design, and confirm no Phase 3 runtime/evidence path exists. Docker startup, tests that start Docker, wallet creation, real-key derivation, mining, transaction creation, bootstrap execution, manifest generation, source staging/commit creation, and Phase 4 work are intentionally not required or permitted for this planning-only validation.

## 27. Terminal state for the 2026-07-23 planning run

- Phase 0 implementation: `APPROVED`
- Phase 1 plan and implementation: `APPROVED`
- Evidence-grounded cognitive architecture: `APPROVED`
- Phase 2 plan and implementation: `APPROVED`
- Phase 3 plan: `APPROVED`
- Phase 3 implementation: `NOT_STARTED`
- Phase 3 runtime/evidence: not created
- Phase 4 plan and implementation: not started
- Next action: implement Phase 3 exactly as approved in this plan; do not plan or implement Phase 4

## 28. Phase 3 implementation handoff — 2026-07-24

- Phase 0 implementation: `APPROVED`
- Phase 1 plan and implementation: `APPROVED`
- Evidence-grounded cognitive architecture: `APPROVED`
- Phase 2 plan and implementation: `APPROVED`
- Phase 3 plan: `APPROVED`
- Phase 3 implementation: `READY_FOR_REVIEW`
- Runtime/source commit: `1adea45596be94b110147cd1059166ab6e356ce2`
- Frozen source and runtime-commit tree: `e46dae177d531a2dbd044ae5365bf66f5f10d226`
- Source-inventory SHA-256: `sha256:8a32c8e3e3d617e9f5a9395b74e7e4f957de9557bc27aa052ef04a24dd5be02d`
- Gateway image: `sha256:246481843bf965930163debd3ef8de6ffd497d0ad96fdbebfa46e63bbcbf5aad`
- Complete exported-tree validation: `369 passed; 0 failures; 0 errors; 0 skipped`
- Evidence: `docs/evidence/phase-03.md`
- Phase 4 plan: not prepared
- Phase 4 implementation: `NOT_STARTED`
- Next action: review Phase 3 explicitly; do not approve it implicitly, prepare Phase 4, implement Phase 4, or push in this handoff

## 29. Phase 3 explicit user approval — 2026-07-27

- Phase 3 plan: `APPROVED`
- Phase 3 implementation: `APPROVED`
- Approval scope: the complete reviewed implementation and evidence at commit `c11a827dad56b4609751541905a7aeed44a8ead3`
- Phase 4 plan: not prepared
- Phase 4 implementation: `NOT_STARTED`
- Next action: prepare the Phase 4-specific plan in a planning-only run; do not implement Phase 4

The dated planning and implementation handoffs above remain historical records of their respective gates. This approval changes documentation status only and does not modify Phase 3 runtime behavior or authorize Phase 4 implementation.
