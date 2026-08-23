# Phase 5 Plan — Event Engine and Persistence

- Plan status: `PLAN_READY_FOR_REVIEW`
- Implementation status: `NOT_STARTED`
- Planning date: `2026-07-28`
- Planning base: `076bdb0b5a88c7a94d860be066aa92ad04b72e49`
- Approved predecessor: Phase 4 plan and implementation `APPROVED`
- Approved Phase 4 runtime/source commit: `ab747675a6e37f058f386ac2d9c8d187d8b50667`
- Approved Phase 4 implementation tree: `aaf74da634315fd03543f966462b1a97634ee075`
- Reviewed Phase 4 evidence commit: `e95f26d0f3ea0e94221122c13d1d8c2d2cdd0eea`
- Reviewed Phase 4 evidence tree: `528cec5f22323a6c3cc3aff0fcdcb5c6ce2bc305`
- Canonical architecture: `IMPLEMENTATION_PHASES.md`
- Approved cognitive architecture: `docs/architecture/agent-cognitive-architecture.md`
- Baseline runtime: CPython `3.12.13`; Bitcoin Core `30.3` regtest remains outside the Phase 5 write boundary
- Review gate: this plan requires explicit approval before Phase 5 implementation may begin

## 1. Normative terminology

Within Phase 5, an unqualified **transaction** is always a SQLite database transaction. A Bitcoin transaction is always named explicitly as a **Bitcoin transaction**.

Phase 5 creates, constructs, signs, broadcasts, observes, or mines no new Bitcoin transaction. It does not call Bitcoin Core, mutate a Core wallet, create an address or UTXO, change a reservation or persistent Core lock, or advance the blockchain.

## 2. Precise objective

Implement the deterministic event and persistence substrate required by later economy, cognition, government, evaluator, replay, and research phases without implementing any of those later behaviours.

The Phase 5 substrate must provide:

- one authoritative deterministic simulation clock;
- domain-separated HMAC-SHA256 randomness;
- a separately owned SQLite repository with reviewed SQLAlchemy models and Alembic migrations;
- append-only authoritative events;
- actor-specific immutable observations;
- explicit visibility grants and temporal visibility validation;
- immutable source identifiers and evidence references;
- separate typed causal and correlation links;
- one-writer enforcement and deterministic concurrent-submission ordering;
- atomic engine-state, event, observation, visibility, evidence, link, receipt, and outbox commits;
- database-authoritative, append-only JSONL materialization through a transactional outbox;
- deterministic logical snapshots and manifests;
- exact crash recovery and replay;
- read-only research/evaluator-compatible projections; and
- strict separation among objective truth, actor observations, recorded claims, and future beliefs.

Phase 5 must make this future trace reconstructable without implementing cognition:

```text
authoritative event
→ what each principal could observe at that simulation time
→ immutable evidence/source identifiers
→ a later decision or cognitive reference
```

## 3. Scientific rationale and authority boundary

An authoritative event states that the deterministic engine committed an occurrence or state transition. For an event with semantic class `claim_record`, the authoritative fact is only that the claim was made; the claim content is not promoted to objective truth.

An `ActorObservationV1` is a field-allowlisted projection that a specific actor was permitted to see. It is neither the full event nor an actor belief. Later memory, belief, reflection, relationship, government, and evaluator phases must reference these immutable sources rather than invent identifiers or inferring visibility from table access.

Phase 5 owns event truth, engine-control state, visibility history, source registration, and structural link validity. It does not decide whether a future claim is credible, whether a belief is correct, whether a relationship should change, or whether an observed pattern improves privacy.

## 4. Dependencies, source of truth, and approval gates

Implementation may begin only when:

1. this exact plan is explicitly approved;
2. Phase 4 plan and implementation remain `APPROVED`;
3. the implementation starts from the committed plan-approval boundary;
4. the Phase 1 strict-schema, configuration, credential, redaction, filesystem, and secret-scanning contracts remain intact;
5. the Phase 3 bootstrap and Phase 4 adoption identities remain available as immutable prehistory anchors;
6. current Phase 4 source and tests remain authoritative for actor principal, wallet ownership, and repository isolation;
7. no unrelated workspace project is modified; and
8. no Phase 6 or later schema or behaviour is introduced.

The approved roadmap fixes SQLAlchemy repositories and Alembic migrations. The implementation plan pins:

- SQLAlchemy `2.0.51`, the latest stable 2.0 release at planning time: <https://pypi.org/project/SQLAlchemy/2.0.51/>;
- Alembic `1.18.5`, the latest stable release at planning time: <https://pypi.org/project/alembic/1.18.5/>;
- CPython exactly `3.12.13`;
- Pydantic `2.11.7` and PyYAML `6.0.2` unchanged; and
- all transitive artifacts in a regenerated hash-locked dependency file.

The implementation evidence must freeze the exact `sqlite3.sqlite_version`, SQLAlchemy, Alembic, Mako, greenlet if present, and every other resolved artifact. A prerelease, yanked release, unpinned dependency, network-fetched test dependency, or mutable version range is forbidden.

Preparing this plan authorizes no dependency edit, migration, database, runtime module, test, service, Docker operation, Core operation, or ignored run artifact.

## 5. Exact scope

### 5.1 Included

- Strict Pydantic schemas and shared deterministic encoding primitives.
- A Phase 5 engine-state repository separate from the Phase 4 gateway repository.
- A simulation run identity, capability-independent principal identities, prehistory anchors, engine state, and sequence head.
- `EventV1`, `ActorObservationV1`, `VisibilityGrantV1`, `EvidenceReferenceV1`, `TypedCausalLinkV1`, and `TypedCorrelationLinkV1`.
- Internal immutable-source, idempotent-commit, outbox, migration, snapshot, and replay records required to operate those schemas safely.
- A single-writer commit service and read-only projection service.
- The exact closed migration-owned command, event, payload, projection, visibility, evidence-role, and link registries in Section 12.3, with no runtime extension.
- A deterministic fixture with engine-control events, objective events, a recorded claim, actor projections, evidence references, causal links, and correlations.
- Migration upgrade/downgrade, recovery, snapshot, and replay tooling scoped to the Phase 5 repository.
- Tests and sanitized evidence proving deterministic and security properties.

### 5.2 Explicit non-goals

Phase 5 does not add:

- goods, inventory, work, prices, invoices, delivery, tax, debt, welfare, needs, obligations, or any economy state;
- a Bitcoin transaction, PSBT, signing, finalization, preflight, broadcast, mempool watcher, mining, block creation, fee logic, automatic coin selection, input selection, output recommendation, or transaction recommendation;
- a Core RPC operation, gateway actor route, wallet operation, address, UTXO, reservation, Core lock, or wallet-state mutation;
- OpenRouter, an LLM client, a prompt, a model call, `AgentDecisionV1`, or recorded model output;
- cognitive memory, episodic memory, reflective insight, speculation, belief, belief revision, goal, plan, plan step, relationship, need, obligation, knowledge-sharing, or reflection schemas;
- government observations, hypotheses, claims, investigations, sanctions, or policy;
- evaluator judgments, TxPrivScore, clustering, Boltzmann, metrics, or causal conclusions;
- administrator queries, output profiles, village-centre adjudication, or public export;
- the Phase 11 operational Core-volume snapshot/clone/CLI system;
- Kafka, Redis, a message broker, remote replication, distributed consensus, a distributed lock, or production multi-user infrastructure; or
- Phase 6 planning or implementation.

## 6. Compatibility with approved Phase 1–4 interfaces

### 6.1 Phase 1 security and schema conventions

All Phase 5 models use strict, frozen Pydantic configuration with `extra="forbid"`, hidden inputs in validation errors, bounded fields, and no floats. Paths are explicit; no environment discovery, shared `.env`, caller-selected database URL, implicit home-directory lookup, or credential-shaped configuration field is accepted.

The Phase 1 secret registry and recursive scanner must cover the master seed while it is in memory, synthetic capability canaries used by tests, database error output, JSONL, snapshots, manifests, logs, and evidence. Errors use stable safe codes and never include SQL text with values, payload contents, paths outside safe labels, capabilities, seeds, or external-library exception text.

### 6.2 Phase 3 and Phase 4 prehistory

Phase 3 bootstrap and Phase 4 adoption are prehistory, not Phase 5 behavioural events. Phase 5 registers two immutable `PrehistorySourceV1` anchors:

- `phase3_bootstrap_checkpoint`; and
- `phase4_actor_wallet_adoption`.

They retain distinct source kinds, hashes, final height `102`, behavioral measurement start height `103`, and `behavioral=false`. Phase 5 does not synthesize event sequences for the 102 bootstrap blocks, the bootstrap distribution, descriptor adoption, wallet creation, address import, rescan, or existing reservations.

The first Phase 5 event has sequence `1` and origin `phase05_simulation`. No prehistory source may be silently reclassified as a later behavioural event.

### 6.3 Principal identity without capabilities

Phase 5 principal records use only:

- `engine` with fixed ordinal `0`; and
- the fifteen canonical actor ordinals `0..14`.

`principal_id` is derived from the Phase 5 run identity key under Section 11. It is not derived from a Phase 4 capability, capability fingerprint, wallet root, passphrase, wallet handle, address handle, descriptor, actor identifier string, or private manifest row.

Raw capabilities and every capability-derived secret are forbidden from events, observations, visibility grants, evidence references, links, SQLite, JSONL, snapshots, manifests, logs, exceptions, evidence, and model-facing records. Phase 5 never reads or mounts the capability bundle.

### 6.4 Wallet-container references

Phase 5 implements no wallet observation. It freezes only a neutral opaque identifier for a Phase 4 wallet container:

```text
wallet_container_ref = "wallet_container_hmac256:" + LOWERHEX(
    HMAC-SHA256(
        key=run_identity_key,
        message=ASCII("bvs-phase05-wallet-container-ref-v1")
                || NUL
                || RAW_DIGEST(principal_id)
                || U16_BE(wallet_ordinal)
    )
)
```

`wallet_container_ref` identifies only the capability-independent principal-plus-wallet-ordinal container. It contains no time coordinate and is not evidence that a balance, UTXO, address, reservation, Core lock, Bitcoin transaction, or any other wallet fact existed. The private adapter may eventually map that reference to a Phase 4 wallet handle, but the capability, capability fingerprint, Core name, passphrase, descriptor, private key, and capability-derived secret never cross the adapter.

A future wallet fact requires its own separately reviewed authoritative event, actor observation or immutable source record with an immutable ID, content hash, simulation time and sequence, visibility rule, and provenance. Phase 5 creates no Phase 4 adapter, wallet table, wallet event, wallet observation, or wallet fact.

### 6.5 Separate repository ownership

The Phase 4 SQLite repository at `/var/lib/bitcoin-gateway/phase-04/actor-wallets-v1.sqlite3` remains owned exclusively by the gateway.

Phase 5 must not:

- open it, attach it, migrate it, copy it, query it, mount it, or share a SQLAlchemy engine with it;
- import `ActorWalletRepository` into the Phase 5 engine or persistence package;
- reinterpret its private ownership rows as actor belief, actor observation, public truth, or Phase 5 world state; or
- include its bytes, WAL, SHM, rows, paths, capabilities, handles, or private fingerprints in a Phase 5 snapshot or JSONL file.

No read-only integration boundary is introduced in Phase 5. Future wallet facts require a separately reviewed, actor-authorized adapter plan.

The two approved Phase 7 prerequisites remain unchanged and outside Phase 5: future outgoing-payment history must accept a normal `send` entry whose address is an external recipient, and future behavioral transaction decisions must derive or update address receive/spend counts and first/last block heights from factual chain history. Recording this boundary neither plans nor implements Phase 7.

## 7. Expected implementation files

An approved implementation is expected to add:

```text
src/bitcoin_village/domain/__init__.py
src/bitcoin_village/domain/event_schemas.py
src/bitcoin_village/engine/__init__.py
src/bitcoin_village/engine/clock.py
src/bitcoin_village/engine/randomness.py
src/bitcoin_village/engine/writer.py
src/bitcoin_village/engine/replay.py
src/bitcoin_village/persistence/__init__.py
src/bitcoin_village/persistence/canonical.py
src/bitcoin_village/persistence/database.py
src/bitcoin_village/persistence/models.py
src/bitcoin_village/persistence/repository.py
src/bitcoin_village/persistence/outbox.py
src/bitcoin_village/persistence/snapshot.py
src/bitcoin_village/persistence/migrations.py
migrations/alembic.ini
migrations/env.py
migrations/script.py.mako
migrations/versions/p05_0001_event_store.py
migrations/versions/p05_0002_append_only_guards.py
scenarios/events/phase05_deterministic_fixture_v1.yaml
tests/unit/test_phase05_canonical.py
tests/unit/test_phase05_clock_randomness.py
tests/unit/test_phase05_schemas.py
tests/unit/test_phase05_visibility_evidence.py
tests/unit/test_phase05_repository.py
tests/integration/test_phase05_atomic_writer.py
tests/integration/test_phase05_outbox_recovery.py
tests/integration/test_phase05_migrations.py
tests/integration/test_phase05_snapshot_replay.py
tests/security/test_phase05_isolation.py
tests/e2e/test_phase05_event_persistence.py
```

Expected modifications are limited to dependency inputs/locks, `pyproject.toml`, package exports if required, project status documents, and the Phase 5 evidence file. No Compose, Docker, gateway, Phase 1–4 migration, actor-wallet source, Core configuration, wallet scenario, or Phase 4 test is modified.

These files may implement only the exact Section 12.3 registries and synthetic fixture schemas. They may not add a generic runtime registry API or invent a payload, event, projection field, state transition, command, emitter kind, visibility rule, or later-phase domain type.

## 8. Storage layout and file security

