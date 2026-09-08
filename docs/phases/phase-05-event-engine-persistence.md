# Phase 5 Plan — Event Engine and Persistence

- Plan status: `APPROVED`
- Implementation status: `NOT_STARTED`
- Planning date: `2026-07-28`
- Planning base: `076bdb0b5a88c7a94d860be066aa92ad04b72e49`
- Committed planning/correction base: `2f3d9b8527b3620b15d549ed920b137b697705b0`; presence in Git is not plan approval
- Approved predecessor: Phase 4 plan and implementation `APPROVED`
- Approved Phase 4 runtime/source commit: `ab747675a6e37f058f386ac2d9c8d187d8b50667`
- Approved Phase 4 implementation tree: `aaf74da634315fd03543f966462b1a97634ee075`
- Reviewed Phase 4 evidence commit: `e95f26d0f3ea0e94221122c13d1d8c2d2cdd0eea`
- Reviewed Phase 4 evidence tree: `528cec5f22323a6c3cc3aff0fcdcb5c6ce2bc305`
- Canonical architecture: `IMPLEMENTATION_PHASES.md`
- Approved cognitive architecture: `docs/architecture/agent-cognitive-architecture.md`
- Baseline runtime: CPython `3.12.13`; Bitcoin Core `30.3` regtest remains outside the Phase 5 write boundary
- Review gate: the user explicitly approved this complete amended plan on `2026-09-08` after independent external review; implementation must stop at `READY_FOR_REVIEW`
- Amendment base: `1d030e7bd8702b11069bfb9847c43d349c85c32d` (`2026-09-08`); the complete amendment completed independent external review, including recalculation of randomness known-answer vectors, and received explicit user plan approval; implementation is not approved

## 1. Normative terminology

Within Phase 5, an unqualified **transaction** is always a SQLite database transaction. A Bitcoin transaction is always named explicitly as a **Bitcoin transaction**.

Phase 5 creates, constructs, signs, broadcasts, observes, or mines no new Bitcoin transaction. It does not call Bitcoin Core, mutate a Core wallet, create an address or UTXO, change a reservation or persistent Core lock, or advance the blockchain.

## 2. Precise objective

Implement the deterministic event and persistence substrate required by later economy, cognition, government, evaluator, replay, and research phases without implementing any of those later behaviours.

The Phase 5 substrate must provide:

- one authoritative deterministic simulation clock;
- domain-separated HMAC-SHA256 randomness with execution provenance separated from matched experimental contexts;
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

The reference and principal identity contain no wallet-policy discriminator such as `core`, `sparrow`, or `manual`. Their bytes may differ between treatment executions because they remain run-scoped authoritative identities; this does not encode or assert a wallet implementation. Future economic/payment intent, assigned wallet-control policy, wallet-specific adapter, normalized result evidence, and the Bitcoin Core 30.3 regtest node remain distinct layers, as recorded in roadmap Section 10. A separately reviewed phase must version and record per-actor wallet-stack assignments as treatments and retain wallet-specific raw/provenance evidence. Phase 5 introduces no assignment mechanism, policy registry, adapter, actor-visible implementation label, or Phase 4 query or ownership change.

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

Storage is confined to the fixed, already ignored project-local `runs/` root. The engine derives the run directory from the validated full `run_id`; a producer cannot supply a path or SQLite URL. Path traversal and alternate final names are rejected.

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

The threat model is one trusted operator on a trusted local host, using regtest with no real monetary value. Phase 5 is not a hostile multi-user service. Protected directories, including the runs root and run subdirectories, must be owned by the effective user, mode `0700`, and not symlinks. Private files must be regular files owned by that user, mode `0600`, and not symlinks. Process umask is `0077`; relevant reads enforce schema-specific size bounds. Atomic publication uses fixed temporary/final names, same-filesystem replacement, and file/directory fsync where the crash-consistency protocol requires them.

General hardlink or link-count defence, descriptor-walking of every ancestor, and exhaustive FIFO/device/path-race defence are not Phase 5 requirements. Descriptor-based operations may be used locally to implement a specific lock, bounded read, atomic publication, or crash-consistency guarantee; they must not become a general filesystem security abstraction. These scoped storage rules do not alter the existing Phase 1 credential-loader implementation.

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

Schedule, batch, command, request, receipt, transition, event-intent, and registry hashes consume only their exact strict models. A producer cannot supply authority-bearing self-identities or scheduling/envelope fields: schedule/batch/command/request IDs, rank, command or insertion ordinal, event sequence, emitter identity, engine scheduling coordinates, subject tuple, or an arbitrary schema selector. Such fields are rejected before canonicalization rather than accepted and stripped. A registered payload may contain existing source/reference IDs required by its exact reviewed semantics; those references confer no authority to create or redefine the referenced records and undergo Section 12.3/15 validation. Stored content hashes are recomputed from typed content; a supplied hash never substitutes for canonical bytes.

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

## 11. Execution identity, experimental contexts, HMAC randomness, and identifiers

The previous derivation seeded `run_randomness_key` with `run_id_digest`, which includes `configuration_sha256`. Treatment changes therefore changed supposedly shared random draws. Run-derived `principal_id` and `schedule_id` in draw coordinates, and a principal-ID rank tie-breaker, introduced further treatment dependence. This supported deterministic independent runs but could confound a matched treatment comparison with a different exogenous realization.

The amended policy is `phase05-hmac-sha256-v2`. The exact execution still binds complete provenance; experimental contexts are separate non-authorizing values. No Phase 5 runtime or persisted V1 run exists to migrate. Existing Phase 1–4 identities and evidence are unchanged. Equal exogenous draws are a deterministic substrate property, not proof of statistical identification or equal endogenous behavior.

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
| `configuration_sha256` | complete canonical non-secret configuration hash, including the treatment definition below |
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
| `randomness_policy_id` | literal `phase05-hmac-sha256-v2` |
| `matched_scenario_id` | Section 11.2 scenario/block identity |
| `exogenous_randomness_context_id` | Section 11.2 seed/scenario/policy context identity |
| `treatment_id` | Section 11.2 exact treatment-definition identity |
| `canonicalization_policy_id` | literal `canonical_json_nfc_ascii_sorted_v1` |
| `event_registry_sha256` | closed Section 12.3 event-registry hash |
| `projection_registry_sha256` | closed Section 12.3 projection-registry hash |
| `command_registry_sha256` | closed Section 12.3 command-registry hash |
| `run_creation_migration_manifest_sha256` | immutable migration-manifest identity at run creation |
| `run_creation_schema_revision` | immutable schema revision at run creation |
| `master_seed_commitment` | Section 11.1 commitment; never the raw seed |

`run_creation_migration_manifest_sha256` and `run_creation_schema_revision` participate in `run_input_sha256` and `run_id`, anchor sequence-one event and JSONL chains, and remain immutable for the run's lifetime. The reviewed Phase 5 migration round trip preserves them verbatim; this does not authorize continuation under future-phase runtime or schema changes.

The separate `current_schema_revision` and `current_schema_manifest_sha256` describe the database currently being opened. They are stored in `SchemaMetaV1`, snapshots, replay manifests, migration journals, repository projections, and evidence, but not in `SimulationRunInputV1`. In Phase 5 they may change only through the reviewed `p05_0001_event_store` ↔ `p05_0002_append_only_guards` boundary in Section 13.2 and never rewrite `run_id`, either creation identity, any chain anchor, historical event/outbox/JSONL bytes, a prior source ID, or a prior receipt. Mutable current-schema metadata alone is not permission to continue a data-bearing run under new code or dependencies.

Same seed plus byte-identical `SimulationRunInputV1` produces the same run ID. A different seed produces a different commitment and run ID. An existing run directory with the same ID must verify exactly; it is never silently overwritten. `SimulationRunInputV1` contains no raw seed, current mutable schema identity, capability, capability fingerprint, or capability-derived material.

### 11.2 Experimental contexts and named randomness

#### Exact typed inputs and identity boundaries

The following strict frozen models use Section 9 canonical JSON. All fields shown are required; no free-form configuration dictionary or runtime extension is introduced.

| Model | Exact fields |
| --- | --- |
| `Phase05ExogenousScenarioV1` | `schema_version="phase05-exogenous-scenario-v1"`, `epoch_time_us`, `clock_policy_id="phase05-simulation-clock-v1"`, `phase_id="phase05_fixture"`, `phase_ordinal=5`, `actor_ordinals=[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14]` |
| `MatchedScenarioInputV1` | `schema_version="matched-scenario-input-v1"`, `scenario: Phase05ExogenousScenarioV1`, `block_ordinal` (integer `0..2^63-1`, explicitly selected by the researcher) |
| `ExogenousRandomnessContextV1` | `schema_version="exogenous-randomness-context-v1"`, `matched_scenario_id`, `master_seed_commitment`, `randomness_policy_id="phase05-hmac-sha256-v2"` |
| `TreatmentIdentityInputV1` | `schema_version="treatment-identity-input-v1"`, `treatment_schema_id="phase05-synthetic-treatment-v1"`, `condition_ordinal` (integer `0..65535`) |
| `Phase05ConfigurationInputV1` | `schema_version="phase05-configuration-input-v1"`, `base_configuration_sha256` (SHA-256 of the complete canonical Phase 1 non-secret configuration), `treatment: TreatmentIdentityInputV1` |
| `TreatmentRandomnessContextV1` | `schema_version="treatment-randomness-context-v1"`, `exogenous_randomness_context_id`, `treatment_id` |

`configuration_sha256 = "sha256:" + LOWERHEX(SHA256(canonical_json(Phase05ConfigurationInputV1)))`. The wrapper retains the complete existing configuration commitment without modifying a Phase 1 schema. The synthetic condition is only a non-behavioral fixture label used to test identity/randomness separation; it enables no wallet, cognition, or economy behavior. The complete fixture input remains separately committed by `scenario_sha256` and must contain the same matched-scenario and treatment inputs. All redundant definitions, epoch/clock values, hashes, and seed commitments must agree before initialization.

Using Section 11.3's `content_identifier` function, the exact context identifiers are:

| Identifier | Prefix | Domain | Complete canonical input |
| --- | --- | --- | --- |
| `matched_scenario_id` | `matched_scenario_sha256:` | `bvs-phase05-matched-scenario-id-v1` | `MatchedScenarioInputV1` |
| `exogenous_randomness_context_id` | `exogenous_context_sha256:` | `bvs-phase05-exogenous-context-id-v1` | `ExogenousRandomnessContextV1` |
| `treatment_id` | `treatment_sha256:` | `bvs-phase05-treatment-id-v1` | `TreatmentIdentityInputV1` |
| `treatment_randomness_context_id` | `treatment_context_sha256:` | `bvs-phase05-treatment-context-id-v1` | `TreatmentRandomnessContextV1` |

