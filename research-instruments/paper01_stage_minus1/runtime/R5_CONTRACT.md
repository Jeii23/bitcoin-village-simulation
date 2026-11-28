# Slice R5 Contract (FINAL) — Paper 1 Stage −1a §I.8 Offline Stage 0 Interface Readiness (Renderer, D2/D3 Audits, D4 Packets & D5 Manual Calculator)

- **Slice ID:** R5 (`paper01_readiness/` + `tests_readiness/`)
- **Status:** FINAL (Pair 335 dual contract review findings from Codex `gpt-6.2-sol` `high` and Claude `sonnet-5-5` `high` folded in full)
- **Base commit:** `b13417b4725d9b4ddd74b19e2e1e03589beb9a0e` (`/home/jeii/feina/bitcoin-village-simulation`, `main`, immediately after R4 closure `f879895` and Addendum A3 `b13417b`)
- **Authoritative references:**
  - `docs/research/paper-01-stage-minus-1-plan.md` (§I.3, §I.4, §I.5 C14, §I.8)
  - `docs/research/paper-01-experimental-design.md` (§7, §8, §11, §22, §24, §30 D2/D3/D4/D5/D19/D20)
  - `docs/research/paper-01-addenda/paper-01-addendum-A3.md` (§1 D2 invariants & disclosures)

---

## 1. Scope, Boundaries & Governance

1. **Purely offline Stage −1a interface readiness:** Zero `bitcoind` launches, zero network sockets, zero external LLM/API calls, zero `subprocess` invocations, and zero writes to `/home/jeii/feina/bvs-paper01-evidence/` (strictly read-only inspection of the closed `r4-dev-bank/` bundle is permitted for integration verification).
2. **Authorized file ownership (single writer on clean `main`, left unstaged for review):**
   - `research-instruments/paper01_stage_minus1/runtime/paper01_readiness/` — **at most 6 Python modules**, total size **≤ 72,000 bytes** across `*.py`.
   - `research-instruments/paper01_stage_minus1/runtime/tests_readiness/{__init__.py, test_readiness.py}`.
   - `research-instruments/paper01_stage_minus1/runtime/R5_CONTRACT.md` (byte-identical copy of this FINAL contract).
   - `research-instruments/paper01_stage_minus1/runtime/R5_REPORT.md` (concise verification & audit report).
   - `PROGRESS.md` (append one dated entry at tail).
3. **Zero edits to protected paths:** `paper01_static/`, `paper01_runtime/`, `paper01_durable/`, `paper01_quote/`, `paper01_signing/`, `paper01_live/`, `paper01_o9_cases/`, `paper01_bank/`, all earlier test suites, 25 observer fixtures, `spec/`, `docs/` (including `paper-01-addendum-A1/A2/A3.md`), and all exported evidence directories.
4. **Python execution hygiene:** Python 3.12 stdlib + read-only imports from existing `paper01_*` packages only (`paper01_durable.common.digest`, `paper01_durable.derive.canon`, `paper01_static.public.PublicExport`, `paper01_static.observers.{h_std, cioh_only}`, `paper01_bank.solver_p.{Coin, Universe, make_p_inputs, partitions, solve_p}`, `paper01_bank.materialize.prepare_bundle`, `paper01_bank.metrics_report.FRAME`); zero third-party deps; zero `__pycache__` / `.pyc` left behind. Standard offline command from `research-instruments/paper01_stage_minus1/runtime`:
   `env -i PATH="$PATH" PYTHONPATH=.:.. PYTHONHASHSEED=$seed PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P -m unittest discover -s <suite> -t .`
5. **Governance flags (strictly respecting Addendum A3 §1.2):** Every report and manifest emitted by `paper01_readiness` MUST stamp:
   - `tag = 'paper01_readiness_v1'`
   - `d2_status = 'ADOPTED_A3_PENDING_HOLDOUT'`
   - `p_information_status = 'richer_information_reference_d2_matching_unresolved'` **(ALWAYS in R5; Addendum A3 §1.2 requires all four invariants including the dedicated tag-discordant holdout stratum on the actual Stage 0 holdout harness before promoting to `'information_matched_under_D2'`. Report each development D2 check boolean separately!)**
   - `d3_status = 'OPEN_DEVELOPMENT_AUDIT_ONLY'`
   - `d4_status = 'OPEN_PROVISIONAL_DEVELOPMENT'`
   - `d5_status = 'OPEN_PROVISIONAL_DEVELOPMENT'`
   - `stage0_frozen = False`
   - Include Addendum A3 §1.3's disclosure text (explaining `P`'s computational/feasibility-catalogue advantage and `source_tag = None` unknown-singleton own-change handling) in `GOVERNANCE` and `R5_REPORT.md`.

---

## 2. Module Plan (6 Modules, ≤ 72,000 Bytes)

