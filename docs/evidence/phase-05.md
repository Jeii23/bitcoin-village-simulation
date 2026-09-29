# Phase 5 — Event engine and persistence evidence

- Evidence date: `2026-09-29`
- Implementation status at evidence commit `bbb1986ac4c5095e9b65e5e37b2904b3a55a4294`: `READY_FOR_REVIEW`; Checkpoints A–F complete
- Current implementation status: `APPROVED` after independent final technical review and explicit operator approval on `2026-09-29`
- Phase-specific plan: `APPROVED` by the user on `2026-09-08` after independent external review
- Implementation base: `f35c6b1e85cc574ce616f125288d8057911397ea` (`docs: approve amended Phase 5 event engine persistence plan`)
- Implementation commit: `3458486bbe38c8a31eacb73413e68f7b279800b4` (`infrastructure: implement Phase 5 event engine persistence`)
- Frozen staged tree and implementation commit tree: `13520d8ad04c13401826e13adbb5edc6d3747e70`
- Approved plan: [phase-05-event-engine-persistence.md](../phases/phase-05-event-engine-persistence.md), SHA-256 `1ff4d5c6907dcb9c5dc7906256ec7c99508e6e3ed9952ac7746ae3fdc66edf1c`

## Scope

Phase 5 implements the deterministic event engine and its separately owned persistence substrate. It adds strict schemas, clock/randomness, scheduling, event/observation/reference boundaries, SQLite authority, an outbox and derived JSONL, snapshots, replay, and bounded recovery/migrations. Its closed fixture is synthetic. It adds no economy, LLM behavior, Bitcoin spending policy, wallet implementation policy, or Phase 6 functionality.

The Phase 4 read-only capture tool and its tests are validation support. They are outside the Phase 5 runtime. Phase 4 gateway, capability, wallet and Bitcoin Core state remain outside Phase 5 persistence ownership. The corrected historical security test permits only the newly approved migration and persistence paths; its remaining future-runtime prohibitions remain active.

This document summarizes accepted A–E results and F's commit/identity checks. Earlier interrupted and development runs in [PROGRESS.md](../../PROGRESS.md) remain historical and are not counted as final E passes. The user's Checkpoint F instruction explicitly replaces the plan's full committed-suite rerun with exact source equivalence and narrow committed-tree validation. Neither full suite was executed again in F.

## Checkpoint A — Deterministic foundations

The foundation uses strict Pydantic V1 models, canonical bounded encodings, complete identifier digests, immutable creation provenance, an authoritative clock and domain-separated HMAC randomness. Live initialization binds the original typed fixture/configuration, seed commitment, principal mapping, execution and experimental contexts before creating repository state. JSON Schema hashes for all 117 models are recorded below.

R1–R7 cover same-input repetition, cross-treatment exogenous-draw equality, distinct treatment/execution identities, independent-block separation, treatment-bound randomness, source/dependency and coordinate/authority rejection, and exact seedless replay before and after the reviewed migration round trip. All 16 semantic principal slots and forced rank ties are covered. These are deterministic substrate results, not evidence of economic behavior or causal identification.

Scheduling A–E cover payload-independent rank, cross-actor stability, semantic command order, shuffled/reversed/thread/process arrival equivalence, and seed sensitivity. Producers cannot supply engine-owned identifiers or ordering values. The accepted final E suite includes these foundation and matched-treatment cases. Historical A validation reported 230 distinct passes; those are not added to E's total.

## Checkpoint B — Event engine

The closed lifecycle accepts six command schemas and produces seven event types, with engine-owned schedule, request, event and insertion identities. The engine validates producer authority, exact payload types, command completion, state transitions, and semantic idempotency. An exact historical request returns its original receipt without rerunning handlers or inserting records; changed content fails.

Actor observations are field-allowlisted projections with explicit immutable grants. Claims record that an actor made a claim; they do not modify objective truth. Sources/references enforce type, run, ownership, visibility and temporal order. Causal order uses simulation time and authoritative sequence; invalid, future, invisible, fabricated, cross-principal and cyclic evidence/causal references fail. Correlation remains distinct from causation. Failure output uses fixed sanitized codes.

Wallet-container references are opaque, run/principal/ordinal-scoped identifiers. They assert no wallet fact and expose no wallet stack or policy. B's retained validation reported 162 distinct passes, including A regressions; final E validates the resulting source together with C/D and observer support.

## Checkpoint C — Persistence

SQLite is authoritative. One writer atomically commits state/head, schedule/request, events, observations, references/links, receipt, typed transition and outbox rows. JSONL is a canonical LF-framed materialization of committed outbox bytes. Recovery may finish an exact pending prefix or acknowledge an already complete line; historical corruption is preserved and rejected. Publication is separate from the database transaction.

Initialization, ordinary commits and migrations have distinct typed transitions. Repository terminals bind the previous terminal and current delta without a circular dependency on the terminal being computed. Normal commits do not rescan history or compute full logical hashes. A full audit walks transitions, row coverage and reference graphs; explicit snapshot/replay checks compute the separate full logical-state hash.

Accepted E properties record 144 injected write-failure stages with no partial authoritative commit, and 26 tables rejecting UPDATE, DELETE, REPLACE and ORM mutation. Control/outbox identities and completed journal guards have separate tests. The only revisions are `p05_0001_event_store` and `p05_0002_append_only_guards`. Migration transitions preserve run-creation identities and prior event/outbox/JSONL bytes. Live WAL backup, main-file-only publication, stale-sidecar rejection and data-loss downgrade rejection are tested. C's retained final validation reported 258 distinct passes; these are not additional E tests.

The following operation counts come from the accepted final E JUnit properties, rather than the earlier C runtime. Each audit has one coverage pass and zero full logical hashes.

| Counter | Initialization baseline | N=3 | 2N=6 |
| --- | ---: | ---: | ---: |
| Authoritative rows | 137 | 491 | 845 |
| Transitions | 2 | 5 | 8 |
| Receipts checked | 1 | 4 | 7 |
| Reference edges | 0 | 87 | 174 |
| Canonical row bytes | 348,339 | 2,005,677 | 3,664,115 |
| Canonical transition bytes | 158,825 | 868,838 | 1,579,342 |
| SHA calls | 254 | 878 | 1,499 |
| Bytes hashed | 1,102,271 | 4,329,435 | 7,557,965 |

After subtracting initialization, row/transition/receipt/edge increments double exactly. The passing test checks byte/hash scaling within 1.9–2.1. Equally sized ordinary commits at N and 2N each consume 118 new rows, three control projections and 953 SHA calls, with zero historical rows serialized and zero full logical hashes. Bytes hashed are respectively 1,586,987 and 1,588,270; the small encoding difference meets the specified test tolerance. These measurements concern this fixture, not a universal throughput benchmark.

## Checkpoint D — Replay and recovery

Snapshots bind canonical logical state, run and schema provenance, database generation, event/export/repository terminals and a separate physical artifact inventory. SQLite backup includes committed WAL frames. Restore creates a separate verified candidate and preserves its source. Seedless replay verifies recorded transitions and retained trusted terminals without loading a raw seed or original mutable fixture/configuration. Continued live generation still requires the original seed, inputs and exact source/dependency/schema provenance.

Accepted interruption tests compare logical records, hashes and JSONL with uninterrupted execution. Real child-process exits use `os._exit(71)`; injected filesystem failures cover atomic replacement, same-filesystem requirements, and file/directory fsync. The retained D crash/publication matrix is summarized here and remains covered by the accepted E suite.

| Workflow | Process-crash cases | Scope |
| --- | ---: | --- |
| SQLite | 4 | Before BEGIN, after writes, before and immediately after COMMIT |
| JSONL | 24 | Existing/missing files, partial/full append, fsync and acknowledgement |
| Snapshot | 24 | Logical data, backup, manifest/inventory, rename and registration |
| Restore | 11 | Copy, inventory, fsync and candidate publication |
| Replay | 11 | Initialization/transition checkpoints, rename, manifest and pointer cleanup |
| Migration/backup | 21 | Journal, candidate/WAL, backup, publication and WAL re-enable |

Fourteen fixed atomic-file cases and additional actual I/O and recovery-parent durability checks complement that matrix. Invalid/ambiguous history remains non-authoritative and preserved. These are process-crash and injected-I/O results, not a physical power-cut experiment.

Filesystem controls enforce fixed engine-derived paths, owner/mode checks (`0700`/`0600`), `0077` umask, relevant symlink rejection, bounded reads and durable atomic publication. The threat model is a trusted local host with one trusted operator. Private Phase 4 sibling files, capabilities and network access are excluded by active traps. Fresh live seed/derived-key absence and buffer clearing are tested. D's final 464 distinct passes comprised 206 D cases and 258 A–C regressions.

## Checkpoint E — Accepted final validation