The scenario/block identity excludes the seed, treatment, complete configuration/fixture hash, execution/run/principal/record IDs, source/dependency/schema/registry provenance, and Phase 3/4 record identities. It includes only the typed exogenous scenario and explicit block ordinal. The exogenous context adds the experimental seed commitment and randomness policy, still excluding treatment and execution provenance. The treatment identity includes only the explicit intervention definition, excluding the scenario/block, seed, run, source, dependencies, and authoritative record IDs. Future treatment schemas must bind the complete intervention, including versioned wallet-stack/population assignment or cognitive flags where relevant; Phase 5 defines none of those future schemas.

`run_id` retains every original complete run input and adds the three context IDs in Section 11.1. It thus binds treatment, matched context, configuration, source, dependencies, registries, and creation provenance. A treatment change produces a distinct execution, principal IDs, schedule IDs, and chains, even when exogenous draws match. Replay of identical full inputs retains the same run ID. For independent unpaired runs the researcher supplies a fresh seed or explicitly distinct block ordinal; there is no implicit block selection from treatment, wall time, run ID, or invocation count.

These context IDs are commitments, never runtime principals, capabilities, event/source IDs, or authorization to join records across runs. Within each run, the engine verifies a bijection between `PrincipalV1` records and the fixed semantic slots `(engine,0)` and `(actor,0..14)`. No globally shared actor ID is created. Later phases must separately review typed exogenous scenario parameters, process classification, and semantic coordinate mappings before adding shocks, initialization processes, or wallet assignments. Hashing the whole treatment-bearing scenario/configuration into the exogenous definition is forbidden.

#### Domain-separated keys and draw messages

```text
run_identity_key = HMAC-SHA256(
    key=master_seed_32,
    message=ASCII("bvs-phase05-run-identity-key-v1")
            || NUL
            || run_id_digest
)

exogenous_randomness_key = HMAC-SHA256(
    key=master_seed_32,
    message=ASCII("bvs-phase05-exogenous-randomness-key-v1")
            || NUL
            || RAW_DIGEST(exogenous_randomness_context_id)
)

treatment_randomness_key = HMAC-SHA256(
    key=master_seed_32,
    message=ASCII("bvs-phase05-treatment-randomness-key-v1")
            || NUL
            || RAW_DIGEST(treatment_randomness_context_id)
)

exogenous_random_message =
    ASCII("bvs-phase05-exogenous-random-draw-v1")
    || NUL
    || LP(ASCII(domain))
    || U64_BE(simulation_time_us)
    || U32_BE(day)
    || U16_BE(phase_ordinal)
    || U32_BE(round)
    || U64_BE(tick)
    || U32_BE(schedule_slot)
    || LP(ASCII(entity_kind))
    || U16_BE(entity_ordinal)
    || U32_BE(draw_index)

treatment_random_message =
    ASCII("bvs-phase05-treatment-random-draw-v1")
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

exogenous_output_32 = HMAC-SHA256(exogenous_randomness_key, exogenous_random_message)
treatment_output_32 = HMAC-SHA256(treatment_randomness_key, treatment_random_message)
```

The closed classification is exactly `phase05_principal_rank_v1 → exogenous` and `phase05_synthetic_occurrence_v1 → treatment_specific`. It is fixed by this randomness policy, never selected by a producer or treatment. The event registry retains one synthetic occurrence draw; classifying it as treatment-specific preserves its intentionally command-dependent behavior. It is not an economic shock or a matchable world process. No new event, process registry/table, or plugin API is added.

`ExogenousRandomCoordinatesV1` contains exactly `schema_version="exogenous-random-coordinates-v1"`, `simulation_time_us`, `day`, `phase_ordinal`, `round`, `tick`, `schedule_slot`, `entity_kind`, `entity_ordinal`, and `draw_index`, with the integer bounds of Sections 9–10; `schedule_slot` and `draw_index` are unsigned 32-bit. Entity kind/ordinal must match the semantic slots above. `TreatmentRandomCoordinatesV1` contains exactly `schema_version="treatment-random-coordinates-v1"`, `simulation_time_us`, `day`, `phase_ordinal`, `round`, `tick`, `entity_id`, `decision_id`, and `draw_index`. In the sole synthetic treatment process, those IDs are the subject principal and owning command, respectively. Schema-version literals are validated and select the message layout; they are not additional message bytes. Every domain is exact ASCII and includes its owning phase.

Exogenous coordinates come from the frozen experimental schedule, independently of treatment-specific submissions or authoritative IDs. In this synthetic fixture they match the engine's frozen `BatchCoordinatesV1` and `schedule_slot`. Future matchable processes must use stable scenario entity/process slots and lifecycle coordinates whose allocation is treatment-independent; an endogenous event count, decision count, global tick, or compacted schedule slot that diverges with treatment cannot silently serve as that experimental coordinate. An absent actor/action does not renumber remaining slots. Matching guarantees the same raw draw at the same registered semantic coordinate, including any process-specific fixed interpretation inputs. It does not promise the same set of consumed draws, state trajectories, model outputs, or outcomes after interventions. A future incompatible mapping or changed interpretation must be recorded and reviewed, never disguised as a matched process.

Full context IDs, class, domain, typed coordinates, and lowercase 64-hex outputs are recorded in `DeterministicRandomDrawV1`; principal ranks retain their existing schedule records. No key or seed is persisted. The authoritative `SeededPrincipalRankV1` wrapper still identifies the execution, schedule, and principal; these wrapper IDs are excluded from the exogenous HMAC input.

For a uniform integer in `[0, upper_bound)`, require integer `1 <= upper_bound <= 2^63-1`, interpret the output as a big-endian unsigned 256-bit integer, accept only values below `2^256 - (2^256 mod upper_bound)`, and increment `draw_index` on rejection. The owning reviewed process must fix the bound, reserve its draw-index range, and record rejected attempts and the accepted attempt; exhaustion fails rather than wrapping. Phase 5 ranking and occurrence use raw outputs and perform no reduction. Modulo reduction without rejection is forbidden. Equal raw outputs cannot guarantee equal reduced draws under different bounds.

Full 256-bit context-ID collisions, reused IDs with different canonical definitions, prefix mismatches, seed-commitment mismatch, unknown policy/class/domain, context substitution, missing/duplicate semantic slots, and forbidden run-derived coordinates fail before mutation. Duplicate evaluation of the same context/domain/coordinate must return identical bytes; contradictory outputs fail `randomness_draw_conflict`. There is no global mutable PRNG cursor and no retry reseeding. Identical random output bytes at distinct coordinates are permitted; they are not identity collisions.

#### Authoritative schedules and matchable principal rank

The coordinator freezes `OrderingScheduleV1` before requesting or examining command content. Its `schedule_slot` is a zero-based engine-owned slot within the exact lifecycle coordinates; slots are allocated by the deterministic schedule, never by arrival, payload values, payload validity, or retries. Retrying an uncommitted slot reuses it. The schedule ID binds only the run and these independent scheduling coordinates:

```text
schedule_id = content_identifier(
    "schedule_sha256:",
    "bvs-phase05-ordering-schedule-id-v1",
    OrderingScheduleIdentityInputV1
)

OrderingScheduleIdentityInputV1 = {
    schema_version: "ordering-schedule-identity-input-v1",
    run_id,
    coordinates: BatchCoordinatesV1,
    schedule_slot
}
```

For `seeded_principal_rank`, the named-draw coordinates are exactly:

```text
domain             = "phase05_principal_rank_v1"
simulation_time_us = OrderingScheduleV1.coordinates.simulation_time_us
day                = OrderingScheduleV1.coordinates.day
phase_ordinal      = OrderingScheduleV1.coordinates.phase_ordinal
round              = OrderingScheduleV1.coordinates.round
tick               = OrderingScheduleV1.coordinates.tick
schedule_slot      = OrderingScheduleV1.schedule_slot
entity_kind        = PrincipalV1.principal_kind
entity_ordinal     = PrincipalV1.principal_ordinal
draw_index         = 0
```

The class is `exogenous`, and the context is the run's `exogenous_randomness_context_id`. There is exactly one rank record for each distinct `(run_id, schedule_id, principal_id)`; matching experimental coordinates across executions reuse the same mathematical draw, not the authoritative record. Every command from that principal in the schedule reuses the rank. Principal order is lexicographic full rank bytes with `(entity_kind_order, entity_ordinal)` as the collision tie-breaker, where `engine=0` and `actor=1`. This semantic tie-breaker replaces raw principal digest so even an injected rank collision cannot reintroduce treatment dependence. Raw-principal ordering of stored sets remains a canonical serialization convention and never controls execution order.

Neither the schedule identity nor ranking consumes command payloads or their hashes, expected command content/set, content-addressed batch/command/request IDs, model output, or arrival/concurrency order. Within the same run and frozen schedule, replacing any valid payload preserves every principal's exact rank bytes and relative order. The schedule's per-principal command slots are also fixed before payload collection. Content-addressed batch, command, and request identities are derived only afterward and may change with content without changing either level of ordering. The separate synthetic event draw remains command-dependent; it never feeds scheduler ranking or slot allocation.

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

Run, wallet-container, principal, prehistory, and event identifiers use their explicit formulas in Sections 6.4, 11.1, 11.3, and 12.1. The four experimental context identifiers use Section 11.2's exact table and the content-identifier function below. The remaining content identifiers use:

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
| `schedule_id` | `schedule_sha256:` | `bvs-phase05-ordering-schedule-id-v1` | only `OrderingScheduleIdentityInputV1` from Section 11.2; excludes command slots/content, expected set, ranks, and every batch/command/request ID |
| `batch_id` | `batch_sha256:` | `bvs-phase05-commit-batch-id-v1` | `CommitBatchIdentityInputV1`: every `CommitBatchV1` field except `batch_id`; includes the already frozen schedule/ranks and the subsequently validated expected command content |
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

`DeterministicRandomDrawV1` contains exactly `schema_version="deterministic-random-draw-v1"`, `randomness_class`, `randomness_context_id`, `domain`, `coordinates`, and `output_hex`. The class discriminates the exact Section 11.2 coordinate model and context prefix: `exogenous` requires `ExogenousRandomCoordinatesV1` and `exogenous_context_sha256:`, while `treatment_specific` requires `TreatmentRandomCoordinatesV1` and `treatment_context_sha256:`. The closed domain/class mapping and equality to the owning run's context are mandatory. `output_hex` is exactly 64 lowercase hexadecimal characters. It contains no key, seed, reduced value, or caller-selected coordinate. Draw tuples sort by `(randomness_class, domain, canonical_json(coordinates))`, reject duplicate coordinates, and use no authoritative-ID tie-breaker for exogenous draws. This planned schema is bound by the new randomness policy; no persisted schema is migrated.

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
| `last_transition_ordinal` | contiguous repository-transition position; initialization is `0`, independently of event sequence |
| `repository_terminal_sha256` | stored current incremental transition-chain terminal |

