# Phase 4 Evidence — Actor Wallet Isolation

- Evidence date: `2026-07-28`
- Plan status: `APPROVED`
- Implementation status: `APPROVED`
- Approved plan: `docs/phases/phase-04-actor-wallet-isolation.md`
- Approved-plan SHA-256 at the implementation base: `b2d4c65bba9fe496fa16e9149ca05ad483d5f1f40eed4ab35724bd15adc01c35`
- Plan-approval and implementation-base commit: `28ede183f5461c62d3dbb046a3d28a223e0e7cf3`
- Runtime/source implementation commit: `ab747675a6e37f058f386ac2d9c8d187d8b50667`
- Evidence/status boundary: the commit containing this document, with subject `docs: record Phase 4 actor wallet isolation evidence`
- Canonical sanitized final-gate record SHA-256: `82e9fbaa65b733bff9193c8e7d36f30163653e7ed67bd22f43cce3293dcbc12e`
- Phase 5 plan: `NOT_STARTED`
- Phase 5 implementation: `NOT_STARTED`

Phase 4 implements the approved actor capability, wallet ownership, neutral wallet-view, address, and reservation boundary over the immutable Phase 3 checkpoint. It stops at `READY_FOR_REVIEW`; it is not self-approved, Phase 5 was neither planned nor implemented, and no commit was pushed.

This document contains only sanitized aggregate values, public build/source identities, policy identifiers, and synthetic non-secret vector results. It intentionally excludes raw capabilities, the capability-bundle hash, actor-token mappings, passphrases, roots, private scalars, WIFs, private descriptors, private addresses, RPC credentials, private manifest rows, and database rows.

## Immutable source and Git boundary

| Property | Verified value |
| --- | --- |
| Implementation base | `28ede183f5461c62d3dbb046a3d28a223e0e7cf3` |
| Implementation-base tree | `4b882f2dc6c1691a98a907c58a709dde9b35dfc6` |
| Frozen source tree | `aaf74da634315fd03543f966462b1a97634ee075` |
| Canonical source-inventory SHA-256 | `sha256:8fd1140e85990093c16402b7fffda3f79667b322ad3c02c624ce4a13e355b0d2` |
| Inventory entries | `115` |
| Clean export equal to staged tree | `True` |
| Runtime commit | `ab747675a6e37f058f386ac2d9c8d187d8b50667` |
| Runtime commit tree | `aaf74da634315fd03543f966462b1a97634ee075` |
| Runtime commit tree equals frozen tree | `True` |
| Runtime/source path count | `33` |
| Unstaged or untracked source at freeze | `0` |
| Clean runtime-commit archive SHA-256 | `f59c2f88b51d74bd8ac2c3687a094c50021815252f1367d2e279966344d7ce85` |

The source inventory, clean export, two offline builds, complete staged-tree suite, and runtime commit all identify the same frozen tree. Generated credentials, capabilities, manifests, databases, wallets, OCI outputs, Docker volumes, caches, and test state remained ignored and outside the commit.

The exact runtime/source paths are:

```text
.dockerignore
.gitignore
compose.yaml
docker/bitcoin-gateway/Dockerfile
pyproject.toml
scenarios/wallets/actor_wallet_isolation_v1.yaml
scripts/phase03_gateway_gate.py
scripts/phase04_actor_wallet_gate.py
scripts/phase04_source_tree.py
src/bitcoin_village/bitcoin_gateway/__init__.py
src/bitcoin_village/bitcoin_gateway/actor_adoption.py
src/bitcoin_village/bitcoin_gateway/actor_api.py
src/bitcoin_village/bitcoin_gateway/actor_auth.py
src/bitcoin_village/bitcoin_gateway/actor_wallets.py
src/bitcoin_village/bitcoin_gateway/api.py
src/bitcoin_village/bitcoin_gateway/core_rpc.py
src/bitcoin_village/bitcoin_gateway/errors.py
src/bitcoin_village/bitcoin_gateway/keys.py
src/bitcoin_village/bitcoin_gateway/service.py
src/bitcoin_village/bitcoin_gateway/wallet_repository.py
src/bitcoin_village/bitcoin_gateway/wallet_schemas.py
tests/e2e/test_phase04_actor_wallets.py
tests/integration/test_actor_wallet_gateway.py
tests/integration/test_gateway_compose.py
tests/security/test_actor_wallet_isolation.py
tests/security/test_gateway_isolation.py
tests/unit/test_actor_auth.py
tests/unit/test_actor_wallet_config.py
tests/unit/test_actor_wallet_repository.py
tests/unit/test_actor_wallet_schemas.py
tests/unit/test_actor_wallet_service.py
tests/unit/test_gateway_core_rpc.py
tests/unit/test_phase02_core_gate.py
```