The accepted final E matrix ran on 2026-09-28 with normal pytest import mode, without an importlib workaround. The inspected JUnit files have no failures, errors or skips. Phase 5 plus observer support comprises 618 Phase 5 cases and 39 observer-support cases. The full repository includes 25 Docker-marked passes (15 Phase 2, nine Phase 3 and one Phase 4).

```text
Phase 5 + observer support: 657 passed
Complete repository: 1093 passed
Normal pytest import mode: passed
Source inventory: 285 paths
Accepted final E inventory SHA-256:
07674ac8bfeeea466908ff3c08969c8b73a68d380eb1e916a1a2cee475c89422
Phase 4 protected state: PRE == POST
Post-reboot continuity: PRE == POST == AFTER_REBOOT
CHECKPOINT_F_READY
PHASE_5_CHECKPOINT_E_COMPLETE
```

The 285-path inventory includes 157 repository inputs plus validation/dependency/image inputs under ignored local storage. It is not the implementation commit's path count. E's PRE and POST inventory files are byte-identical. F verified the accepted inventory digest, every repository input's type/mode/size/hash before staging, and every implementation path against E's scanned source snapshot. The preceding hygiene inventory's sole observer-unit filename change is accounted for by the accepted final E scope audit; bytes are unchanged by that rename. No unvalidated source was introduced in F.

The runtime and toolchain recorded by accepted E are:

| Component | Version |
| --- | --- |
| CPython | 3.12.13 |
| SQLite | 3.51.2 |
| SQLAlchemy | 2.0.51 |
| Alembic | 1.18.5 |
| Pydantic | 2.11.7 |
| PyYAML | 6.0.2 |
| pytest | 8.4.1 |
| Mako | 1.3.10 |
| greenlet | 3.2.4 |
| Docker client/server | 29.8.1 |
| Gitleaks | 8.30.0 |

A–C earlier used SQLite 3.45.1; D/E/F use 3.51.2 and bind that version into the current migration manifest. No historical data-bearing run is silently continued under the changed runtime. E verified the 26 locked wheel artifacts and installed wheel contents, preserved existing version pins, and passed `pip check`. Bootstrap pip 25.0.1 is separately recorded tooling outside the application lock. F verified all 26 installed versions and the exact migration/source/lock commitments again without acquiring dependencies.

The approved image identities reused in E were:

| Image | Image ID |
| --- | --- |
| `bitcoin-village-gateway:phase03-amd64` | `sha256:246481843bf965930163debd3ef8de6ffd497d0ad96fdbebfa46e63bbcbf5aad` |
| `bitcoin-village-gateway:phase04-amd64` | `sha256:ecd0ce864c5302eec166c5960ef8162e245943a86982b54f30c4be437e049c1d` |
| `bvs-bitcoin-core:30.3-amd64` | `sha256:ececbf98a5c6a47c0fcfc41703f6913d204b799e6fb1c31f8b84d8a658d59635` |

The Phase 2/3/4 compatibility matrix used the retained isolated Docker infrastructure; the protected Phase 4 baseline remained on its separate existing daemon/resources. Compose source and architecture are unchanged: existing services and internal networks, no published host ports, non-root runtime users and read-only credential mounts. Phase 5 added no Compose service or runtime mount. F did not invoke Docker, recreate a daemon or rerun compatibility.

E passed Gitleaks canary, history, repository, staged-gate invocation and the full 157-file source-snapshot scan with zero findings. Its staged invocation ran against an empty index, so the actual new staged-source coverage is F's separate 44-file staged gate. E's explicit-file pre-commit check passed. Dynamic tests prohibit Phase 4 imports/private reads/attachments/network operations and future behavioral imports; the final source audit covers 15 Phase 5 modules. No wallet policy, automatic input selection, signing or payment execution is added.

Same-input repetitions and R1–R7 pass on the accepted final source, including exact per-run replay, cross-treatment matched exogenous draws and distinct authoritative identities. Equality refers to logical/scientific bytes and canonical JSONL, not physical SQLite page layout. The earlier E diagnostic sample is recorded separately below so its anonymous-input-specific hashes are not misrepresented as the final E run's hashes.

Accepted report SHA-256 values:

| Report | SHA-256 |
| --- | --- |
| Phase 5 + observer JUnit, 657 cases | `91f8610a028eaf2c2513c8b92978f99d0bd7be5866edc2dcde49b51a8d21ab31` |
| Full repository JUnit, 1093 cases | `be44d603586aed498568293246822869f92fad2e3dabd35508d3431e85866ba9` |

## Reboot note

After the successful Checkpoint E POST on 2026-09-28, the host rebooted on 2026-09-29. The same protected containers and persistent volumes were reused afterward. A fresh read-only capture matched both accepted PRE and POST byte-for-byte. Saved post-reboot inspection records both services healthy and the same container/volume identities. F independently compared the three existing capture byte strings and saved resource metadata without printing or copying private contents. The reboot occurred after the successful matrix and is not an E failure. F performed no live capture or state recovery.

## Checkpoint F — Source freeze and committed-tree validation

The verified start was `main` at the implementation base above, with five modified tracked files, 40 untracked source files and zero staged files. Exactly 44 implementation files were explicitly staged; `PROGRESS.md` was excluded. The category counts are three package/dependency files, five migrations, one fixture, 15 runtime modules, 16 Phase 5 test files, one observer tool, two observer tests and one historical security-test correction.

The canonical 44-path inventory is sorted by repository-relative path and contains E's `path`, `type`, `mode`, `size` and `sha256` fields. Its encoding is Python `json.dumps(records, sort_keys=True, separators=(",", ":"))` plus one LF. Its SHA-256 is `46bfb3e14cb3490d72497a0bbc58f499b951ebdd60e4d8ebdfb0eaffcb28bcc2`. The staged patch SHA-256 is `9f630092216ac5a94f9ddbed52b737e9fe4c35738f3b6768ea904d064f94ed31`. The exact paths and content hashes appear below. Git tree identity additionally binds committed modes and all unchanged tracked inputs.

After committing, F extracted a clean `git archive --format=tar` of the implementation commit. All 156 non-status repository inputs match E, the commit and the archive byte-for-byte. `PROGRESS.md` intentionally retains its previously committed version in the implementation tree and receives checkpoint history/status only in the separate documentation commit. The archive has 157 files; its tar SHA-256 is `1fe4c6bb154d5779b15315940a10a6a2ae36d919b5e773f9a4cf2006b32fc12a`. No source changed after the freeze.

The narrow gates ran against that archive using CPython 3.12.13:

| Gate | Result |
| --- | --- |
| `git status --short` after implementation commit | Only the expected unstaged `PROGRESS.md` change |
| `git diff HEAD^ HEAD --check` | Pass |
| `python -m pip check` | No broken requirements |
| `python -m compileall -q src scripts migrations tests` | Pass |
| `python -m pytest --collect-only -q` | 1093 tests; normal import mode; exact ordered node-ID equality with E |
| Package discovery | Includes `bitcoin_village.domain`, `.engine`, `.persistence` |
| Alembic head | `p05_0002_append_only_guards` only |
| Migration manifest / runtime source / lock | Exact equality with accepted E |
| Implementation commit paths and tree | Exact frozen stage; 44 paths |
| Staged implementation Gitleaks | Pass; zero findings |

Neither the 657-test nor the 1093-test execution was repeated. Checkpoint F carries the accepted E executions forward through exact content identity. Final evidence/status staging is restricted to this document and `PROGRESS.md`; private captures, runtime databases, sidecars, Docker state, logs, JUnit, validation JSON, environments and caches remain outside Git.

## Dependency and migration provenance

The following commitments distinguish the runtime source, dependency lock and SQLite-dependent migration manifest:

| Object | SHA-256 |
| --- | --- |
| Runtime source inventory | `sha256:64e048bd7e8ded9e15493fd590187ceefbc91f8a7d5d69275934ef385c7312a1` |
| Dependency lock | `sha256:a3021ce0073ef54aa62de48e7776767ff26834938b9d7784552202ec6a6f1763` |
| Approved dependency artifact inventory | `cf6625b5d3403e4d57dcf94e5ae426a5fad5c40c2b12a62ebc663ad19c13a7ba` |
| Current migration manifest | `sha256:da78692cf6f2faf72cf5bbe14bb8d358bcd2d1ec7bfa45567f7081ed180e2787` |
| Fixture file bytes | `60f4d97bd7fe817a8c1b0595929509f5acf9e66a5b53c61e71b7ee51bf5c9c91` |

The source inventory used inside run identities deliberately differs from both Git tree identity and E's broader validation-input inventory. Runtime code constructs the current manifest from the reviewed revision scripts/SQL, dependency artifacts and runtime versions. Immutable run-creation revision/manifest values anchor history; the mutable current pair may change only across the reviewed revision pair. Data-bearing migrations append typed generation/operation transitions without rewriting historical records. Future-version continuation is not authorized.

The exact migration identities are:

| Revision (parent) | Script SHA-256 | Upgrade SQL SHA-256 | Downgrade SQL SHA-256 |
| --- | --- | --- | --- |
| `p05_0001_event_store` (`base`) | `4330467c6b116afa106cd2dd3377aa5836db7bc4bd56d270feee87e8c145307f` | `89ac946a5928a1d6282e4ad4e37cc9d0c91a96b367c5f572e801e88289e4c645` | `20acb545df24fe6a6ab5a3bbe5ecd0f8cfeb6981c53770c54959d691c28b683c` |
| `p05_0002_append_only_guards` (`p05_0001_event_store`) | `d27c43f82d73d58e38c22eb72cab77d3bcdb4a637189165a1967e35943121b06` | `8acad4f43d63ab8233dff973202fa27e731c917f0012230217bd8a4a3409d556` | `2ef1e338b4666181580d1fb864f4907a2f7c2821db8df45c2be47c11e8974fb2` |

The 26 E-verified application artifacts are listed here. Every installed version was rechecked in F; E additionally verified installed wheel bytes and non-yanked hash-locked artifact provenance.

| Package | Version | Wheel SHA-256 |
| --- | --- | --- |
| `PyYAML` | `6.0.2` | `80bab7bfc629882493af4aa31a4cfa43a4c57c83813253626916b8c7ada83476` |
| `alembic` | `1.18.5` | `06d8ba9d04558022f5395e9317de03d270f3dced49cee01f89fe7a13c26f14bc` |
| `annotated-types` | `0.7.0` | `1f02e8b43a8fbbc3f3e0d4f0f4bfc8131bcb4eebe8849b8e5c773f3a1c582a53` |
| `cfgv` | `3.5.0` | `a8dc6b26ad22ff227d2634a65cb388215ce6cc96bbcc5cfde7641ae87e8dacc0` |
| `distlib` | `0.4.3` | `4b0ce306c966eb73bc3a7b6abad017c556dadd92c44701562cd528ac7fde4d5b` |
| `filelock` | `3.30.2` | `a64b58f75048ec39589983e97f5117163f822261dcb6ba843e098f05aac9663f` |
| `greenlet` | `3.2.4` | `3b3812d8d0c9579967815af437d96623f45c0f2ae5f04e366de62a12d83a8fb0` |
| `identify` | `2.6.19` | `20e6a87f786f768c092a721ad107fc9df0eb89347be9396cadf3f4abbd1fb78a` |
| `iniconfig` | `2.3.0` | `f631c04d2c48c52b84d0d0549c99ff3859c98df65b3101406327ecc7d53fbf12` |
| `Mako` | `1.3.10` | `baef24a52fc4fc514a0887ac600f9f1cff3d82c61d4d700a1fa84d597b88db59` |
| `MarkupSafe` | `3.0.3` | `d6dd0be5b5b189d31db7cda48b91d7e0a9795f31430b7f271219ab30f1d3ac9d` |
| `nodeenv` | `1.10.0` | `5bb13e3eed2923615535339b3c620e76779af4cb4c6a90deccc9e36b274d3827` |
| `packaging` | `26.2` | `5fc45236b9446107ff2415ce77c807cee2862cb6fac22b8a73826d0693b0980e` |
| `platformdirs` | `4.10.0` | `fb516cdb12eb0d857d0cd85a7c57cea4d060bee4578d6cf5a14dfdf8cbf8784a` |
| `pluggy` | `1.6.0` | `e920276dd6813095e9377c0bc5566d94c932c33b27a3e3945d8389c374dd4746` |
| `pre_commit` | `4.6.0` | `e2cf246f7299edcabcf15f9b0571fdce06058527f0a06535068a86d38089f29b` |
| `pydantic` | `2.11.7` | `dde5df002701f6de26248661f6835bbe296a47bf73990135c7d07ce741b9623b` |
| `pydantic_core` | `2.33.2` | `8f57a69461af2a5fa6e6bbd7a5f60d3b7e6cebb687f55106933188e79ad155c1` |
| `Pygments` | `2.20.0` | `81a9e26dd42fd28a23a2d169d86d7ac03b46e2f8b59ed4698fb4785f946d0176` |
| `pytest` | `8.4.1` | `539c70ba6fcead8e78eebbf1115e8b589e7565830d7d006a8723f19ac8a0afb7` |
| `python-discovery` | `1.4.4` | `abebe9120b43453b68c908acfb1e72a19d1a959ed2cb620ad38fc57d08056dbe` |
| `setuptools` | `80.9.0` | `062d34222ad13e0cc312a4c02d73f059e86a4acbfbdea8f8f76b28c99f306922` |
| `SQLAlchemy` | `2.0.51` | `1d21ce524ab86c23046e992a5b81cb54c21079c6df6e78b8fc77d77cac70a6b9` |
| `typing_extensions` | `4.16.0` | `481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8` |
| `typing-inspection` | `0.4.2` | `4ed1cacbdc298c220f1bd249ed5287caa16f34d44ef4e9c3d0cbad5b521545e7` |
| `virtualenv` | `21.6.1` | `afe991df855715a2b2f60edfcc0107ef95a79fdfd8cb4cdaa71603d1c12e463b` |

## Deterministic diagnostic sample provenance

The following hashes identify the retained earlier E same-input diagnostic sample. They are supplementary identities from the same runtime-source and dependency commitments; final E success is supported by the separate accepted final JUnit reports above. No raw live seed or draw key is retained here. Two clean roots matched complete logical/manifest/JSONL outputs; the diagnostic compared 21 exogenous draw coordinates across treatments while authoritative principals/schedules remained disjoint, and the independent block separated its draws.

| Sample output | Digest / identity |
| --- | --- |
| `run_id` | `run_sha256:00d9cda822157e82eb3020b6f9d3db873f8976fa9993b8d52bc5ca0e8fb5f7b9` |
| `run_input_sha256` | `sha256:3852b72f51181d0d7719dca59bcf8a0684bf1e50e5a9d291d40fdd7afd2a147c` |
| `event_terminal` | `sha256:a21f3bfe54e3d5edd22fd92013989ff5e3c92a4d1198bf931f574d22dd35602e` |
| `export_terminal` | `sha256:96389108c0bc5101f27a73ab22981085867502e5583fd019877b1ae2055d8fa3` |
| `engine_state_sha256` | `sha256:7bed645f0ed4b21a249530d79f97cde5f8335e8f75192d8efd065c4da8ba564a` |
| `repository_terminal` | `sha256:1caafc72606b233d7879a6170876f16e0627859df6810f098bedf6b4f3e46d96` |
| `logical_state_sha256` | `sha256:8accde2ce5d276e37ff2bb3926cadd1d2a282d7b088abe0d4f8bb36de044143d` |
| `snapshot_id` | `snapshot_sha256:b26bb7c716b01de2a8b3875bd7cf32df04e05f60fb5243a86e3406fd59f32d07` |
| `database_generation_id` | `db_generation_sha256:66d94ad3367483cc3756e4b717d37251c3567df9283a878e3e60dfaf92e55991` |
| `jsonl_file_sha256` | `1adf32c0a840b625ad143c328be81bc31dc5d731a30db4a66334731e9c24029a` |
| `logical_file_sha256` | `628e2eef48a7e002fd84fe4ee63d85618fac99d3d1ab5017f3e9e45741b8bc52` |
| `manifest_file_sha256` | `093803b216e51b23d9141a74450bf4d4cc120733a383e5d410ac7c561023c128` |

The exact canonicalization/identifier and HMAC known-answer vectors are frozen in the inventoried unit tests `test_phase05_canonical.py`, `test_phase05_schemas.py` and `test_phase05_clock_randomness.py`. They include independent literal expected outputs and full identifier exclusions, grant-sensitive observations and wallet-container references. The closed fixture and the visibility/evidence, persistence, snapshot/replay and R1–R7 tests in the path inventory supply the corresponding event/observation/graph/terminal equality assertions. No anonymous seed-specific runtime data is required in the public report.

## Exact implementation path inventory

All entries are regular files with mode `0644` and Git mode `100644`; no runtime/evidence file is included. SHA-256 values are those validated by E and verified in the committed archive.