The caller supplies a validated run storage root under the already ignored project-local `runs/` directory. Production code accepts no arbitrary SQLite URL.

```text
runs/<run_id>/
├── phase-05/
│   ├── event-engine-v1.sqlite3
│   ├── event-engine-v1.sqlite3-wal
│   ├── event-engine-v1.sqlite3-shm
│   ├── events-v1.jsonl
│   ├── writer-v1.lock
│   ├── migration/
│   ├── replay/
│   └── snapshots/
└── private-input/
```

The run directory and subdirectories are mode `0700`; regular files are mode `0600`, owned by the effective user, non-symlink, and one-link. Process umask is `0077`. Runtime code validates every path component by descriptor and rejects links, non-directories, wrong owners, wrong modes, path traversal, and alternate final names.

The 32-byte master seed enters only through a protected anonymous input owned by the local operator. Phase 5 stores only its commitment. The raw seed and derived HMAC keys are bounded mutable buffers cleared on every exit path. Restarting live execution requires resupplying the same seed and matching the commitment. Replay consumes recorded deterministic draws and does not require the raw seed.

## 9. Canonical types and serialization

### 9.1 Primitive encodings

- `NUL` is one `0x00` byte.
- `U16_BE`, `U32_BE`, and `U64_BE` encode unsigned integers in exactly 2, 4, and 8 big-endian bytes.
- `LP(value)` is `U32_BE(len(value)) || value`.
- `RAW_DIGEST("prefix:<64 lowercase hex>")` is the 32 decoded digest bytes after validating the exact prefix and lowercase form.
- Boolean values are never accepted where an integer is expected.
- Authoritative integers are bounded to signed SQLite 64-bit range; identifiers and sequence values additionally require the non-negative bounds specified by their schemas.

### 9.2 `canonical_json_nfc_ascii_sorted_v1`

Hashed JSON bytes are:

- produced from strict validated models or explicitly typed dictionaries;
- limited recursively to `null`, booleans, signed 64-bit integers, strings, arrays, and objects;
- free of floats, decimals, bytes, tuples after model dumping, sets, NaN, and infinity;
- keyed only by ASCII lower-snake-case schema field names;
- required to contain Unicode strings already normalized to NFC and no surrogate code points;
- serialized by CPython `3.12.13` with `ensure_ascii=True`, `allow_nan=False`, `sort_keys=True`, and separators `(",", ":")`;
- encoded as ASCII with lowercase hexadecimal escapes as produced by that pinned serializer; and
- hashed without a BOM, insignificant whitespace, or trailing newline.

Arrays preserve schema-defined semantic order. Unordered collections are rejected rather than sorted implicitly. Persisted standalone JSON and every JSONL record add exactly one `0x0a` LF after the canonical bytes; the LF is excluded from content hashes unless a formula explicitly says `line_bytes`.

Batch, command, request, receipt, event-intent, and registry hashes consume only their exact strict models. A caller object containing an authority-bearing identifier, rank, ordinal, timestamp, emitter, subject tuple, schema selector, or insertion coordinate is rejected before canonicalization rather than accepted and stripped. Stored content hashes are recomputed from the typed content; a supplied hash never substitutes for canonical bytes.

Golden vectors must cover ASCII, non-ASCII NFC, rejected NFD, control characters, non-BMP text, minimum/maximum integers, booleans versus integers, key order, arrays, empty objects, and every rejected type.

## 10. Authoritative clock

`SimulationTimestampV1` freezes:

- `simulation_time_us`: unsigned 64-bit Unix microseconds from the configured simulation epoch;
- `day`: unsigned 32-bit, exactly `(simulation_time_us - epoch_time_us) // 86_400_000_000`;
- `phase_id`: an ASCII safe identifier bound by the immutable run lifecycle policy;
- `phase_ordinal`: unsigned 16-bit and exactly the configured ordinal for `phase_id`;
- `round`: unsigned 32-bit;
- `tick`: unsigned 64-bit monotonic logical tick; and
- `insertion_ordinal`: unsigned 32-bit assigned only by the writer after the complete command and event order is known.

The initial `epoch_time_us` is the approved Phase 3 final mock time multiplied by `1_000_000`. Phase 5 records it as an input identity but does not call `setmocktime`.

Clock rules:

1. only the single writer may change `EngineStateV1`;
2. time advances only through a validated explicit engine command with a non-negative integer microsecond delta;
3. a zero-duration command may advance only round or tick in Phase 5 and may not regress any coordinate;
4. sequence order is authoritative when multiple events share one simulation time;
5. no producer, actor, model, asynchronous worker, external caller, command payload, or event intent may supply `insertion_ordinal`;
6. the batch base coordinate `(simulation_time_us, day, phase_ordinal, round, tick)` may not regress across sequence, while `insertion_ordinal` restarts at `0` for each batch and is contiguous inside that batch;
7. sequence remains the final total-order tie-breaker across distinct batches with the same base coordinate;
8. wall-clock time, process start time, filesystem time, and SQL default timestamps are absent from authoritative tables and hashes; and
9. operational diagnostics may use wall time only outside deterministic database, JSONL, snapshot, replay, and comparison surfaces.

## 11. Run identity, HMAC randomness, and identifiers

### 11.1 Master-seed commitment and run identity

```text
seed_commitment_digest = SHA256(
    ASCII("bvs-phase05-master-seed-commitment-v1")
    || NUL
    || master_seed_32
)

master_seed_commitment =
    "sha256:" + LOWERHEX(seed_commitment_digest)

run_input_sha256 =
    "sha256:" + LOWERHEX(
        SHA256(canonical_json(SimulationRunInputV1))
    )

run_id_digest = SHA256(
    ASCII("bvs-phase05-run-id-v1")
    || NUL
    || RAW_DIGEST(run_input_sha256)
)

run_id = "run_sha256:" + LOWERHEX(run_id_digest)
```

`SimulationRunInputV1` has exactly these fields:

| Field | Exact value or responsibility |
| --- | --- |
| `schema_version` | literal `simulation-run-input-v1` |
| `scenario_schema_id` | literal `phase05-deterministic-fixture-v1` in the Phase 5 fixture |
| `scenario_sha256` | canonical fixture-input hash |
| `configuration_sha256` | canonical non-secret configuration hash |
| `source_tree_sha256` | immutable implementation source-tree identity |
| `dependency_lock_sha256` | exact dependency-lock hash |
| `phase3_prehistory_source_id` | immutable Phase 3 checkpoint source |
| `phase3_prehistory_source_sha256` | immutable Phase 3 checkpoint content hash |
| `phase4_prehistory_source_id` | immutable Phase 4 adoption source |
| `phase4_prehistory_source_sha256` | immutable Phase 4 adoption content hash |
| `final_block_height` | literal `102` |
| `behavioral_measurement_start_height` | literal `103` |
| `epoch_time_us` | approved Phase 3 final mock time multiplied by `1_000_000` |
| `clock_policy_id` | literal `phase05-simulation-clock-v1` |
| `randomness_policy_id` | literal `phase05-hmac-sha256-v1` |
| `canonicalization_policy_id` | literal `canonical_json_nfc_ascii_sorted_v1` |
| `event_registry_sha256` | closed Section 12.3 event-registry hash |
| `projection_registry_sha256` | closed Section 12.3 projection-registry hash |
| `command_registry_sha256` | closed Section 12.3 command-registry hash |
| `run_creation_migration_manifest_sha256` | immutable migration-manifest identity at run creation |
| `run_creation_schema_revision` | immutable schema revision at run creation |
| `master_seed_commitment` | Section 11.1 commitment; never the raw seed |

`run_creation_migration_manifest_sha256` and `run_creation_schema_revision` participate in `run_input_sha256` and `run_id`, anchor sequence-one event and JSONL chains, and remain immutable for the run's lifetime. Every later migration must preserve them verbatim.

The separate `current_schema_revision` and `current_schema_manifest_sha256` describe the database currently being opened. They are stored in `SchemaMetaV1`, snapshots, replay manifests, migration journals, repository projections, and evidence, but not in `SimulationRunInputV1`. They may change only through an explicitly reviewed migration and never rewrite `run_id`, either creation identity, any chain anchor, historical event/outbox/JSONL bytes, a prior source ID, or a prior receipt.

Same seed plus byte-identical `SimulationRunInputV1` produces the same run ID. A different seed produces a different commitment and run ID. An existing run directory with the same ID must verify exactly; it is never silently overwritten. `SimulationRunInputV1` contains no raw seed, current mutable schema identity, capability, capability fingerprint, or capability-derived material.

### 11.2 Run keys and named randomness

```text
run_identity_key = HMAC-SHA256(
    key=master_seed_32,
    message=ASCII("bvs-phase05-run-identity-key-v1")
            || NUL
            || run_id_digest
)

run_randomness_key = HMAC-SHA256(
    key=master_seed_32,
    message=ASCII("bvs-phase05-run-randomness-key-v1")
            || NUL
            || run_id_digest
)

random_message =
    ASCII("bvs-phase05-random-draw-v1")
    || NUL
    || LP(ASCII(domain))
    || U64_BE(simulation_time_us)
    || U32_BE(day)
    || U16_BE(phase_ordinal)
    || U32_BE(round)
    || U64_BE(tick)
    || LP(UTF8_NFC(entity_id))
    || LP(UTF8_NFC(decision_id))
    || U32_BE(draw_index)

random_output_32 = HMAC-SHA256(
    key=run_randomness_key,
    message=random_message
)
```

Every domain is a reviewed ASCII identifier and includes its owning phase. The full coordinates and lowercase 64-hex output are stored in the event's `DeterministicRandomDrawV1`; keys and seed are not.

For a uniform integer in `[0, upper_bound)`, interpret the output as a big-endian unsigned 256-bit integer, accept only values below `2^256 - (2^256 mod upper_bound)`, and increment `draw_index` on rejection. Modulo reduction without rejection is forbidden.

For `seeded_principal_rank`, the named-draw coordinates are exactly:

```text
domain             = "phase05_principal_rank_v1"
simulation_time_us = CommitBatchV1.coordinates.simulation_time_us
day                = CommitBatchV1.coordinates.day
phase_ordinal      = CommitBatchV1.coordinates.phase_ordinal
round              = CommitBatchV1.coordinates.round
tick               = CommitBatchV1.coordinates.tick
entity_id          = principal_id
decision_id        = batch_id
draw_index         = 0
```

There is exactly one principal-rank draw for each distinct `(run_id, batch_id, principal_id)`. The full 32-byte output is recorded in `SeededPrincipalRankV1`; repeated commands from the same principal reuse that one rank. Principal order is the lexicographic order of the full rank bytes with raw `principal_id` digest as the impossible-collision tie-breaker. Process scheduling, response arrival, command arrival, and collection iteration never determine rank.

### 11.3 Full-length identifiers

All Phase 5 identifiers use full 256-bit lowercase digests. Collisions, same identifier with different content, invalid prefixes, or stored/recomputed mismatches fail closed; no prefix is lengthened ad hoc.

```text
principal_id =
    "principal_hmac256:" + LOWERHEX(
        HMAC-SHA256(
            key=run_identity_key,
            message=ASCII("bvs-phase05-principal-v1")
                    || NUL
                    || LP(ASCII(principal_kind))
                    || U16_BE(principal_ordinal)
        )
    )

prehistory_source_id =
    "prehistory_sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-prehistory-source-v1")
            || NUL
            || LP(ASCII(source_kind))
            || RAW_DIGEST(source_sha256)
        )
    )
```

Except for the explicit `run_id`, `wallet_container_ref`, principal, prehistory, event, snapshot, and replay formulas in Sections 6.4 and 11, all remaining content identifiers use:

```text
content_identifier(prefix, domain, canonical_model) =
    prefix + LOWERHEX(
        SHA256(
            ASCII(domain)
            || NUL
            || canonical_json(canonical_model)
        )
    )
```

The exact identifier contracts are:

| Identifier | Prefix | Domain | Canonical model and exclusions |
| --- | --- | --- | --- |
| `grant_id` | `grant_sha256:` | `bvs-phase05-visibility-grant-id-v1` | every `VisibilityGrantV1` field except `grant_id` |
| `observation_id` | `observation_sha256:` | `bvs-phase05-actor-observation-id-v1` | every `ActorObservationV1` field except `observation_id`; this includes `grant_id`, both event IDs, both observation coordinates, schema ID, projection, projection hash, semantic class, and information class |
| `evidence_reference_id` | `evidence_sha256:` | `bvs-phase05-evidence-reference-id-v1` | every `EvidenceReferenceV1` field except `evidence_reference_id` |
| `causal_link_id` | `causal_link_sha256:` | `bvs-phase05-causal-link-id-v1` | every `TypedCausalLinkV1` field except `causal_link_id` |
| `correlation_link_id` | `correlation_link_sha256:` | `bvs-phase05-correlation-link-id-v1` | every `TypedCorrelationLinkV1` field except `correlation_link_id` |
| `batch_id` | `batch_sha256:` | `bvs-phase05-commit-batch-id-v1` | `CommitBatchIdentityInputV1`: every `CommitBatchV1` field except `batch_id` and `seeded_principal_ranks`; ranks are excluded because their fixed HMAC coordinate contains the resulting `batch_id` |
| `command_id` | `command_sha256:` | `bvs-phase05-command-id-v1` | `CommitCommandIdentityInputV1`: `run_id`, `batch_id`, complete batch coordinates, `producer_principal_id`, `command_schema_id`, `command_payload_sha256`, and `command_local_ordinal` |
| `commit_request_id` | `commit_request_sha256:` | `bvs-phase05-commit-request-id-v1` | `CommitRequestContentV1`: every `CommitRequestV1` field except `commit_request_id` and `request_sha256` |
| `receipt_id` | `commit_receipt_sha256:` | `bvs-phase05-commit-receipt-id-v1` | `CommitReceiptIdentityInputV1`: every immutable `CommitReceiptV1` field except `receipt_id` and `repository_terminal_after` |
| standalone `source_id` | `source_sha256:` | `bvs-phase05-immutable-source-id-v1` | every `ImmutableSourceV1` field except `source_id`; used only when the source has no underlying record identifier |
| `outbox_id` | `outbox_sha256:` | `bvs-phase05-outbox-id-v1` | immutable `OutboxIdentityInputV1`: `run_id`, `event_sequence`, `event_id`, `bundle_sha256`, `previous_export_hash`, `export_hash`, and `line_sha256` |
| `database_generation_id` | `db_generation_sha256:` | `bvs-phase05-database-generation-id-v1` | `DatabaseGenerationIdentityInputV1`: `run_id`, zero-based `generation_ordinal`, nullable parent generation ID, `current_schema_revision`, and `current_schema_manifest_sha256` |
| `migration_operation_id` | `migration_operation_sha256:` | `bvs-phase05-migration-operation-id-v1` | `MigrationOperationIdentityInputV1`: `run_id`, source/candidate generation IDs, before/after current schema identity pairs, and source repository terminal |