The nested repository boundary and this exact path inventory prove that no unrelated workspace project entered either the runtime/source commit or the evidence/status commit.

## Configuration and policy identities

| Input | Identity |
| --- | --- |
| Actor-wallet policy file SHA-256 | `e585b5f33186d79af6a5d138cc8e827120db5dc61b278ef3a32f1bb65c5355ce` |
| Canonical validated `ActorWalletConfigV1` SHA-256 | `sha256:b81a79326fa0e35351f964ce6854b0fe4a3c2a29cd35ad621940de13638d2fd0` |
| Compose SHA-256 | `2d72700431942244d6e68930888d1b4858b032c33b40d840b858c3a3d2508b36` |
| Gateway Dockerfile SHA-256 | `392905177f7c0cb20a0650bd310774e5b165369a4060023feb6ac659c61e7230` |
| Core configuration SHA-256 | `f9275d2bfc255491ef123ec722a67432a9b426060a92e0f2751fb7e77a02bce3` |
| Gateway requirements lock SHA-256 | `d2edf2f1cf58d290bc6528c5c2e7942bcc6d631ae46eeca0fc6bddabf3844bf1` |
| Approved Phase 2 evidence SHA-256 | `698bccbf777cda7a3347c47eca7a8c0533d363ab5390fd7b4521ef62727a9e1a` |
| Approved Phase 3 evidence SHA-256 | `ea5579b30f7fc3655041e2827a943008e264b1317fc5239a7502a2052325b1f9` |

The validated policy is exactly:

- scenario `closed_supply_150m_v1`;
- actor-wallet policy `actor_wallet_isolation_v1`;
- capability policy `deterministic_actor_bearer_v1`;
- wallet domain `capability_derived_actor_wallets_v1`;
- address policy `deterministic_single_key_p2wpkh_v1`;
- identifier policy `frozen_phase04_identifiers_v1`;
- private-path policy `fixed_phase04_private_paths_v1`;
- reservation policy `explicit_persistent_core_lock_v1`;
- snapshot policy `unlocked_locked_union_v1`;
- balance policy `integer_utxo_partition_v1`;
- UTXO ordering `txid_vout_lexicographic_v1`;
- history ordering `chain_position_txid_vout_v1`;
- one initial wallet and a hard maximum of four wallets per actor;
- rescan heights `0..102`;
- maximum three complete snapshot attempts;
- confirmed, trusted-unconfirmed, and unsafe-unconfirmed visibility enabled;
- no reservation auto-expiry; and
- P2WPKH-only regtest.

Unknown keys, duplicate keys, YAML aliases, credential-shaped keys, network/script drift, disabled unsafe visibility, altered scan height, altered retry count, automatic expiry, and maximum-wallet drift all failed closed.

## Frozen build inputs and reproducibility

The gateway image was built twice before the runtime commit and twice after it from the same clean export. Every build used `--network=none`, no cache, fixed `SOURCE_DATE_EPOCH=1767225600`, provenance disabled, and SBOM generation disabled. Each pair and the pre-/post-commit pairs reproduced the same ordered OCI identities.

