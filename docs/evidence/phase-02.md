# Phase 2 Evidence — Dockerized Bitcoin Core 30.3 Regtest

- Evidence date: `2026-07-21`
- Implementation status: `READY_FOR_REVIEW`
- Approved plan: `docs/phases/phase-02-bitcoin-core-regtest.md`
- Approved plan SHA-256: `80197fca4912a4c58c9b2c72040182aaef0cf3687093f9f60cefde17b429ac41`
- Phase 3 implementation: `NOT_STARTED`

## Git scope

- Base commit: `08caaf4b46f250bd8fbf53c02a8a793e5674abbb`
- Branch: `main`
- Ahead of `origin/main`: `9` commits
- Exact changed-path gate: `True`
- Exact staged-path gate: `True`

```text
.dockerignore
.gitleaks.toml
IMPLEMENTATION_PHASES.md
PROGRESS.md
README.md
compose.yaml
docker/bitcoin-core/Dockerfile
docker/bitcoin-core/bitcoin.conf
docker/bitcoin-core/entrypoint.sh
docker/bitcoin-core/healthcheck.sh
docker/bitcoin-core/init-data-dir.sh
docker/bitcoin-core/mocktime-control.sh
docker/bitcoin-core/mocktime.initial
docker/bitcoin-core/rpc-probe.sh
docker/bitcoin-core/trusted-builders/README.md
docker/bitcoin-core/trusted-builders/Sjors.gpg
docker/bitcoin-core/trusted-builders/achow101.gpg
docker/bitcoin-core/trusted-builders/fanquake.gpg
docs/evidence/phase-02.md
pyproject.toml
scripts/bitcoin_core_artifact.py
scripts/bitcoin_core_credentials.py
scripts/phase02_core_gate.py
tests/integration/test_bitcoin_core_compose.py
tests/security/test_bitcoin_core_isolation.py
tests/security/test_secret_hygiene.py
tests/unit/test_bitcoin_core_artifact.py
tests/unit/test_bitcoin_core_credentials.py
tests/unit/test_phase02_core_gate.py
```

## Host and Docker foundation

| Property | Verified value |
| --- | --- |
| Distribution | `Ubuntu 24.04.2 LTS` |
| Kernel | `6.6.87.2-microsoft-standard-WSL2` |
| Architecture | `x86_64` / `amd64` |
| Effective UID:GID | `1000:1000` |
| Filesystem | `ext2/ext3` |
| Python | `3.12.3` |
| Docker client/server | `29.3.0` / `29.3.0` |
| Docker context | `default` |
| Buildx | `github.com/docker/buildx v0.31.1 a2675950d46b2cb171b23c2015ca44fb88607531` |
| Compose | `5.1.0` |

The doctor gate confirmed Linux/POSIX primitives and that static subnet `172.30.30.0/29` was free before startup.

## Official Bitcoin Core artifact

- Release directory: `https://bitcoincore.org/bin/bitcoin-core-30.3`
- Manifest: `https://bitcoincore.org/bin/bitcoin-core-30.3/SHA256SUMS`
- Signature bundle: `https://bitcoincore.org/bin/bitcoin-core-30.3/SHA256SUMS.asc`
- Selected archive: `https://bitcoincore.org/bin/bitcoin-core-30.3/bitcoin-30.3-x86_64-linux-gnu.tar.gz`
- Expected/computed archive SHA-256: `4753cd70416c629a2090503e8545a3c05e94a0f5037f8fb97b4c35c6e1afee0e` / `4753cd70416c629a2090503e8545a3c05e94a0f5037f8fb97b4c35c6e1afee0e`
- Manifest SHA-256: `65583da837096bd21da59d34435342f61d92f01cc10325eb15c389118c14808a`
- Signature-bundle SHA-256: `aac491dba830d207089dc5c7e4a33e7b3c7c0d62fed679c0b0582c95bde34b24`
- `guix.sigs` commit: `11fb5156a16f27d71b61d18e23c5ffeb29cc6ee1`
- Offline verification: `True`
- Safe bounded extraction: `True`
- Prepared `bitcoind`: `30d4fa871a5447be1f57f195c3fd021c6fa44f920693aa4650e61769326edca8`
- Prepared `bitcoin-cli`: `64d05553c32965edeed6b1cf09742a8e5ab332e09e721cd6425fa882976389e6`

| Builder | Key-file SHA-256 | Primary fingerprint | Signing fingerprint | Signature time | Result |
| --- | --- | --- | --- | --- | --- |
| `achow101` | `1b31ab2e336d5ee44dd4d9f5703ad4445798fcee3b1352ab75afa145e737224a` | `152812300785C96444D3334D17565732E08E5E41` | `152812300785C96444D3334D17565732E08E5E41` | `1783447108` | `valid` |
| `fanquake` | `d9d6d89f5d9da0811ed94469f790d5bd0e185b7ee678e7ca7b3121995ded3d26` | `E777299FC265DD04793070EB944D35F9AC3DB76A` | `CFB16E21C950F67FA95E558F2EEB9F5CC09526C1` | `1783498928` | `valid` |
| `Sjors` | `f7d0c746d69686302cb8465bddd4faf2e1930a22785dfc98c6f0cd149d0cfb13` | `ED9BDF7AD6A55E232E84524257FF9BDBCC301009` | `ED9BDF7AD6A55E232E84524257FF9BDBCC301009` | `1783448308` | `valid` |

All required signatures produced exactly one machine-readable `VALIDSIG`. Unknown optional signatures were tolerated only after the three required identities were valid.

## Base image and reproducible build

