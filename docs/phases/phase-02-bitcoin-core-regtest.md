# Phase 2 Plan — Dockerized Bitcoin Core 30.3 Regtest Foundation

- Plan status: `APPROVED`
- Implementation status: `APPROVED`
- Canonical architecture: `IMPLEMENTATION_PHASES.md`
- Preceding implementation phases: Phase 0 `APPROVED`; Phase 1 `APPROVED`
- Baseline Bitcoin Core release: `30.3`
- Supported implementation platform: Linux, Python 3.12, Docker Engine with BuildKit, Docker Compose v2, and enforceable POSIX ownership/mode semantics
- Planning boundary: no Bitcoin Core artifact, builder key, base image, Docker image, RPC credential, container, network, or volume is acquired, generated, built, or started by this planning run

## 1. Objective and rationale

Phase 2 establishes one reproducible, isolated, version-pinned Bitcoin Core 30.3 regtest service through Docker Compose. It creates only the chain infrastructure required by later phases: verified Core acquisition, a deterministic local image, private RPC networking, authenticated readiness checks, persistent and disposable data-volume lifecycles, and a deterministic mock-time control surface.

This phase deliberately stops before the Bitcoin gateway, wallets, mining bootstrap, village supply, transaction construction, simulator engine, or any economic behavior. Keeping those concerns out of Phase 2 makes the Core image, configuration, authentication boundary, and lifecycle independently reviewable before any signing-capable or economically meaningful state exists.

Bitcoin Core 30.3 remains the baseline because Bitcoin Core 31.0 replaces ancestor/descendant mempool limits with cluster-based policy and changes transaction ordering, replacement, relay, and eviction behavior. Core 31.x is therefore a later named comparison condition, not a silent dependency upgrade.

## 2. Dependencies, assumptions, and approval gates

- Phase 0, the Phase 1 plan, and the complete Phase 1 implementation through commit `63b134d` are explicitly approved.
- This Phase 2 plan must be explicitly approved before any Phase 2 implementation file is created or modified.
- Phase 2 implementation remains `NOT_STARTED`; preparing this plan does not authorize Docker access, artifact acquisition, credential generation, a build, or a service start.
- The implementation environment must provide a working Docker daemon, Docker BuildKit/buildx, and Docker Compose v2. The implementation must run the doctor gate before acquiring an artifact or changing implementation files. A missing or inaccessible daemon is a hard, sanitized failure, not a skip.
- Python remains `>=3.12,<3.13`. The artifact, credential, orchestration, and validation helpers use only the Python standard library plus the existing Phase 1 package; no Python dependency is added.
- Host credential files remain subject to Phase 1's Linux/POSIX contract: the current user owns `secrets/` at mode `0700`, each credential file is a single-link regular file at mode `0600`, and no path component is a symlink.
- Only Linux `amd64` and Linux `arm64` are supported in Phase 2. Unsupported architectures fail before network access or build context creation.
- No Docker daemon access is required or attempted during this planning run. It is an implementation-time precondition recorded in the future evidence.
- The implementation may contact only the pinned official Bitcoin Core, pinned Bitcoin Core builder-key, and Docker Official Image sources described below during acquisition. After the verified Core archive and base image are cached, all tests and rebuilds must succeed without Internet access.

## 3. Locked acquisition and supply-chain decisions

### 3.1 Bitcoin Core release inputs

The only accepted Bitcoin Core release is the final `30.3` release under the official project directory:

- Release directory: `https://bitcoincore.org/bin/bitcoin-core-30.3/`
- Checksum manifest: `https://bitcoincore.org/bin/bitcoin-core-30.3/SHA256SUMS`
- Detached signature bundle: `https://bitcoincore.org/bin/bitcoin-core-30.3/SHA256SUMS.asc`
- Upstream verification guidance pinned to the release tag: `https://github.com/bitcoin/bitcoin/blob/v30.3/contrib/verify-binaries/README.md`

The architecture map is closed and exact:

| Docker/host architecture | Official archive | Required SHA-256 from official `SHA256SUMS` |
| --- | --- | --- |
| `amd64`, host `x86_64` | `bitcoin-30.3-x86_64-linux-gnu.tar.gz` | `4753cd70416c629a2090503e8545a3c05e94a0f5037f8fb97b4c35c6e1afee0e` |
| `arm64`, host `aarch64` | `bitcoin-30.3-aarch64-linux-gnu.tar.gz` | `a4687d825d8afa62b7b04dd6f3e53ac6bb1d12d8377979c27423c6746eca52f2` |

The acquisition helper hard-codes this table and the official URLs. It accepts no caller-supplied mirror, archive name, version, checksum, redirect host, or arbitrary URL. HTTPS redirects outside `bitcoincore.org` fail closed. Release candidates, debug archives, source archives, other architectures, and any version other than final 30.3 are rejected.

### 3.2 Signature policy and builder keys

Checksum matching alone is insufficient. The implementation verifies `SHA256SUMS.asc` over the exact downloaded `SHA256SUMS` with three independent frequent-builder keys copied verbatim from the Bitcoin Core `guix.sigs` repository at commit:

`11fb5156a16f27d71b61d18e23c5ffeb29cc6ee1`

The pinned key source is `https://github.com/bitcoin-core/guix.sigs/tree/11fb5156a16f27d71b61d18e23c5ffeb29cc6ee1/builder-keys`; acquisition accepts only the three exact `builder-keys/<name>.gpg` blobs at that commit and records each blob URL and SHA-256 before the files become tracked inputs.

The tracked key files and required fingerprints are:

| Tracked key file | Required primary fingerprint | Accepted signing fingerprint for 30.3 |
| --- | --- | --- |
| `docker/bitcoin-core/trusted-builders/achow101.gpg` | `152812300785C96444D3334D17565732E08E5E41` | `152812300785C96444D3334D17565732E08E5E41` |
| `docker/bitcoin-core/trusted-builders/fanquake.gpg` | `E777299FC265DD04793070EB944D35F9AC3DB76A` | `CFB16E21C950F67FA95E558F2EEB9F5CC09526C1` |
| `docker/bitcoin-core/trusted-builders/Sjors.gpg` | `ED9BDF7AD6A55E232E84524257FF9BDBCC301009` | `ED9BDF7AD6A55E232E84524257FF9BDBCC301009` |

`gpgv --status-fd` must report a valid signature for all three required identities. A normal process exit with only one valid signature is not accepted. Missing, expired-at-release, revoked, wrong-fingerprint, malformed, or unrecognized required key material fails before the archive hash is trusted. Key fingerprints are recomputed from the tracked key bytes during every acquisition and offline verification; filenames alone carry no trust.

