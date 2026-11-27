# Contract: Slice R1b-2a2 — O9 Quote Layer & Durable Query Amendment (Paper 1, Stage -1a)

Status: **FINAL FOR IMPLEMENTATION** (Pair 322 parallel review by Claude Sonnet 5.5 `high` and Codex `gpt-6.2-sol` `high` folded in; Orchestration v5 on T3 Code, 2026-11-27).
Base commit: `f4e1091` (`main` of `bitcoin-village-simulation`, closed Slice R1b-2a1; baseline 8 durable modules = 112,169 bytes).
Policy applied: Operator decisions D-315-1 B+, D-316-1, R1b-2a1 §15 obligations, and Operator Scientific Proportionality ruling (2026-11-27).

---

## 1. Purpose, Scope & Boundaries

R1b-2a2 implements the offline/mocked **O9 Quote Layer** (`paper01_quote/`) on top of `paper01_durable`, plus a small, bounded **durable query amendment** in `paper01_durable` so the quote layer never accesses private store internals and adds zero replay-rule changes.

### IN Scope — 1A. Durable-Core Query Amendment (`paper01_durable/`)
All queries below are **public methods on `Ledger`**, executed under `with self.lock:`, returning deep copies (`snapshot(...)`), taking **zero clock readings** and making **zero journal writes**:
- `is_profiled() -> bool`: returns `bool(self.profile)`.
- `registry_of(context) -> dict | None`: returns a copy of the sealed `context_registry` content (`self.seals[('context_registry', context)][0]`), or `None` if unsealed.
- `attempt_of(seq) -> dict | None`: if `integer(seq)` and `seq` is in `self.intents`, returns `{'type': 'INTENT', 'body': snapshot(self.intents[seq])}`; else if in `self.terminals`, returns `{'type': 'TERMINAL', 'body': snapshot(self.terminals[seq])}`; else `None`. (Disambiguates `begin_funding` new `INTENT` vs `ALIASED` `TERMINAL`.)
- `read_status_of(seq) -> dict | None`: for a completed read attempt `seq`, returns `{'state': outcome['state'], 'projection_ok': bool, 'error': str | None}` derived via `derive.projected(self, seq)` (lets `observe()` stop at the exact first non-OK or projection-failing read without reading private `raw_responses`).
- `raw_error_of(attempt) -> dict | None`: for a completed funding attempt `attempt`, if a raw payload was stored and parses via `parse_response(raw, attempt)` with a non-`None` `'error'` member (a well-formed JSON-RPC error object), returns a copy of `{'code': err.get('code'), 'message': err.get('message')}` (or `snapshot(err)` if dict); else `None`. (Distinguishes a real Core JSON-RPC error on `X_short` from a missing/transport/oversize response!)
- `observation_of(seq) -> dict | None`: copy of `OBSERVATION` body or `None`.
- `eligibility_of(seq) -> dict | None`: copy of `ELIGIBILITY` body or `None`.
- `gate_state(context) -> dict`: `{'state': effective_state, 'generation': int | None}`, where `effective_state` is `'INVALIDATED'` if `self.state == 'STOPPED'` and last durable gate is `'RESTORED'` or `'READY'`, else last durable gate or `'INACTIVE'`.
- `comparisons() -> list`: copy of sorted comparison rows `[d_outcome_seq, exact_ref_seq, status, differing]`.
- `disposition_of(key) -> dict | None`: for a quote template key `dict`, returns `{'disposition': 'outcome'|'terminal', 'ref': seq, 'state': str, 'reason': str | None, 'triple': list | None, 'bound_set': list | None, 'output_hash': str | None, 'selected_set': list | None, 'alias_of': int | None}` if disposed (terminal or funding intent with an outcome), else `None`.
- `record_of(key) -> bytes`: returns canonical `derive.record(self, key)` if disposed, else raises `Refused('RECORD_MISSING')`.
- `funding_params_of(attempt_seq) -> dict | None`: for a funding `INTENT` `attempt_seq`, returns copy of `derive.funding_request(self, intent)[1].params`, else `None`.
- `live_snapshot() -> dict`: locked snapshot for coverage reporting on an open or stopped store:
  - `state`: `'OPEN' | 'STOPPED' | 'CLOSED' | 'RECOVERED'`
  - `stop_reason`: `self.stop_reason` (in-memory reason, even if STOP frame failed to write!)
  - `stop`: `[reason, detail, evidence_ref]` if `self.stop_body` is present, else `None`
  - `stop_unwritten`: `bool` (`True` when `self.state == 'STOPPED'` and `self.stop_body is None`)
  - `owed_stop`: `[self.stop_reason]` if `stop_unwritten` else `None`
  - `gates`: `[[context, generation, effective_state], ...]` sorted by generation (with active `RESTORED`/`READY` marked `'INVALIDATED'` whenever `self.state == 'STOPPED'`, even if `stop_unwritten`!)
  - `observations`, `eligibility`, `fundings`, `comparisons`, `unreferenced_reads` (same shapes as `_profile_result`)
  - `after_stop_dispatch`: `'unknown'` if `stop_unwritten`, else sorted seqs per `_profile_result`
  - `accepts`: sorted list of `[key, triple, outcome, normalized_psbt_sha256, observed_digest, generation, observation]` from `self.accepts.values()`.

