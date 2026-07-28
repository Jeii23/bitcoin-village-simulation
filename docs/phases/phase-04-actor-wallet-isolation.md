# Phase 4 Plan — Actor Wallet Isolation

- Plan status: `APPROVED`
- Implementation status: `APPROVED`
- Planning date: `2026-07-27`
- Planning base: `27a92444bba185587bb315f5652966bd2040ff9b`
- Implementation date: `2026-07-28`
- Implementation base: `28ede183f5461c62d3dbb046a3d28a223e0e7cf3`
- Runtime/source commit: `ab747675a6e37f058f386ac2d9c8d187d8b50667`
- Implementation evidence: `docs/evidence/phase-04.md`
- Canonical architecture: `IMPLEMENTATION_PHASES.md`
- Approved predecessor: Phase 3 plan and implementation `APPROVED`
- Approved Phase 3 specification: `docs/phases/phase-03-bitcoin-gateway-bootstrap.md`
- Approved Phase 3 evidence: `docs/evidence/phase-03.md`
- Approved cognitive architecture: `docs/architecture/agent-cognitive-architecture.md`
- Baseline chain: Bitcoin Core `30.3` regtest, sealed Phase 3 checkpoint at height `102`
- Review gate: Phase 4 implementation is independently approved; Phase 5 remains unplanned and unimplemented

## 1. Precise objective

Implement the actor-wallet and capability boundary over the already approved Phase 3 checkpoint.

Phase 4 creates one encrypted P2WPKH descriptor wallet and one actor-scoped bearer capability for each of the fifteen canonical inhabitants. The default wallet for each actor adopts exactly that actor's four existing `four_split_40_30_20_10_v1` bootstrap outputs from the Phase 3 private manifest. Adoption must not create a transaction, mine a block, change a satoshi value, alter output geometry, pay a fee, inject supply, or rewrite the Phase 3 manifest.

After adoption, the gateway provides only actor-authenticated wallet inventory, balance, UTXO, history, address-management, additional-wallet, and explicit reservation operations. It derives ownership from the authenticated capability, never from an actor identifier, Core wallet name, passphrase, or descriptor supplied by a caller.

Phase 4 stops before transaction estimation, PSBT creation, signing, finalization, preflight, broadcast, mining, settlement, event-engine persistence, economy, LLM integration, cognition, government inference, evaluator logic, administrator access, or wallet-secret export.

## 2. Scientific purpose

Actor-wallet isolation is experimental infrastructure, not merely access control. Later privacy and economic results are interpretable only if:

- every owned outpoint is attributed to exactly one actor;
- one actor cannot observe another actor's private wallet view or reserve another actor's coins;
- bootstrap ownership is adopted without adding behavioral transactions or changing the controlled initial UTXO geometry;
- the wallet layer returns neutral facts instead of ranking inputs or teaching privacy heuristics;
- wallet and address creation occurs only after an explicit actor operation; and
- later signing authority can be bound to the same actor capability without exposing Core credentials, wallet passphrases, or private descriptors to an LLM.

The Phase 3 distribution transaction remains bootstrap-classified and excluded from behavioral transaction counts. Its downstream geometry remains a controlled experimental input. Phase 4 must preserve both facts.

## 3. Approval gates and dependencies

Implementation may begin only after all of the following are true:

1. this plan is explicitly approved;
2. Phase 3 plan and implementation remain `APPROVED`;
3. the implementation run starts from the clean commit containing the approved form of this plan;
4. the active Core and gateway state verify against the sealed Phase 3 private manifest;
5. the same encrypted Phase 3 provisioning artifact is available for an explicit fresh local-operator unlock;
6. the Phase 3 Core image, Python baseline, gateway build inputs, source identity, and bootstrap manifest remain available as immutable evidence; and
7. no unrelated workspace project is modified.

The Phase 3 private manifest is the ownership source of truth for initial actor addresses, scripts, values, and outpoints. Current tested code is authoritative for the Core transport, bootstrap verification, service topology, error sanitization, and credential boundary. The approved roadmap is authoritative for phase ownership.

Preparing or approving this plan does not authorize Docker mutation, provisioning-root decryption, wallet creation, descriptor import, capability generation, address generation, UTXO locking, or any other Phase 4 runtime action.

## 4. Threat model and proportional security boundary

The approved threat model is local and proportional:

- one trusted operator controls the host and Docker daemon;
- Bitcoin Core runs only on regtest;
- all funds are fictitious and have no monetary value;
- the services are not intended to be exposed publicly;
- the host is not treated as an adversarial multi-user environment; and
- the default Compose networks remain internal with no host-published gateway or Core port.

Within that boundary, actor isolation is mandatory for both security and scientific validity. Accidental or forged cross-actor requests, caller-selected Core wallet paths, secret leakage into ordinary logs, and future LLM-supplied identity fields must fail closed.

The actor bearer capability is appropriate only for the internal trusted-host topology. Public, remote, or adversarial multi-tenant deployment would require a separate reviewed transport-authentication and service-hardening design.

The accepted optional Phase 3 bootstrap/recovery process lock and stricter Phase 3 raw-transaction/private-export path validation are outside Phase 4. This plan neither implements them nor turns them into Phase 4 tasks.

## 5. Exact implementation scope

### 5.1 Included

- A strict `ActorWalletConfigV1` policy file.
- A private gateway-local actor/wallet repository.
- One deterministic actor capability per canonical actor.
- A fixed local-operator capability-bundle export with no stdout disclosure.
- One encrypted default Core descriptor wallet per actor.
- Reconstruction and import of exactly four Phase 3 bootstrap descriptors into the matching default wallet.
- A bounded height `0..102` bootstrap rescan and exact four-outpoint verification per actor.
- Opaque actor-scoped wallet and address handles.
- A maximum of four wallets per actor, including the default wallet.
- Explicit creation of additional empty encrypted actor wallets.
- Explicit creation of deterministic P2WPKH receive or change addresses.
- Neutral, integer-satoshi balance, UTXO, history, wallet, and address views.
- Canonical `txid:vout` UTXO ordering with no ranking or recommendation.
- Explicit reservation and release of caller-selected owned outpoints.
- Persistent Core locks plus a gateway reconciliation record for reservations.
- Per-actor and per-wallet serialization inside the single gateway process.
- Strict actor HTTP routes on the existing internal `gateway_api` network.
- Sanitized capability-aware audit records and stable error codes.
- Phase 4 source, image, configuration, adoption, isolation, recovery, and test evidence.

### 5.2 Explicit non-goals

Phase 4 does not add:

- an event engine, world clock, SQLAlchemy model, Alembic migration, JSONL outbox, snapshot, replay, or clone;
- an economy, invoice, delivery, tax, government, evaluator, administrator, request adjudicator, or reporting runtime;
- an OpenRouter client, prompt, model call, agent decision schema, memory, belief, plan, reflection, relationship, or cognitive record;
- transaction estimation, fee calculation, `ManualTransactionAttemptV1`, PSBT creation, PSBT update, signing, combination, finalization, preflight, broadcast, mempool settlement, or mining;
- automatic UTXO selection, automatic change, output repair, a wallet-funded transaction, or any input recommendation;
- a government treasury capability or technical-mining spend capability;
- wallet backup, `sealed_export`, `inspect_plaintext`, plaintext secret inspection, remote secret transport, or a recovery export;
- private-manifest access through actor HTTP routes;
- a simulator service or a host-published API;
- TLS, remote-user authentication, hostile multi-tenancy, a distributed lock, message broker, ZMQ infrastructure, generic Core endpoint, new network, host port, or production secret manager;
- P2TR, mixed scripts, arbitrary scripts, RBF, CPFP, mainnet, public testnet, signet, Core 31.x, or real funds;
- a change to Phase 3 supply, transaction structure, block history, output permutation, bootstrap classification, or behavioral-measurement start; or
- Phase 5 or later functionality.

## 6. Phase 3 handoff preconditions

Before actor adoption, the gateway must verify:

- the bootstrap journal state is `SEALED`;
- the private Phase 3 manifest envelope and hash are valid;
- Core is exactly version `30.3` on regtest;
- height is exactly `102`, the best block matches the manifest, and block `103` does not exist;
- txindex is synchronized and the mempool is empty;
- all sixty-two Phase 3 transaction outputs still match the manifest;
- the economic equation remains government `14,000,000` + actors `136,000,000` + temporary/test `0` + administrative holding `0` = `150,000,000` sats;
- exactly the approved technical-mining and government-treasury administrative wallets exist before actor adoption;
- neither administrative wallet contains an actor descriptor; and
- no previous Phase 4 adoption repository or actor wallet exists unless it is an exact recoverable prefix of this plan's adoption state machine.

The Phase 3 manifest remains immutable. Phase 4 writes a separate private `ActorWalletAdoptionManifestV1` tied to the Phase 3 manifest hash.

## 7. Actor capability model

### 7.1 Capability derivation

During adoption only, a fresh operator unlock reconstructs each approved Phase 3 `actor_root(actor_identifier)`. Phase 4 derives one 32-byte capability secret per actor:

```text
actor_capability_secret = HMAC-SHA256(
    key=actor_root,
    message=ASCII("bvs-phase04-actor-capability-v1")
            || 0x00 || ASCII(scenario_id)
)
```

`scenario_id` is the already validated ASCII string `closed_supply_150m_v1`. The wire token is exactly forty-eight ASCII characters:

```text
"bvs4_" + base64url_no_padding(actor_capability_secret)
```

The base64url component is the RFC 4648 URL-safe encoding of all 32 secret bytes with both `=` padding characters omitted, so it is exactly forty-three characters. The repository stores only the following full, untruncated domain-separated fingerprint and the private actor mapping; it never stores the raw bearer token:

```text
"cf_sha256:" + lowercase_hex(
    SHA256(
        ASCII("bvs-phase04-capability-fingerprint-v1")
        || 0x00
        || actor_capability_secret
    )
)
```

The raw token is secret; its fingerprint is private pseudonymous authorization metadata. Both are governed by Section 15's collision and canonical-encoding rules. The raw token is excluded from ordinary configuration, repository rows, responses, exceptions, traces, Docker metadata, logs, audit events, tracked evidence, Git, and model-facing data.

### 7.2 Capability bundle

`ActorCapabilityBundleV1` is a local-operator-only secret artifact containing the exact actor-identifier-to-token mapping needed by later deterministic engine phases. It is:

- generated only while the same approved provisioning root is unlocked;
- written only to Section 12's exact ignored host-private path through its adoption-only mount;
- owned by the invoking user with mode `0600`, one link, and a mode-`0700` parent;
- never printed to stdout or copied into tracked evidence;
- never mounted into Bitcoin Core;
- not mounted into a simulator because no simulator exists in Phase 4; and
- registered with the Phase 1 secret scanner whenever loaded in a test client.

Its strict content has exactly `schema_version="actor-capability-bundle-v1"`, `scenario_id`, `capability_policy_id`, and `actors`. `actors` is an array in canonical Phase 3 actor ordinal order; every entry has exactly `actor_identifier` and `capability_token`. It is encoded with Section 15's canonical JSON plus one LF byte. Its bytes and hash are secret-derived and never enter tracked evidence.

Re-export requires a fresh operator unlock, recomputation of the same tokens, and exact comparison with the stored capability fingerprints. It never rotates or substitutes a token silently.

### 7.3 HTTP authentication

Every actor route requires exactly one `Authorization: Bearer <bvs4 token>` header. Authentication:

1. validates the fixed token shape and length without logging it;
2. computes the domain-separated fingerprint;
3. compares candidate and stored fingerprints with constant-time comparison;
4. resolves the private actor principal and its allowed wallet handles; and
5. constructs a non-serializable `ActorAuthorizationContextV1`.

Missing, duplicated, malformed, unknown, or disabled credentials return the same sanitized authorization failure. A request body cannot contain an actor identifier, capability scope, Core wallet name, passphrase, descriptor, or private key.

The decoded 32-byte token is held in a separate bounded mutable `ActorCapabilitySecretBuffer`, never in `ActorAuthorizationContextV1`. A read-only route clears that buffer immediately after authentication. A mutating route may pass it only to the closed identifier/wallet derivation functions after the route's correct internal authorization primitive succeeds: `POST /v1/actor/wallets` uses `require_actor_principal(context)`, while an existing-wallet mutation uses `require_owned_wallet(context, wallet_handle)`. Every request handler clears the buffer in its `finally` path. The buffer is itself non-serializable, redacted, non-persistent, and unavailable to response/error/model code.

The future simulator will hold and route these capabilities according to engine-owned principal identity. The tokens must never be inserted into an LLM prompt, ordinary tool result, memory, rationale, or log.

### 7.4 Closed Phase 4 scopes

The actor capability authorizes only:

- `wallet_read`;
- `address_read`;
- `address_create`;
- `wallet_create`;
- `reservation_read`;
- `reservation_create`; and
- `reservation_release`.

It does not authorize bootstrap administration, private-manifest export, government treasury access, technical-mining access, wallet-secret export, signing, PSBT operations, transaction broadcast, mining, or arbitrary Core RPC.

