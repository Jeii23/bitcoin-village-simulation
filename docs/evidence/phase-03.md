# Phase 3 Evidence — Bitcoin Gateway and Deterministic Bootstrap

- Evidence date: `2026-07-24`
- Implementation status: `APPROVED`
- Plan status: `APPROVED`
- Approved plan: `docs/phases/phase-03-bitcoin-gateway-bootstrap.md`
- Approved-plan SHA-256 at the implementation base: `58e6f11861972d89ae9b7dbfa6df67059f9f54f4fbb56f37405a570b08473913`
- Plan-approval and implementation-base commit: `3fec0c19c1e8a6f9085048d2a75e0b013e70f029`
- Runtime/source implementation commit: `1adea45596be94b110147cd1059166ab6e356ce2`
- Sanitized final-gate record SHA-256: `1deecd5c691375e54665e5b506fa5313afa1e8e00f0b46963b54bddd3f542d47`
- Phase 4 implementation: `NOT_STARTED`

Phase 3 is implemented exactly through the reviewed gateway/bootstrap boundary and stops here for explicit review. It is not self-approved, Phase 4 was not planned or implemented, and no commit was pushed.

## Immutable source and Git boundary

| Property | Verified value |
| --- | --- |
| Implementation base | `3fec0c19c1e8a6f9085048d2a75e0b013e70f029` |
| Frozen source tree | `e46dae177d531a2dbd044ae5365bf66f5f10d226` |
| Canonical source-inventory SHA-256 | `sha256:8a32c8e3e3d617e9f5a9395b74e7e4f957de9557bc27aa052ef04a24dd5be02d` |
| Inventory entries | `96` |
| Clean export equal to staged tree | `True` |
| Runtime commit | `1adea45596be94b110147cd1059166ab6e356ce2` |
| Runtime commit tree | `e46dae177d531a2dbd044ae5365bf66f5f10d226` |
| Runtime commit tree equals frozen tree | `True` |
| Runtime/source path count | `40` |
| Unstaged or untracked source at freeze | `0` |

The runtime commit was created directly from the unchanged staged index after the source inventory, clean export, two offline builds, and complete exported-tree test suite. The evidence/status changes are a separate commit after that immutable runtime boundary.

The exact runtime/source paths were:

```text
.dockerignore
compose.yaml
docker/bitcoin-core/healthcheck.sh
docker/bitcoin-gateway/Dockerfile
pyproject.toml
requirements.gateway.lock
scenarios/bootstrap/closed_supply_150m_v1.yaml
scripts/gateway_dependency_artifact.py
scripts/phase02_core_gate.py
scripts/phase03_gateway_gate.py
scripts/phase03_provisioning_secret.py
scripts/phase03_source_tree.py
src/bitcoin_village/bitcoin_gateway/__init__.py
src/bitcoin_village/bitcoin_gateway/api.py
src/bitcoin_village/bitcoin_gateway/audit.py
src/bitcoin_village/bitcoin_gateway/auth.py
src/bitcoin_village/bitcoin_gateway/bootstrap.py
src/bitcoin_village/bitcoin_gateway/config.py
src/bitcoin_village/bitcoin_gateway/core_rpc.py
src/bitcoin_village/bitcoin_gateway/errors.py
src/bitcoin_village/bitcoin_gateway/keys.py
src/bitcoin_village/bitcoin_gateway/manifest.py
src/bitcoin_village/bitcoin_gateway/schemas.py
src/bitcoin_village/bitcoin_gateway/service.py
src/bitcoin_village/bitcoin_gateway/state.py
tests/e2e/test_phase03_bootstrap.py
tests/integration/test_bitcoin_core_compose.py
tests/integration/test_gateway_compose.py
tests/security/test_bitcoin_core_isolation.py
tests/security/test_gateway_isolation.py
tests/security/test_secret_hygiene.py
tests/unit/test_gateway_api.py
tests/unit/test_gateway_bootstrap.py
tests/unit/test_gateway_config.py
tests/unit/test_gateway_core_rpc.py
tests/unit/test_gateway_keys.py
tests/unit/test_gateway_manifest.py
tests/unit/test_gateway_source_identity.py
tests/unit/test_gateway_state.py
tests/unit/test_phase02_core_gate.py
```

