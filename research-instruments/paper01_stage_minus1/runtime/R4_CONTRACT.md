# Slice R4 Contract — Sections I.6 & I.7 Preliminary Stratified Development State Bank, Exact Bounded `P` Solver, & Static Metrics (`paper01_bank`)

- **Status:** FINAL (Pair 332 dual contract review — Codex `gpt-6.2-sol high` + Claude `claude-sonnet-5-5 high` — ALL BLOCKER, IMPORTANT, MINOR, and OPTIONAL findings folded).
- **Pinned Base Commit:** `301ccb01900f71bd5f4bf470de165fa038c7d231` (`bitcoin-village-simulation` `main`, Slice R3 CLOSED).
- **Parent Specs:** `docs/research/paper-01-stage-minus-1-plan.md` (§I.6 lines 170–191, §I.7 lines 192–220, §I.8 lines 223 & 229), `docs/research/paper-01-experimental-design.md` (§7 lines 173–177, §8 line 246, §16 lines 510–535, §17 lines 543–554), frozen `paper01_static/{public.py,truth.py,observers.py,metrics.py,contracts.py}`, `runtime/R3_CONTRACT.md`.
- **Governance & Open-Decision Status (Explicitly Bound to Plan lines 190, 223, 229):**
  - **`bank_status = 'preliminary_development_only_not_frozen'`:** Built strictly as a preliminary development artifact under `plan` line 223 to provide concrete empirical evidence for operator closure of **D2** (local source-tag / own-change contract) and **D10** (static acceptance criteria). These 10 states are permanently `'development'` states, can **NEVER** be reclassified as acceptance holdouts, and do **NOT** constitute a frozen Stage 0 artifact. Any future acceptance-holdout generator and split must be prospectively registered separately AFTER D2 and D10 close and BEFORE any holdout outcome is observed.
  - **`d2_status = 'OPEN_PRELIMINARY_AUDIT_ONLY'`:** All source tags are explicitly labeled provisional, derived strictly from declared actor-local receipt/invoice records (never from evaluator `truth`), and audited here to support D2 closure.
  - **`p_information_status = 'richer_information_reference_d2_matching_unresolved'`:** Until the operator formally closes D2 under the common observation contract, `P` is reported explicitly as a richer-information reference with D2 information matching unresolved (per `plan` line 190), while STILL strictly enforcing zero evaluator/oracle truth leakage!
  - **`d10_status = 'OPEN_REPORT_ONLY'`:** All D10-reserved development metric rows are strictly `REPORT-ONLY` (zero invented numeric thresholds; zero acceptance-holdout evaluation).
- **Operational Scope Boundary & Multi-Run Policy:** Non-root host IPv4 loopback `127.0.0.1:19443`, pre-auth `/proc/<pid>` ownership/listener/lock attestation, per-launch `rpcauth` + `rpcwhitelistdefault=1`, and offline read-only frozen snapshots (reusing `paper01_o9_cases.harness.Session` one fresh session per chain). Export refuses existing destination (`EXPORT_EXISTS`); retain and disclose every live run; never rerun to chase an empirical outcome.

---

## 1. Strict Additive Scope, API, Reuse & Budgets

- **ZERO modifications** to any earlier package, test suite, or protected file:
  - `paper01_static/*` (`observers.py`, `metrics.py`, `public.py`, `truth.py`, `contracts.py`, 25 observer fixtures, pinned notes)
  - `paper01_runtime/*`, `paper01_durable/*`, `paper01_quote/*`, `paper01_signing/*`, `paper01_live/*`, `paper01_o9_cases/*`
  - All earlier test suites (`tests`, `tests_durable`, `tests_profile`, `tests_quote`, `tests_signing_durable`, `tests_signing`, `tests_live`, `tests_o9_cases`), `spec/`, `docs/`, and existing exported evidence (`r2-*`, `r3-*`).