| Property | Verified value |
| --- | --- |
| Architecture | `amd64` / `linux/amd64` |
| Gateway Python | exactly `3.12.13` |
| Official base locator | `python:3.12.13-slim-bookworm` |
| Official base index | `sha256:d50fb7611f86d04a3b0471b46d7557818d88983fc3136726336b2a4c657aa30b` |
| amd64 manifest / config | `sha256:72d3d75f2639ab82b34b29390ad3d6e0827c775befee94edda8e9976818f488d` / `sha256:a1e028236d55ab8a2ec45d7c693137b5adb5d230baecdbae4f9f75cf51b6ce66` |
| arm64/v8 manifest / config | `sha256:c18c7a910432dde3311fc54d02e5d5220f3ebe26fec43ff15745982863dd7b3b` / `sha256:a0938838407c79b6ff4ea2635398c61b68a3bf58d9d71d0604ab7825086d506a` |
| Build A/B index | `sha256:0f2bd0e3d541908aa1ec9d86f25cea804370df3c8c93c35b7ba7021c090af07b` |
| Build A/B config | `sha256:19cdd37ab0c71333bf1200ba40ad75cd0e9b9e767f8c03df35b6336213fcf686` |
| Build A/B manifest and final image | `sha256:ecd0ce864c5302eec166c5960ef8162e245943a86982b54f30c4be437e049c1d` |
| Ordered image layers | `11`, identical |
| Runtime user | `10001:10001` |
| Source files matching export | `28` |
| Verified installed dependency files | `176` |
| Unowned dependency files | `0` |
| Private working-tree paths in source context | `0` |

The ordered image layers are:

```text
sha256:597c6c618d36213af657a6a8444a5d87801f9a219682b206ad21ccb8f3e57bbd
sha256:91b8d4ab0a8cb4e27109badf9069959686507d54115420b7b9bb2ed6169e6477
sha256:278c43479e93864332983d99faf4c21bec1c9b5275e193e1323206cccec888e8
sha256:b7e97db3511b734f0730a7f3463aaa2199624896a51294e231a742039c1c4086
sha256:9cd607c6c09c18b7291917a6173f442f66e989547fbf5001dec8ca2ebfcab56e
sha256:ca3d42f2449b932161e1d79c28cdd1ed08634d81d197de0b3d0c3035fdb88bdc
sha256:6c3efd2742f3c0ddb6f5213ae3df9a947aecfff9fb9c921ea75eef313b830449
sha256:0eeef0ef3051363a90263fd31e8d32a65c6f302950adb1569426524b62633a7c
sha256:3ec060c8828307db19c6da1dafd3ad616f189c2c268236264e2d503372f6a368
sha256:a909b232a9549c900c0933766cbda1a6b1ce2a83c9f9e9896ea256b3d0f8b3dc
sha256:6b87991df36fb5bbafd269f9586410ae7ff60c4131684a00696e09f71d4aa162
```

The six verified wheel artifacts are PyYAML `6.0.2` (`80bab7bfc629882493af4aa31a4cfa43a4c57c83813253626916b8c7ada83476`), annotated-types `0.7.0` (`1f02e8b43a8fbbc3f3e0d4f0f4bfc8131bcb4eebe8849b8e5c773f3a1c582a53`), Pydantic `2.11.7` (`dde5df002701f6de26248661f6835bbe296a47bf73990135c7d07ce741b9623b`), pydantic-core `2.33.2` (`8f57a69461af2a5fa6e6bbd7a5f60d3b7e6cebb687f55106933188e79ad155c1`), typing-extensions `4.16.0` (`481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8`), and typing-inspection `0.4.2` (`4ed1cacbdc298c220f1bd249ed5287caa16f34d44ef4e9c3d0cbad5b521545e7`).

The frozen Core image remains `sha256:ececbf98a5c6a47c0fcfc41703f6913d204b799e6fb1c31f8b84d8a658d59635`, runs as `10001:10001`, and reports `Bitcoin Core daemon version v30.3.0 bitcoind`. The accepted Core archive remains SHA-256 `4753cd70416c629a2090503e8545a3c05e94a0f5037f8fb97b4c35c6e1afee0e`.