`SequenceHeadTransitionProjectionV1` contains every `SequenceHeadV1` field except `repository_terminal_sha256`. Before/after head projections participate in the typed transition in Section 17.1; the terminal field is populated only after that transition is hashed.

#### Coordinator-owned batch, command, and request models

`BatchCoordinatesV1` contains exactly `schema_version="batch-coordinates-v1"`, `simulation_time_us`, `day`, `phase_id`, `phase_ordinal`, `round`, and `tick`. It never contains `insertion_ordinal`.

`CommandScheduleSlotV1` contains exactly `schema_version="command-schedule-slot-v1"`, `producer_principal_id`, `command_schema_id`, and `command_local_ordinal`. For each principal, ordinals are contiguous from zero and encode the intended semantic command order in the deterministic engine schedule. They are allocated before payload collection, independent of payload bytes/hash, model output, and arrival/concurrency. A producer cannot choose its slot, ordinal, principal, or schema; its coordinator-owned invocation context identifies the slot.

`OrderingScheduleV1` contains exactly `schema_version="ordering-schedule-v1"`, `schedule_id`, `run_id`, `coordinates`, `schedule_slot`, `command_slots`, and `seeded_principal_ranks`. `command_slots` is the complete non-empty tuple of `CommandScheduleSlotV1` in raw-principal-digest then command-local-ordinal order; ranks contain one entry per distinct scheduled principal in raw-principal-digest order. The engine first freezes coordinates, schedule slot, and command slots, derives `schedule_id` only from Section 11.2's identity input, then computes the independent ranks before any payload collection. The full schedule is immutable once frozen. Reusing its identity with different slot/rank/coordinate content fails closed even though the identity deliberately excludes slot contents and ranks.

`ExpectedCommandV1` contains exactly `schema_version="expected-command-v1"`, `producer_principal_id`, `command_schema_id`, `command_payload`, `command_payload_sha256`, and `command_local_ordinal`. The coordinator binds one strictly validated payload to each previously frozen command slot. It never sorts or assigns local ordinals by schema ID, payload hash, payload bytes, or arrival. Duplicate submissions for a slot are rejected; different content for the same slot is a conflict. Identical payloads in distinct deliberately scheduled slots are distinct intended commands, not duplicate arrivals; canonical content remains the basis for conflict checks within a slot.

`SeededPrincipalRankV1` contains exactly `schema_version="seeded-principal-rank-v1"`, `run_id`, `schedule_id`, `principal_id`, the complete `DeterministicRandomDrawV1`, and `rank_output_hex`. The draw must equal the Section 11.2 coordinates and `rank_output_hex` must equal its `output_hex`. It contains no batch or command identity.

`CommitBatchV1` contains exactly:

| Field | Contract |
| --- | --- |
| `schema_version` | literal `commit-batch-v1` |
| `batch_id` | Section 11.3 coordinator-derived ID |
| `run_id` | owning run |
| `batch_kind` | literal `phase05_closed_batch_v1` |
| `coordinates` | exact `BatchCoordinatesV1` |
| `ordering_schedule` | complete previously frozen `OrderingScheduleV1`; run and coordinates must match |
| `command_registry_sha256` | immutable run command-registry identity |
| `expected_commands` | complete tuple in raw-principal-digest then engine-scheduled command-local-ordinal order, matching the frozen command slots |
| `expected_command_count` | exact tuple length |
| `expected_command_set_sha256` | Section 11.3 expected-set hash |

Only the engine coordinator creates `CommitBatchV1`, after the independent schedule and ranks are frozen and every scheduled payload is validated. `batch_id` content-addresses that completed batch and cannot feed back into scheduling. One schedule admits exactly one committed batch/request; a uniqueness constraint on the schedule identity rejects later changed-content execution under an already committed slot, while exact idempotent replay returns the original receipt. A model, actor, asynchronous worker, registered command producer, or external caller cannot declare a schedule/batch ID, slot, expected-set hash, rank, count, or coordinate.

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
| `command_local_ordinal` | exact previously frozen per-principal schedule slot ordinal |
| `seeded_principal_rank_hex` | exact owning-principal rank from the independent ordering schedule |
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

#### Receipt and incremental transition projection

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
| `repository_transition_ordinal` | exact next position in the repository-transition chain, independent of event sequence |
| `database_generation_id` | exact published database generation under which the commit occurred |
| `current_schema_revision` | schema revision under which the commit occurred |
| `current_schema_manifest_sha256` | schema manifest under which the commit occurred |
| `repository_terminal_after` | redundant stored copy of the resulting incremental chain terminal |

`CommitReceiptIdentityInputV1` is every immutable receipt field except `receipt_id` and `repository_terminal_after`. Therefore `receipt_id` cannot depend on the resulting terminal.

`CommitReceiptTerminalProjectionV1` is every immutable `CommitReceiptV1` field except `repository_terminal_after`. It includes `receipt_id` and every other receipt field. The current `CommitDeltaV1` includes this strict projection, never the full receipt; no other receipt field may be excluded from that transition input.

`repository_terminal_after` is computed once from the already verified previous terminal and the hash of the current typed `RepositoryTransitionV1` in Section 17.1. The full receipt, transition record, state, and sequence head are stored atomically with the commit content. No receipt ID, request ID, schedule/batch/command ID, event ID, outbox identity/hash, source ID, or other current transition input may depend on the resulting terminal. Snapshot and replay identities may record an already computed terminal because neither is an input to its transition.

#### Remaining substrate records

| Record | Exact responsibility |
| --- | --- |
| `SimulationRunV1` | immutable run ID/input, creation identities, policies, source/dependency identities, and status; embeds the complete Section 11.2 matched-scenario input, exogenous context, treatment input, configuration wrapper, and treatment context, with all IDs/hashes recomputed and cross-checked |
| `PrincipalV1` | capability-independent engine/actor principal ID, kind, and ordinal |
| `PrehistorySourceV1` | distinct Phase 3 bootstrap and Phase 4 adoption anchors |
| `ImmutableSourceV1` | exactly `schema_version="immutable-source-v1"`, `source_id`, `run_id`, `source_type`, `created_at_sequence`, `created_at_time_us`, nullable `owner_principal_id`, `information_class`, `content_sha256`, `underlying_record_type`, and nullable `underlying_record_id` |
| `CommittedEventBundleV1` | exactly `schema_version="committed-event-bundle-v1"`, `event`, ordered `visibility_grants`, ordered `actor_observations`, ordered `evidence_references`, ordered `causal_links`, ordered `correlation_links`, `previous_export_hash`, and `export_hash` |
| `OutboxRecordV1` | exactly `schema_version="outbox-record-v1"`, `outbox_id`, `run_id`, `event_sequence`, `event_id`, `bundle`, `bundle_sha256`, `previous_export_hash`, `export_hash`, `line_bytes_lowerhex`, `line_sha256`, `delivery_state`, `attempt_count`, `materialized_offset`, and `materialized_length` |
| `MigrationManifestV1` | ordered revisions, script hashes, dependency versions, and manifest head |
| `RepositoryTransitionV1` / `RepositoryTransitionRecordV1` | exact initialization/commit/migration delta union, transition position, before terminal, canonical transition hash, and excluded after-terminal copy defined in Section 17.1 |
| `MigrationJournalV1` | `migration_operation_id`, fixed state, database generation IDs, immutable creation identities, before/after current identities, transition ordinal/hash, source/candidate terminals, candidate main-file hash, required sidecar set, and publication state |
| `SnapshotManifestV1` | deterministic logical snapshot identity, both schema identities, and terminal invariants |
| `SnapshotArtifactInventoryV1` | physical artifact checksums; integrity-only, not deterministic identity |
| `ReplayManifestV1` | fixed source/target run, target transition ordinal and terminal, immutable creation identity, current source/candidate identity, replay policy, and publication result |
| `ReplayCheckpointV1` | both schema identities, fixed replay target/source terminal, applied transition ordinal/terminal, applied event sequence/hash, state hash, and resume identity |

The embedded experimental contexts are initialized atomically in `simulation_runs` and covered by the initialization delta and full logical snapshot; no separate table, mutable assignment, runtime registry, or later-phase record is added. No cognitive, economy, government, evaluator, administrator, wallet-observation, or model-response record is included.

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

`SyntheticOccurrenceAndTransitionCommandPayloadV1` contains exactly `schema_version="synthetic-occurrence-and-transition-command-payload-v1"`, one `SyntheticOccurrencePayloadV1`, and one `SyntheticStateTransitionPayloadV1`. All other command payloads equal their single event payload exactly. Producers never supply authority-bearing self-identities or envelope fields: schedule/batch/command/request IDs, command or insertion ordinals, rank, event sequence, emitter identity, engine scheduling coordinates, subject tuple, information/semantic class, visibility rule, or arbitrary event list.

An existing reference such as `about_observation_id` or `source_event_id` is permitted only in the exact registered payload that requires it. Every reference is strictly typed and checked for existence, referenced type, owning run, principal ownership, visibility, and temporal availability under its engine/actor rule. A reference cannot create, redefine, or confer ownership of its target. The engine-only visibility command may refer to its existing grantee principal and closed projection schema only under that registered rule. Initialization, clock, visibility-control, and recovery payloads are constructed by the trusted engine handler from validated state and references; their control values do not grant external producers access to scheduling coordinates. This clarification adds no command, event, payload field, or domain behavior to the registry.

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
| `phase05.synthetic_occurrence_recorded` | `SyntheticOccurrencePayloadV1`; `objective_occurrence`; `actor_private` | engine only; exactly one actor subject | only `last_committed_sequence` | exactly one `phase05_synthetic_occurrence_v1` draw classified `treatment_specific`, using the run's treatment context, batch clock coordinates, event subject as `entity_id`, command ID as `decision_id`, and draw index `0` | same-sequence subject grant with `phase05.synthetic-occurrence.actor-projection-v1`; another actor only through the explicit delayed rule | engine evidence roles `context`, `outcome`, or `provenance`; engine causal `causes`, `enables`, or `responds_to`; correlation `same_commit`, `same_command`, or `same_simulation_step` | exact request replay only |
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

1. `p05_0001_event_store`: creates schema metadata; run/principal/prehistory/engine-state/sequence rows; the exact command/event/payload/projection/visibility/evidence/link registries; source, ordering-schedule, batch, command, request, event, grant, observation, evidence, link, receipt, repository-transition, outbox, migration-journal, snapshot, and replay tables; and every required key/check/index.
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