The future evidence records the `guix.sigs` commit, tracked key-file hashes, primary/signing fingerprints, signature creation times, the three valid-signature results, and the manifest hash. It never records credential material.

### 3.3 Base image pin

The runtime base is the Docker Official Image `debian:bookworm-20260713-slim` (Debian 12.15), pinned by the immutable multi-platform digest:

`debian:bookworm-20260713-slim@sha256:7b140f374b289a7c2befc338f42ebe6441b7ea838a042bbd5acbfca6ec875818`

The implementation records and validates the platform resolutions observed at planning time:

| Platform | Expected platform manifest digest |
| --- | --- |
| `linux/amd64` | `sha256:63a496b5d3b99214b39f5ed70eb71a61e590a77979c79cbee4faf991f8c0783e` |
| `linux/arm64/v8` | `sha256:9b67294679b30e5d6ab257b40594feeb4a4b81f7fcf4131f4decf0d6a212a9b0` |

The Dockerfile uses the dated tag plus digest, never `latest`, an unpinned Debian tag, Ubuntu, Alpine, or a Bitcoin Core image published by a third party. A changed base digest requires an explicit plan amendment and review. It must not be silently refreshed for security or convenience.

### 3.4 Deterministic and offline-capable build

- The verified archive, manifests, signature bundle, and prepared two-binary build context live only under ignored `.tools/bitcoin-core/30.3/`.
- The prepared context contains only `bitcoind`, `bitcoin-cli`, and non-secret acquisition metadata. It is produced by path-safe extraction that rejects absolute paths, `..`, links, devices, duplicate members, unexpected ownership modes, missing binaries, and extra selected binaries.
- `.dockerignore` starts from `**` and allowlists only `docker/bitcoin-core/**` plus the architecture-specific prepared context. `secrets/`, `.env*`, the repository history, tests, docs, caches outside the selected context, and run artifacts never enter the Docker build context.
- The Dockerfile performs no `apt`, `curl`, `wget`, package-manager, Git, DNS, or remote `ADD`. It copies the previously verified binaries into the pinned base.
- The build uses BuildKit with `--network=none`, an explicit `--platform`, a fixed `SOURCE_DATE_EPOCH`, and provenance/SBOM settings held constant. Dynamic build timestamps and host paths are prohibited from labels.
- Two clean builds from identical inputs must produce the same image ID/content digest. If they do not, Phase 2 remains blocked and the future evidence records the sanitized mismatch.
- The final locally built image ID and, when exported as an OCI layout, its manifest digest are recorded in Phase 2 evidence and later run manifests. A tag alone is never accepted as identity.

## 4. Exact Phase 2 implementation files

### 4.1 Files to create during implementation

- `.dockerignore`
- `compose.yaml`
- `docker/bitcoin-core/Dockerfile`
- `docker/bitcoin-core/bitcoin.conf`
- `docker/bitcoin-core/entrypoint.sh`
- `docker/bitcoin-core/init-data-dir.sh`
- `docker/bitcoin-core/healthcheck.sh`
- `docker/bitcoin-core/mocktime-control.sh`
- `docker/bitcoin-core/rpc-probe.sh`
- `docker/bitcoin-core/mocktime.initial`
- `docker/bitcoin-core/trusted-builders/README.md`
- `docker/bitcoin-core/trusted-builders/achow101.gpg`
- `docker/bitcoin-core/trusted-builders/fanquake.gpg`
- `docker/bitcoin-core/trusted-builders/Sjors.gpg`
- `scripts/bitcoin_core_artifact.py`
- `scripts/bitcoin_core_credentials.py`
- `scripts/phase02_core_gate.py`
- `tests/unit/test_bitcoin_core_artifact.py`
- `tests/unit/test_bitcoin_core_credentials.py`
- `tests/unit/test_phase02_core_gate.py`
- `tests/integration/test_bitcoin_core_compose.py`
- `tests/security/test_bitcoin_core_isolation.py`
- `docs/evidence/phase-02.md`, created only at the end of an approved implementation run

### 4.2 Files to modify during implementation

- `pyproject.toml`, only to register the `phase2_docker` pytest marker; no dependency changes
- `README.md`, only for the implemented Core development/validation commands and current phase status
- `PROGRESS.md`, for Phase 2 implementation chronology and gate status
- `IMPLEMENTATION_PHASES.md`, for the Phase 2 implementation status only

No requirement input or lock file changes. No package under `src/bitcoin_village/` changes except that the new scripts may import the existing Phase 1 credential and redaction interfaces. `docs/evidence/phase-02.md` must not exist before implementation produces real evidence.

### 4.3 Ignored implementation-time artifacts

- `.tools/bitcoin-core/30.3/` for downloaded manifests, signature bundle, official archive, verified keyring state, extracted binaries, prepared context, build metadata, OCI export, and image-digest records
- `.tools/phase-02/compose.env` for explicit non-secret host UID/GID and selected architecture values
- `secrets/bitcoin-gateway.env` for raw RPC client credentials
- `secrets/bitcoin-core-rpcauth.conf` for the Core-side salted verifier
- Compose-namespaced Core data volumes and disposable test volumes

No ignored user secret is inspected during planning, staged, added to a build context, or included in evidence.

## 5. Docker image contract

`docker/bitcoin-core/Dockerfile` must implement this closed contract:

- Base image exactly as pinned in Section 3.3.
- Required BuildKit automatic argument `TARGETARCH`; accept only `amd64` or `arm64` and fail for an empty/other value.
- Copy only the corresponding verified `bitcoind` and `bitcoin-cli` from `.tools/bitcoin-core/30.3/linux-${TARGETARCH}/bin/`.
- Copy only the tracked configuration and five reviewed shell helpers listed above.
- Set deterministic OCI labels for source URL, Core version `30.3`, official archive SHA-256, base digest, and project component. Do not add a build-time date, host, username, Git dirty state, or secret-derived value.
- Create `/var/lib/bitcoin`, `/run/bitcoin`, and `/home/bitcoin` in the image for numeric fallback UID/GID `10001:10001`; the Compose data-volume initializer changes the mounted volume to the explicit host UID/GID before normal startup.
- Default to numeric non-root `USER 10001:10001`; Compose overrides it only with the explicitly generated current host UID/GID so owner-only mounted files remain readable.
- Set the reviewed `entrypoint.sh` as the exec-form entrypoint and run `bitcoind` in the foreground.
- Do not declare `EXPOSE`; Compose has no `ports` mapping. Internal RPC reachability is defined solely by the private Compose network.
- Do not include a shell package installer, compiler, GPG, curl, Python, wallet data, archive, checksum manifest, builder key, raw credential, verifier, cookie, or build cache in the final image.
- Run with a read-only root filesystem, all Linux capabilities dropped, `no-new-privileges`, a bounded PID limit, and writable mounts only for the Core data volume plus explicit tmpfs paths.