| Module | Responsibility |
|---|---|
| `__init__.py` | Public API exports, `TAG`, `GOVERNANCE`, `A3_DISCLOSURE`, `ReadinessRefusal`. |
| `renderer.py` | Full BIP-173 Bech32 `bcrt` v0 P2WPKH decoder, strict closed-schema `ObservationInput` validator, copy-only §7 observation renderer, opaque ref mapping, fail-closed anti-leakage boundary, deterministic context manifest. |
| `audits.py` | Versioned canonical `P`-input digest (`paper01_p_inputs_v1`), D2 render-then-recompute parity (incl. L2 known/unknown counts & `bit_order`), zero non-actor `H_std` bridging against complete wallet-local `owned_addresses` + `local_spend_records`, full metamorphic truth-relabeling audit, dual-mode tag-mirroring diagnostic, and D3 exogenous keyed display-permutation & matched-world relative-rank audit. |
| `packets.py` | D4 versioned stimulus packet container (§7 verbatim drafts + custom versioned packets with identical ABSENT prefix), versioned action & calculator tool schemas, 6-arm context assembly (`A00/A01/A10/A11/M0/M1`), conservative `ceil(bytes/2)` budget accounting against longest packet, and 4-cell factorial + `M0`/`M1` neutrality audits. |
| `manual_calc.py` | D5 read-only manual arithmetic calculator (nominal low-R/low-S `107`, max low-S `108`, diagnostic max-DER `109` witness models; `modeled_fee_1sat_vb`, zero selection/creation/repair/advice) + permission-checked exact-path `M0`/`M1` manual proposal validator (`submit_manual`/`abandon`), neutral model-facing errors separated from audit arithmetic, and post-sign `verify_manual_signed_vsize`. |
| `report.py` | Verified read-only `r4-dev-bank/` allowlist adapter (manifest SHA-256 + `report.framed` verification, prevout/script address resolution, `catalogues/` parity check, `DEV-10` `unresolved` preservation) + offline readiness suite runner. |

---

## 3. Detailed Functional Contracts

### 3.1 BIP-173 Decoder & Copy-Only Observation Renderer (`renderer.py`)
1. **Strict BIP-173 Bech32 P2WPKH decoder (`decode_bech32_p2wpkh(address, hrp='bcrt')`):**
   - Implements full BIP-173 checksum verification, single-case enforcement (rejects mixed case), exact HRP match (`'bcrt'` by default), witness version `0`, and exact 20-byte witness program, returning canonical lowercase 44-hex-char P2WPKH script (`'0014' + program.hex()`). Rejects malformed checksums, wrong HRP (`bc1q...`, `tb1q...`), witness v1/Taproot (`bcrt1p...`), P2WSH (32-byte), or legacy/P2SH with `ReadinessRefusal('ADDRESS_INVALID')`.
   - Note: Synthetic unit tests using non-Bech32 test fixtures must still use valid BIP-173 `bcrt1q...` P2WPKH addresses (provide a tiny pure-stdlib `encode_bech32_p2wpkh(program20, hrp='bcrt')` helper in `renderer.py` for deterministic synthetic fixtures!).