- **Authorized deliverables ONLY:**
  1. `research-instruments/paper01_stage_minus1/runtime/paper01_bank/` (**≤ 6 modules, ≤ 100,000 bytes total**):
     - `__init__.py` — public exports: `BankRefusal`, `DEVELOPMENT_BANK_SPEC`, `run_dev_bank`
     - `bank_spec.py` — complete static literal recipes for all 10 development states (`DEV-01`..`DEV-10`) + `T_probe`/`U_unrelated` chain-independence recipe: ordered block-by-block preparation transactions, signer wallets (`technical`, `S1`–`S4`), logical addresses, per-coin provisional local receipt tags, local own-change records, prelisted baseline cohort addresses, expected `H_std` vs `P`-augmented partitions, and prospective classifications (zero post-FINAL fine-tuning!)
     - `materialize.py` — per-chain `paper01_o9_cases.harness.Session` orchestrator (global deadline/storage/funding/signing/launch accounting, copying passwords/traces/raw archive out of each child session BEFORE `session.cleanup()`!), R4's own multi-block Core-wallet & chain projection (no single-block assumption!), lossless Core-block → `paper01_static.PublicExport` projection, independent `ValidatedTruth` & hypothetical `tip+1` block builder, and pre/post Axis-5 projected side-effect verifier
     - `chain_independence.py` — shared-base-snapshot cloned 3-arm empirical comparison (`shared_target_first`, `shared_target_last`, `per_state_isolated`) on real Core v30.3
     - `solver_p.py` — zero-truth-leakage public+own-change partition builder, exact bounded lexicographic branch-and-bound `P` solver (`L1..L5`) with all 4 provably sound pruning rules, full `2^n - 1` exhaustive enumeration + pruning cross-validator on all 6 small states (`n <= 6`), 3-state exact genuine decision-opportunity classifier, unresolved-candidate certificate-blocking test harness, and 3-tier certificates
     - `metrics_report.py` — unmodified frozen `paper01_static` evaluator (`h_std`, `cioh_only`, `oracle_own_output`, `cohort_metrics`, `common_cohort`, full-history `pair_counts`), §I.7 split mechanical/REPORT-ONLY gate evaluator, `paper01_dev_bank_v1` assembly, full disclosure scanning (`check_report` bound to `paper01_dev_bank_v1\0` + raw JSON & decoded `raw_response_b64` scan across ALL collected passwords), and R4's own atomic `renameat2` verified exporter
  2. `research-instruments/paper01_stage_minus1/runtime/tests_bank/`:
     - `__init__.py`
     - `test_dev_bank.py` (offline solver/pruning/metamorphic truth-isolation/unresolved-blocking unit tests + full live Core v30.3 end-to-end run supporting `PAPER01_R4_EXPORT`)
  3. `research-instruments/paper01_stage_minus1/runtime/R4_CONTRACT.md` (byte-identical to FINAL)
  4. `research-instruments/paper01_stage_minus1/runtime/R4_REPORT.md` (complete empirical development report for D2 & D10 decisions, chain-independence findings, pruning/certificate stats, per-state `D` vs `P` metrics, opportunities, timings, run history, and SHA-256 inventory)
  5. One dated summary entry appended to `PROGRESS.md`.
- **Public entrypoint signature & global ceilings:**
  ```python
  def run_dev_bank(
      bitcoind_path,
      *,
      export_dir=None,
      work_root=None,
      deadline_seconds=3600,
      storage_cap_bytes=2 * 1024**3,
      max_core_funding_calls=2500,
  ) -> dict: ...
  ```
  - **Session boundary rule:** Use ONE fresh `paper01_o9_cases.harness.Session` (child work root under `work_root`) per independent chain (1 base + 3 cloned arms for chain-independence, and 1 per state for `DEV-01`..`DEV-10`). Each individual `Session` stays far below its built-in caps (`<= 5` launches vs 40, `<= 150` funding calls vs 400, `<= 15` prep signings vs 40); global `paper01_bank` enforces `deadline_seconds=3600`, `storage_cap_bytes=2 GiB`, `max_core_funding_calls=2500`, and `max_total_launches=60`, preserving partial catalogues & proof coverage if any cap trips!
- **Standard library + existing `paper01_{static,runtime,durable,quote,signing,live,o9_cases}` only.** Zero third-party packages, zero `shell=True`, zero `bitcoin-cli`, zero `.pyc` bytecode left in repo (`-s -S -B -P`).

---

## 2. Shared-Base Chain-Independence Comparison (`chain_independence.py`)

Addresses `plan §I.6` lines 176–180 cleanly on real Bitcoin Core v30.3 (explicitly labeled an empirical architectural comparison, not a universal proof):
1. **Common Base Snapshot (`chain_indep_base`):** On one `PREP` daemon, create wallets `technical`, `S1` (target actor), `S2` (target source), and `S3` (unrelated actor/source); issue all fixed logical addresses for `T_probe` (`S1`/`S2`) and `U_unrelated` (`S3`/`technical`); mine 101 blocks; confirm one preparation split tx in block `102` creating distinct dedicated funding coins for `T_probe` (owned by `S2`) and `U_unrelated` (owned by `S3`); stop cleanly and freeze `chain_indep_base`.
2. **Three Cloned Arms from `chain_indep_base`** (identical wallet keys, addresses, and base outpoints so target txids match verbatim!):
   - **`shared_target_first`:** Clone base → build & confirm `T_probe` (3-UTXO prehistory: 1 single coin `14,000` on `t_a1`, plus prior co-spend of `t_a2` & `t_a3` followed by live reuse `6,500` on `t_a2` & `6,200` on `t_a3`, obligation `10,000`) in blocks `103..105` → THEN build & confirm `U_unrelated` (`S3` spends its dedicated coin to a fresh `S3` address) in block `106` → freeze → quote `T_probe` (`D` and `X_D` at `c10` and `c1`, verifying exact snapshot restore & zero pre/post quote side effects!).
   - **`shared_target_last`:** Clone base → build & confirm `U_unrelated` in block `103` → THEN build & confirm `T_probe` (identical logical recipe & coins!) in blocks `104..106` → freeze → quote `T_probe` (`D` and `X_D` at `c10` and `c1`).
   - **`per_state_isolated`:** Clone base → build & confirm ONLY `T_probe` in blocks `103..105` (zero `U_unrelated` txs!) → freeze → quote `T_probe` (`D` and `X_D` at `c10` and `c1`).