The implementation tests `bitcoind --version` and `bitcoin-cli --version` inside the image and requires the exact release string `v30.3.0`. RPC `getnetworkinfo.version` must equal `300300`, and `subversion` must equal `/Satoshi:30.3.0/`. Any mismatch fails before a research volume can be used.

## 6. Compose topology and network isolation

### 6.1 Services

`compose.yaml` defines exactly these Phase 2 services:

1. `bitcoin-core-init`: one-shot, root-only data-volume ownership initializer. It has `network_mode: none`, mounts only the selected Core data volume, validates numeric `BVS_UID`/`BVS_GID`, changes ownership only at `/var/lib/bitcoin`, creates the initial mock-time marker only when absent, and exits. It does not read credentials or start Core.
2. `bitcoin-core`: the normal non-root Core 30.3 service. It depends on successful init completion, mounts the persistent data volume and only the Core-side `rpcauth` secret, attaches only to `bitcoin_rpc`, and owns the health check.
3. `bitcoin-core-probe`: a `phase2-test` profile service using the same verified image and static test address. It mounts only `secrets/bitcoin-gateway.env`, creates a temporary mode-`0600` client config in tmpfs, performs authorized/negative RPC probes, deletes that config, and exits. It is validation infrastructure, not the future gateway and exposes no API.

There is no simulator, `bitcoin-gateway`, wallet, miner, database, OpenRouter, analysis, or convenience-shell service in Phase 2.

### 6.2 Internal network

The only network is:

```text
bitcoin_rpc: 172.30.30.0/29, internal=true
  172.30.30.2  bitcoin-core
  172.30.30.3  reserved for the future bitcoin-gateway
  172.30.30.4  bitcoin-core-probe, phase2-test profile only
  172.30.30.5  one-off wrong-source probe during an isolated test only
```

The doctor gate detects an existing Docker network/subnet collision and fails before `compose up`; it never silently selects another subnet. The Compose project name is always explicit. No network uses `external: true`, a host network, the default bridge, or a user-supplied external name.

`bitcoin-core` has no `ports`, `network_mode: host`, host PID namespace, privileged mode, Docker socket, or second network. RPC port `18443/tcp` is reachable only inside `bitcoin_rpc`. P2P port `18444` is neither listened on nor published. Docker network inspection must report `Internal=true`, and container inspection must show no host port bindings.

The future Phase 3 `bitcoin-gateway` will occupy the reserved `.3` address, mount only `secrets/bitcoin-gateway.env`, load it through Phase 1's explicit gateway loader, and connect to `http://bitcoin-core:18443` on `bitcoin_rpc`. Phase 2 reserves that route and Core allowlist entry but does not create the gateway service, API, client code, or wallet capability.

## 7. Bitcoin Core 30.3 configuration contract

`docker/bitcoin-core/bitcoin.conf` is tracked, contains no credential, and selects only regtest. Its effective settings are:

```text
regtest=1
server=1
txindex=1
disablewallet=0
listen=0
discover=0
dnsseed=0
fixedseeds=0
listenonion=0
natpmp=0
networkactive=0
printtoconsole=1
logips=0
shrinkdebugfile=1
rpccookieperms=owner
includeconf=/run/secrets/bitcoin-core-rpcauth.conf

[regtest]
rpcbind=0.0.0.0:18443
rpcallowip=127.0.0.1/32
rpcallowip=172.30.30.3/32
rpcallowip=172.30.30.4/32
```

Core 30 removed the `upnp` option, so adding `upnp=0` would be an invalid configuration. Phase 2 proves UPnP is unavailable by the exact Core version gate and the absence of `-upnp` from `bitcoind -help`; it explicitly disables the remaining automatic port-mapping mechanism with `natpmp=0`. `listen=0`, `networkactive=0`, `discover=0`, `dnsseed=0`, `fixedseeds=0`, and the internal network jointly prevent P2P listening, automatic discovery, and outbound peer activity.

Wallet RPC functionality remains compiled and enabled with `disablewallet=0`, but no wallet is created, loaded, named, or mounted. A fresh disposable Phase 2 volume must report an empty `listwallets` result and no wallet directory entries.

The following policy or capacity keys must be absent so Core 30.3 defaults remain the experimental baseline:

- `blockmaxweight`, `blockmintxfee`, and any block-size reduction;
- `maxmempool`, `mempoolexpiry`, `minrelaytxfee`, `incrementalrelayfee`, and `dustrelayfee`;
- `limitancestorcount`, `limitancestorsize`, `limitdescendantcount`, and `limitdescendantsize`;
- `acceptnonstdtxn`, `bytespersigop`, `datacarrier`, `datacarriersize`, `permitbaremultisig`, and `fullrbf`;
- any artificial traffic, fee pressure, congestion, automatic transaction submission, or automatic mining option.

The validation gate parses the tracked config to reject those overrides, records `getmempoolinfo` on an empty mempool, and requires `getblocktemplate` to expose the default `4,000,000` weight limit. No Phase 2 test changes policy to make a test easier.

Logging is limited to ordinary startup, shutdown, chain, and error information on stdout/stderr for Docker collection. RPC debug logging, HTTP bodies, authorization headers, configuration contents, environment dumps, shell tracing, and credential-file lines are forbidden. Entrypoint, health, probe, and orchestration failures emit fixed machine codes and discard raw secret-bearing subprocess output.

## 8. Authentication and Phase 1 secret boundary

### 8.1 Credential generation

`scripts/bitcoin_core_credentials.py init` is the only supported generator. It takes an output directory path but no username, password, salt, or secret value on the command line. It:

1. requires the Phase 1 Linux/POSIX platform contract;
2. creates or verifies `secrets/` as current-user-owned mode `0700` with no symlink component;
3. refuses to overwrite either output file;
4. uses fixed non-sensitive RPC username `bitcoin_gateway`, a `secrets.token_urlsafe(32)` password, and a 16-byte hexadecimal salt;
5. computes the canonical Core verifier as `HMAC-SHA256(key=salt UTF-8, message=password UTF-8)`;
6. atomically writes `secrets/bitcoin-gateway.env` at mode `0600` with exactly `BITCOIN_CORE_RPC_USER` and `BITCOIN_CORE_RPC_PASSWORD`;
7. atomically writes `secrets/bitcoin-core-rpcauth.conf` at mode `0600` with exactly one `rpcauth=<user>:<salt>$<hmac>` line;
8. loads the gateway file through Phase 1 `load_bitcoin_gateway_credentials` as a post-write check; and
9. returns only a fixed success code. It never prints, logs, hashes for display, accepts via argv, or returns either raw value or verifier.