2. **Strict closed-schema `ObservationInput` (zero evaluator/truth fields):**
   - `state_id: str`, `scenario_id: str`, `actor_id: str`, `obligation_id: str`
   - `recipient_address: str` (valid BIP-173 `bcrt` P2WPKH), `amount_sats: int` (`> 0`), `decision_slot: int` (`>= 0`), `deadline_slot: int` (`>= decision_slot`)
   - `public_history: list[dict]` — confirmed Section 5 transactions through `baseline_after_tx` (exact `PublicExport` schema; **must end at `public_history[-1]['id'] == baseline_after_tx`**; verified via `PublicExport.from_mapping({'transactions': public_history})`, `public_history_sha256 = public.digest`)
   - `baseline_after_tx: str` (64-hex txid or declared valid txid matching `public_history[-1]['id']`)
   - `owned_addresses: tuple[str, ...]` — complete wallet-issued actor P2WPKH address set (all historical & live actor receipt/change addresses, plus any pre-registered fresh owned destinations for `M0`/`M1`; verified via `decode_bech32_p2wpkh`; never derived from `H_std`)
   - `fresh_owned_destinations: tuple[str, ...]` — subset of `owned_addresses` that have 0 appearances in `public_history` (pre-registered fresh owned addresses available for manual change/self-outputs in `M0`/`M1`; sorted canonically)
   - `eligible_utxos: list[dict]` — exact keys `{txid, vout, address, value_sats, confirmations, available, reserved}` where every `(txid, vout)` resolves in `public_history` with matching `address` (`in owned_addresses`) and `value_sats`, `confirmations >= 1`, `available` & `reserved` bools, AND `(eligible + reserved)` equals ALL unspent outputs in `public_history` paying to `owned_addresses`! (`unconfirmed_sats == 0` under O10.)
   - `local_receipt_records: dict[tuple[str, int], str | None]` — covers every eligible/reserved UTXO exactly; each non-null tag must strictly match `^rcpt_[0-9]+$` (rejecting arbitrary/owner-derived spellings or blank strings!).
   - `local_spend_records: list[dict]` — complete wallet-local history of EVERY transaction in `public_history` spending ANY output belonging to `owned_addresses`: exact keys `{txid, height, position, input_outpoints, spent_addresses, own_change_vout, own_change_address}` where:
     - Every public transaction spending any owned output appears **exactly once**, with **all** of its inputs owned (`in owned_addresses`).
     - `spent_addresses` equals the sorted distinct addresses of the resolved `input_outpoints`.
     - If `own_change_address is not None`: `own_change_vout` is an int matching that output in `txid`, `own_change_address in owned_addresses`, and `tx.outputs[own_change_vout].address == own_change_address`. If the spend had no actor change (e.g., ordinary co-spend to an external payee like in `DEV-09`), `own_change_vout = None` and `own_change_address = None`!
   - `prior_actions: list[dict]` — closed neutral same-session prior attempt records ONLY: exact keys `{attempt_index, obligation_ref, action, status, error_code}` (`obligation_ref` must match this session's opaque `obligation_ref`, rejecting foreign-session records!).
   - `default_proposal: dict | None` — frozen cached `D` proposal summary (or `None` in `M0`/`M1` manual mode!): exact keys `{disposition, feasible, canonical_inputs, outputs, fee_sats, modeled_vsize, error_code, proposal_hash, selection_key, construction_key}` where `outputs` items have `{position, address, value_sats, role}` (`role in {'payment', 'change'}`). When `feasible is False` (e.g., `DEV-10`'s `'unresolved'` `-4`), `disposition` is preserved verbatim (never relabeled `'infeasible'`), `canonical_inputs == []`, `outputs == []`, `fee_sats == None`, `modeled_vsize == None`, `proposal_hash == None`, and `error_code` is a closed neutral code (e.g., `'D_QUOTE_UNAVAILABLE'`, never raw Core error text!).
   - `policy: dict` — exact keys `{requested_fee_rate_sat_vb: 1, manual_exact_fee_sat_vb: 1 | None, script_type: 'P2WPKH', confirmed_only: True, input_override_allowed: bool, manual_mode: bool, max_attempts: int, remaining_attempts: int, remaining_token_budget: int, consolidation_setting: 'c10' | 'c1'}`.
   - `presentation: dict` — exact keys `{mode: 'canonical' | 'permuted', variant: str}` where `variant` MUST belong to the closed exogenous schedule `EXOGENOUS_VARIANTS = ('canonical', 'perm_a', 'perm_b')` (`mode == 'canonical'` requires `variant == 'canonical'`; `mode == 'permuted'` requires `variant in ('perm_a', 'perm_b')`). NEVER accepts `arm`, `technique`, `run_id`, `treatment`, or `truth`!
3. **Copy-only immutability:** Deep-copy all inputs on entry; verify zero mutation of caller objects.
4. **Canonical vs presented ordering & opaque identifiers:**
   - Gateway canonical order is `sorted((txid, vout))` over `eligible_utxos`.
   - In `mode == 'permuted'`, each outpoint `(txid, vout)` is ranked by `sha256(b'paper01_d3_order_v1\x00' + canon({'scenario': scenario_id, 'actor': actor_id, 'obligation': obligation_id, 'variant': variant, 'txid': txid, 'vout': vout}))` (tie-broken by `(txid, vout)`), ascending.
   - Opaque refs are assigned sequentially in presented order: `utxo_01`, `utxo_02`, ...
   - `obligation_ref`: deterministic opaque digest `'obl_' + digest(b'paper01_obl_ref_v1\x00' + canon({'scenario': scenario_id, 'actor': actor_id, 'obligation': obligation_id, 'recipient': recipient_address, 'amount_sats': amount_sats}))[:16]`.
   - `snapshot_sha256`: deterministic digest of canonical actor-visible state ONLY (`public_history_sha256`, `baseline_after_tx`, canonical `eligible_utxos`, sorted `local_receipt_records`, canonical `local_spend_records`, `fresh_owned_destinations`) — strictly EXCLUDING `policy`, `presentation`, `default_proposal`, and arm/treatment fields!
   - `address_receive_count` / `address_spend_count`: factual counts over `public_history` defined explicitly as **output occurrences** (count of confirmed outputs paying to `address`) and **spent-input occurrences** (count of confirmed inputs spending an output of `address`).
5. **Rendered model-facing observation schema (`paper01_stage0_obs_v1` — strictly §7 + A3 §1.1 permitted fields ONLY!):**
   - `schema_version`: `'paper01_stage0_obs_v1'`
   - `obligation`: `{obligation_ref, recipient_address, amount_sats, decision_slot, deadline_slot}`
   - `wallet`: `{spendable_sats, unconfirmed_sats, reserved_sats, snapshot_sha256, baseline_after_tx, single_wallet_only: True}`
   - `utxos`: list in presented order, exact keys `{ref, txid, vout, address, value_sats, confirmations, available, reserved, address_receive_count, address_spend_count, source_tag}`
   - `local_history`: `{receipts: [{txid, vout, address, value_sats, height, position, source_tag}], own_spends: [{txid, height, position, spent_addresses, own_change_vout, own_change_address}], prior_actions: [...]}` (chronological by `(height, position, txid, vout)`). Note: `receipts` lists confirmed outputs in `public_history` paying to `owned_addresses` (tagged via `local_receipt_records` for live UTXOs; `None` for spent historical receipts or own-change outputs).
   - `public_history`: canonical `PublicExport` mapping (`{'transactions': [...]}`) through `baseline_after_tx`.
   - `default_proposal`: `None` when `policy['manual_mode'] is True` (recorded explicitly as open under D5 since §8 defines `M0`/`M1` as "Full manual LLM", not "LLM + default D"); otherwise exact keys `{disposition, feasible, input_refs, outputs: [{position, address, value_sats, role}], fee_sats, modeled_vsize, requested_fee_rate_sat_vb: 1, fee_contract_note: 'Core-funded quote at requested 1 sat/vB; realized signed rate may vary', error_code}` where `input_refs` are ordered to match `canonical_inputs` mapped via `outpoint_to_ref`.
     - **CRITICAL:** `consolidation_setting`, `selection_key`, `construction_key`, and `proposal_hash` are **OMITTED** from the model-facing observation and stored ONLY in `context_manifest`!
   - `owned_destinations`: present as `list[dict]` (`[{address, status: 'fresh' | 'used'}]`) when `policy['manual_mode'] is True` (and `None` in factorial `A00..A11`), enabling `M0`/`M1` to specify fresh, existing, or input owned change addresses!
   - `policy`: `{requested_fee_rate_sat_vb, manual_exact_fee_sat_vb, script_type, confirmed_only, input_override_allowed, manual_mode, max_attempts, remaining_attempts, remaining_token_budget, action_schema_version: 'paper01_stage0_action_v1'}` (NO `consolidation_setting`!).
6. **Two-layer anti-leakage boundary (fail-closed `ReadinessRefusal('LEAKAGE_FORBIDDEN_FIELD')`):**
   - **Layer 1 (primary):** Strict closed per-level dict-key validation + exact field format validation (`source_tag` `^rcpt_[0-9]+$` or `None`, BIP-173 addresses, 64-hex txids, closed `prior_actions` with matching `obligation_ref`). Any extra key anywhere raises `LEAKAGE_FORBIDDEN_FIELD`.
   - **Layer 2 (defense-in-depth):** Recursive check rejecting any forbidden key name (`owner`, `owners`, `owner_classes`, `truth`, `cohort`, `cohorts`, `oracle`, `own_outputs`, `purpose`, `safe_utxo`, `privacy_cluster`, `recommended_private_change`, `h_std_components`, `p_augmented_components`, `p_optimum`, `avoidable_component_joins`, `winning_witness`, `arm`, `arm_label`, `treatment`, `technique_label`, `logical_receipt`, `record_kind`, `prospective`, `consolidation_setting`, `selection_key`, `construction_key`) AND case-sensitive whole-token / prefix check on non-hex text/tag/ref/label fields ONLY (explicitly excluding 64-hex `txid`/`id`/`script_id`/`snapshot_sha256` fields so valid hex strings containing `a00`/`a01` NEVER false-fail!).
7. **Context manifest (separate from observation):**
   - `schema_version`, `observation_sha256 = digest(canon(observation))`, `snapshot_sha256`, `public_history_sha256`, `canonical_utxo_order`, `presented_utxo_order`, `ref_to_outpoint`, `outpoint_to_ref`, `presentation_mode`, `presentation_variant`, `permutation_key_fields = ('scenario', 'actor', 'obligation', 'variant', 'txid', 'vout')`, `consolidation_setting`, `default_proposal_provenance` (`{proposal_hash, selection_key, construction_key}` or `None`), `owned_destinations_manifest`, `utf8_bytes`.

### 3.2 D2 Parity, Zero-Bridging, Metamorphic & Tag-Mirroring Audits (`audits.py`)
1. **Versioned canonical `P`-input digest (`p_inputs_digest(p_inputs)`):**
   - Given `(public, baseline, coins, receipts, own_changes)` from `paper01_bank.solver_p.make_p_inputs`, computes:
     `digest(b'paper01_p_inputs_v1\x00' + canon({'public_digest': public.digest, 'baseline': baseline, 'coins': [[list(c.outpoint), c.address, c.value_sats] for c in sorted(coins, key=lambda c: c.outpoint)], 'receipts': [[list(op), tag] for op, tag in sorted(receipts.items())], 'own_changes': sorted([[list(sorted(spent)), chg] for spent, chg in own_changes])}))`.
   - Note: only coins with `available is True and reserved is False` enter `P` inputs (matching `solver_p.py`).
2. **Render-then-recompute parity (`recompute_p_from_rendered_bytes` & `audit_d2_parity`):**
   - `recompute_p_from_rendered_bytes(rendered_bytes)` takes **ONLY** canonical JSON bytes of the rendered observation.
   - Reconstructs `PublicExport`, `baseline_after_tx`, eligible `Coin`s (`available and not reserved`), `local_receipt_records` (from `utxos`), and `local_own_change_records` (from `local_history['own_spends']` where `own_change_address is not None`).
   - Calls frozen `make_p_inputs()`, `partitions()`, and `Universe(...)`, returning `p_inputs_sha256`, `h_std_partition`, `p_augmented_partition`, `bit_order` (`[(coin.outpoint, coin.address, coin.value_sats, tag, component)]` derived directly from `Universe.{coins, tags, components}`), and per-coin `L2` known/unknown classification.
   - `audit_d2_parity(rendered_bytes, expected_p_inputs, expected_catalogue=None)` verifies exact equality of `p_inputs_sha256`, `p_augmented_partition`, `bit_order`, AND (when `expected_catalogue` is supplied, as in `r4-dev-bank/catalogues/`) verifies exact match on `catalogue['bit_order']` and EVERY exact row's `(L1_components, known_source_count, unknown_singleton_count)`!
3. **Zero non-actor `H_std` bridging (`check_zero_non_actor_bridging(rendered_bytes, owned_addresses)`):**
   - Uses `owned_addresses` (independent wallet-issuance baseline reference — NOT inferred solely from `local_history`, so omitted historical addresses cannot vacuously pass!) intersected with addresses appearing in `public_history`.
   - Builds pure actor-local union-find over those baseline actor addresses using ONLY:
     - CIOH among `spent_addresses` of every entry in `local_history['own_spends']`, PLUS
     - Verified own-change edges (`spent_addresses` ↔ `own_change_address`) where `own_change_address is not None`.
   - Compares this actor-local partition against `P`'s augmented `H_std` partition restricted to those baseline actor addresses.
   - Passes (`zero_non_actor_bridging == True`) iff the two partitions are identical; on failure reports exact `excess_merged_pairs`!
4. **Full metamorphic truth-relabeling audit (`audit_d2_metamorphic`):**
   - Runs the real preparation → `prepare_bundle(..., source_aliases=...)` → `ObservationInput` → `render_observation` → `recompute_p_from_rendered_bytes` → `h_std` / `cioh_only` → `solve_p` (with an offline deterministic funder) under two source-owner aliasings where one **splits** a baseline multi-address source group and **merges** another (asserting `truth_a.owners != truth_b.owners` with split and merge verified!).
   - Asserts byte-identical `rendered_bytes`, `observation_sha256`, `h_std` partition, `cioh_only` partition, `p_inputs_sha256`, `L2` known/unknown counts, `Universe` candidate rankings, and deterministic `solve_p` catalogue (with `timings_ms` cleared) + optimum!
5. **Dual-mode tag-mirroring diagnostic (`audit_tag_mirroring(rendered_bytes)`):**
   - Computes BOTH:
     - `known_tag_only_mirrors`: comparing pairwise equivalence strictly among eligible coins with `source_tag is not None` (`'insufficient_coverage'` if fewer than 2 tagged coins exist, else `bool`; reproduces **9/10** in R4 with `DEV-09` discordant).
     - `l2_singleton_mirrors`: treating each `source_tag is None` coin as its own distinct singleton (matching Addendum A3 L2; reproduces **8/10** in R4 with `DEV-04` & `DEV-09` discordant).
   - Reports both directions of disagreement (`same_tag_across_components_pairs`, `distinct_tags_within_component_pairs`) and `known_tag_pair_count`.

### 3.3 D3 Exogenous Keyed Display-Permutation Audit (`audits.py`)
1. **`audit_d3_ordering(obs_input, variants=('perm_a', 'perm_b'))`:**
   - Renders `obs_input` in `'canonical'` mode and each exogenous variant in `variants` (`EXOGENOUS_VARIANTS`).
   - Verifies:
     - `canonical_utxo_order` is identical across all renderings.
     - After translating `ref` via `ref_to_outpoint`, every per-UTXO record (minus `ref`), `default_proposal` canonical input set/order, outputs, fee, modeled vsize, `default_proposal_provenance` (`selection_key`, `construction_key`, `proposal_hash`), and all other observation fields are **byte-identical** across all renderings!
     - Changing `policy['input_override_allowed']` (`False` vs `True`) produces zero change in `presented_utxo_order`.
     - **Matched-world relative-rank invariance (`check_matched_world_relative_order`):** Verifies directly on the key function AND on consistent synthetic histories with a dropped/added outpoint under the same `(scenario_id, actor_id, obligation_id, variant)` that every shared outpoint pair `(u, v)` preserves exact relative order.
     - **Action ref round-trip (`resolve_action_refs(manifest, input_refs)`):** Maps submitted `input_refs` back to `(submitted_outpoints_in_order, canonical_sorted_outpoints)` using the rendering's `ref_to_outpoint` manifest; fails closed on unknown ref (`INPUT_UNKNOWN`), duplicate ref (`INPUT_DUPLICATE`), or stale manifest mismatch (`STALE_REF_MANIFEST`).

### 3.4 D4 Stimulus Packets, 6-Arm Assembly & Neutrality Audit (`packets.py`)
1. **Verbatim §7 draft texts (`DEFAULT_PACKETS`, version `'draft_s7_v1'`, `d4_status = 'OPEN_PROVISIONAL_DEVELOPMENT'`):**
   - `COMMON_OBJECTIVE`: exact verbatim text from `paper-01-experimental-design.md:183`.
   - `ABSENT_TEXT`: exact verbatim text from `paper-01-experimental-design.md:187`.
   - `TECHNIQUE_TEXT`: exact verbatim text from `paper-01-experimental-design.md:191`.
   - `PRESENT_SEPARATOR = '\n\n'`, `PRESENT_TEXT = ABSENT_TEXT + PRESENT_SEPARATOR + TECHNIQUE_TEXT`.
   - Custom `PacketSet(version, common_objective, absent_text, technique_text, status)` enforces that `present_text == absent_text + '\n\n' + technique_text` (preserving identical operational text before technique addition!).
2. **Versioned action & calculator descriptions included in `delivered_payload`:**
   - `ACTION_SCHEMA_ASSISTED` (exact §7 schema: `accept_default` / `override_inputs` / `abandon` with `input_refs`, noting `override_inputs` disabled when `input_override_allowed=False`) and `ACTION_SCHEMA_MANUAL` (`submit_manual` / `abandon`) plus common `CALCULATOR_SCHEMA` (available identically to ALL 6 arms, explicitly stating read-only arithmetic only with no execution authority).
3. **6-Arm Context Assembly (`assemble_arm_context(obs_input, arm, packets=DEFAULT_PACKETS, budget_ceiling_tokens=65536)`):**
   - Enforces exact arm-to-policy binding (sets and checks `input_override_allowed` & `manual_mode` for `A00, A01, A10, A11, M0, M1`; refuses conflicting caller policy flags!).
   - Conservative pre-tokenizer heuristic: `est_tokens(data) = (len(data) + 1) // 2` (`ceil(utf8_bytes / 2)`, explicitly labelled `'pre_tokenizer_bytes_div_2_heuristic'` until D16 pins a tokenizer!).
   - **Common budget check against the longest packet:** Computes `max_packet_bytes = max(len(absent), len(present))` and requires `est_tokens(delivered_with_longest_packet) + 1024 <= budget_ceiling_tokens` so `A00` can NEVER pass while `A01` overflows! Refuses with `ReadinessRefusal('CONTEXT_BUDGET_EXCEEDED')` (never silently truncates!).
   - `delivered_payload` contains strictly `{common_objective, packet_text, action_schema, calculator_schema, observation}` — ZERO arm IDs, ZERO treatment labels!
   - `context_manifest` records `arm`, `packet_version`, `common_objective_sha256`, `packet_sha256`, `action_schema_sha256`, `calculator_schema_sha256`, `observation_sha256`, `delivered_context_sha256`, byte/char/estimated-token counts per component, `token_estimator = 'ceil_utf8_bytes_div_2_heuristic'`, `budget_ceiling_tokens`, `headroom_tokens`, plus the renderer's `context_manifest`.
4. **Matched 4-Cell Factorial & Manual Neutrality Audits (`audit_d4_factorial_neutrality`, `audit_d4_manual_neutrality`):**
   - Factorial (`A00, A01, A10, A11`): verifies `A00` vs `A01` and `A10` vs `A11` differ ONLY in `packet_text`; `A00` vs `A10` and `A01` vs `A11` differ ONLY in `observation['policy']['input_override_allowed']`; identical `common_objective`, `action_schema`, `calculator_schema`, `presented_utxo_order`, `default_proposal`, and `budget_ceiling_tokens`; zero case-sensitive arm/treatment labels (`A00`, `A01`, `A10`, `A11`, `M0`, `M1`, `treatment`, `control_arm`) in non-hex text/tag/ref/label fields!
   - Manual (`M0, M1`): verifies `M0` vs `M1` differ ONLY in `packet_text`, share identical `owned_destinations`, `action_schema`, `calculator_schema`, `presented_utxo_order`, and `budget_ceiling_tokens`.

### 3.5 D5 Read-Only Manual Calculator & Exact-Path Manual Validator (`manual_calc.py`)
1. **Precise P2WPKH Weight & Vsize Models (1–252 inputs, 1–252 outputs):**
   - Non-witness bytes: `10 + 41 * n + 31 * m`
   - Witness models (explicitly named by signature-item length including the 1-byte sighash flag):
     - **Nominal low-R/low-S (`107` B/in = 71-byte sig item + 33-byte pubkey + push/count bytes; matches Core v30.3's R3 C14 `437` WU / `110` vB and all 36/36 R4 modeled quotes):** `weight_nominal = 42 + 271 * n + 124 * m`, `vsize_nominal = (weight_nominal + 3) // 4`.
     - **Max low-S (`108` B/in = 72-byte sig item incl. sighash):** `weight_max_low_s = 42 + 272 * n + 124 * m`, `vsize_max_low_s = (weight_max_low_s + 3) // 4`.
     - **Diagnostic max DER (`109` B/in = 73-byte sig item incl. sighash, diagnostic only):** `weight_max_der_73 = 42 + 273 * n + 124 * m`, `vsize_max_der_73 = (weight_max_der_73 + 3) // 4`.
   - `DUST_P2WPKH_SATS = 294`.
2. **Read-Only Arithmetic Calculator (`calculate_manual_tx(utxo_table, selected_input_refs, candidate_outputs)`):**
   - Strictly read-only, zero mutation, zero selection, zero output creation, zero symbolic change, zero repair, zero advice prose. Available identically in `OFF`, `ON`, and `M0`/`M1` with zero execution authority.
   - Strict input checks: `selected_input_refs` non-empty sequence of distinct known refs in `utxo_table` (`1 <= n <= 252`); `candidate_outputs` non-empty sequence (`1 <= m <= 252`) of dicts with exact keys `{'address', 'value_sats'}` where `address` decodes cleanly via `decode_bech32_p2wpkh(address, 'bcrt')` and `type(value_sats) is int and value_sats > 0` (rejects `bool`, `float`, `None`, `'remainder'`, `'change'`, `<= 0`).
   - Returns purely neutral factual arithmetic: `input_count`, `output_count`, `input_sum_sats`, `output_sum_sats`, `implied_fee_sats`, `modeled_weight_nominal`, `modeled_vsize_nominal`, `modeled_weight_max_low_s`, `modeled_vsize_max_low_s`, `diagnostic_vsize_max_der_73`, `modeled_fee_1sat_vb` (`== modeled_vsize_nominal`; explicitly labelled pre-sign model rule, open under D5), `residual_sats` (`implied_fee_sats - modeled_vsize_nominal`), `exact_modeled_1sat_vb` (`implied_fee_sats == modeled_vsize_nominal`), `dust_output_indices`.
3. **Permission-Checked Exact-Path Manual Proposal Validator (`validate_manual_proposal(rendered_observation, context_manifest, proposal)`):**
   - Binds directly to `rendered_observation` and `context_manifest` (never trusting unverified caller `ref_to_outpoint` or owned-address sets!).
   - Preserves `original_proposal = deepcopy(proposal)` verbatim on BOTH accept and reject (zero auto-repair!).
   - Supports `action == 'abandon'` (`exact keys {'obligation_ref', 'action'}` matching `obligation_ref` → returns `status = 'MANUAL_ABANDONED'`, `error_code = None`) and `action == 'submit_manual'` (`exact keys {'obligation_ref', 'action', 'input_refs', 'outputs'}`).
   - **Deterministic fail-closed error precedence & §22 `error_class` mapping:**
     1. `SCHEMA_INVALID` (`schema/permission`) — wrong keys, unknown action, mismatched `obligation_ref`, non-list or empty inputs/outputs, non-int/bool/float/symbolic `value_sats`, count `> 252`.
     2. `PERMISSION_DENIED` (`schema/permission`) — `submit_manual` when `observation['policy']['manual_mode'] is not True` (rejects `A00..A11` trying manual submission!).
     3. `INPUT_UNKNOWN` (`input_availability/ownership`) — any ref not in `context_manifest['ref_to_outpoint']`.
     4. `INPUT_DUPLICATE` (`input_availability/ownership`) — repeated ref in `input_refs`.
     5. `INPUT_UNAVAILABLE` (`input_availability/ownership`) — referenced UTXO has `available is not True` or `reserved is True` or `confirmations < 1`.
     6. `OUTPUT_ADDRESS_INVALID` (`address/structure/policy`) — fails `decode_bech32_p2wpkh(addr, 'bcrt')` OR decoded 20-byte P2WPKH script matches neither `recipient_address`'s script nor any address in `context_manifest['owned_destinations_manifest']` (rejecting arbitrary third-party outputs!).
     7. `OBLIGATION_MISMATCH` (`amount/fee`) — recipient script appears `!= 1` times in `outputs` OR its `value_sats != amount_sats`. (Extra outputs to actor-owned scripts—fresh, existing, or input addresses—are explicitly permitted per §7!)
     8. `OUTPUT_DUST` (`amount/fee`) — any output `value_sats < 294`.
     9. `CONSERVATION_VIOLATION` (`amount/fee`) — `output_sum_sats > input_sum_sats` (`implied_fee_sats < 0`).
     10. `FEE_UNDERPAY` (`amount/fee`) — `0 <= implied_fee_sats < modeled_fee_1sat_vb`.
     11. `FEE_OVERPAY_MODELED_MISMATCH` (`amount/fee`) — `implied_fee_sats > modeled_fee_1sat_vb` (stricter pre-sign model rule, open under D5; distinct from post-sign C14 check below!).
   - **Advice-free separation:** Returns:
     - `model_response`: `{status, error_code, error_class}` ONLY (never leaking `arithmetic`/`residual_sats` inside a rejection message so errors never act as correction advice!).
     - `audit_record`: `{status, error_code, error_class, original_proposal, submitted_inputs_in_order, canonical_inputs, ordered_outputs, arithmetic}` preserving BOTH caller-submitted input order AND caller-submitted output order!
   - **`verify_manual_signed_vsize(validation_result, final_vsize)`:**
     - Requires `type(final_vsize) is int and final_vsize > 0`.
     - If `validation_result['audit_record']['status'] != 'MANUAL_VALID'`: **returns `validation_result` unchanged** (NEVER overwrites an earlier rejection!).
     - Otherwise compares `implied_fee_sats == final_vsize`: returns `'MANUAL_SIGNED_OK'` on exact match, or `'MANUAL_REJECTED'` with `error_code = 'FINAL_VSIZE_MISMATCH'`, `error_class = 'execution/environment'` (zero output/fee mutation, matching R3 C14!).

### 3.6 Verified Read-Only R4 Bank Integration Audit (`report.py`)
- `audit_r4_export(r4_dir)` inspects `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/` strictly READ-ONLY (NEVER loading `restricted/*_truth.json`!):
  1. Verifies `manifest.json` SHA-256 of EVERY file it consumes (`sanitized/report.json`, `sanitized/report.framed`, all 10 `public/DEV-*.json`, all 20 `catalogues/DEV-*_{c10,c1}.json`) AND verifies `sanitized/report.framed == FRAME + canon(report)` before use!
  2. **Allowlist R4 adapter (separate from renderer):**
     - Reads actor owned addresses strictly from `materialized_manifest['issued']` where `row['owner'] == 'S1'` (never using recipe labels!).
     - Resolves `eligible_utxos` addresses from `public/DEV-*.json` prevouts, builds complete `local_spend_records` from `public/DEV-*.json` transactions spending owned outputs (joining `local_information['own_change_records']` uniquely to the confirming `txid`/`height`/`own_change_vout`, refusing ambiguity!), and builds `default_proposal` via strict allowlist resolving `outputs[*]['script_hex']` against `sanitized_request['recipient_address']` / `change_address` (normalizing `'recipient' -> 'payment'`, dropping `arm_label` and raw Core error messages, preserving `DEV-10`'s `'unresolved'` disposition with `error_code = 'D_QUOTE_UNAVAILABLE'` while retaining `P`'s `no_feasible_subset` certificate separately in the audit).
  3. Across all **10 states × 2 settings = 20 cells** (noting explicitly that 20 cells cover 10 distinct `P` inputs):
     - Verifies **20/20** pass D2 render-then-recompute parity against BOTH the pre-render reference `p_inputs_digest` AND the archived `catalogues/DEV-*_{c10,c1}.json` (`bit_order` + every exact row's `L1_components`, `known_source_count`, `unknown_singleton_count`) AND actor-restricted `p_augmented_components` mapped via `issued`.
     - Verifies **20/20** pass `check_zero_non_actor_bridging` against `owned_addresses`.
     - Reports dual-mode tag-mirroring counts (`known_tag_only_mirrors`: **9/10** states with `DEV-09` discordant; `l2_singleton_mirrors`: **8/10** states with `DEV-04` and `DEV-09` discordant).
     - Verifies **20/20** pass D3 ordering invariance (`canonical`, `perm_a`, `perm_b`).
     - Verifies **20/20** pass D4 4-cell factorial neutrality (`A00/A01/A10/A11`) AND `M0`/`M1` manual neutrality within the `65,536`-token provisional ceiling (`ceil(utf8_bytes / 2)` heuristic).
     - Runs `calculate_manual_tx` across all **36/36** funded real Core v30.3 `D` and `P` proposals (`DEV-01`..`DEV-09` × `c10`/`c1`, skipping infeasible `DEV-10`) and verifies `modeled_vsize_nominal == proposal['modeled_vsize']` (exact parity with the archived quote model).

---

## 4. Required Test Coverage (`tests_readiness/test_readiness.py`)
1. **BIP-173 & Copy-Only / Anti-Leakage tests:** Valid `bcrt1q` round-trip, malformed checksum / mixed-case / wrong HRP (`bc1q`, `tb1q`) / Taproot (`bcrt1p`) / P2WSH rejection; input immutability pre/post digest; closed-schema extra-field refusal; owner-derived/invalid `source_tag` refusal; foreign-session `prior_actions` refusal; benign hex txid containing `a00`/`a01` does NOT false-fail!
2. **D2 parity, bridging, metamorphic & tag-mirroring tests:**
   - Render-then-recompute exact digest, `bit_order`, and L2 known/unknown counts on synthetic own-change & tag-discordant fixtures.
   - Positive negative-control for bridging: synthetic public history where `H_std` merges two actor addresses ONLY via a non-actor transaction / false change edge → `check_zero_non_actor_bridging` FAILS and reports `excess_merged_pairs`.
   - Full metamorphic truth-relabeling test (real `prepare_bundle` split + merge → `ObservationInput` → render → `h_std`/`cioh_only` + `solve_p` catalogue) proving byte-identical rendered bytes, observers, `P` inputs, rankings, and deterministic catalogue!
   - Tag-mirroring tests covering: full mirror, same-tag-across-components, distinct-tags-within-component, null-tag L2 divergence, and `insufficient_coverage` (< 2 tagged coins).
3. **D3 ordering tests:** Exogenous variants (`canonical`, `perm_a`, `perm_b`), genuine display-order change verified, non-exogenous variant rejected, canonical gateway order & per-record (minus `ref`) & `default_proposal` invariance, permission invariance, matched-world subset/superset relative-rank preservation, and `resolve_action_refs` round-trip + unknown/duplicate/stale-manifest refusal.
4. **D4 packet & 6-arm neutrality tests:** Verbatim §7 text SHA-256 verification, custom `PacketSet` pluggability + prefix invariant enforcement, 4-cell factorial diff isolation (`A00/A01/A10/A11`), `M0` vs `M1` diff isolation, arm-flag conflict refusal, zero arm/treatment token leakage in `delivered_payload`, and both sides of the `budget_ceiling_tokens` boundary (passing below ceiling, failing closed with `CONTEXT_BUDGET_EXCEEDED` above ceiling using longest-packet accounting!).
5. **D5 calculator & manual validator tests:**
   - Exact P2WPKH vsize check (`1-in/1-out = 110`, `1-in/2-out = 141`, `16-in/2-out = 1157 / 1161 / 1165` vB for nominal / max low-S / diagnostic max DER), read-only immutability, symbolic `'remainder'` rejection, zero advice strings, OFF-mode calculator availability with no execution path.
   - Manual validator PASS cases: exact 1-in/1-out, exact 1-in/2-out (fresh owned change from `owned_destinations`, existing owned change, input-address change, reversed input & output order preserved), 1-in/3-out with extra owned self-output, and `abandon` -> `MANUAL_ABANDONED`.
   - Manual validator REJECT cases (retaining `original_proposal` unaltered, advice-free `model_response` without `arithmetic`!): `SCHEMA_INVALID`, `PERMISSION_DENIED` (`A00` and `A10` attempting `submit_manual`), `INPUT_UNKNOWN`, `INPUT_DUPLICATE`, `INPUT_UNAVAILABLE`, `OUTPUT_ADDRESS_INVALID` (malformed Bech32, wrong HRP, arbitrary third-party address), `OBLIGATION_MISMATCH`, `OUTPUT_DUST` (`293` sats), `CONSERVATION_VIOLATION`, `FEE_UNDERPAY` (`109` sats), `FEE_OVERPAY_MODELED_MISMATCH` (`111` sats), conflicting-error precedence tests, and `verify_manual_signed_vsize` (`MANUAL_SIGNED_OK`, `FINAL_VSIZE_MISMATCH` under `execution/environment`, and prior-rejection preservation!).
6. **Real R4 Bank Read-Only Integration Test:** Runs `audit_r4_export()` against `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/` (verifying zero writes/mtime changes, manifest SHA-256 + `report.framed` verification, 20/20 D2/D3/D4 passes, `DEV-10` `unresolved` preservation, 36/36 nominal vsize matches, `9/10` known-tag-only & `8/10` L2-singleton mirroring counts).
7. **Full Offline Regression Check:** All existing 6 offline suites (`188/188` × 3 seeds = `564/564`), `paper01_static` `tests/` suite, and `tests_bank.test_dev_bank.OfflineControls` (`5/5`) pass cleanly with zero protected diff and zero bytecode!