3. **Attribution & Comparisons Recorded:**
   - Assert identical `T_probe` logical outpoint structure and compare BOTH: (a) target-normalized public lineage, `h_std`/`cioh_only`/`oracle_own_output` partitions on target cohort addresses, and freshness; AND (b) exact chain tip (`height`, `hash`), target UTXO `confirmations`, `PublicExport.digest`, selection/construction keys, `D` & `X_D` funded proposals, and `D` vs `X_D` structural parity (recording independent Core draws as separate observations, never conflating logical equivalence with exact-outpoint replay!).
   - **`chain_design_check` PASS Rule:** Passes ONLY when (i) all 3 arms complete cleanly with exact frozen snapshot restores and zero quote side effects, (ii) the empirical diff (including confirmation/tip/key divergence between `shared_target_first` and `shared_target_last`!) is recorded completely, AND (iii) all 10 bank states (`DEV-01`..`DEV-10`) execute under **`per_state_isolated`** with verified independent per-state process, datadir, wallet, chain genesis/tip, and zero cross-state history contamination!

---

## 3. Core-Block → Frozen `paper01_static` Projection & Truth Wiring (`materialize.py`)

1. **Multi-Block Core Projection (`PublicExport`):**
   - Read every block `height = 1 .. tip_height` via `getblock(blockhash, verbosity=2)` in strict `(height, tx_index)` order; archive raw block JSONs in `raw/`.
   - For coinbase txs (`'coinbase' in tx['vin'][0]`): project `inputs = []`, keep `vout = 0` (`value_sats > 0`, P2WPKH `address` & `script_id`), and omit ONLY a trailing `0`-sat SegWit witness commitment (`vout == len(vout)-1`, `value == 0`, `scriptPubKey.type == 'nulldata'`, `scriptPubKey.hex.startswith('6a24aa21a9ed')`). Assert ZERO subsequent inputs ever reference an omitted vout and record `omitted_coinbase_witness_commitments_count`!
   - For every non-coinbase tx: preserve 100% of outputs `0 .. m-1`, assert strictly positive integer satoshi fee (`sum_in > sum_out`), valid P2WPKH `(address, script_id, script_type='P2WPKH')` bijection, and strictly prior unspent inputs.
   - Build `public_prehistory = PublicExport.from_mapping({'transactions': projected_txs})` (ZERO truth/owner/purpose fields!) and verify `public_prehistory.digest == sha256(paper01_static.public.canonical_json(public_prehistory.to_mapping()).encode()).hexdigest()`.