| Path | SHA-256 |
| --- | --- |
| `migrations/alembic.ini` | `6d932b8e8f3d49072ae55562a96d0e73f08e0019496647750ae1a087e2f789b5` |
| `migrations/env.py` | `651e38ccd6207cfc5ea9d4fe9ac58faf8520834507b3f047269489a3553e7cfc` |
| `migrations/script.py.mako` | `b4c5e4a57e6b941bfa49166391f83cb836bdbe7a501083d6627f37d2b32d3526` |
| `migrations/versions/p05_0001_event_store.py` | `4330467c6b116afa106cd2dd3377aa5836db7bc4bd56d270feee87e8c145307f` |
| `migrations/versions/p05_0002_append_only_guards.py` | `d27c43f82d73d58e38c22eb72cab77d3bcdb4a637189165a1967e35943121b06` |
| `pyproject.toml` | `0dd755f42e2b7205793b6b2bb0bda88594962fd2e69a0344cdb44fc1987f63e9` |
| `requirements.in` | `836e4c940448dced9d5790889611c73d9c032666ad49864a8f2c8fc12346559e` |
| `requirements.lock` | `a3021ce0073ef54aa62de48e7776767ff26834938b9d7784552202ec6a6f1763` |
| `scenarios/events/phase05_deterministic_fixture_v1.yaml` | `60f4d97bd7fe817a8c1b0595929509f5acf9e66a5b53c61e71b7ee51bf5c9c91` |
| `scripts/phase04_readonly_capture.py` | `b78695e1ff9bd08c94f0f9dd94a39b1c0c102c6bc3f22686dda9f34ed3d8dfee` |
| `src/bitcoin_village/domain/__init__.py` | `6fe81a9bb8ae74100ea2aca65aa8bd72934994be4752a3597acff927f53e8f0b` |
| `src/bitcoin_village/domain/event_schemas.py` | `a05a51a8d2490a78d254b85c20b30deed4901db6c0f5e071bd48898aa566e2c4` |
| `src/bitcoin_village/engine/__init__.py` | `4c887e8b4671bf46b132dfaf265286efca390cbce7eee33b0ddf90a7cdbde7e7` |
| `src/bitcoin_village/engine/clock.py` | `1676a6249417ebb949db61bd0237aa2919a780d976fe0f4de28e2e72acf68a99` |
| `src/bitcoin_village/engine/randomness.py` | `c026a8b6ef2f7872feae09a1a2bcac0adafec5ccd043ba004fa79fb232188751` |
| `src/bitcoin_village/engine/replay.py` | `748aa2fb793d2ad14b38f00dffc8977641f12bba913801a2aed97911edba9b29` |
| `src/bitcoin_village/engine/writer.py` | `4de5b70e815277075a531169add3d60041d02520a602386bee39ee96370dabf2` |
| `src/bitcoin_village/persistence/__init__.py` | `6f2e6d7d333d48efc8b51283ee7704ad77181efb6a37fcd97963df7c85a1da57` |
| `src/bitcoin_village/persistence/canonical.py` | `f4ee0c95a2be9d6c0ca0af922b18a2b403127b4e9dfb02058d470c5d0e2227ed` |
| `src/bitcoin_village/persistence/database.py` | `28508aaaf5140fbb90ee92a12098944f8a6a0578b5019ed242e072dbe0a6084e` |
| `src/bitcoin_village/persistence/migrations.py` | `b1ffb7075ecc44c3faf5cdc0a7db56f1ea2d990dec2aa788ed505a99a7197a48` |
| `src/bitcoin_village/persistence/models.py` | `5a06ab9ec1449056a8822b491d5e0911ed4f452a2e166847fdd34de708837531` |
| `src/bitcoin_village/persistence/outbox.py` | `200b78217eb93abf1a65521dd34299f3aaf587bdd8fb491ee36ebb4ef7b928f2` |
| `src/bitcoin_village/persistence/repository.py` | `33f0b006876bfe6901b8e4c04b2d7e7d61a27cc95f772886117a9ebf38c31c29` |
| `src/bitcoin_village/persistence/snapshot.py` | `2ed015e8546588cc241036f2279b722bdd42eea5cb988414d20daa82394bc307` |
| `tests/e2e/test_phase05_event_persistence.py` | `13ea14f48ead1b2288055a219e414167f504ab26349f7eb0e410e2804274a4ef` |
| `tests/integration/test_phase04_readonly_capture.py` | `c03f8ea02cb1b07d7187e8378a53a76eb3d298b8b5d4b82a36feb1b2424cf741` |
| `tests/integration/test_phase05_atomic_writer.py` | `1d38cbac7a2adb5a71b2e49f8174f280ecdfb599ab5a2c9fd0faaaeff24b2479` |
| `tests/integration/test_phase05_filesystem_contract.py` | `b49d27863a43ac9445314209b29e0da0046f04ab7fb8178fd511fa23a0ca2e1b` |
| `tests/integration/test_phase05_migrations.py` | `a3585da13b8181718c428417ce1f60df05530a35c5ba8b6ce0f005895a8914ac` |
| `tests/integration/test_phase05_operational_crashes.py` | `e6231f65c136b33fca43808bbba3b71d318e2a8bdeb1d0d5030e558bce841b8c` |
| `tests/integration/test_phase05_operational_recovery.py` | `d60ee08d5a45032641c9b82739b9ffd6adcf77d6c7fc23b96be7999fe94ecaeb` |
| `tests/integration/test_phase05_outbox_recovery.py` | `8d330a57fb7e1a969aa4fed3eb5d0ce34ff71a241d1656c7313e183e21138a99` |
| `tests/integration/test_phase05_persistence_contract.py` | `a3d54e1f400c5fd4b4975406ca439126d3fa2bc23d47d9e7a487d22d91174911` |
| `tests/integration/test_phase05_snapshot_replay.py` | `1baee0deb42e51183dab9fa3e228989aa335b2f4cd3313d246fcf20f115e0d8c` |
| `tests/security/test_phase05_isolation.py` | `624dc19e404945d8789af8f1783b65d3d3f3f641139d8e69f52952d8a0ee51a7` |
| `tests/security/test_phase05_operational_isolation.py` | `1ddf00914de4ca0b9e4c2b8fbee3e92e829c03e4965ce2334eb0a1f7dc678aaa` |
| `tests/security/test_secret_hygiene.py` | `f710463ba370a551e93bf2dfb99e766c3af09b9d79f5decdbeefe1a329c8d08e` |
| `tests/unit/test_phase04_readonly_capture_unit.py` | `af8d10e0917a07001e09728fd4ca3e023a7cbd98a5d2eb6109f421885232050a` |
| `tests/unit/test_phase05_canonical.py` | `c761a1448c3ffafc928e46d704453f18b64e1cb6a2b235105770c3c2a3b59021` |
| `tests/unit/test_phase05_clock_randomness.py` | `d75148a8843ecfed0c66f587149c01e2ae696f638ab160da0285547e65255d3d` |
| `tests/unit/test_phase05_repository.py` | `b51a340bac9539e39cebdf1e726ef9da6ab8f7804067b0ae3d1e522c78502608` |
| `tests/unit/test_phase05_schemas.py` | `9d6bcaf53ce0f61afd14a5ce48d965430c18070c88a5ddfa754c3e5b2082ac57` |
| `tests/unit/test_phase05_visibility_evidence.py` | `ef6dcc28c9e6936b0555c5f3db768327540c9299c3af67d3fb576057b72045b9` |

## Schema and registry identities

These schema digests are computed from the committed source using `schema_artifact_bytes`: sorted compact ASCII JSON Schema plus LF. They describe schemas, not live records. All 117 models have collected positive/negative cases in the accepted E suite.