The final complete suite used the verified Python `3.12.13` interpreter extracted from the reproduced gateway image while retaining the host's required Git, GnuPG, Docker, and credential-fixture boundary. The host doctor independently reported Python `3.12.3`; that controller was used for repeated compatibility runs but is not presented as the exact-version final run.

## Topology, paths, and secret boundary

Compose retains exactly two internal networks, `bitcoin_rpc` and `gateway_api`, two named volumes, and no host-published port. The ordinary gateway joins both networks; Core joins only `bitcoin_rpc`; the stopped-by-default `phase4-adoption` profile joins only `bitcoin_rpc`. No service receives the Docker socket.

| Artifact | Exact container path | Boundary |
| --- | --- | --- |
| Phase 4 directory | `/var/lib/bitcoin-gateway/phase-04` | mode `0700`, gateway-state volume |
| SQLite database | `/var/lib/bitcoin-gateway/phase-04/actor-wallets-v1.sqlite3` | mode `0600`, ordinary gateway and adoption |
| SQLite WAL / SHM | database name plus `-wal` / `-shm` | SQLite-managed mode `0600` |
| Adoption manifest | `/var/lib/bitcoin-gateway/phase-04/actor-wallet-adoption-manifest-v1.json` | mode `0600`, gateway-state volume |
| Adoption temporary | `/var/lib/bitcoin-gateway/phase-04/.actor-wallet-adoption-manifest-v1.json.phase04-new` | fixed exclusive atomic temporary |
| Capability bundle | `/run/phase-04-private/actor-capability-bundle-v1.json` | adoption-only private bind mount |
| Capability temporary | `/run/phase-04-private/.actor-capability-bundle-v1.json.phase04-new` | fixed exclusive atomic temporary |
| Policy | `/opt/bitcoin-village/scenarios/wallets/actor_wallet_isolation_v1.yaml` | image-embedded mode `0444` |

The capability-bundle host path is confined to `.tools/phase-04/private/<validated-project>/actor-capability-bundle-v1.json`. Tests proved directory ownership/mode/link constraints, fixed atomic publication, strict project-name validation, no stdout disclosure, and no alternate mount destination. The bundle is mounted only into adoption; it is absent from the ordinary gateway, Core, Compose/container metadata, and every model-facing component. Capabilities travel to the local HTTP test helper through private stdin, never argv or environment.

`ActorAuthorizationContextV1` is token-free, non-serializable, constructor-guarded, non-Pydantic, and absent from request/response schemas and persistence. The mutable capability-secret buffer is distinct and is cleared in every `finally` path. Repository bytes, representations, logs, audit events, errors, image history/config/layers, Compose metadata, gate state, HTTP bodies, Git, and pytest capture were scanned for raw capabilities and other forbidden secret classes.

The accepted security consequence is explicit: possession of one raw actor capability is cryptographically sufficient to derive that actor's Phase 4 wallet roots, passphrases, and private keys through the public formulas. API scopes are service authorization boundaries, not cryptographic attenuation. This is accepted only for the reviewed trusted-local-operator, internal-network, fictitious-regtest threat model; no LLM or other model-facing component receives a capability.

## Chain-neutral adoption result

The final exact-version E2E used two disposable same-root projects. Their checkpoint, Phase 3 manifest, adoption manifest, capability-bundle bytes, wallet handles, and sanitized aggregate results matched. The capability-bundle bytes were compared without recording their value or hash.