## Frozen build inputs and reproducibility

The gateway image was built twice from the clean exported source tree with BuildKit networking disabled, no cache, fixed `SOURCE_DATE_EPOCH=1767225600`, provenance disabled, and SBOM generation disabled. Both OCI outputs have identical manifest, configuration, and ordered layer identities.

| Property | Verified value |
| --- | --- |
| Architecture | `amd64` / `linux/amd64` |
| Python | exactly `3.12.13` |
| Official base locator | `python:3.12.13-slim-bookworm` |
| Official base index | `sha256:d50fb7611f86d04a3b0471b46d7557818d88983fc3136726336b2a4c657aa30b` |
| amd64 manifest / config | `sha256:72d3d75f2639ab82b34b29390ad3d6e0827c775befee94edda8e9976818f488d` / `sha256:a1e028236d55ab8a2ec45d7c693137b5adb5d230baecdbae4f9f75cf51b6ce66` |
| arm64/v8 manifest / config | `sha256:c18c7a910432dde3311fc54d02e5d5220f3ebe26fec43ff15745982863dd7b3b` / `sha256:a0938838407c79b6ff4ea2635398c61b68a3bf58d9d71d0604ab7825086d506a` |
| Build A/B index | `sha256:5c3ecf41e8dcbcfb74c5a8d93302c2a99a08a6fb6c34c53af815866bbc309e03` |
| Build A/B config | `sha256:68b3ee355385d9eb6b183b00161abcf164b1d571d62c6e2dba1668b7f7832cd0` |
| Build A/B manifest and final gateway image | `sha256:246481843bf965930163debd3ef8de6ffd497d0ad96fdbebfa46e63bbcbf5aad` |
| Reproducible | `True` |
| Source files matching export | `21` |
| Verified installed dependency files | `176` |
| Unowned dependency files | `0` |
| Private working-tree paths in source context | `0` |

The Python base ordered layer identities are:

```text
linux/amd64
sha256:597c6c618d36213af657a6a8444a5d87801f9a219682b206ad21ccb8f3e57bbd
sha256:91b8d4ab0a8cb4e27109badf9069959686507d54115420b7b9bb2ed6169e6477
sha256:278c43479e93864332983d99faf4c21bec1c9b5275e193e1323206cccec888e8
sha256:b7e97db3511b734f0730a7f3463aaa2199624896a51294e231a742039c1c4086

linux/arm64/v8
sha256:53bb9e501f1803aca595be8d902a62cea6bf4d996ce6f7dfe16c1c97be343e6c
sha256:e9fb1e0a32e7997e12d9a1887f6680f2d58690f500e796fe6f0df16e1ba34656
sha256:6c94fd81aa79ab5a6f2fedaf2ed07a7df95c7d42f501021de135fdfab787902a
sha256:57aaf0e3ff67d47ed5dc5e9c19fe47b3ee4bb49a5f94b80c026c41907a5829ce
```

The six verified wheel artifacts are PyYAML `6.0.2` (`80bab7bfc629882493af4aa31a4cfa43a4c57c83813253626916b8c7ada83476`), annotated-types `0.7.0` (`1f02e8b43a8fbbc3f3e0d4f0f4bfc8131bcb4eebe8849b8e5c773f3a1c582a53`), Pydantic `2.11.7` (`dde5df002701f6de26248661f6835bbe296a47bf73990135c7d07ce741b9623b`), pydantic-core `2.33.2` (`8f57a69461af2a5fa6e6bbd7a5f60d3b7e6cebb687f55106933188e79ad155c1`), typing-extensions `4.16.0` (`481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8`), and typing-inspection `0.4.2` (`4ed1cacbdc298c220f1bd249ed5287caa16f34d44ef4e9c3d0cbad5b521545e7`).