| V1 model | JSON Schema SHA-256 |
| --- | --- |
| `ActorObservationIdentityInputV1` | `bbf66434d47243bf3202bb3889a97653cf72d8e1a18cb6fb150b057b43b5d6c8` |
| `ActorObservationV1` | `420e153b1ecbb6b97d3cf514ca9f993a72726467607726e7494357491f5456ff` |
| `AuthoritativeEventProjectionV1` | `14a66579e5a517a666734bb7db25597168180cc6d727816fb348c7e52f6ca656` |
| `BatchCoordinatesV1` | `157b479636625379bbbafde88a1be0039e5ffd7842eb21b36f99c746128b99a3` |
| `CausalLinkSpecV1` | `cdef77f990c97a9ad66f7a57e62f7db399877cecb882f82a1f9b70d6fdbf2f41` |
| `CausalLinkTypeRowV1` | `8152fc0af8d47fff9453a5589886d4ab35064cc5c5aa1df26a15b91e4df64917` |
| `ClockAdvancedActorProjectionV1` | `d722774239b99b419ac93416158415148e2de5c617c6fcc9cb121ea907c78197` |
| `ClockAdvancedPayloadV1` | `1cc5553077b54f80d240a5c319568adbb0ed155420189ab3205128e49afed8d7` |
| `ClosedRegistrySnapshotV1` | `7c10a3730958fefbb08b46e0e211298f2689e864b0e0b26b6b0a6343e70858db` |
| `CommandEventLocatorV1` | `ed8b64e4d6082262e9ebc51685a2b707c8b2540f8409b5b415e650a80796fc96` |
| `CommandObservationLocatorV1` | `e96f3e182fb82a6e2cfba824f740322002be91fb368341e9d4f3e301dd688665` |
| `CommandScheduleSlotV1` | `29504351e74d0559111a5d96dbfd7112bd12690a0e5493cba3f68b57f2701737` |
| `CommandSchemaRowV1` | `c0e925ca2a3c7652ba43909793e1e6402bd417abef888a6efadff90a010491e0` |
| `CommitBatchIdentityInputV1` | `fe9faeadcefdb68e3750ab995381d300d59824ff1b2627710756aa8d8ba78cdc` |
| `CommitBatchV1` | `bbaba45942b0ddd74a37e1c46e344fb29de0e4e3f1cb2418335b226416268177` |
| `CommitCommandIdentityInputV1` | `c841f4eac284fd31acab040b25d1322145e1b5e4b33bb42a543dd8b84c85b223` |
| `CommitCommandV1` | `eb145fa79c24fc0e07592bdd35f41f32d0becef6b98e1856d2f6df565cf23a01` |
| `CommitDeltaV1` | `a1d102d9d7d005a27f4bb0d78868706b6f50a6608a768f08e9f082d63b4b741f` |
| `CommitReceiptIdentityInputV1` | `37074bb3eab52e22d559d09becff9c101813bd8ac2b5ac04a1bea3c428734db9` |
| `CommitReceiptTerminalProjectionV1` | `9ef00b495f7cb436db6b2554992f91ad42e1dd5c17a6d779d5d0af01b4919aae` |
| `CommitReceiptV1` | `cce2457fe1059772c08141a8804b3db50a4738b74f2df14a66f01ea276c1996f` |
| `CommitRequestContentV1` | `8e60cdc439a5aa9123c39761e42b4847962eceb99247c6c45ad2e28612e222a3` |
| `CommitRequestV1` | `1c496cb5991dd1bed2d879d539057cb494e73ecd96a84914d6291674ba68bb74` |
| `CommittedEventBundleChainInputV1` | `75add14eb8724d58c345264ac42b2df05cd2422288ad3eddf0d1b28d68c4f1a9` |
| `CommittedEventBundleV1` | `d59c130759463050a147a8f22fbe05582e18db9b536fb22adcc31dfec24ccd6e` |
| `CorrelationLinkSpecV1` | `5373ad62603a53d000a9d3ca4e97eee3c31b9ae67bbd600eef7962d6d4447088` |
| `CorrelationLinkTypeRowV1` | `d48803debde5c561fa5649f905cc5373a5d5c2a0805c37fd61103df3785eb490` |
| `DatabaseGenerationIdentityInputV1` | `afacd7b1875e121db6f853db72c9009c2a7732925900b7844d686f2a217a12b3` |
| `DependencyArtifactV1` | `35fa5fa8f6e132b03d592a29253382e7015acd0700f72170713f419a9aa16fee` |
| `DeterministicRandomDrawV1` | `59c299c37ae0f7a2f9c18339b614b93d71afa2c67351ab1a9d783646d24e288a` |
| `EngineStateContentV1` | `5b9f656b7302c1fa1938408d8e1dd8a2f9d86636bc297c191ae88bff098c95f3` |
| `EngineStateV1` | `651d2462632607abb9b9df7986f3696c80819a9e98eff85f04696bd351dd7a6d` |
| `EventChainInputV1` | `c1b5b0dcaff81d22d0e5a86442cf420e38b9ed7366d2577948d99903652fefc4` |
| `EventContentV1` | `9a93bcdc4125499f763de67f27f1974029f7b043528aa52b0bdd77d8dea57a39` |
| `EventRegistryHashRowV1` | `7fcacb1e2f9c376f13ee351ca11abf997c4c0fba7e4fd821351dd23fa127648d` |
| `EventTypeRowV1` | `39c92d18f8525cc8d9cd998a339fb6fcc957e6baf51bd91050d6c6fcc7a8b21a` |
| `EventV1` | `7eb620ab5fcb558c7b36f4e1d294d1305d298c8079c6b602d22cb86ff02f4aab` |
| `EvidenceGraphProjectionV1` | `baf2293562d5f5738328348da0f7b74d2873ba87572d274235bea82798f821e1` |
| `EvidenceReferenceIdentityInputV1` | `41401c4a0c440126305fbbbd7b4b3123f3ae9c017de60323247f517e481f39b0` |
| `EvidenceReferenceV1` | `3e18b6789299d91fdd622ec4773e65b0c64d454686c8c8ae184354b531447c8b` |
| `EvidenceRoleRuleV1` | `490ea801bdef4352afa22ec8e15b070da8c37fbeecde20b99d56edfc43831c7e` |
| `EvidenceSpecV1` | `58a5e417bb76f88b71fce1958764581e033da143275cd6533483313aeed6acba` |
| `ExistingSourceLocatorV1` | `2950556e424f7d066cd48f48ba6066046aea2169ae380f000884a9c47a199a0e` |
| `ExogenousRandomCoordinatesV1` | `8ddff8661b4a4e86b470901faa337636ca9e32b6b40c0590c775e0e9cf242ee3` |
| `ExogenousRandomnessContextV1` | `cd7c88147369353cea2ff336f3a3105b326a31570e3f3f082cd92113327d19c6` |
| `ExpectedCommandV1` | `1bcd0f5699289c0c458df45969d33d4f0ae3d428607578f5b3ee1d5ce73c2095` |
| `ImmutableOutboxProjectionV1` | `aa51633839018665c72ecc92f4dba185c57fa2bd79fcbbcd5467fc300259f157` |
| `ImmutableSourceIdentityInputV1` | `a8a84d1df0552f97bf4feb31aed967ead8b8ab0f4a7509cb852a61ff8c930605` |
| `ImmutableSourceV1` | `9a09860c0665909804a2d3c969b7ad4e7e9fc584b25839ae41441cc611da6ab8` |
| `ImplementationSourceTreeV1` | `a3092aae88592df01707515901530de0d5bff021aa5ce6fa2b891d578360baa5` |
| `LogicalRepositorySnapshotV1` | `90c52610fc4303676f7405c40a7bd857168f5e4b9c38a464557353c4651bf10e` |
| `MatchedScenarioInputV1` | `59a3a4b2f3e201e3fd50b6c16af068ce4e7275834504ded1f7519ae223970f89` |
| `MigrationActiveIdentityV1` | `b73fd23474959c11a43183f35261e92648f841c7ac22ed1b0f021d7794d73853` |
| `MigrationActiveOperationV1` | `f0a8b0aef2019bc31c555c9e0db07dd498889fb839b779a9d7b931c5bab9084f` |
| `MigrationJournalV1` | `0b00ddc36d26fa6f387fa4177864e28e49710e25b06ef2eb0826203f985ddc2b` |
| `MigrationManifestV1` | `8f3f421d8e35d87383fdceb80000c2f3593cd93a994058723396f0936af5e1f5` |
| `MigrationOperationIdentityInputV1` | `bf4030520be8f879ecc18e9a75f9817471ddae298f74e1fd231961d47c370f60` |
| `MigrationRevisionV1` | `34ebd4d6987877caff9c5d16c5d3c7a4326ccd45dc810384b77a33a6fa806a74` |
| `OrderingScheduleIdentityInputV1` | `f0bbe98a2c558f129a7cd98f5e5975b6b14862b57465449f2b6bb2f38ec7e42b` |
| `OrderingScheduleV1` | `fe38760ecb2872f0b9bee159ec18fed1a51940c64b03a435f33322a495fc63d7` |
| `OutboxIdentityInputV1` | `26bffcec209043619ccd39b28b38d970fe1c43b0d12a0e78011ea703bca861a8` |
| `OutboxRecordV1` | `be97e3c939531763c21ca35b77dea23316ed653e305e42274f3e0e974cce700b` |
| `PayloadSchemaRowV1` | `0e45580354b2f5f8c4113ba5200bc06caa48e9ea4d4931e10458305f7b214764` |
| `Phase05ConfigurationInputV1` | `955e7f9c16a4fa1ccaa947d055b241c16f34d523d282720bcd8ee7bfd1a9cf95` |
| `Phase05DeterministicFixtureV1` | `e453c8063f65fe2fc86c3928333920e016d57dd01f8db7ffa094ec79346491ca` |
| `Phase05ExogenousScenarioV1` | `8fea394a5e3c4265820af685af5eeb3301a07ea59a1ea1b8a21f9f546156429e` |
| `Phase05PrehistoryFixtureV1` | `ab187dc9baf63dc0066ef812030104f67b0dfa0ad037501c0d7f934a4962f89b` |
| `PrehistoryProjectionV1` | `6df66563294ff3ae142a737770a21e319b57f4247f41b3fb3ee1ab2a4bf6f762` |
| `PrehistorySourceV1` | `bcc6c1825082eb1b819a2963e7f28f010bab8d49ef39a15c6b887cf826363554` |
| `PrincipalObservationProjectionV1` | `893a0035adb5aaa7525b7041a083ea9e5bb7003e702b417531b04889560f215f` |
| `PrincipalV1` | `f373b9fc0c257a83355fde74f3b6c1d1c90875ce9438da7b45d83b296e95d2e8` |
| `ProjectionSchemaRowV1` | `97e06dc841383b99658e3c560646dc2be162224eabb6942094acb81ae75a08af` |
| `RecoveryVerifiedPayloadV1` | `187e8192512ab272004f8d0e8f3f96fdc78cf6a09359e79a47877e8e5769274c` |
| `RegisteredEventIntentV1` | `e9f7b1b54153698dae2ca7afd8db787808fb4c81ea8db45bc8608e51b5c81bad` |
| `ReplayAttemptV1` | `442da4c5b5602513d48d993d70979614dd04f7c523bcadf91ef69f90b2554a7c` |
| `ReplayCheckpointIdentityInputV1` | `16464c186c292695ad855754b11317a95dcffbbe0b70ec9a23f6d4ea1513b90c` |
| `ReplayCheckpointV1` | `7374386a30dcb0e719e8e7803a6ca42eaf83266d42170649afa1e762b7735354` |
| `ReplayManifestV1` | `ad8702976d232a8a8dc238170d2fc2ffdf390bb9377113a863e87599dd360d90` |
| `RepositoryInitializationDeltaV1` | `94aba319e53f87425c3ec08996e2fd316b1edb1bb3cfbf3ed5ae92537d71c696` |
| `RepositoryManifestProjectionV1` | `9881784bf2072213b48f97f4757633f8c644ed34b63f37fa0c62f1a878cf67fa` |
| `RepositoryMigrationDeltaV1` | `30119983ae6c36154be69bc6cfd044f07050b4c683dfebc4deecdb8275e92c79` |
| `RepositoryTransitionRecordV1` | `7c554bef85252eac0a50e6ba983b7dd5d676341c60ee1278d319c12a913b53fb` |
| `RepositoryTransitionV1` | `3578ef314a4ac0b50b82f72e7e2d09bfdd2ba3d7c1531e487edd9739fb98a9cb` |
| `RunInitializedActorProjectionV1` | `1f4d98546eabc3e01cecda90bfbc6436eaa0862b10abc261d85d667b9aaec7bf` |
| `RunInitializedPayloadV1` | `187150fb70706c0fc75004aba00500e3452752d0f63ceee485046d51d77e6f5e` |
| `SchemaMetaV1` | `a3b0ad7640dc044a2151cda6dc08ac58bc9b94a3d2db483066f663cec05930f6` |
| `SeededPrincipalRankV1` | `88e78c30d5e45c770aedf0f14de629a261c10d6e66f419ea7405a586eb2d372a` |
| `SequenceHeadTransitionProjectionV1` | `22a3d713434da910aa609083159755a2968eee34b6017f58062b3bf0f2865dbb` |
| `SequenceHeadV1` | `60e389999146a073264ae06a5543ccb5cb5ec71b61b574ebe8a3fcbe37165b54` |
| `SimulationRunInputV1` | `18fec2c818e13ee82e50fe61a402ecbca4d11ad828ec5fba968bcdfc92359e0d` |
| `SimulationRunV1` | `e46898336412805b2f33c24ed446c62c3b6fe2f070a7e41622d31ac924344b3b` |
| `SimulationTimestampV1` | `d7836b4fa3f4e82a0da1c0572bbefbb0f4f2aad84817c4903ae9ede3d9f60134` |
| `SnapshotArtifactInventoryV1` | `2ad7a95dd0de393e875f4c4833da9ee68f3c1ff4b8e68f1838b848b8f0c8dbff` |
| `SnapshotArtifactV1` | `79f8316dc9207211142b772721a4fdda66b967305ad1f45d8a7746864c22bf7f` |
| `SnapshotManifestIdentityInputV1` | `44be2a435a252c1dd9eda74a628d901d7a6a0f91cba8f17a08fb0462b566a994` |
| `SnapshotManifestV1` | `c9e6b3e39613247684bc146e3d93d5aa6b7a9f7566610a2759bf2cc6ca77550c` |
| `SourceArtifactV1` | `c06158a59919640edd3650b95fd81b7d8c71a066b8c52fe5d1592fa00b10413e` |
| `SyntheticClaimOwnerProjectionV1` | `e1ab5c89a9afa79367c15c0abb2de4a7997b892b3dd7926514b6cbdaee2b06e4` |
| `SyntheticClaimPayloadV1` | `6bbd8fcf0e37330789e87a056eb8ee03b93a12412ed070c2267965ca2dc04052` |
| `SyntheticClaimRecipientProjectionV1` | `833d07ac49bb19ebf2632dcf5b65accdc91910a95b3830d1d2e2006f155851e2` |
| `SyntheticOccurrenceActorProjectionV1` | `6b60026cd73bd7167f7feb64d161384c06e8e98d856288b2998d60d4a389f49c` |
| `SyntheticOccurrenceAndTransitionCommandPayloadV1` | `5ecb33f93c670f71aff81161e59fcebd670d4e872ac0a9091e865bc5ea6bcb90` |
| `SyntheticOccurrencePayloadV1` | `52a09941017dcaa6d6ce4a5ee3e2a9d8d4f4e4372386c6e7949f16bc674359f3` |
| `SyntheticStateTransitionActorProjectionV1` | `fe7f99dab009936d3e75b951b39917668d15dad2bc0084db04c4845befdaa0e9` |
| `SyntheticStateTransitionPayloadV1` | `e2bfcaa847477caf83de330a6c047efe94ef86a147ced00a7a89b57b6f99f468` |
| `TreatmentIdentityInputV1` | `4807fab926990708ea4520fd17d71c6e167854faed9e4e39f837b602f4bb7e29` |
| `TreatmentRandomCoordinatesV1` | `e9e2a895d8551ea9326b000c3a90c5dc005cbf7269ed68aff4444b730ee5bbfa` |
| `TreatmentRandomnessContextV1` | `0537d46e87fd116732b4bf0d57855cc5baca485887e39d1dada5531db805c8cc` |
| `TypedCausalLinkIdentityInputV1` | `f35456f1cad21537d84402537923282a4c82d02a6bb690c7351fa327b61a0ad7` |
| `TypedCausalLinkV1` | `1ca7b4b029480567d233d91ce59214dea081dc66d3f8024cb186e7c117b6283e` |
| `TypedCorrelationLinkIdentityInputV1` | `ca339be7f83caa649ad2ae7db36f1616543d7500547c508543cf5195057d676d` |
| `TypedCorrelationLinkV1` | `2f4cdcee2bebd03198f768fbb06f1ccbf3a6142406e4ae79a303d70bf4eab393` |
| `VisibilityGrantIdentityInputV1` | `17df58b33c4cada94e46644a3257b725c94193c75c1ae212a2d56b7e74256767` |
| `VisibilityGrantV1` | `57b6e92e62ea7d53d8d359c6542c2c2357ff6cb50307f4f35e401a4b92bd2756` |
| `VisibilityGrantedActorProjectionV1` | `87e736995fc780653a8401a72d2167c74032265b9965a3aff4c7a05c7388632d` |
| `VisibilityGrantedPayloadV1` | `7768b0c66c8cfaf8de3a44a23ea7d8c0d659771b9671cfecd37cbfefa870c24d` |
| `VisibilityRuleRowV1` | `ad0dc7b33d4badeb07c3dd4e516aa71f229dbe7ab25d92eef9c92d140312ed5f` |