| Property | Verified result |
| --- | --- |
| Phase 3 manifest/checkpoint hash | `sha256:0d3638c7a1f64a2538366de70310f7c530b798cc9b6e17bfd99995c71431a65a` |
| Phase 4 adoption-manifest hash | `sha256:541abac6ccd2314abdad1f8b68f808f503089a4df05a4ae128d0f602771fec91` |
| Final height / best block | `102` / `2686be1262b66510a7308834fca4c770d980b49d5b90d0bf6552cb2319228e6b` |
| Mempool | `0` before and after |
| Economic supply | `150,000,000` sats |
| Actor economic value | `136,000,000` sats |
| Government economic value | `14,000,000` sats |
| Actor capabilities | exactly `15`, unique |
| Initial actor wallets | exactly `15`, one encrypted locked descriptor wallet per actor |
| Initial actor addresses/outpoints | exactly `60` / `60`, four per actor |
| Duplicate outpoints | `0` |
| Administrative or cross-actor ownership | `0` |
| Adoption chain mutation | `False` |
| Ordinary runtime capability mount | absent |
| Host ports | absent |

The adoption implementation compared the Phase 3 manifest bytes, height, best block, mempool size, distribution transaction identity, exact `2001`-sat fee, and `136,000,000`-sat actor allocation before and after adoption. Any difference fails `manifest_chain_mismatch`. The final E2E also required the complete pre-adoption checkpoint object to equal the post-adoption checkpoint object. No block `103`, transaction, fee, PSBT, signature, finalization, broadcast, mining action, supply change, geometry change, world event, model call, cognition, government record, evaluator output, or administrator action was created.

Each actor initially observed one default wallet, four neutral address records, four history records, four UTXOs, and exact balance equations. Across actors the E2E observed sixty unique outpoints totaling `136,000,000` sats. It then created three additional wallets for one actor, proving ordinals `1..3`, exact replay, and the four-wallet total limit; a fifth wallet was rejected. One explicit receive address was created only after the actor request. One exact reservation persisted through a gateway restart and was then explicitly released.

The final two exact test projects were label-verified and reset. Both retained images/secrets while leaving zero project containers, networks, or volumes and removing only their private test directories.

## Authorization and route matrix

Actor identity is derived only from the authenticated bearer capability. Query strings, fragments, alternate schemes/hosts, unknown routes, caller-selected RPC methods, arbitrary URLs, and caller-provided actor, ordinal, wallet, Core name, passphrase, root, descriptor, or capability-scope fields fail closed.

| Route | Fixed scope | Authorization primitive |
| --- | --- | --- |
| `GET /v1/actor/wallets` | `wallet_read` | `require_actor_principal(context)` |
| `POST /v1/actor/wallets` | `wallet_create` | `require_actor_principal(context)` |
| `GET /v1/actor/wallets/{wallet}/balance` | `wallet_read` | `require_owned_wallet(context, wallet_handle)` |
| `GET /v1/actor/wallets/{wallet}/utxos` | `wallet_read` | `require_owned_wallet(context, wallet_handle)` |
| `GET /v1/actor/wallets/{wallet}/history` | `wallet_read` | `require_owned_wallet(context, wallet_handle)` |
| `GET /v1/actor/wallets/{wallet}/addresses` | `address_read` | `require_owned_wallet(context, wallet_handle)` |
| `POST /v1/actor/wallets/{wallet}/addresses` | `address_create` | `require_owned_wallet(context, wallet_handle)` |
| `GET /v1/actor/wallets/{wallet}/reservations` | `reservation_read` | `require_owned_wallet(context, wallet_handle)` |
| `POST /v1/actor/wallets/{wallet}/reservations` | `reservation_create` | `require_owned_wallet(context, wallet_handle)` |
| `POST /v1/actor/wallets/{wallet}/reservations/{reservation}/release` | `reservation_release` | `require_owned_wallet(context, wallet_handle)` |

Tests covered successful authentication, constant-time fingerprint matching, malformed/unknown/disabled capabilities, forged contexts, constructor misuse, inactive principals, fixed-scope mismatch, guessed handles, administrative identity attempts, caller authority fields, cross-actor reads and mutations, unknown wallets, spend/secret route guesses, empty or malformed bodies, and content-type/path failures. Authentication failures share the same closed response and do not reveal whether a capability or wallet exists.

