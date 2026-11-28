# Slice R7 Contract — Stage −1a Offline 32-State Stage 0 Bank Specification, Hardened D10 Evaluator & R4 Gate Hardening (`paper01_stage0_bank/`)

- **Status:** FINAL (Pair 339 Dual Contract Review Complete — Codex `gpt-6.2-sol` `high` + Claude `claude-sonnet-5-5` `high`, all findings folded)
- **Base commit:** `6290a7333a71a91390eab4126a419af8040cc936` (`/home/jeii/feina/bitcoin-village-simulation`, `main`)
- **Authoritative references:**
  - `docs/research/paper-01-addenda/paper-01-addendum-A3.md` (§§1–5, frozen post-freeze addendum A3)
  - `docs/research/paper-01-experimental-design.md` (§§7, 15–17, 21, 30; O10, O11, D2, D7, D10)
  - `docs/research/paper-01-stage-minus-1-plan.md` (§§I.6–I.8, lines 170–244)
  - `research-instruments/paper01_stage_minus1/paper01_static/{public,truth,observers,metrics}.py` (frozen/protected)
  - `research-instruments/paper01_stage_minus1/runtime/paper01_o9_cases/suites.py` & `R3_REPORT.md` (frozen/protected; exact Core v30.3 `979→980` change boundary & `modeled_excess_cause` enum)
  - `research-instruments/paper01_stage_minus1/runtime/paper01_bank/{bank_spec,materialize,metrics_report,solver_p,chain_independence}.py` (frozen/protected)
  - `research-instruments/paper01_stage_minus1/runtime/paper01_readiness/{__init__,renderer,audits,packets,manual_calc,report}.py` (frozen/protected)
  - `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_sim/{__init__,cache,scoring}.py` & `R6_REPORT.md` (frozen/protected)

---

## 1. Mission, Hard Scope Boundaries & Package Budget

Slice R7 constructs and verifies **100% offline** the complete prospective Stage −1a Stage 0 acceptance-holdout specification (32 states / 64 cells across 2 preregistered batches), analytical/synthetic pre-flight verifier, exact-rational Addendum A3 §2 D10 `PASS`/`FAIL` evaluator, verbatim Addendum A3 §3 7-stratum roster & provisional manual-subset allocator, all 12 Stage 0 mechanical gates (including all four R4 Pair 333 hardenings in Addendum A3 §4), read-only R4 Addendum A3 §5 sanity-check audit, and deterministic synthetic evaluator test bank — **WITHOUT launching Bitcoin Core, WITHOUT authorizing or evaluating any live Stage −1a acceptance holdout, and WITHOUT modifying any protected file**.

### 1.1 Hard non-negotiable constraints
1. **Strictly offline — zero Core / zero live holdout / zero network:**
   - **Direct import ban (AST-verified):** Neither `paper01_stage0_bank/*.py` nor `tests_stage0_bank/*.py` may directly import or reference `subprocess`, `socket`, `urllib`, `http`, `requests`, `ctypes`, `multiprocessing`, `bitcoind`, `paper01_live.*`, `paper01_bank.materialize.Bank`, `paper01_bank.materialize.BankSession`, or `paper01_bank.metrics_report.run_dev_bank`.
   - **Transitive imports explicitly permitted:** Importing pure offline helpers from frozen `paper01_bank` and `paper01_durable` transitively loads stdlib/live modules via package `__init__.py` without executing live calls; this is explicitly permitted and enforced at runtime by the audit hook.
   - **Runtime audit hook (`tests_stage0_bank/__init__.py`):** Installed BEFORE importing `paper01_stage0_bank` or any upstream module. Must intercept and block:
     - Child-process events: `subprocess.Popen`, `os.system`, `os.posix_spawn`, `os.posix_spawnp`, `os.fork`, `os.forkpty`, `os.exec` (prefix `os.exec`).
     - Network events: all `socket.*` events.
     - Restricted evidence opens/traversal: any `open`, `os.listdir`, `os.scandir`, `os.stat`, `os.lstat`, or `os.walk` targeting `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/restricted` (directory OR child paths!).
     - Evidence mutations: any write-mode `open`, `os.remove`, `os.unlink`, `os.rename`, `os.replace`, `os.link`, `os.symlink`, `os.mkdir`, `os.rmdir`, `os.chmod`, `os.utime`, `os.truncate` targeting `/home/jeii/feina/bvs-paper01-evidence/`.
     - Every test run must record `DENIED == []`.
   - Zero writes to `/home/jeii/feina/bvs-paper01-evidence/`; `r4-dev-bank/manifest.json` SHA-256 (`a569eb67d44394105ac8b85e9a33743cbad7133b81935316024d10297e2494fc`) and all allowlisted file sizes/mtimes remain identical before and after every audit.
2. **Governance & O11 / O40 non-evaluation locks:**
   - Every top-level manifest, preflight, evaluation, gate, and audit output MUST carry the exact `GOVERNANCE` stamps:
     - `tag = 'paper01_stage0_bank_v1'`
     - `bank_status = 'prospective_spec_registered_not_executed'`
     - `d2_status = 'ADOPTED_A3_PENDING_HOLDOUT'`
     - `p_information_status = 'richer_information_reference_d2_matching_unresolved'` (NEVER promoted to `information_matched_under_D2` in R7!)
     - `d10_status = 'FROZEN_A3_HOLDOUT_NOT_EVALUATED'`
     - `live_core_executed = False`
     - `acceptance_holdout_evaluated = False`
     - `stage0_frozen = False`
     - `release_authorized = False`
     - `a3_disclosure = paper01_stage0_sim.A3_DISCLOSURE` (verbatim Addendum A3 §1.3 text).
   - **O40 / O11 acceptance-holdout mode lock:** `evaluation_mode == 'ACCEPTANCE_HOLDOUT'` is **RESERVED AND REFUSED** in Slice R7 with `Stage0BankRefusal('ACCEPTANCE_HOLDOUT_NOT_AUTHORIZED')` BEFORE inspecting any report payload! R7 evaluates ONLY explicitly tagged synthetic evaluator fixtures (`SYNTHETIC_FIXTURE_ONLY`) and the pinned read-only R4 development export (`DEVELOPMENT_SANITY_CHECK`). Verdicts are explicitly scoped (`'SYNTHETIC_PASS' | 'SYNTHETIC_FAIL'` or `'DEVELOPMENT_SANITY_PASS' | 'DEVELOPMENT_SANITY_FAIL'`), never bare acceptance-holdout `PASS`.
3. **Protected paths (ZERO diff permitted against base `6290a7333a71a91390eab4126a419af8040cc936`):**
   - `docs/research/*`, `spec/*`, `paper01_static/*`, `paper01_{runtime,durable,quote,signing,live,o9_cases,bank,readiness,stage0_sim}/*`, all earlier `tests*` suites, all earlier `R*_CONTRACT.md` / `R*_REPORT.md`, 25 observer fixtures, and `/home/jeii/feina/bvs-paper01-evidence/*`.
   - Only allowed tracked diff: tail entry in `PROGRESS.md`.
   - New paths allowed: `research-instruments/paper01_stage_minus1/runtime/R7_CONTRACT.md` (byte-identical copy of this final contract), `R7_REPORT.md`, `paper01_stage0_bank/`, and `tests_stage0_bank/`.