The previously approved Core inputs also reverified offline: Core archive SHA-256 `4753cd70416c629a2090503e8545a3c05e94a0f5037f8fb97b4c35c6e1afee0e`, Core image `sha256:ececbf98a5c6a47c0fcfc41703f6913d204b799e6fb1c31f8b84d8a658d59635`, and Debian base index `sha256:7b140f374b289a7c2befc338f42ebe6441b7ea838a042bbd5acbfca6ec875818`.

## Gateway, topology, and information boundary

- Services: `bitcoin-core-init`, `bitcoin-core`, `bitcoin-core-probe`, `bitcoin-gateway-init`, and `bitcoin-gateway`.
- Internal networks: `bitcoin_rpc` and `gateway_api`; Core joins only `bitcoin_rpc`; the gateway joins both.
- Named volumes: `bitcoin_core_data` and `bitcoin_gateway_state`.
- Host ports: none.
- Gateway runtime: non-root, read-only root filesystem, all capabilities dropped, `no-new-privileges`, bounded PIDs, exact tmpfs/mounts, and no Docker socket.
- Core receives only `bitcoin-core-rpcauth.conf`; the gateway receives only `bitcoin-gateway.env`; the provisioning root is never mounted and crosses only the bounded anonymous bootstrap pipe.
- The gateway owns a closed typed Core operation enum and response validation. There is no generic RPC proxy, caller-selected method, caller-selected wallet, arbitrary URL, debug endpoint, host Core route, or simulator credential path.
- HTTP exposes only liveness, readiness, and the aggregate `BootstrapCheckpointViewV1`. It exposes no private actor/output mapping, wallet operation, raw transaction, recovery, reset, or manifest route.
- The local operator gate alone performs bootstrap, explicit manifest recovery, private mode-`0600` export, stop, and exact labeled reset.
- The private manifest export had mode `0600`, path class `ignored-private-phase03`, SHA-256 `sha256:a65678c749fb357d0b75ec9ad77c3bbccbaa54514a8933ddd313e7a58e0f0559`, and no stdout disclosure.

Direct-RPC architecture tests admit only the general Core health path, the approved Phase 2 gate/probes, and the Phase 3 gateway/bootstrap implementation. No Phase 4 actor capability, wallet module, simulator, LLM, OpenRouter, economy, evaluator, or government runtime exists.

## Provisioning, wallets, and bootstrap result

- Scenario: `closed_supply_150m_v1`.
- Bootstrap policy: `closed_supply_bootstrap_v1`.
- Provisioning boundary: `gpg_symmetric_aes256_s2k_v1`.
- Actor provisioning: `deterministic_actor_roots_v1`.
- Geometry: `four_split_40_30_20_10_v1`.
- Physical output order: `actor_hmac_slot_permutation_v1`.
- Actor economic classification: `direct_actor_economic_v1`.
- Exactly two production Core wallets exist: technical mining and government treasury. Both are blank encrypted descriptor wallets and remain locked outside bounded operations.
- The fifteen actor roots and sixty actor private keys/descriptors are derived transiently from the unlocked synthetic test provisioning root. No actor descriptor is imported into either administrative wallet or any Phase 3 wallet.
- Core 30.3 rejects labels on these inactive single-key descriptor imports. The implementation therefore omits descriptor labels while preserving exact deterministic slots, canonical public descriptors, wallet fingerprints, addresses, and scripts. This API compatibility fact is not treated as a weaker ownership or isolation claim.

The sanitized checkpoint is:

| Property | Verified value |
| --- | --- |
| Checkpoint state | `SEALED` / `verified` |
| Manifest hash | `sha256:df843ebc1b3df9cb9e9d3108f5a7b989b428312dd3c51027348d843cb6ec6866` |
| Journal terminal hash | `sha256:629348a7ae837397370c9a98531a488a94d18fab0ec78e21b22c7518baf9225d` |
| Final height / best block | `102` / `4854c2fab04993beda9bdd86858d33f90fd7f124e170e3bd9003a74e4ec0b420` |
| First block time | height `1`, epoch `1767226200`, one coinbase |
| Final block time | height `102`, epoch `1767286800`, coinbase plus distribution |
| Behavioral measurement start | height `103`; block 103 absent at seal |
| Economic supply | `150,000,000` sats |
| Government | `14,000,000` sats in one economic UTXO |
| Direct actors | `136,000,000` sats in sixty economic UTXOs |
| Temporary/test / administrative holding | `0` / `0` sats |
| Economic UTXOs | `61` |
| Excluded technical change | `4,849,997,999` sats |
| Total issued subsidy | `510,000,000,000` sats |
| Total excluded technical value | `509,850,000,000` sats |