### IN Scope — 1B. New Quote Layer Package (`paper01_quote/`)
Six modules under `research-instruments/paper01_stage_minus1/runtime/paper01_quote/`:
1. `boundary.py`: `QuoteRefusal(ValueError)` with closed `.code` in `{'CONFIG', 'STATE', 'TRANSPORT', 'ALIAS', 'DISCLOSURE', 'STOPPED', 'INTERNAL'}`, `TransportError(Exception)` with `.kind` in `{'timeout', 'connection', 'size_limit', 'other'}`, closed controller view builder (`paper01_o9_view_v1`) + fail-closed disclosure guard, and clean error wrapping (never leaks `ledger`, raw response bytes, PSBT base64, or credentials).
2. `adapter.py`: `Transport` protocol (`send(context, role, route, body, credential_ref) -> bytes`), exact canonical JSON-RPC request bytes (`canon(request_object(intent_seq, method, params))`), `rpc_contract.validate_call` pre-send check + `digest(canon(params)) == intent['input_hash']` assertion, closed 12-method typed read adapter, non-`bytes` coercion to `None`, in-memory send telemetry (`sampled_after_stop`, `status`, `error_kind`, `oversize`).
3. `funding.py`: atomic disposition + per-template coalescing flights (keyed by canonical template bytes, NEVER lookup triple), per-context serialization of non-barrier operations (preventing interleaved observation windows / `STALE_STATE`), S4 two-thread concurrent overlap barrier (both `INTENT`s durable before either send enters, both sends running concurrently on separate threads, deterministic completion order `D` then `X_all`, safe abort if second `begin_funding` fails), after-INTENT `try/finally` `complete()` totality, retrieval/waiter trace counters per identity.
4. `publish.py`: closed controller view (`paper01_o9_view_v1`, **without** `prediction_status`), closed static prediction evaluator (coverage report ONLY), mechanical vs scientific acceptance verdict, compact coverage report (`paper01_o9_coverage_v1`, guaranteed ≤ 262,144 bytes on full P2 run).
5. `coordinator.py`: deterministic `QuoteRunner` implementing `fund(template)`, `retrieve(template)`, `accept(template)`, `run_all()`, exact P2 context/funding/observation/accept/done sequence, O9 sequential & concurrent retrieval probes (`o9_prototype_cases.md:49`), and clean stopped/failed report finalization.
6. `__init__.py`: public exports (`QuoteRunner`, `QuoteRefusal`, `TransportError`, `Transport`).

### OUT of Scope (Deferred)
- **R1b-2b:** preparation & validation contexts, `loadwallet`/`unloadwallet`/`stop`, signing adapter & signing-chain checks.
- **R2:** real HTTP transport, real Bitcoin Core process/attestation production, host isolation/namespaces.
- **Deferred (D-316-1):** export record, `LIFE` credential, DA12, wallet counters, redundant-ACCEPT optimization.
- **Dropped under Scientific Proportionality (2026-11-27):** no durable `SECRET_EXPOSURE` / `EVIDENCE(purpose="view")` frame in `paper01_durable` (replaced by fail-closed view guard + runner halt latch + `disclosure` blocker in report); no adversarial deep-JSON DoS, 5,000-digit integer fuzzing, or traceback-frame scrubbing.

---

## 2. Location, Imports & Scope Budget