2. **O10 Confirmed-Only Multi-Block Wallet & Manifest Verification:**
   - Query `listunspent(minconf=1, maxconf=9999999, include_unsafe=False)` on `S1`, `listlockunspent` on `S1`, `getmempoolinfo`, `getwalletinfo`, `getaddressinfo`, `gettxout(include_mempool=True)`, and `getrawtransaction(txid, verbosity=2, blockhash=origin_blockhash)` (using each coin's actual confirming block hash from the multi-block scan!).
   - Assert O10 invariants: `getmempoolinfo.loaded == True`, `getmempoolinfo.size == 0`, `listlockunspent == []`, and 100% of `S1` eligible UTXOs have `confirmations >= 1`, `coinbase == False`, `spendable == True`, `solvable == True`, `safe == True`, `locked == False`, matching the declared static recipe (`bank_spec.py`) in exact count, values, addresses, prior co-spends, address reuse counts, and own-change lineage!
3. **Independent `ValidatedTruth`, Cohort & Hypothetical `tip + 1` Evaluation:**
   - **`owner_classes`:** `'actor': 'actor'`, `'technical': 'technical'`, plus every distinct external source/payee in the state's recipe with class `'source'` (e.g., `'src_1': 'source'`, ..., `'payee_target': 'source'`).
   - **`truth_prehistory`:** Exact coverage of ONLY addresses, outputs, and transactions present in `public_prehistory` (coinbase `payer: None`; every non-coinbase `payer` matches its inputs' owner; unused fresh target recipient and unused registered change address are **ABSENT** from `truth_prehistory` per `truth.py:108`!).
   - **`cohort`:** Static prelisted `actors = {'actor': state_cohort_addresses}` (defined per state in §4: every `S1` actor address appearing on-chain in `public_prehistory`, ALL seen at or before `baseline_after_transaction = last_confirmed_txid`, excluding the new fresh registered change address!), `kind = 'arbitrary_set_arithmetic'`, `enrollment_slots` = exact first-output slot of each cohort address, `conceptual_future_addresses = []`. Validate via `validate_ownership(public_prehistory, truth_prehistory, cohort)`.
   - **Hypothetical proposal (`D`, `P`, or `X_D`):** Append ONE hypothetical block at `height = tip_height + 1, position = 0` with `id = 'hyp_' + proposal_hash[:16]`, `coinbase = False`, canonical sorted funded inputs, exact ordered funded outputs. Build `public_with_tx` and `truth_with_tx` (adding ONLY newly appearing recipient address if fresh with `owner='payee_target', purpose=['payment']`, and newly appearing registered change address ONLY when a change output exists with `owner='actor', purpose=['change']` — adding `purpose='payment'` to an already-seen recipient if reused!). Validate via `validate_ownership(public_with_tx, truth_with_tx, cohort)`.
   - Run unmodified `h_std(public_with_tx)`, `cioh_only(public_with_tx)`, and `oracle_own_output(public_with_tx, truth_with_tx.own_outputs)`; extract baseline partitions `.at(baseline_after_tx)` and final partitions `.at(hyp_tx_id)`; compute `cohort_metrics` for all 3 observers, `common_cohort(cohort['actors'], h_base, obs_base, obs_final)` for `CIOH_only` & `ORACLE_OWN_OUTPUT`, AND a separately labeled **full-history cross-owner diagnostic** via frozen `paper01_static.metrics.pair_counts()` over all observed addresses in `public_with_tx`!

---

## 4. Complete Static Recipes for All 10 Development States (`bank_spec.py`)

**Wallet Role Mapping (within allowed `WALLETS = ('technical', 'S1', 'S2', 'S3', 'S4')`):**
- `S1` = evaluated `actor`; `technical` = miner / coinbase splitter / external payees; `S2` = external funding source wallet (funds dedicated 1-in/1-out source-to-`S1` transfers so `H_std` NEVER falsely merges `S1` with `S2`!).
- **Preparation Pattern (strictly confirmed across blocks `102..tip`, fee `200` sats per prep tx):**
  - **Block `102` (Split):** `technical` spends block-1 mature coinbase (`50 BTC`) creating exact dedicated pre-funding outputs to `S2` (one fresh `S2` address per planned `S2→S1` transfer, value `target + 200` sats, plus `technical` change) AND any prior `technical→payee_seen` payment (for reused-recipient states so `payee_target` is `'seen'` before `t0`!).
  - **Block `103` (Stage-1 Receipts):** `S2` executes individual **1-in → 1-out** transfers (`value_in = v + 200 → v` to `S1`, zero change!) funding initial `S1` addresses (cleanly isolated singletons under `H_std` and `CIOH_only`!).
  - **Block `104` (Prehistory Actions — when a state has prior co-spends or own-change spends):**
    - *Prior co-spend link on `(addr_x, addr_y)`:* `S1` spends its Stage-1 coins on `addr_x` and `addr_y` together in one **2-in → 1-out** payment (`fee=200`) to a fresh `technical` `payee_prev` address → `CIOH` & `H_std` BOTH merge `{addr_x, addr_y}` into one public component! (For 3- or 4-address components, `S1` co-spends all 3 or 4 Stage-1 coins together in one `k`-in → 1-out tx!)
    - *Own-change lineage (`DEV-04`, `DEV-08`):* `S1` spends a Stage-1 coin on `addr_orig` (`v_old`) in a **1-in → 2-out** tx (`fee=200`) to a **FRESH** `technical` `payee_fresh` (`3,000` sats) + fresh `S1` own-change address `addr_chg` (`v_old - 3,200` sats)! Because **both outputs are fresh**, `H_std` ABSTAINS (`both_outputs_fresh`), so `H_std` keeps `{addr_orig}` and `{addr_chg}` **SEPARATE** while `S1`'s local wallet issuance record adds the own-change edge `(addr_orig, addr_chg)` in `P`!
  - **Block `105` (Stage-2 Live Receipts — when a state has reused addresses after Block 104):** `S2` executes individual **1-in → 1-out** transfers delivering the final live eligible UTXOs onto the co-spent / reused `S1` addresses (`addr_x`, `addr_y`, `addr_orig`, etc.)!
- **Provisional D2 Tag Rule (frozen for R4 development audit):**
  - Every `S2→S1` live receipt UTXO receives its declared local invoice/receipt reference (`'rcpt_1'`, `'rcpt_2'`, ...) OR `None` (untagged/unknown) in `local_receipt_records` (stored per `(txid, vout)`, independent of evaluator `truth`!).
  - Every `S1` own-change live UTXO (e.g. `DEV-04` `a_chg`, `DEV-08` `a_chg`) receives `source_tag = None` in `local_receipt_records` (treated as a unique unknown singleton `('unknown', txid, vout)` in `L2`), and its `(spent_input_addrs, change_addr)` edge is recorded in `local_own_change_records` strictly from `S1`'s local spend/issuance log!
- **Prelisted Static Cohort per State:** Every `S1` actor address present on-chain at baseline `t0` (`blocks 1..tip`) — ALL live & prior-spent `S1` addresses in the state (strictly excluding the fresh unused obligation registered change address!).

| State | `n` | Live Eligible `S1` UTXOs `(addr, sats, local_tag)` & Prehistory Links | Recipient | Obligation | Expected `H_std` vs `P`-Aug Comps on Live UTXOs | Prospective `c*`, `L2*`, & Classification |
| --- | ---: | --- | --- | ---: | --- | --- |
| **`DEV-01`** | 1 | `a1`: `10,110` (`rcpt_1`) | Fresh | `10,000` | `H_std`: 1; `P`: 1 (`{a1}`) | `c*=1, L2*=1`, `no_opportunity_feasible` |
| **`DEV-02`** | 3 | `a1`: `15,000` (`rcpt_1`); prior co-spend `{a2,a3}` + live reuse `a2`: `6,500` (`rcpt_2`), `a3`: `6,200` (`rcpt_2`) | Fresh | `10,000` | `H_std`: 2 (`{a1},{a2,a3}`); `P`: 2 | `c*=1, L2*=1`, `positive_feasible` (tests L3 pruning `[a2,a3]`!) |
| **`DEV-03`** | 4 | `a1`: `14,000` (`rcpt_1`); `a2`: `3,450` (`rcpt_2`); `a3`: `3,450` (`rcpt_3`); `a4`: `3,450` (`rcpt_4`). Prior `technical→payee_target` tx in Blk 102 makes `payee_target` `'seen'`! | Reused (`seen`) | `10,000` | `H_std`: 4; `P`: 4 | `c*=1, L2*=1`, `positive_feasible` (`c10` D vs P contrast + `H_std` fires on 2-out `a1`!) |
| **`DEV-04`** | 5 | Prior `S1` 1-in/2-out spend of `a1` (`10,000`) → fresh payee (`3,000`) + own-change `a_chg` (`6,800`, `None`) + live reuse `a1`: `7,000` (`rcpt_1`); prior co-spend `{b1,b2}` + live reuse `b1`: `7,000` (`rcpt_2`), `b2`: `6,800` (`rcpt_2`); fresh `u1`: `6,500` (`None`) | Reused (`seen`) | `12,000` | `H_std`: **4** (`{a1},{a_chg},{b1,b2},{u1}`); `P`: **3** (`{a1,a_chg},{b1,b2},{u1}`) — **own-change STRICTLY merges `{a1,a_chg}`!** | `c*=1, L2*=1`, `positive_feasible` (`{b1,b2}` beats `{a1,a_chg}` strictly on **L2**: `1` vs `2`!) |
| **`DEV-05`** | 6 | Reused `a1` twice: `a1#1=6,100` (`rcpt_1`), `a1#2=6,100` (`rcpt_1`); prior co-spend `{b1,b2}` + live `b1=12,110` (`rcpt_2`), `b2=5,000` (`rcpt_2`); prior co-spend `{c1,c2}` + live `c1=8,000` (`rcpt_3`), `c2=7,000` (`rcpt_3`) | Fresh | `12,000` | `H_std`: 3 (`{a1},{b1,b2},{c1,c2}`); `P`: 3 | `c*=1, L2*=1`, `positive_feasible` (exact `b1` 110 fee vs change, intra-comp reuse!) |
| **`DEV-06`** | 8 | 4 prior co-spent pairs + live reuse: `{a1=18,000, a2=4,000}` (`rcpt_1`); `{b1=7,000, b2=7,000}` (`rcpt_2`); `{c1=6,000, c2=6,000}` (`rcpt_3`); `{d1=5,000, d2=5,000}` (`rcpt_4`) | Reused (`seen`) | `16,500` | `H_std`: 4; `P`: 4 | `c*=1, L2*=1`, `positive_feasible` (8-UTXO, exercises `L1`+`L3`+`VALUE_LB` pruning!) |
| **`DEV-07`** | 10 | 5 prior co-spent pairs + live reuse: `{a1=6,000, a2=5,000}` (`rcpt_1`, sum `11,000`); `{b1=5,800, b2=5,200}` (`rcpt_2`, sum `11,000`); `{c1=5,500, c2=4,500}` (`rcpt_3`, sum `10,000`); `{d1=5,000, d2=4,000}` (`rcpt_4`, sum `9,000`); `{e1=4,500, e2=3,500}` (`rcpt_5`, sum `8,000`) | Reused (`seen`) | `20,000` | `H_std`: 5; `P`: 5 | **`c*=2, L2*=2`**, `stressed_multi_component` (prospective witness `{a1,a2,b1,b2}=22,000`; ALL `c=1` value-pruned!) |
| **`DEV-08`** | 12 | 4 comps of 3 coins: Comp A (`a1=9,000, a2=9,000` co-spent `rcpt_1` + own-change `a_chg=8,000` from prior `a1` spend to fresh payee, tag `rcpt_1`? NO: own-change `None` — OR prior co-spend `{a1,a2,a3}` with `a1=9,000, a2=9,000, a3=8,000` all `rcpt_1` so `L2=1` ties Comp B on L1 & L2 and tests **L4 residual change**!); Comp B (`{b1=11,000, b2=7,000, b3=6,000}` co-spent, `rcpt_2`, sum `24,000`); Comp C (`{c1=6,500, c2=6,000, c3=5,500}` co-spent, `rcpt_3`, sum `18,000`); Comp D (`{d1=5,000, d2=4,500, d3=4,000}` co-spent, `rcpt_4`, sum `13,500`) | Fresh | `21,500` | `H_std`: 4; `P`: 4 | `c*=1, L2*=1`, `positive_feasible` (12-UTXO, Comp B `24,000` beats Comp A `26,000` strictly on **L4 residual change**!) |
| **`DEV-09`** | 16 | 4 comps of 4 coins (prior 4-in co-spends + live reuse): Comp A (`{8500,8500,7000,6000}=30,000`, all `rcpt_1`, `L2=1`); Comp B (`{9000,8000}` `rcpt_2` + `{7500,5500}` `rcpt_3`, sum `30,000`, `L2=2`); Comp C (`{6500×4}=26,000`, all `rcpt_4`, `L2=1`); Comp D (`{5000×4}=20,000`, all `rcpt_5`, `L2=1`) | Reused (`seen`) | `24,000` | `H_std`: 4; `P`: 4 | `c*=1, L2*=1`, `positive_feasible` (**16-UTXO `65,535` universe!** Comp B L2-pruned, Comp D value-pruned, Comp C beats Comp A on L4!) |
| **`DEV-10`** | 4 | 2 prior co-spent pairs + live reuse: `{a1=2,000, a2=2,000}` (`rcpt_1`); `{b1=2,000, b2=2,000}` (`rcpt_2`) | Fresh | `15,000` | `H_std`: 2; `P`: 2 | `no_feasible_subset`, `prospective_infeasible` (sum `8,000 < 15,000`, all 15 subsets infeasible!) |

*(Assert before quoting EVERY state that the materialized `H_std` partition and `P`-augmented partition match the declared recipe! Record any observed deviation from prospective classification as a retained deviation — NEVER relabel prospectively or assert empirical outcomes in mechanical tests!)*

---

## 5. Exact Bounded `P` Solver, Pruning Proofs, Provenance & 3 Certificates (`solver_p.py`)

### 5.1 Zero-Truth-Leakage Boundary & Metamorphic Isolation Test
- `P` accepts ONLY `(public_prehistory, baseline_after_tx, eligible_utxos, local_receipt_records, local_own_change_records, exact_funder)` — NEVER `truth`, `ValidatedTruth`, `VerifiedOwnOutputs`, or `oracle_own_output`!
- `P` computes its partition strictly by taking `paper01_static.observers.h_std(public_prehistory).at(baseline_after_tx)` and unioning ONLY `(spent_input_addrs, change_addr)` pairs from `local_own_change_records`.
- For `L2`: `known_sources = {tag for tag in tags if tag is not None}`, `unknown_singletons = sum(tag is None for tag in tags)`, `L2 = len(known_sources) + unknown_singletons` (report `known_source_count` and `unknown_singleton_count` separately!).
- **Metamorphic Truth-Isolation Test (from materialization onward!):** Construct a consistently relabelled `truth_alt` that merges/splits non-actor `'source'` owner classes (still passing `validate_ownership()`!) and prove `P`'s inputs, augmented partition, candidate rankings, and optima are **100% byte-identical**!

### 5.2 Exact Lexicographic Objective, Proposal Validation & Error Taxonomy
- Minimize `(L1_components, L2_sources, L3_funded_fee_sats, L4_residual_change_sats, L5_canonical_outpoints)` over Core-O9-feasible nonempty subsets `S` (`1 <= |S| <= 16`) under `walletcreatefundedpsbt(inputs=S, add_inputs=False, lockUnspents=False, fee_rate=1, minconf=1, include_unsafe=False, changeAddress=registered_change, changePosition=keyed_pos)`.
- **Mandatory Proposal Validation & Provenance (every Core-evaluated candidate):**
  - Validate every HTTP 200 OK proposal with all `paper01_o9_cases.suites.model()` checks (canonical inputs == exact `submitted_set`, recipient script/amount exact, registered change script & keyed position, satoshi conservation, `version=2`, `locktime=0`, `sequences=4294967294`) BEFORE marking `'feasible'`; any violation is a retained invariant failure!
  - Key the exact-set single-flight cache by R3's domain-separated `construction_key` (`paper01_o9_cases.keys_cache`), recording `selection_key`, `construction_key`, `namespace`, `draw_id`, `raw_dispatch_sha256`, `proposal_hash` (if feasible), and `disposition` on every evaluated catalogue entry!
- **Closed Error Taxonomy:**
  - `'conclusively_infeasible'` ONLY when Core returns HTTP 200 JSON-RPC error `code == -4` with message starting with `'The preselected coins total amount does not cover the transaction target'`.
  - Every other RPC error code/message, non-200 HTTP, timeout, connection error, malformed JSON-RPC, or funding-cap exhaustion is recorded strictly as **`'unresolved'`** (NEVER relabeled `'conclusively_infeasible'`).

### 5.3 Four Provably Sound Pruning Rules & Exhaustive Cross-Validation
Pinned assumptions recorded with every pruning proof: Core v30.3 software P2WPKH descriptor wallet, `fee_rate=1 sat/vB`, 1 fixed positive P2WPKH recipient, optional P2WPKH change, `subtractFeeFromOutputs=[]`, `add_inputs=False`, no input-weight overrides.
1. **`PRUNE_VALUE_LB`:** `MIN_FEE_LB(n) = (166 + 269*n) // 4` (`<=` Core no-change P2WPKH fee for every `n >= 1`, e.g., `108 < 110` at `n=1`, `1117 < 1126` at `n=16`); per-input effective value upper bound `eff_ub(v) = v - 67` since `(166 + 269*n)//4 >= 41 + 67*n` for all `n >= 1`. Prune subset `S` if `sum(S) < amount + MIN_FEE_LB(|S|)`, and prune branch `(chosen, remaining)` if `sum(v - 67 for v in chosen) + sum(max(0, v - 67) for v in remaining) < amount + 41`.
2. **`PRUNE_DOMINATED_L1`:** Monotone under inclusion; once a Core-feasible witness at `c*` exists, prune any subset or branch with `L1 > c*`.
3. **`PRUNE_DOMINATED_L2`:** Monotone under inclusion; once a Core-feasible witness at `(c*, s*)` exists, prune any subset or branch with `L1 == c*` and `L2 > s*`.
4. **`PRUNE_DOMINATED_L3`:** Applied **ONLY** on subsets or branches where **every descendant ties or loses to `(c*, s*)`** (specifically inside the `(c*, s*)` tier with current branch `L1 == c*` and `L2 == s*`!) using **strict `>`**: prune if `MIN_FEE_LB(n_min) > fee*`!
- **Mandatory Exhaustive-vs-BnB Cross-Validation (on ALL 6 small states `DEV-01`..`DEV-05`, `DEV-10`, `n <= 6`):**
  1. Run **unpruned exhaustive enumeration** funding **literally ALL `2^n - 1` nonempty subsets** via Core (1 retained draw per exact key, `132 × 2 = 264` calls total across both settings!).
  2. Run **pruned BnB** independently — computing every pruning decision FIRST BEFORE consulting cached Core outcomes!
  3. Assert: (a) ZERO Core-feasible subset ever pruned by `PRUNE_VALUE_LB`, (b) EVERY feasible subset satisfies `fee_sats >= MIN_FEE_LB(|S|)`, (c) EVERY `L1`/`L2`/`L3`-pruned subset is strictly worse than (or dominated by) the exhaustive optimum on its claimed tier, (d) identical winning optimum `(L1..L5)` across all 6 states × 2 settings, AND (e) across the 10-state bank, ALL 4 pruning rules (`PRUNE_VALUE_LB`, `PRUNE_DOMINATED_L1`, `PRUNE_DOMINATED_L2`, `PRUNE_DOMINATED_L3`) fire at least once!

### 5.4 Dispositions, Three Distinct Certificates & Unresolved Blocking Control
- Total accounted subsets across `('feasible', 'conclusively_infeasible', 'soundly_pruned', 'unresolved')` MUST equal `2^n - 1` (compactly stored per `(state, setting)` in separate hashed `catalogues/<state_id>_<setting>.json` files!).
- **Explicit Certificate & Disposition Fields:**
  1. `feasibility_status`: `'feasible' | 'no_feasible_subset' | 'unresolved'` (`no_feasible_subset_certified = True` ONLY when ALL `2^n - 1` subsets are `conclusively_infeasible` or `PRUNE_VALUE_LB` with `unresolved == 0`; when `no_feasible_subset`, `optimum = None`, `minimum_component = False`, `complete_lexicographic_optimum = False`).
  2. `exhaustive_enumeration`: `True` ONLY when ALL `2^n - 1` nonempty subsets were directly evaluated by Core without pruning and `unresolved == 0`.
  3. `minimum_component`: `True` ONLY when a Core-feasible witness at `c*` exists AND every subset with `c < c*` is resolved (`conclusively_infeasible` or `PRUNE_VALUE_LB`) with **ZERO unresolved candidates having `c < c*`**! (An unresolved candidate at `c == c*` does NOT revoke `minimum_component`, ONLY `complete_lexicographic_optimum`!)
  4. `complete_lexicographic_optimum`: `True` ONLY when `minimum_component == True` AND zero unresolved candidates could improve or tie `(c*, s*, fee*, change*, outpoints*)`!
- **Mandatory Unresolved-Candidate Blocking Test (`tests_bank`):** Test TWO cases: (a) injecting an unresolved candidate with `c < c*` blocks BOTH `minimum_component` and `complete_lexicographic_optimum`; (b) injecting an unresolved candidate with `c == c*` (potentially improving `L2..L5`) keeps `minimum_component == True` while blocking `complete_lexicographic_optimum == False`! Verify candidate stays `'unresolved'`, partial catalogue preserved, and ZERO fallback to `D`.

---

## 6. §I.7 Static Metrics, 3-State Genuine Decision Opportunities & Gates (`metrics_report.py`)

- **Unconfounded Keyed `changePosition`:** Derived strictly from state ID only (identical across `c10` and `c1`!):
  `change_position = int.from_bytes(sha256(b'paper01_bank_changepos_v1\x00' + state_id.encode()).digest()[:1], 'big') & 1`.
- **Per `(state, setting)` Evaluation (`DEV-01`..`DEV-10` × `('c10', 'c1')`):**
  1. Obtain `D` (automatic Core quote), dispatch `X_D` once through the shared exact-set cache (`compare_d_exact` parity recorded!), and run exact bounded `P` on the same frozen snapshot, asserting pre/post Axis-5 projected wallet/chain/registration/reservation equality around ALL `D`, `X_D`, `P`, and opportunity probe calls plus exact snapshot restore verification!
  2. Compute unmodified `paper01_static` metrics (`H_std`, `CIOH_only`, `ORACLE_OWN_OUTPUT`: `cohort_metrics`, `common_cohort`, and separately labeled full-history `pair_counts`) for both `D` and `P` (recording `null` with `null_reasons` when `D` or `P` is infeasible!).
  3. **Avoidable-Join Coverage Rules:**
     - `avoidable_component_joins = L1(D) - L1(P)` ONLY when `D` is feasible and `minimum_component == True` (else `None` with explicit `null_reason`).
     - `lexicographic_source_delta = L2(D) - L2(P)` (signed, ONLY when `complete_lexicographic_optimum == True`); `avoidable_source_joins = L2(D) - L2(P)` ONLY when `complete_lexicographic_optimum == True` AND `L1(D) == L1(P)` (else `None`, `not_applicable` when `L1(D) != L1(P)`!).
  4. **3-State Exact Genuine Decision Opportunity Classification (verbatim §16 immediate branch):**
     - Verbatim rule: *"at least two fee-valid exact input subsets with different predicted immediate component joins ... Differences that only change outpoint identity within an already linked address component are not enough."*
     - Both witnesses MUST be Core **exact-set** feasible (`add_inputs=False`, via the shared exact-set cache — `D` automatic alone does NOT count; `X_D` is already in the exact-set cache!).
     - **`'present'`:** two Core exact-set feasible witnesses `[S_low, S_high]` with `L1(S_low) != L1(S_high)` recorded explicitly!
     - **`'absent'`:** ONLY when either `no_feasible_subset_certified == True`, OR `c* == total_eligible_components`, OR every subset with `L1 > c*` is conclusively resolved infeasible (`conclusively_infeasible` or `PRUNE_VALUE_LB`).
     - **`'unresolved'`:** otherwise! On large BnB states (`n >= 8`) where `L1(X_D) == L1(P)` and `c* < total_eligible_components`, execute deterministic positive-witness probes extending `P`'s winning witness `S*` with one coin from each unused component in sorted order until either a Core exact-set feasible higher-`L1` witness is found (`'present'`) or all probes exhaust (`'unresolved'` unless all `L1 > c*` are resolved!).
     - Record `opportunity_status ∈ {'present', 'absent', 'unresolved'}`, `opportunity_witnesses`, `opportunity_unresolved_count`, and `later_recovery_only_status = 'unclassified_deferred_to_stage_minus1b'`.
- **§I.7 Gate Table (`paper01_dev_bank_v1['gates']`):**
  - **Mechanical Integrity Gates (`PASS` / `FAIL`):** `state_materialization`, `truth_ownership_isolation`, `chain_design_check`, `o9_confirmed_scope_o10`, `matching_restoration`, `retention_classification_integrity`, `surplus_cache_invariant_integrity`, `p_search_certification`, `exhaustive_vs_bnb_validation`, `unresolved_blocking_control`, `disclosure_hygiene`.
  - **Development `REPORT-ONLY (D10 OPEN)` Rows:** `decision_opportunities`, `cohort_headroom_resolution`, `dev_d_vs_p_range`, `dev_retention_service_levels`, `dev_surplus_liquidity_dominance`.
  - **Unexercised Acceptance Rows:** `acceptance_holdout_evaluation = 'NOT_EVALUATED (D2 & D10 open; development only)'`.

---

## 7. Export Layout, Disclosure Hygiene & Verification Gate (`tests_bank/`)

1. **R4 Atomic Verified Export (`/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/`):**
   - Custom R4 publisher using `renameat2(..., RENAME_NOREPLACE)` (refuses existing destination `BankRefusal('EXPORT_EXISTS')`), `0700`/`0600` modes, `fsync`.
   - `sanitized/report.json` + `sanitized/report.framed` (`b'paper01_dev_bank_v1\x00' + canon(report)` verified via `paper01_signing.boundary.check_report(framed, all_passwords)` AND exact prefix tag check!).
   - `public/<state_id>.json`: written with `paper01_static.public.canonical_json(...)` so each file's SHA-256 equals `PublicExport.digest` verbatim!
   - `restricted/<state_id>_truth.json`: separate restricted truth/cohort bundle (`0600`).
   - `catalogues/<state_id>_<setting>.json`: compact per-state-setting `P` candidate/pruning/certificate catalogues (`0600`, scanned against all passwords & forbidden artifacts).
   - `raw/<sha256>.json`: private `0700`/`0600` auth-stripped raw RPC params, raw blocks, and raw Core responses; scan BOTH serialized JSON AND decoded `raw_response_b64` against ALL collected passwords across all sessions, verifying content & response SHA-256!
   - `manifest.json`: per-file SHA-256 + byte counts + `code_digest` across `paper01_bank/*.py`, verified post-publish.
2. **Verification & Regression Gate:**
   - `tests_bank/test_dev_bank.py`: passes offline unit tests (all 4 pruning proofs, `L3` prefix guard, metamorphic truth-isolation, 2-case unresolved blocking, 3-state opportunity logic) AND full live Core v30.3 10-state development bank + 3-arm chain-independence test (`PAPER01_R4_EXPORT` supported, asserting mechanical integrity gates PASS and zero leftover processes/workdirs while reporting empirical `D`/`P`/opportunity results honestly!).
   - Earlier regressions: `tests_o9_cases` (1/1 live, export unset), `tests_live` (7/7 live, export unset), all 6 offline suites × 3 seeds (`0`, `1`, `20261127` = `564/564`), all 45 mutation anchors (`bad=0`), and **ZERO diff** on all protected paths (`paper01_static/`, `paper01_{runtime,durable,quote,signing,live,o9_cases}/`, all earlier tests)!
   - Package budget: `paper01_bank/` ≤ 6 modules, ≤ 100,000 B total.
