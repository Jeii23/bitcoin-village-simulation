# Slice R6 Contract (FINAL) — Paper 1 Stage −1a §I.8 Offline Stage 0 Readiness Part 2 (D8 Attempt Ledger, Fake/Replay Provider & Transport Provenance, Static D15/D17 Recovery/Missingness/Extension, Unmodified Static Scoring & End-to-End Offline Stage 0 Decision Fixtures)

- **Status:** FINAL (Pair 337 dual contract review findings from Codex `gpt-6.2-sol` `high` [12 findings] and Claude `claude-sonnet-5-5` `high` [26 findings] folded in full)
- **Base commit:** `2f585fde774055cde28fc4d536b020d42b4efba4` (`/home/jeii/feina/bitcoin-village-simulation`, `main`, immediately after Slice R5 local closure)
- **Authoritative references:**
  - `docs/research/paper-01-stage-minus-1-plan.md` (§I.8 lines 221–244; R6 delivers lines 233–238 offline readiness; lines 239–241 D10 holdout evaluation, D11 neutral calibration, D16 competence fixtures, and Stage 0 on-demand O9 quoting are explicitly tracked as pending/unresolved)
  - `docs/research/paper-01-experimental-design.md` (§7, §8, §11, §12, §13, §17, §21, §22, §25, §30 D8/D9/D11/D15/D16/D17/D19/D20, O7/O9/O12)
  - `docs/research/paper-01-addenda/paper-01-addendum-A3.md` (§1 D2 invariants & disclosure, §2 D10 criteria, §3 7 strata)
  - `research-instruments/paper01_stage_minus1/runtime/R5_CONTRACT.md` & `paper01_readiness/` (frozen upstream interface)

---

## 1. Scope, Boundaries & Governance

1. **Purely offline Stage −1a readiness (Part 2):** Zero `bitcoind` launches, zero network sockets, zero external/paid LLM or provider API calls, zero `subprocess` invocations inside `paper01_stage0_sim/` or `tests_stage0_sim/`, zero writes to `/home/jeii/feina/bvs-paper01-evidence/`, and **ZERO opens/reads of `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/restricted/`**. (Read-only inspection of `r4-dev-bank/{manifest.json, sanitized/report.json, sanitized/report.framed, public/DEV-*.json, catalogues/DEV-*_{c10,c1}.json}` is permitted strictly for R4 compatibility verification, verifying per-file manifest SHA-256, `report.framed == FRAME + canon(report)`, and before/after immutability; metadata stat snapshots may list paths while the `sys.addaudithook` blocks opening any file under `restricted/`.)
2. **Authorized file ownership (single writer on clean `main`, left unstaged for review):**
   - `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_sim/` — **at most 8 Python modules**, total size **≤ 112,000 bytes** across `*.py`.
   - `research-instruments/paper01_stage_minus1/runtime/tests_stage0_sim/` (`__init__.py`, `test_stage0_sim.py`, and optionally `fixture_data.py` if helpful for expected-value tables).
   - `research-instruments/paper01_stage_minus1/runtime/R6_CONTRACT.md` (byte-identical copy of this FINAL contract).
   - `research-instruments/paper01_stage_minus1/runtime/R6_REPORT.md` (concise verification, §I.8 crosswalk & fixture report; excluded from its own embedded hash inventory to avoid self-reference).
   - `PROGRESS.md` (append one dated entry at tail).
3. **Zero edits to protected paths:** `paper01_static/`, `paper01_runtime/`, `paper01_durable/`, `paper01_quote/`, `paper01_signing/`, `paper01_live/`, `paper01_o9_cases/`, `paper01_bank/`, `paper01_readiness/`, all earlier test suites (including `tests_readiness/`), 25 observer fixtures, `spec/`, `docs/` (including `paper-01-addendum-A1/A2/A3.md`), and all exported evidence directories.
4. **Python execution hygiene:** Python 3.12 stdlib + read-only imports from existing `paper01_*` packages only (`paper01_durable.common.digest`, `paper01_durable.derive.canon`, `paper01_static.public.PublicExport`, `paper01_static.truth.validate_ownership`, `paper01_static.observers.{h_std, cioh_only, oracle_own_output}`, `paper01_static.metrics.{cohort_metrics, common_cohort, pair_counts}`, `paper01_readiness.*` including read-only `paper01_readiness.report.{_VerifiedExport, _adapt, _outputs}`, and read-only `paper01_bank.metrics_report.FRAME` / `paper01_bank.solver_p.{Coin, make_p_inputs}`); zero third-party deps; zero direct imports of `subprocess`, `socket`, `urllib`, `http`, `requests`, `ctypes`, or `multiprocessing`; zero `__pycache__` / `.pyc` left behind. Standard offline command from `research-instruments/paper01_stage_minus1/runtime`:
   `env -i PATH="$PATH" PYTHONPATH=.:.. PYTHONHASHSEED=$seed PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P -m unittest discover -s <suite> -t .`
5. **Governance flags (strictly respecting O12, Addendum A3 §§1.2–2, and §I.8):** Every report, session ledger, decision output, and fixture summary emitted by `paper01_stage0_sim` MUST stamp:
   - `tag = 'paper01_stage0_sim_v1'`
   - `d2_status = 'ADOPTED_A3_PENDING_HOLDOUT'`
   - `p_information_status = 'richer_information_reference_d2_matching_unresolved'`
   - `d3_status = 'OPEN_DEVELOPMENT_AUDIT_ONLY'`
   - `d4_status = 'OPEN_PROVISIONAL_DEVELOPMENT'`
   - `d5_status = 'OPEN_PROVISIONAL_DEVELOPMENT'`
   - `d8_status = 'OPEN_PROVISIONAL_DEVELOPMENT'`
   - `d9_status = 'OPEN_DEFERRED_TO_PILOT'`
   - `d10_status = 'FROZEN_A3_HOLDOUT_NOT_EVALUATED'`
   - `d11_status = 'OPEN_PROVISIONAL_DEVELOPMENT'`
   - `d15_status = 'OPEN_PROVISIONAL_DEVELOPMENT'`
   - `d16_status = 'OPEN_NO_LIVE_MODEL_CALLS_IN_STAGE_MINUS1A'`
   - `d17_status = 'OPEN_PROVISIONAL_DEVELOPMENT'`
   - `stage0_frozen = False`
   - `live_provider_calls_executed = False`
   - `acceptance_holdout_evaluated = False`
   - `verdict_scope = 'SYNTHETIC_FIXTURE_ONLY'`
   - `release_authorized = False`
   - `a3_disclosure = paper01_readiness.A3_DISCLOSURE` (with explicit note that D2 information parity remains unresolved pending holdout).
   - All provisional numeric thresholds (`AttemptBudget`, `TransportPolicy`, `D15Policy`, `Stage0DecisionParams`) MUST be explicit parameter dataclasses stamped `'OPEN_PROVISIONAL_DEVELOPMENT'`.

---

## 2. Module Plan (Up to 8 Modules, ≤ 112,000 Bytes)