- **`paper01_quote/`:** 6 `.py` files, **budget ≤ 42,000 bytes** total implementation code.
- **`paper01_durable/` amendment:** **budget ≤ +9,000 bytes** over closed R1b-2a1 baseline `f4e1091` (112,169 B → ≤ 121,169 B total across changed/new durable modules; ≤ 5 changed/new files).
- **Tests:** `runtime/tests_quote/` (reported with file sizes; does not count toward implementation byte budget).
- **Allowed imports in `paper01_quote/`:** `dataclasses`, `hashlib`, `json`, `threading`, `typing`, `paper01_runtime`, `paper01_durable`. No `os`, file access, host clock, network, or `eval`/`exec`.
- **Unchanged:** `paper01_runtime/`, `runtime/tests/`, `runtime/tests_durable/`, `runtime/tests_profile/fixtures/`, `paper01_static/` (`observers.py`, `metrics.py`, 25 observer fixtures).
- **Inventory & mutation compatibility:** If a new `.py` file is added to `paper01_durable/`, update `tests_profile/test_inventory.py` ONLY for that file list (or keep queries inside existing `profile.py`/`ledger.py` so `test_inventory.py` stays 100% untouched!). All 45 `tests_profile/seeded_mutations.json` anchors must remain valid (update ONLY if an edited line directly changes an anchor).

---

## 3. Exact Behavioral Rules

### 3.1 Construction, Credentials & Attestation Source
- `QuoteRunner(ledger, transport, credentials, attest)`:
  - `ledger`: must be a profiled `Ledger` (`ledger.is_profiled() is True`), arriving with its `context_registry` seals already recorded.
  - `transport`: object providing `send(context, role, route, body, credential_ref) -> bytes`.
  - `credentials`: `dict[str, str]` mapping each quote context (`QUOTE_CONTEXTS`) to a distinct non-empty opaque credential reference string (OR a single non-empty opaque `str` handle resolved per context by the transport; reject empty/wrong-type with `QuoteRefusal('CONFIG')`). Passed ONLY to `transport.send(...)`; NEVER included in params, request body, durable frames, controller views, telemetry, report, or exceptions.
  - `attest`: callable `(context: str, generation: int) -> bytes` supplying the attestation record for `gate_restore(context, raw)`. `run_all()` does NOT call `recheck()` (matching P2). If `attest` raises or returns non-`bytes` or `gate_restore` raises `Refused('ATTESTATION_FORM')`, halt dispatch, record a `config_or_attestation` blocker, and surface cleanly.

### 3.2 Transport, Request Bytes & Telemetry
- Before every send for a durable `INTENT`:
  1. Build `params` from `paper01_runtime.rpc_contract.params_for` (reads) or `ledger.funding_params_of(intent_seq)` (funding).
  2. Call `rpc_contract.validate_call('QUOTE', method, route, params)` (enforcing role, route, and params).
  3. Assert `digest(canon(params)) == intent['input_hash']` (mismatch → do NOT send, `complete(intent_seq, payload=None)`, raise `QuoteRefusal('INTERNAL')`).
  4. Serialize `body = canon(request_object(intent_seq, method, params))`.
  5. Sample `sampled_after_stop = (ledger.live_snapshot()['state'] == 'STOPPED')` immediately before `transport.send(...)` (labelled as a sampled state at dispatch start).
- One send per durable `INTENT`, never retried; `transport.send(...)` executes **outside** `ledger.lock`.
- Every post-INTENT path ends in `ledger.complete(intent_seq, payload=raw_or_none)` inside `try/finally`:
  - `TransportError(kind)` → `payload=None`, telemetry records `status='transport_error'`, `error_kind=kind`.
  - Any other exception → `payload=None`, telemetry records `status='transport_error'`, `error_kind='other'`.
  - Non-`bytes` return → coerced to `None`, telemetry records `status='non_bytes'`.
  - `bytes` with `len(raw) > 262144` → passed to `complete()`, telemetry records `status='oversize'`.
  - Normal `bytes` → passed to `complete()`, telemetry records `status='sent'`.
  - If `complete()` itself raises, release all waiting threads with `QuoteRefusal('INTERNAL')` (never deadlock).