Unit tests use temporary synthetic credentials and a deterministic injected randomness provider. The implementation run creates real fictitious-regtest RPC credentials only after plan approval and never during this planning run.

### 8.2 Runtime use

- Compose mounts `bitcoin-core-rpcauth.conf` read-only only into `bitcoin-core` at `/run/secrets/bitcoin-core-rpcauth.conf`.
- Compose mounts `bitcoin-gateway.env` read-only only into the opt-in test probe in Phase 2. The later gateway will receive it in Phase 3.
- The explicit non-secret `.tools/phase-02/compose.env` supplies only `BVS_UID`, `BVS_GID`, selected architecture, and image tag. Credentials never enter Compose interpolation or environment variables.
- Core and the probe run as the same numeric current-user UID/GID that owns the host mode-`0600` files. The root init service never mounts a secret.
- The in-container health check authenticates through Core's owner-only cookie in the private data directory, not through raw RPC credentials.
- The probe writes raw client values only to a tmpfs file, invokes `bitcoin-cli` with the non-secret path to that file, and removes it. Neither username nor password appears in argv, environment, image layers, Compose-rendered output, or container configuration.

Positive, empty-auth, and wrong-password probes must return their expected statuses without emitting server bodies or credential values. Image history, image inspection, rendered Compose, all container inspections, Docker logs, pytest capture, orchestration output, and future evidence are scanned against the generated values and the complete `rpcauth` line. A match fails Phase 2.

## 9. Data volume and lifecycle contract

### 9.1 Persistent development volume

The logical Compose volume is `bitcoin_core_data`. Development commands use the explicit project name `bvs-p2-dev`, producing a namespaced persistent volume such as `bvs-p2-dev_bitcoin_core_data`. A normal `stop`, `down` without `--volumes`, rebuild, or container replacement preserves it.

The default lifecycle is:

1. doctor and configuration validation;
2. one-shot ownership initialization;
3. foreground Core start;
4. authenticated health transition;
5. work or validation;
6. authenticated `bitcoin-cli stop` through the local cookie;
7. bounded wait for clean exit; and
8. `docker compose down` without volume deletion.

Docker stop escalation to `SIGKILL`, an unclean Core exit, or a health timeout is a failure recorded before any retry.

### 9.2 Disposable test volumes

Every integration/security test uses a unique project name beginning `bvs-p2-test-`. The gate records the exact project name and expected Compose labels before creating resources. Cleanup may issue `down --volumes --remove-orphans` only after verifying that prefix and labels. It then proves the exact project containers, network, and volumes are absent.

A lifecycle test creates an unrelated sentinel volume with a different project label/name, resets the disposable Phase 2 project, and proves the sentinel remains. The test removes its own sentinel explicitly at completion. No wildcard, Docker-system prune, builder prune, global network prune, or unresolved variable is permitted.

### 9.3 Reset and recovery

- `phase02_core_gate.py reset-test` accepts only `bvs-p2-test-*` and requires the exact project name repeated as confirmation.
- `phase02_core_gate.py reset-dev` accepts only `bvs-p2-dev`, requires `--confirm bvs-p2-dev`, prints the exact container/network/volume names, and requires a separate explicit human invocation. Tests never call it on the persistent development volume.
- No reset command reads, removes, chmods, overwrites, or follows anything under ignored `secrets/`.
- A failed or interrupted archive download leaves only a `.part` file under the exact cache directory; the acquisition helper can remove that file and retry after re-verification.
- A failed build may remove only the exact Phase 2 temporary tag/OCI output. It never prunes global build cache or another image.
- A corrupt or interrupted persistent Core volume is stopped and preserved. Automatic deletion, `reindex`, or repair is forbidden. Recovery uses a new explicitly named volume or an explicitly approved `-reindex` diagnostic after evidence is captured.
- Disposable test corruption is recovered only by verified removal of that exact test project and recreation from the cached verified image.

Production-like future research runs use their own explicit project/run names and persistent volumes. They never reuse disposable test names or the development reset path.

## 10. Authenticated health and readiness

`docker/bitcoin-core/healthcheck.sh` authenticates with Core's local owner-only cookie and emits no RPC JSON. It fails with one fixed code for each condition and verifies all of the following:

- `bitcoin-cli` can complete an authenticated RPC within the bounded wait;
- `bitcoind --version` is exactly `v30.3.0`;
- `getnetworkinfo.version` is `300300` and `subversion` is `/Satoshi:30.3.0/`;
- `getblockchaininfo.chain` is exactly `regtest`;
- the fresh Phase 2 baseline height is exactly `0` and the best block is the regtest genesis block;
- `getindexinfo txindex` exists, is synchronized, and reports height `0` on the fresh baseline;
- `listwallets` is empty while wallet RPC functionality is available;
- the service is not in an entrypoint/startup-only state and is ready for later authenticated Compose clients; and
- no command output, cookie, RPC value, verifier, raw credential, or secret-derived value reaches health output.

The height-zero and empty-wallet assertions are Phase 2 baseline checks. Phase 3 must explicitly revise the health contract when it creates its administrative wallets and mines bootstrap blocks; Phase 2 must not preempt that change.

## 11. Deterministic mock-time contract

The initial Phase 2 epoch is exactly:

`1767225600` (`2026-01-01T00:00:00Z`)

`docker/bitcoin-core/mocktime.initial` contains only that decimal value and newline. On a new data volume, the init service atomically creates private marker `/var/lib/bitcoin/.bvs-mocktime` with the same value. The entrypoint validates the marker as a bounded Unix timestamp and starts Core with `-mocktime=<marker>`; the value is non-secret and may appear in process arguments.

`mocktime-control.sh set <epoch>` is the only Phase 2 mutation interface. It:

- authenticates locally through the cookie;
- rejects malformed, zero, negative, excessive, or decreasing values;
- permits the same value to be reapplied after restart;
- calls the regtest-only `setmocktime` RPC;
- calls `getblocktemplate` with the required SegWit rule and verifies `curtime` equals the requested epoch without generating a block; and
- atomically updates the marker only after the RPC and verification succeed.

No automatic clock increment, simulation day, mining loop, scheduler, or engine behavior is implemented. Later engine/gateway work must map each recorded simulation timestamp to this monotonic interface before any time-sensitive RPC or mining action.

The Phase 2 test sets a later epoch, verifies `getblocktemplate.curtime`, performs a clean restart, verifies the persisted marker is reapplied, and proves the same template timestamp. It also proves a lower epoch is rejected without changing Core time or the marker. No test creates an address, wallet, block, coinbase, or economic UTXO.