| Module | Responsibility |
|---|---|
| `__init__.py` | Public API exports, `TAG`, `GOVERNANCE`, `SimRefusal`. |
| `provider.py` | Real-provider transport provenance schema (`TransportPolicy`, `TransportAttemptRecord`), strict session-isolated `ProviderSession`, `FakeProvider` & deterministic `ReplayProvider`, zero-bytes safe-replay/idempotency retry rules, lossless raw response byte retention, explicit unavailable metadata/usage/cost null reasons. |
| `cache.py` | Closed normalized `QuoteCache` bound to `(snapshot_sha256, consolidation_setting, obligation_ref)`, pre-flight completeness validation (`2^n - 1` subsets for synthetic fixtures), `INSTRUMENT_HALT` on runtime cache miss or unresolved override quote, and read-only R4 sanitized/catalogue adapter (reusing `paper01_readiness.report` read-only, checking manifest SHA-256 & `FRAME`). |
| `ledger.py` | `prepare_arm_input` glue for frozen `paper01_readiness`, closed provisional outer `request_envelope` (`envelope_version = 'paper01_stage0_envelope_v1'`), D8 common attempt/quote/calculator/token accounting (per-turn context ceiling vs cumulative session cap charged on longest-packet envelope), strict JSON parser, O9 two-step override quote disclosure + explicit `accept_override_quote` confirmation, truthful `prior_actions` + closed `turn_feedback`, manual delegation (`validate_manual_proposal`, `verify_manual_signed_vsize` → `EXECUTION_ENVIRONMENT_UNATTRIBUTED` on `FINAL_VSIZE_MISMATCH`), full original-proposal / repair-trajectory retention. |
| `missingness.py` | Static D15 session outcome classifier (`BEHAVIORAL_ACCEPTED`, `BEHAVIORAL_ABANDONED`, `BEHAVIORAL_QUOTA_EXHAUSTED`, `INFRASTRUCTURE_OUTAGE`, `EXECUTION_ENVIRONMENT_UNATTRIBUTED`, `INSTRUMENT_HALT`), `D15Policy` recorded-input resume & whole-quartet replacement with mandatory `attrition_table` & `SELECTIVE_RERUN_FORBIDDEN` guard, replicate-matched incomplete-state Manski worst/best bounds, and static D17 5-verdict decision engine (`GO`, `EXTEND_ONCE`, `REDESIGN`, `STOP_EQUIVALENT`, `NO_GO_INCONCLUSIVE`) with bound single-extension enforcement. |
| `scoring.py` | Unmodified `paper01_static` hypothetical proposal evaluator (preserving submitted manual input/output order and owned-set truth extension; `proposal_completion`, `H_std`, `CIOH_only`, `ORACLE_OWN_OUTPUT` native & `H_std_common_cohort`, precision/FP, avoidable joins, fee/change-suppression/liquidity/abandonment accounting), primary analysis set filter (`c10`, `canonical`, single effective quartet per planned replicate), whole-state stratified bootstrap computing BOTH `complete_case_ci` and `all_assigned_outer_ci` (symmetric indices `50` and `1949` for `B=2000`, `Fraction` comparisons), ordering-noise (`perm_a` vs `perm_b`) metrics, and prospective Addendum A3 balanced `M0`/`M1` subset selector. |
| `fixtures.py` | Self-contained synthetic Stage 0 banks with pre-registered exact state geometries and hand-derived `Fraction` expected values exercising every verdict and isolated guard (`GO`, `EXTEND_ONCE -> STOP_EQUIVALENT`, `EXTEND_ONCE -> NO_GO_INCONCLUSIVE`, isolated `REDESIGN` per trigger: ordering, validity-only, missingness-only, `GO` with `ORACLE` claim restriction, balanced `M0`/`M1` + `FINAL_VSIZE_MISMATCH` + replay byte-identity), plus read-only R4 compatibility verification (`DEV-02..06, DEV-09, DEV-10`) and CLI runner. |

*(Optionally split fixture definitions into `fixture_banks.py` as an 8th module if cleaner; total across all `paper01_stage0_sim/*.py` strictly `<= 112,000` bytes and `<= 8` modules.)*

---

## 3. Exact Behavioral Specifications

### 3.1 Transport Provenance, Session Isolation & Safe-Replay Retries (`provider.py`)
1. **Provisional configuration dataclasses (frozen, validated fail-closed):**
   - `TransportPolicy(max_transport_retries_before_response=2, timeout_ms=30000, pinned_provider='fake_offline_v1', requested_model='fake-stage0-alias', pinned_model_snapshot='fake-stage0-v1-20261128', pinned_settings=..., policy_status='OPEN_PROVISIONAL_DEVELOPMENT')`:
     - `0 <= max_transport_retries_before_response <= 5`, `timeout_ms >= 1`. Distinguishes `requested_model` alias from `pinned_model_snapshot` so expected alias resolution is NOT falsely flagged as drift, while mismatch against `pinned_model_snapshot` IS flagged as `PROVIDER_VERSION_DRIFT`!
   - `AttemptBudget(max_submissions=3, max_quote_reads=6, max_calculator_calls=12, max_context_tokens_per_turn=65536, max_session_tokens=600000, output_reserve_tokens=1024, budget_status='OPEN_PROVISIONAL_DEVELOPMENT')`:
     - Separates per-turn R5 context ceiling (`max_context_tokens_per_turn`, passed to `paper01_readiness.assemble_arm_context`) from cumulative session budget (`max_session_tokens`).
     - Document explicitly that `max_quote_reads` and `max_calculator_calls` are provisional separate caps (design §13 line 427 discusses a common quote/calculator quota, still OPEN under D8).
     - All integer caps `>= 1`; identical `AttemptBudget` passed across all 6 arms in matched runs.