- Dated base reference: `debian:bookworm-20260713-slim@sha256:7b140f374b289a7c2befc338f42ebe6441b7ea838a042bbd5acbfca6ec875818`
- Multi-platform digest: `sha256:7b140f374b289a7c2befc338f42ebe6441b7ea838a042bbd5acbfca6ec875818`
- Selected platform/digest: `linux/amd64` / `sha256:63a496b5d3b99214b39f5ed70eb71a61e590a77979c79cbee4faf991f8c0783e`
- Dockerfile `FROM` count: `1`; the sole `FROM` matches the dated pinned base.
- Build mode: `--network=none`, `--no-cache`, fixed `SOURCE_DATE_EPOCH=1767225600`, provenance `False`, SBOM `False`.
- Build A manifest/config: `sha256:d70cc0b19f3065c99d36f0a2a7d5e0b39a765bb1dd0f24baef7a1032de41b8ae` / `sha256:258d910ffaa96c073b63e93531bd73c3dccfa9fd4bd152e749be8474017a88c2`
- Build B manifest/config: `sha256:d70cc0b19f3065c99d36f0a2a7d5e0b39a765bb1dd0f24baef7a1032de41b8ae` / `sha256:258d910ffaa96c073b63e93531bd73c3dccfa9fd4bd152e749be8474017a88c2`
- Ordered layer identities equal: `True`
- Final image identity: `sha256:d70cc0b19f3065c99d36f0a2a7d5e0b39a765bb1dd0f24baef7a1032de41b8ae`
- Exact binaries: `Bitcoin Core daemon version v30.3.0 bitcoind`; `Bitcoin Core RPC client version v30.3.0`

The final image contains only the two verified Core binaries, the pinned configuration, and Phase 2 shell helpers. The image default user is `10001:10001`; no downloader, GPG tool, compiler, package manager, archive, keyring, wallet material, or credential is copied into it.

## Compose, runtime, and policy

- Services: `bitcoin-core, bitcoin-core-init, bitcoin-core-probe`; probe profile: `phase2-test`.
- Internal network: `bvs-p2-dev_bitcoin_rpc` on `172.30.30.0/29`; internal flag `True`.
- Host port bindings: `{}`.
- Runtime user: `1000:1000`; read-only root `True`; dropped capabilities `['ALL']`.
- Secret grants: initializer none; Core only `bitcoin-core-rpcauth.conf`; probe only `bitcoin-gateway.env`.
- Core version/subversion: `300300` / `/Satoshi:30.3.0/`.
- Chain/height/genesis: `regtest` / `0` / `0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206`.
- Synchronized txindex: `True`; wallets: `0`; P2P active: `False`; connections: `0`.
- Mempool size: `0`; block-template weight limit: `4000000`; forbidden policy keys: `True`.

Authentication results were `positive=probe_positive_ok`, `unauthenticated=probe_negative_rejected`, `wrong_password=probe_negative_rejected`, and `wrong_source=wrong_source_rejected`. No response body or credential-derived value is retained.

## Deterministic time and lifecycle

- Initial mock time: `1767225600`
- Advanced/template-visible mock time: `1767229200` / `1767229200`
- Decrease rejected: `True`
- Restart-visible mock time: `1767229200`
- Blocks after restart: `0`
- Authenticated clean-shutdown exit: `0`
- Persistent development volume: `bvs-p2-dev_bitcoin_core_data`; preserved `True`
- Disposable reset left no resources: `True`
- Unrelated sentinel preserved: `True`

No wallet, mining, block generation, transaction, mempool submission, gateway, PSBT, signing, finalization, or broadcast operation occurred.

## Credential and secret isolation

- Credential directory mode/owner: `0700` / `1000:1000`
- Atomic coherent pair: `True`
- Gateway file metadata: `{'uid': 1000, 'gid': 1000, 'mode': '0600', 'links': 1, 'ignored': True}`
- `rpcauth` file metadata: `{'uid': 1000, 'gid': 1000, 'mode': '0600', 'links': 1, 'ignored': True}`
- Docker surfaces scanned: `7`; OCI archives scanned: `2`
- Credential/cookie absence from prohibited surfaces: `True`

Image history/config/layers, rendered Compose, container inspect, environment/argv, Docker logs, probe/health output, pytest capture, evidence, and Git surfaces were checked without retaining secret values.

## Validation gates

| Gate | Result |
| --- | --- |
| Package import / version | `pass` / `0.0.0` |
| `pip check` | `pass` |
| Complete pytest | `276 passed; 0 failures; 0 errors; 0 skipped` |
| Compose config | `pass` |
| Offline artifact | `pass` |
| Gitleaks canary/repository/history/staged | `True` / `True` / `True` / `True` |
| Pre-commit | `pass` |
| `git diff --check` / cached | `pass` / `pass` |
| Documentation consistency | `True` |
| All required gates | `True` |

## Known limitations

Phase 2 supports Linux/POSIX and native `amd64`/`arm64` only, requires the static subnet `172.30.30.0/29`, and trusts the local Docker daemon boundary. It intentionally provides no public P2P, high availability, wallet bootstrap, mining, transaction generation, gateway service, or Bitcoin Core 31.x equivalence claim. Later run manifests must reuse Core `30.3`, archive `4753cd70416c629a2090503e8545a3c05e94a0f5037f8fb97b4c35c6e1afee0e`, base `sha256:7b140f374b289a7c2befc338f42ebe6441b7ea838a042bbd5acbfca6ec875818`, and image `sha256:d70cc0b19f3065c99d36f0a2a7d5e0b39a765bb1dd0f24baef7a1032de41b8ae` rather than resolve mutable inputs.