The complete closed registry rows below are derived from the committed `closed_registries()` function. The accepted fixture tests exercise the registered commands/events, projections and reference permissions; registry hashes use their implementation-defined domain separation.

- Command registry: `sha256:4e6fbd1ae69c21b75c8154b9115783b8b01c3d36146c6a1776b1e755df094372`.
- Event registry: `sha256:b3ae413109aa4096df91920fc82c67b8d815c4eed495b45250912b4959aada5b`.
- Projection registry: `sha256:927af4bd9cf17f1a5e2e7ae1a9878dba443fc186750f41d96017f6d0d033339c`.

### `causal_link_types` (4 rows)

```json
[
{"event_types":["phase05.synthetic_occurrence_recorded","phase05.synthetic_state_transitioned"],"link_type":"causes","schema_version":"causal-link-type-row-v1"},
{"event_types":["phase05.synthetic_occurrence_recorded","phase05.synthetic_state_transitioned","phase05.visibility_granted"],"link_type":"enables","schema_version":"causal-link-type-row-v1"},
{"event_types":["phase05.recovery_verified"],"link_type":"recovers_from","schema_version":"causal-link-type-row-v1"},
{"event_types":["phase05.synthetic_claim_recorded","phase05.synthetic_occurrence_recorded"],"link_type":"responds_to","schema_version":"causal-link-type-row-v1"}
]
```

### `command_schemas` (6 rows)