Those equal values immediately diverge conceptually: the `run_creation_*` values are immutable run inputs and permanent historical-chain anchors, while the `current_*` values describe the opened database generation. Phase 5 permits only its reviewed `p05_0001_event_store` ↔ `p05_0002_append_only_guards` migration/recovery boundary, with unchanged runtime/source, dependency, and registry provenance. Each data-bearing direction updates current schema/generation metadata and appends exactly one typed migration transition under Section 17.1. Both creation identities, every historical transition, sequence-one event/export anchors, prior event/outbox/JSONL bytes, run/source IDs, and prior receipts remain byte-identical.

This does not pre-authorize migration of a data-bearing run to any future phase's behavior or schema. Such a phase requires a separate review of source-tree provenance, dependency provenance, schema/runtime generation provenance, historical registry reconstruction, and whether to retain the same `run_id` or instead clone/start a new run. A mutable `current_schema_revision` is not evidence that those requirements are satisfied. Phase 5 specifies no future-phase migration or live-run continuation protocol.

Head-to-`p05_0001_event_store` downgrade removes only the append-only guards and preserves all fixture data; re-upgrade restores identical guards, registries, and engine/application data. Ordinary event commits are allowed only at the approved head. The round trip appends two migration transitions, so the repository terminal, generation metadata, and full logical-state hash legitimately change; historical receipts and transitions do not. Base-to-head and head-to-base are tested on an empty database before run initialization, without a run transition chain. A data-bearing downgrade that would drop authoritative tables fails `migration_downgrade_would_lose_data`. Every migration journal records the immutable creation identity and the current identity before and after the operation.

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
ordering_schedules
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
repository_transitions
event_outbox
migration_journals
snapshot_manifests
replay_manifests
replay_checkpoints
```

Events, grants, observations, evidence references, source-registry entries, ordering schedules, batches, commands, requests, causal links, correlation links, commit receipts, repository transitions, finalized migration journals, and immutable outbox columns reject update and delete through database triggers and repository APIs. `repository_transitions` has the explicit primary key `(run_id, transition_ordinal)`; committed schedules are unique by `schedule_id`. Command, event, payload, projection, visibility, evidence-role, and link-type registries are migration-owned and contain exactly Section 12.3's canonical rows; arbitrary runtime strings cannot extend them.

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
4. Create the mode-`0600` private regular-file candidate through SQLite's backup API from the checkpointed source main file, validate its owner/non-symlink boundary under Section 8, enable WAL on the candidate, and apply Alembic only to it. Candidate commits are permitted to leave pending WAL frames at this stage.
5. In one candidate transaction set the reviewed schema/generation metadata and head projection, append exactly one `RepositoryMigrationDeltaV1` transition from the verified source terminal, and store its resulting terminal without creating or changing a receipt. Validate revision/script identities, both creation/current schema identities, foreign keys, integrity, strict tables, guards, unchanged registries, source/event/export chains, historical anchors, receipts, and preserved engine/application data. Full transition-chain and logical-state verification is an explicit migration gate, not an ordinary-commit requirement. A resumed candidate with the exact completed transition verifies/reuses it rather than appending another.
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

Producers return only a strict registered command payload through their coordinator-owned invocation port. Before invocation, the engine has already bound that port to a principal, command schema, and command slot. Producers cannot choose or return authority-bearing schedule/batch/command/request identities, expected-set identities, ranks, command/event/insertion ordinals, event sequences, emitter identity, engine scheduling coordinates, subject sets, schema selectors, or idempotency keys. Only the existing typed references permitted by Section 12.3 may occur inside a registered payload.

For an already committed schedule, the coordinator first compares the submitted canonical slot payloads with its stored batch through an indexed lookup. Exact content reuses the original immutable request for the idempotency check below; changed content fails closed. Old commands are never revalidated against a later engine state or re-executed merely to assemble a retry.

For a new schedule, before a database transaction, the coordinator and writer perform exactly:

1. The coordinator freezes `BatchCoordinatesV1`, the engine-owned `schedule_slot`, and the complete intended `CommandScheduleSlotV1` tuple, including each principal's semantic command order. This occurs before requesting, receiving, validating, or hashing payload content.
2. The coordinator derives `schedule_id` from the run/coordinates/schedule slot alone, computes one Section 11.2 principal rank per scheduled principal, and freezes the complete `OrderingScheduleV1`.
3. Producers supply payloads only for their pre-bound invocations. The coordinator strictly validates the complete set, rejects missing/late/unexpected submissions, duplicate submissions or conflicting content for a slot, and constructs `ExpectedCommandV1` entries using the previously assigned ordinals. Neither validation nor retries allocate a new schedule slot or reorder commands.
4. The coordinator computes `expected_command_set_sha256`, the content-addressed `batch_id`, and each `command_id`. These identities bind content for integrity/idempotency and cannot feed back into scheduling.
5. The coordinator invokes the registered handlers in the frozen command order against a sequential tentative engine state, producing exact `RegisteredEventIntentV1` tuples and contiguous event ordinals `0..n-1`. A state-dependent command is validated against its intended preceding commands, never payload-hash order. The writer later re-runs this deterministic sequence inside the transaction.
6. The complete command order uses exactly this total key:

```text
simulation_time_us
→ day
→ phase_ordinal
→ round
→ tick
→ engine-owned schedule_slot
→ raw seeded_principal_rank bytes
→ semantic entity_kind_order (engine=0, actor=1)
→ semantic entity_ordinal
→ engine-owned command_local_ordinal
```

The validated semantic principal slot resolves a rank collision before any principal's local commands are considered; authoritative principal/schedule IDs never decide a rank tie. Each principal/ordinal pair is unique inside a schedule; no command ID, payload hash, schema ID, or arrival tie-breaker is needed or permitted.

7. Within each command, events follow only validated `event_ordinal_within_command`.
8. Only the writer assigns global zero-based `insertion_ordinal` to this complete command/event order. It is not an input to the order that assigns it.
9. The coordinator constructs the exact `CommitRequestV1`, including complete ordered commands, event count, request hash, and request ID. The writer-created insertion ordinals enter eventual event timestamps, not producer payloads.

For identical inputs, shuffled/reversed/thread/process arrivals produce byte-identical schedule, batch, commands, request, insertion ordinals, and eventual sequences. For different valid payloads under the same run/schedule/principals, ranks and command slots/order remain identical; content identities, resulting events, state, and terminals may differ. The writer admits schedules only in engine-owned lifecycle-coordinate/schedule-slot order; a later ready schedule cannot overtake an earlier expected one because of arrival timing.

Inside one `BEGIN IMMEDIATE` database transaction the writer:

1. Revalidates strict request content, the immutable run input and registry identities, seed commitment, all experimental-context derivations and principal-to-semantic-slot mappings, independent schedule and command slots, complete expected set, every derived ID/rank/ordinal, event count, and request hash. Current-state handler execution is deferred until after the idempotency check.
2. Looks up `commit_request_id`. An exact existing request verifies its original receipt against its own stored transition and the writer's already audited chain membership, then returns that byte-identical receipt and original terminal without a write. This indexed check does not reconstruct a historical repository prefix. Same ID/different content, an already committed schedule with different content, or a partial request/receipt fails closed.
3. Reads the bounded current engine state, schema metadata, and sequence head, and requires them to match the verified writer checkpoint established by the open audit or preceding committed transition. The stored terminal must match the writer's verified terminal. No full-history serialization or hash is performed here.
4. Reserves the contiguous event-sequence range and next repository-transition ordinal inside this transaction and checks the writer-assigned insertion ordinals.
5. Re-runs each registered handler in order against the verified sequential state, requires byte-identical event intents, applies its state transitions, constructs/hashes each event and immutable source, and creates only authorized grants, observations, references, and links. All newly inserted immutable source rows are included in the current delta.
6. Constructs exact event bundles and immutable outbox projections, one per event.
7. Constructs the new receipt identity using the verified terminal-before value and resulting fields other than receipt ID and terminal-after, computes `receipt_id`, and constructs `CommitReceiptTerminalProjectionV1`.
8. Constructs the strictly typed `CommitDeltaV1` from only this schedule/request's new authoritative content and bounded before/after state/head/schema projections. Wraps it in `RepositoryTransitionV1`, computes its canonical hash, and derives the terminal-after once from the verified terminal-before plus that hash under Section 17.1.
9. Stores the full receipt, append-only transition record, state, and sequence head atomically with all the new content, requiring the transition/receipt/head terminal copies to agree with the already computed value.
10. Commits once, then advances the writer's in-memory verified checkpoint. An uncertain commit outcome triggers reopen/recovery validation; it never advances that checkpoint speculatively.

The resulting terminal never feeds its own transition, receipt ID, request ID, schedule/batch/command ID, event/source ID, bundle, or outbox hash. There is no iterative hashing, convergence attempt, placeholder terminal, post-commit receipt update, full-prefix hash, or second terminal definition.

Any failure rolls back the schedule/request, transition, state, sequence allocation, events, observations, visibility, evidence, links, receipt, and outbox together. Rollback leaves no event or transition sequence gap. JSONL materialization happens only after database commit. Operational delivery/snapshot/replay bookkeeping does not advance the authoritative transition chain.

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

- both target and evidence sources must exist with the exact registered source type and owning run;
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

The creation manifest anchors every historical line across the reviewed Phase 5 migration round trip. Migration never rewrites an outbox row or JSONL line to mention the new current schema; this does not authorize future-phase live-run migration.

The single materializer holds a separate exclusive file lock and accepts only an exact verified JSONL prefix:

1. validate all complete existing lines against outbox sequence, bytes, and export chain;
2. truncate only a trailing unterminated partial line after verifying the complete prefix;
3. if the pending line already exists exactly at its expected offset, fsync and mark it delivered without appending;
4. otherwise require file size to equal the expected offset, write exactly the missing bytes, and fsync;
5. update operational outbox delivery fields in a separate database transaction; and
6. continue in sequence order only.

A crash after file write but before delivery-state update therefore cannot duplicate a line. Any extra complete line, mismatched byte, gap, wrong newline, wrong order, or wrong hash fails `outbox_diverged`; it is never accepted as a second source of truth. A corrupted derived file may be preserved and rebuilt under an explicit recovery command from the committed outbox.

## 17. Repository terminal, snapshots, and manifests

### 17.1 Incremental repository-transition chain and separate full-state hash

The repository terminal is an append-only transition-chain commitment, not a hash of the entire repository at each commit. Transition position is independent of event sequence: initialization occupies transition ordinal `0` with no behavioral event, each ordinary commit appends one transition, and each reviewed data-bearing Phase 5 migration appends one transition without advancing event sequence. The first Phase 5 event still has sequence `1`.

The following strict projections contain all and only their listed fields. Nested records use their exact existing schemas; arbitrary dictionaries, field-exclusion lists, and unregistered row types are forbidden.

| Projection | Exact fields and content |
| --- | --- |
| `SequenceHeadTransitionProjectionV1` | every sequence-head field except `repository_terminal_sha256`, as defined in Section 12.2 |
| `ImmutableOutboxProjectionV1` | every `OutboxRecordV1` field except `delivery_state`, `attempt_count`, `materialized_offset`, and `materialized_length`; includes the complete bundle and exact line bytes/hashes |
| `ClosedRegistrySnapshotV1` | `schema_version="closed-registry-snapshot-v1"`; typed tuples `command_schemas`, `event_types`, `payload_schemas`, `projection_schemas`, `visibility_rules`, `evidence_role_rules`, `causal_link_types`, `correlation_link_types`, containing exactly the Section 12.3 rows in registered primary-key order |
| `RepositoryInitializationDeltaV1` | `schema_version="repository-initialization-delta-v1"`; `run: SimulationRunV1`, `schema_meta: SchemaMetaV1`, `generation: DatabaseGenerationIdentityInputV1`, `migration_manifest: MigrationManifestV1`, `registries: ClosedRegistrySnapshotV1`, `principals` in raw principal-ID order, `prehistory_sources` and their `immutable_sources` in full source-ID order, initial `engine_state: EngineStateV1`, initial `sequence_head: SequenceHeadTransitionProjectionV1` |
| `CommitDeltaV1` | `schema_version="commit-delta-v1"`; unchanged `schema_meta: SchemaMetaV1`, `engine_state_before` and `engine_state_after: EngineStateV1`, `sequence_head_before` and `sequence_head_after: SequenceHeadTransitionProjectionV1`, `request: CommitRequestV1`, `new_immutable_sources: tuple[ImmutableSourceV1]` in full source-ID order, `outbox_entries: tuple[ImmutableOutboxProjectionV1]` in event-sequence order, `receipt: CommitReceiptTerminalProjectionV1` |
| `RepositoryMigrationDeltaV1` | `schema_version="repository-migration-delta-v1"`; `migration_operation_id`, `direction` (`upgrade` or `downgrade`), `source_generation` and `candidate_generation: DatabaseGenerationIdentityInputV1`, `schema_meta_before` and `schema_meta_after: SchemaMetaV1`, `migration_manifest_before` and `migration_manifest_after: MigrationManifestV1`, unchanged `engine_state_sha256`, `sequence_head_before` and `sequence_head_after: SequenceHeadTransitionProjectionV1` |

The initialization delta represents exactly the run-creation rows, registry bytes, initial generation, state, and head. Generation ordinal and transition ordinal start at `0`; the head has `next_sequence=1`, `last_sequence=0`, event/export anchors, `last_commit_receipt_id=null`, and `terminal_transition_kind="initialization"`. Initialization and prehistory registration create no behavioral event.

In a commit delta, the complete request contains the ordering schedule, batch, and ordered commands. Each complete outbox bundle contains its event, grants, observations, references, and causal/correlation links. Together with new immutable-source rows, the receipt projection, and bounded state/head/schema projections, these represent every new authoritative row and permitted control-row update. Canonical nested records must match their separately persisted rows exactly. Every new record appears under its registered identity; missing/extra rows, conflicting duplicates, and reused slots fail closed. Existing evidence targets remain references to previously committed content; the current delta does not copy prior history.

A migration delta represents only the reviewed Section 13.2 revision pair. Generation IDs, operation ID, and manifests are recomputed from their complete inputs; runtime/source, dependency, registry, creation identities, engine state, prior receipts, and all prior immutable content must be preserved. Only current schema/generation metadata and the head's transition ordinal/kind advance. No event, receipt, outbox row, or source is created by a migration. Its publication journal, candidate-file checksum, snapshot hash, and terminal-after are excluded from the delta, since those are downstream of candidate construction.

`RepositoryTransitionV1` contains exactly `schema_version="repository-transition-v1"`, `run_id`, contiguous `transition_ordinal`, `transition_kind` (`initialization`, `commit`, or `migration`), `repository_terminal_before`, and `delta`. The delta is the strict discriminated union above, matching the transition kind. The transition's run, ordinal, before-state/head, and receipt or migration coordinates must agree with its verified predecessor. This immutable canonical input has no terminal-after or transition-hash field.

`RepositoryTransitionRecordV1` contains exactly `schema_version="repository-transition-record-v1"`, `transition: RepositoryTransitionV1`, `transition_sha256`, and `repository_terminal_after`. The last two are independently recomputed stored copies, not inputs to `transition_sha256`.

```text
repository_chain_anchor =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-repository-chain-anchor-v1")
            || NUL
            || run_id_digest
            || RAW_DIGEST(run_creation_migration_manifest_sha256)
        )
    )