Phase 4 defines two separate internal authorization primitives:

- `require_actor_principal(context)` accepts only an already authenticated `ActorAuthorizationContextV1`, validates that its private actor principal exists, is active, and has the exact scope bound to the closed route, and returns only the private actor-principal record needed by internal code. It accepts no actor identifier, ordinal, capability fingerprint, scope, or Core wallet name from the caller, reveals no actor identifier or private mapping in actor-facing output, and never treats a claimed identity as proof. `POST /v1/actor/wallets` binds `wallet_create` and uses this primitive because the wallet to be created has no existing handle or ownership record.
- `require_owned_wallet(context, wallet_handle)` first enforces the active principal and exact route-bound scope, then resolves only the private existing-wallet record whose opaque handle belongs to that principal.

The required scope is a fixed handler binding, never a request value. `require_actor_principal(context)` cannot accept or synthesize a wallet identity, and `require_owned_wallet(context, wallet_handle)` cannot substitute a caller-supplied actor, Core name, or ordinal for the repository record. Later phases must extend the closed scope enum under their own approved plans rather than bypassing these primitives. Phase 4 exposes no spend or secret-access endpoint and returns no backup material.

### 7.5 Capability/key security contract

The deterministic capability-derived wallet-root design is accepted with an explicit security consequence:

- possession of a raw `bvs4_...` capability is cryptographically sufficient to derive that actor's Phase 4 wallet roots, Core wallet passphrases, and future Phase 4 P2WPKH private keys by the public formulas in Sections 8 and 15;
- the closed scopes above constrain service/API behavior but do not cryptographically attenuate the raw token;
- this coupling is accepted only for the approved local trusted-host, internal-network, fictitious-regtest threat model;
- the future deterministic simulator engine may hold the capability in its private principal-routing boundary, but an LLM never receives the token;
- disclosure of a raw capability is treated as compromise of all wallet material derived from that capability, even if no spend or secret route was invoked;
- publication of the source code and derivation formulas, including on GitHub, is expected and does not weaken the design while the 256-bit capability remains secret; and
- later `WalletSecretAccessV1` remains necessary because the model does not possess the capability and may receive plaintext wallet material only through a separately approved, deliberate, owner-authorized action.

This plan does not respond to that accepted coupling by adding TLS, remote authentication, hostile multi-tenant infrastructure, hardware security modules, a distributed lock, or a generic secret-management platform.

## 8. Bitcoin wallet and key domains

### 8.1 Wallet identities

Each actor starts with wallet ordinal `0`. Additional wallets use ordinals `1`, `2`, and `3`. No actor may own more than four wallets.

The internal identity coordinate is:

```text
actor:<canonical_actor_identifier>:wallet:<ordinal>
```

Core wallet names remain opaque hashes derived inside the gateway. They are never accepted from or returned to an actor. Actor-visible handles are separately derived opaque values:

```text
"aw_" + LOWERHEX(
    HMAC-SHA256(
        key=actor_capability_secret,
        message=ASCII("bvs-phase04-wallet-handle-v1")
                || 0x00 || U32BE(wallet_ordinal)
    )
)[0:24]
```

A handle is valid only after the authenticated capability resolves its actor. A handle belonging to another actor produces the same authorization failure as an unknown handle.

### 8.2 Operational wallet roots and passphrases

For each wallet ordinal:

```text
actor_wallet_root = HMAC-SHA256(
    key=actor_capability_secret,
    message=ASCII("bvs-phase04-wallet-root-v1")
            || 0x00 || U32BE(wallet_ordinal)
)
```

The Core wallet passphrase is:

```text
base64url_no_padding(
    HMAC-SHA256(
        key=actor_wallet_root,
        message=ASCII("bvs-phase04-wallet-passphrase-v1")
    )
)
```

The passphrase is exactly the forty-three-character unpadded RFC 4648 URL-safe encoding of all 32 HMAC bytes. The raw capability, wallet root, and passphrase are secrets that exist only in bounded process memory. The gateway locks every actor wallet outside the narrow descriptor-import operation. Phase 4 performs no signing operation.

### 8.3 Initial bootstrap descriptors

Wallet ordinal `0` imports exactly the matching actor's four Phase 3 descriptors:

- `split_40 / 0`;
- `split_30 / 0`;
- `split_20 / 0`; and
- `split_10 / 0`.

These four private descriptors are reconstructed from the approved Phase 3 actor root, not from the capability-derived future-address domain. Their public descriptor, address, script, value, logical slot, and physical outpoint must match the private Phase 3 manifest exactly.

No actor bootstrap descriptor may appear in:

- another actor wallet;
- the technical-mining wallet;
- the government-treasury wallet;
- a new additional wallet;
- the Phase 4 capability bundle; or
- an ordinary HTTP response.

### 8.4 Future Phase 4 addresses

New addresses use a Phase 4-only domain and do not change the four bootstrap descriptors:

```text
candidate = HMAC-SHA256(
    key=actor_wallet_root,
    message=ASCII("bvs-phase04-p2wpkh-key-v1")
            || 0x00 || ASCII(branch)
            || 0x00 || U32BE(address_index)
            || U32BE(rejection_counter)
)
```

`branch` is exactly ASCII `receive` or `change`; `rejection_counter` begins at zero and advances through the unsigned 32-bit range only until the first scalar in `1..n-1` for secp256k1 order `n`. Exhaustion fails closed. The first valid scalar is converted in memory to compressed testnet WIF solely for `getdescriptorinfo` and `importdescriptors`. The imported descriptor is a single-key `wpkh(...)` descriptor with `active=false`; `internal=true` only for `change`. Labels are omitted because the approved Phase 3 evidence records the Core 30.3 inactive-descriptor label limitation.

Address indexes begin at zero independently for each wallet and branch. They advance only after an explicit idempotent actor request succeeds. The gateway never calls `getnewaddress`, `getrawchangeaddress`, or a wallet keypool.

Every returned address must match `bcrt1q` P2WPKH and decode to `witness_v0_keyhash`. P2TR, P2WSH, P2SH, bare scripts, and arbitrary descriptors are rejected.

### 8.5 Core wallet creation contract

Every actor wallet uses:

```text
createwallet(
    wallet_name=<gateway-derived internal name>,
    disable_private_keys=false,
    blank=true,
    passphrase=<derived in memory>,
    avoid_reuse=false,
    descriptors=true,
    load_on_startup=true,
    external_signer=false
)
```

Creating an additional wallet creates no address automatically and has no chain effect. The actor must separately request each receive or change address.

## 9. Ownership and visibility rules

- Each Phase 3 actor output belongs to exactly one actor and exactly one default actor wallet.
- A matching capability may see the output as owned, solvable, and reservable.
- A non-matching actor capability receives no private existence, ownership, balance, history, address, or reservation information.
- Technical-mining and government identities may observe the public chain through later authorized chain interfaces but never see an actor output as owned wallet state.
- Actor routes never expose the complete private Phase 3 manifest or another actor's mapping.
- Public-chain visibility and private wallet ownership are separate. Isolation does not hide a public output from later government chain observation.
- The private actor/output mapping remains evaluator/researcher-private and gateway-private.
- Actor wallet state cannot be used by the government before the separately reviewed government phase.
- Government observations and hypotheses never receive evaluator truth or this private ownership mapping.
- No LLM belief, plan, rationale, request field, or claimed actor identifier mutates deterministic engine, repository, Core, or ownership ground truth.
- Any later wallet-secret request must prove ownership from the same authenticated capability and private wallet record; a claimed actor identifier or caller-supplied wallet name is never owner proof.
- Any later private administrator remains read-only and cannot become an actor principal, wallet owner, signer, or mutation path.
- No actor capability can spend in Phase 4 because there is no signing or broadcast interface.
- Reservations do not change ownership, supply, confirmation, or chain state.

## 10. Neutral actor wallet interfaces

### 10.1 HTTP routes

The existing liveness, readiness, and aggregate bootstrap checkpoint routes remain unchanged. Phase 4 adds only:

| Method and path | Strict input | Output | Mutation |
| --- | --- | --- | --- |
| `GET /v1/actor/wallets` | bearer capability | `ActorWalletListViewV1` | none |
| `POST /v1/actor/wallets` | `CreateActorWalletRequestV1` | `ActorWalletViewV1` | creates the next ordinal wallet only |
| `GET /v1/actor/wallets/{wallet_handle}/balance` | bearer capability and owned handle | `ActorBalanceViewV1` | none |
| `GET /v1/actor/wallets/{wallet_handle}/utxos` | bearer capability and owned handle | `ActorUtxoListViewV1` | none |
| `GET /v1/actor/wallets/{wallet_handle}/history` | bearer capability and owned handle | `ActorHistoryViewV1` | none |
| `GET /v1/actor/wallets/{wallet_handle}/addresses` | bearer capability and owned handle | `ActorAddressListViewV1` | none |
| `POST /v1/actor/wallets/{wallet_handle}/addresses` | `CreateActorAddressRequestV1` | `ActorAddressViewV1` | imports one exact new descriptor |
| `GET /v1/actor/wallets/{wallet_handle}/reservations` | bearer capability and owned handle | `UtxoReservationListV1` | none |
| `POST /v1/actor/wallets/{wallet_handle}/reservations` | `CreateUtxoReservationRequestV1` | `UtxoReservationV1` | locks only exact selected outpoints |
| `POST /v1/actor/wallets/{wallet_handle}/reservations/{reservation_handle}/release` | `ReleaseUtxoReservationRequestV1` | `UtxoReservationV1` | unlocks only that reservation |

The exact mutating request bodies are:

- `CreateActorWalletRequestV1`: `idempotency_key` only;
- `CreateActorAddressRequestV1`: `idempotency_key` and branch exactly `receive` or `change`;
- `CreateUtxoReservationRequestV1`: `idempotency_key` and ordered `outpoints`; and
- `ReleaseUtxoReservationRequestV1`: `idempotency_key` only.

An idempotency key is a non-secret, caller-chosen ASCII string of `16..64` characters matching `[a-z0-9][a-z0-9_-]*`. Read routes accept no body. No Phase 4 route accepts query parameters.

`ActorWalletViewV1` contains only wallet handle, ordinal, default-wallet flag, address count, active-reservation count, and wallet validity status. `ActorWalletListViewV1` sorts those views by ordinal and also reports the fixed maximum and remaining wallet counts. `UtxoReservationV1` contains only reservation handle, wallet handle, state, repository sequence, and the exact ordered outpoints. These views contain no actor identifier or Core-private field.

Dynamic path components accept only opaque Phase 4 handles. Query strings, caller-selected RPC names, arbitrary URLs, Core wallet paths, descriptor text, actor identifiers, and extension maps are rejected.

Every mutating request includes a bounded idempotency key. Repeating the same key with canonically identical validated input returns the same result. Reusing a key with different validated input fails.

Authorization is route-specific:

- `GET /v1/actor/wallets` uses `require_actor_principal(context)` with the fixed `wallet_read` scope.
- `POST /v1/actor/wallets` uses `require_actor_principal(context)` with the fixed `wallet_create` scope.
- Creating an address; listing, creating, or releasing reservations; and all scoped balance, UTXO, history, and address reads use `require_owned_wallet(context, wallet_handle)`.
- Every future operation on an existing wallet must use `require_owned_wallet(context, wallet_handle)` unless a later reviewed plan replaces this contract.

Under the per-actor serializer, `POST /v1/actor/wallets` executes in exactly this order:

1. Authenticate the bearer capability.
2. Construct the token-free `ActorAuthorizationContextV1`.
3. Require an active principal and the fixed `wallet_create` scope through `require_actor_principal(context)`.
4. Enter the authenticated principal's per-actor serializer.
5. Resolve the idempotency record; an exact replay returns its original result, while conflicting canonical input fails.
6. Allocate the next ordinal from committed wallets only.
7. Enforce the maximum of four committed actor wallets.
8. Derive the wallet handle, Core wallet name, wallet root, and Core passphrase from the authenticated capability secret and that exact ordinal.
9. Create and persist only that exact wallet.
10. Clear the capability-secret buffer in the request handler's `finally` path.

The caller cannot supply or influence the authoritative actor identity, target ordinal, wallet handle, Core wallet name, Core passphrase, wallet root, or capability scope. Two concurrent wallet-create requests for one actor serialize: they cannot allocate the same ordinal, an exact idempotent replay cannot create a second wallet, and two distinct successful requests receive distinct consecutive committed ordinals. Maximum-four failure, interruption, and rollback never silently choose another ordinal. Cross-actor contexts cannot replay, create, enumerate, or operate on the other actor's wallets.

### 10.2 Balance view

The balance and UTXO routes consume one shared, canonically validated `ActorWalletUtxoSnapshotV1`; the balance route never derives an independent total from Core balance buckets.

The snapshot is built under the per-wallet serializer. Before attempting a read, refuse it while a reservation is `PREPARING` or `RELEASING`; those states must first reconcile to a stable state. Then run at most three attempts, each with exactly this boundary:

1. Read `mempool_sequence_before` through `get_mempool_sequence()`.
2. Call `syncwithvalidationinterfacequeue()`.
3. Read `mempool_sequence_after_sync` through `get_mempool_sequence()`.
4. If those two sequence values differ, discard the attempt and restart from step 1.
5. Record `repository_terminal_before`.
6. Call wallet-scoped `getbalances` only to capture and validate the first `lastprocessedblock` height/hash pair and verify `mine.immature == 0`.
7. Build the complete candidate unlocked-plus-locked snapshot:
   - Call wallet-scoped `listunspent(0, 9999999, [], true)` so zero-confirmation and Core-unsafe outputs are requested. In Core 30, `listunspent` skips manually locked outputs, so this result alone is not the wallet snapshot.
   - Call wallet-scoped `listlockunspent`; its exact set must equal the outpoints in stable `ACTIVE` reservations for this wallet.
   - Reconstruct each locked outpoint from its private reservation record and exact wallet/node facts: `gettxout(txid, vout, true)` must still show it unspent, `gettransaction(txid, false, false)` supplies confirmations and the unconfirmed `trusted` fact, and `getaddressinfo(address)` must confirm ownership, script, and solvability. Raw hex, descriptors, labels, comments, and times are discarded.
   - Define the current Core `safe` fact as `true` for a confirmed output and as the required `gettransaction.trusted` boolean for a zero-confirmation output. Tests must prove this equals `listunspent.safe` immediately before locking and again after release. `solvable` must agree with `getaddressinfo`.
   - Union unlocked and locked rows by exact `(txid, vout)`, reject a duplicate or missing row, validate every amount through the existing exact decimal-to-integer-satoshi conversion, and sort only by lowercase txid then integer vout.
8. Record `repository_terminal_after`.
9. Call wallet-scoped `getbalances` again to capture and validate the second `lastprocessedblock` height/hash pair.
10. Read `mempool_sequence_after` through `get_mempool_sequence()`.
11. Accept only if `repository_terminal_before == repository_terminal_after`, both `lastprocessedblock` height/hash pairs are identical, and `mempool_sequence_before == mempool_sequence_after_sync == mempool_sequence_after`.
12. Otherwise discard every partial row, aggregate, and boundary value from the attempt and retry from step 1.

Every restart, including the early restart at step 4, consumes one of the three complete attempts. After the third unstable attempt, return only `wallet_snapshot_unstable`.

An accepted result represents one validated point in time bounded by the stable repository terminal, chain boundary, validation-queue drain, and mempool sequence. A mempool change after the final sequence read may occur after that accepted point; this contract is not a lock-free live stream. Mempool transaction IDs are discarded inside the Core transport and never enter an actor response, recommendation, persistent record, audit, evidence payload, or generic RPC surface.

Every snapshot row is currently unspent, has confirmations `>= 0`, and appears exactly once. A spent or conflicted output is not a snapshot row. An immature or actor-owned coinbase output is a hard invariant failure.

For snapshot set `U` and the subset `R` whose outpoints have stable `ACTIVE` reservations, `ActorBalanceViewV1` is defined exactly as:

```text
confirmed_sats =
    sum(value_sats for UTXOs in U where confirmations >= 1)

unconfirmed_sats =
    sum(value_sats for UTXOs in U where confirmations == 0)

reserved_sats =
    sum(value_sats for UTXOs in R)

available_sats =
    sum(value_sats for UTXOs in U where the UTXO is not in R)

total_sats =
    confirmed_sats + unconfirmed_sats

total_sats =
    reserved_sats + available_sats

immature_sats = 0
```

The public fields are exactly `wallet_handle`, `confirmed_sats`, `unconfirmed_sats`, `reserved_sats`, `available_sats`, `total_sats`, `immature_sats`, `last_processed_block_height`, `last_processed_block_hash`, and `validity_status`. All amounts are integer sats; floats and binary floating-point conversion are prohibited.

A reservation partitions owned unspent value but never changes `total_sats`. A released outpoint returns to `available_sats` if it remains unspent; a spent outpoint disappears from all sums. Confirmed, trusted-unconfirmed, and unsafe-unconfirmed non-reserved outputs are all included in `available_sats`, because project policy permits explicit spending of unconfirmed outputs. Core `safe` remains a factual UTXO field and never filters the snapshot, changes a balance, ranks an input, or recommends one.

Core `getbalances.mine.trusted` and `mine.untrusted_pending` are not renamed, projected, or assumed to equal `confirmed_sats` and `unconfirmed_sats`. They have different trust semantics. In Phase 4 `getbalances` supplies only the stable last-processed-block boundary and the required zero immature balance unless an implementation test first proves another exact field mapping and the plan is reviewed again.

The balance view contains no recommendation, purchasing advice, privacy label, descriptor, wallet name, passphrase, actor identifier, experimental-origin classification, or evaluator classification.

### 10.3 UTXO view

`ActorUtxoViewV1` contains factual fields:

- wallet handle;
- txid and vout;
- integer value;
- confirmations;
- address;
- script type fixed to `p2wpkh`;
- Core `safe` and solvable facts;
- reservation state and opaque reservation handle when owned by this capability;
- address receive/spend counts available to the owner;
- block height/hash when confirmed.

The list is sorted only by lowercase `txid`, then integer `vout`. It does not sort by amount, age, confirmation, address use, fee effect, privacy, or convenience. It never names a preferred input or alternative.

Core `desc`, `parent_descs`, labels, internal wallet names, raw transaction hex, comments, wall-clock receive times, evaluator labels, and experimental-origin classifications are stripped before schema validation. The response contains no `bootstrap`, `behavioral`, `origin`, or classification field.

### 10.4 History view

`ActorHistoryViewV1` is a bounded snapshot derived from fixed `listtransactions` calls and validated against public chain data. Entries use deterministic block height, block index, txid, vout, direction, integer sats, confirmations, and address. Core wall time, `timereceived`, free-form comments, labels, descriptors, inferred economic purpose, evaluator labels, and experimental-origin classifications are excluded.

Ordering is:

```text
confirmed before unconfirmed
-> block height
-> block index
-> txid
-> vout
-> direction
```

At initial Phase 4 adoption the history contains only the existing receipt, but the actor response does not label its experimental origin. If the bounded Core result is incomplete, the route fails with `history_limit_exceeded` rather than silently truncating. A later transaction/persistence phase may replace this read strategy under its own reviewed plan.

### 10.5 Address view

Address views expose the owned address, opaque address handle, wallet handle, receive/change branch when one was explicitly requested, deterministic index, creation operation, receive count, spend count, and first/last known block height. The four adopted addresses have no actor-facing branch or experimental-origin field. No address view exposes a bootstrap flag, behavioral flag, origin/classification field, WIF, public key, descriptor, descriptor fingerprint, key path, actor identifier, evaluator label, or privacy advice.

The `receive`/`change` branch records the actor's explicit requested purpose; it is not evaluator truth about a later transaction output.

## 11. Reservation contract

Phase 4 implements reservations because ownership and concurrency belong to the actor-wallet boundary. It does not create a transaction attempt.

`CreateUtxoReservationRequestV1` contains:

- one idempotency key;
- one to sixty-four exact `(txid, vout)` pairs in caller order; and
- no amount, fee, replacement, change, or suggested-input field.

The gateway:

1. resolves the actor and wallet solely from the bearer capability and owned handle;
2. verifies every requested outpoint is currently unspent and owned by that wallet;
3. inserts a `PREPARING` reservation under a unique outpoint constraint;
4. calls wallet-scoped `lockunspent(false, exact_outpoints, true)`;
5. verifies `listlockunspent`;
6. marks the reservation `ACTIVE`; and
7. returns the same exact outpoints without adding, removing, reordering, or recommending any.

Release marks the row `RELEASING`, calls `lockunspent(true, exact_outpoints)`, verifies the Core lock set, and marks `RELEASED`.

There is no wall-clock expiry or automatic release in Phase 4. Phase 7 owns transaction-attempt failure/expiry semantics. A reservation changes neither economic supply nor the UTXO set.

Competing requests are serialized per wallet. Exactly one may acquire an outpoint. The loser receives `input_reserved` with no alternative suggestion. Canonical runs later supply a deterministic operation order; Phase 4 records the observed order but does not pretend adversarial concurrent arrival is reproducible.

## 12. Private gateway repository

Phase 4 adds one gateway-local SQLite database inside the existing `bitcoin_gateway_state` volume. It is operational authorization/wallet state, not the Phase 5 world-event database.

The exact container paths are:

| Artifact | Exact container path | Storage and mount boundary |
| --- | --- | --- |
| Existing gateway state root | `/var/lib/bitcoin-gateway` | Existing `bitcoin_gateway_state` named volume; mounted read/write into the ordinary gateway and adoption command |
| Phase 4 private state directory | `/var/lib/bitcoin-gateway/phase-04` | Same named volume; mode `0700` |
| SQLite main database | `/var/lib/bitcoin-gateway/phase-04/actor-wallets-v1.sqlite3` | Same named volume; mode `0600`; ordinary gateway and adoption command |
| SQLite WAL sibling | `/var/lib/bitcoin-gateway/phase-04/actor-wallets-v1.sqlite3-wal` | Same named volume; SQLite-managed mode `0600`; ordinary gateway and adoption command |
| SQLite shared-memory sibling | `/var/lib/bitcoin-gateway/phase-04/actor-wallets-v1.sqlite3-shm` | Same named volume; SQLite-managed mode `0600`; ordinary gateway and adoption command |
| Adoption manifest | `/var/lib/bitcoin-gateway/phase-04/actor-wallet-adoption-manifest-v1.json` | Same named volume; mode `0600`; ordinary gateway and adoption command |
| Adoption-manifest atomic temporary | `/var/lib/bitcoin-gateway/phase-04/.actor-wallet-adoption-manifest-v1.json.phase04-new` | Same named volume; fixed mode-`0600` `O_CREAT|O_EXCL` temporary used only by adoption/recovery |
| Capability bundle | `/run/phase-04-private/actor-capability-bundle-v1.json` | Adoption-only read/write bind mount of the validated ignored host-private directory; never mounted into the ordinary gateway |
| Capability-bundle atomic temporary | `/run/phase-04-private/.actor-capability-bundle-v1.json.phase04-new` | Same adoption-only bind mount; fixed mode-`0600` `O_CREAT|O_EXCL` temporary |
| Wallet policy | `/opt/bitcoin-village/scenarios/wallets/actor_wallet_isolation_v1.yaml` | Mode `0444` file embedded in the reviewed gateway image; visible read-only to ordinary gateway and adoption command |

The capability-bundle host path is exactly:

```text
<repository-root>/.tools/phase-04/private/<project_name>/actor-capability-bundle-v1.json
```

`project_name` must be exactly `bvs-p4-dev` or match `bvs-p4-test-[a-z0-9](?:[a-z0-9-]{0,30}[a-z0-9])?`; it is never interpreted as a path. Its parent is a repository-contained, ignored, invoking-user-owned, mode-`0700`, non-symlink directory. The adoption gate bind-mounts that exact directory at `/run/phase-04-private`; it does not accept an arbitrary source or destination.

The adoption command alone receives the existing gateway-state volume, Core credential file, embedded policy, provisioning-root pipe, and capability-output bind mount. The ordinary gateway receives the gateway-state volume, Core credential file, and embedded policy, but not the provisioning root or capability bundle. Bitcoin Core receives none of the Phase 4 state, policy, capability, or export paths. No capability path is mounted into an LLM, model adapter, prompt builder, government, evaluator, administrator, or other later model-facing service; future engine-private ingestion requires its own reviewed phase and may not expose the file to the model.

Atomic publication uses the fixed sibling temporary shown above, validates a regular one-link mode-`0600` file, writes complete canonical bytes, calls `fsync` on the file, replaces only the exact final name, and calls `fsync` on the parent directory. A stale temporary or pre-existing non-identical final file fails closed and is preserved; no alternate suffix, arbitrary temporary directory, silent overwrite, or collision-driven path is selected.

The database:

- is mode `0600` under a mode-`0700` directory;
- is opened with process umask `0077`, so SQLite-created WAL/SHM siblings cannot be group/world accessible;
- uses foreign keys, `WAL`, `synchronous=FULL`, strict schema versioning, and explicit transactions;
- is unavailable to Core, actor HTTP clients, government, evaluator, administrator, and public exports;
- stores no raw capability, passphrase, WIF, private descriptor, actor root, provisioning root, or OpenRouter credential; and
- never substitutes for Phase 5 events, observations, outbox, JSONL, or replay state.

Required tables and constraints:

| Table | Purpose and required constraints |
| --- | --- |
| `actor_wallet_meta` | singleton schema version, Phase 3 manifest hash, Phase 4 policy/config/source/image identities, adoption state, explicit `next_repository_sequence`, terminal fingerprint |
| `actor_principals` | canonical private actor identifier, unique capability fingerprint, fixed actor ordinal, adoption status |
| `actor_wallets` | actor foreign key, ordinal `0..3`, unique opaque handle, unique internal Core name, status, descriptor-set fingerprint |
| `actor_addresses` | wallet foreign key, private source/branch/index coordinates, unique address/handle/script, private bootstrap flag, counts, creation operation; the source/flag is never actor-facing |
| `actor_bootstrap_outpoints` | actor/wallet/address foreign keys, exact Phase 3 txid/vout/value/script/logical slot, uniqueness across all actors |
| `utxo_reservations` | wallet, deterministic handle/operation ID, idempotency key/input hash, state, ordered outpoints, repository sequence |
| `reserved_outpoints` | unique txid/vout, reservation foreign key, caller position, exact value/address/script and Core safe/solvable facts captured before locking for later locked-row validation |
| `actor_wallet_operations` | deterministic operation ID, idempotency key, operation kind, canonical request/result hashes, state, explicit repository sequence |
| `actor_wallet_audit` | explicit audit sequence and deterministic event ID, previous digest, append-only hash-chained safe metadata, no raw secrets |

No general migration framework is added. A schema mismatch fails closed. Phase 5 remains responsible for the separate simulation persistence and migration system.

## 13. Adoption state machine and recovery

`ActorWalletAdoptionStateV1` has:

```text
NOT_ADOPTED
ADOPTING
ADOPTED
FAILED_CLOSED
```

### 13.1 Ordered adoption

1. Stop the ordinary gateway service through the Phase 4 gate while keeping Core healthy.
2. Verify the exact Phase 3 sealed checkpoint and empty mempool.
3. Start the bounded Phase 4 adoption command with the same Core credential grant and gateway state volume, no host port, and no `gateway_api` listener.
4. Read exactly 32 provisioning-root bytes from a protected anonymous pipe after a fresh local-operator unlock.
5. Derive all fifteen actor roots and capability secrets in canonical actor order.
6. Create or verify the private repository and capability fingerprints.
7. For each actor in canonical order:
   1. derive wallet ordinal `0`, its handle, name, and passphrase;
   2. create or verify one encrypted blank descriptor wallet;
   3. reconstruct exactly four Phase 3 private descriptors;
   4. compare all public fingerprints, addresses, scripts, values, and outpoints with the Phase 3 manifest;
   5. unlock for at most five seconds;
   6. call `importdescriptors` once with the four descriptors, `timestamp=0`, `active=false`, and `internal=false`;
   7. lock in a `finally` path;
   8. call the bounded wallet `rescanblockchain(0, 102)`;
   9. verify exactly four matching unspent outputs and no extra owned bootstrap output; and
   10. commit that actor's repository state.
8. Verify cross-actor and administrative ownership denial for all sixty addresses.
9. Verify chain tip, mempool, transaction, UTXO, supply, and Phase 3 manifest bytes are unchanged.
10. Write the private Phase 4 adoption manifest and capability bundle atomically.
11. Mark adoption `ADOPTED`, clear all root/key/passphrase/token buffers, exit, and restart the ordinary gateway.

The adoption command emits only a sanitized result containing schema/policy identifiers, Phase 3 manifest hash, aggregate actor/wallet/outpoint counts, final height, and chain-unchanged status. It emits no actor mapping, capability token, address, descriptor, or wallet name.

### 13.2 Interrupted adoption

Re-running adoption requires the same provisioning root and reconciles only an exact prefix:

- existing actor wallets must have the expected opaque Core name, encrypted descriptor mode, exact public descriptor set, locked state, and no unexpected history;
- completed actors must match exactly four Phase 3 outpoints;
- a partially created wallet may continue only when its expected descriptor subset and repository operation state agree;
- an imported descriptor not in the expected actor set fails closed;
- an unexpected actor wallet, unknown wallet, changed capability fingerprint, changed manifest, changed chain, or changed outpoint fails closed; and
- no approximate reconstruction, token rotation, root regeneration, wallet deletion, or chain rewrite is allowed.

### 13.3 Runtime reconciliation

On gateway start:

- adoption must be `ADOPTED` before actor routes become ready;
- all registered wallets must exist and be loaded;
- all wallets must be encrypted descriptor wallets and locked;
- Core wallet names must equal the two Phase 3 administrative wallets plus the registered actor wallets;
- repository and Core descriptor/address sets must agree;
- active and transitional reservations must reconcile with `listlockunspent`;
- an unregistered Core lock or actor wallet fails closed and is not silently removed; and
- the aggregate bootstrap checkpoint route remains available independently of actor authorization.

## 14. Closed Core 30.3 RPC additions

The existing typed Core transport remains the only application-level Core RPC client. Phase 4 may add exact typed wrappers for:

- `rescanblockchain(0, 102)`;
- `listtransactions("*", 1024, 0, false)`;
- `listunspent(0, 9999999, [], true)`;
- `gettransaction(exact_owned_txid, false, false)`;
- `gettxout(exact_owned_txid, exact_vout, true)`;
- `lockunspent(false, exact_outpoints, true)`;
- `lockunspent(true, exact_outpoints)`;
- `listlockunspent`; and
- the already allowed wallet/read/descriptor calls with actor-safe internal endpoints.

For snapshot stability, Phase 4 adds exactly two further closed typed node operations:

- `syncwithvalidationinterfacequeue()` calls Core's exact no-argument hidden RPC and accepts only its null result.
- `get_mempool_sequence()` calls exactly `getrawmempool(false, true)`, requires an object containing a valid transaction-ID array and an unsigned 64-bit `mempool_sequence`, discards the transaction-ID array inside the transport, and returns only the validated sequence value.

Neither operation is exposed through an actor route, response, schema, recommendation, repository row, audit/event payload, or generic caller-selected RPC mechanism. No mempool transaction ID crosses the transport boundary.

The transport exposes no generic `getrawmempool`, arbitrary hidden/control RPC, or caller-selected node method.

Official Core 30 contracts are fixed by:

- <https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/createwallet/>
- <https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/importdescriptors/>
- <https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/rescanblockchain/>
- <https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/getbalances/>
- <https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/listunspent/>
- <https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/listtransactions/>
- <https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/gettransaction/>
- <https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/getaddressinfo/>
- <https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/lockunspent/>
- <https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/listlockunspent/>
- <https://bitcoincore.org/en/doc/30.0.0/rpc/blockchain/gettxout/>
- <https://bitcoincore.org/en/doc/30.0.0/rpc/blockchain/getrawmempool/>
- <https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/blockchain.cpp>
- <https://github.com/bitcoin/bitcoin/blob/v30.3/src/rpc/mempool.cpp>

Actor wallet endpoints are constructed only from a validated private repository row. Extending the endpoint type must not create a public or caller-selected wallet constructor.

Although Phase 3 contains bootstrap-only PSBT/sign/finalize/broadcast wrappers, no Phase 4 actor service or route may call them. `send`, `sendall`, `sendmany`, `sendtoaddress`, `fundrawtransaction`, `walletcreatefundedpsbt`, `getnewaddress`, `getrawchangeaddress`, `backupwallet`, private `listdescriptors`, arbitrary `rescanblockchain`, and generic RPC remain prohibited.

## 15. Schemas and deterministic identifiers

### 15.1 Canonical byte encoding

Every Phase 4 identifier uses the following one and only one encoding:

```text
NUL           = the single byte 0x00
U16BE(n)      = unsigned n encoded in exactly 2 bytes, big-endian
U32BE(n)      = unsigned n encoded in exactly 4 bytes, big-endian
U64BE(n)      = unsigned n encoded in exactly 8 bytes, big-endian
ASCII(text)   = strict ASCII bytes; non-ASCII text is rejected
LOWERHEX(raw) = lowercase hexadecimal, two characters per byte
H256(k, m)    = HMAC-SHA256 with exact byte key k and message m
S256(m)       = SHA-256 of exact bytes m
```

All scenario IDs, policy IDs, operation kinds, branches, handles, actor identifiers, and idempotency keys used by these formulas are validated ASCII. No Unicode normalization is performed because non-ASCII input is invalid.

Canonical JSON is:

```text
json.dumps(
    strict_validated_value,
    ensure_ascii=True,
    allow_nan=False,
    separators=(",", ":"),
    sort_keys=True,
).encode("ascii")
```

Objects have string keys; integers exclude booleans; floats, `Decimal`, bytes, timestamps, unordered sets/maps, unknown fields, and non-finite values are forbidden. Arrays preserve their specified semantic order. The resulting ASCII is also valid UTF-8, but no other UTF-8 text enters an identifier.

An outpoint is canonicalized from a lowercase 64-hex displayed txid and a `0..2^32-1` vout as:

```text
OUTPOINT(txid, vout) = bytes.fromhex(txid) || U32BE(vout)
```

The displayed txid bytes are not reversed. An ordered outpoint vector is `U16BE(count)` followed by each `OUTPOINT` in caller order; count is `1..64`.

### 15.2 Capability, wallet, address, operation, and reservation identities

The capability secret and fingerprint are exactly those in Section 7.1. Wallet roots, passphrases, and private-key candidates are exactly those in Section 8, using these byte rules.

For wallet ordinal `w` in `0..3`, the internal Core wallet name is:

```text
core_wallet_digest = H256(
    actor_capability_secret,
    ASCII("bvs-phase04-core-wallet-name-v1") || NUL || U32BE(w)
)

core_wallet_name = "p4w_" + LOWERHEX(core_wallet_digest)[0:32]
```

It is a private internal opaque identifier with a 128-bit truncation and is never actor-facing.

The actor-visible wallet handle retains the accepted formula:

```text
wallet_handle_digest = H256(
    actor_capability_secret,
    ASCII("bvs-phase04-wallet-handle-v1") || NUL || U32BE(w)
)

wallet_handle = "aw_" + LOWERHEX(wallet_handle_digest)[0:24]
```

It is an actor-visible opaque identifier with a 96-bit truncation.

For exact branch `receive` or `change` and address index `i` in `0..2^32-1`, the actor-visible address handle is:

```text
address_handle_digest = H256(
    actor_wallet_root,
    ASCII("bvs-phase04-address-handle-v1")
    || NUL || ASCII(branch)
    || NUL || U32BE(i)
)

address_handle = "aa_" + LOWERHEX(address_handle_digest)[0:24]
```

It is an actor-visible opaque identifier with a 96-bit truncation. Each of the four adopted bootstrap addresses instead uses branch ASCII `bootstrap` and its fixed Phase 3 split index `0..3` in this formula; that private coordinate is never returned as an origin or branch classification in the actor view.

The only actor mutation kinds are ASCII `create_wallet`, `create_address`, `create_reservation`, and `release_reservation`. For each, define `operation_wallet_ordinal` as the newly allocated target ordinal for `create_wallet` and the already owned route-wallet ordinal otherwise. The canonical operation input is:

- `create_wallet`: `{"idempotency_key": key, "target_wallet_ordinal": w}`;
- `create_address`: `{"branch": branch, "idempotency_key": key}`;
- `create_reservation`: `{"idempotency_key": key, "outpoints": [{"txid": txid, "vout": vout}, ...]}` preserving caller order; or
- `release_reservation`: `{"idempotency_key": key, "reservation_handle": handle}`.

Then:

```text
request_digest = S256(canonical_json(operation_input))

operation_digest = H256(
    actor_capability_secret,
    ASCII("bvs-phase04-actor-wallet-operation-v1")
    || NUL || ASCII(operation_kind)
    || NUL || U32BE(operation_wallet_ordinal)
    || NUL || ASCII(idempotency_key)
    || NUL || request_digest
)

operation_id = "ao_" + LOWERHEX(operation_digest)
```

`operation_id` is actor-visible, untruncated, and reproducible independently of SQLite allocation. The same actor/key/input resolves to the same operation; a reused key with another canonical input fails before mutation.

A new reservation is bound to its already derived `create_reservation` operation:

```text
reservation_input_sha256 =
    "sha256:" + LOWERHEX(S256(ordered_outpoint_vector))

reservation_digest = H256(
    actor_wallet_root,
    ASCII("bvs-phase04-reservation-handle-v1")
    || NUL || operation_digest
)

reservation_handle = "ar_" + LOWERHEX(reservation_digest)[0:32]
```

The input digest is untruncated private repository metadata. The handle is actor-visible with a 128-bit truncation. Release never creates a new reservation handle.

### 15.3 Repository sequence, audit, and stable fingerprints

No stable identifier is derived from SQLite `rowid`, autoincrement state, page order, WAL layout, PID, thread ID, wall clock, random UUID, failed transaction, or concurrent retry count.

`next_repository_sequence` is an explicit unsigned 64-bit field in `actor_wallet_meta`, initialized to `1`. Every newly committed operation/audit mutation runs under the process serializer and SQLite `BEGIN IMMEDIATE`, takes exactly the current value, uses that one value as both `repository_sequence` and `audit_sequence`, writes all state and the audit event, increments it by one, recomputes the terminal fingerprint, and commits atomically. There is no second audit counter. Rollback does not advance it. An exact idempotent replay returns the stored result and allocates no sequence or audit event. The same explicitly ordered request/reconciliation sequence therefore produces the same persisted sequences; genuinely concurrent arrival order remains an observed, recorded input rather than a fabricated deterministic fact.