### 3.3 Typed Reads, Observations & Readiness
- Closed 12-method read adapter (`getnetworkinfo`, `getblockchaininfo`, `getblockhash`, `getindexinfo`, `getmempoolinfo`, `listwallets`, `getwalletinfo`, `getaddressinfo`, `listunspent`, `listlockunspent`, `gettxout`, `getrawtransaction`); no generic RPC call.
- **No orphan reads:** Never issue a read that is not passed to `observe()`, `gate_ready()`, or `check_eligibility()`.
- **Observation (`observe(context)`):** Read `registry_of(context)` and issue `derive.observation_specs(r, context)` reads in exact order. After each read completes, check `ledger.read_status_of(seq)`: if `not projection_ok`, stop issuing further reads immediately (per R1b-2a1 §7 prefix rule), then call `ledger.observe(context, read_seqs)`.
- **Readiness & Eligibility reads:** Always issued **in full** (no early stop on error), in exact §5.5 / canonical outpoint order, then passed to `ledger.gate_ready(...)` / `ledger.check_eligibility(...)`. Eligibility never issues extra `getaddressinfo` calls.

### 3.4 Funding, Coalescing, S4 Overlap Barrier & O9 Probes
- **Runner halt latch:** If `ledger.live_snapshot()['state'] == 'STOPPED'` OR the runner latched `DISCLOSURE`, refuse any new dispatch with `QuoteRefusal('STOPPED')` (or `QuoteRefusal('DISCLOSURE')`), while still allowing `retrieve(template)` on already-disposed keys with zero dispatch.
- **Atomic disposition + flight lock + per-context serialization:**
  - Checking `disposition_of(template)` and registering an in-flight entry are atomic under the runner's flight lock.
  - Coalescing flights are keyed by canonical template bytes (`canon(template)`), NEVER by lookup triple.
  - Non-barrier leaders in the same context are serialized under a per-context lock so observation windows never interleave (`STALE_STATE` / orphan reads prevented).
  - Waiters join an active flight, always wake in `finally` with a fresh copy of the controller view (or the same `QuoteRefusal` code), and never become leaders once a durable `INTENT` exists. Pre-INTENT refusals clear the flight cleanly.
- **Disposed retrieval (`retrieve(template)`):** Calls `disposition_of(template)`. If disposed, increments `retrievals` counter for that identity and returns a fresh controller view with **zero dispatch** (even when `STOPPED`). If undisposed, raises `QuoteRefusal('STATE')`.
- **Single-key `fund(template)`:**
  - Exact mode (`X_all`, `X_short`, `X_D`):
    - If `X_D`: inspect bound automatic `D` via `disposition_of(d_key)`. If `D` is undisposed → `QuoteRefusal('STATE')`. If `D` ended non-PROPOSAL → `record_terminal(X_D, 'INCOMPLETE', 'd_without_proposal')` and publish view. If `D` is `PROPOSAL`, bind `X_D` via `bind_exact_d`; if its derived triple is already disposed (alias case, e.g., `S4-c10` `X_D` aliasing `X_all`) → skip eligibility and call `begin_funding(X_D, d_outcome_seq)` directly (writing `ALIASED` `TERMINAL`, zero send!), check store state for `O9_ASYMMETRY`, publish alias view! If bound triple is in flight → `QuoteRefusal('STATE')`.
    - Otherwise ensure a current matching observation (take one if needed), issue full `gettxout` reads in canonical outpoint order, call `check_eligibility(...)`. If status != `'ELIGIBLE'`, durable core already wrote `TERMINAL` → publish view (zero funding send).
  - Automatic or eligible exact: ensure current matching observation, call `begin_funding(template, d_outcome_seq)`. Inspect `attempt_of(seq)`:
    - If `type == 'TERMINAL'` (`ALIASED`): do NOT send; check `live_snapshot()['state']`; publish alias view.
    - If `type == 'INTENT'`: execute send + `complete()`, then take post-funding `observe(context)` (if store still `OPEN`), then publish controller view!