transition_sha256 =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-repository-transition-v1")
            || NUL
            || canonical_json(RepositoryTransitionV1)
        )
    )

repository_terminal_after =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-repository-transition-chain-v1")
            || NUL
            || RAW_DIGEST(repository_terminal_before)
            || RAW_DIGEST(transition_sha256)
        )
    )
```

At ordinal `0`, `repository_terminal_before=repository_chain_anchor`; afterward it equals the verified preceding record's terminal-after. `SequenceHeadV1.repository_terminal_sha256` is the latest verified terminal-after. The same formula applies to all three typed transition kinds. A commit's receipt points to its exact transition ordinal and stores the same after-terminal; a migration preserves the prior receipt and advances the head through its own transition.

Every ordinary terminal computation consumes only the verified previous terminal, the current canonical delta, and bounded current control state. It does not serialize/hash older immutable rows, historical receipt prefixes, or a full logical snapshot. Receipt, event, source, outbox, and request identities are finalized before the current transition is hashed; their inputs cannot include its result. Transition bytes never change after commit. Append-only repository APIs/guards and the single trusted writer preserve this invariant between explicit audits; this is not a claim to detect an out-of-band hostile local rewrite after every ordinary write.

**Open, restart, full-integrity, and replay audit:** scan the transition chain once in ordinal order from its initialization anchor. At each transition, verify canonical bytes/hash, before-terminal continuity, permitted schema/generation and state/head changes, exact row coverage, identifiers, and any receipt's after-terminal copy; advance the accumulator once. Validate referenced immutable content against the actual persisted canonical rows, using an index/cache so each row's content hash is computed once and later references reuse the validated result. An ordered inventory pass detects orphan, missing, duplicated, or unrepresented rows. Compare the final engine state, schema metadata, head, event/export terminals, and transition count with the database. Validate the source/visibility graph and evidence/cycle constraints without replaying every historical graph prefix; a full graph traversal uses its vertices/edges once.

The terminal/content-integrity audit is linear in total canonical transition/row bytes plus reference edges, with each receipt checked at its own transition. It never reconstructs/hashes a full repository prefix for every receipt. SQL index access and semantic reference checks remain necessary, but no normal commit or full chain audit invokes nested full-history hashing. A full open audit establishes the writer's verified checkpoint. Successful ordinary commits extend it incrementally; a mismatch or uncertain outcome fails closed and requires recovery/audit before further writes.

Changing a historical transition or referenced immutable row is detected by full validation against recorded hashes, identifiers, row coverage, and chain continuity. Compare the final terminal with a retained trusted snapshot/evidence terminal when validating against a possible wholesale rewrite; an internally self-consistent rewritten history cannot authenticate itself. Changing only a stored receipt terminal-after fails `receipt_terminal_mismatch`; it never causes the expected terminal to be redefined or the receipt to be repaired.

**Separate full logical-state hash:** deterministic snapshots, explicit full-integrity checks, and final replay/evidence gates additionally hash a complete canonical `LogicalRepositorySnapshotV1`. It includes exactly: the current migration manifest and schema metadata; closed registries; immutable run/principal/prehistory records; full current engine state/head; ordering schedules by schedule ID; batches/commands/requests by full ID; immutable sources by source ID; events by sequence; grants by granting sequence/principal/grant ID; observations by observed sequence/principal/observation ID; evidence and links by full ID; full receipts by first sequence; immutable outbox projections by event sequence; and complete transition records by transition ordinal. All collections use their strict record types, not generic row dictionaries.

```text
logical_state_sha256 =
    "sha256:" + LOWERHEX(
        SHA256(
            ASCII("bvs-phase05-logical-state-v1")
            || NUL
            || canonical_json(LogicalRepositorySnapshotV1)
        )
    )