For audit sequence `s`, the first event uses thirty-two zero bytes as `previous_audit_digest`; later events use the raw 32-byte digest of the preceding event. `safe_audit_payload` is canonical JSON with exactly `actor_capability_fingerprint` or `null`, `event_kind`, `operation_id` or `null`, `request_sha256`, `result_code`, `result_sha256`, and `wallet_handle` or `null`. Digests are full `sha256:<64 lowercase hex>` values over already redacted canonical request/result allowlists. The audit identity is:

```text
audit_digest = S256(
    ASCII("bvs-phase04-actor-wallet-audit-event-v1")
    || NUL || U64BE(s)
    || NUL || previous_audit_digest
    || NUL || canonical_json(safe_audit_payload)
)

audit_event_id = "ae_" + LOWERHEX(audit_digest)
```

It is untruncated private audit metadata and never contains a raw capability, actor name, secret, address, descriptor, or Core wallet name.

`descriptor_set_fingerprint` hashes only normalized public descriptors returned by `getdescriptorinfo`, including their checksums and never private keys. Records are canonical JSON objects with exact keys `kind`, `branch`, `index`, and `public_descriptor`. Ordering is the four private `bootstrap` records by split index `0..3`, followed by generated `receive` records by index, then generated `change` records by index. Additional wallets omit the bootstrap records.

```text
descriptor_set_digest = S256(
    ASCII("bvs-phase04-public-descriptor-set-v1")
    || NUL || canonical_json(ordered_descriptor_records)
)

descriptor_set_fingerprint =
    "ds_sha256:" + LOWERHEX(descriptor_set_digest)
```

It is an untruncated private repository identity. Neither the fingerprint nor its bootstrap coordinate is actor-facing.

`repository_terminal_fingerprint` is independent of SQLite physical bytes. Its canonical snapshot contains exact persisted schema values, no secrets or wall times, and no terminal fingerprint field. The top-level object contains exactly these members:

```text
actor_wallet_meta
actor_principals
actor_wallets
actor_addresses
actor_bootstrap_outpoints
utxo_reservations
reserved_outpoints
actor_wallet_operations
actor_wallet_audit
```

Canonical JSON `sort_keys=True` determines the byte order of those object keys; the list above fixes membership, not an alternative insertion order. Row-array order is fixed below.

The exact canonical fields are:

| Snapshot member | Exact fields in each object | Row order |
| --- | --- | --- |
| `actor_wallet_meta` | `schema_version`, `scenario_id`, `phase3_manifest_hash`, `approved_plan_sha256`, `implementation_base_commit`, `source_tree_oid`, `source_inventory_sha256`, `config_sha256`, `gateway_image_digest`, `python_version`, `core_version`, every Phase 4 policy ID from Section 16, `adoption_state`, `next_repository_sequence` | singleton |
| `actor_principals` | `actor_ordinal`, private `actor_identifier`, `capability_fingerprint`, `adoption_status` | `actor_ordinal` |
| `actor_wallets` | `actor_ordinal`, `wallet_ordinal`, `wallet_handle`, `core_wallet_name`, `status`, `descriptor_set_fingerprint` | `actor_ordinal`, `wallet_ordinal` |
| `actor_addresses` | `actor_ordinal`, `wallet_ordinal`, private `source`, private `branch`, `address_index`, `address_handle`, `address`, `script_pubkey_hex`, `receive_count`, `spend_count`, nullable `first_block_height`, nullable `last_block_height`, nullable `creation_operation_id` | `actor_ordinal`, `wallet_ordinal`, source rank `bootstrap=0/generated=1`, branch rank `bootstrap=0/receive=1/change=2`, `address_index` |
| `actor_bootstrap_outpoints` | `actor_ordinal`, fixed `wallet_ordinal`, `address_handle`, `txid`, `vout`, `value_sats`, `script_pubkey_hex`, `logical_slot` | `actor_ordinal`, `logical_slot` |
| `utxo_reservations` | `reservation_handle`, `actor_ordinal`, `wallet_ordinal`, `operation_id`, `idempotency_key`, `input_sha256`, `state`, `repository_sequence` | `repository_sequence` |
| `reserved_outpoints` | `reservation_handle`, `caller_position`, `txid`, `vout`, `value_sats`, `address`, `script_pubkey_hex`, `safe`, `solvable` | `reservation_handle`, `caller_position` |
| `actor_wallet_operations` | `operation_id`, `actor_ordinal`, `wallet_ordinal`, `operation_kind`, `idempotency_key`, `request_sha256`, `result_sha256`, `state`, `repository_sequence` | `repository_sequence` |
| `actor_wallet_audit` | `audit_sequence`, `audit_event_id`, `previous_audit_digest`, and the exact `safe_audit_payload` object defined above | `audit_sequence` |

The top-level value is one canonical JSON object whose keys are the table names above; `actor_wallet_meta` maps to its singleton object and every other key maps to its ordered array. Nullable values encode as JSON `null`; booleans remain booleans; hashes use their specified lowercase prefixed string forms. No other field is permitted. SQLite row IDs, file paths, page metadata, WAL/SHM bytes, transient connection state, and the terminal fingerprint itself are excluded.

```text
repository_terminal_digest = S256(
    ASCII("bvs-phase04-wallet-repository-terminal-v1")
    || NUL || canonical_json(repository_snapshot)
)

repository_terminal_fingerprint =
    "rt_sha256:" + LOWERHEX(repository_terminal_digest)
```

It is an untruncated private repository identity.

The private adoption manifest content uses the same canonical JSON function and contains exactly `schema_version`, `scenario_id`, `phase3_manifest_hash`, `approved_plan_sha256`, `implementation_base_commit`, `source_tree_oid`, `source_inventory_sha256`, `config_sha256`, `gateway_image_digest`, `python_version`, `core_version`, every Phase 4 policy ID from Section 16, `repository_terminal_fingerprint`, `actor_count`, `wallet_count`, `bootstrap_outpoint_count`, `actor_sats`, `final_height`, `best_block_hash`, `mempool_size`, and `chain_unchanged`. Its envelope hash is exactly `"sha256:" + LOWERHEX(S256(canonical_manifest_content))`; the envelope has exactly `schema_version="actor-wallet-adoption-manifest-envelope-v1"`, `manifest`, and `manifest_hash`, and the final file contains canonical envelope JSON plus one LF byte. The LF is not part of the content hash. The manifest is private gateway/research validation state; sanitized evidence may record its hash and aggregate fields but never its repository snapshot or actor mapping.

Every full or truncated identifier has a database uniqueness constraint and is recomputed before use. Any collision between distinct canonical coordinates, any same identifier with different content, or any stored/recomputed mismatch raises `identifier_collision` and fails closed. The gateway never increments an ordinal/index, changes a domain label, lengthens a prefix ad hoc, or silently chooses another identifier to escape a collision. The secp256k1 private-scalar rejection counter in Section 8.4 is the sole planned counter-based retry and is not an identifier-collision mechanism.

### 15.4 Strict public and private schemas

All public request/response models use frozen strict Pydantic configuration with `extra="forbid"`, bounded arrays/strings/integers, no floats, and hidden inputs in validation errors:

- `ActorWalletViewV1`
- `ActorWalletListViewV1`
- `ActorAddressViewV1`
- `ActorAddressListViewV1`
- `ActorBalanceViewV1`
- `ActorUtxoViewV1`
- `ActorUtxoListViewV1`
- `ActorHistoryEntryV1`
- `ActorHistoryViewV1`
- `OutpointRefV1`
- `UtxoReservationV1`
- `UtxoReservationListV1`
- `CreateActorWalletRequestV1`
- `CreateActorAddressRequestV1`
- `CreateUtxoReservationRequestV1`
- `ReleaseUtxoReservationRequestV1`
- closed actor success/error response envelopes

Private configuration, persistence, adoption, and internal snapshot data use separate strict models that are never accepted as actor requests or returned as actor responses:

- `ActorWalletConfigV1`
- `ActorWalletAdoptionStateV1`
- `ActorCapabilityRecordV1`
- `ActorCapabilityBundleV1`
- `ActorWalletRecordV1`
- `ActorAddressRecordV1`
- `ActorWalletUtxoSnapshotV1`
- `UtxoReservationStateV1`
- `ActorWalletOperationV1`
- `ActorWalletAuditEventV1`
- `ActorWalletAdoptionManifestV1`

`ActorCapabilityBundleV1` is the sole intentional secret-bearing serializable model. Its token fields use `repr=False`, its class-level `repr`/`str` is constant-redacted, and only the fixed adoption-only canonical file writer may dump it; response, log, audit, exception, evidence, and general-purpose JSON encoders must reject it.

`ActorAuthorizationContextV1` is not a Pydantic schema, dataclass, mapping, sequence, or public data model. It is a purpose-built internal class with fixed `__slots__`, created only by the bearer authenticator after constant-time fingerprint validation. It contains no raw token or capability-secret buffer, exposes a constant redacted `repr`/`str`, and provides no `model_dump`, `dict`, JSON encoder, schema generator, iterator, response conversion, or generic serialization hook. It cannot be constructed from a request, registered as a route model, or stored in SQLite, logs, audit payloads, evidence, exceptions, traces, or model-facing data. Only internal authorization/owner-proof code may consume it, and the request handler releases it after the request. The separate `ActorCapabilitySecretBuffer` follows the same serialization prohibitions and is cleared on every path.

`require_actor_principal(context)` and `require_owned_wallet(context, wallet_handle)` are internal functions, never route schemas or serializable call descriptions. The former is the authorization gate for actor-level wallet creation before any target wallet record exists; the latter is the owner-proof gate for every operation on an existing wallet. Neither accepts caller identity, ordinal, Core name, passphrase, root, or scope, and only the closed post-authorization derivation code may temporarily consume the separate capability-secret buffer.

## 16. Configuration

Add `scenarios/wallets/actor_wallet_isolation_v1.yaml` with exactly:

```yaml
schema_version: actor-wallet-config-v1
scenario_id: closed_supply_150m_v1
actor_wallet_policy_id: actor_wallet_isolation_v1
capability_policy_id: deterministic_actor_bearer_v1
wallet_domain_policy_id: capability_derived_actor_wallets_v1
address_policy_id: deterministic_single_key_p2wpkh_v1
identifier_policy_id: frozen_phase04_identifiers_v1
private_path_policy_id: fixed_phase04_private_paths_v1
reservation_policy_id: explicit_persistent_core_lock_v1
wallet_snapshot_policy_id: unlocked_locked_union_v1
balance_policy_id: integer_utxo_partition_v1
utxo_ordering_policy_id: txid_vout_lexicographic_v1
history_ordering_policy_id: chain_position_txid_vout_v1
initial_wallets_per_actor: 1
maximum_wallets_per_actor: 4
bootstrap_wallet_ordinal: 0
bootstrap_rescan_start_height: 0
bootstrap_rescan_stop_height: 102
maximum_history_entries: 1024
maximum_outpoints_per_reservation: 64
reservation_auto_expiry: false
include_unconfirmed_utxos: true
include_unsafe_unconfirmed_utxos: true
wallet_snapshot_max_attempts: 3
script_type: p2wpkh
network: regtest
```

The loader reuses the Phase 1 unambiguous YAML rules and rejects aliases, duplicates, credentials, unknown fields, floats, altered policy/path/identifier/balance values, a wallet maximum other than four, another script type/network, exclusion of any zero-confirmation or unsafe-unconfirmed UTXO, a snapshot-attempt bound other than three, automatic reservation expiry, or a rescan boundary that differs from `0..102`.

The actor list, allocation, bootstrap addresses, and initial outpoints are not duplicated in this file. They come from the verified private Phase 3 manifest.

## 17. Exact expected files

### 17.1 Files expected to be added during an approved implementation

- `scenarios/wallets/actor_wallet_isolation_v1.yaml`
- `src/bitcoin_village/bitcoin_gateway/actor_adoption.py`
- `src/bitcoin_village/bitcoin_gateway/actor_api.py`
- `src/bitcoin_village/bitcoin_gateway/actor_auth.py`
- `src/bitcoin_village/bitcoin_gateway/actor_wallets.py`
- `src/bitcoin_village/bitcoin_gateway/wallet_repository.py`
- `src/bitcoin_village/bitcoin_gateway/wallet_schemas.py`
- `scripts/phase04_actor_wallet_gate.py`
- `scripts/phase04_source_tree.py`
- `tests/unit/test_actor_auth.py`
- `tests/unit/test_actor_wallet_config.py`
- `tests/unit/test_actor_wallet_repository.py`
- `tests/unit/test_actor_wallet_schemas.py`
- `tests/unit/test_actor_wallet_service.py`
- `tests/integration/test_actor_wallet_gateway.py`
- `tests/security/test_actor_wallet_isolation.py`
- `tests/e2e/test_phase04_actor_wallets.py`
- `docs/evidence/phase-04.md`, only after an approved implementation produces real evidence

### 17.2 Files expected to be modified during implementation