For an event, observation, prehistory anchor, evidence reference, or typed link registered as an immutable source, `ImmutableSourceV1.source_id` is exactly that underlying record ID; no second source ID is derived. Receipts, batches, commands, requests, outbox rows, snapshots, replay records, and migration journals are not referencable Phase 5 sources. Only a permitted source record with no underlying record ID uses the standalone source formula.

The following content hashes are also normative:

```text
command_payload_sha256 =
    "sha256:" + LOWERHEX(SHA256(canonical_json(registered_command_payload)))

expected_command_set_sha256 =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-expected-command-set-v1")
            || NUL
            || canonical_json(canonically_ordered_expected_commands)
        )
    )

request_sha256 =
    "sha256:" + LOWERHEX(SHA256(canonical_json(CommitRequestContentV1)))

bundle_sha256 =
    "sha256:" + LOWERHEX(SHA256(canonical_json(CommittedEventBundleV1)))
```

Identifier derivation always happens after strict validation of its canonical model. On insert or replay, the writer recomputes the identifier and compares the complete canonical content with any existing row. Same ID/different content, different ID/same required identity content, a malformed prefix, or a digest mismatch fails `identifier_collision` before mutation. Random UUIDs, SQLite row IDs, file names, wall time, process IDs, thread IDs, filesystem enumeration, caller-declared identifiers or ordinals, insertion arrival, and unordered collections never determine an authoritative identifier.

## 12. Frozen schemas

All listed `V1` models use Section 9's strict rules. Every stored schema has a literal schema-version field.

### 12.1 Required core schemas

`DeterministicRandomDrawV1` contains exactly `schema_version="deterministic-random-draw-v1"`, `domain`, `simulation_time_us`, `day`, `phase_ordinal`, `round`, `tick`, `entity_id`, `decision_id`, `draw_index`, and `output_hex`. `output_hex` is exactly 64 lowercase hexadecimal characters. It contains no key, seed, reduced value, or caller-selected coordinate.

#### `EventV1`

| Field | Exact responsibility |
| --- | --- |
| `schema_version` | literal `event-v1` |
| `event_id` | immutable full-length ID |
| `run_id` | owning run |
| `sequence` | contiguous unsigned 64-bit value beginning at `1` |
| `commit_request_id` | deterministic idempotent commit source |
| `timestamp` | `SimulationTimestampV1` |
| `emitter_principal_id` | engine or actor principal that initiated the occurrence |
| `subject_principal_ids` | unique principal IDs in canonical raw-digest order |
| `event_type` | registered ASCII event type |
| `semantic_class` | `objective_state_transition`, `objective_occurrence`, `claim_record`, `engine_control`, or `recovery_record` |
| `information_class` | `public`, `actor_private`, `restricted_research`, `evaluator_only`, or `administrator_only` |
| `origin` | literal `phase05_simulation` in Phase 5 |
| `payload` | strict typed JSON object; no generic unvalidated blob |
| `payload_sha256` | hash of canonical payload |
| `random_draws` | canonically ordered tuple of `DeterministicRandomDrawV1` |
| `state_before_sha256` | engine-state hash before this event |
| `state_after_sha256` | engine-state hash after this event |
| `previous_event_hash` | run event-chain anchor for sequence `1`, otherwise prior `event_hash` |
| `event_hash` | current event-chain hash |

```text
event_content = EventV1 fields excluding
    event_id, previous_event_hash, and event_hash

event_content_sha256 =
    SHA256(canonical_json(event_content))

event_id =
    "event_sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-event-id-v1")
            || NUL
            || run_id_digest
            || U64_BE(sequence)
            || event_content_sha256
        )
    )

event_chain_anchor =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-event-chain-anchor-v1")
            || NUL
            || run_id_digest
            || RAW_DIGEST(run_creation_migration_manifest_sha256)
        )
    )

event_hash =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-event-chain-v1")
            || NUL
            || RAW_DIGEST(previous_event_hash)
            || canonical_json(EventV1 excluding event_hash)
        )
    )
```

#### `VisibilityGrantV1`

| Field | Exact responsibility |
| --- | --- |
| `schema_version` | literal `visibility-grant-v1` |
| `grant_id` | immutable ID |
| `run_id` | owning run |
| `source_event_id` | event being projected |
| `granted_by_event_id` | event whose engine rule created availability; same as or later than source |
| `principal_id` | sole actor grantee |
| `grant_basis` | `event_subject`, `event_participant`, `public_projection`, or `explicit_engine_rule` |
| `projection_schema_id` | registered field allowlist/version |
| `projection_sha256` | hash of the exact permitted projection |
| `information_class` | projected classification; never evaluator/administrator-only for actors |
| `available_from_sequence` | sequence of `granted_by_event_id` |
| `available_from_time_us` | simulation time of `granted_by_event_id` |

`grant_id` uses the complete Section 11.3 content-identifier contract. Its canonical model therefore includes every field in this table, not only a selected subset.

#### `ActorObservationV1`

| Field | Exact responsibility |
| --- | --- |
| `schema_version` | literal `actor-observation-v1` |
| `observation_id` | immutable ID |
| `run_id` | owning run |
| `principal_id` | observing actor; engine/government/evaluator/administrator are invalid in V1 |
| `source_event_id` | authoritative source occurrence |
| `created_by_event_id` | event that made the projection available |
| `grant_id` | exact matching visibility grant |
| `observed_at_sequence` | granting-event sequence |
| `observed_at_time_us` | granting-event simulation time |
| `projection_schema_id` | same registered schema as the grant |
| `projection` | exact actor-safe immutable projection |
| `projection_sha256` | canonical projection hash |
| `source_semantic_class` | preserves objective-versus-claim distinction |
| `information_class` | actor-visible classification |

`observation_id` hashes the complete canonical observation excluding only `observation_id`, as fixed in Section 11.3. Consequently the same source, principal, sequence, and projection under different grants, projection schemas, event creators, times, semantic classes, or information classes cannot share an observation ID.

#### `EvidenceReferenceV1`

| Field | Exact responsibility |
| --- | --- |
| `schema_version` | literal `evidence-reference-v1` |
| `evidence_reference_id` | immutable ID |
| `run_id` | owning run |
| `principal_id` | engine or actor principal asserting the structural reference |
| `target_source_id` | immutable source record that carries the reference |
| `evidence_source_id` | immutable cited source |
| `evidence_role` | `context`, `supporting`, `contradicting`, `outcome`, or `provenance` |
| `created_by_event_id` | event committing the reference |
| `created_at_sequence` | creation-event sequence |
| `created_at_time_us` | creation-event simulation time |

The ID uses the complete Section 11.3 model. Actor-created evidence must cite that actor's observation source, never a raw authoritative event or another actor's observation.

#### `TypedCausalLinkV1`

| Field | Exact responsibility |
| --- | --- |
| `schema_version` | literal `typed-causal-link-v1` |
| `causal_link_id` | immutable ID |
| `run_id` | owning run |
| `principal_id` | engine or owning actor |
| `source_id` | temporally earlier immutable source |
| `target_id` | later immutable source |
| `link_type` | one registered type |
| `created_by_event_id` | committing event |
| `created_at_sequence` | committing sequence |
| `created_at_time_us` | committing simulation time |

Phase 5 link types are exactly `causes`, `enables`, `responds_to`, and `recovers_from`. The ID uses the complete Section 11.3 model. Source order is the strict total coordinate order fixed in Section 15.3, not simulation time alone.

The record means only that `principal_id` asserted this typed structural relation. Structural validation proves identity, ownership, visibility, order, and acyclicity; it does not prove the causal proposition scientifically true and does not create evaluator truth or objective world state. An actor-created link may use only that actor's observations as endpoints.

#### `TypedCorrelationLinkV1`

| Field | Exact responsibility |
| --- | --- |
| `schema_version` | literal `typed-correlation-link-v1` |
| `correlation_link_id` | immutable ID |
| `run_id` | owning run |
| `principal_id` | engine or owning actor |
| `left_source_id` | lower raw source-ID digest |
| `right_source_id` | higher raw source-ID digest |
| `link_type` | one registered type |
| `created_by_event_id` | committing event |
| `created_at_sequence` | committing sequence |
| `created_at_time_us` | committing simulation time |

Phase 5 correlation types are exactly `same_commit`, `same_command`, and `same_simulation_step`. The ID uses the complete Section 11.3 model. Self-links and duplicate unordered pairs of the same type are invalid. Correlation cycles are permitted because correlation is not causation. An actor-created correlation is likewise an actor-owned structural assertion over only that actor's observations.

### 12.2 Required internal records

These are substrate records, not later-phase domain schemas.

#### Schema and authoritative state

`SchemaMetaV1` contains exactly:

| Field | Contract |
| --- | --- |
| `schema_version` | literal `schema-meta-v1` |
| `database_generation_id` | full content ID for this published main-database generation |
| `run_creation_schema_revision` | immutable creation revision copied from the run |
| `run_creation_migration_manifest_sha256` | immutable creation manifest copied from the run |
| `current_schema_revision` | revision currently opened |
| `current_schema_manifest_sha256` | manifest for the currently opened schema |

`EngineStateV1` contains exactly:

| Field | Contract |
| --- | --- |
| `schema_version` | literal `engine-state-v1` |
| `run_id` | owning run |
| `lifecycle_state` | `created` or `active` |
| `epoch_time_us` | immutable run epoch |
| `simulation_time_us` | current authoritative time |
| `day` | exact derived day |
| `phase_id` | literal `phase05_fixture` in Phase 5 |
| `phase_ordinal` | literal `5` in Phase 5 |
| `round` | current unsigned 32-bit round |
| `tick` | current unsigned 64-bit tick |
| `fixture_counter` | signed 64-bit synthetic fixture state, initially `0` |
| `recovery_count` | unsigned 64-bit explicit recovery-verification count, initially `0` |
| `last_committed_sequence` | unsigned 64-bit, initially `0` |
| `state_sha256` | canonical state hash |

```text
state_sha256 =
    "sha256:" + LOWERHEX(
        SHA256(canonical_json(EngineStateV1 excluding state_sha256))
    )
```

Every committed event sets `last_committed_sequence` to its sequence. Only the registry transition for that event type may change any other field.

`SequenceHeadV1` contains exactly:

| Field | Contract |
| --- | --- |
| `schema_version` | literal `sequence-head-v1` |
| `run_id` | owning run |
| `next_sequence` | next unsigned 64-bit sequence; initially `1` |
| `last_sequence` | last committed sequence; initially `0` |
| `last_event_hash` | last event hash or immutable event-chain anchor |
| `last_export_hash` | last export hash or immutable JSONL-chain anchor |
| `last_commit_receipt_id` | latest receipt ID or `null` before the first commit |
| `terminal_transition_kind` | `initialization`, `commit`, or `migration` |
| `repository_terminal_sha256` | stored current logical terminal |

The logical terminal projection excludes only `SequenceHeadV1.repository_terminal_sha256`; all other sequence-head fields participate.

#### Coordinator-owned batch, command, and request models

`BatchCoordinatesV1` contains exactly `schema_version="batch-coordinates-v1"`, `simulation_time_us`, `day`, `phase_id`, `phase_ordinal`, `round`, and `tick`. It never contains `insertion_ordinal`.

`ExpectedCommandV1` contains exactly `schema_version="expected-command-v1"`, `producer_principal_id`, `command_schema_id`, `command_payload`, `command_payload_sha256`, and `command_local_ordinal`. The engine coordinator constructs it from a registered strict payload and an internally established producer principal. Exact duplicate canonical `(producer_principal_id, command_schema_id, command_payload_sha256, command_payload)` entries are rejected; they are never distinguished by arrival order.

For each principal, the coordinator sorts distinct expected commands by `(command_schema_id ASCII bytes, raw command_payload_sha256 digest, canonical command payload bytes)` and assigns contiguous zero-based `command_local_ordinal`. No caller may provide that ordinal.

`SeededPrincipalRankV1` contains exactly `schema_version="seeded-principal-rank-v1"`, `run_id`, `batch_id`, `principal_id`, the complete `DeterministicRandomDrawV1`, and `rank_output_hex`. The draw must equal the Section 11.2 coordinates and `rank_output_hex` must equal its `output_hex`.

`CommitBatchV1` contains exactly:

| Field | Contract |
| --- | --- |
| `schema_version` | literal `commit-batch-v1` |
| `batch_id` | Section 11.3 coordinator-derived ID |
| `run_id` | owning run |
| `batch_kind` | literal `phase05_closed_batch_v1` |
| `coordinates` | exact `BatchCoordinatesV1` |
| `command_registry_sha256` | immutable run command-registry identity |
| `expected_commands` | complete tuple in raw-principal/schema/payload-hash/payload order |
| `expected_command_count` | exact tuple length |
| `expected_command_set_sha256` | Section 11.3 expected-set hash |
| `seeded_principal_ranks` | one entry per distinct expected producer, ordered by raw principal digest |

Only the engine coordinator creates `CommitBatchV1`. `batch_id` is computed from `CommitBatchIdentityInputV1` before principal ranks, then the exact ranks are derived from that ID and attached. A model, actor, asynchronous worker, registered command producer, or external caller cannot declare a batch ID, expected-set hash, rank, count, or coordinate.

`RegisteredEventIntentV1` contains exactly:

| Field | Contract |
| --- | --- |
| `schema_version` | literal `registered-event-intent-v1` |
| `event_type` | one Section 12.3 event type |
| `event_ordinal_within_command` | contiguous zero-based ordinal assigned by the registered handler |
| `subject_principal_ids` | exact registry-valid canonical tuple |
| `payload` | exact registered event payload |
| `payload_sha256` | canonical payload hash |
| `random_draws` | registry-permitted canonical tuple |
| `visibility_rule_id` | exact closed visibility rule |
| `evidence_specs` | exact typed tuple permitted by the event registry |
| `causal_link_specs` | exact typed tuple permitted by the event registry |
| `correlation_link_specs` | exact typed tuple permitted by the event registry |

`SourceLocatorV1` is a strict discriminated union with `schema_version="source-locator-v1"` and exactly one of: `(locator_kind="existing_source", source_id)`; `(locator_kind="command_event", command_id, event_ordinal_within_command)`; or `(locator_kind="command_observation", command_id, event_ordinal_within_command, principal_id)`. Non-applicable fields must be absent, not null.

`EvidenceSpecV1` contains exactly its literal schema version, `principal_id`, target/evidence `SourceLocatorV1`, and registered `evidence_role`. `CausalLinkSpecV1` contains exactly its literal schema version, `principal_id`, source/target locators, and registered causal `link_type`. `CorrelationLinkSpecV1` contains exactly its literal schema version, `principal_id`, left/right locators, and registered correlation `link_type`.

Locators are request-time symbolic coordinates, never authoritative source IDs invented before sequence assignment. After event, grant, and observation IDs are derived, the writer resolves every locator uniquely and then derives the evidence/link IDs from complete resolved models. An unresolved, multiply resolved, forward-invalid, ownership-invalid, or registry-forbidden locator rolls back the transaction.

The registered command handler, not its caller, creates event intents and event ordinals. The writer re-runs the handler and requires byte-identical intents with ordinals exactly `0..n-1`.

`CommitCommandV1` contains exactly:

| Field | Contract |
| --- | --- |
| `schema_version` | literal `commit-command-v1` |
| `command_id` | Section 11.3 engine-derived ID |
| `run_id` | owning run |
| `batch_id` | owning batch |
| `coordinates` | exact batch coordinates |
| `producer_principal_id` | internally established engine or actor principal |
| `command_schema_id` | exact closed registry entry |
| `command_payload` | strict registered payload |
| `command_payload_sha256` | canonical payload hash |
| `command_local_ordinal` | coordinator-derived per-principal ordinal |
| `seeded_principal_rank_hex` | exact owning-principal rank for this batch |
| `event_intents` | handler-created non-empty tuple |

`command_id` is never accepted from a producer. Its canonical identity input is exactly the run ID, batch ID, complete coordinates, producer principal ID, registered command schema ID, canonical command payload hash, and deterministic command-local ordinal. A supplied or stored command ID is recomputed and a forged value fails before a transaction.

Only the engine coordinator creates `CommitCommandV1`, using the internally established producer, validated expected command, derived batch/ordinal/ID/rank, and byte-verified registered handler output.

`CommitRequestV1` contains exactly:

| Field | Contract |
| --- | --- |
| `schema_version` | literal `commit-request-v1` |
| `commit_request_id` | engine-derived deterministic idempotency identity |
| `run_id` | owning run |
| `batch` | complete `CommitBatchV1` |
| `expected_command_set_sha256` | exact copy from the batch |
| `ordered_commands` | complete commands in final Section 14 order |
| `ordered_command_ids` | exact ID tuple matching `ordered_commands` |
| `expected_event_count` | exact total event-intent count |
| `request_sha256` | Section 11.3 request-content hash |

Only the engine coordinator constructs `CommitRequestV1`, after the complete expected set, IDs, ranks, command order, handler outputs, and event ordinals are known. `commit_request_id` itself is the idempotency key; there is no free caller-declared key. Exact replay requires byte-identical `CommitRequestContentV1`.

#### Receipt and non-circular terminal projection

`CommitReceiptV1` contains exactly:

| Field | Contract |
| --- | --- |
| `schema_version` | literal `commit-receipt-v1` |
| `receipt_id` | Section 11.3 deterministic ID |
| `run_id` | owning run |
| `commit_request_id` | exact committed request |
| `batch_id` | exact committed batch |
| `request_sha256` | exact committed request hash |
| `expected_command_set_sha256` | committed expected-set identity |
| `ordered_command_ids` | exact committed command order |
| `first_sequence` | first contiguous committed event sequence |
| `last_sequence` | last contiguous committed event sequence |
| `event_ids` | exact committed event-ID tuple |
| `event_hashes` | exact matching event-hash tuple |
| `outbox_ids` | exact matching outbox-ID tuple |
| `engine_state_after_sha256` | final engine-state hash |
| `event_chain_terminal_after` | final event hash |
| `export_chain_terminal_after` | final export hash |
| `repository_terminal_before` | verified terminal before this request |
| `database_generation_id` | exact published database generation under which the commit occurred |
| `current_schema_revision` | schema revision under which the commit occurred |
| `current_schema_manifest_sha256` | schema manifest under which the commit occurred |
| `repository_terminal_after` | redundant stored copy of the resulting logical terminal |

`CommitReceiptIdentityInputV1` is every immutable receipt field except `receipt_id` and `repository_terminal_after`. Therefore `receipt_id` cannot depend on the resulting terminal.

`CommitReceiptTerminalProjectionV1` is every immutable `CommitReceiptV1` field except `repository_terminal_after`. It includes `receipt_id` and every other receipt field. The logical repository snapshot includes this projection and never the full receipt. No other receipt field may be excluded from terminal computation.

`repository_terminal_after` is computed once from the logical snapshot containing `CommitReceiptTerminalProjectionV1`; the final full receipt and `SequenceHeadV1.repository_terminal_sha256` are then inserted/updated in the same SQLite transaction. No receipt ID, request ID, batch ID, command ID, event ID, outbox identity/hash, source ID, snapshot ID, or other terminal-included value may depend on `repository_terminal_after`.

#### Remaining substrate records

| Record | Exact responsibility |
| --- | --- |
| `SimulationRunV1` | immutable run ID/input, creation identities, policies, source/dependency identities, and status |
| `PrincipalV1` | capability-independent engine/actor principal ID, kind, and ordinal |
| `PrehistorySourceV1` | distinct Phase 3 bootstrap and Phase 4 adoption anchors |
| `ImmutableSourceV1` | exactly `schema_version="immutable-source-v1"`, `source_id`, `run_id`, `source_type`, `created_at_sequence`, `created_at_time_us`, nullable `owner_principal_id`, `information_class`, `content_sha256`, `underlying_record_type`, and nullable `underlying_record_id` |
| `CommittedEventBundleV1` | exactly `schema_version="committed-event-bundle-v1"`, `event`, ordered `visibility_grants`, ordered `actor_observations`, ordered `evidence_references`, ordered `causal_links`, ordered `correlation_links`, `previous_export_hash`, and `export_hash` |
| `OutboxRecordV1` | exactly `schema_version="outbox-record-v1"`, `outbox_id`, `run_id`, `event_sequence`, `event_id`, `bundle`, `bundle_sha256`, `previous_export_hash`, `export_hash`, `line_bytes_lowerhex`, `line_sha256`, `delivery_state`, `attempt_count`, `materialized_offset`, and `materialized_length` |
| `MigrationManifestV1` | ordered revisions, script hashes, dependency versions, and manifest head |
| `MigrationJournalV1` | `migration_operation_id`, fixed state, database generation IDs, immutable creation identities, before/after current identities, source/candidate terminals, candidate main-file hash, required sidecar set, and publication state |
| `SnapshotManifestV1` | deterministic logical snapshot identity, both schema identities, and terminal invariants |
| `SnapshotArtifactInventoryV1` | physical artifact checksums; integrity-only, not deterministic identity |
| `ReplayManifestV1` | fixed source/target run and terminal, immutable creation identity, current source/candidate identity, replay policy, and publication result |
| `ReplayCheckpointV1` | both schema identities, fixed replay target/source terminal, applied sequence/hash, state hash, and resume identity |

No cognitive, economy, government, evaluator, administrator, wallet-observation, or model-response record is included.

### 12.3 Closed Phase 5 command, event, and projection registries

The migration owns the exact registries below. Runtime insertion, plugin registration, arbitrary strings, entry-point discovery, configuration extension, or fixture-only bypass is forbidden. Every registry hash is computed from its complete canonical ordered rows and is part of `SimulationRunInputV1`.

```text
command_registry_sha256 =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-command-registry-v1")
            || NUL
            || canonical_json(command rows ordered by command_schema_id)
        )
    )

event_registry_sha256 =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-event-registry-v1")
            || NUL
            || canonical_json(event/payload/visibility/evidence/link rows ordered by event_type)
        )
    )

projection_registry_sha256 =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-projection-registry-v1")
            || NUL
            || canonical_json(projection rows ordered by projection_schema_id)
        )
    )
```

#### Command payload and output registry

The exact command schemas and handler outputs are:

| `command_schema_id` | Strict command payload | Exact handler output |
| --- | --- | --- |
| `phase05.initialize_run.command-v1` | `RunInitializedPayloadV1` | one `phase05.run_initialized` intent at ordinal `0` |
| `phase05.advance_clock.command-v1` | `ClockAdvancedPayloadV1` | one `phase05.clock_advanced` intent at ordinal `0` |
| `phase05.record_occurrence_and_transition.command-v1` | `SyntheticOccurrenceAndTransitionCommandPayloadV1` | `phase05.synthetic_occurrence_recorded` at ordinal `0`, then `phase05.synthetic_state_transitioned` at ordinal `1` |
| `phase05.record_claim.command-v1` | `SyntheticClaimPayloadV1` | one `phase05.synthetic_claim_recorded` intent at ordinal `0` |
| `phase05.grant_visibility.command-v1` | `VisibilityGrantedPayloadV1` | one `phase05.visibility_granted` intent at ordinal `0` plus the registered delayed grant/observation side records |
| `phase05.record_recovery.command-v1` | `RecoveryVerifiedPayloadV1` | one `phase05.recovery_verified` intent at ordinal `0` |

`SyntheticOccurrenceAndTransitionCommandPayloadV1` contains exactly `schema_version="synthetic-occurrence-and-transition-command-payload-v1"`, one `SyntheticOccurrencePayloadV1`, and one `SyntheticStateTransitionPayloadV1`. All other command payloads equal their single event payload exactly. No command accepts an ID, ordinal, rank, sequence, timestamp, emitter, subject tuple, information class, semantic class, visibility rule, or arbitrary event list from its caller.

The event payload schemas contain exactly:

| Payload schema | Exact fields |
| --- | --- |
| `RunInitializedPayloadV1` | `schema_version="run-initialized-payload-v1"`, `run_input_sha256`, `epoch_time_us`, `final_block_height=102`, `behavioral_measurement_start_height=103`, both run-creation schema identities, both current schema identities, and the two ordered `prehistory_source_ids` |
| `ClockAdvancedPayloadV1` | `schema_version="clock-advanced-payload-v1"`, `delta_us`, `from_simulation_time_us`, `to_simulation_time_us`, `from_day`, `to_day`, `from_round`, `to_round`, `from_tick`, and `to_tick` |
| `SyntheticOccurrencePayloadV1` | `schema_version="synthetic-occurrence-payload-v1"`, `occurrence_code` literal `fixture_signal_v1`, and signed-64-bit `public_value` |
| `SyntheticStateTransitionPayloadV1` | `schema_version="synthetic-state-transition-payload-v1"`, `counter_id` literal `fixture_counter`, signed-64-bit `previous_value`, signed-64-bit `delta`, and signed-64-bit `new_value` |
| `SyntheticClaimPayloadV1` | `schema_version="synthetic-claim-payload-v1"`, `claim_code` literal `fixture_claim_v1`, signed-64-bit `claimed_value`, and `about_observation_id` owned by and visible to the actor emitter |
| `VisibilityGrantedPayloadV1` | `schema_version="visibility-granted-payload-v1"`, `source_event_id`, `grantee_principal_id`, `projection_schema_id`, and `availability_mode` literal `delayed_explicit_v1` |
| `RecoveryVerifiedPayloadV1` | `schema_version="recovery-verified-payload-v1"`, `recovery_kind` in `writer_restart_validation`, `outbox_reconciliation`, `migration_reopen_validation`, or `replay_resume_validation`, `recovered_through_sequence`, `recovered_event_hash`, and `repository_terminal_before` |

The state-transition handler requires `new_value = previous_value + delta` without signed-64-bit overflow and `previous_value = EngineStateV1.fixture_counter`. The clock handler requires all `from_*` values to match current state, derives both day values, requires `to_simulation_time_us = from_simulation_time_us + delta_us`, and requires lexicographically non-regressing `(to_simulation_time_us, to_day, 5, to_round, to_tick)`.

#### Event registry

The exact `visibility_rule_id` values are:

| Event type | `visibility_rule_id` |
| --- | --- |
| `phase05.run_initialized` | `phase05.visibility.public-all-at-source-v1` |
| `phase05.clock_advanced` | `phase05.visibility.public-all-at-source-v1` |
| `phase05.synthetic_occurrence_recorded` | `phase05.visibility.subject-at-source-explicit-delay-v1` |
| `phase05.synthetic_state_transitioned` | `phase05.visibility.public-all-at-source-v1` |
| `phase05.synthetic_claim_recorded` | `phase05.visibility.actor-participants-at-source-v1` |
| `phase05.visibility_granted` | `phase05.visibility.named-source-explicit-delay-v1` |
| `phase05.recovery_verified` | `phase05.visibility.restricted-no-actor-v1` |

Only these seven event types exist in Phase 5:

| Event type | Payload / semantic class / information class | Emitter and subjects | Exact state transition | Random draws | Visibility and projection | Evidence and link permissions | Recovery/idempotency |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `phase05.run_initialized` | `RunInitializedPayloadV1`; `engine_control`; `public` | engine only; zero subjects | `created→active`; other state fixed except `last_committed_sequence` | none | same-sequence public grant to all 15 actors with `phase05.run-initialized.actor-projection-v1` | no evidence or links | valid only at sequence `1`; exact request replay returns its receipt |
| `phase05.clock_advanced` | `ClockAdvancedPayloadV1`; `engine_control`; `public` | engine only; zero subjects | exact registered clock update and `last_committed_sequence` | none | same-sequence public grant to all actors with `phase05.clock-advanced.actor-projection-v1` | no evidence; engine correlation only `same_commit` or `same_simulation_step` | exact request replay returns its receipt and never applies that advance twice |
| `phase05.synthetic_occurrence_recorded` | `SyntheticOccurrencePayloadV1`; `objective_occurrence`; `actor_private` | engine only; exactly one actor subject | only `last_committed_sequence` | exactly one `phase05_synthetic_occurrence_v1` draw with event subject as `entity_id`, command ID as `decision_id`, and draw index `0` | same-sequence subject grant with `phase05.synthetic-occurrence.actor-projection-v1`; another actor only through the explicit delayed rule | engine evidence roles `context`, `outcome`, or `provenance`; engine causal `causes`, `enables`, or `responds_to`; correlation `same_commit`, `same_command`, or `same_simulation_step` | exact request replay only |
| `phase05.synthetic_state_transitioned` | `SyntheticStateTransitionPayloadV1`; `objective_state_transition`; `public` | engine only; exactly the same one actor subject as its paired occurrence | set `fixture_counter=new_value`; update `last_committed_sequence` | none | same-sequence public grant to all actors with `phase05.synthetic-state-transition.actor-projection-v1` | engine evidence roles `context`, `outcome`, or `provenance`; engine causal `causes` or `enables`; correlation `same_commit`, `same_command`, or `same_simulation_step` | must be ordinal `1` of the paired command; exact replay only |
| `phase05.synthetic_claim_recorded` | `SyntheticClaimPayloadV1`; `claim_record`; `actor_private` | actor only; exactly one actor subject | only `last_committed_sequence` | none | emitter receives `phase05.synthetic-claim.owner-projection-v1`; a distinct subject receives `phase05.synthetic-claim.recipient-projection-v1`; if equal, only the owner grant exists | actor evidence `context`, `supporting`, `contradicting`, or `provenance` and actor causal `responds_to`; endpoints must be owned observations; correlation `same_commit` or `same_simulation_step` | authoritative fact is only that the claim was recorded; exact replay never re-records it |
| `phase05.visibility_granted` | `VisibilityGrantedPayloadV1`; `engine_control`; `actor_private` | engine only; exactly the grantee as subject | only `last_committed_sequence` | none | same-sequence self projection `phase05.visibility-granted.actor-projection-v1` and one delayed grant/observation of an earlier `phase05.synthetic_occurrence_recorded` source using only `phase05.synthetic-occurrence.actor-projection-v1` | no evidence; optional engine `enables` link from the earlier source to this event; correlation `same_commit` or `same_simulation_step` | source must not already have the identical grant; exact replay returns receipt |
| `phase05.recovery_verified` | `RecoveryVerifiedPayloadV1`; `recovery_record`; `restricted_research` | engine only; zero subjects | increment `recovery_count` by one and update `last_committed_sequence` | none | no actor grant and no actor projection | engine `provenance` evidence, `recovers_from` causal link to an earlier source, and correlation `same_commit` or `same_simulation_step` only | emitted only by a new explicit post-recovery command after validation; ordinary restart and exact request replay emit nothing |

The only event random-draw domains are `phase05_synthetic_occurrence_v1`; principal ordering separately uses `phase05_principal_rank_v1`. Any other event draw or domain fails closed.

#### Actor projection registry

Projection constructors select fields directly from typed inputs. They never construct a complete event and delete forbidden fields. In every row below, the first field is `schema_version` and its literal value equals the exact `projection_schema_id`; the remaining actor-visible fields are:

| `projection_schema_id` | Exact fields after its literal `schema_version` |
| --- | --- |
| `phase05.run-initialized.actor-projection-v1` | `record_kind="engine_control"`, `event_type`, `run_id`, `epoch_time_us`, `behavioral_measurement_start_height` |
| `phase05.clock-advanced.actor-projection-v1` | `record_kind="engine_control"`, `event_type`, `from_simulation_time_us`, `to_simulation_time_us`, `from_day`, `to_day`, `to_round`, `to_tick` |
| `phase05.synthetic-occurrence.actor-projection-v1` | `record_kind="objective_occurrence"`, `event_type`, `occurrence_code`, `public_value`, `subject_principal_ids` |
| `phase05.synthetic-state-transition.actor-projection-v1` | `record_kind="objective_state_transition"`, `event_type`, `counter_id`, `previous_value`, `delta`, `new_value` |
| `phase05.synthetic-claim.owner-projection-v1` | `record_kind="claim"`, `event_type`, `claimant_principal_id`, `subject_principal_ids`, `claim_code`, `claimed_value`, `about_observation_id` |
| `phase05.synthetic-claim.recipient-projection-v1` | `record_kind="claim"`, `event_type`, `claimant_principal_id`, `subject_principal_ids`, `claim_code`, `claimed_value` |
| `phase05.visibility-granted.actor-projection-v1` | `record_kind="engine_control"`, `event_type`, `source_event_id`, `grantee_principal_id`, `projection_schema_id`, `availability_mode` |

Every projection model has `extra="forbid"`. No projection contains full event payloads, state hashes, chain hashes, random outputs, source registry internals, schema migration details, another actor's private fields, capabilities, wallet containers, wallet facts, evaluator/administrator fields, or future beliefs. `phase05.recovery_verified` has no actor projection schema.

The deterministic fixture must exercise every command, event, payload, projection, visibility rule, state transition, evidence permission, and link type registered above, including the two-event command and a delayed grant. Unknown event, payload, command, projection, visibility-rule, evidence-role combination, or registry row fails closed.

## 13. SQLite ownership, schema, and migrations

### 13.1 Connection contract

The Phase 5 database uses:

```text
PRAGMA foreign_keys=ON
PRAGMA journal_mode=WAL
PRAGMA synchronous=FULL
PRAGMA busy_timeout=0
PRAGMA trusted_schema=OFF
PRAGMA recursive_triggers=ON
```

SQLAlchemy sessions use explicit transactions only; autocommit state mutation, implicit schema creation, `create_all()` in production, SQLite default timestamps, and ORM-generated integer identities are forbidden. Every table is `STRICT` where SQLite supports it and uses an explicit deterministic primary key. No SQLite `rowid` is an authoritative ID or ordering key.

### 13.2 Migration ownership

Phase 5 owns only its new repository. Alembic has two reviewed revisions:

1. `p05_0001_event_store`: creates schema metadata; run/principal/prehistory/engine-state/sequence rows; the exact command/event/payload/projection/visibility/evidence/link registries; source, batch, command, request, event, grant, observation, evidence, link, receipt, outbox, migration-journal, snapshot, and replay tables; and every required key/check/index.
2. `p05_0002_append_only_guards`: creates append-only update/delete triggers and immutable-column guards.

The database head is exactly `p05_0002_append_only_guards`. Autogeneration is prohibited for the reviewed migration. Revision IDs, `down_revision`, upgrade/downgrade SQL, script bytes, and SHA-256 values are frozen in `MigrationManifestV1`.

```text
current_schema_manifest_sha256 =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-current-schema-manifest-v1")
            || NUL
            || canonical_json(MigrationManifestV1)
        )
    )
```

For a run created at this head:

```text
run_creation_schema_revision = "p05_0002_append_only_guards"
run_creation_migration_manifest_sha256 = current_schema_manifest_sha256
```

Those equal values immediately diverge conceptually: the `run_creation_*` values are immutable run inputs and permanent historical-chain anchors, while the `current_*` values describe the opened database generation. A later explicitly reviewed migration changes schema identity only through `current_schema_revision` and `current_schema_manifest_sha256`; it also derives a new database-generation ID and repository terminal through the fixed migration transition. It must copy both creation values unchanged through every table rebuild and verify that sequence-one event and export anchors, prior event/outbox/JSONL bytes, run/source IDs, and prior receipts remain byte-identical.

This contract permits a future Phase 6 or later reviewed migration to extend the database without invalidating any Phase 5 identifier or historical hash; it does not plan or implement such a migration here.

Head-to-`p05_0001_event_store` downgrade removes only the append-only guards and preserves all fixture data; re-upgrade restores identical guards and logical state. Base-to-head and head-to-base are tested on an empty database. A data-bearing downgrade that would drop authoritative tables fails `migration_downgrade_would_lose_data`. Every migration journal records the immutable creation identity and the current identity before and after the operation.

### 13.3 Tables and append-only policy

Required tables are:

```text
schema_meta
simulation_runs
principals
prehistory_sources
engine_state
sequence_head
command_schemas
event_types
payload_schemas
projection_schemas
visibility_rules
evidence_role_rules
causal_link_types
correlation_link_types
immutable_sources
commit_batches
commit_commands
commit_requests
events
visibility_grants
actor_observations
evidence_references
typed_causal_links
typed_correlation_links
commit_receipts
event_outbox
migration_journals
snapshot_manifests
replay_manifests
replay_checkpoints
```

Events, grants, observations, evidence references, source-registry entries, batches, commands, requests, causal links, correlation links, commit receipts, finalized migration journals, and immutable outbox columns reject update and delete through database triggers and repository APIs. Command, event, payload, projection, visibility, evidence-role, and link-type registries are migration-owned and contain exactly Section 12.3's canonical rows; arbitrary runtime strings cannot extend them.

`schema_meta.current_schema_revision`, `schema_meta.current_schema_manifest_sha256`, and `schema_meta.database_generation_id` may change only inside the reviewed migration publication procedure. The two `run_creation_*` columns are guarded as immutable. `engine_state`, `sequence_head`, and in-progress migration-journal state are the only other mutable authoritative control rows, and their repository methods expose only the exact transitions in this plan.

Mutable operational outbox columns are limited to `delivery_state`, `attempt_count`, `materialized_offset`, and `materialized_length`. They are excluded from event, repository-terminal, snapshot-identity, and replay-equality hashes.

### 13.4 Safe migration execution

The implementation supports exactly one publication procedure: **checkpoint to a complete main database, publish the main file only, then re-enable WAL after generation validation**. Publishing a candidate WAL/SHM set is forbidden in Phase 5.

Fixed names under the run directory are:

```text
event-engine-v1.sqlite3
event-engine-v1.sqlite3-wal
event-engine-v1.sqlite3-shm
migration/active-operation-v1.json
migration/operations/<operation_digest>/event-engine-v1.candidate.sqlite3
migration/operations/<operation_digest>/event-engine-v1.candidate.sqlite3-wal
migration/operations/<operation_digest>/event-engine-v1.candidate.sqlite3-shm
migration/operations/<operation_digest>/event-engine-v1.pre-migration.sqlite3
migration/operations/<operation_digest>/migration-journal-v1.json
```

`operation_digest` is exactly the 64-hex digest portion of the Section 11.3 `migration_operation_id`. The mode-`0600` active-operation file contains only that complete operation ID and its canonical hash. Completed operation directories are immutable history and never overwritten; the active pointer is removed only after the journal is complete and its parent directory is fsynced.

The writer lock is held throughout, submissions are quiesced, and the procedure is:

1. Derive the exact source/candidate generation IDs and `migration_operation_id`, then validate or exclusively create its operation directory, `MigrationJournalV1`, and active-operation pointer. Reject any unjournaled candidate, backup, alternate final name, conflicting active pointer, or mismatched operation directory rather than choosing by mtime or enumeration.
2. Close every ordinary source connection. Open one exclusive source connection, verify the source generation/current and creation identities and logical terminal, execute `PRAGMA wal_checkpoint(FULL)` followed by `PRAGMA wal_checkpoint(TRUNCATE)`, require `busy=0` and no uncheckpointed frames, and verify the same terminal again.
3. Close the source connection. Require both final-name `event-engine-v1.sqlite3-wal` and `event-engine-v1.sqlite3-shm` to be absent. A remaining, stale, non-empty, zero-length, or otherwise conflicting final-name sidecar fails `migration_sidecar_conflict`; migration does not rename, truncate, unlink, or combine it.
4. Create the mode-`0600`, one-link candidate through SQLite's backup API from the checkpointed source main file, set a new candidate `database_generation_id`, enable WAL on the candidate, and apply Alembic only to it. Candidate commits are permitted to leave pending WAL frames at this stage.
5. Set only the reviewed schema/generation metadata and `SequenceHeadV1.terminal_transition_kind="migration"`, recompute/store the candidate repository terminal in one pass without creating or changing a receipt, then validate revision/script identities, both creation/current schema identities, foreign keys, integrity, strict tables, guards, registries, source/event/export chains, historical anchors, receipts, and expected logical-state preservation.
6. On the sole candidate connection execute `PRAGMA wal_checkpoint(FULL)`, then `PRAGMA wal_checkpoint(TRUNCATE)`, require `busy=0` and no uncheckpointed frames, switch the candidate to `PRAGMA journal_mode=DELETE`, and repeat logical and physical validation using the main database alone.
7. Close every source and candidate connection. Require both candidate WAL/SHM paths to be absent. The journal records `required_candidate_sidecars=[]`; therefore the required publication sidecar set is exactly empty. Copy the closed checkpointed source main to the fixed pre-migration backup with exclusive creation, verify byte/hash equality, then fsync the candidate main file, backup, journal, and both parent directories.
8. Recheck that no final-name WAL/SHM appeared. Atomically publish with one same-filesystem `os.replace(candidate_main, event-engine-v1.sqlite3)` and fsync the run directory. No sidecar is renamed, copied, reused, or retained across this main-file replacement.
9. Before enabling WAL, reopen the published main in DELETE mode, identify it solely by the journal's candidate generation ID, current schema identity, main-file hash, and logical terminal, run every validation, close it, and fsync the journal state `published_validated`.
10. Open that validated generation exclusively, set `PRAGMA journal_mode=WAL`, repeat the generation/schema/terminal checks, execute a final `PRAGMA wal_checkpoint(TRUNCATE)`, and close it. Require the final-name WAL/SHM paths to be absent after this clean close, fsync the final main and run directory, then mark/fsync the journal `complete`.
11. Fsync the immutable completed operation directory, unlink only the matching active-operation pointer, and fsync `migration/`; the journal and pre-migration backup remain preserved under their operation ID. Only then may ordinary writer/read connections reopen.

The procedure never combines a replacement main database with WAL/SHM files from an earlier generation. Before publication, any final sidecar is a hard failure. After publication through Step 10, the reviewed publication sidecar set remains exactly empty. After Step 11, ordinary runtime sidecars are accepted only because they are created by SQLite against the already identified and validated candidate generation; no main-file swap may occur while they exist.

Crash recovery uses only journal state plus exact generation IDs, hashes, schema identities, and terminals:

- before source checkpoint completion, the original SQLite generation and its own SQLite-managed WAL state remain authoritative;
- after source checkpoint and before main publication, the original checkpointed main remains authoritative and candidate/backup files are non-authoritative;
- after atomic main publication, the final main must match the journaled candidate generation exactly or the operation fails closed; the pre-migration backup is never paired with candidate sidecars;
- after publication validation but before WAL re-enable, the candidate main in DELETE mode is authoritative with no sidecars; and
- after journal completion, the published candidate generation in WAL mode is authoritative.

An interrupted candidate is never selected by newest timestamp or filename enumeration. Ambiguous identities, a source or candidate with uncheckpointed committed state, stale destination sidecars, an unexpected required-sidecar set, or a generation/hash mismatch fails closed and preserves every artifact.

## 14. One writer and deterministic commit order

The sole writer holds a POSIX advisory exclusive lock on `writer-v1.lock` for its full lifetime. The lock file contains no authoritative PID or wall time. A second writer fails immediately with `writer_already_active`. Read-only services open separate `mode=ro` connections, set `PRAGMA query_only=ON`, and expose no SQLAlchemy session capable of flush or commit.

Producers submit only a strict registered command payload through an engine-owned coordinator port. The coordinator obtains `producer_principal_id` from its internal scheduling context and supplies every authority-bearing value. A producer cannot submit `batch_id`, `command_id`, `commit_request_id`, any expected-set identity, command or event ordinal, seeded rank, insertion ordinal, event sequence, timestamp, emitter, subject set, schema registry entry, or idempotency key.

Before a database transaction, the coordinator performs exactly:

1. Freeze one `BatchCoordinatesV1` and the complete expected producer/schema/payload multiset from the engine schedule.
2. Strictly validate every registered command payload, reject a missing, late, unexpected, conflicting, or exact duplicate canonical command, construct the canonical `ExpectedCommandV1` tuple, assign engine-owned `command_local_ordinal`, and compute `expected_command_set_sha256` and `batch_id`.
3. Compute every `command_id` from the exact Section 11.3 identity input. Any producer-supplied or forged ID is invalid.
4. Compute exactly one Section 11.2 seeded principal rank for every distinct producer in the batch.
5. Invoke the registered handlers, require their exact `RegisteredEventIntentV1` outputs, and validate every per-command event ordinal as contiguous `0..n-1`.
6. Sort commands by this frozen total key:

```text
simulation_time_us
→ day
→ phase_ordinal
→ round
→ tick
→ raw seeded_principal_rank bytes
→ command_local_ordinal
→ raw command_id digest
```

7. Within each sorted command, order events only by validated `event_ordinal_within_command`.
8. Assign global zero-based `insertion_ordinal` in that complete command/event order.
9. Construct the exact `CommitRequestV1`, recompute its expected event count, request hash, and deterministic request ID.

`insertion_ordinal` never participates in determining the order that assigns it. It appears only in writer-created event timestamps after the order is complete. Shuffled payload input, reversed arrival, thread/process timing, and collection enumeration therefore produce the same batch, commands, request, insertion ordinals, and eventual sequences.

Inside one `BEGIN IMMEDIATE` database transaction the writer:

1. Revalidates the run input, immutable creation identity, current schema identity, seed commitment, registry hashes, batch coordinates, complete expected set, every coordinator-derived ID/rank/ordinal, handler output, event count, and request hash.
2. Looks up `commit_request_id`. If the stored request content and receipt are byte-identical, it verifies the stored historical receipt and returns that original `CommitReceiptV1`, including its original `repository_terminal_after`, without a write. Same ID/different content, same request content/different ID, or a partial request/receipt fails closed.
3. Reads `EngineStateV1` and `SequenceHeadV1`, recomputes the current logical terminal, and requires it to equal the stored sequence-head terminal.
4. Reserves a contiguous event-sequence range only inside this transaction and verifies that the writer-assigned insertion ordinals match the complete order.
5. Applies each registry-owned state transition, constructs and hashes each event, inserts its immutable source, and creates only the registry-authorized grants, observations, evidence references, and causal/correlation links.
6. Constructs each exact `CommittedEventBundleV1` and inserts one immutable outbox row per event.
7. Constructs `CommitReceiptIdentityInputV1` using the verified terminal-before value and every resulting immutable field except the receipt ID and terminal-after copy, computes `receipt_id`, and constructs `CommitReceiptTerminalProjectionV1`.
8. Constructs the proposed logical repository snapshot with the proposed sequence head excluding its terminal, all immutable rows, all receipt terminal projections including the new one, and immutable outbox fields. It computes `repository_terminal_after` in one deterministic hash pass.
9. Constructs the final full `CommitReceiptV1` by adding only that redundant `repository_terminal_after` copy, sets the same value on `SequenceHeadV1.repository_terminal_sha256`, inserts the receipt, updates state/head, and verifies both stored copies against the already computed result.
10. Commits once.

The terminal result is never fed back into receipt-ID, request-ID, batch-ID, command-ID, event-ID, source-ID, outbox/hash, bundle, or terminal-projection construction. There is no iterative hashing, convergence loop, fixed-point attempt, placeholder terminal, post-commit receipt update, or second terminal definition.

Any failure rolls back state, sequence allocation, events, observations, visibility, evidence, links, receipt, and outbox together. Rollback leaves no sequence gap. JSONL materialization happens only after database commit.

## 15. Visibility, sources, and link validation

### 15.1 Immutable source registry

Every referencable record first receives an `ImmutableSourceV1` entry with its exact source type, owner principal if any, creation sequence/time, information class, and content hash. The globally unique source ID is also the record's primary identifier.

Prehistory anchors are registered at run initialization. A source ID absent from this registry is fabricated and invalid. A source-type mismatch is invalid even if the ID exists.

### 15.2 Observation creation

Actor observations are constructed field-by-field by a registered projection function. Deleting forbidden fields from a complete event is prohibited.

The writer verifies:

- the source event exists and is no later than the granting event;
- the grant and observation agree byte-for-byte on run, actor, event, schema, classification, projection hash, sequence, and time;
- the actor is entitled under the registered projection rule;
- `evaluator_only` and `administrator_only` events have no actor grant;
- actor-private content is granted only to the matching actor;
- another actor's private source cannot enter the projection;
- a `claim_record` remains labelled as a claim in the projection; and
- the projection contains no capability, secret, private Phase 4 handle, evaluator judgment, administrator result, or later belief.

Historical visibility is immutable. A future revocation may constrain later retrieval but cannot erase that an observation was available at its recorded time; revocation is outside Phase 5.

### 15.3 Evidence and link validation

Before insert:

- both target and evidence sources must exist;
- neither source may be future relative to `created_by_event_id`;
- an actor reference must cite an observation owned by that actor;
- an actor cannot cite a raw event, another actor's observation, restricted researcher source, evaluator-only source, or administrator-only source;
- the engine may cite authoritative events and registered prehistory;
- the role and source/target type combination must be in the migration-owned matrix;
- recursive-CTE validation must reject evidence cycles;
- a causal edge must satisfy the one authoritative total order
  `(source.created_at_time_us, source.created_at_sequence) < (target.created_at_time_us, target.created_at_sequence)`;
- a lower-sequence source may therefore precede a higher-sequence target at the same simulation microsecond, while a future source, equal source/target, reversed same-time sequence, or reversed time is rejected;
- causal cycles are rejected independently of the total-order check;
- causal/correlation link types must exist in the exact registry;
- correlation endpoints must be canonically ordered and distinct; and
- same identifiers with different content fail collision validation.

For a prehistory source, `created_at_time_us` is the run epoch and `created_at_sequence` is `0`; its distinct `behavioral=false` classification remains intact. `created_by_event_id` must be at or after both link endpoints under the same total order.

No reference or link validates a proposition's truth. It validates only identity, type, ownership, visibility, time/sequence order, and graph structure. A causal link records that its named engine or actor principal asserted the typed structural relation; it is not scientific causal proof. Actor-created evidence and links remain actor-owned assertions grounded only in observations owned by that actor. They never become evaluator truth, objective world state, or another actor's observation.

## 16. Transactional outbox and append-only JSONL

One outbox row corresponds to one event sequence. Its immutable payload is a `CommittedEventBundleV1` containing:

- the complete `EventV1`;
- visibility grants ordered by raw principal digest then grant ID;
- actor observations ordered by raw principal digest then observation ID;
- evidence references ordered by evidence-reference ID;
- causal links ordered by causal-link ID;
- correlation links ordered by correlation-link ID;
- `previous_export_hash`; and
- `export_hash`.

```text
export_chain_anchor =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-jsonl-chain-anchor-v1")
            || NUL
            || run_id_digest
            || RAW_DIGEST(run_creation_migration_manifest_sha256)
        )
    )

export_hash =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-jsonl-chain-v1")
            || NUL
            || RAW_DIGEST(previous_export_hash)
            || canonical_json(bundle excluding export_hash)
        )
    )

line_bytes = canonical_json(complete bundle) || LF
line_bytes_lowerhex = LOWERHEX(line_bytes)
line_sha256 = "sha256:" + LOWERHEX(SHA256(line_bytes))
```

The outbox stores the exact reversible `line_bytes_lowerhex`, `line_sha256`, `bundle_sha256`, chain values, `outbox_id`, and event identity inside the same database transaction as the event. The materializer validates and decodes the lowercase hexadecimal string to exactly `line_bytes`. This keeps authoritative models inside Section 9's JSON scalar rules without losing byte equality. Its identity follows Section 11.3 and contains no receipt or repository-terminal-after value. The database is authoritative; JSONL is always derived.

The creation manifest anchors every historical line for the run even after a later migration changes `current_schema_revision` or `current_schema_manifest_sha256`. Migration never rewrites an outbox row or JSONL line to mention the new current schema.

The single materializer holds a separate exclusive file lock and accepts only an exact verified JSONL prefix:

1. validate all complete existing lines against outbox sequence, bytes, and export chain;
2. truncate only a trailing unterminated partial line after verifying the complete prefix;
3. if the pending line already exists exactly at its expected offset, fsync and mark it delivered without appending;
4. otherwise require file size to equal the expected offset, write exactly the missing bytes, and fsync;
5. update operational outbox delivery fields in a separate database transaction; and
6. continue in sequence order only.

A crash after file write but before delivery-state update therefore cannot duplicate a line. Any extra complete line, mismatched byte, gap, wrong newline, wrong order, or wrong hash fails `outbox_diverged`; it is never accepted as a second source of truth. A corrupted derived file may be preserved and rebuilt under an explicit recovery command from the committed outbox.

## 17. Repository terminal, snapshots, and manifests

### 17.1 Logical repository terminal

The deterministic logical snapshot includes, in explicit order:

- current migration manifest and `SchemaMetaV1`, including both immutable run-creation identities and both current schema identities;
- the exact migration-owned command, event, payload, projection, visibility, evidence-role, and link registries;
- immutable run, principal, and prehistory records;
- engine state and `SequenceHeadV1` excluding only `repository_terminal_sha256`;
- immutable batch, command, and request records by batch/command/request ID;
- immutable sources;
- events by sequence;
- grants by granting sequence, principal digest, and grant ID;
- observations by observed sequence, principal digest, and observation ID;
- evidence and links by their full IDs;
- `CommitReceiptTerminalProjectionV1` rows by first sequence; and
- immutable outbox columns by event sequence.