```json
[
{"command_schema_id":"phase05.advance_clock.command-v1","event_types":["phase05.clock_advanced"],"payload_schema_id":"clock-advanced-payload-v1","producer_kind":"engine","schema_version":"command-schema-row-v1"},
{"command_schema_id":"phase05.grant_visibility.command-v1","event_types":["phase05.visibility_granted"],"payload_schema_id":"visibility-granted-payload-v1","producer_kind":"engine","schema_version":"command-schema-row-v1"},
{"command_schema_id":"phase05.initialize_run.command-v1","event_types":["phase05.run_initialized"],"payload_schema_id":"run-initialized-payload-v1","producer_kind":"engine","schema_version":"command-schema-row-v1"},
{"command_schema_id":"phase05.record_claim.command-v1","event_types":["phase05.synthetic_claim_recorded"],"payload_schema_id":"synthetic-claim-payload-v1","producer_kind":"actor","schema_version":"command-schema-row-v1"},
{"command_schema_id":"phase05.record_occurrence_and_transition.command-v1","event_types":["phase05.synthetic_occurrence_recorded","phase05.synthetic_state_transitioned"],"payload_schema_id":"synthetic-occurrence-and-transition-command-payload-v1","producer_kind":"engine","schema_version":"command-schema-row-v1"},
{"command_schema_id":"phase05.record_recovery.command-v1","event_types":["phase05.recovery_verified"],"payload_schema_id":"recovery-verified-payload-v1","producer_kind":"engine","schema_version":"command-schema-row-v1"}
]
```

### `correlation_link_types` (3 rows)

```json
[
{"event_types":["phase05.synthetic_occurrence_recorded","phase05.synthetic_state_transitioned"],"link_type":"same_command","schema_version":"correlation-link-type-row-v1"},
{"event_types":["phase05.clock_advanced","phase05.recovery_verified","phase05.synthetic_claim_recorded","phase05.synthetic_occurrence_recorded","phase05.synthetic_state_transitioned","phase05.visibility_granted"],"link_type":"same_commit","schema_version":"correlation-link-type-row-v1"},
{"event_types":["phase05.clock_advanced","phase05.recovery_verified","phase05.synthetic_claim_recorded","phase05.synthetic_occurrence_recorded","phase05.synthetic_state_transitioned","phase05.visibility_granted"],"link_type":"same_simulation_step","schema_version":"correlation-link-type-row-v1"}
]
```

### `event_types` (7 rows)

```json
[
{"causal_link_types":[],"correlation_link_types":["same_commit","same_simulation_step"],"emitter_kind":"engine","event_type":"phase05.clock_advanced","evidence_roles":[],"information_class":"public","payload_schema_id":"clock-advanced-payload-v1","projection_schema_ids":["phase05.clock-advanced.actor-projection-v1"],"random_domains":[],"schema_version":"event-type-row-v1","semantic_class":"engine_control","state_transition_id":"advance_clock","subject_count":0,"visibility_rule_id":"phase05.visibility.public-all-at-source-v1"},
{"causal_link_types":["recovers_from"],"correlation_link_types":["same_commit","same_simulation_step"],"emitter_kind":"engine","event_type":"phase05.recovery_verified","evidence_roles":["provenance"],"information_class":"restricted_research","payload_schema_id":"recovery-verified-payload-v1","projection_schema_ids":[],"random_domains":[],"schema_version":"event-type-row-v1","semantic_class":"recovery_record","state_transition_id":"recovery_count","subject_count":0,"visibility_rule_id":"phase05.visibility.restricted-no-actor-v1"},
{"causal_link_types":[],"correlation_link_types":[],"emitter_kind":"engine","event_type":"phase05.run_initialized","evidence_roles":[],"information_class":"public","payload_schema_id":"run-initialized-payload-v1","projection_schema_ids":["phase05.run-initialized.actor-projection-v1"],"random_domains":[],"schema_version":"event-type-row-v1","semantic_class":"engine_control","state_transition_id":"activate","subject_count":0,"visibility_rule_id":"phase05.visibility.public-all-at-source-v1"},
{"causal_link_types":["responds_to"],"correlation_link_types":["same_commit","same_simulation_step"],"emitter_kind":"actor","event_type":"phase05.synthetic_claim_recorded","evidence_roles":["context","supporting","contradicting","provenance"],"information_class":"actor_private","payload_schema_id":"synthetic-claim-payload-v1","projection_schema_ids":["phase05.synthetic-claim.owner-projection-v1","phase05.synthetic-claim.recipient-projection-v1"],"random_domains":[],"schema_version":"event-type-row-v1","semantic_class":"claim_record","state_transition_id":"sequence_only","subject_count":1,"visibility_rule_id":"phase05.visibility.actor-participants-at-source-v1"},
{"causal_link_types":["causes","enables","responds_to"],"correlation_link_types":["same_commit","same_command","same_simulation_step"],"emitter_kind":"engine","event_type":"phase05.synthetic_occurrence_recorded","evidence_roles":["context","outcome","provenance"],"information_class":"actor_private","payload_schema_id":"synthetic-occurrence-payload-v1","projection_schema_ids":["phase05.synthetic-occurrence.actor-projection-v1"],"random_domains":["phase05_synthetic_occurrence_v1"],"schema_version":"event-type-row-v1","semantic_class":"objective_occurrence","state_transition_id":"sequence_only","subject_count":1,"visibility_rule_id":"phase05.visibility.subject-at-source-explicit-delay-v1"},
{"causal_link_types":["causes","enables"],"correlation_link_types":["same_commit","same_command","same_simulation_step"],"emitter_kind":"engine","event_type":"phase05.synthetic_state_transitioned","evidence_roles":["context","outcome","provenance"],"information_class":"public","payload_schema_id":"synthetic-state-transition-payload-v1","projection_schema_ids":["phase05.synthetic-state-transition.actor-projection-v1"],"random_domains":[],"schema_version":"event-type-row-v1","semantic_class":"objective_state_transition","state_transition_id":"fixture_counter","subject_count":1,"visibility_rule_id":"phase05.visibility.public-all-at-source-v1"},
{"causal_link_types":["enables"],"correlation_link_types":["same_commit","same_simulation_step"],"emitter_kind":"engine","event_type":"phase05.visibility_granted","evidence_roles":[],"information_class":"actor_private","payload_schema_id":"visibility-granted-payload-v1","projection_schema_ids":["phase05.visibility-granted.actor-projection-v1","phase05.synthetic-occurrence.actor-projection-v1"],"random_domains":[],"schema_version":"event-type-row-v1","semantic_class":"engine_control","state_transition_id":"sequence_only","subject_count":1,"visibility_rule_id":"phase05.visibility.named-source-explicit-delay-v1"}
]
```

### `evidence_role_rules` (18 rows)

```json
[
{"event_type":"phase05.recovery_verified","evidence_role":"provenance","evidence_source_type":"event","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"},
{"event_type":"phase05.recovery_verified","evidence_role":"provenance","evidence_source_type":"prehistory","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"},
{"event_type":"phase05.synthetic_claim_recorded","evidence_role":"context","evidence_source_type":"observation","principal_kind":"actor","schema_version":"evidence-role-rule-v1","target_source_type":"observation"},
{"event_type":"phase05.synthetic_claim_recorded","evidence_role":"contradicting","evidence_source_type":"observation","principal_kind":"actor","schema_version":"evidence-role-rule-v1","target_source_type":"observation"},
{"event_type":"phase05.synthetic_claim_recorded","evidence_role":"provenance","evidence_source_type":"observation","principal_kind":"actor","schema_version":"evidence-role-rule-v1","target_source_type":"observation"},
{"event_type":"phase05.synthetic_claim_recorded","evidence_role":"supporting","evidence_source_type":"observation","principal_kind":"actor","schema_version":"evidence-role-rule-v1","target_source_type":"observation"},
{"event_type":"phase05.synthetic_occurrence_recorded","evidence_role":"context","evidence_source_type":"event","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"},
{"event_type":"phase05.synthetic_occurrence_recorded","evidence_role":"context","evidence_source_type":"prehistory","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"},
{"event_type":"phase05.synthetic_occurrence_recorded","evidence_role":"outcome","evidence_source_type":"event","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"},
{"event_type":"phase05.synthetic_occurrence_recorded","evidence_role":"outcome","evidence_source_type":"prehistory","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"},
{"event_type":"phase05.synthetic_occurrence_recorded","evidence_role":"provenance","evidence_source_type":"event","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"},
{"event_type":"phase05.synthetic_occurrence_recorded","evidence_role":"provenance","evidence_source_type":"prehistory","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"},
{"event_type":"phase05.synthetic_state_transitioned","evidence_role":"context","evidence_source_type":"event","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"},
{"event_type":"phase05.synthetic_state_transitioned","evidence_role":"context","evidence_source_type":"prehistory","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"},
{"event_type":"phase05.synthetic_state_transitioned","evidence_role":"outcome","evidence_source_type":"event","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"},
{"event_type":"phase05.synthetic_state_transitioned","evidence_role":"outcome","evidence_source_type":"prehistory","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"},
{"event_type":"phase05.synthetic_state_transitioned","evidence_role":"provenance","evidence_source_type":"event","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"},
{"event_type":"phase05.synthetic_state_transitioned","evidence_role":"provenance","evidence_source_type":"prehistory","principal_kind":"engine","schema_version":"evidence-role-rule-v1","target_source_type":"event"}
]
```