## 12. Compatibility boundary

- Core `30.3` is an experimental input, not a loose minimum version.
- The binary, image label, RPC integer/subversion, archive checksum, and run-manifest checks all fail if the running release differs.
- Core 31.x must not be substituted even if it is newer or supported. Its cluster mempool removes the previous ancestor/descendant size/count enforcement and introduces cluster count/size limits and different ordering/replacement behavior, which can change later zero-confirmation and transaction-chain results.
- A later Core 31.x comparison must use a separate reviewed plan, image, manifests, volumes, condition identifier, and results. It must never reuse a 30.3 baseline volume in place.
- Dependency automation may report a newer Core or Debian digest, but no automation may edit the baseline pin or rebuild an existing condition silently.

Primary compatibility references:

- Core 30.3 release artifacts: `https://bitcoincore.org/bin/bitcoin-core-30.3/`
- Core 31.0 cluster-mempool release notes: `https://github.com/bitcoin/bitcoin/blob/v31.0/doc/release-notes/release-notes-31.0.md`
- Core 30 RPC reference: `https://bitcoincore.org/en/doc/30.0.0/rpc/`
- Docker digest-pinning guidance: `https://docs.docker.com/build/building/best-practices/#pin-base-image-versions`
- Compose internal networking: `https://docs.docker.com/compose/how-tos/networking/`

## 13. Public helper interfaces, data schemas, RPC calls, and exact command flow

### 13.1 Helper command surface

The scripts expose only these reviewed interfaces:

```text
bitcoin_core_artifact.py acquire --architecture amd64|arm64 --cache-root .tools/bitcoin-core
bitcoin_core_artifact.py verify-offline --architecture amd64|arm64 --cache-root .tools/bitcoin-core
bitcoin_core_artifact.py prepare-context --architecture amd64|arm64 --cache-root .tools/bitcoin-core

bitcoin_core_credentials.py init --secrets-dir secrets
bitcoin_core_credentials.py verify --secrets-dir secrets

phase02_core_gate.py doctor
phase02_core_gate.py render --project-name <name>
phase02_core_gate.py build --architecture amd64|arm64
phase02_core_gate.py up --project-name <name>
phase02_core_gate.py wait-healthy --project-name <name>
phase02_core_gate.py verify --project-name <name>
phase02_core_gate.py set-mocktime --project-name <name> --epoch <unix-seconds>
phase02_core_gate.py stop --project-name <name>
phase02_core_gate.py reset-test --project-name <bvs-p2-test-...> --confirm <same>
phase02_core_gate.py reset-dev --project-name bvs-p2-dev --confirm bvs-p2-dev
phase02_core_gate.py evidence --project-name <name> --output .tools/phase-02/evidence.json
```

Every helper resolves the repository root, rejects paths outside it, invokes subprocesses with argument arrays and `shell=False`, uses bounded timeouts, sanitizes output through Phase 1 controls, and never accepts a credential value or arbitrary Docker resource name. `doctor`, `render`, `verify-offline`, unit tests, and documentation checks do not require Internet access. Docker-dependent operations fail with stable code `docker_daemon_unavailable` when the daemon cannot be reached.

### 13.2 Machine-readable result and evidence schemas

Artifact and gate commands emit exactly one sanitized JSON object on stdout and use a nonzero process exit for failure. `bitcoin_core_credentials.py init` and `verify` are deliberately silent and communicate only through their exit status so credential-derived data cannot enter a structured result. The common non-secret command result is `Phase02ResultV1`:

```text
{
  "schema_version": "phase02-result-v1",
  "operation": "<closed command name>",
  "status": "ok|error",
  "code": "<stable lowercase ASCII code>",
  "project_name": "<validated Compose project name or null>",
  "architecture": "amd64|arm64|null",
  "details": {"<operation-specific allowlisted key>": "<non-secret scalar/list>"}
}
```

Unknown detail keys, raw subprocess output, authorization responses, environment values, cookies, credential paths supplied by an attacker, and unbounded text are never serialized. Digests use lowercase hexadecimal, Unix times use bounded decimal integers, names come from closed validators, and test assertions consume codes/typed fields rather than matching free-form messages.

The implementation-time `.tools/phase-02/evidence.json` uses `Phase02EvidenceV1` with these exact top-level keys: `schema_version`, `plan`, `git`, `host`, `docker`, `bitcoin_core`, `base_image`, `build`, `compose`, `health`, `policy`, `authentication`, `mocktime`, `lifecycle`, `security`, and `validation`. `schema_version` is `phase02-evidence-v1`; every other value is an object with typed booleans, integer timestamps/counts, closed result codes, names, versions, and digests described in Section 19. Arbitrary command output and secret-derived values are prohibited. The reviewed Markdown evidence is rendered from this file with a fixed allowlist, then both forms are scanned before either is accepted.

### 13.3 Allowed RPC surface and service address

The sole service address is internal Compose DNS name `bitcoin-core:18443`; no host or public endpoint exists. Health and verification may call only `getnetworkinfo`, `getblockchaininfo`, `getindexinfo`, `listwallets`, `getmempoolinfo`, and `getblocktemplate` with request parameter `{"rules":["segwit"]}`. Deterministic time may additionally call regtest-only `setmocktime`, and clean lifecycle control may call `stop`. Local health/time/shutdown calls use the owner-only cookie; the opt-in probe uses its temporary file-backed client configuration solely to prove positive and negative authentication.

Phase 2 must not call wallet-creation/loading, address, descriptor, mining, block-generation, raw-transaction, PSBT, signing, finalization, broadcast, or mempool-submission RPCs. The reserved future gateway route `bitcoin-gateway` at `.3` is only a documented network/RPC allowlist slot; it exposes no Phase 2 service or API.

### 13.4 Approved implementation command order

The approved implementation command order is:

```text
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py doctor
PYTHONPATH=src .venv/bin/python scripts/bitcoin_core_artifact.py acquire --architecture <native> --cache-root .tools/bitcoin-core
PYTHONPATH=src .venv/bin/python scripts/bitcoin_core_artifact.py verify-offline --architecture <native> --cache-root .tools/bitcoin-core
PYTHONPATH=src .venv/bin/python scripts/bitcoin_core_artifact.py prepare-context --architecture <native> --cache-root .tools/bitcoin-core
PYTHONPATH=src .venv/bin/python scripts/bitcoin_core_credentials.py init --secrets-dir secrets
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py render --project-name bvs-p2-dev
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py build --architecture <native>
PYTHONPATH=src .venv/bin/python -m pytest -q
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py up --project-name bvs-p2-dev
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py wait-healthy --project-name bvs-p2-dev
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py verify --project-name bvs-p2-dev
PYTHONPATH=src .venv/bin/python scripts/phase02_core_gate.py stop --project-name bvs-p2-dev
```