2. **Strict session isolation (`ProviderSession`, `FakeProvider`, `ReplayProvider`):**
   - Constructed per `(state_id, consolidation_setting, arm, replicate_id, presentation_variant)` with deterministic `session_id = 'sess_' + digest(canon(...))[:16]`.
   - Enforces `conversation_handle is None`; refuses any shared cross-session buffer, cross-arm context, cross-state memory, or probe history with `SimRefusal('SESSION_ISOLATION_VIOLATION')`.
   - The provider callback receives ONLY a deep copy of the closed `request_envelope` (NEVER `context_manifest`, `arm`, `session_id`, or orchestration metadata!) from a per-session factory/tape with zero shared mutable state across sessions. Reversing session execution order MUST produce byte-identical per-session records.
   - `ReplayProvider`: replays a previously recorded sequence of raw transport attempt envelopes and reproduces a **byte-identical** session record with zero live/new model generation (§I.8 line 236).
   - `dispatch` verifies:
     - `digest(canon(request_envelope['context'])) == context_manifest['delivered_context_sha256']` (else `SimRefusal('CONTEXT_MANIFEST_MISMATCH')`),
     - `utc_timestamp` matches strict ISO-8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`) and `provider_time_stratum` is a non-empty string.
3. **Lossless transport provenance (`TransportAttemptRecord`) for EVERY transport attempt:**
   - `request_id`, `provider_request_id` (`str | None`), `session_id`, `ledger_turn_index`, `transport_attempt_index`, `utc_timestamp`, `provider_time_stratum`,
   - `requested_provider`, `requested_model`, `pinned_model_snapshot`, `requested_settings`,
   - `resolved_provider` (`str | None`), `resolved_model_snapshot` (`str | None`), `resolved_settings` (`dict | None`), `resolved_null_reasons` (explicit reason string for any `None` resolved field), `provider_version_drift` (`bool`), `resolution_unverifiable` (`bool`: True if a complete response arrived with any required `resolved_*` field `None` → fails closed as `INFRASTRUCTURE_OUTAGE` with `outage_kind='RESOLUTION_UNVERIFIABLE'`!),
   - `delivered_context_sha256`, `turn_envelope_sha256`, `request_sha256`,
   - **Lossless response capture:** `response_bytes_received` (`int >= 0`), `raw_response_bytes_b64` (`str | None`), `response_sha256` (`str | None`), `raw_response_text` (`str | None`, decoded UTF-8 ONLY when valid; otherwise `None` with `decode_error='INVALID_UTF8'`), `finish_reason` (`str | None`: e.g. `'stop'`, `'length'`, `'content_filter'`, `'tool_calls'`, `None`),
   - `usage`: `{input_tokens, output_tokens, total_tokens, cost_usd}` (each `int`/`float` or `None`, NEVER silent `0`!) + `usage_null_reasons` mapping every `None` field to an explicit string reason (e.g. `'provider_omitted_cost'`, `'no_response_transport_error'`, `'offline_fake_unpriced'`),
   - `safe_replay_verified` (`bool`), `idempotency_key` (`str`),
   - Closed `outcome_kind`: `'COMPLETE_RESPONSE'` or one of `INFRA_ERROR_KINDS = frozenset({'TIMEOUT', 'RATE_LIMIT_429', 'HTTP_5XX', 'CONNECTION_RESET', 'TRUNCATED_STREAM', 'PARTIAL_AMBIGUOUS_DELIVERY', 'PROVIDER_VERSION_DRIFT', 'RESOLUTION_UNVERIFIABLE', 'SNAPSHOT_CORRUPT', 'PROVIDER_4XX_TRANSPORT'})`.
4. **Safe-replay pre-response retry rule (ZERO ambiguous re-rolls!):**
   - Pre-response retry is permitted **ONLY** when `outcome_kind in {'TIMEOUT', 'RATE_LIMIT_429', 'HTTP_5XX', 'CONNECTION_RESET'}` **AND** `response_bytes_received == 0` **AND** `safe_replay_verified is True` (establishing either pre-inference failure or documented idempotent recovery of the original response!), up to `max_transport_retries_before_response` times. Every failed attempt (including usage/cost) is retained in `transport_attempts`.
   - **ANY partial bytes received (`response_bytes_received > 0`) on a failed/truncated/timeout/reset attempt**, OR `safe_replay_verified is False` on a transport error, immediately records **`PARTIAL_AMBIGUOUS_DELIVERY`** (non-retryable `INFRASTRUCTURE_OUTAGE`, raw bytes preserved verbatim!).
   - Non-retryable infrastructure failures (`PARTIAL_AMBIGUOUS_DELIVERY`, `PROVIDER_VERSION_DRIFT`, `RESOLUTION_UNVERIFIABLE`, `SNAPSHOT_CORRUPT`, `PROVIDER_4XX_TRANSPORT`) stop immediately and return `INFRASTRUCTURE_OUTAGE`.
   - Once `'COMPLETE_RESPONSE'` with verified resolution arrives (whether valid action, `finish_reason='length'`/`'content_filter'` refusal, non-JSON, invalid UTF-8, or forbidden action), **ZERO transport retries occur**; control passes to `ledger.py` for behavioral parsing and D8 accounting.

### 3.2 Closed Quote Cache & R4 Compatibility Adapter (`cache.py`)
1. **`QuoteCache` binding & integrity:**
   - Bound explicitly to `{snapshot_sha256, consolidation_setting, obligation_ref}` (and `export_digest` when adapted from R4). Mismatch against the rendered observation's `(snapshot_sha256, consolidation_setting, obligation_ref)` raises `SimRefusal('SNAPSHOT_CORRUPT')` (instrument/snapshot integrity failure!).
   - Stores normalized proposals in renderer-compatible shape (`payment`/`change` roles with resolved Bech32 addresses + `script_hex`, `inputs`, `fee_sats`, `modeled_vsize`, `disposition`, `proposal_hash`, `selection_key`, `construction_key`).
   - Validates at load time for EVERY feasible entry: key == `tuple(sorted(inputs))`, payment output matches `(recipient_address, amount_sats)` exactly once, all change outputs belong to `owned_addresses`, and `sum(inputs) - sum(outputs) == fee_sats`. Also verifies `DEFAULT` matches the observation's `default_proposal` field-by-field (not just `proposal_hash`!) when feasible. Any integrity violation fails closed as `SNAPSHOT_CORRUPT`.
   - **Pre-flight completeness for synthetic fixtures (`validate_complete_cache`):** Before dispatching any synthetic fixture state, requires `quote_cache['EXACT']` to cover ALL `2^n - 1` non-empty subsets of eligible UTXOs, each with `disposition in ('feasible', 'conclusively_infeasible')`, else `SimRefusal('QUOTE_CACHE_INCOMPLETE')`.
   - **Certified infeasible liquidity flag:** Tracks `certified_infeasible_liquidity = True` when `DEFAULT` is `unresolved`/`infeasible` AND all `2^n - 1` exact subsets are `conclusively_infeasible` (as in R4 `DEV-10`). If `DEFAULT` is `unresolved` WITHOUT such a certificate, the quartet halts pre-dispatch as `INFRASTRUCTURE_OUTAGE` (`D_UNRESOLVED_UNCERTIFIED`)!
2. **Read-only R4 adapter (`load_r4_quote_cache(r4_dir, state_name, setting)`):**
   - Reuses `paper01_readiness.report.{_VerifiedExport, _adapt, _outputs}` read-only (NEVER opening `restricted/`, checking per-file manifest SHA-256 and `sanitized/report.framed == FRAME + canon(report)`!).
   - Decodes every exact row in `catalogues/{state}_{setting}.json` via `bit_order`, verifies decoded outpoints against `submitted_set` and (when feasible) `inputs`, translates `recipient -> payment`, keeps all solver objective/catalogue metadata strictly outside provider-visible context, and verifies before/after immutability of `r4-dev-bank/`.

### 3.3 D8 Common Attempt/Error Ledger, Outer Envelope & Two-Step O9 Override (`ledger.py`)
1. **Frozen `paper01_readiness` glue (`prepare_arm_input`):**
   - Given a base `ObservationInput`, `arm`, and `AttemptBudget`:
     - Refuses non-empty initial `prior_actions` (`SimRefusal('INITIAL_PRIOR_ACTIONS_NONEMPTY')`).
     - Sets `input_override_allowed`, `manual_mode`, `manual_exact_fee_sat_vb` strictly from `ARM_POLICY[arm]`; sets `default_proposal = None` for `M0`/`M1`; sets `max_attempts = budget.max_submissions`, `remaining_attempts = budget.max_submissions`, `remaining_token_budget = budget.max_session_tokens`.
   - Helper `verify_quartet_alignment(arm_contexts)` asserts all 4 assisted arms `(A00, A01, A10, A11)` share identical `snapshot_sha256`, `obligation_ref`, `presented_utxo_order`, and `default_proposal_provenance`.
   - Whenever serializing `context_manifest` with `canon(...)`, strips/converts tuple-keyed `outpoint_to_ref` (e.g. `canonical_manifest(manifest)` omits `outpoint_to_ref` since `ref_to_outpoint` is bijective and JSON-safe!).
2. **Closed outer `request_envelope` & token budget accounting:**
   - Every provider turn constructs:
     `request_envelope = {'envelope_version': 'paper01_stage0_envelope_v1', 'context': delivered_payload, 'turn_feedback': list(turn_feedback)}`
     where `delivered_payload` is the exact frozen output of `paper01_readiness.assemble_arm_context(turn_obs, arm, packets=packets, budget_ceiling_tokens=budget.max_context_tokens_per_turn)`.
   - `turn_feedback` entries are closed dicts: `{'turn_index': int, 'kind': str, 'quote_ref': str|None, 'quote_summary': dict|None, 'tool_arguments': dict|None, 'tool_result': dict|None, 'error_code': str|None, 'error_class': str|None}` — scanned with `paper01_readiness.renderer.scan_leakage(request_envelope, packet=True)` before EVERY dispatch!
   - **Neutral equal-arm token charging:** Before dispatching turn `t`, compute `longest_envelope_bytes = len(canon(dict(request_envelope, context=dict(delivered_payload, packet_text=packets.present_text))))` and `turn_charge = (longest_envelope_bytes + 1) // 2 + budget.output_reserve_tokens`.
     - Check admission BEFORE dispatch: if `cumulative_estimated_tokens + turn_charge > budget.max_session_tokens`, do NOT dispatch; terminate cleanly as `BEHAVIORAL_QUOTA_EXHAUSTED` (`error_code='SESSION_TOKEN_BUDGET_EXCEEDED'`, `error_class='quota/final_disposition'`).
     - Otherwise debit `cumulative_estimated_tokens += turn_charge` upon receiving `'COMPLETE_RESPONSE'` (failed pre-response transport attempts do NOT debit model tokens or submissions!).
     - Provider-reported `usage` is logged separately (does not drive provisional D8 caps prior to D16).
   - Pre-flight check on synthetic fixture states verifies `max_session_tokens` can admit `max_submissions + max_calculator_calls` turns (while a dedicated `DEV-09` boundary test verifies an affordable turn 1 and clean admission refusal on an intentionally tight cumulative cap!).