### `payload_schemas` (8 rows)

```json
[
{"field_names":["schema_version","delta_us","from_simulation_time_us","to_simulation_time_us","from_day","to_day","from_round","to_round","from_tick","to_tick"],"json_schema_sha256":"sha256:1cc5553077b54f80d240a5c319568adbb0ed155420189ab3205128e49afed8d7","payload_schema_id":"clock-advanced-payload-v1","schema_version":"payload-schema-row-v1"},
{"field_names":["schema_version","recovery_kind","recovered_through_sequence","recovered_event_hash","repository_terminal_before"],"json_schema_sha256":"sha256:187e8192512ab272004f8d0e8f3f96fdc78cf6a09359e79a47877e8e5769274c","payload_schema_id":"recovery-verified-payload-v1","schema_version":"payload-schema-row-v1"},
{"field_names":["schema_version","run_input_sha256","epoch_time_us","final_block_height","behavioral_measurement_start_height","run_creation_schema_revision","run_creation_migration_manifest_sha256","current_schema_revision","current_schema_manifest_sha256","prehistory_source_ids"],"json_schema_sha256":"sha256:187150fb70706c0fc75004aba00500e3452752d0f63ceee485046d51d77e6f5e","payload_schema_id":"run-initialized-payload-v1","schema_version":"payload-schema-row-v1"},
{"field_names":["schema_version","claim_code","claimed_value","about_observation_id"],"json_schema_sha256":"sha256:6bbd8fcf0e37330789e87a056eb8ee03b93a12412ed070c2267965ca2dc04052","payload_schema_id":"synthetic-claim-payload-v1","schema_version":"payload-schema-row-v1"},
{"field_names":["schema_version","occurrence","transition"],"json_schema_sha256":"sha256:5ecb33f93c670f71aff81161e59fcebd670d4e872ac0a9091e865bc5ea6bcb90","payload_schema_id":"synthetic-occurrence-and-transition-command-payload-v1","schema_version":"payload-schema-row-v1"},
{"field_names":["schema_version","occurrence_code","public_value"],"json_schema_sha256":"sha256:52a09941017dcaa6d6ce4a5ee3e2a9d8d4f4e4372386c6e7949f16bc674359f3","payload_schema_id":"synthetic-occurrence-payload-v1","schema_version":"payload-schema-row-v1"},
{"field_names":["schema_version","counter_id","previous_value","delta","new_value"],"json_schema_sha256":"sha256:e2bfcaa847477caf83de330a6c047efe94ef86a147ced00a7a89b57b6f99f468","payload_schema_id":"synthetic-state-transition-payload-v1","schema_version":"payload-schema-row-v1"},
{"field_names":["schema_version","source_event_id","grantee_principal_id","projection_schema_id","availability_mode"],"json_schema_sha256":"sha256:7768b0c66c8cfaf8de3a44a23ea7d8c0d659771b9671cfecd37cbfefa870c24d","payload_schema_id":"visibility-granted-payload-v1","schema_version":"payload-schema-row-v1"}
]
```

### `projection_schemas` (7 rows)

```json
[
{"event_type":"phase05.clock_advanced","field_names":["schema_version","record_kind","event_type","from_simulation_time_us","to_simulation_time_us","from_day","to_day","to_round","to_tick"],"json_schema_sha256":"sha256:d722774239b99b419ac93416158415148e2de5c617c6fcc9cb121ea907c78197","projection_schema_id":"phase05.clock-advanced.actor-projection-v1","schema_version":"projection-schema-row-v1"},
{"event_type":"phase05.run_initialized","field_names":["schema_version","record_kind","event_type","run_id","epoch_time_us","behavioral_measurement_start_height"],"json_schema_sha256":"sha256:1f4d98546eabc3e01cecda90bfbc6436eaa0862b10abc261d85d667b9aaec7bf","projection_schema_id":"phase05.run-initialized.actor-projection-v1","schema_version":"projection-schema-row-v1"},
{"event_type":"phase05.synthetic_claim_recorded","field_names":["schema_version","record_kind","event_type","claimant_principal_id","subject_principal_ids","claim_code","claimed_value","about_observation_id"],"json_schema_sha256":"sha256:e1ab5c89a9afa79367c15c0abb2de4a7997b892b3dd7926514b6cbdaee2b06e4","projection_schema_id":"phase05.synthetic-claim.owner-projection-v1","schema_version":"projection-schema-row-v1"},
{"event_type":"phase05.synthetic_claim_recorded","field_names":["schema_version","record_kind","event_type","claimant_principal_id","subject_principal_ids","claim_code","claimed_value"],"json_schema_sha256":"sha256:833d07ac49bb19ebf2632dcf5b65accdc91910a95b3830d1d2e2006f155851e2","projection_schema_id":"phase05.synthetic-claim.recipient-projection-v1","schema_version":"projection-schema-row-v1"},
{"event_type":"phase05.synthetic_occurrence_recorded","field_names":["schema_version","record_kind","event_type","occurrence_code","public_value","subject_principal_ids"],"json_schema_sha256":"sha256:6b60026cd73bd7167f7feb64d161384c06e8e98d856288b2998d60d4a389f49c","projection_schema_id":"phase05.synthetic-occurrence.actor-projection-v1","schema_version":"projection-schema-row-v1"},
{"event_type":"phase05.synthetic_state_transitioned","field_names":["schema_version","record_kind","event_type","counter_id","previous_value","delta","new_value"],"json_schema_sha256":"sha256:fe7f99dab009936d3e75b951b39917668d15dad2bc0084db04c4845befdaa0e9","projection_schema_id":"phase05.synthetic-state-transition.actor-projection-v1","schema_version":"projection-schema-row-v1"},
{"event_type":"phase05.visibility_granted","field_names":["schema_version","record_kind","event_type","source_event_id","grantee_principal_id","projection_schema_id","availability_mode"],"json_schema_sha256":"sha256:87e736995fc780653a8401a72d2167c74032265b9965a3aff4c7a05c7388632d","projection_schema_id":"phase05.visibility-granted.actor-projection-v1","schema_version":"projection-schema-row-v1"}
]
```

### `visibility_rules` (5 rows)

```json
[
{"event_types":["phase05.synthetic_claim_recorded"],"schema_version":"visibility-rule-row-v1","visibility_rule_id":"phase05.visibility.actor-participants-at-source-v1"},
{"event_types":["phase05.visibility_granted"],"schema_version":"visibility-rule-row-v1","visibility_rule_id":"phase05.visibility.named-source-explicit-delay-v1"},
{"event_types":["phase05.clock_advanced","phase05.run_initialized","phase05.synthetic_state_transitioned"],"schema_version":"visibility-rule-row-v1","visibility_rule_id":"phase05.visibility.public-all-at-source-v1"},
{"event_types":["phase05.recovery_verified"],"schema_version":"visibility-rule-row-v1","visibility_rule_id":"phase05.visibility.restricted-no-actor-v1"},
{"event_types":["phase05.synthetic_occurrence_recorded"],"schema_version":"visibility-rule-row-v1","visibility_rule_id":"phase05.visibility.subject-at-source-explicit-delay-v1"}
]
```

## Limitations

Phase 5 does not yet implement economic behavior, an LLM decision loop, Bitcoin payment execution or wallet-policy comparison. Those belong to future phases. Synthetic fixture success does not establish privacy outcomes, economic validity or learned behavior. Wallet references remain neutral structural identifiers.

Replay proves consistency with recorded data and retained commitments; seedless verification does not prove possession or correctness of a raw experimental seed. Process-crash tests do not establish physical power-loss durability on every filesystem. The local filesystem security scope assumes the reviewed trusted-host/single-operator model. The lock and exercised environment target CPython 3.12.13 on Linux x86_64. A future source/dependency/schema change requires separate provenance/run-identity review and its own validation.

Local private/raw validation artifacts are intentionally excluded from Git. The public record contains source identities, report hashes, sanitized counts and reproducible test definitions; it does not distribute private captures, live capability material or runtime databases. The approved Phase 5 plan retains its historical planning-boundary implementation wording; this evidence and the current project status documents record the subsequent approval.

## Status

At the reviewed evidence/status commit `bbb1986ac4c5095e9b65e5e37b2904b3a55a4294`, Checkpoints A–F were complete and Phase 5 implementation was `READY_FOR_REVIEW`. The later independent final technical review found no blocking issue. On `2026-09-29`, the operator explicitly approved the Phase 5 implementation represented by implementation commit `3458486bbe38c8a31eacb73413e68f7b279800b4` and the reviewed evidence/status commit. This external approval occurred after that evidence commit; it does not revise its historical status.

Phase 5 plan: `APPROVED`. Phase 5 implementation: `APPROVED`. Phase 6 plan and implementation: `NOT_STARTED`. The next permitted activity is a separate Phase 6 planning-only run. No push was performed.