- `.dockerignore`, only if needed to exclude new ignored Phase 4 artifacts.
- `.gitignore`, only if an artifact is not already covered.
- `compose.yaml`, to add the bounded Phase 4 adoption profile/command and Phase 4 source/config identity without adding a host port or network.
- `docker/bitcoin-gateway/Dockerfile`, to package the Phase 4 wallet policy and identify the updated gateway image while retaining Python `3.12.13`.
- `pyproject.toml`, only to register a `phase4_docker` test marker; no dependency change.
- `src/bitcoin_village/bitcoin_gateway/__init__.py`, for reviewed exports only.
- `src/bitcoin_village/bitcoin_gateway/api.py`, to dispatch the strict actor surface while preserving the three Phase 3 routes.
- `src/bitcoin_village/bitcoin_gateway/core_rpc.py`, for typed actor endpoints and the exact Phase 4 RPC additions.
- `src/bitcoin_village/bitcoin_gateway/errors.py`, for closed actor-wallet error codes and fixed messages.
- `src/bitcoin_village/bitcoin_gateway/keys.py`, for Phase 4 domain-separated derivation without changing Phase 3 vectors.
- `src/bitcoin_village/bitcoin_gateway/service.py`, for actor adoption, capability export, repository readiness, and actor-enabled serving.
- `scripts/phase03_gateway_gate.py`, only for backwards-compatible Compose placeholders/validation required by the new optional Phase 4 profile; Phase 3 commands and evidence semantics remain unchanged.
- existing Phase 2/3 integration and security tests only where their exact topology allowlists must recognize the reviewed, normally stopped Phase 4 adoption profile.
- `README.md`, `PROGRESS.md`, and `IMPLEMENTATION_PHASES.md`, only for the Phase 4 implementation handoff.

`src/bitcoin_village/bitcoin_gateway/bootstrap.py`, `state.py`, `manifest.py`, and the Phase 3 private manifest schema should remain unchanged unless implementation proves a minimal compatibility edit is unavoidable. Any such edit requires plan review before it is made.

`requirements.in`, `requirements.lock`, and `requirements.gateway.lock` remain unchanged. Python standard-library `sqlite3`, hashing, HMAC, HTTP, and synchronization plus the already pinned Pydantic runtime are sufficient.

## 18. Exact ordered implementation tasks

1. Reconfirm the approved plan commit, approved Phase 3 status, clean tree, exact nested branch/HEAD, and untouched unrelated projects.
2. Record the clean approved-plan `HEAD` as the Phase 4 implementation base.
3. Reinspect the Phase 3 manifest, actor handoff fixture, gateway API/auth/Core transport, service entry points, Compose topology, provisioning helper, source-tree/build gates, and protected Phase 2/3 tests.
4. Add strict Phase 4 configuration and schemas.
5. Implement every Section 15 byte primitive and frozen capability, Core-wallet-name, wallet/address/reservation/operation/audit identifier, wallet-root, passphrase, descriptor-set/repository fingerprint, adoption-manifest hash, and P2WPKH-key formula with synthetic vectors that leave Phase 3 vectors unchanged.
6. Implement Section 12's exact private paths and the SQLite repository, schema initialization, explicit repository sequence, constraints, atomic operations, hash-chained audit, idempotency, and fail-closed reconciliation.
7. Implement non-serializable actor authorization contexts, bearer parsing, constant-time fingerprint lookup, closed scopes, `require_actor_principal(context)` for actor-level wallet creation, and `require_owned_wallet(context, wallet_handle)` for every existing-wallet operation.
8. Extend the Core transport with only the typed actor wallet endpoint, exact Phase 4 read/rescan/lock wrappers, and the two closed snapshot-boundary operations `syncwithvalidationinterfacequeue()` and `get_mempool_sequence()`; the latter must call only `getrawmempool(false, true)` and discard transaction IDs inside the transport.
9. Implement chain-neutral actor adoption and exact-prefix recovery using a fresh unlock of the same provisioning root.
10. Implement the private capability-bundle export only through the exact adoption-only host-private mount, without stdout disclosure.
11. Implement the shared unlocked/locked UTXO snapshot with the exact three-attempt repository-terminal, `lastprocessedblock`, validation-queue, and three-mempool-sequence acceptance boundary; then implement the exact integer balance partitions/equations and neutral wallet, UTXO, history, and address views with canonical ordering and strict origin/evaluator-field stripping.
12. Implement explicit additional-wallet creation in Section 10.1's exact authorization/serialization/idempotency/ordinal/maximum/derivation/persistence/secret-clear order, plus exact fresh-address creation; both are idempotent and actor-scoped, while existing-wallet creation/reads/reservations remain owner-proved.
13. Implement explicit reservation/release state machines and Core persistent-lock reconciliation.
14. Add actor routes to the internal gateway API with the exact principal-versus-owned-wallet authorization matrix, bounded request/response sizes, and sanitized failures.
15. Add the Phase 4 adoption profile/command to Compose without changing network count, Core exposure, credential scope, or persistent volume ownership.
16. Update the gateway image to include only the reviewed Phase 4 source/config and rebuild from the pinned Python `3.12.13` and existing verified wheels.
17. Add unit, integration, security, recovery, and E2E suites.
18. Stage exactly the approved runtime/source payload, inspect the path allowlist, run staged secret/whitespace gates, create a Phase 4 source tree and canonical source inventory, and export only that tree.
19. Build the Phase 4 gateway image twice offline with `--network=none`; prove equal manifests/configurations/layers and no working-tree, ignored, secret, cache, or `.git` input.
20. From the clean export, run the complete Phase 0–4 test suite and two same-root disposable Phase 4 E2E runs.
21. Create the runtime/source implementation commit directly from the verified staged tree and prove commit-tree equality.
22. Add sanitized `docs/evidence/phase-04.md`, update implementation status to `READY_FOR_REVIEW`, and create a separate evidence/status commit.
23. Re-run package, dependency, Docker/Compose, offline build, Gitleaks, pre-commit, diff, status, path, and documentation-consistency gates.
24. Stop at `READY_FOR_REVIEW`; do not self-approve, begin Phase 5, push, or delete persistent data.

## 19. Reproducibility requirements

- The Phase 3 manifest bytes and hash remain unchanged.
- The Phase 4 adoption manifest records the Phase 3 manifest hash, approved-plan hash, implementation-base commit, Phase 4 source-tree OID, canonical source-inventory SHA-256, config hash, gateway image digest, Python/Core identities, policy IDs, and aggregate actor/wallet/outpoint counts.
- The bootstrap manifest continues to identify the Phase 3 runtime; it is never rewritten to claim Phase 4 source ownership.
- The implementation freezes published synthetic vectors for every Section 15 encoding primitive and capability fingerprint, Core wallet name, wallet/address/reservation/operation/audit identifier, wallet root/passphrase, P2WPKH candidate/rejection result, descriptor-set fingerprint, repository terminal fingerprint, and adoption-manifest hash.
- The same Phase 3 snapshot, provisioning root, Phase 4 config, source tree, and image produce identical capability fingerprints, actor wallet names/handles, bootstrap address handles, descriptor/address sets, repository/adoption identities and bytes, and private capability-bundle bytes at the exact Section 12 paths.
- Different provisioning roots produce distinct capability, wallet, address, reservation, and operation identities plus distinct Phase 4-derived private material, while preserving fifteen actors, four initial outpoints each, the same public allocation already fixed by their own Phase 3 checkpoint, and all policy invariants.
- The same authenticated ordered idempotent operation sequence reproduces explicit repository sequences, additional wallet handles, address handles/addresses, operation IDs, reservation handles, audit IDs, descriptor-set/terminal fingerprints, repository rows, balance/UTXO snapshot partitions, reservation results, and sanitized response hashes.
- Path tests prove the database, WAL/SHM, adoption manifest, temporary files, policy, and capability bundle resolve only to the exact container/host locations and mount matrix in Section 12.
- Wall-clock timestamps are excluded from deterministic comparisons and ordinary history results.
- Actor capability tokens and capability-bundle bytes are compared only inside private tests; tracked evidence records equality and counts, not token values or secret-derived mappings.
- Phase 4 uses the exact pinned Core `30.3`, Python `3.12.13`, official Python OCI identities, wheel hashes, and reproducible offline build approach already established by Phase 3.
- No historical result, manifest, evidence file, image tag, or ignored Phase 3 build state is overwritten.

## 20. Deterministic and scientific invariants

- Exactly fifteen default actor wallets adopt exactly sixty existing actor outpoints.
- Each actor owns exactly four Phase 3 bootstrap outpoints in wallet ordinal `0`.
- Initial actor adoption creates no transaction, block, fee, mempool entry, value change, output, or external injection.
- Height remains `102`; block `103` remains absent.
- Economic supply remains exactly `150,000,000` sats with the approved Phase 3 classification.
- Phase 3 bootstrap classification and behavioral start at height `103` remain unchanged.
- One capability maps to one actor; one actor never authenticates as another.
- Actor-level wallet creation uses `require_actor_principal(context)` before a target wallet exists; every existing-wallet read or mutation uses `require_owned_wallet(context, wallet_handle)`.
- No caller supplies an authoritative actor identifier, Core wallet name, passphrase, private descriptor, or RPC method.
- No caller supplies or influences a wallet ordinal, wallet handle, wallet root, Core wallet name/passphrase, or capability scope.
- Actor wallet names are never returned.
- All actor destinations are P2WPKH `bcrt1q`.
- Each actor begins with one wallet and can create at most three additional wallets.
- Per-actor wallet-create serialization, committed-wallet ordinal allocation, and idempotency prevent duplicate ordinals, duplicate exact replays, or bypass of the four-wallet maximum.
- New wallet/address operations require explicit actor requests.
- UTXOs are ordered only by `txid:vout`; no component ranks or selects them.
- Reservations include only caller-selected owned outpoints and preserve their order.
- The gateway does not add an input, create change, modify an amount, or propose a correction.
- Wallet reads do not expose descriptors, evaluator labels, experimental `bootstrap`/`behavioral` origin classifications, another actor's state, or private manifest content.
- Balance and UTXO routes use the same validated unlocked-plus-locked snapshot; `total_sats = confirmed_sats + unconfirmed_sats = reserved_sats + available_sats`, with no duplicate outpoint and `immature_sats = 0`.
- A snapshot is accepted only when both repository-terminal reads and both chain-boundary pairs match and all three mempool-sequence reads match around a drained validation-interface queue; otherwise every partial result is discarded and the bounded retry fails closed.
- Confirmed, trusted-unconfirmed, and unsafe-unconfirmed owned UTXOs remain in the snapshot; `safe` is factual metadata and never a balance filter or recommendation.
- Snapshot-boundary mempool transaction IDs remain transport-internal and are never stored, returned, ranked, or recommended.
- Every deterministic identifier, stable fingerprint, repository sequence, and private path follows Sections 12 and 15 exactly; collisions and stored/recomputed mismatches fail closed.
- `ActorAuthorizationContextV1` remains internal, token-free, non-serializable, non-persistent, and impossible to accept or return through an actor schema.
- Capability, passphrase, WIF, private descriptor, provisioning root, and Core credential plaintext never enter ordinary responses, logs, audits, evidence, or prompts.
- Possession of a raw capability is treated as possession of all Phase 4-derived actor wallet material; API scopes do not claim cryptographic attenuation, and the LLM never receives the capability.
- No model or cognitive architecture is present.
- Government receives no actor/output mapping, wallet ground truth, or evaluator truth.
- The administrator remains unimplemented and therefore cannot mutate or read Phase 4 state.
- Any future private administrator is read-only and cannot authorize, reserve, sign for, or mutate an actor wallet.
- Later LLM beliefs, memories, plans, rationales, and private observations remain non-authoritative and cannot mutate deterministic engine, repository, Core, or ownership truth except through a separately reviewed, schema-valid explicit action.
- Any later wallet-secret access remains owner-only: ownership is resolved from the authenticated actor capability and private repository record, never from caller-claimed identity or a supplied Core wallet name.
- Phase 4 contains no signing, PSBT, finalization, broadcast, or mining actor path.

## 21. Required tests

### 21.1 Unit tests