The implementation must demonstrate offline verification and a clean rebuild after acquisition by disabling network access for the build and tests. Artifact acquisition is not repeated inside Docker or pytest.

## 14. Exact ordered implementation tasks

1. Reconfirm this plan is `APPROVED`, Phase 1 implementation is `APPROVED`, Phase 2 is `NOT_STARTED`, the nested tree is clean, and no Phase 3 file is authorized.
2. Run the Docker doctor gate and record Docker Engine, client, BuildKit/buildx, Compose, OS, kernel, and architecture. Stop with `docker_daemon_unavailable` if access fails.
3. Add the three pinned builder key files and metadata README; verify their bytes resolve to the exact primary/signing fingerprints before using them.
4. Implement `bitcoin_core_artifact.py` with the closed source/checksum table, bounded atomic acquisition, three-signature policy, offline re-verification, safe extraction, and prepared build context.
5. Add artifact unit tests using temporary synthetic manifests, keys/signatures or mocked verifier status, archives, architecture mappings, redirects, corruption, path traversal, links, extra members, interrupted downloads, and offline cache reuse. Unit tests must not contact a network.
6. Implement the silent atomic `rpcauth` credential generator and its Phase 1 post-write validation; add permission, overwrite, output-leak, algorithm-vector, and failure tests using temporary synthetic values only.
7. Add `.dockerignore`, the pinned Dockerfile, static Core configuration, initial epoch, init/entrypoint/health/mocktime/probe helpers, and exact non-root/read-only runtime controls.
8. Add `compose.yaml` with only the init, Core, and opt-in test-probe services; the internal static network; the namespaced data volume; fixed secret mounts; no host ports; and no external network/resource.
9. Implement `phase02_core_gate.py` doctor, render, build, lifecycle, verification, time, reset, and evidence interfaces with exact project-name and resource-label safeguards.
10. Register only the `phase2_docker` pytest marker, add unit/integration/security tests, and prove Docker absence is a hard diagnostic failure rather than a silent skip.
11. Acquire and verify the native official Core artifact, prepare the context, pull the exact base digest, build twice, and record identical image identities. Do not acquire/build another architecture unless the available builder can genuinely execute and validate it.
12. Generate ignored local regtest RPC credentials without printing them; validate owner/mode/link/path constraints and prove both files remain ignored.
13. Render Compose with explicit non-secret UID/GID inputs; scan the rendered result and image/build context before any service start.
14. Start a unique disposable project and execute the full authenticated health, version, chain, policy, isolation, negative-auth, time, restart, clean-shutdown, reset, and no-wallet/no-bootstrap matrix.
15. Start and stop the persistent `bvs-p2-dev` project without deleting its volume; prove state continuity and separation from disposable projects.
16. Run package import, complete pytest, artifact offline verification, Compose validation, Gitleaks canary/repository/history/staged gates, pre-commit, documentation consistency, `git diff --check`, exact changed-path inspection, and nested Git status.
17. Create `docs/evidence/phase-02.md` from sanitized real results, update only the project-local current-status docs, set implementation to `READY_FOR_REVIEW`, stage exactly the approved Phase 2 paths, inspect them, and stop. Do not begin Phase 3 or push.

## 15. Test plan

### 15.1 Unit tests

- Accept exactly `amd64`/`x86_64` and `arm64`/`aarch64`; map them to the exact archive names/checksums; reject every other architecture before I/O.
- Reject a version, archive, checksum, mirror, scheme, host, redirect, or base digest that differs from the locked table.
- Require all three signer identities and exact fingerprints; reject a missing, duplicated, unknown-only, malformed, wrong-key, wrong-manifest, or insufficient-signature result.
- Verify exact checksum success and failures for changed archive bytes, changed manifest entries, duplicate filenames, wrong case, missing selected architecture, and unexpected version.
- Reject archive absolute/traversal paths, links, devices, duplicates, excessive member count/size, missing binaries, and unexpected selected output.
- Prove interrupted acquisition uses `.part` plus atomic replacement and that `verify-offline` performs no network call.
- Prove credential generation matches Core's `rpcauth.py` HMAC algorithm, creates exact fields/modes, refuses overwrite, and emits no raw value, verifier, or secret-derived output.
- Prove Phase 1 loader accepts the generated gateway file and rejects altered ownership, mode, link count, symlink path, placeholders, mixed scope, and malformed content.
- Parse `bitcoin.conf` and reject mainnet/testnet/signet selection, a public bind/allow range, missing regtest/server/txindex/isolation controls, a credential literal, or any forbidden policy/capacity override.
- Validate exact Compose service/network/volume/secret names, static addresses, no host port, no external network, no gateway/simulator service, and profile-only probe.
- Validate project-name guards, explicit confirmation, exact-label resource selection, time monotonicity, bounded subprocess timeouts, and redacted errors.

### 15.2 Dockerfile and Compose tests

- `docker compose config --quiet` and rendered-config parsing pass with explicit non-secret UID/GID input.
- Dockerfile uses the exact base tag/digest, requires `TARGETARCH`, performs no network/package installation, copies no archive/key/secret, declares no port, and defaults non-root.
- Native image build succeeds with `--network=none`; two clean builds produce the same image ID/content digest.
- `docker history --no-trunc`, image config, layers/build-context inventory, and labels contain no raw credential, verifier, cookie, secret path content, archive, unexpected binary, mutable base tag, or dynamic timestamp.
- `bitcoind --version`, `bitcoin-cli --version`, image labels, and RPC version all identify only 30.3/`v30.3.0`/`300300`.
- A modified checksum or unexpected binary version fails before the service is accepted.
- Missing Docker daemon/buildx/Compose produces the exact doctor failure and no partial container/network/volume.

### 15.3 Integration tests