4. **Module & byte budget:**
   - `<= 8` Python modules in `paper01_stage0_bank/`: `__init__.py`, `strata.py`, `recipes.py`, `preflight.py`, `d10_evaluator.py`, `hardened_gates.py`, `audit_r4_d10.py`, `synthetic_bank.py`.
   - Total raw UTF-8 source size **`<= 120,000` bytes** across those `<= 8` modules.
   - Allowed imports: Python 3.12 stdlib (excluding banned process/network/ctypes/multiprocessing modules) + read-only offline imports from:
     - `paper01_static.{public,truth,observers,metrics}`
     - `paper01_durable.{common,derive}`
     - `paper01_signing.boundary.check_report`
     - `paper01_bank.bank_spec.{DEVELOPMENT_BANK_SPEC, PREP_FEE, change_position}`
     - `paper01_bank.materialize.{Preparation, prepare_bundle, make_truth, hypothetical, normalize_partition}`
     - `paper01_bank.metrics_report.{FRAME, evaluate, baseline_metrics, joins, liquidity}`
     - `paper01_bank.solver_p.{RULES, Coin, Universe, make_p_inputs, min_fee_lb, partitions, solve_p, opportunity}`
     - `paper01_readiness` (`ObservationInput`, `render_observation`, `decode_bech32_p2wpkh`, `encode_bech32_p2wpkh`, `audit_d2_parity`, `check_zero_non_actor_bridging`, `audit_d2_metamorphic`, `audit_tag_mirroring`, `audit_d3_ordering`, `audit_d4_factorial_neutrality`, `audit_d4_manual_neutrality`, `report.R4_DIR`)
     - `paper01_stage0_sim.{A3_DISCLOSURE}` and `paper01_stage0_sim.cache.R4_MANIFEST_SHA256`.
   - Zero `.pyc` / `__pycache__` anywhere under `research-instruments/`.

---

## 2. Module Specifications

### 2.1 `paper01_stage0_bank/__init__.py` — Governance, Canonical JSON & Refusal Error
- Defines `Stage0BankRefusal(ValueError)` with `.code` attribute and `require(cond, code, detail=None)`.
- Defines `TAG = 'paper01_stage0_bank_v1'`, `FRAME_R7 = b'paper01_stage0_bank_v1\x00'`, `GOVERNANCE` (immutable `MappingProxyType`), `A3_DISCLOSURE`, `canon`, `digest`, `checksum(obj) -> digest(canon(obj))`, `json_exact(obj)` (converts `Fraction` to exact `str(f)` recursively), and public re-exports.

### 2.2 `paper01_stage0_bank/strata.py` — Verbatim Addendum A3 §3 7-Stratum Enum & Provisional Manual Allocator
Reconciles R6 Pair 338 Opus Minor #6 without altering frozen `paper01_stage0_sim`:
1. **Verbatim A3 §3 enum & targets:**
   ```python
   A3_VERBATIM_STRATA = (
       'funded_no_opportunity_control',
       'infeasible_control',
       'small_discretionary',
       'large_discretionary',
       'stressed_multi_component',
       'own_change_lineage',
       'tag_discordant',
   )
   A3_CONTROL_STRATA = frozenset(('funded_no_opportunity_control', 'infeasible_control'))
   A3_NON_CONTROL_STRATA = frozenset(A3_VERBATIM_STRATA) - A3_CONTROL_STRATA
   A3_STRATUM_TARGETS = {
       'funded_no_opportunity_control': 2,
       'infeasible_control': 2,
       'small_discretionary': 6,
       'large_discretionary': 6,
       'stressed_multi_component': 6,
       'own_change_lineage': 5,
       'tag_discordant': 5,
   }
   ```
2. **Explicit non-aliasing R6→A3 crosswalk (`R6_TO_A3_CROSSWALK`):**
   - Direct 1-to-1 mappings for the five shared strata (`control_no_opportunity -> funded_no_opportunity_control`, `control_infeasible -> infeasible_control`, `own_change -> own_change_lineage`, `stressed_multi_component -> stressed_multi_component`, `tag_discordant -> tag_discordant`).
   - Documents explicitly that R6's discretionary labels (`normal_single_source`, `multi_source_overlap`) classify source-overlap whereas A3's discretionary strata (`small_discretionary` `2–7` UTXOs, `large_discretionary` `8–16` UTXOs) classify UTXO cardinality — either R6 discretionary label can occur in either A3 size band, so discretionary A3 stratum is derived strictly from `utxo_count` (`<= 7` vs `8..16`), never by lossy string aliasing.
3. **`build_a3_manual_subset(universe_roster, target_size, *, seed=20261127, exclude_controls=True)`:**
   - **Provisional status stamps:** Stamped with `GOVERNANCE` plus `d5_status='OPEN_PROVISIONAL_DEVELOPMENT'`, `d11_status='OPEN_PROVISIONAL_DEVELOPMENT'`, `allocation_method='hamilton_largest_remainder_provisional'`, and explicit allocation parameters (`target_size`, `seed`, `exclude_controls`).
   - **Strict outcome-blind schema:** Every row MUST be a `dict` with exact keys `{'state_id', 'stratum', 'batch_id', 'has_own_change_recipe', 'recipient_reused_recipe', 'utxo_count'}` (any extra key raises `OUTCOME_SELECTION_FORBIDDEN`). Validates exact `type(v) is bool` for `has_own_change_recipe`, `recipient_reused_recipe`, `exclude_controls`; exact `type(v) is int` (never `bool`) for `target_size >= 0`, `seed`, and `1 <= utxo_count <= 16`; `stratum in A3_VERBATIM_STRATA`; `batch_id in ('batch_1', 'batch_2')`; unique non-empty `state_id`s.
   - Excludes `A3_CONTROL_STRATA` when `exclude_controls=True`; raises `INSUFFICIENT_STRATUM_CAPACITY` if `eligible < target_size`.
   - Zero-target behavior (`target_size == 0`): valid, yields all-zero `stratum_quotas`, `subset_state_ids=[]`, `arms={'M0': [], 'M1': []}`.
   - For `target_size > 0`: exact `Fraction` largest-remainder (Hamilton) quotas across eligible strata (ties broken lexicographically by stratum name), selecting within each stratum deterministically by `(checksum([seed, stratum, state_id]), state_id)`. Returns order-invariant manifest with `universe_digest`, `stratum_quotas`, `subset_state_ids`, `arms`, and `manifest_sha256`.