Additional-wallet creation passed the approved bearer → token-free context → active principal/fixed scope → per-actor serializer → idempotency → committed ordinal → maximum-four → deterministic derivation → exactly-one persistence → secret-clear order. Concurrent distinct requests received distinct consecutive committed ordinals; exact replay returned the original result without allocating again.

Public response schemas contain only allowlisted neutral fields. They contain no actor identifier, Core wallet name, passphrase, descriptor, private key, capability scope, experimental origin, `bootstrap`, `behavioral`, evaluator label, recommendation, preference, or automatic input/address suggestion.

## Stable wallet snapshots and neutral views

The only new node-level snapshot operations are closed typed `syncwithvalidationinterfacequeue()` and `get_mempool_sequence()`. The latter invokes exactly `getrawmempool(false, true)`, validates a complete unsigned 64-bit sequence and transaction-ID list, discards every transaction ID inside the transport, and returns only the integer sequence. There is no generic RPC proxy or actor-visible mempool stream.

Each complete snapshot attempt:

1. records repository terminal fingerprints;
2. drains the validation-interface queue;
3. reads and validates three equal mempool sequences around the bounded wallet reads;
4. requires equal `lastprocessedblock` height/hash pairs;
5. reconstructs the unique union of unlocked and persistently locked UTXOs;
6. requires the same repository terminal at completion; and
7. discards every partial result on any mismatch.

Stable empty and non-empty mempools, additions, removals, RBF replacement, validation callback lag, chain-only change, repository-only change, retry success, no partial mixing, and the third unstable attempt returning only `wallet_snapshot_unstable` all passed.

Confirmed, trusted-unconfirmed, and unsafe-unconfirmed owned outputs remain visible. Core `safe` is factual only and never filters or ranks. UTXOs are ordered only by lowercase `txid` and integer `vout`; history uses chain position then `txid`/`vout`; addresses and wallets follow their explicit committed ordinals. All monetary fields are integer satoshis.

The same stable snapshot enforces both equations:

```text
total_sats = confirmed_sats + unconfirmed_sats
total_sats = reserved_sats + available_sats
```

Confirmed, trusted-unconfirmed, unsafe-unconfirmed, reserved, released, spent, and mixed fixtures passed with `immature_sats=0`, no double counting, and no origin/evaluator leakage.

## Reservations, recovery, and reconciliation

Reservations preserve only caller-selected ordered outpoints and never select or suggest alternatives. Exact replay returns the same operation/reservation. Core locks are persistent, and repository states model pending lock, active, pending release, released, and spent reconciliation.

The required concurrent same-outpoint regression test produced exactly one `active` reservation and one `input_reserved` failure, one persistent Core lock, and one active repository reservation. This test was added after a supplemental acceptance audit found that the losing serialized request could previously be misclassified as `input_unavailable`; the implementation was corrected before the immutable source freeze, and every complete validation was repeated.

Interrupted Core wallet creation, address import, reservation lock, and reservation release all recovered without duplicate wallets, descriptor imports, addresses, operations, or audit allocation. Startup/runtime reconciliation rejects unknown wallets, descriptors, identities, repository terminals, and Core locks; it preserves ambiguous state rather than silently unlocking or deleting it.

## Deterministic vector evidence

The complete frozen Section 15 synthetic-vector test passed for capability derivation, capability token/fingerprint, wallet root/passphrase/name/handle, address handle, Phase 4 private scalar, operation/request identity, reservation identity, descriptor-set fingerprint, repository terminal fingerprint, and audit identity. Secret-bearing synthetic values are deliberately omitted here.

The recorded non-secret synthetic outputs are:

| Vector | Expected and observed value |
| --- | --- |
| Capability fingerprint | `cf_sha256:868a1b6354e141c1032384b7e2630117b3fcab57df3bff530565ad7bd04bea2e` |
| Wallet handle | `aw_b40d2a153a216ff1300e9883` |
| Bootstrap address handle | `aa_3bbe41b14bbd91f5327eac6e` |
| Operation ID | `ao_0109cf124d072ae5cb81da68e726758f5e1f563a38c358a3588eb72fa1a16253` |
| Request hash | `sha256:bc21b3f6fecf46da573948d1eb7ffd5e8adaee25656c29969577be560fcb9762` |
| Reservation handle | `ar_c331a5f4a7fc32cb9c72ef50df2b3bfb` |
| Reservation outpoint hash | `sha256:7cd6a492553e6a2eb6437771963a24db43e811a94e3c7d312bdc08985d4fe7cb` |
| Descriptor-set fingerprint | `ds_sha256:4822de83769f7c9f8d669879ef8a9f0fe84e7d3b16121e61a6a4d649d3412355` |
| Empty repository terminal | `rt_sha256:a18aaae4929b9b672de6f71d4c789f7febb92f9c1b69cc635d854bec53a1b726` |
| Audit ID / hash | `ae_c687398b55145131ee30de8b78f67abac5d3938030d21f1fb8f29f780b9a51b8` / `sha256:c687398b55145131ee30de8b78f67abac5d3938030d21f1fb8f29f780b9a51b8` |

Same-root inputs reproduced all tested identities and private artifacts byte-for-byte; a different root separated capabilities, wallets, addresses, reservations, operations, and private material. Explicit repository sequences, idempotent replay without sequence allocation, terminal fingerprints, unique constraints, collision failures, and all protected Phase 3 derivation vectors passed.

## Validation gates

Collected test inventory:

| Group | Tests |
| --- | ---: |
| Unit | `351` |
| Integration | `30` |
| Security | `51` |
| E2E | `6` |
| Total | `438` |
| Phase 4-named unit/integration/security/E2E tests | `62` |

Executed results:

| Gate | Result |
| --- | --- |
| Frozen staged-tree complete suite | `438 passed in 952.07s` |
| Post-runtime-commit complete compatibility suite | `438 passed in 974.18s` |
| Exact Python `3.12.13` non-Docker suite | `413 passed, 25 deselected in 20.18s` |
| Final exact Python `3.12.13` complete suite | `438 passed in 961.35s` |
| Phase 1–4 Docker markers | `pass` |
| Same-root two-project Phase 3/adoption equality | `pass` |
| Actor/default-wallet/capability aggregate | `15` / `15` / `15`, all unique as required |
| Initial address/outpoint aggregate | `60` / `60`; `136,000,000` sats |
| Cross-actor/administrative ownership and access | denied |
| Concurrent wallet creation / replay / maximum four | pass |
| Concurrent same-outpoint reservation | one `active`; one `input_reserved` |
| Snapshot stability and retry matrix | pass |
| Restart and interrupted-operation recovery | pass |
| Phase 3 byte/chain/transaction/fee/supply invariance | pass |
| Package imports and `pip check` | pass; no broken requirements |
| Compose render/config and isolation | pass |
| Core `30.3` and Python `3.12.13` identities | pass |
| Four offline builds and image/source/dependency inspection | reproducible |
| Gitleaks `8.30.0` canary/repository/history/staged | pass; zero findings |
| Semantic secret canary | `13` contexts; `78` findings; `6` kinds; plaintext absent |
| Pre-commit `4.6.0` | pass |
| `git diff --check` / cached | pass / pass |
| Clean archive/export and source inventory | pass |
| Frozen tree / runtime commit tree equality | pass |
| Disposable reset isolation | pass |
| Docker doctor | Linux `amd64`; Buildx `v0.31.1`; Compose `5.1.0` |

Superseded environment diagnostics were retained honestly. A sandboxed full-suite attempt produced `414 passed, 24 failed` because the Docker socket was inaccessible. A minimal-image Python `3.12.13` controller produced `379 passed, 34 failed, 25 deselected` because the runtime image intentionally lacks host Git/GnuPG/credential fixtures. The first extracted-interpreter host-tool run then produced `412 passed, 1 failed, 25 deselected` because a child process intentionally replaced `PYTHONPATH` and could not see pre-commit. The locked test packages were placed in the temporary interpreter's own site-packages, after which the complete exact-version non-Docker and Docker-inclusive runs passed. No acceptance test was weakened, removed, skipped, or rewritten.