```

This separate full-state hash may include already computed terminal copies because it is never an input to a repository transition, receipt, event, source, or outbox identity. It excludes physical SQLite/WAL/SHM bytes, row IDs, query plans, paths, file metadata, locks, wall time, process state, operational outbox delivery fields, publication journals, snapshot manifests/artifact checksums, and replay manifests/checkpoints. These remain separately validated operational/derived records. Full logical-state hashing is never required before or after each ordinary commit, and the hash is not recomputed at every replay prefix.

### 17.2 Deterministic Phase 5 snapshot

Phase 5 snapshots cover only the Phase 5 repository and derived JSONL. They do not snapshot Core, the gateway volume, Phase 4 wallets, or capability material; Phase 11 owns the future coordinated operational snapshot/clone system.

Snapshot creation:

1. hold the writer lock and reject an active database transaction;
2. quiesce submissions and freeze the target transition ordinal/terminal and corresponding event sequence while retaining the writer lock;
3. drain/reconcile outbox through the target event sequence;
4. verify repository, event, export, visibility, evidence, and migration chains;
5. write canonical logical state to a fixed temporary;
6. create a read-consistent SQLite backup for recovery;
7. copy the exact JSONL prefix;
8. construct and verify `SnapshotManifestV1`;
9. fsync every file and directory; and
10. atomically publish a directory named by `snapshot_id`.

`SnapshotManifestV1` contains run ID/input hash, snapshot policy, immutable `run_creation_schema_revision`, immutable `run_creation_migration_manifest_sha256`, `database_generation_id`, `current_schema_revision`, `current_schema_manifest_sha256`, source tree/dependency lock hashes, prehistory source IDs, target transition ordinal, target event sequence, event terminal, export terminal/count/size, engine-state hash, repository terminal, separate `logical_state_sha256`, and replay-policy ID.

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

Because snapshot manifests are excluded from transition inputs and the full logical-state projection, `snapshot_id` may record the already computed repository terminal and full logical-state hash without a cycle. It never becomes an input to a receipt, outbox row, historical event/export chain, or repository transition.

## 18. Replay and recovery checkpoints

`ReplayManifestV1` records exactly its literal schema version, source run ID, fixed target transition ordinal/repository terminal, target event sequence/hash, replay-policy ID, immutable `run_creation_schema_revision` and `run_creation_migration_manifest_sha256`, source and candidate generation IDs, source and candidate current schema revision/manifest pairs, candidate repository terminal, candidate full logical-state hash, candidate JSONL terminal/size, and final equality/publication status. Event sequence alone cannot identify a replay target because migrations advance transition position without creating an event.

Replay treats the source database as authoritative and JSONL only as a verified derived equality target. It:

1. captures the fixed source run, creation identities, current schema identities, target transition ordinal/terminal, and target event sequence/hash;
2. creates a separately named empty candidate at the source's recorded creation schema and initial logical generation; it never reinterprets historical records using an unrelated runtime/schema;
3. validates and reproduces the initialization transition and creation-anchored repository/event/export chains;
4. walks each subsequent transition once in ordinal order. For a commit it validates the recorded independent schedule, request, handlers, event bundles, source/visibility/reference/link rows, receipt projection, and transition against its recorded before-state, then reproduces the exact state/records and expected after-terminal. For a migration it reproduces only the recorded Phase 5 revision-pair metadata/guards and generation transition, preserving all prior bytes. It does not generate an extra live migration operation or alter the recorded transition;
5. recomputes identifiers and referenced content hashes with the single-pass indexed validation from Section 17.1. Historical graph validation uses that section's complete graph pass, not per-transition recursive walks of growing historical prefixes; temporal/ownership/visibility checks still use each record's creation coordinates. Recorded deterministic draws/ranks are replay inputs, while same-seed HMAC correctness is separately established by the live fixture/vector gates. Replay requires no seed or external effect;
6. writes deterministic `ReplayCheckpointV1` records at configured transition boundaries. It records applied transition ordinal/terminal as well as event sequence/hash and engine-state hash; it does not serialize/hash all historical prefixes;
7. materializes candidate JSONL from its own outbox;
8. at the fixed target, compares every schedule, request, transition, receipt, source, event/export hash, observation, grant, reference, link, current/creation schema identity, engine-state hash, and JSONL byte. Computes the separate full logical-state hash once at this explicit equality gate and compares it with the source snapshot/hash; and
9. publishes the replay result only on exact equality, including the source's target logical generation/current schema and repository terminal.

Replay copies the exact recorded matched-scenario, exogenous-context, treatment, and run inputs from initialization; it never infers them from a current treatment or another member of a matched block. It validates each recorded draw's class/domain/context and semantic slot against that run, preserves the original authoritative IDs, and consumes recorded outputs without new HMAC draws. Seed-dependent HMAC identifiers and outputs cannot be cryptographically re-derived without the seed. Seedless replay checks their recorded bytes, structural bindings, hash chains, and trusted retained terminal; same-seed live/vector checks separately prove HMAC derivation. Content-derived identifiers are recomputed normally. Live continuation, unlike seedless replay, requires the original seed and exact provenance/context commitments. Both matched and independent runs must reproduce their own complete committed bytes, never each other's run-specific chains.

The candidate is a logical replica, not a new run or an authorization for a cross-phase migration. Historical registry reconstruction is limited to the two reviewed Phase 5 revisions, which preserve identical registry rows. Future runtime, schema, registry, or dependency changes require Section 13.2's separate provenance/run-identity review.

`ReplayCheckpointV1` contains exactly its literal schema version, `replay_checkpoint_id`, `run_id`, `replay_policy_id`, fixed source target transition ordinal/repository terminal and target event sequence/hash, applied transition ordinal/repository terminal and applied event sequence/hash, `state_sha256`, candidate `database_generation_id`, and both creation/current schema revision/manifest pairs. Its complete content except its own ID is hashed:

```text
replay_checkpoint_id = content_identifier(
    "replay_sha256:",
    "bvs-phase05-replay-checkpoint-v1",
    ReplayCheckpointV1 excluding replay_checkpoint_id
)
```

A checkpoint is derived recovery metadata and is excluded from the transition and full logical-state hash inputs. An interrupted replay resumes only after candidate chain validation through its applied transition, matching that checkpoint, the fixed source target, state/event/terminal values, generation, and both schema identity pairs. This is one forward audit of the candidate, not a historical-prefix audit for each receipt. Otherwise the candidate is preserved and a new candidate is used; source rows are never modified.

The data-bearing Phase 5 downgrade/re-upgrade fixture replays both the earlier captured terminal and the later round-trip terminal. Each replay must match its own source exactly. Across those two targets, run ID, creation identities, historical event/outbox/JSONL bytes, source IDs, and prior receipts/transitions remain identical; two appended migration transitions account for changed generation metadata, repository terminal, and full logical-state hash. No future-phase schema or runtime is involved.

## 19. Exact crash boundaries

| Boundary | Authoritative result and recovery |
| --- | --- |
| Before `BEGIN IMMEDIATE` | No mutation or sequence allocation; retry exact request |
| During database transaction | SQLite rollback restores all schedule/request/transition/state/event/observation/visibility/evidence/link/receipt/outbox rows; no event or transition sequence gap |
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
| Writer process crash | POSIX lock releases; replacement writer verifies seed commitment, migration, DB integrity, the transition/content chain in one forward audit, and outbox before establishing a new verified writer checkpoint |

No recovery procedure deletes or rewrites an authoritative transition, receipt, event, observation, visibility grant, evidence reference, or link.

## 20. Read-only research/evaluator-compatible projections

Phase 5 provides query ports, not an evaluator:

- `AuthoritativeEventProjectionV1`: complete non-secret event truth and semantic class;
- `PrincipalObservationProjectionV1`: only one actor's grants and observations;
- `EvidenceGraphProjectionV1`: source registry, evidence references, causal links, and correlations with truth/claim labels;
- `RepositoryManifestProjectionV1`: run/policy/terminal identities and the complete non-secret experimental context inputs/IDs from `SimulationRunV1`, plus `database_generation_id`, immutable `run_creation_schema_revision` and `run_creation_migration_manifest_sha256`, and current `current_schema_revision` and `current_schema_manifest_sha256`, without secrets; and
- `PrehistoryProjectionV1`: separate Phase 3/4 anchor identities and behavioral flags.

Research projections use deterministic ordering and a read-only SQLAlchemy engine with SQLite `query_only=ON`. Actor projections require an engine-supplied `principal_id`; they do not accept an actor identifier, capability, or arbitrary SQL filter. There is no evaluator package, judgment schema, scoring function, administrator model, or write path.

Tests hash the authoritative database, engine state, event chain, source graph, outbox, and snapshot before and after every projection and require exact equality.

## 21. Stable failure codes

At minimum:

```text
canonicalization_invalid
experimental_context_invalid
randomness_coordinate_invalid
randomness_draw_conflict
randomness_index_exhausted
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
- Same seed/input and independent schedule yields identical principal ranks; different seeds may change rank/order while preserving engine-owned slot semantics.
- Every closed registry row and registry hash is byte-identical across equal runs.

### 22.1.1 Matched-treatment tests and known-answer vectors

These are required tests for the later approved Phase 5 implementation, not permission to create runtime/tests in this amendment. The documentation-only arithmetic check covers the derivations; full committed-run/replay behavior remains an implementation gate.

| Test | Required proof |
| --- | --- |
| **R1 — Same treatment and experimental coordinates** | Identical seed, context definitions, relevant process inputs, and semantic coordinates reproduce every recorded draw/rank across repeated executions and retries. |
| **R2 — Treatment change preserves exogenous draws** | Run the closed synthetic fixture with different treatment condition ordinals and corresponding complete configuration/fixture hashes while keeping the seed/scenario/block and semantic schedule fixed. Compare every exogenous draw for all 16 engine/actor slots, not only final rank order. The class mapping cannot be overridden by a treatment. |
| **R3 — Distinct executions** | The R2 pair has different configuration/treatment/run/principal/schedule IDs and independent authoritative chains. Unchanged complete inputs replay the original execution ID; shared context never permits cross-run ownership or references. |
| **R4 — Scenario separation** | Change only block ordinal, then independently change a valid exogenous scenario input. The scenario/context IDs and selected known-answer draws differ. Distinct mathematical draws may coincidentally share bytes, so do not assert universal output inequality. |
| **R5 — Intentional treatment randomness** | The synthetic occurrence uses only the treatment-specific context/domain. With fixed coordinate bytes, different treatment IDs produce the expected different vector outputs; live fixtures additionally validate run-scoped subject/command references. |
| **R6 — No authoritative-ID backdoor** | In R2, validate each run's principal-to-kind/ordinal mapping and changed principal/schedule/command IDs, then require all exogenous bytes and semantic ordering to match. Inject equal rank bytes for all principals and require identical semantic tie order across treatments. Reject authoritative IDs in exogenous coordinates, duplicate/missing/remapped semantic slots, mismatched epochs/contexts, and caller-controlled class/domain/slot substitutions. Changing source/dependency provenance alone separates run IDs without perturbing the same exogenous context/draw. |
| **R7 — Exact recorded replay** | Capture each R2 run and an independent-block run through committed fixture snapshots. Replay each separately without the seed, including interruption/resume, later commits/idempotent requests, and the approved migration round trip. Require that run's exact initialization contexts, authoritative IDs, ranks/draws, schedules, transitions, receipts, events, JSONL, state, terminals, and final logical-state hash. No cross-treatment byte equality of authoritative records is expected; tampered context/class/coordinates/output must fail against retained trusted evidence. |

Known-answer inputs are public synthetic arithmetic fixtures, never live seeds, real provenance, or runnable checkpoint evidence:

- `master_seed_32` is the 32 bytes with values `0,1,...,31` in that order; the commitment is `sha256:826e6dc5bffa296ad7b32b4f403c157345f8f9520dc9d8f92b41df1f8c0bec5c`.
- Use every literal/default structural field from Section 11.2. Set `epoch_time_us=simulation_time_us=day=round=tick=schedule_slot=draw_index=0`, `phase_ordinal=5`, and ranking entity `(actor,0)`. Zero epoch is a hash-function test value only; live inputs must match the approved Phase 3 epoch.
- Vector A uses `(block_ordinal,condition_ordinal)=(0,0)`, B uses `(0,1)`, C uses `(1,0)`. Domains are `phase05_principal_rank_v1` and `phase05_synthetic_occurrence_v1` respectively.
- For the isolated treatment-HMAC vector, `entity_id` is `principal_hmac256:` followed by `11` repeated 32 times; `decision_id` is `command_sha256:` followed by `22` repeated 32 times. Hold these bytes fixed to isolate treatment-key separation. They are synthetic coordinate bytes, not valid live foreign references.
- For the execution-hash vector, use every Section 11.1 literal and derived context/seed/configuration value. `base_configuration_sha256` and each otherwise unspecified `sha256:` input use `11` repeated 32 times. Set `scenario_sha256` to `11` repeated 32 times in A/C and `22` repeated 32 times in B to represent a changed treatment-bearing fixture. The two `prehistory_sha256:` source IDs use `33` and `44` repeated 32 times respectively; the creation revision is `p05_0002_append_only_guards`. These stand-ins exercise the exact run hash formula only; end-to-end tests must instead use valid matching fixture, configuration, checkpoint, and source artifacts.