The sole distribution transaction is version `2`, locktime `0`, one explicit matured height-1 coinbase input of `5,000,000,000` sats at `vout 0`, final sequence `4294967295`, no replacement signaling, sixty-two outputs, `vsize=2001`, and fee `2001` sats for exactly 1 sat/vB. It confirmed once at height 102. Its txid is `394e0db3bae0489a66cb2fd830401531f519f2ba1fb1bab8430517a7e1ee9b6a`; its wtxid is `1cf1455077e4313dc547d197728da3859a4e1b769c6c875db3bf4cf646a34161`.

No common actor holding wallet/output, later allocation transaction, automatic coin selection, funding/send RPC, faucet, external injection, successor checkpoint, or administrative economic reserve exists.

## Idempotency, recovery, and Phase 4 handoff compatibility

Docker E2E coverage proved:

- two pristine disposable volumes with the same synthetic encrypted provisioning root/config/source/image produced byte-identical private manifests, chain, transaction, UTXOs, and journal identity;
- repeating bootstrap on a sealed state returned the same manifest with no Core, wallet, journal, manifest, or state mutation;
- normal stop/restart preserved the checkpoint;
- interruption during the 101-block maturity sequence recovered exactly after a Core restart;
- partially created administrative wallets, a prepared-unbroadcast transaction, the exact expected mempool transaction, and the exact confirmed transaction each recovered to the same sealed manifest;
- a conflicting spend, wrong block timestamp, extra block, unexpected wallet, altered/unencrypted required wallet, wrong provisioning root, corrupt manifest, and chain/manifest disagreement failed closed;
- a missing manifest did not auto-repair and regenerated byte-identically only through explicit recovery with the matching unlocked provisioning root;
- a corrupt manifest was quarantined rather than overwritten;
- disposable reset removed only the exact label-verified test project and preserved unrelated Docker resources, images, caches, and secrets;
- restart mock time is derived from the verified journal and atomically advanced by the isolated Core initializer, never decreased, without modifying the frozen Phase 2 image or mounting the Core volume into the gateway;
- transient Core txindex lag after generated blocks is handled by a bounded exact-height synchronization wait; wrong height/version/chain still fails immediately and persistent lag remains `txindex_not_ready`.

The Phase 4 compatibility fixture reconstructed four private descriptors for each of fifteen actors, imported them into fifteen fresh encrypted actor-specific test wallets with timestamp zero, rescanned the existing chain, and found exactly sixty matching actor outpoints. Technical, government, bootstrap-administrative, and non-matching actor wallet views were denied ownership. The fixture created no transaction or block and changed no mempool, chain tip, output geometry, fee, classification, or supply.

This is compatibility evidence only. No Phase 4 actor-wallet repository, capability middleware, owner UTXO API, signing/spending path, or production actor wallet was implemented.

## Phase 2 compatibility

The Phase 2 Core image remains byte-for-byte frozen. Its embedded historical health script intentionally asserts the Phase 2 height-zero/no-wallet baseline and therefore cannot serve as the general Phase 3 runtime health check. Compose overrides that image health check with version, regtest, chain, and synchronized-txindex readiness valid at any approved height; the Phase 2 gate separately retains and tests the exact height-zero, empty-wallet, empty-mempool baseline.

The Phase 2-only Compose environment supplies non-secret placeholders for Phase 3 interpolation variables while starting only Core and its Phase 2 probe. The complete Phase 2 lifecycle, authentication, secret-surface, reset, frozen-image, and fresh-baseline tests pass unchanged in meaning.