For receipts, `repository_terminal_after` is the only excluded immutable receipt field. Every other receipt field, including `receipt_id`, is included through `CommitReceiptTerminalProjectionV1`. Repository-terminal code accepts that named projection type rather than a generic field-exclusion list.

The logical snapshot excludes SQLite bytes, row IDs, indexes, query plans, WAL/SHM bytes, paths, file metadata, writer locks, wall time, process state, the four mutable outbox delivery fields, in-progress/final migration journals, snapshot manifests and physical checksums, and replay manifests/checkpoints/working state. Snapshot and replay records are derived integrity/control records and are excluded so an ID that records a repository terminal cannot feed back into that terminal.

```text
repository_terminal_sha256 =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-repository-terminal-v1")
            || NUL
            || canonical_json(logical_repository_snapshot)
        )
    )
```

For one commit, the writer constructs all terminal-included values, including the receipt ID and terminal projection, before invoking this formula once. It then stores the result only in the excluded receipt field and excluded sequence-head field. Iterative hashing and attempted SHA-256 fixed points are forbidden.

Before and after every write and on open:

1. recompute the current terminal from committed rows and compare it with `SequenceHeadV1.repository_terminal_sha256`;
2. recompute each historical receipt's terminal from the repository prefix, database generation, and current-schema identity recorded by that receipt, and compare it with that receipt's `repository_terminal_after`; and
3. if the latest terminal transition was a migration rather than a commit, verify the journaled before/after current-schema identities and terminals without requiring the earlier last receipt to equal the post-migration current terminal.

Changing any receipt projection field changes the expected historical and all descendant terminal values. Changing only the redundant `repository_terminal_after` copy does not change the recomputed expected value, but the copy comparison detects `receipt_terminal_mismatch`. No mismatch is repaired by updating a receipt.

### 17.2 Deterministic Phase 5 snapshot

Phase 5 snapshots cover only the Phase 5 repository and derived JSONL. They do not snapshot Core, the gateway volume, Phase 4 wallets, or capability material; Phase 11 owns the future coordinated operational snapshot/clone system.

Snapshot creation:

1. hold the writer lock and reject an active database transaction;
2. quiesce submissions;
3. drain/reconcile outbox through the target event sequence;
4. verify repository, event, export, visibility, evidence, and migration chains;
5. write canonical logical state to a fixed temporary;
6. create a read-consistent SQLite backup for recovery;
7. copy the exact JSONL prefix;
8. construct and verify `SnapshotManifestV1`;
9. fsync every file and directory; and
10. atomically publish a directory named by `snapshot_id`.

`SnapshotManifestV1` contains run ID/input hash, snapshot policy, immutable `run_creation_schema_revision`, immutable `run_creation_migration_manifest_sha256`, `database_generation_id`, `current_schema_revision`, `current_schema_manifest_sha256`, source tree/dependency lock hashes, prehistory source IDs, target sequence, event terminal, export terminal/count/size, engine-state hash, repository terminal, logical-state hash, and replay-policy ID.

```text
snapshot_id =
    "snapshot_sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-snapshot-id-v1")
            || NUL
            || canonical_json(SnapshotManifestV1 excluding snapshot_id)
        )
    )
```

Physical SQLite/JSONL artifact hashes are stored in `SnapshotArtifactInventoryV1` for local integrity but are excluded from deterministic snapshot identity. Replay equality uses the logical state and canonical manifest, not nondeterministic SQLite page layout.

Because snapshot manifests are excluded from the repository-terminal projection, `snapshot_id` may record the already computed repository terminal without a cycle. It never becomes an input to a receipt, outbox row, historical event/export chain, or repository terminal.

## 18. Replay and recovery checkpoints

`ReplayManifestV1` records exactly the source run ID, fixed target sequence/event/repository terminals, replay-policy ID, immutable `run_creation_schema_revision`, immutable `run_creation_migration_manifest_sha256`, source and candidate `database_generation_id`, source and candidate `current_schema_revision`, source and candidate `current_schema_manifest_sha256`, candidate logical terminal, candidate JSONL terminal/size, and final equality/publication status.

Replay treats the source database as authoritative and JSONL only as a verified derived equality target. It:

1. captures a fixed source run ID, both immutable run-creation schema identities, both current schema identities, target sequence/hash, and repository terminal;
2. creates a separately named empty candidate at the same current schema revision/manifest and logical `database_generation_id`, while copying the creation identities verbatim; replay is a logical replica, not a schema-generation migration;
3. derives sequence-one event/export anchors only from the captured creation manifest, regardless of the current schema;
4. validates and applies committed event bundles in sequence without rewriting any historical identifier, hash, outbox row, or JSONL line;
5. re-runs command, event, state, source, visibility, temporal, evidence, link, receipt-projection, and terminal validation without external effects;
6. writes deterministic `ReplayCheckpointV1` records at configured sequence intervals;
7. materializes the candidate JSONL from its own outbox;
8. compares every identifier, event/export hash, observation, grant, reference, link, receipt, engine-state hash, logical snapshot, JSONL byte, and terminal fingerprint; and
9. publishes the replay result only on exact equality.

```text
replay_checkpoint_id =
    "replay_sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-replay-checkpoint-v1")
            || NUL
            || RAW_DIGEST(run_id)
            || U64_BE(applied_sequence)
            || RAW_DIGEST(applied_event_hash)
            || RAW_DIGEST(state_sha256)
            || RAW_DIGEST(source_repository_terminal_sha256)
            || LP(ASCII(run_creation_schema_revision))
            || RAW_DIGEST(run_creation_migration_manifest_sha256)
            || LP(ASCII(current_schema_revision))
            || RAW_DIGEST(current_schema_manifest_sha256)
        )
    )
```

An interrupted replay may resume only when the checkpoint, candidate logical state, source run, fixed target, event hash, both creation identities, both current identities, and source terminal all match. Otherwise the candidate is preserved for diagnosis and replay restarts in a new fixed candidate path. Replay never modifies the source repository.

A downgrade/re-upgrade test replays the same data-bearing run before and after the round trip and requires identical run ID, creation identities, event-chain anchor, export-chain anchor, every historical event/outbox/JSONL hash, and every source ID. Only the explicitly reviewed current schema identity, database-generation identity, and current logical repository terminal may reflect a schema transition.

## 19. Exact crash boundaries

| Boundary | Authoritative result and recovery |
| --- | --- |
| Before `BEGIN IMMEDIATE` | No mutation or sequence allocation; retry exact request |
| During database transaction | SQLite rollback restores all state/event/observation/visibility/evidence/link/receipt/outbox rows; no sequence gap |
| After database commit, before JSONL | Database is authoritative; pending outbox line materializes on restart |
| Partial JSONL write | Verify complete prefix, truncate only unterminated tail, write expected line once |
| Full JSONL line, delivery row still pending | Recognize exact line at expected offset, fsync, mark delivered; do not append |
| Outbox/JSONL divergence | Fail closed, preserve file, rebuild only from committed outbox |
| Interrupted snapshot before publish | Final path absent; fixed partial is verified then resumed or preserved; never selected by mtime |
| Interrupted snapshot after atomic publish | Verify complete manifest/artifacts and return same snapshot; conflicting bytes fail |
| Migration crash before source checkpoint completes | Original main plus its own SQLite-managed WAL generation remains authoritative; reopen it normally and restart from the journal |
| Migration crash after source checkpoint and close | Original checkpointed main with no final sidecars remains authoritative; candidate/backup are non-authoritative |
| Candidate crash with pending WAL | Candidate is non-authoritative; resume only through its exact journal, checkpoint its own WAL into its own main, and never publish or attach its sidecars |
| Migration crash after candidate checkpoint but before publication | Original final main remains authoritative; require no final sidecars; revalidate candidate/backup/journal exactly |
| Migration crash immediately before atomic main publication | Original final main remains authoritative; no filename or timestamp guessing |
| Migration crash immediately after atomic main publication | Journaled candidate main generation is accepted only on exact ID/hash/schema/terminal match and absence of sidecars; otherwise fail closed with backup preserved |
| Migration crash after publication validation but before WAL re-enable | Published candidate main in DELETE mode is authoritative; validate it and continue the exact journal |
| Stale/conflicting destination WAL or SHM | Reject publication with `migration_sidecar_conflict`; preserve every file and never combine generations |
| Interrupted replay | Source unchanged; resume only from an exact verified checkpoint/candidate |
| Writer process crash | POSIX lock releases; replacement writer verifies seed commitment, migration, DB integrity, terminal, chains, and outbox before accepting work |

No recovery procedure deletes or rewrites an authoritative event, observation, visibility grant, evidence reference, or link.

## 20. Read-only research/evaluator-compatible projections

Phase 5 provides query ports, not an evaluator:

- `AuthoritativeEventProjectionV1`: complete non-secret event truth and semantic class;
- `PrincipalObservationProjectionV1`: only one actor's grants and observations;
- `EvidenceGraphProjectionV1`: source registry, evidence references, causal links, and correlations with truth/claim labels;
- `RepositoryManifestProjectionV1`: run/policy/terminal identities plus `database_generation_id`, immutable `run_creation_schema_revision` and `run_creation_migration_manifest_sha256`, and current `current_schema_revision` and `current_schema_manifest_sha256`, without secrets; and
- `PrehistoryProjectionV1`: separate Phase 3/4 anchor identities and behavioral flags.

Research projections use deterministic ordering and a read-only SQLAlchemy engine with SQLite `query_only=ON`. Actor projections require an engine-supplied `principal_id`; they do not accept an actor identifier, capability, or arbitrary SQL filter. There is no evaluator package, judgment schema, scoring function, administrator model, or write path.

Tests hash the authoritative database, engine state, event chain, source graph, outbox, and snapshot before and after every projection and require exact equality.

## 21. Stable failure codes

At minimum:

```text
canonicalization_invalid
clock_regression
commit_batch_incomplete
commit_batch_conflicting
commit_command_duplicate
commit_command_unexpected
commit_command_late
command_identifier_forged
command_schema_invalid
event_ordinal_invalid
commit_order_invalid
idempotency_conflict
identifier_collision
registry_closed
link_type_invalid
evidence_cycle
causal_order_invalid
causal_cycle
source_not_found
source_type_invalid
source_future
source_invisible
source_owner_mismatch
visibility_projection_invalid
claim_truth_boundary_invalid
sequence_conflict
writer_already_active
repository_invalid
receipt_terminal_mismatch
schema_revision_mismatch
run_creation_schema_mismatch
migration_downgrade_would_lose_data
migration_recovery_ambiguous
migration_sidecar_conflict
outbox_diverged
snapshot_invalid
replay_mismatch
secret_material_forbidden
prehistory_boundary_invalid
phase_not_implemented
```

Messages remain short and sanitized. External SQLAlchemy, Alembic, sqlite3, JSON, filesystem, and validation exception text never crosses a public or evidence surface.

## 22. Required tests

### 22.1 Canonicalization, schemas, identifiers, and randomness

- Golden canonical JSON and integer/TLV vectors.
- Strict fields, bounds, enum values, Unicode normalization, no floats, and no extra fields for every V1 schema.
- Same-seed/same-input identity, HMAC draw, principal rank, event, observation, grant, reference, link, terminal, snapshot, JSONL, and replay equality.
- Different-seed run/principal/randomness/event/terminal separation.
- Domain and coordinate separation; reordered coordinates differ.
- Uniform bounded-integer rejection-path fixtures.
- Random UUID, SQLite row ID, wall time, process scheduling, filesystem enumeration, and unordered-collection independence.
- Exact prefix/domain/canonical-model/excluded-field golden vectors for every Section 11.3 identifier.
- Full-digest collision and same-ID/different-content rejection for every identifier-bearing model.
- Same source/principal/projection under different grants produces different observation IDs; same grant and different observation content cannot retain one ID.
- Same seed/input yields identical fixed-batch principal ranks; a different seed separates rank outputs.
- Every closed registry row and registry hash is byte-identical across equal runs.

### 22.2 Ordering, atomicity, one writer, and idempotency

- Shuffled command input and exactly reversed arrival produce identical batch, expected-set, command, request, insertion-ordinal, event-sequence, receipt, and terminal values.
- Thread and process timing permutations produce identical order independently of arrival.
- Forged batch, command, request, rank, command-local ordinal, event ordinal, insertion ordinal, emitter, subject, and expected-set values fail before mutation.
- Duplicate canonical commands fail rather than receiving arrival-derived ordinals.
- One principal with multiple distinct commands receives the exact canonical local ordinals and one shared fixed-batch rank.
- The registered occurrence/transition command produces exactly two events ordered by event ordinals `0` and `1`.
- Missing, late, unexpected, and conflicting complete command sets fail before `BEGIN IMMEDIATE`.
- Exact contiguous sequence allocation and no gaps after rollback.
- Atomic state/event/observation/visibility/evidence/link/receipt/outbox commit.
- Failure injection after each write step proves complete rollback.
- A second process/thread writer is denied while read-only projections remain available.
- Concurrent valid submissions serialize by deterministic order, not arrival.
- The repository terminal is computed in one deterministic pass from a receipt terminal projection.
- Recomputing the terminal from committed rows produces the stored sequence-head and receipt value.
- Changing any included receipt field changes the expected terminal and fails identifier/terminal validation.
- Changing only the redundant excluded `repository_terminal_after` copy leaves the recomputed expected terminal unchanged but fails `receipt_terminal_mismatch`.
- Exact idempotent replay returns the original byte-identical receipt and original terminal without mutation; changed payload or same-ID/different-content conflicts.
- Append-only update/delete attempts fail at repository and database-trigger levels.

### 22.3 Visibility, evidence, claims, and links