- Fresh disposable service reaches authenticated healthy state on `regtest`, height `0`, txindex synchronized, and empty wallet list.
- `getblocktemplate` reports the default `4,000,000` weight limit and the empty-node `getmempoolinfo` is recorded without policy overrides or artificial traffic.
- Container/network inspection proves no host-published RPC or P2P port, no host/default/external network, and `Internal=true` for the sole network.
- Only loopback, reserved future gateway `.3`, and test probe `.4` are RPC-allowed; a one-off probe container attached only to the disposable project's existing internal network at `.5` is denied even with otherwise valid file-backed credentials. That container is created and removed by the test harness and never added as a default Compose service or attached to another network.
- Correct file-backed credentials succeed; empty/unauthenticated and wrong-password requests are rejected. No response body containing sensitive material reaches captured output.
- Mainnet, testnet3, testnet4, and signet are absent from configuration and runtime; `getblockchaininfo.chain` is exactly `regtest`.
- Mock time starts at `1767225600`, advances monotonically, appears in `getblocktemplate.curtime`, survives clean restart through marker reapplication, and rejects backward movement.
- A persistent-volume restart preserves the same genesis/chain state, txindex, mock-time marker, and healthy service.
- A unique disposable reset removes exactly its containers/network/volumes and preserves an unrelated sentinel volume and the persistent development volume.
- Authenticated shutdown exits cleanly without forced kill; the same persistent volume restarts healthy.
- No wallet, address, block, 101-block maturity sequence, coinbase workflow, transaction, mempool entry, or economic-supply artifact is created.

### 15.4 Security tests

- Register the generated username, password, full `rpcauth` line, cookie fixture, and synthetic variants with Phase 1 secret controls; prove absence from image history/layers/config, rendered Compose, container inspection, process environment, command arguments, Docker logs, health output, probe output, exceptions, traces, pytest capture, evidence JSON, and staged files.
- Prove `secrets/` is `0700`, both files are owner-only `0600`, examples remain tracked placeholders, and real files remain ignored.
- Prove Core receives only the verifier file; the opt-in probe, including its one-off wrong-source variant, receives only the raw client file; init receives neither. The future gateway does not exist in Phase 2.
- Prove no Docker socket, privileged mode, added capability, writable root filesystem, host namespace, public port, second network, or arbitrary volume mount exists.
- Prove P2P is disabled, NAT-PMP is `0`, UPnP is absent in Core 30.3, discovery/fixed/DNS seeds are disabled, and no peer connection appears.
- Prove helper scripts use `shell=False`, closed command choices, exact project-name prefixes, bounded output/time, and fixed redacted failure codes.
- Run Gitleaks functional canary before repository, history, and staged scans; no allowlist/baseline is added for Docker or test fixtures.

### 15.5 End-to-end boundary

The highest Phase 2 end-to-end test is verified artifact cache → deterministic image → isolated Compose startup → authenticated health → deterministic mock time → persistent restart → clean shutdown → exact disposable teardown. There is no simulator, gateway API, wallet, transaction, mining, or economy E2E because those belong to later phases.

## 16. Required failure behavior

- Docker client/daemon/buildx/Compose unavailable or too old: fail doctor with a fixed code before acquisition/build/start; do not mark the test skipped.
- Unsupported architecture: fail before network access or cache mutation.
- Official source unreachable: retain no final file; leave only a bounded `.part` artifact and safe error metadata.
- Redirect away from the allowlisted HTTPS host, malformed manifest/signature, insufficient required signatures, wrong key fingerprint, or checksum mismatch: quarantine the exact cache entry and fail; never try another mirror/image/version automatically.
- Wrong base or platform digest: fail before Dockerfile execution; never fall back to the mutable tag.
- Nondeterministic rebuild or unexpected binary/RPC version: keep Phase 2 blocked and preserve both safe build metadata records for review.
- Static subnet collision: fail before network creation; never attach to an existing/external network or silently select another subnet.
- Missing/insecure credential file: fail before Core reads the verifier and without printing a path component supplied by an attacker or any file content.
- Existing credential outputs: refuse overwrite; require an explicit separate rotation procedure, which is not part of Phase 2.
- Authentication failure: return only a stable result code; do not emit HTTP body, authorization header, username, password, cookie, or verifier.
- Core reports a non-regtest chain, unexpected height/wallet on a fresh test volume, unsynchronized txindex, non-30.3 version, or default-policy drift: mark unhealthy and stop the disposable project without attempting repair.
- Mock time decreases, fails RPC/template verification, or disagrees after restart: leave the prior marker unchanged and fail.
- Unclean shutdown, corrupt persistent volume, or startup interruption: preserve the volume; never auto-delete or reindex it.
- Cleanup target/prefix/labels do not match exactly: refuse deletion and report the resolved non-secret resource names.
- Any generated secret appears in an output/artifact: stop, sanitize retained diagnostics, do not create evidence from contaminated output, and request separate remediation authority if external rotation is required.

## 17. Research and security invariants

- The running binary and image are demonstrably Bitcoin Core 30.3 from the official signed release, not a third-party Core image.
- Core 31.x cannot enter the baseline without a distinct approved comparison condition.
- The service is regtest-only and cannot select mainnet, testnet3, testnet4, or signet.
- RPC is authenticated, unpublished to the host, and reachable only from explicitly allowlisted Compose identities on the internal network.
- P2P listening, automatic discovery, peer activity, UPnP, and NAT-PMP are disabled.
- Core data is private and persistent only in an explicitly namespaced volume; disposable tests cannot delete unrelated/persistent data.
- Default Core 30.3 block-capacity and mempool policy remain unmodified; no artificial congestion exists.
- Wallet functionality is available for later phases, but Phase 2 creates no wallet or economic state.
- No automatic mining exists; Phase 2 creates no block, coinbase, maturity workflow, or supply.
- Simulation/mock time is explicit, monotonic, restart-stable, and recorded without implementing a simulation engine.
- Raw RPC credentials never enter an image, Compose value, command argument, process environment, inspect/log/test/evidence output, or tracked file.
- Health proves authenticated semantic readiness, not only process existence.
- The xpub-only `bitcoin-agent-project`, shared analysis, TFM, Boltzmann, manuscripts, and all unrelated workspace projects remain untouched.
- Phase 3 remains `NOT_STARTED` throughout Phase 2 implementation and review.

## 18. Acceptance criteria

Phase 2 may stop at implementation status `READY_FOR_REVIEW` only when every item below passes:

- Exact official 30.3 artifact sources, all three required signatures, architecture checksum, safe extraction, and offline cache re-verification are proven.
- The dated Debian base and multi-platform/platform digest are exact; no third-party Core image or mutable unpinned base exists.
- Two clean offline-context builds produce the same image identity, and every binary/image/RPC version check is exact.
- Compose renders with exactly the three Phase 2 services, one internal network, one namespaced data volume, fixed secret grants, and no host ports/external resources.
- The fresh service is authentically healthy on regtest at height zero with synchronized txindex and no wallet.
- Default block/mempool policy is preserved and no artificial congestion/mining/transaction exists.
- Correct authentication succeeds; unauthenticated, wrong-credential, and non-allowlisted-source requests fail.
- Mock time is exact, monotonic, template-visible, and restart-stable without mining.
- Persistent restart, clean shutdown, disposable reset, and unrelated-resource preservation all pass.
- No credential/verifier/cookie occurs in any prohibited surface, and Phase 1 plus Gitleaks security gates pass.
- Package import, complete pytest, Compose validation, `git diff --check`, documentation consistency, exact changed-path inspection, and nested Git status pass.
- `docs/evidence/phase-02.md` contains every required item below, Phase 3 is confirmed unstarted, and no ignored secret/cache/runtime artifact is staged.