- Strict config parsing, exact policy IDs/values, duplicate/alias/credential/unknown-field rejection, and canonical hash.
- Capability derivation, exact forty-eight-character token shape, uniqueness, root separation, full fingerprints, constant-time matching, published-formula/source-code equivalence, and opaque representations.
- Stable synthetic vectors for every Section 15 primitive and Core wallet name, wallet/address/reservation/operation/audit identifier, wallet root/passphrase, descriptor-set/terminal fingerprint, adoption-manifest hash, same-root equality, different-root separation, truncation, classification, and collision failure, plus Phase 3 vector non-regression.
- Rejection sampling, compressed testnet WIF handling, public descriptor conversion, and P2WPKH address/script checks.
- Strict request/response models, no floats, no extra fields, bounded arrays, and forbidden identity, secret, origin-classification, and evaluator fields.
- `ActorAuthorizationContextV1` can be created only by successful authentication, contains no raw token/buffer, has constant redacted `repr`/`str`, is not a Pydantic/dataclass/mapping/sequence, offers no dump/schema/JSON/iterator hook, cannot enter a route model or response, and is absent from persistence/log/audit/error/evidence serializers; the separate capability-secret buffer is cleared after reads, after derivation, and on every failure.
- Separate authorization-primitive tests prove successful actor-level wallet creation uses `require_actor_principal(context)` without an existing handle, while forged or inactive principals fail before serialization or derivation; all caller-supplied identity, ordinal, handle, Core-name, passphrase, root, and scope fields are rejected.
- Every address creation, reservation list/create/release, scoped balance/UTXO/history/address read, and synthetic future existing-wallet operation reaches `require_owned_wallet(context, wallet_handle)` and fails for a cross-actor or unknown handle.
- Repository schema, foreign keys, uniqueness, exact paths/modes, schema mismatch, explicit sequence allocation, rollback-without-sequence-advance, idempotent replay-without-new-sequence, canonical snapshots, audit chain, terminal fingerprint, and corrupt/torn-state failure.
- Exactly one default wallet, exact committed-wallet next-ordinal allocation, idempotent replay, and maximum-four enforcement.
- The two closed Core wrappers accept only null from `syncwithvalidationinterfacequeue()` and a valid unsigned 64-bit `mempool_sequence` from exact `getrawmempool(false, true)`; malformed shapes/numbers fail, and the transaction-ID array is discarded before returning from the transport.
- Shared unlocked/locked UTXO snapshot construction, Core-lock/repository reconciliation, exact validation-queue/three-sequence/chain-boundary/repository-terminal acceptance, three-attempt retry/failure, no partial-result reuse, exact decimal-to-satoshi conversion, canonical UTXO/history/address ordering, and stripping of descriptors, labels, comments, wall time, origin fields, evaluator fields, mempool transaction IDs, and Core error text.
- Exact balance equations and no-double-counting fixtures for confirmed, trusted-unconfirmed, unsafe-unconfirmed, reserved, released, spent, and mixed UTXOs; unconfirmed `safe=false` outputs remain available when not reserved.
- Capability-to-wallet ownership checks for malformed, forged, cross-actor, cross-wallet, administrative, and unknown handles.
- Closed-scope tests proving that owner and non-owner contexts alike cannot request a Phase 4 spend or wallet-secret operation, while `require_owned_wallet` returns a record only for the matching actor capability.
- Reservation prepare/activate/release/reconcile transitions, exact outpoint preservation, duplicate/conflict handling, and no alternatives.
- Stable sanitized error codes and messages.
- Exact database/WAL/SHM/adoption-manifest/policy/capability-bundle and atomic-temporary paths, mount allowlists, fixed project-name validation, path collision failure, directory type/mode/owner checks, regular-file mode/owner/one-link checks, and no capability stdout/repr/exception disclosure.

### 21.2 Integration tests

- Compose retains exactly two internal networks and no host ports.
- Core receives only `rpcauth`; gateway/adoption receive only Core credentials; no service receives OpenRouter credentials.
- The adoption profile is stopped by default and has no `gateway_api` listener.
- Actor routes fail closed before adoption and become ready only after exact adoption.
- Exactly fifteen encrypted locked actor wallets are created with the exact options.
- Every default wallet imports exactly four matching private descriptors; no actor descriptor enters an administrative or different actor wallet.
- Each bounded rescan covers `0..102` and yields exactly four expected outpoints.
- Matching actor balance/UTXO/history views share the exact validated snapshot and balance partitions; cross-actor views fail.
- Confirmed, trusted-unconfirmed, unsafe-unconfirmed, active-reserved, released, spent, and mixed-wallet integration fixtures satisfy both balance equations and expose Core `safe` without filtering any owned unspent output.
- Snapshot-boundary fixtures cover stable empty and non-empty mempools; transaction addition, removal, and RBF replacement during construction; delayed wallet validation-interface callbacks; first- or second-attempt retry success; three-attempt `wallet_snapshot_unstable`; unchanged chain with changed mempool; changed chain with unchanged mempool; and proof that no accepted response mixes rows or aggregates from discarded attempts.
- UTXO, history, address, balance, wallet, reservation, success, and error responses reject `bootstrap`, `behavioral`, `origin`, experimental-classification, and evaluator-label canaries.
- Additional wallet creation is empty, explicit, deterministic, principal-authorized before derivation, idempotent, and capped at four; caller attempts to influence identity, ordinal, handle, Core name, passphrase, root, or scope fail.
- Receive/change address creation is explicit, deterministic, unique, P2WPKH-only, and chain-neutral.
- Persistent reservations match Core `listlockunspent` across a Core/gateway restart.
- Phase 3 liveness/readiness/checkpoint behavior and manifest verification remain valid after actor adoption.
- The complete Phase 2 and Phase 3 compatibility suites retain their approved semantics.

### 21.3 Security and architecture tests

- Gateway remains the sole application-level Core RPC client.
- No generic RPC, arbitrary wallet endpoint, host port, Docker socket, arbitrary URL, debug route, or raw manifest route exists.
- Actor identity comes only from the bearer capability.
- Missing, malformed, duplicate, forged, revoked/unknown, administrative, and cross-actor capabilities fail with no identity oracle.
- Inactive-principal wallet creation fails before the per-actor serializer, idempotency allocation, ordinal allocation, derivation, repository write, or Core call.
- Technical and government wallets never authorize actor reads, reservations, address creation, wallet creation, or secret access.
- Guessed spend/secret routes, caller-injected scopes, and direct cross-wallet owner-proof calls fail before any wallet-secret, PSBT, signing, or Core mutation backend can run.
- Raw capabilities are absent from repository rows, images, layers, Compose, inspect, argv, environment, HTTP capture, logs, audits, exceptions, traces, evidence, Git, and test output.
- WIFs, private descriptors, actor roots, wallet roots, passphrases, provisioning material, Core credentials, and private manifest mappings are absent from prohibited surfaces.
- Capability bundle is ignored/private mode `0600`, never stdout, and unavailable through HTTP.
- The capability bundle bind mount exists only on the stopped-by-default adoption command; the ordinary gateway, Core, and every model-facing topology receive no capability path.
- Raw-capability compromise tests prove the published formulas can derive the corresponding synthetic wallet roots/passphrases/keys, while API tests prove the raw token never reaches the LLM/model-facing boundary and scopes are not described as cryptographic attenuation.
- Actor success/error responses contain no other actor canary or private-manifest canary.
- No actor route reaches `createpsbt`, `walletprocesspsbt`, `finalizepsbt`, `testmempoolaccept`, `sendrawtransaction`, or `generatetoaddress`.
- No funding/send/automatic-coin-selection RPC exists.
- Neither snapshot-boundary operation is actor-callable, and no response, persistence surface, audit, recommendation, or evidence payload contains the discarded mempool transaction IDs.
- No OpenRouter, prompt, agent, cognition, government, evaluator, administrator, economy, or Phase 5 import exists.

### 21.4 Concurrency and recovery tests

- Concurrent reservation attempts for one outpoint produce exactly one active reservation and one `input_reserved` result.
- Concurrent requests under different actors cannot cross repository or Core wallet state.
- Two concurrent distinct wallet creates for one actor serialize and allocate distinct consecutive committed ordinals; two concurrent exact-idempotency replays return the same original wallet and create no duplicate; concurrent creation at the maximum returns the bounded failure without a fifth wallet.
- Per-actor wallet-create and per-wallet existing-operation serialization prevent duplicate wallet ordinals and duplicate address indexes; `BEGIN IMMEDIATE` allocates one committed explicit repository sequence per new operation/audit mutation, with no SQLite-rowid dependence or rollback gap.
- Interrupted wallet creation, descriptor import, rescan, address import, reservation lock, and release reconcile only from exact provable states.
- Core lock without repository ownership, repository active reservation without Core lock, unknown wallet, unexpected descriptor, or changed capability fingerprint fails closed.
- Missing capability bundle re-exports identically only after the same-root unlock and fingerprint verification.
- Wrong root, wrong Phase 3 manifest, altered chain, mempool entry, extra block, changed outpoint, or unexpected wallet prevents adoption/recovery.
- Disposable reset removes only exact label-verified Phase 4 test resources and preserves Phase 2/3 state, images, caches, secrets, and unrelated sentinels.

### 21.5 End-to-end acceptance tests

Run two disposable Phase 3 checkpoints built from the same synthetic provisioning root, then:

```text
sealed height-102 checkpoint
-> Phase 4 source/image/config verification
-> fresh operator unlock
-> fifteen capability fingerprints
-> fifteen encrypted default actor wallets
-> sixty exact descriptor imports
-> fifteen bounded bootstrap rescans
-> sixty matching actor outpoints
-> cross-actor and administrative denial
-> neutral actor views with exact balance equations and no experimental-origin/evaluator fields
-> explicit additional wallet/address operations
-> explicit reservation/release
-> restart/reconciliation
-> exact frozen identifier/path/mount identities
-> unchanged chain, mempool, supply, and Phase 3 manifest
-> identical Phase 4 adoption and ordered-operation artifacts
```

The E2E must prove no block `103`, transaction, PSBT, signature, broadcast, fee, supply change, economy record, model call, cognitive record, government record, evaluator output, or administrator action was created.

## 22. Required implementation evidence

`docs/evidence/phase-04.md` must record, without secret material:

- approved plan path/hash and implementation-base commit;
- exact runtime/source and evidence/status commit boundaries;
- Phase 4 source-tree OID, source-inventory hash, export equality, and runtime-commit tree equality;
- pinned Core/Python/base/wheel identities and two identical offline image builds;
- exact changed-path inventory and proof unrelated projects are unchanged;
- Phase 3 manifest hash, height, block hash, mempool, transaction, supply, and byte-identity before/after adoption;
- exact policy/config identifiers and config hash;
- aggregate capability count and uniqueness with no token or actor-token mapping;
- exact Section 15 synthetic-vector results for every identifier/fingerprint formula, same-root equality, different-root separation, explicit repository-sequence behavior, collision failures, and Phase 3 vector non-regression;
- exact Section 12 container/host paths and mount matrix for database/WAL/SHM/adoption manifest/policy/capability bundle/temporary files, ownership/mode/link checks, no stdout result, and leakage-scan result without capability-bundle bytes or hash;
- explicit acceptance of the raw-capability/key-derivation consequence, synthetic derivation proof, API-scope/non-attenuation distinction, and proof the LLM/model-facing boundary receives no capability;
- exactly fifteen actor wallets, encryption/lock/descriptor options, four-per-actor import result, and maximum-wallet policy;
- sixty matching bootstrap outpoints, no duplicates, exact aggregate value, and administrative/non-matching denial;
- route inventory, fixed authorization scopes, the exact `require_actor_principal(context)` versus `require_owned_wallet(context, wallet_handle)` matrix, response allowlists, and negative canaries;
- proof `ActorAuthorizationContextV1` is internal, token-free, non-serializable, non-persistent, absent from public schemas, and impossible to accept or return;
- successful, forged, inactive, caller-field-rejection, exact-idempotency, maximum-four, two-concurrent-create, and cross-actor wallet-create results proving the exact principal authorization and per-actor serialized creation order;
- Core RPC allowlist additions and prohibited RPC/path tests, including exact `syncwithvalidationinterfacequeue()` and `getrawmempool(false, true)` calls, unsigned sequence validation, transport-local transaction-ID discard, and absence of a generic/actor-exposed surface;
- neutral UTXO/history/address ordering, actor-response absence of origin/evaluator fields, and no-recommendation checks;
- the exact shared unlocked/locked UTXO snapshot contract and integer balance equations across confirmed, trusted-unconfirmed, unsafe-unconfirmed, reserved, released, spent, and mixed fixtures, including no double-counting and no `safe`-based filtering;
- stable empty/non-empty mempool, addition/removal/RBF, validation-queue lag, retry-success, three-attempt-failure, chain-only change, mempool-only change, and no-partial-mix snapshot-boundary results;
- reservation idempotency, concurrency, persistent-lock, restart, and mismatch-recovery results;
- same-root reproducibility and different-root separation results;
- complete unit/integration/security/recovery/E2E counts;
- package/dependency, Compose, offline build, Gitleaks, pre-commit, diff, staged/history, and source-boundary results; and
- explicit proof that no Phase 5 or later implementation exists.

## 23. Exact completion criteria

Phase 4 implementation may stop at `READY_FOR_REVIEW` only when:

- all dependencies and approval gates hold;
- one deterministic capability and one encrypted default wallet exist for each of fifteen actors;
- every default wallet owns exactly its four Phase 3 bootstrap outpoints and no other actor's output;
- the sixty-outpoint aggregate is exactly `136,000,000` sats;
- administrative wallets own no actor output;
- height, best block, mempool, Phase 3 transaction, manifest bytes, geometry, fees, and supply are unchanged;
- actor capability authentication is the sole actor identity source;
- actor-level wallet creation uses `require_actor_principal(context)` before a target wallet exists, while every existing-wallet operation uses `require_owned_wallet(context, wallet_handle)`;
- no request accepts or influences an actor identifier, wallet ordinal/handle/root, Core wallet name/passphrase, descriptor, capability scope, or RPC method;
- the exact actor API and schemas pass positive and negative matrices;
- `ActorAuthorizationContextV1` exists only as the authenticated internal non-serializable object and cannot cross any request, response, persistence, log, audit, evidence, exception, or model boundary;
- actor wallet creation follows the exact bearer/context/principal/per-actor-serializer/idempotency/committed-ordinal/maximum/derivation/single-wallet-persistence/finally-clear order; concurrent creates, exact replay, maximum-four, forged/inactive, caller-field, and cross-actor tests pass;
- actor wallet/address creation is explicit, deterministic, P2WPKH-only, and capped at four wallets;
- balance and UTXO routes use the same stable unlocked-plus-locked snapshot; acceptance requires matching repository terminals, matching `lastprocessedblock` pairs, a drained validation-interface queue, and three equal mempool sequences, while every failed attempt is discarded and the third failure returns `wallet_snapshot_unstable`;
- both required integer balance equations pass confirmed, trusted-unconfirmed, unsafe-unconfirmed, reserved, released, spent, and mixed cases without double-counting or `safe` filtering;
- balance, UTXO, history, and address views are neutral, integer-only, actor-scoped, canonically ordered, and contain no bootstrap/behavioral origin or evaluator classification;
- reservations preserve exact caller-selected outpoints, survive restart, and reconcile with Core locks;
- every deterministic identifier/fingerprint, explicit repository sequence, collision response, private container/host path, atomic temporary, and mount follows Sections 12 and 15 and passes same-root/different-root vectors;
- the raw-capability/key-derivation security consequence is documented and tested, API scopes are not claimed to attenuate it, and no model-facing component receives the token;
- every secret and private mapping is absent from prohibited surfaces;
- Phase 2 and Phase 3 contracts remain valid;
- reproducible builds and same-root E2E equality pass;
- all required evidence is recorded;
- no Phase 5 or later functionality is implemented;
- Phase 4 is not self-approved; and
- no commit is pushed.

## 24. Risks and proportional mitigations

| Risk | Proportional mitigation |
| --- | --- |
| Bearer-token leakage | Treat as compromise of every Phase 4-derived root/passphrase/key for that actor; stop and retain sanitized incident metadata; internal-only network, no host port, fixed token shape, default-redacted secret type, exact scanner registration, constant-time fingerprint lookup, no ordinary persistence/logging/model exposure |
| Actor/output mapping leakage | Private repository and capability bundle only; actor-scoped response schemas; aggregate public checkpoint unchanged; negative canaries |
| Capability used as key-derivation input | Explicitly document that scopes are not cryptographic attenuation; strong 256-bit secret, separate HMAC domains, public-formula synthetic tests, no LLM exposure, and acceptance only under the local trusted-host boundary |
| Actor-level creation incorrectly requires or trusts a wallet | Separate `require_actor_principal(context)` from `require_owned_wallet(context, wallet_handle)`; fixed route scopes; reject caller identity/ordinal/handle/Core-name/passphrase/root/scope fields; exact ordered create and cross-actor tests |
| Interrupted multi-wallet adoption | Canonical actor order, per-actor commits, exact-prefix recovery, same-root requirement, fail closed on unknown state |
| Core and repository reservation divergence | Transitional states, persistent Core locks, startup reconciliation, preserve unknown locks, no silent unlock |
| Locked UTXO omitted or double-counted | One shared unlocked-plus-locked snapshot, exact Core-lock/repository equality, stable chain/mempool/repository boundary, unique outpoint union, both balance equations, and confirmed/unconfirmed/reserved/released/spent/mixed tests |
| Mempool or wallet callback changes during a snapshot | Drain the validation-interface queue between sequence reads; require three equal unsigned mempool sequences plus matching chain/repository boundaries; discard all partial attempts; bounded retry/failure; addition/removal/RBF/lag tests |
| Wallet creation/address counters race | Per-actor/per-wallet serialization, committed-state ordinal allocation, unique database constraints, idempotency records, concurrent-create tests |
| Wallet layer nudges privacy behavior | Canonical factual order, neutral field names, no ranking, advice, heuristic labels, suggested correction, or automatic wallet/address creation |
| Bootstrap setup contaminates behavior | No chain mutation; origin remains explicit only in private manifest/repository/evidence and is absent from actor views; measurement still begins at height 103; downstream geometry remains disclosed as a research limitation |
| Identifier or path ambiguity | Frozen byte formulas, full synthetic vectors, uniqueness constraints, fail-closed collisions, explicit container/host paths and mount matrix, fixed atomic temporaries, no arbitrary destination |
| Operational repository preempts Phase 5 | Repository is gateway-private authorization/wallet state only; no world events, observations, outbox, JSONL, migrations framework, economy, or cognition |
| More loaded Core wallets increase cost | Fifteen initial wallets and hard maximum four per actor; bounded scans; evidence records duration without weakening correctness |
| Single-key descriptor growth | Bounded explicit address creation and maximum wallets; later scalability changes require a named reviewed policy version |
| Public deployment assumptions | Explicitly unsupported; a separate plan is required for TLS, remote identity, hostile tenants, or real funds |

## 25. Rollback and recovery

1. Stop the gateway through the exact Phase 4 gate.
2. Preserve the Core volume, gateway-state volume, Phase 3 manifest/journal, Phase 4 repository/adoption manifest, and encrypted provisioning artifact by default.
3. Never delete or regenerate the provisioning artifact, actor wallets, capability bundle, or repository to make an inconsistent state pass.
4. Re-run adoption/recovery only with the same provisioning root and exact Phase 3/4 identities.
5. A missing private capability bundle may be re-exported identically after a fresh same-root unlock; no new token is minted silently.
6. A corrupt or ambiguous repository is preserved/quarantined. Restore the approved Phase 3 snapshot into a separately named volume and re-adopt rather than guessing from partial state.
7. Unknown Core wallets, descriptors, or locks remain preserved for diagnosis; they are not automatically deleted or unlocked.
8. Disposable test reset accepts only an exact `bvs-p4-test-*` project repeated in confirmation and verified by Compose labels.
9. Persistent/development data has no automatic deletion path.
10. Revert future Phase 4 evidence/status and runtime/source commits in reverse order with normal Git reverts; do not amend, squash, rebase, or rewrite approved history.
11. If a raw capability or wallet secret reaches a prohibited surface, stop, retain only sanitized incident metadata, and request separate authority for rotation/revocation or history remediation.

## 26. Deferred phase ownership

- Phase 5 owns deterministic events, actor observations, world persistence, outbox, JSONL, and generic evidence links.
- Phase 6 owns the minimal economy.
- Phase 7 owns manual transaction estimation, PSBT construction, signing, finalization, preflight, broadcast, mempool evidence, fees, and mining.
- Phase 8 owns the scripted complete vertical slice.
- Phases 9–10 own OpenRouter and LLM-backed decisions.
- Phase 11 owns snapshots, replay, clone, and core CLI.
- Phase 12 owns cognition, memory, beliefs, plans, relationships, reflection, and knowledge sharing.
- Phase 13 owns government observation and hypotheses; it never receives this private ownership mapping or evaluator truth.
- Phase 14 owns evaluator truth and TxPrivScore, isolated from government state.
- Phase 15 owns the read-only private administrator and profiled summaries; it does not gain mutation or signing authority.
- Phases 16–19 own the full economy, taxes, finance, and village-centre requests.
- Phase 20 owns collaborative PSBTs, `WalletSecretAccessV1`, `sealed_export`, and deliberate owner-only `inspect_plaintext`; ownership must be derived from the authenticated capability boundary established here.
- Phases 21–23 own advanced analysis, experiments, and final audit.

No later phase is made complete, approved, or partially implemented by this plan.

## 27. Validation for this planning-only run

The planning run must:

- verify commit `27a92444bba185587bb315f5652966bd2040ff9b` is the committed Phase 3 approval boundary;
- confirm only this plan and minimal current-status changes are uncommitted;
- run `git diff --check`;
- inspect `git diff --name-status`, `git status --short --branch`, and all current Phase 4 status strings;
- prove no source, test, configuration, dependency, Docker, credential, runtime, evidence, or ignored artifact was created or modified;
- confirm the plan contains every required objective, scope, interface, data, configuration, invariant, security, ownership, reproducibility, test, evidence, completion, risk, recovery, and deferral section;
- prove actor-facing schemas contain no bootstrap/behavioral origin or evaluator classification;
- verify the exact integer balance equations and confirmed/trusted-unconfirmed/unsafe-unconfirmed/reserved/released/spent/mixed test matrix;
- verify every required deterministic identifier/fingerprint formula, explicit repository sequence, exact private path, atomic temporary, and mount classification is frozen;
- prove `ActorAuthorizationContextV1` is internal, token-free, non-serializable, absent from public schemas, and separate from the bounded capability-secret buffer;
- verify `POST /v1/actor/wallets` uses `require_actor_principal(context)` in the exact ordered create flow, every existing-wallet route uses `require_owned_wallet(context, wallet_handle)`, caller authority fields are rejected, and per-actor concurrency/idempotency/maximum-four behavior is frozen;
- verify the snapshot requires a drained validation-interface queue, three identical unsigned mempool sequences, matching chain/repository boundaries, complete retry discard, and bounded `wallet_snapshot_unstable` failure;
- verify the Core interface adds only closed `syncwithvalidationinterfacequeue()` and `get_mempool_sequence()` snapshot operations, that the latter calls exactly `getrawmempool(false, true)` and discards transaction IDs inside the transport, and that neither creates an actor or generic RPC surface;
- verify the raw-capability/key-derivation consequence and API-scope non-attenuation are explicit under the local threat model; and
- stop without staging, committing, implementing Phase 4, starting Docker, decrypting provisioning material, or pushing.

Phase 4 plan — APPROVED
Phase 4 implementation — READY_FOR_REVIEW

## 28. Implementation handoff — 2026-07-28

The approved Phase 4 scope is implemented in runtime/source commit `ab747675a6e37f058f386ac2d9c8d187d8b50667`. Its committed tree `aaf74da634315fd03543f966462b1a97634ee075` exactly equals the immutable staged source tree, whose canonical source-inventory SHA-256 is `sha256:8fd1140e85990093c16402b7fffda3f79667b322ad3c02c624ce4a13e355b0d2`.

The sanitized implementation, build, configuration, adoption, authorization, snapshot, reservation, recovery, security, deterministic-vector, and complete-test record is `docs/evidence/phase-04.md`. The final exact Python `3.12.13` / Bitcoin Core `30.3` suite passed `438` tests. Four offline builds from the same clean export reproduced gateway image `sha256:ecd0ce864c5302eec166c5960ef8162e245943a86982b54f30c4be437e049c1d`.

The implementation preserves the approved principal-versus-owned-wallet split, exact additional-wallet creation order, three-mempool-sequence snapshot boundary, integer balance equations, neutral actor-facing views, fixed identifiers and paths, non-serializable authorization context, capability-derived wallet-material consequence, local trusted-operator threat model, and every Phase 4 non-goal.

Phase 4 is deliberately not self-approved. Phase 5 has no phase-specific plan and no implementation. No push was performed.

Phase 4 plan — APPROVED
Phase 4 implementation — READY_FOR_REVIEW
Phase 5 plan — NOT_STARTED
Phase 5 implementation — NOT_STARTED

## 29. Explicit user approval — 2026-07-28

- Phase 4 plan: `APPROVED`
- Phase 4 implementation: `APPROVED`
- Approved runtime/source commit: `ab747675a6e37f058f386ac2d9c8d187d8b50667`
- Approved implementation tree: `aaf74da634315fd03543f966462b1a97634ee075`
- Reviewed evidence commit: `e95f26d0f3ea0e94221122c13d1d8c2d2cdd0eea`
- Reviewed evidence tree: `528cec5f22323a6c3cc3aff0fcdcb5c6ce2bc305`
- Phase 5 plan: `NOT_STARTED`
- Phase 5 implementation: `NOT_STARTED`

The approval covers the complete actor capability, encrypted-wallet, chain-neutral adoption, ownership, authorization, additional-wallet, address, reservation, Core-lock reconciliation, stable snapshot, integer balance, and neutral UTXO-view implementation recorded in `docs/evidence/phase-04.md`. It includes exactly fifteen capabilities, fifteen default wallets, sixty adopted outpoints, and `136,000,000` actor sats with no administrative or cross-actor ownership. It preserves principal-only identity, the `require_actor_principal`/`require_owned_wallet` split, the maximum of four wallets, and the absence of automatic coin selection or transaction recommendation.

No transaction construction, PSBT, signing, broadcast, mining, economy, LLM, cognition, government, evaluator, administrator, or Phase 5 functionality is approved as implemented.

The future reviewed Phase 7 plan must treat external-recipient `send` history entries as valid and must derive or update `receive_count`, `spend_count`, `first_block_height`, and `last_block_height` from factual chain history before behavioral transaction decisions. These are non-blocking future integration prerequisites, not Phase 4 defects or immediate implementation tasks, and they do not authorize Phase 7 planning or implementation.

The dated planning and implementation handoffs above remain historical records of their respective gates. This approval changes current documentation status only and does not modify Phase 4 runtime behavior.