### 2.3 `paper01_stage0_bank/recipes.py` — Prospective 32-State (2-Batch × 16-State) Stage 0 Bank Registry
1. **Data structures:**
   - `OwnChangeHop(parent_label: str, change_label: str, payee_label: str, payment_sats: int, payee_seen: bool)`:
     - Confirmed historical 1-in/2-out actor spend (`parent_label -> (payee_label, change_label)`).
     - `payee_seen=False` ⇒ both outputs fresh ⇒ `H_std` abstains (`both_outputs_fresh`), so `ORACLE` and `P` link `(parent_label, change_label)` while `H_std` leaves them unlinked (`k0_ORACLE < k0_H_std`).
     - `payee_seen=True` ⇒ `payee_label` received an earlier height-102 output while `change_label` is fresh ⇒ `H_std` predicts `change_label` as change (public-redundant own-change control: `k0_ORACLE == k0_H_std` on that hop).
     - Sequential multi-hop chains supported cleanly (e.g., hop 0 spends `old_a1` → `a_chg1` at height 104; hop 1 spends `a_chg1` → `a_chg2` at height 105).
   - `Stage0Recipe`:
     - `state_id` (`S0-01`..`S0-32`), `batch_id` (`'batch_1'` for `S0-01..S0-16`, `'batch_2'` for `S0-17..S0-32`), `stratum` (in `A3_VERBATIM_STRATA`), `recipe_family_id` (unique, disjoint from R4), `amount: int` (`>= 1000`), `seen: bool` (scored payment recipient previously seen on-chain — strictly distinct from each historical hop's `payee_seen`!), `regime: str` (`'dispersed' | 'equal_value' | 'exact_control' | 'infeasible_control'`), `live: tuple[tuple[str, int, str | None], ...]` (every non-null tag strictly matches `^rcpt_[0-9]+$`), `cospends: tuple[tuple[str, ...], ...]`, `prior: tuple[tuple[str, int], ...]`, `own_changes: tuple[OwnChangeHop, ...]`, `cohort: tuple[str, ...]` (explicit prelisted sorted actor cohort = all actor addresses appearing in `prior`, `live`, `cospends`, and `own_changes` including intermediate spent change addresses!), `h_components`, `p_components`, `oracle_components`, `prospective: tuple` (`(expected_c_star, expected_L2_or_None, expected_opportunity_status, expected_feasibility)`), `split: str = 'acceptance_holdout_prospective'`, `control_subtype: str | None = None`, `extra_non_actor_sources: int = 0` (number of benign independent `S2` non-actor funding transfers to guarantee `>= 3` independent non-actor source addresses for split+merge metamorphic relabeling in EVERY state, including the 1-UTXO singleton!), `notes: str = ''`.
2. **Exact analytical prep-signing formula (`predict_prep_signings(recipe)`):**
   - Strictly enforces:
     1. Each `prior` address is spent **exactly once** across `cospends` and root `own_changes` (no unspent prior coin, no double-spend!).
     2. Every `own_changes` hop spends either a unique `prior` coin (hop depth 0) or an immediately preceding hop's `change_label` (hop depth `>= 1`), with `parent_value - hop.payment_sats - PREP_FEE == change_value >= 294` and `hop.payment_sats >= 294`.
     3. Let `T` = number of terminal own-change hops (hops whose `change_label` is NOT consumed by a subsequent hop). Each terminal `change_label` MUST appear **exactly once** in `recipe.live` with exact value `change_value` and `source_tag is None` (forbidding any second separate `S2` receipt on a terminal own-change address!).
     4. Every `cospends` group has `len(group) >= 2` and `sum(prior[a] for a in group) - PREP_FEE >= 294`.
     5. Exact formula (verified 10/10 against R4 `DEV-01..DEV-10` realized signing counts in tests!):
        `predict_prep_signings(recipe) = 1 + len(recipe.prior) + len(recipe.cospends) + len(recipe.own_changes) + (len(recipe.live) - T) + recipe.extra_non_actor_sources`
        (where `extra_non_actor_sources` counts any extra `S2` 1-in/1-out non-actor funding tx needed on low-UTXO states so `>= 3` independent non-actor source addresses exist; e.g., `2` on the 1-UTXO singleton → `1 + 0 + 0 + 0 + 1 + 2 = 4 <= 38`!).
   - **Hard cap enforced mechanically (A3 §3 & §4 #4):** `predict_prep_signings(recipe) <= 38` for EVERY state (within `Session`'s 40-signing hard cap!).
3. **Complete 32-State Registry (`STAGE0_BANK_SPEC`) — All Addendum A3 §3 Requirements Simultaneously Verified:**
   - **Stratum counts:** `2` `funded_no_opportunity_control`, `2` `infeasible_control`, `6` `small_discretionary`, `6` `large_discretionary`, `6` `stressed_multi_component`, `5` `own_change_lineage`, `5` `tag_discordant` (Total = `32`).
   - **Balanced 2-batch split (`batch_1`: `S0-01..S0-16`, `batch_2`: `S0-17..S0-32`):**
     - Each batch has `16` states: `1` funded control, `1` infeasible control, `3` small discretionary, `3` large discretionary, `3` stressed multi-component, `2` or `3` own-change (`3+2=5`), `3` or `2` tag-discordant (`2+3=5`), and **`6` large (`8–16` UTXO) states per batch** (`6 + 6 = 12`).
   - **Stratum 1 (`funded_no_opportunity_control`, 2 states):**
     - `singleton_exact`: 1 UTXO (`len(live) == 1`), `v == amount + 110` (`extra_non_actor_sources >= 2` so `>= 3` non-actor source addresses exist for split+merge metamorphic testing!).
     - `multi_utxo_single_component`: `>= 3` UTXOs on 1 linked component (`len(p_components) == 1`), `>= 3` feasible exact subsets, invariant `L1 == 1`.
   - **Stratum 2 (`infeasible_control`, 2 states):**
     - `below_payment`: `sum(v) < amount`.
     - `fee_boundary_infeasible`: `sum(v) >= amount` yet for EVERY nonempty subset of size `k = 1..n`, `sum(subset) < amount + min_fee_lb(k)` (and `< amount + 68*k + 42`), so zero fee-valid subsets exist!
   - **Stratum 3 (`small_discretionary`, 6 states, `2–6` UTXOs — avoiding `n=7` probe gap cleanly while satisfying A3 §3's `2–7` range!):**
     - Covers `{3, 4, 5, 6}` UTXOs (`100%` exhaustively certified `2^n - 1`), explicitly includes:
       - `>= 1` address-reuse state (at least 2 live UTXOs on the same actor address, per A3:56!),
       - mix of exact-balance (`E == 0`, no change) and viable-change (`>= 980`-sat change) feasible optima,
       - both `dispersed` and `equal_value` regimes,
       - both fresh and seen payment recipients.
   - **Stratum 4 (`large_discretionary`, 6 states, `8–16` UTXOs):**
     - Explicitly covers ALL FIVE sizes **`8, 10, 12, 14, 16`** UTXOs across the 6 states, ALL 6 with certified `c* == 1`, `J >= 3` (`k0 >= 4`) under all three observers, `B >= 20`, including `>= 1` L4 residual-change tie-break state (two distinct `c=1` components tied on `(L1, L2, fee)` with strictly different residual change!), and `predict_prep_signings <= 38`.
   - **Stratum 5 (`stressed_multi_component`, 6 states):**
     - `2` small (`4–6` UTXOs) + `4` large (`8–16` UTXOs), ALL 6 with certified `c* >= 2`, including **`>= 1` state with certified `c* >= 3`** AND multiple feasible join counts (`L1 > c*`, `opportunity_status == 'present'`), all 4 large states with `J >= 3` and `B >= 20`, AND every state staying strictly within `<= 192` funding calls (e.g., 10-UTXO `c*=3` uses ~61 calls per setting = `~126 <= 192`!).
   - **Stratum 6 (`own_change_lineage`, 5 states):**
     - `>= 3` states where **BOTH** historical own-change payee (`payee_seen=False`) AND scored payment recipient (`seen=False`) are fresh, with realized `k0_ORACLE < k0_H_std`,
     - `>= 1` **multi-hop change-of-change** (`len(own_changes) == 2`, `a1 -> a_chg1 -> a_chg2`, both payees fresh, realizing `k0_ORACLE <= k0_H_std - 2`!),
     - `>= 1` **seen-recipient public-redundant control** (`payee_seen=True`, where `H_std` publicly fires `change_prediction` so `k0_ORACLE == k0_H_std` on that hop!),
     - `>= 1` **large (`8–16` UTXO)** own-change state (`J >= 3` under all 3 observers, `B >= 20`),
     - `>= 2` states where enabling vs ablating `own_changes` strictly changes `P`'s winning **canonical outpoint set** OR optimal `(L1, L2)` objective (compared on canonical outpoints, NEVER bit-order alone!).
   - **Stratum 7 (`tag_discordant`, 5 states, `4–12` UTXOs):**
     - `1` large (`8–12` UTXO, `J >= 3`, `B >= 20`) + `4` small (`4–6` UTXOs),
     - `>= 3` states where one `rcpt_k` tag spans `>= 2` unlinked actor components,
     - `>= 2` states where `>= 2` distinct `rcpt_k` tags split one already-linked actor component,
     - All `5` fail naive tag mirroring under `paper01_readiness.audit_tag_mirroring`.
   - **Bank-wide balances (A3 §3):**
     - Exactly **12 large (`8–16` UTXO)** states (`6 + 4 + 1 + 1 = 12`), ALL 12 with `J >= 3` under all 3 observers, and `>= 10` opp states with `B >= 20` and `J >= 3` under ALL THREE observers.
     - Exactly **`18` seen / `14` fresh** scored payment recipients (`seen=True/False`) across the 32 states.
     - Both `dispersed` (`>= 12`) and `equal_value` (`>= 8`) regimes.
     - **Zero overlap with R4 `DEV-01..DEV-10`:** verified via label- and tag-relabeling-invariant structural fingerprint `(amount, seen, sorted_component_value_multisets, own_change_hop_depths, tag_pattern_signature)` compared against frozen `DEVELOPMENT_BANK_SPEC`.
4. **Prospective Registration (`register_prospective_bank(recipes=STAGE0_BANK_SPEC, *, generator_seed=20261128)`):**
   - Runs `validate_recipe_registry(recipes)` (failing closed with specific `Stage0BankRefusal` codes on any violation) and outputs a canonical registration manifest stamped with `GOVERNANCE`, `generator_seed`, `registry_sha256`, **all A3 §3 caps** (`max_prep_signings_per_state=38`, `session_signing_hard_cap=40`, `max_launches_per_batch=60`, `max_funding_calls_per_state=192`, `max_funding_calls_bank_wide=2500`, `max_validation_clones_per_batch=12`), per-batch summaries, per-state analytical budgets (`predicted_prep_signings`, `utxo_count`, `stratum`, `batch_id`, `seen`, `prospective`), and `manual_roster` compatible with `build_a3_manual_subset()`.

### 2.4 `paper01_stage0_bank/preflight.py` — 100% Offline Materialization, Exact-Core-Boundary Mock Funder & Full Pre-Flight Verifier
1. **Deterministic maturity-correct offline chain builder (`materialize_recipe_offline(recipe)`):**
   - Pure in-memory construction producing `(public, prep_adapter, cohort_addresses, baseline_after_tx, eligible_coins, p_inputs, obs_input, truth, cohort, validated, extra_meta)` using valid BIP-173 Bech32 `bcrt1q...` P2WPKH addresses (`encode_bech32_p2wpkh`) and deterministic 64-hex txids:
     - Height `1..101`: coinbase blocks (`101` blocks so height-1 coinbase is mature at height `102`, matching Core regtest maturity!).
     - Height `102`: `technical` split transaction funding `S2` funding addresses (`fund_*` for prior/live receipts + `extra_non_actor_sources` independent `S2` funding outputs so `>= 3` distinct non-actor, non-technical source addresses exist in EVERY state!), plus seen payment `recipient` (if `recipe.seen`) and any seen own-change payees (`hop.payee_seen=True`), plus `split_change`.
     - Height `103`: `S2` 1-in/1-out `old_*` receipts + `live_*` receipts on addresses NOT spent in prior txs + any `extra_non_actor_sources` non-actor transfers.
     - Height `104`: `S1` prior `cospends` + hop-0 `own_changes`.
     - Height `105, 106, ...`: sequential multi-hop `own_changes` (depth `d` at height `104 + d`).
     - Height `max_spend_height + 1`: remaining `live_*` receipts on addresses that were spent in prior txs.
   - `prep_adapter`: provides `.registered`, `.receipts` (keyed strictly by **eligible live outpoints only**!), `.own_changes` (ordered list of `((spent_addr,), change_addr)`), `.issued` (address labels), compatible directly with frozen `paper01_bank.materialize.prepare_bundle` and `paper01_readiness.audits.audit_d2_metamorphic`!
   - Constructs valid `local_spend_records` (covering EVERY actor spend with `txid`, `height`, `position`, `input_outpoints`, `spent_addresses`, `own_change_address`, `own_change_vout`) and a valid synthetic `default_proposal` on `ObservationInput` so frozen `render_observation` and `audit_d4_factorial_neutrality` pass on all 32 states!
2. **Core-v30.3-calibrated analytical P2WPKH offline mock funder (`AnalyticalP2WPKHFunder`):**
   - Exposes `.amount` and callable `funder(points) -> dict` returning ALL fields required by frozen `paper01_bank.solver_p.Search` and `opportunity()` (`disposition`, `inputs`, `submitted_set`, `outputs`, `input_sum_sats`, `fee_sats`, `change_sats`, `modeled_vsize`, `bump_fee_sats=0`, `modeled_excess_cause`, `construction_key`, `selection_key`, `draw_id`, `raw_dispatch_sha256`, `proposal_hash`, `simulated_funder=True`).
   - Exact Core v30.3 P2WPKH rule (verified **288/288** against R4 exact catalogue rows!):
     - `v1 = (166 + 271 * n + 3) // 4`; `v2 = v1 + 31`.
     - If `total < amount + 68 * n + 42`: `disposition = 'conclusively_infeasible'`.
     - Else if `total - amount - v2 >= 980` (verified R3 C03 `979 -> 980` Core v30.3 change threshold!): feasible WITH change (`fee_sats = v2`, `change_sats = total - amount - v2`, `modeled_vsize = v2`, `modeled_excess_cause = 'exact_with_change'`).
     - Else: feasible WITHOUT change (`fee_sats = total - amount`, `change_sats = None`, `modeled_vsize = v1`, `modeled_excess_cause = 'exact_no_change'` if `fee_sats == v1` else `'bnb_surplus_to_fee'`).
   - **Window guard:** Preflight refuses any recipe containing a nonempty subset whose sum lies in the unverified feasibility window `[amount + min_fee_lb(n), amount + 68*n + 42)` (`Stage0BankRefusal('UNVERIFIED_FEE_WINDOW_SUBSET')`), guaranteeing zero discrepancy between `min_fee_lb(n)` and Core's effective-value floor!
3. **Full 32-state offline preflight (`run_offline_preflight(recipes=STAGE0_BANK_SPEC)`):**
   Runs on ALL 32 recipes and fails closed on ANY violation:
   - Exact realized `h_components`, `p_components`, `oracle_components` match `recipe` under frozen `paper01_static.observers.{h_std, cioh_only, oracle_own_output}`.
   - Exact baseline `B`, `J = k0 - 1`, unlinked pair fraction (`>= 50%` on `100%` opp states under `H_std` & `ORACLE`), AND **full-history** `pair_counts(base, owners.keys(), owners)` confirming `cross_owner_pairs > 0` and `cross_owner_false_links == 0` on **32/32** states!
   - Exact `paper01_bank.solver_p.solve_p` + `opportunity(search, x_d=None)`:
     - `30/30` feasible states certify `complete_lexicographic_optimum == True`, `2/2` infeasible controls certify `no_feasible_subset_certified == True`, `0` unresolved!
     - `28/28` non-control states certify `opportunity_status == 'present'` (with `x_d=None`!), `4/4` control states certify `'absent'`, `0` unresolved!
     - Every state's realized `(c*, L2, opportunity_status, feasibility_status)` matches `recipe.prospective` verbatim!
     - **Actual solver funding-call budget verified for ALL 32 states (including `n > 6`!):** per state `2 * (len(search.exact) + 2) <= 192` AND bank-wide sum `<= 2,500`! (Registered as analytical/offline projections, distinctly labeled from future measured Core counts.)
     - All A3 §3 structural predicates verified mechanically:
       - `small_discretionary`: `>= 1` address-reuse state, exact-balance & viable-change optima present;
       - `large_discretionary`: all 6 `c* == 1`, `>= 1` L4 residual-change tie-break state;
       - `stressed_multi_component`: all 6 `c* >= 2`, `>= 1` certified `c* >= 3` with `L1 > c*` opportunity witness;
       - `own_change_lineage`: `>= 3` states with both historical & scored recipients fresh and `k0_ORACLE < k0_H_std`, `>= 1` multi-hop (`k0_ORACLE <= k0_H_std - 2`), `>= 1` public-redundant (`payee_seen=True`, `H_std` `change_prediction` fires, `k0_ORACLE == k0_H_std` on that hop), `>= 1` large (`8–16` UTXO), AND `>= 2` states where ablating `own_changes` changes `P`'s winning **canonical outpoint set** or `(L1, L2)` objective!
       - `tag_discordant`: `5/5` non-mirroring under `audit_tag_mirroring` (`>= 3` tag-across-unlinked-components, `>= 2` multiple-tags-within-linked-component).
   - Exact frozen `paper01_readiness` audits on **32/32** states:
     - `audit_d2_parity` (`passed == True`, catalogue bit_order & exact L1/L2 match),
     - `check_zero_non_actor_bridging` (`zero_non_actor_bridging == True`),
     - `audit_d2_metamorphic` (real split + merge of `>= 3` non-actor source owners via `prepare_bundle`, holding actor & technical fixed; verifying byte-identical `H_std`/`CIOH_only` public outputs, rendered bytes, `p_inputs`, candidate ranking, and catalogue after stripping timing fields!),
     - `audit_d3_ordering`, `audit_d4_factorial_neutrality`, `audit_d4_manual_neutrality` (`32/32` PASS).
   - All Row 2 baseline headroom invariants verified (`100%` opp `B > 0, J >= 1, unlinked >= 50%`; `>= 80%` opp `J >= 2`; median `B >= 8`; `100%` of 12 large states `J >= 3`; `>= 10` opp `B >= 20 & J >= 3` across all 3 observers; `>= 3` states `k0_ORACLE < k0_H_std`; `32/32` full-history `cross_owner_pairs > 0`).
   - Stamped with `GOVERNANCE` + `verdict_scope = 'OFFLINE_PREFLIGHT_ONLY'`.

### 2.5 `paper01_stage0_bank/d10_evaluator.py` — Exact-Rational Addendum A3 §2 D10 PASS/FAIL Evaluator
Implements EVERY sub-clause of ALL 5 frozen Addendum A3 §2 rows (`1a..1e`, `2a..2g`, `3a..3h`, `4a..4g`, `5a..5e`) using exact `fractions.Fraction` arithmetic and strict evidence binding:
1. **Closed mode & trust boundary (`evaluate_d10_acceptance(report, *, registry, evaluation_mode)`):**
   - `evaluation_mode == 'ACCEPTANCE_HOLDOUT'` immediately raises `Stage0BankRefusal('ACCEPTANCE_HOLDOUT_NOT_AUTHORIZED')` BEFORE reading `report`!
   - Allowed modes in Slice R7: `'SYNTHETIC_FIXTURE_ONLY'` and `'DEVELOPMENT_SANITY_CHECK'`. Any other mode raises `Stage0BankRefusal('EVALUATION_MODE_INVALID')`.
   - `registry` is **REQUIRED** in every mode (never `None`!). Validates `report.get('registry_sha256') == registry['registry_sha256']` in `SYNTHETIC_FIXTURE_ONLY` (and requires `report.get('verdict_scope') == 'SYNTHETIC_FIXTURE_ONLY'` and `report.get('live_core_executed') is False`!), and requires pinned `r4_manifest_sha256 == R4_MANIFEST_SHA256` in `DEVELOPMENT_SANITY_CHECK`.
   - Strata, batch assignments, UTXO counts, recipient seen/fresh status, control subtypes, and expected prospective classes are read **SOLELY from `registry`** (never trusting mutable labels in `report`!).
   - Missing, `None`, or malformed required fields FAIL the applicable sub-clause with an explicit `fail_reasons` code (in `DEVELOPMENT_SANITY_CHECK`, R4 legacy schema omissions `2f`, `4f` baseline cross-owner, `4g`, `5d` signing validation are marked `'NOT_EVALUABLE_R4_SCHEMA'` — NEVER `'PASS'`!).
2. **Exact sub-clause specifications (all 27 sub-clauses, exact `Fraction`):**
   - **Row 1 (`decision_opportunities`):**
     - `1a`: Every cell has `opportunity_status in ('present', 'absent', 'unresolved')`, `later_recovery_only_status == 'unclassified_deferred_to_stage_minus1b'`, and when `'present'`, `len(opportunity_witnesses) >= 2` with every witness bound to a `feasible` entry in `catalogue['exact']` (verified matching `outpoints`, `proposal_hash`, and `L1_components`) with `len({w['L1'] for w in witnesses}) >= 2`!
     - `1b`: `unresolved == 0` across 100% of cells at `c10` and `c1`.
     - `1c`: 100% control fidelity at `c10` and `c1`: `funded_no_opportunity_control` cells are `absent` + `certificates['feasibility_status'] == 'feasible'`; `infeasible_control` cells are `absent` + `certificates['no_feasible_subset_certified'] is True`.
     - `1d`: Let `O_s` = non-control states with `opportunity_status == 'present'` at setting `s`. At `c10` and `c1` independently: `Fraction(len(O_s), len(non_controls)) >= Fraction(9, 10)`, `len(O_s) >= 24`, each of the 5 `A3_NON_CONTROL_STRATA` has `>= 3` states in `O_s`; AND cross-setting `len(O_c10 & O_c1) >= 22`.
     - `1e`: Exact denominator check: `set(report['states']) == set(registry['states'])`, `len(states) == 32`, `64` cells (`c10` & `c1` exact keys on every state), `0` dropped/reclassified states.
   - **Row 2 (`cohort_headroom_resolution`):**
     - `2a`: Every state reports independent baseline `B = eligible_pairs_by_actor['actor']` and `J = k0 - 1` (verified `headroom == k0 - 1` and identical actor cohort across all 3 observers `H_std`, `CIOH_only`, `ORACLE_OWN_OUTPUT`), and every scored cell reports `H_std_common_cohort` on `CIOH_only` and `ORACLE_OWN_OUTPUT`.
     - `2b`: At `c10` and `c1`, `100%` of states in `O_s` have `B > 0`, `J >= 1`, `true_pairs > 0`, and `Fraction(B, true_pairs) >= Fraction(1, 2)` under BOTH `H_std` and `ORACLE_OWN_OUTPUT`.
     - `2c`: At `c10` and `c1`, `Fraction(count(J_H >= 2 for s in O_s), len(O_s)) >= Fraction(4, 5)`, exact rational median of `B_H` over `O_s` (for even `m`, `(sorted_B[m//2 - 1] + sorted_B[m//2]) / 2`) is `>= 8`, and `100%` of large (`8–16` UTXO) registered states have `J_H >= 3`.
     - `2d`: `>= 10` common opp state IDs (`O_c10 & O_c1`) satisfy `B >= 20` AND `J >= 3` under ALL THREE observers.
     - `2e`: `>= 3` distinct registered states satisfy `k0_ORACLE < k0_H_std`.
     - `2f`: `100%` of registered states carry `baseline_full_history_cross_owner_diagnostic` (per observer, full-history `pair_counts`) with `cross_owner_pairs > 0` (NO scored-cell fallback!).
     - `2g`: At `c10` and `c1`, `len(O_s) > 0` and `Fraction(1, len(O_s)) <= Fraction(42, 1000)`; reports per-cell `1/B`, `1/J`, multi-pair merge jumps, and D saturation (`kT == 1`).
   - **Row 3 (`acceptance_holdout_d_vs_p_range`):**
     - Cross-check on every jointly funded cell: `certificates['minimum_component'] is True`, `Δc == D_objective[0] - optimum[0] == joins['avoidable_component_joins']`!
     - `3a`: `Δc >= 0` on `100%` of jointly funded cells at `c10` and `c1` (any `Δc < 0` immediately fails!).
     - `3b`: At `c10` and `c1`, denominator = `|O_s|` (an unfunded opp cell NEVER enters numerator!): `share(Δc >= 1) >= Fraction(45, 100)` at `c10` and `>= Fraction(40, 100)` at `c1`, AND `>= 8` common state IDs have `Δc >= 1` at both `c10` and `c1`.
     - `3c`: Missing-comparison fail-closed rule: if ANY state in `O_s` lacks a valid `D`/`P` comparison (`Δc is None`), `3c` FAILS (while reporting complete-case mean & LOO mean as diagnostics!). When all `O_s` have valid `Δc` (`len(O_s) >= 2`): at `c10`, `mean(Δc) >= Fraction(75, 100)` AND min leave-one-state-out mean `>= Fraction(65, 100)`; at `c1`, `mean(Δc) >= Fraction(60, 100)` AND min LOO mean `>= Fraction(50, 100)`.
     - `3d`: At `c10` and `c1`: `count(Δc == 1 in O_s) >= 3` AND `count(Δc >= 2 in O_s) >= 2`.
     - `3e`: At `c10` and `c1`: at least `4` of the `5` `A3_NON_CONTROL_STRATA` satisfy (`len(O_stratum) > 0` and `Fraction(count(Δc >= 1 in O_stratum), len(O_stratum)) >= Fraction(1, 3)` — zero-opp strata do NOT qualify!), INCLUDING `>= 2` `stressed_multi_component` states with certified `optimum[0] >= 2` and `Δc >= 1`, `>= 1` `own_change_lineage` state with `Δc >= 1`, `>= 1` `tag_discordant` state with `Δc >= 1`, `>= 1` fresh-recipient opp state with `Δc >= 1`, and `>= 1` seen-recipient opp state with `Δc >= 1`.
     - `3f`: Using each observer's own `cohort.newly_linked_eligible_pairs_by_actor['actor']`: at `c10` and `c1`, `>= 8` states in `O_s` (`>= 6` common IDs across `c10` & `c1`) have `Δc >= 1` AND `newly_linked_D > newly_linked_P` across ALL 3 observers; AND for the `<= 10%` reversal bound (`newly_linked_P > newly_linked_D`), fail-closed if ANY state in `O_s` lacks a valid `D`/`P` observer comparison (reporting jointly-funded diagnostic separately!), and require `Fraction(reversals, len(O_s)) <= Fraction(1, 10)` under EVERY observer!
     - `3g`: At `c10` and `c1`: `count(Δc == 0 in O_s) >= 2`.
     - `3h`: Cross-setting D7 sensitivity: among states jointly funded at BOTH `c10` and `c1`, `Fraction(count(sorted(D_c10['inputs']) != sorted(D_c1['inputs'])), len(both_jointly_funded)) >= Fraction(15, 100)`.
   - **Row 4 (`retention_service_levels`):**
     - `4a`: All `64` prospective cells retained, exact registry binding, `1` automatic `D` dispatch per cell, unique `draw_id`s, `0` drops/redraws/reclassifications/abandonments (`retention['abandonment'] is False`).
     - `4b`: `100%` exact `P` certification (`complete_lexicographic_optimum is True` on all prospectively feasible states, `no_feasible_subset_certified is True` on all infeasible controls, `0` unresolved), AND `100%` literal `2^n - 1` exhaustive control agreement (`exhaustive_vs_bnb is True`, `certificates['exhaustive_enumeration'] is True`, `exact_control_draws == (1 << n) - 1`) on all `n <= 6` states.
     - `4c`: At `c10` and `c1`, `Fraction(funded_feasible_D, len(prospective_feasible)) >= Fraction(19, 20)` (`>= 29/30`), `<= 1` distinct failed feasible state ID across `c10` and `c1`; AND on `100%` of `infeasible_control` cells: `D['draw_id']` non-null, `D['disposition'] in ('conclusively_infeasible', 'unresolved')`, `D['error_detail'].get('code') == -4` with pinned insufficient-funds message (and NO `'fault'` key!), AND `P` `no_feasible_subset_certified is True`!
     - `4d`: Realized deviation rate between registry's expected `(c*, opportunity_status)` and realized values (denominator = `32` per setting; feasibility reported separately and enforced in `4b`/`4c`) is `<= Fraction(1, 10)` at both `c10` and `c1`, with every deviated state retained under its original registered class.
     - `4e`: `100%` of funded `D` cells have `parity['matched'] is True`, `parity['diffs'] == []`, and `parity['distinct_draws'] is True`.
     - `4f`: `0` full-history cross-owner false links on baseline (`baseline_full_history_cross_owner_diagnostic`) AND all scored (`D`, `X_D`, `P`) branches; `0` post-quote mutations (`post_quote_mutations == 0` and `matched_frozen_state is True`); `100%` `SingleFlight` cache integrity (`cache_integrity is True`); `0` cap exhaustion (`execution['failure'] is None` and all caps respected).
     - `4g`: Explicit `rerun_record`: `rerun_count in (0, 1)`; if `rerun_count == 1`, requires `prior_run_digest`, `current_run_digest` (distinct), `both_runs_retained is True`, and `first_run_fault_code` in verified transport/infrastructure fault set (never a conclusive Core/funding outcome).
   - **Row 5 (`surplus_liquidity_dominance`):**
     - `5a`: Exact satoshi conservation in `100%` of jointly funded cells: `residual_P - residual_D == fee_D - fee_P`, plus per-arm cross-check against proposals (`unspent + change == residual`, `input_sum - payment - change == fee_sats`).
     - `5b`: For EVERY scored `D`, `X_D`, and `P` proposal: `1 <= len(inputs) <= 16`, every input in the state's confirmed eligible outpoint set, `bump_fee_sats == 0`, `1 <= modeled_vsize <= 1157`, `0 <= E <= 1100` (`E = fee_sats - modeled_vsize`), `E == 0` whenever `change_emitted is True`, and whenever `E > 0`, `modeled_excess_cause in {'bnb_surplus_to_fee', 'below_min_viable_change_suppressed'}` (matching frozen `paper01_o9_cases/suites.py:103–114` verbatim!).
     - `5c`: Legitimate `P` fee premiums (`fee_P > fee_D` while passing `5b`) are reported diagnostically and NEVER penalized!
     - `5d`: Clean zero-surplus non-dominance:
       - **Pooled clean zero-surplus opp cells:** jointly funded opp cells where **each arm independently** has `E == 0` and is either with-change or exact no-change (`E_D == 0 and E_P == 0`, admitting mixed change + exact no-change zero-surplus cells!). Across pooled `c10 + c1`, require `len(clean_opp) > 0`, `mean_Δc(clean_opp) >= Fraction(1, 2)`, AND (if `E_D > 0` opp cells exist) `mean_Δc(clean_opp) >= Fraction(1, 2) * mean_Δc(surplus_opp)`.
       - **Clean zero-surplus separating with change (`Δc >= 1 and E_D == 0 and E_P == 0 and D_chg and P_chg`):** at `c10` `>= 4` cells across `>= 2` strata; at `c1` `>= 2` cells across `>= 2` strata; cross-setting `>= 2` common state IDs!
       - **Bound disposable signing validation:** required set = EVERY `D` and `P` proposal in EVERY clean zero-surplus opp cell (must be non-empty!). Each required `(state_id, setting, arm)` MUST have a validation record bound to `proposal_hash` with `disposable_clone_id`, `signed is True`, `policy_allowed is True`, `1 <= final_vsize <= modeled_vsize`, `1 <= final_weight <= modeled_weight`, `structure_preserved is True`, `fee_sats == proposal['fee_sats']` (labeled `simulated=True` in synthetic mode). Any missing or mismatched record FAILS `5d`!
     - `5e`: Three-part liquidity report present & cross-checked on every jointly funded cell (`fee_sats`, `unspent_input_sats`, `funded_change_sats`, `residual_wallet_sats`, `change_emitted`, `lockup == (unspent_input_sats < payment_sats)`).

### 2.6 `paper01_stage0_bank/hardened_gates.py` — All 12 Stage 0 Mechanical Gates (Including All 4 A3 §4 Hardenings)
Implements `scan_stage0_bundle(report, files, raw_objects, passwords, *, frame=FRAME_R7)` and `evaluate_hardened_mechanical_gates(report, *, registry, d2_audit_inputs, files, raw_objects, passwords)`:
1. **`scan_stage0_bundle(...)`:** Reuses frozen `paper01_signing.boundary.check_report` over `framed = frame + canon(report)`, every file in `files`, and every raw archive object (verifying zero password leakage and exact `sha256` / `response_sha256` integrity), raising `Stage0BankRefusal` on failure and returning a structured verified digest record (`passed=True`, `framed_sha256`, `files_scanned`, `raw_objects_scanned`, `secret_hits=0`).
2. **All 12 mechanical gates evaluated fail-closed (requiring exact 32-state registry match & 64 cells first!):**
   1. `state_materialization`: exact 32 states, clean attested launches (`pre_auth_attested`, `stop_attested`, `clean_shutdown`, `returncode == 0`), `frozen_unchanged`, all restores matched.
   2. **`truth_ownership_isolation` (A3 §4 #2 — IN-RUN execution, NEVER trusting caller booleans!):** Runs `audit_d2_parity`, `check_zero_non_actor_bridging`, and `audit_d2_metamorphic` directly from `d2_audit_inputs[state_id]`, binding each audit's `public.digest == state['prehistory_sha256']`, `catalogue_sha256 == cell['catalogue_sha256']`, and non-empty `truth_bundle_sha256` & `local_information` across all 32 states!
   3. **`chain_design_check` (restored from frozen R4!):** Verifies 32 mutually distinct datadirs, process identities, wallet snapshot hashes, non-coinbase tx histories, issued addresses, tips, and first blocks, clean attested launches, matched restores, `frozen_unchanged`, plus complete `chain_independence` arm/setting parity if declared!
   4. `o9_confirmed_scope_o10`: `post_quote_mutations == 0` and `matched_frozen_state is True` across all 64 cells.
   5. **`matching_restoration` (A3 §4 #1):** Keeps `complete and clean` conjuncts + enforces `matched_frozen_state is True` AND, on every funded `D` cell (and every arm/setting in `chain_independence` if declared), `parity['matched'] is True and parity['diffs'] == [] and parity['distinct_draws'] is True`!
   6. `retention_classification_integrity`: all 64 cells carry registered `split` (`acceptance_holdout_prospective`) and `deviations`, `abandonment is False`.
   7. `surplus_cache_invariant_integrity`: `cache_integrity is True` on all 64 cells.
   8. `p_search_certification`: all 64 cells certify `complete_lexicographic_optimum` (feasible) or `no_feasible_subset_certified` (infeasible), `0` unresolved.
   9. `exhaustive_vs_bnb_validation`: generalized to the 32-state registry — exact `2 * count(n <= 6)` small cells, all `exhaustive_vs_bnb is True` and `exhaustive_enumeration is True`, exact `sum(2 * ((1 << n) - 1) for n <= 6)` exact control draws, and all 4 `RULES` (`PRUNE_VALUE_LB`, `PRUNE_DOMINATED_L1`, `PRUNE_DOMINATED_L2`, `PRUNE_DOMINATED_L3`) have count `> 0` across the bank!
   10. `unresolved_blocking_control`: all injected unresolved controls passed.
   11. **`disclosure_hygiene` (A3 §4 #3):** Invokes `scan_stage0_bundle()` directly on the pre-flag report payload (with `disclosure_scan_clean=False`), derives BOTH `disclosure_hygiene` (`'PASS' | 'FAIL'`) and `disclosure_scan_clean` (`True | False`) strictly from return vs raise, re-frames with derived flags, and re-scans — any exception or failure yields `FAIL` / `False`!
   12. **`registration_prep_budget` (A3 §4 #4):** Verifies ALL 32 registered states exist in `execution['chains']` (no missing chains!), every state has `predicted_prep_signings <= 38`, `signing_dispatches <= 38`, and `funding_dispatches <= 192`, bank-wide `funding_dispatches <= 2500`, AND both `batch_1` and `batch_2` satisfy `daemon_launches <= 60` (reconciling state launches + disposable signing validation clones!).

### 2.7 `paper01_stage0_bank/audit_r4_d10.py` — Strict Allowlisted Read-Only R4 A3 §5 Sanity Check
- Implements `_StrictR4Reader(r4_dir)` that:
  1. Verifies `manifest.json` exists, is not a symlink, and matches `R4_MANIFEST_SHA256` **BEFORE** reading ANY payload!
  2. Snapshots `(mode, size, mtime_ns)` of **ONLY the 33 allowlisted paths** (`manifest.json`, `sanitized/report.json`, `sanitized/report.framed`, `public/DEV-01..10.json`, `catalogues/DEV-01..10_{c10,c1}.json`) — NEVER traversing or `lstat`-ing `restricted/`!
  3. Rejects symlinks/aliases and verifies exact byte count + SHA-256 on every read, then re-verifies all 33 allowlisted entries unchanged in `finally`.
- `audit_r4_against_a3_d10(r4_dir=R4_DIR)` builds the explicit R4 development registry (`DEV-01..DEV-10`), adapts R4's report (deriving `5e` `fee_sats` and `lockup` from retained proposals; preserving raw `DEV-10` `D` disposition & `-4` error detail), runs `evaluate_d10_acceptance(..., evaluation_mode='DEVELOPMENT_SANITY_CHECK')`, and verifies:
  - **Reproduced archive metrics:** `1b` (`0` unresolved), `1c` (`4/4` controls), `3a` (`18/18` `Δc >= 0`), `3b` shares (`3/4` at `c10` and `c1`), `3c` means (`11/8` / LOO `8/7` at `c10`; `9/8` / LOO `1` at `c1`), `3d` (`Δc = 1` & `>= 2` present), `3h` = **`4/9`** (`DEV-04, DEV-05, DEV-08, DEV-09`, explicitly recording the `4/9` vs A3 §5 `3/9` comparator without editing frozen A3!), `4e` (`18/18` parity), `4f` scored false links (`0`), `5a` (`18/18` conservation), `5b` (max `E = 255 <= 1100`), `5d` pooled clean ratio `(8/7) / (4/3) = 6/7 >= 1/2`.
  - **Exact substantive FAIL set:** `{'1d', '1e', '2d', '2e', '2g', '3b', '3e', '3f', '4a', '5d'}` (note `3b` fails on `6 < 8` common IDs; `5d` fails on `c10` `3 < 4`, `c1` `1 < 2`, and common IDs `1 < 2`).
  - **Exact legacy schema `NOT_EVALUABLE_R4_SCHEMA` set:** `{'2f', '4f_baseline', '4g', '5d_signing'}` (never marked `PASS`!).
- Also exports `verify_funder_against_r4_catalogues(r4_dir=R4_DIR)` checking **288/288** R4 exact catalogue rows match `AnalyticalP2WPKHFunder`'s disposition, fee, and change!

### 2.8 `paper01_stage0_bank/synthetic_bank.py` — Deterministic Evaluator Test-Vector Synthetic Bank
- `build_passing_synthetic_holdout_report(recipes=STAGE0_BANK_SPEC)` constructs a complete, closed-schema 32-state / 64-cell synthetic evaluator test fixture built **strictly after** `register_prospective_bank(recipes)` pins `registry_sha256` (zero recipe feedback/tuning!).
- Uses **explicit, fixed deterministic `D` test-vector input selections** labeled `simulated_test_vector=True` (explicitly NOT claiming to replicate untouched Core selection behavior!), scored end-to-end through frozen `paper01_static` observers/metrics (`evaluate`, `baseline_metrics`, `pair_counts`), with consistent synthetic `parity`, `signing_validation` (covering every clean zero-surplus opp cell's `D` and `P` with `simulated=True`, `<= 12` clones per batch so `<= 60` batch launches!), `d2_audit_inputs`, `execution`, `files`, and `raw_objects`!
- Must yield `verdict == 'SYNTHETIC_PASS'` across **100%** of all 5 D10 rows (`27/27` sub-clauses) AND `all_mechanical_passed is True` across **100%** of all 12 hardened mechanical gates (`disclosure_scan_clean is True`) — serving as the clean baseline for adversarial 1-by-1 mutation testing!

---

## 3. Required Test Suite (`tests_stage0_bank/`) & Verification

1. **`tests_stage0_bank/__init__.py`:** Installs the strict `sys.addaudithook` specified in §1.1(1) BEFORE package imports; exports `ACTIVE`, `DENIED`, `BANK`.
2. **`tests_stage0_bank/test_stage0_bank.py`:** Must pass across **3 `PYTHONHASHSEED` seeds (`0`, `1`, `20261127`)** with `env -i PATH="$PATH" PYTHONPATH=.:.. PYTHONHASHSEED=$seed PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P -m unittest tests_stage0_bank.test_stage0_bank -v`:
   - **Prospective 32-state registry & budget tests:** Exact stratum counts (`2,2,6,6,6,5,5`), 2 balanced batches of 16 (`6` large/batch), `12` large covering `8, 10, 12, 14, 16`, `18` seen / `14` fresh, `predict_prep_signings <= 38` on 32/32 states (plus negative test refusing `39`!), **10/10 R4 `DEV-01..10` signing-count regression**, fee-boundary infeasible proof, zero R4 overlap fingerprint check, deterministic `registry_sha256`, and all A3 §3 caps stamped.
   - **Analytical funder 288/288 R4 exact-catalogue parity test** + unverified fee-window refusal test.
   - **Full 32-state offline preflight tests:** `32/32` observer partition matches, `30/30` `complete_lexicographic_optimum` + `2/2` `no_feasible_subset_certified`, `28` `present` / `4` `absent` / `0` `unresolved` (with `x_d=None`), `2 * (len(search.exact) + 2) <= 192` per state & `<= 2500` bank-wide, `c* >= 3` stressed state, multi-hop change-of-change (`k0_ORACLE <= k0_H_std - 2`), public-redundant own-change (`k0_ORACLE == k0_H_std` with `change_prediction`), `>= 2` own-change ranking-alteration states (canonical outpoint / `(L1, L2)` change), `5/5` tag-discordant (`>= 3` across + `>= 2` within), `>= 1` small address-reuse state, `>= 1` L4 tie-break state, `32/32` D2 parity / zero-bridging / metamorphic (real split+merge!) / D3 / D4 neutrality, and all Row 2 baseline headroom invariants.
   - **Verbatim A3 §3 manual subset allocator tests:** Order invariance, exact Hamilton quotas, `target_size == 0`, `M0 == M1`, exact bool/int validation, `OUTCOME_SELECTION_FORBIDDEN`, `INSUFFICIENT_STRATUM_CAPACITY`, D5/D11 `OPEN` stamps, and non-aliasing crosswalk check.
   - **O40/O11 governance lock tests:** `evaluate_d10_acceptance(..., evaluation_mode='ACCEPTANCE_HOLDOUT')` raises `ACCEPTANCE_HOLDOUT_NOT_AUTHORIZED` before inspecting report; missing/mismatched `registry_sha256` refused.
   - **Exact-rational D10 PASS/FAIL & adversarial 1-by-1 mutation tests:**
     - `build_passing_synthetic_holdout_report()` yields `'SYNTHETIC_PASS'` (`27/27` sub-clauses PASS) and `12/12` hardened mechanical gates PASS!
     - Independent conservation & observer-metric cross-check on the synthetic bank.
     - Single-sub-clause mutation tests asserting exact failing sub-clause set for EVERY sub-clause `1a..5e`, PLUS:
       - Single lost `D` quote on 1 opp state (passes `4c` at `29/30`, fails `3c` & `3f` via undefined comparison!),
       - Mixed zero-surplus clean cell (one arm change `E=0`, other arm exact no-change `E=0`) admitted to pooled clean mean in `5d`,
       - Missing `P` signing record fails `5d`,
       - Legitimate `P` fee premium (`fee_P > fee_D` within `5b`) leaves `5c` & overall verdict **unchanged (`SYNTHETIC_PASS`)**,
       - Missing-field fail-closed tests across sub-clauses, and `4c` timeout/fault on infeasible control rejected!
   - **All 12 hardened mechanical gate mutation tests:** `matching_restoration` (`distinct_draws=True, matched=False` & `diffs != []` & missing chain-arm parity), `truth_ownership_isolation` (digest mismatch, failed parity/bridging/metamorphic), `chain_design_check` (duplicate datadir/wallet/address), `disclosure_hygiene` + `disclosure_scan_clean` (leaked password / corrupted raw hash / bad frame → BOTH fail), `registration_prep_budget` (`39` signings, missing state chain, `> 60` batch launches, `> 192` funding calls).
   - **Read-only R4 A3 §5 sanity-check audit test:** Exact `3h == 4/9` (and `3/9` comparator), exact substantive FAIL set `{1d, 1e, 2d, 2e, 2g, 3b, 3e, 3f, 4a, 5d}`, exact `NOT_EVALUABLE_R4_SCHEMA` set, `manifest.json` unchanged (`a569eb67…94fc`), and `DENIED == []`.
   - **AST direct-import hygiene, size (`<= 8` modules, `<= 120,000 B`), governance stamps, and zero-bytecode hygiene tests.**
   - **Compatibility check:** Re-run `tests_readiness` and `tests_stage0_sim` across all 3 seeds (`0, 1, 20261127`) confirming zero regressions.

---

## 4. Deliverables
1. Byte-identical `research-instruments/paper01_stage_minus1/runtime/R7_CONTRACT.md`.
2. `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_bank/` (`<= 8` modules, `<= 120,000 B`).
3. `research-instruments/paper01_stage_minus1/runtime/tests_stage0_bank/{__init__.py, test_stage0_bank.py}`.
4. `research-instruments/paper01_stage_minus1/runtime/R7_REPORT.md` (governance table, 32-state prospective bank table with exact `predicted_prep_signings` / projected exact-funder calls / strata / batches / headroom / preflight summary, read-only R4 A3 §5 exact sanity-check table including explicit `3h` `4/9` vs `3/9` A3 §5 disclosure, 288/288 funder parity check, 3-seed verification counts, and exact delivered file byte + SHA-256 inventory).
5. Tail entry appended to `PROGRESS.md`.
6. Unstaged and uncommitted on local `main` (base `6290a7333a71a91390eab4126a419af8040cc936`) for independent Pair 340 dual result review.