- Every registered event accepts only its exact payload schema, emitter kind, subject cardinality, information/semantic class, draw domains, state transition, visibility rule, and link/evidence permissions.
- Unknown event, command, payload, projection schema, visibility rule, or runtime registry extension fails closed.
- Constructing a full event and then deleting forbidden fields cannot produce an actor projection; direct allowlist constructors are required and tested with canaries in every forbidden field.
- Actor observation exists only with a matching grant at the relevant simulation time.
- Current, delayed, invisible, future, fabricated, wrong-type, and missing source cases.
- Cross-principal private observation and raw-event citation rejection.
- Evaluator-only and administrator-only projection rejection.
- Claim communication remains `claim_record` in authoritative and actor projections and never becomes objective truth.
- Every valid and invalid causal/correlation link type.
- Causal ordering accepts lower-sequence→higher-sequence at one simulation microsecond and rejects a future source, equal endpoint, reversed same-time sequence, reversed time, and every cycle.
- Actor causal/correlation assertions accept only that actor's observations and never create objective/evaluator truth.
- Evidence-cycle rejection with multi-edge recursive fixtures.
- Correlation canonical endpoint order, duplicate, self-link, and permitted-cycle cases.
- The exact future trace `event → observation → evidence ID → later structural reference`.
- The deterministic fixture exercises every registered Phase 5 command, event, payload, projection, state transition, delayed visibility rule, evidence permission, and link type.

### 22.4 Outbox, crash recovery, migrations, snapshots, and replay

- Outbox rows commit atomically with events.
- Retry before write, partial write, full write before delivery update, repeated retry, and divergent file.
- Exactly-once materialized JSONL bytes, sequence, LF, offset, line hash, and terminal export hash.
- Crash recovery at every Section 19 boundary.
- Empty base→head→base migration.
- Data-preserving head↔`p05_0001_event_store` downgrade/upgrade.
- Source database with a non-empty WAL is fully checkpointed to its own main before candidate creation.
- Candidate with pending WAL state is fully checkpointed, switched to DELETE mode, and published with an empty required-sidecar set.
- Stale or conflicting final-name WAL and SHM files reject publication without deletion or generation mixing.
- Failure injection immediately before and after source checkpoint, candidate checkpoint, atomic main-file publication, publication validation, and WAL re-enable follows the exact journal recovery state.
- Invalid revision, altered migration script, interrupted candidate, before/after publication, sidecar conflict, generation mismatch, and ambiguous recovery.
- Downgrade/re-upgrade may change only the reviewed current schema identity, database-generation identity, and current repository terminal; it never changes run ID, creation identity, event/export anchor, historical event/outbox/JSONL hash, source ID, or prior receipt.
- Snapshot interruption before/after every fsync/publication boundary.
- Snapshot logical-state, manifest, and artifact-integrity validation records both creation and current schema identities.
- Replay interruption/resume and altered-checkpoint rejection.
- Replay at the same current schema preserves creation anchors and records both identity pairs.
- Snapshot and replay equality for repository terminal, state, event/JSONL chains, visibility matrix, evidence graph, receipts, and exact JSONL bytes.

### 22.5 Phase 4 and later-phase absence

- No Phase 5 code imports the Phase 4 repository, capability bundle, actor authenticator, actor wallet service, Core RPC transport, or mutating gateway route.
- Existing Phase 4 repository terminal and approved checkpoint/chain identities match before and after the complete Phase 5 suite.
- Core wallet, address, UTXO, reservation, persistent-lock, mempool, height, best-block, and Phase 3/4 manifest identities remain unchanged.
- `wallet_container_ref` same-root/different-root and principal/ordinal-separation vectors pass, while tests prove the identifier asserts no balance, UTXO, address, reservation, transaction, or temporal fact and no Phase 4 adapter exists.
- Synthetic raw capabilities, capability secrets, capability fingerprints, passphrases, descriptors, WIFs, private keys, RPC credentials, and OpenRouter-shaped canaries are absent from SQLite, WAL/SHM logical exports, JSONL, snapshots, manifests, logs, exceptions, pytest capture, and evidence.
- Source-tree and schema inventory proves there is no memory, belief, reflection, goal, plan, relationship, need, obligation, economy, Bitcoin-transaction, PSBT, signing, broadcast, mining, LLM, government, evaluator, administrator, or Phase 12 repository.

## 23. Required implementation evidence

`docs/evidence/phase-05.md` must contain only sanitized evidence and at least:

- approved-plan hash and implementation-base identity;
- immutable staged source tree, canonical source inventory, runtime/source commit tree, and clean archive equality;
- CPython, SQLite, SQLAlchemy, Alembic, Pydantic, and full dependency-lock versions/hashes;
- JSON schema hashes for every V1 model, including exact engine state, sequence head, batch, command, request, receipt, and receipt-terminal projection models;
- complete closed command/event/payload/projection/visibility/evidence/link registry rows and hashes, plus proof the fixture exercises every row;
- migration revision IDs, script hashes, immutable run-creation revision/manifest, current revision/manifest, database-generation/operation IDs, upgrade/downgrade SQL hashes, trigger inventory, and proof historical chain anchors never change;
- canonical serialization and every identifier golden-vector hash, including different-grant/same-projection observations and wallet-container vectors;
- deterministic fixture input, event-chain, observation, visibility-matrix, evidence-graph, outbox, JSONL, state, repository-terminal, snapshot, and replay hashes;
- same-seed equality and different-seed separation results;
- invalid/missing/future/invisible/fabricated/cross-principal/type/cycle case matrix, including same-time causal sequence tie-breaking and actor-assertion truth separation;
- shuffled/reversed-arrival/thread/process ordering, forged-ID/ordinal, duplicate/missing/late/unexpected/conflicting set, same-principal multi-command, and multi-event-command results;
- atomicity, concurrency, one-writer, exact idempotency, rollback, one-pass terminal recomputation, included-receipt mutation, and excluded-terminal-copy mismatch results;
- exact crash-boundary and recovery results;
- JSONL retry/exactly-once materialization results;
- migration upgrade/downgrade, non-empty source WAL, pending candidate WAL, stale destination sidecar, and every before/after checkpoint/publication result;
- snapshot/replay interruption and equality results with both creation/current schema identity pairs;
- pre/post Phase 4 repository and blockchain invariance evidence obtained through existing approved verification gates, not a Phase 5 database attachment;
- proof that `wallet_container_ref` identifies no wallet fact and that no Phase 4 adapter or wallet observation was implemented;
- complete secret/capability absence scans;
- package/dependency, Gitleaks, pre-commit, diff, staged/history, and exact-path checks; and
- an explicit source/schema/import inventory proving no later-phase implementation.

Raw seed, HMAC keys, capability values, capability-derived secrets, private Phase 4 mappings, database rows containing restricted fixture text, and private paths are excluded from evidence.

## 24. Exact ordered implementation tasks

1. Reverify the Phase 4 approval boundary, clean worktree, tracked-artifact state, and protected project baselines.
2. Freeze and acquire the exact SQLAlchemy/Alembic dependency artifacts and regenerate reviewed hash locks without changing existing pins.
3. Implement canonical primitive encoders, canonical JSON validation, hash/HMAC helpers, and golden vectors.
4. Implement strict run, schema-meta, principal, prehistory, timestamp, engine-state, sequence-head, batch, command, request, receipt/projection, event, observation, visibility, evidence, link, outbox, migration, snapshot, and replay schemas.
5. Implement the authoritative clock and named HMAC randomness with bounded buffers and domain-separated vectors.
6. Implement the separately owned database path/security/connection boundary.
7. Write and hash the two manual Alembic revisions, immutable-creation/current-schema identity split, exact closed registries, constraints, indexes, and append-only guards.
8. Implement source, temporal, principal-ownership, visibility, link-type, and cycle validation.
9. Implement coordinator-owned expected-set/batch/command/request derivation, seeded rank, multi-event ordering, writer-only insertion ordinals, and the one-writer atomic commit.
10. Implement the transactional outbox and exactly-once materializer/reconciler.
11. Implement the non-circular receipt terminal projection, one-pass logical repository fingerprinting, consistency validation, and read-only projections.
12. Implement deterministic Phase 5 snapshots, manifests, and physical integrity inventory.
13. Implement main-file-only migration checkpoint/publication, sidecar rejection, replay/checkpoints, interruption recovery, immutable historical anchors, and terminal equality.
14. Add the deterministic fixture and the complete unit/integration/security/E2E matrix.
15. Run Phase 1–4 compatibility, repository/blockchain immutability, secret, dependency, migration, reproducibility, and source-boundary gates.
16. Freeze the runtime/source tree and create the implementation commit only after all source tests pass.
17. Re-run the complete committed-tree suite, record sanitized evidence/status in a separate documentation commit, and stop at `READY_FOR_REVIEW`.

Implementation must not amend, squash, rebase, rewrite history, overwrite historical artifacts, or push.

## 25. Acceptance criteria

Phase 5 implementation may stop at `READY_FOR_REVIEW` only when:

- the authoritative clock and HMAC vectors are exact and reproducible;
- the complete command set, batch/request IDs, command IDs/local ordinals, seeded ranks, event ordinals, and writer-only insertion ordinals are deterministic and cannot be caller-controlled;
- shuffled/reversed/concurrent arrival is equal while forged, duplicate, missing, late, unexpected, or conflicting commands fail closed;
- one writer and deterministic batch/event order are enforced;
- every event/payload/projection/state schema and migration-owned registry value is exact, closed, and exercised by the fixture;
- every committed state change has an atomic append-only event, source registration, authorized observation/grant set, validated reference/link set, receipt, and outbox record;
- database rollback produces no partial state or sequence gap;
- actor observations contain only contemporaneously permitted projections;
- fabricated, invisible, future, cyclic, invalid-type, and cross-principal references fail closed;
- claims remain claims and cannot become objective truth automatically;
- same-time causal order uses sequence as its tie-breaker, and actor links remain actor-owned assertions rather than causal proof or truth;
- every identifier has its exact prefix/domain/canonical model/exclusions, and observations differ across grants or schemas;
- `CommitReceiptTerminalProjectionV1` makes terminal computation non-circular in one pass; every included-field mutation changes the expected terminal, while a changed redundant terminal copy is detected without redefining it;
- exact idempotent replay returns the original receipt and terminal without mutation;
- JSONL is an exact append-only materialization of the committed outbox and never a second source of truth;
- every crash boundary recovers deterministically;
- immutable run-creation schema identities anchor every historical chain while separately recorded current identities may change only by reviewed migration;
- source/candidate WAL checkpointing, empty-sidecar main-only publication, stale-sidecar rejection, migration upgrade/downgrade, snapshot, and replay tests pass;
- no downgrade/re-upgrade changes a run ID, creation manifest, chain anchor, historical event/outbox/JSONL hash, source ID, or prior receipt;
- same-seed/same-input fixtures are byte/hash equal and different seeds separate;
- read-only research projections cannot mutate authoritative state;
- Phase 3/4 prehistory remains distinct from Phase 5 behavioural sequence;
- `wallet_container_ref` is neutral and no Phase 4 adapter, wallet observation, or time-specific wallet fact exists;
- the Phase 4 repository and blockchain are unchanged;
- no capability or secret reaches a prohibited surface;
- no later-phase schema, module, behaviour, or claim of completion exists;
- evidence identifies the exact source/dependency/migration/schema/test state; and
- Phase 5 is not self-approved.

## 26. Rollback and recovery

Before approval, rollback uses normal Git reverts of the Phase 5 evidence/status and runtime/source commits in reverse order. Do not rewrite approved Phase 1–4 history.

Runtime rollback:

1. stop the writer and retain the lock-protected run directory;
2. preserve the database, WAL/SHM, JSONL, snapshots, replay candidates, migration journal, and pre-migration backup;
3. verify the last accepted migration, logical repository terminal, event/export chains, and snapshot manifest;
4. recover JSONL only from the committed outbox;
5. recover a failed migration only through the fixed candidate/journal/backup procedure;
6. restore or replay only into a separately named candidate;
7. never delete an authoritative source to make validation pass; and
8. request separate authority before removing or publishing material artifacts.

No rollback touches Core, the Phase 3 manifest/journal, Phase 4 wallets, the Phase 4 database, capabilities, reservations, locks, or the blockchain.

## 27. Planning-run validation and terminal state

This planning-only run must verify:

- the planning base is the committed Phase 4 approval boundary;
- only this Phase 5 plan and minimal current-status documentation are uncommitted;
- all required objectives, schemas, versions, formulas, ordering, atomicity, visibility, evidence, recovery, replay, tests, evidence, non-goals, and Phase 4 boundaries are explicit;
- the receipt terminal formula is one-pass and non-circular;
- immutable run-creation schema identity is distinct from current schema identity and historical chain anchors cannot change;
- command IDs, command/event ordinals, ranks, and writer-assigned insertion ordinals cannot be caller-controlled;
- the command, event, payload, projection, visibility, evidence/link, engine-state, sequence-head, request, and receipt registries/schemas are exact and closed;
- every Phase 5 identifier has a complete prefix/domain/hash/canonical-model/exclusion/collision contract;
- same-time causal order uses sequence as its tie-breaker and actor links remain assertions;
- `wallet_container_ref` is neutral and no wallet fact or Phase 4 adapter is implemented;
- `git diff --check` passes;
- no source, test, dependency, configuration, migration, database, runtime artifact, Docker resource, Core state, wallet state, or ignored run artifact was created or modified;
- Phase 6 was neither planned nor implemented; and
- no commit or push contains this plan.

Phase 4 plan — `APPROVED`

Phase 4 implementation — `APPROVED`

Phase 5 plan — `PLAN_READY_FOR_REVIEW`

Phase 5 implementation — `NOT_STARTED`

Phase 6 plan — `NOT_STARTED`

Phase 6 implementation — `NOT_STARTED`

Next action: independent review of this Phase 5-specific plan. Do not implement Phase 5 before explicit plan approval.