The following cells contain full lowercase digest/output hex; context/run ID prefixes are exactly those in Sections 11.1–11.2. Recompute these constants independently before accepting the later implementation; never generate expected values by calling the implementation under test.

| Value | A | B | C |
| --- | --- | --- | --- |
| `matched_scenario_id` | `2cff54b8a6fbfd9b155288138aadce9b581cead91934a715ec32ac2a69376ff1` | `2cff54b8a6fbfd9b155288138aadce9b581cead91934a715ec32ac2a69376ff1` | `c8a6212c64c894b528eec7e3c50f14436f589c88ed3e4923eee37eebdde0329f` |
| `exogenous_randomness_context_id` | `7642e64406d2770f9d9c397f2de70163906b41df28fac0e05edbefd82a5edab1` | `7642e64406d2770f9d9c397f2de70163906b41df28fac0e05edbefd82a5edab1` | `8c992726467f139572891e8cde6c62043050348c562274935f367ec4278d609a` |
| `treatment_id` | `b5108564e70317429011792f4d20bd4e8811c3256b3ec1080251f9f8e0e92c6f` | `048c9c932273715b81ffb72171196251d6645d3334f348a599ccc551f1e986c2` | `b5108564e70317429011792f4d20bd4e8811c3256b3ec1080251f9f8e0e92c6f` |
| `treatment_randomness_context_id` | `12adda8bb64afb7d16ee1151c6e23d44c1071617ed62ccbdef2283915002bdb2` | `a3b5c741f535946fbbdf66ba102a04fac55d51c66f6c4e68c60d59bac4acb725` | `0b8c9b97cb24ea77c0bd2ac533dfc61f0902d55bf0ea04620de5d7540e07d1a5` |
| `rank_output` | `4a72415cdeebe45a9d633f59bfba31c3a3dad9db86a7a1c14042e50978d1a8fb` | `4a72415cdeebe45a9d633f59bfba31c3a3dad9db86a7a1c14042e50978d1a8fb` | `b30e71204275b8dd77d9992668ef5e3021c009b72619d51891671238484115cb` |
| `treatment_output` | `4577eb325b73b6d63f3e73d3efac1712a7d1dc9ddc79cd55da53e6e17f750003` | `04aae5a31be24bbe9717766b8021db5c17b9f6a2a66ac286eaae3b211938155c` | `d6a7297f6763023ac0920d94f9ee35a0ba50d2d758460b8a8f1d31bc069f589f` |
| `run_id` | `02ae2e04b78db0a48ce4aa25f178b80680fba332c261ecb468906f90938601d0` | `a6ced67c975e4b3510ae1dce5232d5fb7e6f16e09637e18b9f78254ac7ed040a` | `ca5f4d3d7b4e899e1d14c18e645f4356f2e839bc27837e8acafca3d83074486a` |

The same-coordinate rank output is identical in A/B; C separates the block. A/B have distinct treatment contexts, treatment outputs, and execution hashes. Required negative vectors also cover each class/domain/prefix mismatch, forbidden coordinate field, context-definition substitution, seed mismatch, index overflow, and same-coordinate conflicting output. Golden constants supplement rather than replace R1–R7 integration and failure-injection gates.

### 22.2 Ordering, atomicity, one writer, and idempotency

- Shuffled command input and exactly reversed arrival produce identical batch, expected-set, command, request, insertion-ordinal, event-sequence, receipt, and terminal values.
- Thread and process timing permutations produce identical order independently of arrival.
- Forged batch, command, request, rank, command-local ordinal, event ordinal, insertion ordinal, emitter, subject, and expected-set values fail before mutation.
- Duplicate submissions or conflicting payloads for one scheduled slot fail rather than receiving arrival-derived ordinals; identical content in two intentionally distinct slots preserves both scheduled commands.
- One principal with multiple commands receives the exact engine-scheduled local ordinals and one shared independent-schedule rank, with no payload/schema/command-ID sorting.
- **A — Payload independence:** isolated copies of the same run/seed/schedule/principals, supplied different valid command payload contents, retain exactly the same cross-principal seeded order. Content-addressed batch/command/request IDs may differ.
- **B — No cross-actor reshuffle:** changing only one actor's valid payload preserves every principal's exact rank bytes and relative order, not only that actor's position.
- **C — Semantic local order:** change payload values and reverse their hash ordering across multiple commands of one principal; their preassigned semantic command slots/ordinals and execution order remain unchanged. State-dependent fixture values must remain valid in that intended order.
- **D — Arrival independence:** shuffled, reversed, thread, and process arrival permutations preserve the complete frozen schedule, principal order, and per-principal slot order; a later schedule cannot overtake an earlier one.
- **E — Seed sensitivity:** fixed schedule semantics with different seed vectors may produce different principal ranks/order while preserving the intended command slots, absence of payload influence, and arrival independence. Compare corresponding principal kind/ordinal when seed-derived run/principal IDs differ.
- Equal injected rank bytes use semantic kind/ordinal before local command ordinal, preserving matched-treatment actor order even when principal IDs differ; command IDs/payloads never become collision tie-breakers. A forged schedule/slot or changed payload for an already committed schedule fails closed.
- The registered occurrence/transition command produces exactly two events ordered by event ordinals `0` and `1`.
- Missing, late, unexpected, and conflicting complete command sets fail before `BEGIN IMMEDIATE`.
- Exact contiguous sequence allocation and no gaps after rollback.
- Atomic schedule/request/transition/state/event/observation/visibility/evidence/link/receipt/outbox commit.
- Failure injection after each write step proves complete rollback.
- A second process/thread writer is denied while read-only projections remain available.
- Concurrent valid submissions serialize by deterministic order, not arrival.
- Initialization, ordinary commit, and migration each use the exact typed transition and non-circular formula; every inserted authoritative row/control update is represented and validated.
- Instrument ordinary terminal computation at history sizes `N` and `2N` with an equally sized current delta: it consumes only the verified previous terminal, bounded control projections, and current delta. A full-snapshot/history enumerator is forbidden on this path; no earlier immutable rows or historical prefixes are serialized/hashed.
- A complete open/replay integrity audit visits transitions once, hashes each referenced immutable row once, validates each receipt at its own transition, and enumerates row coverage once. Operation-count fixtures demonstrate linear scaling in total bytes/rows/reference edges at `N` and `2N`, not nested prefix reconstruction; elapsed time alone is insufficient evidence.
- Tamper with a historical transition, a referenced immutable row, row coverage, chain linkage, or stored terminal: full validation fails against the recorded chain and trusted captured terminal. Current stored head/schema/state mismatches fail the bounded ordinary-commit checkpoint check.
- Full logical-state hashing runs at snapshot/full-integrity/final replay gates and is absent from ordinary before/after-commit and every-prefix replay verification.
- Changing any included receipt field changes the expected terminal and fails identifier/terminal validation.
- Changing only the redundant excluded `repository_terminal_after` copy leaves the recomputed expected terminal unchanged but fails `receipt_terminal_mismatch`.
- Exact idempotent replay returns the original byte-identical receipt and original terminal without mutation, including after later commits and the reviewed migration round trip; it never applies an old state-dependent handler to the current state. Changed payload or same-ID/different-content conflicts.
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
- The data-bearing `p05_0001_event_store` ↔ `p05_0002_append_only_guards` round trip appends exactly two typed migration transitions and changes only their corresponding current schema/generation/head metadata, terminal, and full logical-state hash. Run ID, creation identity, event/export anchors, prior event/outbox/JSONL bytes, source IDs, prior receipts/transitions, runtime/source/dependency provenance, and registry bytes remain unchanged.
- A schema revision change does not authorize new source/dependency/runtime/registry provenance or future-phase behavior in an existing run; unsupported changes fail closed pending a separate review, with no future-phase migration fixture.
- Snapshot interruption before/after every fsync/publication boundary.
- Snapshot logical-state, manifest, and artifact-integrity validation records both creation and current schema identities.
- Replay interruption/resume and altered-checkpoint rejection.
- Replay walks initialization/commit/migration transitions once, preserves historical creation anchors, reconstructs only the reviewed Phase 5 schema generations, and reaches the target current schema. Checkpoints distinguish migration positions sharing the same event sequence.
- Snapshot and replay equality for repository terminal, state, event/JSONL chains, visibility matrix, evidence graph, receipts, and exact JSONL bytes.
- Phase 5 storage checks exercise the fixed runs root/names, traversal rejection, owner and `0700`/`0600` modes, protected-file/directory symlink rejection, relevant size bounds, `0077` umask, and required same-filesystem atomic/fsync crash boundaries. General hardlink/one-link enforcement, ancestor descriptor-walking, and exhaustive FIFO/device/path-race defence are outside this phase's local threat model.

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
- JSON schema hashes for every V1 model, including independent schedule/command slots, engine state, sequence head, batch, command, request, receipt/projection, all three typed transition deltas, transition records, and separate full logical-state projection;
- complete closed command/event/payload/projection/visibility/evidence/link registry rows and hashes, plus proof the fixture exercises every row;
- migration revision IDs, script hashes, immutable run-creation revision/manifest, current revision/manifest, database-generation/operation IDs, upgrade/downgrade SQL hashes, trigger inventory, and proof historical chain anchors never change;
- canonical serialization and every identifier golden-vector hash, including different-grant/same-projection observations and wallet-container vectors;
- deterministic fixture input, event-chain, observation, visibility-matrix, evidence-graph, outbox, JSONL, state, repository-terminal, snapshot, and replay hashes;
- same-seed equality and different-seed separation results;
- complete canonical matched-scenario/configuration/treatment/context inputs and IDs, randomness-policy identity, closed process classifications, semantic-slot mappings per run, HMAC known-answer vector outputs, and R1–R7 results; record cross-treatment equal exogenous draws alongside distinct authoritative run/principal/schedule IDs, including forced rank ties and changed-source/dependency provenance;
- invalid/missing/future/invisible/fabricated/cross-principal/type/cycle case matrix, including same-time causal sequence tie-breaking and actor-assertion truth separation;
- scheduling tests A–E, frozen schedule/rank/slot vectors, payload-change rank invariance, semantic multi-command order, shuffled/reversed/thread/process arrival, forged-ID/ordinal, duplicate/missing/late/unexpected/conflicting slot/set, and multi-event-command results;
- atomicity, concurrency, one-writer, exact idempotency, rollback, current-delta-only terminal input counts, linear full-audit/replay counts, historical row/transition tampering, included-receipt mutation, and excluded-terminal-copy mismatch results;
- exact crash-boundary and recovery results;
- JSONL retry/exactly-once materialization results;
- the reviewed Phase 5 revision-pair upgrade/downgrade, explicit migration-transition chain, unchanged source/dependency/registry provenance, non-empty source WAL, pending candidate WAL, stale destination sidecar, and every before/after checkpoint/publication result;
- snapshot/replay interruption and equality results with both creation/current schema identity pairs;
- pre/post Phase 4 repository and blockchain invariance evidence obtained through existing approved verification gates, not a Phase 5 database attachment;
- proof that `wallet_container_ref` identifies no wallet fact and that no Phase 4 adapter or wallet observation was implemented;
- complete secret/capability absence scans;
- package/dependency, Gitleaks, pre-commit, diff, staged/history, and exact-path checks; and
- an explicit source/schema/import inventory proving no later-phase implementation.