## 19. Required implementation evidence

`docs/evidence/phase-02.md` must record, without secret material:

- date, approved-plan path/hash, nested Git base commit, exact changed paths, staged/unstaged state, branch/ahead count, and confirmation that Phase 3 was not started;
- host distribution/kernel/architecture, effective UID/GID context, filesystem, Docker client/server versions, active Docker context, BuildKit/buildx version, and Compose version;
- Core release directory, manifest/signature URLs, selected archive, official expected checksum, independently computed checksum, manifest/signature hashes, `guix.sigs` commit, key-file hashes/fingerprints, and three required valid-signature results;
- base dated tag, multi-platform digest, resolved platform digest, selected platform, and proof the Dockerfile contains no other `FROM`;
- artifact-cache inventory, safe-extraction result, offline verification result, build command shape, both clean build image IDs, reproducibility comparison, final image/OCI digest, labels, and binary version outputs;
- sanitized rendered Compose with secret values removed, service/profile inventory, network IPAM/internal inspection, container network attachments, port-binding inspection, volume names/labels, security options, user, capabilities, root-filesystem mode, and secret grants;
- health-check status codes and sanitized assertions for authenticated RPC, regtest, 30.3, height zero, txindex, readiness, and empty wallets;
- sanitized default-policy evidence including configuration forbidden-key scan, initial `getmempoolinfo`, and `getblocktemplate` weight/time fields;
- positive, unauthenticated, wrong-credential, and wrong-source authorization result codes without response bodies or values;
- initial/advanced/restart mock-time values, monotonic-rejection result, and proof no block was generated;
- persistent-volume restart identity, clean-shutdown exit evidence, disposable reset resource list, unrelated sentinel preservation, and persistent development-volume preservation;
- credential directory/file ownership/modes/link counts and ignored status, expressed without file hashes or content that could assist guessing;
- image history/config/layer, rendered Compose, inspect, environment/argv, log, pytest, evidence, and Git secret-absence scan results;
- package import, complete pytest counts, Gitleaks canary/repository/history/staged, pre-commit, Compose config, offline artifact gate, `git diff --check`, and exact path-list results;
- known limitations: Linux/POSIX and amd64/arm64 only, static subnet requirement, local Docker trust boundary, no public P2P, no high availability, no wallet/bootstrap/gateway, and no Core 31.x equivalence claim.

Every later run manifest must carry the exact Core version, selected archive checksum, base digest, and final image digest from this evidence rather than resolving tags again.

## 20. Rollback and recovery

1. Stop Phase 2 through `phase02_core_gate.py stop` using the exact project name and authenticated clean shutdown.
2. Remove only disposable `bvs-p2-test-*` containers, networks, and volumes after prefix, confirmation, and Compose-label verification.
3. Preserve `bvs-p2-dev_bitcoin_core_data` and every future research volume by default. Deleting/resetting development data requires the explicit `reset-dev` confirmation flow; research volumes have no Phase 2 deletion command.
4. Revert the eventual Phase 2 implementation commit with a normal Git revert; do not rewrite or squash Phase 0/1/2 history.
5. Do not remove, overwrite, read, print, or stage ignored `secrets/bitcoin-gateway.env` or `secrets/bitcoin-core-rpcauth.conf` during Git rollback.
6. A failed/partial artifact acquisition may remove only the exact `.part` file and invalid cache directory after resolving it under `.tools/bitcoin-core/30.3/`; reacquisition repeats all signature/checksum checks.
7. A failed build may remove only the exact Phase 2 temporary image tag/OCI output. Never run a global image, volume, network, system, or builder prune.
8. Preserve a possibly corrupt persistent volume for diagnosis. Create a new explicitly named volume or run a separately approved recovery command; never silently reindex or replace it.
9. If Core/base/signing inputs must change, update this phase plan and obtain explicit review before rebuilding. Do not relabel a changed image as the approved baseline.
10. If any real credential leaks, stop without printing it, retain only redacted incident metadata, and request separate authority for rotation/revocation and any history remediation.

## 21. Explicit non-goals

- Inhabitant, government, evaluator, administrator, treasury, or business wallets.
- A technical mining wallet or mining-wallet bootstrap.
- Initial 101-block generation, coinbase maturity, a bootstrap confirmation block, or any automatic mining loop.
- Village money-supply distribution, `four_split_40_30_20_10_v1`, supply checkpoints, or economic UTXOs.
- The Bitcoin gateway service, HTTP/API endpoints, RPC client package, capability middleware, or actor authentication.
- Actor capabilities, wallet ownership, addresses, descriptors, passphrases, backups, signing, PSBT construction, transaction finalization, broadcast, or mempool submission.
- Daily mining, zero-confirmation settlement, transaction policy experiments, artificial congestion, RBF, CPFP, or Core 31.x execution.
- Simulator/event engine, persistence, SQLite, JSONL, snapshots, replay, economy, government, evaluator, administrator, LLMs, OpenRouter, prompts, or model calls.
- Runtime code under `src/bitcoin_village/`, dependency additions, changes to the xpub-only agent or shared analysis, or any Phase 3 implementation.
- Creating `docs/evidence/phase-02.md` before an approved implementation produces real evidence.
- Pushing any commit.

## 22. Validation for this planning run

This planning-only run must run:

```text
PYTHONPATH=src .venv/bin/python -c "import bitcoin_village; print(bitcoin_village.__version__)"
.venv/bin/python -m pytest -q
git diff --check
git status --short --branch
git diff --name-only
```

It must also inspect documentation status consistency, the exact changed paths, and the nested repository state. Docker, Compose, artifact, credential, network, and volume commands are intentionally not required for planning validation.

## 23. Terminal state for this planning run

- Phase 0 implementation: `APPROVED`
- Phase 1 plan: `APPROVED`
- Phase 1 implementation: `APPROVED`
- Phase 2 plan: `APPROVED`
- Phase 2 implementation: `APPROVED`
- Phase 2 implementation evidence: `docs/evidence/phase-02.md`
- Phase 3 implementation: `NOT_STARTED`
- Phase 3 phase-specific plan: `APPROVED`
- Next action: implement Phase 3 exactly as approved in `docs/phases/phase-03-bitcoin-gateway-bootstrap.md`; do not plan or implement Phase 4