- **S4 Concurrent Overlap Barrier (`S4-c1`, `S4-c10`):**
  1. Ensure baseline/current observation; run `X_all` `gettxout` reads and `check_eligibility(X_all)`.
  2. **Pre-barrier eligibility check (Sonnet F5):** Start the concurrent barrier ONLY if `X_all` is `ELIGIBLE` and both `D` and `X_all` are undisposed. If `X_all` ended `INELIGIBLE`/`UNRESOLVED_VALIDATION`, do NOT enter the barrier: fund `D` normally alone and record `'s4_no_overlap'` as a scientific blocker.
  3. **True concurrent overlap (Codex F3 + Sonnet F6):** Admit `d_seq = begin_funding(D)` and `x_seq = begin_funding(X_all)` sequentially under the context lock so **both durable `INTENT`s exist before either send starts**. If the second `begin_funding` fails/refuses, abort cleanly: do NOT send `d_seq`, call `complete(d_seq, payload=None)`, record telemetry `status='not_sent'`, and raise the refusal (zero deadlock).
  4. Spawn two worker threads (plus optional second concurrent caller per key in `run_all` to exercise coalescing: 2 callers per S4 key → 1 leader send + 1 waiter per key!) so both `transport.send` calls execute **concurrently** (tests verify both sends are simultaneously inside `transport.send` via a threading barrier).
  5. Join both workers and finalize deterministically: `complete(d_seq, ...)` FIRST, then `complete(x_seq, ...)` (matching P2 frame order; each admitted INTENT receives an independent `complete()` attempt even if the other worker failed).
  6. Take ONE shared post-funding `observe(context)` after both completions. Report explicitly notes that a side effect on the S4 pair cannot be attributed to one member alone.
- **Exact P2 Coordinator Schedule (`run_all()`):**
  - Iterates the 8 contexts in `QUOTE_CONTEXTS` order:
    1. `gate_restore(context, attest(context, gen))`
    2. Full §5.5 readiness reads + baseline `observe(context)` + `gate_ready(context, readiness_reads, baseline_obs)`
    3. Fund context identities in P2 order:
       - `S1-c1`, `S1-c10`, `S2-c1`, `S2-c10`: `D` (with post-obs), then `X_D` (with post-obs).
       - `S3-c1`, `S3-c10`: for each intent `I3-below`, `I3-at`, `I3-above`: `D` (post-obs), then `X_D` (post-obs).
       - `S4-c1`, `S4-c10`: S4 concurrent pair `(D, X_all)` (2 simultaneous callers per key, 2 concurrent sends, 1 shared post-obs), then `X_D` (on `S4-c10` this writes `ALIASED` `TERMINAL` with NO post-obs; on `S4-c1` this funds + post-obs), then `X_short` (post-obs) — matching pinned P2 frames 848/852 and 1075/1125.
       - After each unique disposed identity (before accepts), perform 1 sequential `retrieve()` + 2 concurrent `retrieve()` probes per `o9_prototype_cases.md:49`, verifying identical controller view digests and zero extra dispatches, and recording per-identity `{dispatches, retrievals, coalesced_waiters, view_sha256}` in the coverage report!
    4. Mechanical `ACCEPT`s at context end (reusing the last post-funding observation — **NO extra closing `observe`!**): accept every automatic `PROPOSAL` of the context PLUS `S4-c1` `X_all` (exact 13 accepts on P2) in catalogue order.
    5. `gate_done(context, last_post_obs)` (reusing that same observation — exact match to P2 seq `1174`!).
  - After all 8 contexts (or upon any `STOP`, after draining in-flight attempts): build coverage report (`paper01_o9_coverage_v1`), attempt `ledger.write_sanitized(report_bytes)` (if ANY `Refused` occurs, refresh `live_snapshot()`, set `persisted=False`, add `'report_not_persisted'` blocker), and if not already `CLOSED`/`IN_FLIGHT`, call `ledger.close()` on clean runs. Return the report dict (never the ledger).