Raw live seed, HMAC keys, capability values, capability-derived secrets, private Phase 4 mappings, database rows containing restricted fixture text, and private paths are excluded from evidence. The public synthetic seed specified in Section 22.1.1 may appear only as a labelled test vector, never as a live experimental seed.

## 24. Exact ordered implementation tasks

1. Reverify the Phase 4 approval boundary, clean worktree, tracked-artifact state, and protected project baselines.
2. Freeze and acquire the exact SQLAlchemy/Alembic dependency artifacts and regenerate reviewed hash locks without changing existing pins.
3. Implement canonical primitive encoders, canonical JSON validation, hash/HMAC helpers, and golden vectors.
4. Implement strict run and embedded experimental-context/coordinate models, schema-meta, principal, prehistory, timestamp, independent ordering-schedule/command-slot, engine-state, sequence-head, batch, command, request, receipt/projection, initialization/commit/migration-delta and transition-record, event, observation, visibility, evidence, link, outbox, snapshot, and replay schemas.
5. Implement the authoritative clock, separated exogenous/treatment HMAC contexts, semantic principal-slot mapping and tie-breaking, bounded buffers, and R1–R7/domain-separated vectors.
6. Implement the separately owned database path/security/connection boundary.
7. Write and hash the two manual Alembic revisions, immutable-creation/current-schema identity split, exact closed registries, constraints, indexes, and append-only guards.
8. Implement source, temporal, principal-ownership, visibility, link-type, and cycle validation.
9. Implement payload-independent engine schedule/slot/rank freezing before content-addressed expected-set/batch/command/request derivation, semantic local command order, multi-event order, writer-only insertion ordinals, and the one-writer atomic commit.
10. Implement the transactional outbox and exactly-once materializer/reconciler.
11. Implement the non-circular incremental transition chain, bounded ordinary-commit verification, linear full-chain audit, separate full logical-state hash for explicit snapshot/integrity/replay gates, and read-only projections.
12. Implement deterministic Phase 5 snapshots, manifests, and physical integrity inventory.
13. Implement only the reviewed Phase 5 revision-pair migration/publication with typed transitions, sidecar rejection, forward transition replay/checkpoints, interruption recovery, immutable historical anchors, and terminal equality.
14. Add the deterministic fixture and the complete unit/integration/security/E2E matrix.
15. Run Phase 1–4 compatibility, repository/blockchain immutability, secret, dependency, migration, reproducibility, and source-boundary gates.
16. Freeze the runtime/source tree and create the implementation commit only after all source tests pass.
17. Re-run the complete committed-tree suite, record sanitized evidence/status in a separate documentation commit, and stop at `READY_FOR_REVIEW`.

Implementation must not amend, squash, rebase, rewrite history, overwrite historical artifacts, or push.

## 25. Acceptance criteria

Phase 5 implementation may stop at `READY_FOR_REVIEW` only when:

- the authoritative clock and HMAC vectors are exact and reproducible;
- the complete command set, batch/request IDs, command IDs/local ordinals, seeded ranks, event ordinals, and writer-only insertion ordinals are deterministic and cannot be caller-controlled;
- authoritative schedule IDs retain complete run identity, while principal ranks depend only on the exogenous context, named process, and stable semantic experimental coordinates, with semantic rank tie-breaking; all scheduling tests A–E and randomness tests R1–R7 pass; treatment changes preserve matched exogenous draws while separating authoritative execution identities;
- shuffled/reversed/concurrent arrival is equal while forged, duplicate, missing, late, unexpected, or conflicting commands fail closed;
- one writer and deterministic batch/event order are enforced;
- every event/payload/projection/state schema and migration-owned registry value is exact, closed, and exercised by the fixture;
- every ordinary event commit atomically stores its schedule/request, typed transition, state/head, events, sources, authorized grants/observations, validated references/links, receipt, and outbox; initialization and migrations use their distinct typed substrate transitions without inventing behavioral events;
- database rollback produces no partial state or sequence gap;
- actor observations contain only contemporaneously permitted projections;
- fabricated, invisible, future, cyclic, invalid-type, and cross-principal references fail closed;
- claims remain claims and cannot become objective truth automatically;
- same-time causal order uses sequence as its tie-breaker, and actor links remain actor-owned assertions rather than causal proof or truth;
- every identifier has its exact prefix/domain/canonical model/exclusions, and observations differ across grants or schemas;
- terminal-after is derived once from the verified terminal-before plus the current typed transition hash, excluding its own result; all new authoritative content is represented and prior transition bytes are immutable;
- operation-count tests prove ordinary terminal computation does not scan/hash historical rows and complete open/replay validation is a single linear traversal, never reconstruction of every historical receipt prefix;
- the separate full logical-state hash is validated at snapshot/full-integrity/final replay gates without entering the ordinary commit path or terminal inputs; historical transition/content tampering and redundant receipt-terminal mismatch are detected;
- exact idempotent replay returns the original receipt and terminal without mutation;
- JSONL is an exact append-only materialization of the committed outbox and never a second source of truth;
- every crash boundary recovers deterministically;
- immutable run-creation schema identities anchor every historical chain; Phase 5 tests only its own reviewed revision pair, and future-phase data-bearing continuation requires separate source/dependency/schema-runtime/registry/run-identity review;
- source/candidate WAL checkpointing, empty-sidecar main-only publication, stale-sidecar rejection, migration upgrade/downgrade, snapshot, and replay tests pass;
- no downgrade/re-upgrade changes a run ID, creation manifest, chain anchor, historical event/outbox/JSONL hash, source ID, or prior receipt;
- same-seed/same-input fixtures are byte/hash equal and different seeds separate;
- read-only research projections cannot mutate authoritative state;
- Phase 3/4 prehistory remains distinct from Phase 5 behavioural sequence;
- `wallet_container_ref` is neutral and no Phase 4 adapter, wallet observation, or time-specific wallet fact exists;
- the Phase 4 repository and blockchain are unchanged;
- no capability or secret reaches a prohibited surface;
- filesystem controls match the trusted single-operator threat model and Section 8's proportional owner/mode/symlink/bounds/atomicity requirements;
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

## 27. Historical planning-run validation and terminal state

The original plan was committed in `2f3d9b8527b3620b15d549ed920b137b697705b0` and subsequently corrected at the externally reviewed HEAD `1d030e7bd8702b11069bfb9847c43d349c85c32d`. The user reports that external review completed before this new research-design finding; the repository had not recorded plan approval. This bounded amendment starts from that exact clean HEAD, changes a material normative invariant, and therefore leaves the amended plan `PLAN_READY_FOR_REVIEW`. It must verify:

- the original planning/Phase 4 approval anchors remain unchanged and the amendment base is the reviewed HEAD above;
- the amendment diff contains only this Phase 5 plan, project-local README/PROGRESS/IMPLEMENTATION_PHASES synchronization, and the directly relevant research-design clarification in `docs/architecture/agent-cognitive-architecture.md`;
- all required objectives, schemas, versions, formulas, ordering, atomicity, visibility, evidence, recovery, replay, tests, evidence, non-goals, and Phase 4 boundaries are explicit;
- exogenous keys/coordinates and rank tie-breakers exclude treatment-bearing execution identities and configuration, while run identity retains full provenance; tests R1–R7 and existing scheduling tests A–E are required;
- repository terminals use typed initialization/commit/migration transitions, the verified previous terminal, and only the current delta; the construction is non-circular and full chain/replay validation is linear without historical-prefix recomputation;
- separate full logical-state hashing remains available for explicit snapshots/integrity/replay gates and is absent from ordinary commit verification;
- immutable run-creation schema identity is distinct from current schema identity and historical chain anchors cannot change;
- only the Phase 5 revision-pair migration/recovery boundary is specified; future data-bearing changes require a separate provenance/registry/run-identity review;
- filesystem requirements retain the proportional trusted-local-operator controls without general hardlink or descriptor-walking requirements;
- command IDs, command/event ordinals, ranks, and writer-assigned insertion ordinals cannot be caller-controlled;
- registered existing reference IDs remain permitted only with exact type/run/existence/ownership/visibility/temporal validation and confer no identity-creation authority;
- the command, event, payload, projection, visibility, evidence/link, engine-state, sequence-head, request, and receipt registries/schemas are exact and closed;
- every Phase 5 identifier has a complete prefix/domain/hash/canonical-model/exclusion/collision contract;
- same-time causal order uses sequence as its tie-breaker and actor links remain assertions;
- `wallet_container_ref` is neutral and no wallet fact or Phase 4 adapter is implemented;
- `git diff --check` passes;
- no source, test, dependency, configuration, migration, database, runtime artifact, Docker resource, Core state, wallet state, or ignored run artifact was created or modified;
- documentation/static checks and independent formula-vector calculations are run using temporary paths outside project runtime state; documentation-safe secret/pre-commit checks run when available; Phase 5 runtime/replay tests remain requirements for later approved implementation, and Docker is not invoked;
- Phase 6 was neither planned nor implemented;
- this amendment remains an uncommitted documentation-only diff for external review; the earlier correction-commit requirement applied to the completed correction run, not this amendment; no approval commit is created; and
- no Git commit amendment, squash, rebase, history rewrite, or push is performed; neither the prior review nor these edits approve the amended plan.

Phase 4 plan — `APPROVED`

Phase 4 implementation — `APPROVED`

Phase 5 plan — `PLAN_READY_FOR_REVIEW`

Phase 5 implementation — `NOT_STARTED`

Phase 6 plan — `NOT_STARTED`

Phase 6 implementation — `NOT_STARTED`

Next action: independent review of this Phase 5-specific plan. Do not implement Phase 5 before explicit plan approval.

### Explicit amended-plan approval — 2026-09-08

The user explicitly approved the complete amended plan after independent external review and authorized implementation from the committed approval boundary. Section 27 above preserves the earlier planning-run record. Current states: Phase 4 plan and implementation `APPROVED`; Phase 5 plan `APPROVED`, implementation `NOT_STARTED`; Phase 6 plan and implementation `NOT_STARTED`. Execute only Phase 5 under Section 24 and stop at `READY_FOR_REVIEW`; do not self-approve implementation or begin Phase 6.