The fixed public RPC username `bitcoin_gateway` collides lexically with the reviewed Python namespace `bitcoin_village.bitcoin_gateway` and Compose volume `bitcoin_gateway_state`. The Phase 2 credential-surface regression removes only those two exact code/infrastructure tokens before scanning; the bare username anywhere else and all password, `rpcauth`, and cookie values remain forbidden.

## Validation gates

The final complete suite ran from a second exact export of `source_tree_oid`. Its source inventory was verified before adding copied ignored test support (`.tools/` caches/state and owner-only synthetic credentials) and Git metadata required by legacy Phase 2 Git gates. Those support paths were never image inputs. All project code under test came from the verified export, and all Docker tests used the final gateway image.

| Gate | Result |
| --- | --- |
| Complete exported-tree pytest | `369 passed in 633.45s; 0 failures; 0 errors; 0 skipped` |
| Phase 2 and Phase 3 Docker markers | `pass` |
| Same-root two-volume manifest equality | `pass` |
| Repeated sealed invocation / restart / partial-state recovery | `pass` |
| Conflict, timestamp, wallet, manifest, and chain fail-closed matrix | `pass` |
| Phase 4 reconstruction compatibility | `15 wallets; 60 matching outpoints; no chain/mempool mutation` |
| Package imports | `pass` |
| `pip check` | `pass` |
| Compose render/config and two-network isolation | `pass` |
| Core archive and Debian base offline verification | `pass` |
| Python base and wheel offline verification | `pass` |
| Two offline gateway builds and image/source/dependency inspection | `pass` |
| Gitleaks canary/repository/history/staged | `pass`; zero findings |
| Semantic private-key canary | `13 contexts; 78 findings; 6 kinds; plaintext absent` |
| Pre-commit | `pass` |
| `git diff --check` / cached | `pass` / `pass` |
| Frozen tree / runtime commit tree equality | `pass` |
| Docker doctor | Linux `amd64`; subnets available; Buildx `v0.31.1`; Compose `5.1.0` |

The gateway evidence record reports `secret_material_disclosed=false`. Image history/config/layers, Compose/container metadata, Docker logs, HTTP success/error bodies, gate state, journal/audit, manifest allowlists, Git, and pytest capture were checked for credentials, provisioning material, private descriptors, WIFs, extended private keys, passphrases, cookies, `rpcauth`, raw transaction private artifacts, and private actor/output mappings as applicable.

## Review boundary and limitations

Phase 3 supports the reviewed Linux/POSIX, Docker BuildKit/Compose, GnuPG, native `amd64`/`arm64`, Core `30.3`, Python `3.12.13`, P2WPKH-only regtest boundary. It trusts the local Docker daemon and exact frozen supply-chain artifacts. The private manifest and encrypted provisioning artifact remain operator/researcher-private ignored state; intentional persistent development data is preserved by default.

Phase 3 implements administrative bootstrap signing and mining only. It does not implement ordinary actor signing, transaction choice, wallet ownership APIs, the simulator, economy, LLM integration, cognition, government, evaluator, administrator, experiments, mainnet/testnet/signet, P2TR, RBF, CPFP, or Core 31.x equivalence.

Phase 3 implementation — `READY_FOR_REVIEW`.

Phase 4 implementation — `NOT_STARTED`.

## Explicit user approval — 2026-07-27

Jaume explicitly approved the complete Phase 3 implementation after independent review at commit `c11a827dad56b4609751541905a7aeed44a8ead3`. The Phase 3 plan and implementation are now `APPROVED`.

All earlier `READY_FOR_REVIEW` and non-self-approval statements above are retained as dated implementation evidence. This approval does not alter or remove the source, build, bootstrap, recovery, security, compatibility, limitation, or validation record.

The review accepted two non-blocking robustness observations for the local trusted-operator threat model: a future exclusive bootstrap/recovery process lock could guard against accidental concurrent invocation, and future stricter local path validation could add defensive robustness. Neither is required for Phase 3 approval, and neither is implemented or opened as a Phase 4 task here.

At this approval boundary, Phase 4 implementation remains `NOT_STARTED` and its phase-specific plan has not yet been prepared.