The final-gate state files are ignored local artifacts. The canonical sanitized gate record has SHA-256 `82e9fbaa65b733bff9193c8e7d36f30163653e7ed67bd22f43cce3293dcbc12e`; its command-line form with the trailing LF has SHA-256 `1f8bcfe0c2d8043ce3ce94cfb61f9ede94ce92cb2adf33048e1f5f9b1b754c94`. It reports `secret_material_disclosed=false`.

## Phase 5 and review boundary

Security tests and the final path audit proved:

- no Phase 5 plan file exists;
- no event, observation, outbox, JSONL, replay, migration-framework, economy, agent, cognition, government, evaluator, or administrator production package exists;
- no OpenRouter or model-facing actor-wallet integration exists;
- the runtime/source commit contains no evidence or status documentation;
- the evidence/status commit contains documentation only;
- no actor signing, transaction estimation/construction, PSBT, finalization, preflight, broadcast, fee selection, RBF, CPFP, or mining path exists; and
- Phase 2 and Phase 3 contracts remain valid.

Phase 4 remains limited to local trusted-operator regtest, P2WPKH, factual wallet views, explicit address creation, and explicit persistent UTXO reservations. Real funds, remote exposure, hostile multi-tenancy, TLS, distributed locks, message brokers, HSMs, wallet backup/export, transaction construction, signing, and all later-phase behavior require separate reviewed plans.

Phase 4 plan — `APPROVED`.

Phase 4 implementation — `READY_FOR_REVIEW`.

Phase 5 plan — `NOT_STARTED`.

Phase 5 implementation — `NOT_STARTED`.

## Explicit user approval — 2026-07-28

Jaume explicitly approved the complete reviewed Phase 4 package at this evidence boundary, including runtime/source commit `ab747675a6e37f058f386ac2d9c8d187d8b50667`, implementation tree `aaf74da634315fd03543f966462b1a97634ee075`, evidence commit `e95f26d0f3ea0e94221122c13d1d8c2d2cdd0eea`, and final reviewed evidence tree `528cec5f22323a6c3cc3aff0fcdcb5c6ce2bc305`.

The approval covers all fifteen deterministic actor capabilities; all fifteen encrypted and normally locked default actor wallets; chain-neutral adoption of sixty Phase 3 actor outpoints totaling exactly `136,000,000` sats; no administrative or cross-actor ownership; principal-only actor identity; `require_actor_principal` for actor-level wallet creation; `require_owned_wallet` for existing-wallet operations; deterministic additional-wallet creation with a maximum of four; actor-requested receive/change addresses; explicit caller-selected reservations; persistent Core locks and deterministic reconciliation; stable repository/chain/mempool wallet snapshots; exact integer balance equations; neutral confirmed and unconfirmed UTXO visibility; and no automatic coin selection or transaction recommendation.

The approved implementation has no transaction construction, PSBT, signing, broadcast, mining, economy, LLM, cognition, government, evaluator, administrator, or Phase 5 functionality. All earlier `READY_FOR_REVIEW` and non-self-approval statements above remain dated implementation evidence.

Two independent-review findings are preserved only as non-blocking prerequisites for the future reviewed Phase 7 plan:

1. Before outgoing payments, history must accept normal `send` entries whose address is an external recipient rather than an actor-owned address.
2. Before behavioral transaction decisions, `receive_count`, `spend_count`, `first_block_height`, and `last_block_height` must come from factual chain history rather than fixed Phase 4 adoption/address-creation values.

These findings are not Phase 4 defects, create no immediate implementation task, and do not authorize Phase 7 planning or implementation. At this approval boundary, Phase 5 plan and implementation remain `NOT_STARTED`.