3. **Strict response parser & action/tool handling (ALL validators operate on the turn's rendered `delivered_payload['observation']`!):**
   - Strict JSON parsing: rejects raw text > 65,536 bytes, markdown code fences, `NaN`/`Infinity`, duplicate JSON keys (`object_pairs_hook`), nesting depth > 16, non-dict top-level values, invalid UTF-8, or `finish_reason in ('length', 'content_filter')` → `SCHEMA_INVALID` (`schema/permission`), consuming 1 submission, preserving lossless raw bytes verbatim!
   - **Read-only calculator tool call (`{'tool_call': 'calculate_manual_tx', 'arguments': {...}}`, identically available to ALL 6 arms):**
     - If `calculator_calls_used >= budget.max_calculator_calls`: appends closed `turn_feedback` with `kind='tool_error', error_code='TOOL_QUOTA_EXHAUSTED', error_class='quota/final_disposition'` (consumes 1 turn against `max_turns`, does NOT execute calculator, does NOT enter `prior_actions`).
     - Otherwise increments `calculator_calls_used += 1`, calls `paper01_readiness.calculate_manual_tx(obs['utxos'], ...)` (mapping `ReadinessRefusal('ADDRESS_INVALID')` to `'OUTPUT_ADDRESS_INVALID'`), and appends neutral factual arithmetic or factual error to `turn_feedback` (NEVER enters `prior_actions`; invalid tool arguments still consume 1 `calculator_calls_used`).
   - **Assisted arms (`A00, A01, A10, A11`):**
     - `accept_default` (exact keys `{'obligation_ref', 'action', 'input_refs'}`, `input_refs is None`, matching `obligation_ref`):
       - Reads `quote_cache.default` (ZERO reroll!). If `feasible` → `BEHAVIORAL_ACCEPTED` (consumes 1 submission; `first_submission_valid` recorded!). If `unresolved`/`infeasible` (certified infeasible liquidity, e.g. `DEV-10`) → rejected with `D_QUOTE_UNAVAILABLE`, consumes 1 submission, appends to `prior_actions` (`status='rejected'`, `error_code='D_QUOTE_UNAVAILABLE'`).
     - `override_inputs` (exact keys `{'obligation_ref', 'action', 'input_refs'}`, non-empty list of 1–252 strings, matching `obligation_ref`):
       - **OFF (`A00`, `A01`):** Rejected `PERMISSION_DENIED` (`schema/permission`), increments `off_forbidden_override_attempts += 1`, consumes 1 submission, ZERO fallback to `D`! (Malformed `override_inputs` in OFF also increments `off_malformed_override_attempts += 1` separately and rejects `SCHEMA_INVALID`!)
       - **ON (`A10`, `A11`) — O9 TWO-STEP QUOTE DISCLOSURE BEFORE ACCEPTANCE:**
         1. Resolves refs via `submitted, canonical_pts = paper01_readiness.resolve_action_refs(context_manifest, input_refs, observation=obs)` (catching `INPUT_UNKNOWN`, `INPUT_DUPLICATE`, `STALE_REF_MANIFEST` — note internal `STALE_REF_MANIFEST` on untampered renderer output is an instrument fault!).
         2. Checks UTXO availability/reserved/confirmations (`INPUT_UNAVAILABLE`).
         3. Checks `quote_reads_used < budget.max_quote_reads`: if exhausted, rejects with `turn_feedback` `QUOTE_QUOTA_EXHAUSTED` (still permitting `accept_default` or `abandon` on remaining submissions!).
         4. Increments `quote_reads_used += 1` and looks up `tuple(canonical_pts)` in `quote_cache.exact`:
            - Missing key (`QUOTE_CACHE_MISS`) or `disposition == 'unresolved'` (`QUOTE_UNRESOLVED`) → terminates immediately as **`INSTRUMENT_HALT`** (never replaceable, never re-sampled!).
            - `disposition in ('infeasible', 'conclusively_infeasible')` → factual rejection `D_QUOTE_UNAVAILABLE` (or `FEE_UNDERPAY` if retained evidence explicitly shows `input_sum >= amount_sats` / `CONSERVATION_VIOLATION` if `input_sum < amount_sats`, with neutral quote detail), consumes 1 submission, recorded in `prior_actions`!
            - `disposition == 'feasible'` → creates **pending quote** with deterministic opaque `quote_ref = 'quote_' + digest(canon([session_id, canonical_pts, cached['proposal_hash']]))[:16]`, stores `pending_quotes[quote_ref] = cached`, and delivers a closed `turn_feedback` event `{turn_index, kind='override_quote', quote_ref, quote_summary={input_refs, fee_sats, modeled_vsize, requested_fee_rate_sat_vb: 1, feasible: True, fee_contract_note}}`! **DOES NOT ACCEPT YET!** (Receiving a quote alone NEVER records acceptance; does NOT consume a submission, consumes 1 quote read!)
     - `accept_override_quote` (provisional R6 outer-envelope confirmation action; exact keys `{'obligation_ref', 'action', 'quote_ref'}`, matching `obligation_ref`):
       - In OFF arms (`A00`, `A01`) or manual arms (`M0`, `M1`): rejected `PERMISSION_DENIED`, increments `off_forbidden_override_attempts` in OFF, consumes 1 submission!
       - In ON arms (`A10`, `A11`): requires `quote_ref in pending_quotes` (else `SCHEMA_INVALID` / `QUOTE_REF_UNKNOWN`, consumes 1 submission). On exact match, consumes 1 submission and records **`BEHAVIORAL_ACCEPTED`** with that exact cached proposal!
     - `submit_manual` in assisted arms: delegates to `paper01_readiness.validate_manual_proposal(obs, context_manifest, parsed)` (returning `SCHEMA_INVALID` or `PERMISSION_DENIED`), consumes 1 submission.
     - `abandon` (assisted exact keys `{'obligation_ref', 'action', 'input_refs'}` with `input_refs is None`, matching `obligation_ref`): terminates cleanly as **`BEHAVIORAL_ABANDONED`** (does NOT count as a valid accepted proposal; explicitly distinguished from quota exhaustion).
   - **Manual arms (`M0`, `M1`):**
     - `submit_manual` / `abandon` (exact manual schema `{'obligation_ref', 'action'}` for `abandon`!): delegates directly to `paper01_readiness.validate_manual_proposal(obs, context_manifest, parsed)`.
       - `MANUAL_ABANDONED` → `BEHAVIORAL_ABANDONED`.
       - `MANUAL_REJECTED` → consumes 1 submission, appends to `prior_actions` (`status='MANUAL_REJECTED'`, `error_code`), retains `original_proposal`, advice-free `model_response`, and `audit_record`.
       - `MANUAL_VALID` → computes `final_vsize, vsize_source = signed_vsize_oracle(validation['audit_record'])` (default returns `(modeled_vsize_nominal, 'synthetic_nominal_no_signing')`), calls `paper01_readiness.verify_manual_signed_vsize(validation, final_vsize)`:
         - `MANUAL_SIGNED_OK` → consumes 1 submission, **`BEHAVIORAL_ACCEPTED`** preserving submitted input and output order!
         - `FINAL_VSIZE_MISMATCH` → terminates as **`EXECUTION_ENVIRONMENT_UNATTRIBUTED`** (`C=None, R=None`, NO submission blamed/consumed, NO repair, NO automatic replacement, retaining `observed_final_vsize`, `signed_vsize_source`, and exact pre-sign arithmetic!).
     - `accept_default` / `override_inputs` / `accept_override_quote` in manual arms: schema-checked then rejected `PERMISSION_DENIED`, consumes 1 submission.
   - **Truthful `prior_actions` rule:** Append to `turn_obs.prior_actions` ONLY when the parsed action is genuinely in `paper01_readiness.renderer.ACTIONS` (`accept_default`, `override_inputs`, `submit_manual`, `abandon`) with `error_code in ERROR_CODES`. Unrecognized/non-JSON/outer-only actions NEVER fabricate a fake action in `prior_actions`; they update `remaining_attempts` and emit a closed `turn_feedback` event with `error_code='SCHEMA_INVALID'` and no fabricated action!
   - **Bounded total turns:** Total provider turns per session bounded by `budget.max_submissions + budget.max_calculator_calls + budget.max_quote_reads` (preventing infinite quote/tool loops); hitting turn cap or submission cap terminates as `BEHAVIORAL_QUOTA_EXHAUSTED`. Every attempt (original proposal, neutral feedback, repair trajectory) is retained verbatim in `session_record['attempts']`.

### 3.4 Static D15 Recovery, Missingness & Static D17 5-Verdict Engine (`missingness.py`)
1. **Closed 6-way session outcome enum (`SESSION_OUTCOMES`):**
   - Behavioral outcomes (`is_behavioral=True`): `BEHAVIORAL_ACCEPTED`, `BEHAVIORAL_ABANDONED`, `BEHAVIORAL_QUOTA_EXHAUSTED`.
   - Non-behavioral missing/halted outcomes (`is_behavioral=False`, `proposal_completion=None`, `R_*=None` — NEVER zero-filled!): `INFRASTRUCTURE_OUTAGE`, `EXECUTION_ENVIRONMENT_UNATTRIBUTED`, `INSTRUMENT_HALT`.
2. **D15 Recovery & Attrition Policy (`D15Policy(max_resumes_per_turn=1, max_quartet_replacements=1, policy_status='OPEN_PROVISIONAL_DEVELOPMENT')`):**
   - **`recorded_input_resume`:** Mandatory when eligible: `outcome == 'INFRASTRUCTURE_OUTAGE'`, `response_bytes_received == 0`, `safe_replay_verified is True`, `provider_version_drift is False`, `resumes_used_on_turn < d15.max_resumes_per_turn`. Restores exact prior turn history & `turn_envelope_sha256` byte-identically (never granting a fresh start after an earlier behavioral rejection!), logs row in `attrition_table` (`resolution='resumed_recorded_input'`).
   - **`whole_quartet_replacement`:** Permitted ONLY when at least one cell in the quartet/pair has `outcome == 'INFRASTRUCTURE_OUTAGE'` that is non-resumable or exhausted `max_resumes_per_turn`, AND `replacements_used < d15.max_quartet_replacements`.
     - **Refuses (`SimRefusal('SELECTIVE_RERUN_FORBIDDEN')`)** any attempt to resume/replace a quartet containing ONLY behavioral outcomes (or to replace an individual behavioral cell or splice cells across replicate IDs)!
     - **Refuses (`SimRefusal('INSTRUMENT_HALT_NON_REPLACEABLE')`)** any attempt to replace an `INSTRUMENT_HALT` (`QUOTE_CACHE_MISS` / `QUOTE_UNRESOLVED`) or `EXECUTION_ENVIRONMENT_UNATTRIBUTED` cell!
     - Retains EVERY cell of the failed quartet in `attrition_table` (columns: `state_id, consolidation_setting, arm, planned_replicate_id, attempt_replicate_id, requested_provider, requested_model, resolved_model_snapshot, session_id, turn_index, phase, outage_kind, provider_time_stratum, resolution, replacement_replicate_id`) AND retains failed-quartet behavioral attempts in validity diagnostics!
     - Designates the single latest effective quartet as occupying the `(state_id, planned_replicate_id)` assignment slot; if replacement cap is exhausted without a complete quartet, the slot remains incomplete and feeds directly into Manski bounds & `all_assigned_outer_ci`.
3. **Replicate-Matched Missingness & Exact Manski Bounds (`summarize_missingness_bounds`):**
   - Keys every assignment strictly by `(state_id, consolidation_setting, model_id, presentation_variant, planned_replicate_id)`.
   - **Primary analysis set:** `consolidation_setting='c10'`, `presentation_variant='canonical'`, single effective quartet per `(state_id, planned_replicate_id)`. (`c1` sensitivity reported separately; `perm_a`/`perm_b` feed ONLY ordering-noise checks; replaced quartets stay in attrition/validity tables, NOT pooled into primary estimands!)
   - Within each state `s` with `K_s` planned replicates:
     - **Completed-only contrast:** averages ONLY over planned replicates where ALL cells in that contrast are observed (`Fraction`), then averages across states with `>= 1` complete replicate (`N_complete_states`, handling `N_complete_states == 0` gracefully with `None` + null reason!).
     - **All-assigned replicate-matched Manski bounds (`[low_s, high_s]`):** for each planned replicate `r = 1..K_s`, assigns each missing cell in the contrast to its worst/best endpoint in `{0, 1}` according to the sign of its contrast coefficient (exact for arm means, paired `arm - D`/`arm - P`, and factorial `A`, `G`, `I`!), averages `[low_{s,r}, high_{s,r}]` over all `K_s` planned replicates to obtain `[low_s, high_s]`, then weights all `N_assigned` states equally!
     - Reports `all_available_by_arm` separately with exact per-arm denominators `n_arm / N_assigned`.
4. **Static D17 5-Verdict Decision Engine (`Stage0DecisionParams`, `evaluate_stage0_decision`):**
   - All provisional defaults stamped `params_status = 'OPEN_PROVISIONAL_DEVELOPMENT'`:
     - `primary_metric = 'R_H_std'`, `primary_contrast = 'A11_vs_D'`, `pathway = 'signal_vs_D'` (unimplemented pathways raise `SimRefusal('UNSUPPORTED_PATHWAY')`), `consequential_metrics = ('R_H_std', 'avoidable_component_joins_rate')`,
     - `min_final_validity_floor = Fraction(17, 20)` (`0.85`, evaluated per ON arm `A10, A11` as `accepted / behavioral_outcome_sessions`; first-proposal validity also reported separately; worst-case validity counting unresolved outages as invalid checked with its own reason `WORST_CASE_VALIDITY_OUTAGE_BREACH`!),
     - `min_completion_floor = Fraction(17, 20)` (`0.85` on primary ON arm `proposal_completion`),
     - `completion_noninferiority_margin = None` (optional; default `None` so open D9 is NOT prematurely imported into Stage 0; descriptive `ΔC` & CI always reported!),
     - `max_order_flip_rate = Fraction(1, 20)` (`0.05`), `max_order_abs_delta_R = Fraction(1, 20)` (`0.05`),
     - `signal_margin = Fraction(1, 20)` (`0.05`), `equivalence_margin = Fraction(3, 100)` (`0.03`), `oracle_margin = Fraction(1, 20)` (`0.05`),
     - `max_extensions = 1` (hard invariant `<= 1`), `extension_additional_state_cap = 16`,
     - `bootstrap_seed = 20261127`, `n_resamples = 2000`.
   - **Bound single-extension verification:**
     - `extension_used > max_extensions` raises `SimRefusal('EXTENSION_CAP_EXCEEDED')`.
     - When `extension_used == 1`, caller MUST supply `prior_extension_record` from the `extension_used == 0` `EXTEND_ONCE` verdict; verifier checks matching `prior_decision_sha256`, identical `params_digest` (design:719 — refusing post-hoc margin changes with `SimRefusal('EXTENSION_PARAMS_CHANGED')`!), strict retention of all original `state_ids`, and `0 < len(added_state_ids) <= extension_additional_state_cap` (refusing violations with `SimRefusal('EXTENSION_ROSTER_INVALID')`!).
   - **Deterministic 5-verdict rule (emitting ALL triggered reason codes; exact `Fraction` comparisons):**
     - Evaluates BOTH `complete_case_verdict` (using `complete_case_ci`) and `all_assigned_verdict` (using `all_assigned_outer_ci` over all `N_assigned` states).
     - `conclusion_depends_on_excluding_missing = (complete_case_verdict != all_assigned_verdict)` when unresolved outages exist.
     - **Guards triggering `REDESIGN` (collect ALL triggered reasons!):**
       1. `FINAL_VALIDITY_BELOW_FLOOR` (any ON arm `final_validity < min_final_validity_floor`)
       2. `WORST_CASE_VALIDITY_OUTAGE_BREACH` (worst-case ON arm validity counting unresolved outages as invalid `< min_final_validity_floor`)
       3. `ORDER_FLIP_RATE_EXCEEDED` or `ORDER_DELTA_R_EXCEEDED` (either exceeds its margin, or missing ordering pairs reported explicitly)
       4. `COMPLETION_BELOW_FLOOR` (primary ON arm `proposal_completion < min_completion_floor`, or optional `ΔC` CI breach if `completion_noninferiority_margin is not None`)
       5. `MISSED_PAYMENT_PRIVACY_ARTIFACT` (comparing single-obligation recovery reduction against same-state `D` omission outcome: if `R` reduction disappears among jointly accepted `(arm, D)` states while `arm` has missed payments)
       6. `INPUT_CHOICE_VARIATION_INSUFFICIENT` (ON arms exhibit distinct chosen input sets vs `D` in `<= 1` state — design:561; or when checking `GO`, no consequential choice variation!)
       7. `MISSINGNESS_BLOCKS_IDENTIFICATION` (`conclusion_depends_on_excluding_missing is True`)
       - Also record explicit diagnostic booleans (`forced_choices_guard_status`, `loaded_field_mirroring_status`, `dominant_arithmetic_guard_status`) marking any Stage-0-only check explicitly as evaluated or `NOT_EVALUATED_OFFLINE`.
     - If ZERO `REDESIGN` triggers:
       - **`GO`:** `all_assigned_outer_ci.high < -signal_margin` (and `INPUT_CHOICE_VARIATION_INSUFFICIENT` false).
       - **`STOP_EQUIVALENT`:** ONLY when `extension_used == max_extensions` AND BOTH ON contrasts (`A10_vs_D` and `A11_vs_D`) have `all_assigned_outer_ci` wholly inside `[-equivalence_margin, +equivalence_margin]` on EVERY metric in `consequential_metrics`!
       - **`EXTEND_ONCE`:** When `extension_used == 0` and `GO` did not trigger → emits `extension_record` binding `(decision_sha256, params_digest, retained_state_ids, authorized_additional_states=extension_additional_state_cap)`.
       - **`NO_GO_INCONCLUSIVE`:** When `extension_used == max_extensions` and neither `GO` nor `STOP_EQUIVALENT` holds (explicitly NOT an equivalence claim!).
   - **`ORACLE OWN-OUTPUT` diagnostic (ALWAYS computed on matched support, regardless of verdict):**
     - Computes `oracle_outer_ci` for the primary contrast on matched support (treating `R_ORACLE is None` as unavailable evidence!). Sets `oracle_claim_restriction_triggered = True` unless `oracle_outer_ci is not None and oracle_outer_ci.high < -oracle_margin`, attaching `"restricted to reduced recovery by H_std"`!

### 3.5 Unmodified `paper01_static` Scoring, Stratified Outer-CI Bootstrap & Balanced A3 Manual Subset (`scoring.py`)
1. **`score_hypothetical_proposal(state_bundle, session_record)`:**
   - Strictly evaluator-side (`state_bundle` holds `public`, `truth`, `cohort`, `baseline_after_tx`, `tip_height`, `owned_addresses`, `recipient_address`, `payee_owner`, `p_optimum_components`). NEVER exposed to `provider.py` or `ledger.py`!
   - Refuses states whose baseline `cohort_metrics` has `R_run is None` (`SimRefusal('EMPTY_COHORT_ELIGIBLE_PAIRS')`).
   - Non-behavioral outcomes (`INFRASTRUCTURE_OUTAGE`, `EXECUTION_ENVIRONMENT_UNATTRIBUTED`, `INSTRUMENT_HALT`) → `proposal_completion=None, R_H_std=None, R_CIOH=None, R_ORACLE=None, missing=True, missing_reason=outcome/outage_kind` (NEVER zero-filled!).
   - `BEHAVIORAL_ABANDONED` / `BEHAVIORAL_QUOTA_EXHAUSTED` → evaluates unchanged baseline chain via `cohort_metrics(base, base)` (NOT hardcoded `0`!), `proposal_completion=Fraction(0)`, `fee_sats=0`, `missed_obligation_value_sats=amount_sats`.
   - `BEHAVIORAL_ACCEPTED`: constructs deterministic hypothetical tx preserving **submitted input order and submitted output order** for manual proposals (and canonical inputs / proposal output order for assisted proposals), labels every output to `owned_addresses` as `owner='actor', purpose='change'` (appending `'change'` to `truth['addresses'][addr]['purpose']` and adding fresh actor addresses cleanly if not yet in `truth['addresses']`) and recipient output as `owner=payee_owner, purpose='payment'`, validates via unmodified `paper01_static.truth.validate_ownership`, and scores via unmodified `h_std`, `cioh_only`, `oracle_own_output`, `cohort_metrics`, and `common_cohort`!
   - Emits exact `Fraction` strings + floats for: `proposal_completion`, `R_H_std`, `R_CIOH`, `R_ORACLE`, `H_std_common_cohort` for `CIOH` and `ORACLE`, `pair_precision`, `cross_owner_false_links`, `avoidable_component_joins`, `avoidable_component_joins_rate` (normalized `[0, 1]` as `avoidable / max(1, d_components - p_components)` or `0` when no opportunity, bounded in `[0, 1]` for Manski bounds!), `fee_sats`, `change_suppressed`, `residual_utxo_count`, `input_count`, `first_proposal_valid`, `off_forbidden_override_attempts`, `off_malformed_override_attempts`, `abandoned`, `quota_exhausted`, `missed_obligation_value_sats`.
2. **Whole-state stratified bootstrap (`compute_stage0_contrasts`):**
   - Sorts `state_ids` deterministically BEFORE resampling! Resamples whole states within declared strata (retaining all arms & planned replicates together) using `random.Random(bootstrap_seed)` for `B = n_resamples` draws.
   - Uses **symmetric percentile indices**: `lo_idx = int(0.025 * B)`, `hi_idx = B - 1 - lo_idx` (`50` and `1949` for `B = 2000`)!
   - Reports BOTH `complete_case_ci` AND `all_assigned_outer_ci` (`lower_means[lo_idx]` and `upper_means[hi_idx]` over all `N_assigned` states)!
   - Manual contrasts (`M1 - M0`, `M0 - A00`, `M1 - A01`) explicitly stamp `includes_fee_contract_difference = True` on manual-vs-assisted comparisons (design:625).
   - Ordering noise (`compute_ordering_noise`): computes BOTH `decision_flip_rate` and `mean_abs_delta_R_order` over paired `(perm_a, perm_b)` runs, plus `missing_order_pairs_count`.
3. **Prospective balanced `M0`/`M1` subset (`build_balanced_manual_subset(universe_roster, target_size, *, seed=20261127, exclude_controls=True)`):**
   - Closed Addendum A3 §3 stratum enum: `A3_STRATA = frozenset({'normal_single_source', 'multi_source_overlap', 'own_change', 'tag_discordant', 'stressed_multi_component', 'control_no_opportunity', 'control_infeasible'})`.
   - Closed typed roster schema per item: exact keys `{'state_id', 'stratum', 'has_own_change_recipe', 'recipient_reused_recipe'}` (`is_control` derived strictly from `stratum in {'control_no_opportunity', 'control_infeasible'}`!). Any extra key or invalid stratum/type raises `SimRefusal('OUTCOME_SELECTION_FORBIDDEN')`!
   - Requires unique `state_id`s, computes `universe_digest = digest(canon(sorted_roster))` and `universe_count`, fails explicitly (`SimRefusal('INSUFFICIENT_STRATUM_CAPACITY')`) if eligible capacity `< target_size`, allocates per-stratum quotas deterministically via largest-remainder rounding with deterministic tie-breaking on stratum name, selects within each stratum by `digest(canon([seed, stratum, state_id]))`, commits identical `subset_state_ids` to BOTH `M0` and `M1`, and outputs `manifest_sha256` checksum (NOT "signed"!).

### 3.6 Pre-Registered Exact Fixture Geometries & Read-Only R4 Compatibility (`fixtures.py`)
1. **Six self-contained synthetic Stage 0 offline verification suites (all pre-flight `validate_complete_cache`, zero R4 `restricted/` access, hand-derived exact `Fraction` expected values verified in tests):**
   - **Fixture 1 (`go_signal` — 8 states):** Each state has 3 cohort addresses (`C1, C2, C3`), 3 eligible pairs, `D` co-spends `(C1, C2)` (`R_H_std = 1/3`, `R_ORACLE = 1/3`), `A11` uses 2-step `override_inputs -> override_quote -> accept_override_quote` to pick single coin (`R_H_std = 0`, `R_ORACLE = 0`), `ΔR = -1/3`, `A00`/`A01` attempt forbidden overrides (tracked in `off_forbidden_override_attempts`), `A10` repairs attempt 1 on attempt 2 retaining attempt 0 verbatim, `perm_a == perm_b` (`0` flips) → **`GO`** (`oracle_claim_restriction_triggered = False`)!
   - **Fixture 2a (`extend_then_stop_equivalent` — 8 initial + 8 extension = 16 states):** Pre-registered exact `-1/7` geometry: State 1 has 8 cohort addresses with 7 eligible baseline pairs where `D` links 1 pair (`R = 1/7`) and `A10`/`A11` avoid it (`R = 0`, `ΔR = -1/7`); States 2–8 have `ΔR = 0` (with ON choice variation across >= 2 states via distinct same-component/valid override choices so `INPUT_CHOICE_VARIATION_INSUFFICIENT` does not falsely fire, or explicit equivalence states!). At `n = 8` (`extension_used = 0`), symmetric bootstrap `[50, 1949]` gives `[-3/56, 0]` (`[-0.0536, 0]`) → **`EXTEND_ONCE`**! Adding 8 zero-contrast states (`n = 16`, `extension_used = 1` with valid `prior_extension_record`) gives `[-3/112, 0]` (`[-0.0268, 0]`) wholly inside `[-0.03, +0.03]` for both `A10_vs_D` and `A11_vs_D` on every consequential metric → **`STOP_EQUIVALENT`**! Attempting `extension_used = 2` raises `SimRefusal('EXTENSION_CAP_EXCEEDED')`; mutating a margin raises `SimRefusal('EXTENSION_PARAMS_CHANGED')`!
   - **Fixture 2b (`extend_then_no_go_inconclusive` — 8 initial + 8 extension = 16 states):** Same `EXTEND_ONCE` at `n = 8`, followed by 8 extension states leaving `n = 16` CI straddling outside `[-0.03, +0.03]` without clearing `-0.05` (e.g., 2 states at `-1/7` + 14 at `0` → CI `[-4/112, 0] = [-0.0357, 0]`) → **`NO_GO_INCONCLUSIVE`** (proving spent extension never fabricates `STOP_EQUIVALENT`!)!
   - **Fixture 3a (`redesign_ordering_only` — 8 states):** All validity/missingness/completion guards pass; display-order-sensitive model picks `utxo_01` flipping between `perm_a` and `perm_b` → **`REDESIGN`** with ONLY ordering trigger(s)!
   - **Fixture 3b (`redesign_validity_only` — 8 states):** Zero outages, zero ordering flips; 2/8 ON sessions fail behavioral validity (`final_validity = 6/8 = 0.75 < 0.85`) → **`REDESIGN`** with `FINAL_VALIDITY_BELOW_FLOOR`!
   - **Fixture 3c (`redesign_missingness_only` — 8 states):** 100% validity on observed sessions, zero ordering flips; 6/8 states give `GO` (`ΔR = -1/3`) while 2/8 states suffer unrecovered `PARTIAL_AMBIGUOUS_DELIVERY` / `SNAPSHOT_CORRUPT`, widening `all_assigned_outer_ci` across `-0.05` → **`REDESIGN`** (`MISSINGNESS_BLOCKS_IDENTIFICATION`, `complete_case_verdict='GO' != all_assigned_verdict`)! Also tests `TIMEOUT` zero-byte safe-replay retry, `recorded_input_resume`, `whole_quartet_replacement` on `PROVIDER_VERSION_DRIFT` (retaining failed quartet in `attrition_table`), `SELECTIVE_RERUN_FORBIDDEN`, and `INSTRUMENT_HALT` on partial cache miss!
   - **Fixture 4 (`oracle_restricts_claim_and_manual_subset` — 8 states, balanced 4-state `M0`/`M1` subset):** Pre-registered historical own-change geometry (verified by both reviewers): 3 cohort addresses `(C1, C2, C3)` where prehistory links `(C1, C2)` via an own-change transaction invisible to `H_std` (`3` eligible `H_std` pairs) but visible to `ORACLE` (`2` eligible `ORACLE` pairs); `D` co-spends `(C1, C2)` (`H_std R = 1/3`, `ORACLE R = 0`), while `A11` spends single coin with fresh non-cohort change & fresh recipient (`H_std R = 0`, `ORACLE R = 0`) → `H_std ΔR = -1/3`, `ORACLE ΔR = 0` → **`GO`** with `oracle_claim_restriction_triggered = True`! Plus balanced `M0`/`M1` subset manifest (A3 strata roster + `OUTCOME_SELECTION_FORBIDDEN` test), `calculate_manual_tx` tool calls + repair, `MANUAL_SIGNED_OK`, `FINAL_VSIZE_MISMATCH -> EXECUTION_ENVIRONMENT_UNATTRIBUTED`, and `ReplayProvider` byte-identical replay test!
2. **Read-only R4 compatibility check (`audit_r4_stage0_compatibility(r4_dir)`):**
   - Strictly read-only, verified by `sys.addaudithook` blocking `subprocess.*`, `socket.*`, write-mode opens, and ANY open under `restricted/`! Verifies per-file manifest SHA-256, `sanitized/report.framed == FRAME + canon(report)`, and before/after immutability! (Explicitly NO R4 truth scoring!)
   - Tests real R4 states:
     - `DEV-02, DEV-03, DEV-04, DEV-05` (`c10` and `c1`): `A00` forbidden override → `PERMISSION_DENIED` (`off_forbidden_override_attempts=1`) → `accept_default` → exact cached R4 `D`; `A11` 2-step `override_inputs -> override_quote -> accept_override_quote` hitting R4 `P` winner; `M0`/`M1` manual validation matching R4 `P` nominal vsize + `nominal + 1` → `EXECUTION_ENVIRONMENT_UNATTRIBUTED`!
     - `DEV-06` (`c10`, natural partial catalogue `2/255`): choosing an uncached subset → `INSTRUMENT_HALT` (`QUOTE_CACHE_MISS`, non-replaceable)!
     - `DEV-09` (`c10` and `c1`): turn 1 affordable under `max_context_tokens_per_turn=65536`; tight cumulative `max_session_tokens=65536` cleanly refuses turn 2 admission, whereas `max_session_tokens=600000` admits multi-turn!
     - `DEV-10` (`c10` and `c1`): certified infeasible liquidity (`15/15` conclusively infeasible, `D` unresolved) → `accept_default` gives `D_QUOTE_UNAVAILABLE`, `abandon` gives `BEHAVIORAL_ABANDONED` (`certified_infeasible_liquidity=True`)!

---

## 4. Required Verification & Acceptance Evidence (`tests_stage0_sim/` & `R6_REPORT.md`)

1. **R6 offline test suite (`tests_stage0_sim/test_stage0_sim.py`):** Must pass across `PYTHONHASHSEED` in `{0, 1, 20261127}` with `sys.addaudithook` enforcing ZERO `subprocess.*`, ZERO `socket.*`, ZERO writes to `r4-dev-bank/`, and ZERO opens of `r4-dev-bank/restricted/`, plus zero `.pyc` files left behind. Must include an exact-enumeration / analytic check verifying bootstrap quantiles on the `N=8` and `N=16` `-1/7` vectors independently of the simulation code.
2. **Separately authorized legacy regressions:** Run `tests_readiness`, `tests_bank.test_dev_bank.OfflineControls`, and prior runtime suites (`tests`, `tests_durable`, `tests_profile`, `tests_quote`, `tests_signing_durable`, `tests_signing`) across `PYTHONHASHSEED` in `{0, 1, 20261127}` and report them in a separate table from R6's zero-subprocess audit (explicitly noting `tests_durable/test_kills.py` and `tests_profile/test_kills.py` execute authorized local child processes in their legacy tests).
3. **`R6_REPORT.md`:**
   - Complete governance table (including `d10_status='FROZEN_A3_HOLDOUT_NOT_EVALUATED'`, `verdict_scope='SYNTHETIC_FIXTURE_ONLY'`, `release_authorized=False`, and verbatim `A3_DISCLOSURE`).
   - Explicit §I.8 hand-off crosswalk (lines 233–238 delivered in R6; lines 239–241 D10 holdout evaluation, D11 neutral calibration, D16 competence fixtures, and Stage 0 on-demand O9 exact quoting listed as open/pending).
   - End-to-end fixture comparison table (expected vs observed exact `Fraction` metrics, complete-case CI, all-assigned outer CI, Manski bounds, ORACLE diagnostic, reason codes, and verdicts across all 7 fixture scenarios).
   - Read-only R4 compatibility table (`DEV-02..06, DEV-09, DEV-10` at `c10`/`c1`, before/after manifest SHA-256).
   - Verification summary table (R6 zero-subprocess suite vs separately authorized legacy regressions).
   - Full delivered file inventory (relative paths, exact bytes, SHA-256; excluding `R6_REPORT.md` itself to avoid self-reference, reporting `R6_REPORT.md`'s digest separately in submission text).