### 3.5 Controller Views (`paper01_o9_view_v1`) & Predictions (Coverage Report ONLY)
- **Closed controller view schema (`paper01_o9_view_v1`):**
  - Strictly **excludes** `prediction_status` (evaluator/controller separation!), raw RPC bytes, raw PSBT base64, raw `inputs`/`outputs` scripts, `txid`s, `credential_ref`, and `ledger`.
  - Base keys (always present): `tag` (`'paper01_o9_view_v1'`), `key`, `disposition`, `ref`, `state`, `reason`, `alias_of`, `aliased_state` (`None` unless `state == 'ALIASED'`, in which case the target's state), `mechanical_accepted` (`bool`).
  - Proposal keys (present ONLY when `state == 'PROPOSAL'` and NOT `ALIASED`; omitted/absent on `INVALID`, `UNRESOLVED`, `INELIGIBLE`, `UNRESOLVED_VALIDATION`, `ALIASED`, `INCOMPLETE`): `normalized_psbt_sha256`, `fee_sats`, `modeled_vsize`, `excess_over_modeled_sats`, `excess_cause`, `change_sats`, `change_destination`, `selected_set` (automatic mode only; `None` for exact).
  - **Fail-closed disclosure check:** Before returning any view, assert keys ⊆ allowed set and that no credential canary string appears in `canon(view)`. On failure: latch runner `DISCLOSURE` halted, add `'disclosure'` blocker, raise `QuoteRefusal('DISCLOSURE')`.
- **Closed static prediction table (Coverage Report ONLY, verified against `spec/o9_prototype_cases.md` and `funded.py:90`):**
  - `S1-c1` (`I1`, `automatic` `D` and `exact` `X_D`): `selected_set=['u1']` (automatic only), `fee_sats=110`, `change_sats=None`
  - `S1-c10` (`I1`, `automatic` `D` and `exact` `X_D`): `selected_set=['u2','u3','u4']` (automatic only), `fee_sats=350`, `change_sats=None`
  - `S2-c1`, `S2-c10` (`I2`, `automatic` `D` and `exact` `X_D`): `fee_sats=150`, `change_sats=None`
  - `S3-c1`, `S3-c10` (`automatic` `D` and `exact` `X_D`):
    - `I3-below`: `fee_sats=1120`, `change_sats=None`
    - `I3-at`: `fee_sats=141`, `change_sats=980`
    - `I3-above`: `fee_sats=141`, `change_sats=981`
  - `S4-c1`, `S4-c10` (`I4`, `exact` `X_all`): `fee_sats=1157`, `change_sats=5830`
  - `S4-c1`, `S4-c10` (`I4`, `exact` `X_short`):
    - `'match'` ONLY when disposed via a funding `OUTCOME` whose `ledger.raw_error_of(attempt)` is non-`None` (stored, well-formed JSON-RPC error).
    - `'mismatch'` if `state in ('PROPOSAL', 'INVALID')`.
    - `'inconclusive'` otherwise (transport error, missing/oversize response, pre-attempt `INELIGIBLE`/`UNRESOLVED_VALIDATION`).
  - All other identities (`S4-c1`/`S4-c10` `D` and `X_D`): `'not_predicted'`.
  - For any positive predicted identity (`S1`–`S3` or `S4 X_all`) that is NOT a `PROPOSAL`: `'inconclusive'` if `UNRESOLVED`/`INELIGIBLE`/`UNRESOLVED_VALIDATION`/`INCOMPLETE` (or undisposed), `'mismatch'` if `INVALID`.
- **Mechanical `ACCEPT` vs Scientific Acceptance:**
  - `mechanical_accepts`: list of accepted identities recorded via `record_accept` (re-calling `accept` on an already-accepted triple returns its view without a second `record_accept`).
  - `scientific_acceptance = {'accepted': len(blockers) == 0, 'blockers': sorted(set(blockers))}` — blocked by ANY of:
    1. `'signing_checks_not_implemented'` (always present in R1b-2a2),
    2. `'store_stopped'` (whenever `snap['state'] == 'STOPPED'` or `snap['stop'] is not None` or `snap['owed_stop'] is not None`),
    3. `'disclosure'` (if disclosure guard tripped),
    4. `'undisposed_identities'` (fewer than 28 disposed catalogue identities),
    5. `'comparison_not_parity'` (any comparison with `status != 'parity'`, or any automatic `D` `PROPOSAL` whose `X_D` ended in a pre-attempt `TERMINAL` / missing comparison row),
    6. `'post_observation_unavailable'` (any funding attempt with `post_observation is None`),
    7. `'prediction_mismatch'` or `'prediction_inconclusive'` (any predicted identity not `'match'`),
    8. `'unexpected_non_proposal'` (any non-`PROPOSAL`, non-`ALIASED` identity other than a confirmed `X_short` JSON-RPC error),
    9. `'unreferenced_reads'` (non-empty `unreferenced_reads` at final evaluation),
    10. `'s4_no_overlap'` (if S4 barrier was skipped because `X_all` was ineligible),
    11. `'report_not_persisted'` (if `write_sanitized` was refused).

### 3.6 Coverage Report (`paper01_o9_coverage_v1`)
Compact JSON encoded under tag `paper01_o9_coverage_v1` (must stay ≤ 262,144 bytes on P2):
- `persisted` (`bool`)
- `premise_p_frozen`: fixed text stating selection-relevant Core state is assumed unchanged during observation reads and concurrent funding, not proven by mocks, with reopening condition before real-Core claims.
- `not_observed`: `['keypool_index', 'descriptor_index', 'registry_only_reservations']`
- `contexts`: `snap['gates']`
- `identities`: all 28 catalogue entries — each with `key`, `status` (`'disposed'|'undisposed'`), `view` (or `None` if undisposed), `prediction_status`, and `trace` (`{dispatches, retrievals, coalesced_waiters, view_sha256}`).
- `comparisons`, `mechanical_accepts`, `scientific_acceptance`, `stop`, `stop_unwritten`, `owed_stop`, `after_stop_dispatch`, `unreferenced_reads`, `s4_shared_observation_note`, and compact `telemetry` (summary counts + per-attempt compact tuple `[seq, context, method, status, error_kind, sampled_after_stop]`).

---

## 4. Verification & Test Suite (`runtime/tests_quote/`)

Reuse `tests_profile/fixtures/` by hash (zero duplicated fixture JSON!):
1. **`test_golden_p2.py` (Q1):** Scripted mock transport answering from `tests_profile/fixtures/histories.json` (`P2`) payloads. `QuoteRunner.run_all(close=True)` reproduces exact `P2` frames & payloads through seq `1174` (`gate_done`), writes the coverage report (`persisted=True`, size ≤ 262,144 B), closes cleanly (`status=='CLOSED'`), has `unreferenced_reads == []`, zero predicted `mismatch`/`inconclusive` (12 no-change + 10 change + 2 X_short confirmed JSON-RPC error = 24 predicted `match`, 4 `not_predicted`), 13 mechanical accepts, and O9 probe traces confirming 1 dispatch + multiple zero-dispatch retrievals with identical view digests per unique quote.
2. **`test_adapter.py` (Q2 + Q3):** Canonical request bytes, `validate_call`, and `input_hash` verification for all 12 read methods + automatic/exact funding; `TransportError` kinds, arbitrary exception, non-`bytes`, oversize response, wrong JSON-RPC `id`, and sampled `after_stop` telemetry.
3. **`test_concurrency.py` (Q4):** Coalescing (4 concurrent callers → 1 send, identical view; UNRESOLVED leader; pre-INTENT refusal clearing flight; atomic disposition vs flight lock), S4 true two-thread transport barrier (both sends simultaneously inside `transport.send`, deterministic `D` then `X_all` completion, 2 callers per key, plus second-begin abort without deadlock/stray send and ineligible `X_all` fallback to solo `D` + `s4_no_overlap` blocker), and disposed-key retrieval when `STOPPED`.
4. **`test_views_and_verdict.py` (Q5 + Q6):** Closed controller view schema (verifying `prediction_status` is ABSENT from controller views and present ONLY in coverage report; non-PROPOSAL views carry zero proposal fields; `ALIASED` carries `alias_of` + `aliased_state`), credential canary non-leakage across views/telemetry/report/refusals, disclosure guard latching runner halted + `'disclosure'` blocker, and separate unit tests exercising every `scientific_acceptance` blocker (including `X_short` transport-error `inconclusive` vs stored JSON-RPC error `match`, `metadata_only` fault injection, `prediction_mismatch` fault injection, `unreferenced_reads`, `persisted=False` report after clock stop, and stopped-run partial 28-identity coverage report).
5. **`test_queries.py`:** Tests for every new `Ledger` query (`is_profiled`, `registry_of`, `attempt_of`, `read_status_of`, `raw_error_of`, `observation_of`, `eligibility_of`, `gate_state`, `comparisons`, `disposition_of`, `record_of`, `funding_params_of`, `live_snapshot` including stopped-without-STOP-frame semantics), verifying zero clock reads, copy isolation, and thread safety under concurrent writes.
6. **Cross-suite determinism:** `tests` (26), `tests_durable` (40), `tests_profile` (21), and `tests_quote` all pass across 3 seeds (`0`, `1`, random) with `-s -S -B -P`.
