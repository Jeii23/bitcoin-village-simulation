# Slice R3 Contract — Section I.5 Full 14-Case O9 Contract-Validation Suite & Cross-Case Matrix (`paper01_o9_cases`)

- **Status:** FINAL (Pair 330 dual contract review — Codex `gpt-6.2-sol high` + Claude `claude-sonnet-5-5 high` — ALL BLOCKER, IMPORTANT, MINOR, and OPTIONAL findings folded).
- **Pinned Base Commit:** `21379d45cba763e02148c4dadd61923eea8e064b` (`bitcoin-village-simulation` `main`, Slice R2 CLOSED).
- **Parent Specs:** `docs/research/paper-01-stage-minus-1-plan.md` (§I.5 lines 133–168), `spec/o9_prototype_cases.md`, `spec/rpc_allowlist.md`, `runtime/R2_CONTRACT.md`.
- **Objective:** Implement and execute the complete **14-case O9 contract-validation suite (C01–C14)** and all **7 required cross-case matrix axes** against the pinned **Bitcoin Core v30.3** binary (`.tools/bitcoin-core/30.3/linux-amd64/bin/bitcoind`, SHA-256 `30d4fa871a5447be1f57f195c3fd021c6fa44f920693aa4650e61769326edca8`), producing a prospectively inventoried empirical validation bundle (`paper01_o9_cases14_v1`) with **zero implicit passes**, **full raw-evidence hash provenance**, and **zero modifications** to any earlier package or protected file.
- **Operational Scope Boundary (Honest Declaration):** Runs on non-root host IPv4 loopback `127.0.0.1:19443` reusing `paper01_live`'s pre-authentication `/proc/<pid>` ownership/listener/lock attestation, per-launch distinct `rpcauth` + server-side `rpcwhitelistdefault=1`, and offline read-only frozen snapshot/clone discipline (host PID/net namespaces; unexercised kernel namespace/cgroup caps disclosed honestly, matching R2).
- **Multi-Run & Honesty Policy:** Pre-register the single authoritative live export path (`/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r3-o9-14cases/`). Export MUST refuse an already-existing destination directory (`FileExistsError` / `O9CaseRefusal('EXPORT_EXISTS')`). Retain and disclose every live run executed during development/verification; NEVER rerun a live test to chase a different empirical outcome (e.g., low-R signature length or Core coin-selection behavior).

---

## 1. Strict Additive Scope, API, & Protected Boundaries

- **ZERO modifications** to any earlier package, test suite, or protected file:
  - `paper01_static/*` (`observers.py`, `metrics.py`, 25 observer fixtures, pinned notes)
  - `paper01_runtime/*`, `paper01_durable/*`, `paper01_quote/*`, `paper01_signing/*`, `paper01_live/*`
  - `tests/*`, `tests_durable/*`, `tests_profile/*`, `tests_quote/*`, `tests_signing_durable/*`, `tests_signing/*`, `tests_live/*`
  - All Phase 1–5 files, Docker files, `bitcoin.conf`, `secrets/`, and existing exported evidence under `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/{r2-pre-freeze,r2-authoritative}`.
- **Authorized deliverables ONLY:**
  1. `research-instruments/paper01_stage_minus1/runtime/paper01_o9_cases/` (**≤ 6 modules, ≤ 72,000 bytes total**):
     - `__init__.py` — public exports: `O9CaseRefusal`, `PROSPECTIVE_CELL_INVENTORY`, `run_o9_14cases`
     - `harness.py` — isolated `bitcoind` v30.3 lifecycle, pre-auth `/proc/<pid>` attestation, snapshot/clone verification (preserving `mempool.dat` ONLY for C10 snapshots), closed R3 RPC parameter builders, raw dispatch recorder, and `-debug=selectcoins` log parser
     - `keys_cache.py` — R3-local domain-separated canonical selection/construction key schema (`paper01_o9_cases14_selection_v1` / `paper01_o9_cases14_construction_v1`), strict C10-only unconfirmed eligibility checker, and barrier-instrumented single-flight cache (for both successes and failures)
     - `fixtures.py` — static prospective cell inventory (`PROSPECTIVE_CELL_INVENTORY`, literal data declared independently of execution) + deterministic preparation builders for confirmed multi-wallet states, C08 invalid-input fixtures, C10-A/C10-B unconfirmed-parent chains, and C14 manual exact-path chain
     - `suites.py` — execution of all 14 cases (C01–C14) and all 7 cross-case matrix axes with zero implicit passes
     - `report.py` — `paper01_o9_cases14_v1` assembly, prospective completeness checker, separated `integrity_passed` vs `scientific_passed`/`scientific_findings`, password/secret disclosure scanning (`check_report` on framed sanitized report + password scan on private raw evidence), and atomic fsynced verified export
  2. `research-instruments/paper01_stage_minus1/runtime/tests_o9_cases/`:
     - `__init__.py`
     - `test_o9_14cases.py`
  3. `research-instruments/paper01_stage_minus1/runtime/R3_CONTRACT.md` (byte-identical to FINAL)
  4. `research-instruments/paper01_stage_minus1/runtime/R3_REPORT.md` (complete empirical report covering all 14 cases, all 7 axes, timings, code digest, authoritative export SHA-256 inventory, and every scientific finding including any honest divergences)
  5. One dated summary entry appended to `PROGRESS.md`.
- **Public entrypoint signature:**
  ```python
  def run_o9_14cases(
      bitcoind_path,
      *,
      export_dir=None,
      work_root=None,
      deadline_seconds=3600,
      storage_cap_bytes=2 * 1024**3,
  ) -> dict: ...
  ```
- **Execution ceilings (prospectively enforced in `harness.py`):**
  - Wall-clock deadline cap: `3600` seconds (60 minutes default); peak working-root storage cap: `2 GiB` (`2 * 1024**3` B); max daemon launches: `40`; max funding dispatches: `400`; max signing dispatches: `40`; delete previous clone directories immediately on restore so peak disk stays minimal; retain partial evidence on cap refusal.
- **Standard library + existing `paper01_{runtime,durable,quote,signing,live}` only.** Zero third-party packages, zero `shell=True`, zero `bitcoin-cli`, zero `.pyc` bytecode left in repo (`-s -S -B -P`).

---

## 2. Per-Case Observation Record Schema (`§I.5` Mandatory Fields)

Every funded, rejected, transient-failed, or signed attempt recorded in `paper01_o9_cases14_v1['records']` MUST be a closed JSON object with ALL of the following fields (using `null` ONLY where explicitly permitted below; NEVER presenting modeled estimates as measured signed observations!):

- **Identity & Context:**
  - `case_id`: `'C01'`..`'C14'` or `'X6'`
  - `cell_id`: unique key matching an entry in `PROSPECTIVE_CELL_INVENTORY`
  - `setting`: `'c10' | 'c1' | 'manual'`
  - `mode`: `'automatic' | 'exact' | 'manual' | 'probe_raw'`
  - `arm_label`: `str | None`
- **Inputs, Outputs & Fee:**
  - `submitted_set`: `list[[txid, vout]]` (exact inputs submitted to funding/validation; `[]` for automatic `D`)
  - `inputs`: `list[[txid, vout]]` (canonical sorted inputs in funded/signed tx; `[]` on refusal/error)
  - `input_sum_sats`: `int | None`
  - `outputs`: `list[{script_hex, value_sats, role}]` (`role ∈ {'recipient', 'change', 'other'}`; `[]` on refusal/error)
  - `fee_sats`: `int | None`
  - `change_sats`: `int | None` (`None` when no change output or on refusal/error)
  - `change_address`: `str | None` (`None` when no change output or on refusal/error)
  - `change_position`: `int | None` (`None` when no change / `changepos == -1` or on refusal/error)
  - `registered_change_address`: `str | None`
  - `requested_rate_sat_vb`: `int` (`1` for all O9 quotes/manual tests)
- **Modeled vs Selection vs Signed Sizing & Cause Accounting:**
  - `modeled_weight`: `int | None` (whole-transaction P2WPKH upper-bound weight `4*(10+41*n+31*m)+2+107*n`)
  - `modeled_vsize`: `int | None` (`ceil(modeled_weight / 4)`)
  - `selection_model_fee_sats`: `int | None` (Core per-input `68*n + 11 + 31*m` selection target fee, including the 11-vB SegWit non-input header per `spec/o9_prototype_cases.md:28,79-84`; explicitly distinguishes e.g. `246` selection fee vs `245` whole-tx vsize on 3-in/1-out C02! *[Pair 331 erratum: corrected `+10` typo to `+11` to match §4.1 pinned values and `spec/o9_prototype_cases.md`.]*)
  - `selection_excess_sats`: `int | None` (`fee_sats - selection_model_fee_sats` when funded)
  - `bump_fee_sats`: `int | None` (CPFP ancestor bump fee attributed on C10 unconfirmed-parent cells; `0` on confirmed cells; `None` on refusal/error)
  - `modeled_excess_cause`: `str | None` (e.g. `'exact_no_change'`, `'exact_with_change'`, `'bnb_surplus_to_fee'`, `'below_min_viable_change_suppressed'`, `'c10_cpfp_bump_fee'`, `'manual_exact'`, `'manual_excess'`, `'none'`)
  - `selection_algorithm`: `str | None` (parsed from Core `debug.log` `Coin Selection: Algorithm:<alg>, Waste Metric Score:<score>` when `-debug=selectcoins` emits one for that quote; `None` on preset-only/manual/refused)
  - `signed`: `bool`
  - `final_weight`: `int | None` (ONLY non-null when `signed=True`; verified against both `decoderawtransaction` and `paper01_durable.derive_signing.decode_witness_tx`)
  - `final_vsize`: `int | None` (ONLY non-null when `signed=True`)
  - `realized_rate_num_den`: `[int, int] | None` (`[fee_sats, final_vsize]` when `signed=True`, else `None`)
  - `excess_over_1sat_vb_sats`: `int | None` (`fee_sats - final_vsize` when `signed=True`, else `None`)
  - `excess_cause`: `str | None` (signed attribution combining modeled/selection excess + signature low-R rounding when `signed=True`, else `None`)
  - `policy_allowed`: `bool | None` (`testmempoolaccept[0]['allowed']` when `signed=True`, else `None`)
- **Provenance, Keys, & Dispositions:**
  - `sanitized_request`: `dict` (closed request options/amounts/counts with zero secrets/raw PSBTs/raw txs)
  - `proposal_hash`: `str | None` (`normalized_psbt_sha256`, `None` on refusal/error)
  - `parity_diffs`: `list[[str, str]] | None` (`compare_d_exact` diff pairs on `X_D` / parity cells, else `None`)
  - `selection_key`: `str | None` (`None` allowed ONLY on non-funding/manual/raw-probe records where no keyed funding draw occurs)
  - `construction_key`: `str | None` (`None` allowed ONLY on non-funding/manual/raw-probe records)
  - `namespace`: `str | None` (`None` allowed ONLY when no keyed funding draw occurs)
  - `draw_id`: `str | None` (`None` allowed ONLY when no Core funding draw was dispatched, e.g. eligibility refusal / manual)
  - `raw_dispatch_sha256`: `str | None` (SHA-256 of the corresponding private `raw/<sha256>.json` entry linking sanitized record to raw auth-stripped request params & exact Core response bytes)
  - `disposition`: `'PROPOSAL' | 'REFUSED_ELIGIBILITY' | 'RPC_ERROR' | 'UNRESOLVED_TRANSIENT' | 'SIGNED' | 'SIGNING_FAILED' | 'MANUAL_OK' | 'MANUAL_REJECTED'`
  - `error_detail`: `dict | str | None` (for `RPC_ERROR`: exact `{'code': int, 'message': str}`; for `REFUSED_ELIGIBILITY`: exact check code; for `UNRESOLVED_TRANSIENT`: transport fault class & detail)
  - `invariant_passed`: `bool`.

---

## 3. Daemon Harness, Reuse Boundaries & Key/Eligibility Architecture

### 3.1 Clean Reuse of `paper01_live` & Protected Packages (`harness.py`)
- Directly reuse unmodified primitives from `paper01_live` (`verify_binary`, `port_has_listener`, `verify_live_process`, `FLAGS`, `LIVE_SETTINGS`, `copy_tree`, `tree_digest`, `private_file`, `sync_dir`, `owned_path`, `detect_fs_model`), `paper01_runtime` (`psbt.normalize`, `psbt.compare_d_exact`, `eligibility.validate`, `rpc_contract.whitelist`, `envelope.request_object`, `records.Registry`), `paper01_durable` (`derive.canon`, `common.digest`, `derive_signing.decode_witness_tx`), and `paper01_signing.boundary` (`check_report`).
- Because `paper01_live.CoreManager`, `paper01_live.HttpTransport.ROUTES`, and `paper01_runtime.{keys,rpc_contract,catalogue}` are closed to the 4-state prototype inventory, `harness.py` implements R3's own clean session manager and closed R3 parameter builders without modifying or subclassing-private-methods of any earlier package:
  - **Allowed wallet names ONLY:** `('technical', 'S1', 'S2', 'S3', 'S4')` (no `/wallet/other` — C08's foreign sibling wallet is `S2`!).
  - **Pre-authentication `/proc/<pid>` ownership discipline on EVERY launch:**
    - Refuse occupied IPv4/IPv6 port `19443` (`PORT_BUSY`) BEFORE spawning.
    - Fresh per-launch passwords (`secrets.token_hex(24)`), `rpcwhitelistdefault=1`, zero `.cookie`.
    - Pass `-consolidatefeerate=0.00001000` ONLY on `c1` launches (omitted on `c10`/prep/manual); pass `-debug=selectcoins` on `QUOTE` launches so Core logs `Coin Selection: Algorithm:%s, Waste Metric Score:%d` (filtered safely into sanitized `selection_algorithm` without exporting raw debug logs!).
    - Wait strictly via `/proc/<pid>` until owned child holds kernel `POSIX ADVISORY WRITE` lock on `regtest/.lock` and sole listener `{'127.0.0.1:19443'}` BEFORE sending ANY authenticated RPC; re-verify before `LIFE` `stop`.
    - Verify `getnetworkinfo` (`version=300300, networkactive=False, connections=0`), `getblockchaininfo`, `getindexinfo` (`txindex synced=True`), `getmempoolinfo` (`loaded=True`; `size == 0` for all confirmed snapshots, and exact expected `size == 1` + exact parent txid via `getmempoolentry` for C10 snapshots!), and zero `.cookie`.
  - **Strict per-role whitelists:**
    - Standard `PREP`, `QUOTE`, `VALID`, `LIFE` start from the exact literal lines in `paper01_runtime.rpc_contract.whitelist()`.
    - **Scoped extension 1 — C08 PREP ONLY:** append `,lockunspent` ONLY to the `paper01_preparer` whitelist line for the C08 preparation daemon (NEVER on `QUOTE`, `VALID`, or any other daemon!).
    - **Scoped extension 2 — C10 QUOTE & VALID ONLY:** append `,getmempoolentry` ONLY to `paper01_quoter`/`paper01_validator` whitelist lines for the isolated C10 unconfirmed-ancestry daemons (per `spec/rpc_allowlist.md:65`; NEVER on confirmed daemons!).
    - **Zero other whitelist additions!** (C13 uses ONLY existing whitelisted methods; NO `listreceivedbyaddress`!)
  - **Response classification rule (resolving `envelope.py:8` `FAILURES=()`):**
    - HTTP 200 valid JSON-RPC 2.0 response with `"error": {"code": <int>, "message": <str>}` → classified deterministically as **`RPC_ERROR`** (NOT `UNRESOLVED_TRANSIENT`), preserving exact `code` and `message` verbatim.
    - Connection refusal, socket timeout, non-200 HTTP status, size limit, or malformed JSON-RPC envelope → classified strictly as **`UNRESOLVED_TRANSIENT`**.
  - **Raw dispatch archive:** Every RPC dispatch writes one private `0600` JSON record in `raw/<sha256>.json` containing `{method, route, role, params, http_status, raw_response_b64, response_sha256}` — **STRICTLY WITHOUT `Authorization` headers or passwords** — and records its `raw_dispatch_sha256` on the observation record.

### 3.2 R3-Local Domain-Separated Keys & Eligibility (`keys_cache.py`)
- **R3-local canonical key schema:**
  - `selection_key = sha256(b'paper01_o9_cases14_selection_v1\x00' + canon(payload))`
  - `construction_key = sha256(b'paper01_o9_cases14_construction_v1\x00' + canon(payload_with_registration))`
  - Payload binds EVERY selection/construction-relevant field:
    - `chain_tip`: `{height, hash}`
    - `mempool_state`: `{size, entries: sorted [{txid, vsize, fee_sats, ancestorcount, ancestorsize, ancestorfees_sats, descendantcount, descendantsize}]}` (empty list for confirmed states)
    - `wallet`: wallet name + sorted `utxos`: `[{txid, vout, value_sats, script_hex, confirmations, coinbase, origin_height, safe, spendable, solvable, locked, reserved}]`
    - `effective_settings`: all 12 `LIVE_SETTINGS[setting]` fields
    - `funding_options`: `{add_inputs, minconf, maxconf, include_unsafe, lockUnspents, fee_rate, change_position, replaceable}` (and `change_address` in `construction_key`!)
    - `intent`: `{recipient_address, amount_sats}`
    - `mode`: `'automatic' | 'exact'`
    - `submitted_set`: canonical sorted `[[txid, vout], ...]`
  - **Explicitly EXCLUDES `arm_label` / technique metadata labels!**
- **Eligibility boundary:**
  - All confirmed cases (C01–C09, C11–C13) call the **unmodified protected `paper01_runtime.eligibility.validate()`** directly.
  - For C10 (isolated unconfirmed/shared-ancestry ONLY, declared deviation from confirmed-only `rpc_allowlist.md:143`): (1) FIRST run unchanged `paper01_runtime.eligibility.validate()` on the unconfirmed UTXO and record its `REFUSED('confirmations_range')` as a negative control; (2) THEN validate C10 exact sets with `validate_unconfirmed_c10()` enforcing identical checks (`registered_outpoint`, `ownership`, `signing_capable`, `unspent`, `value_matches_history`, `script_matches_history`, `not_coinbase`, `solvable`, `not_locked`, `not_reserved`, `no_duplicate`, `canonical_order`, `complete_set`) while permitting `confirmations == 0` ONLY with live `getmempoolentry` evidence matching the input txid!

---

## 4. Complete Specification of All 14 O9 Cases & 7 Cross-Case Axes

All fixtures are prepared deterministically on isolated regtest chains via explicit `createpsbt` + `walletprocesspsbt` + `finalizepsbt` + `sendrawtransaction` + `generatetoaddress`, stopped cleanly (`rc == 0`), frozen read-only with verified `tree_digest`, and cloned into fresh disposable workspaces per run context. Every quote sweep shares one read-only frozen clone per `(snapshot, setting)` and asserts identical pre/post wallet & chain state (Axis 5).

### 4.1 The Fourteen Cases (`fixtures.py` & `suites.py`)

| Case | Exact Pinned Fixture & Real Core v30.3 Checks | Exact Scientific Pass / Reporting Criterion |
| --- | --- | --- |
| **C01 — Exact no-change funding** | **(a) Single-UTXO exact wallet (`S2_exact`, single confirmed `10,110`-sat P2WPKH UTXO, `I = 10,000`)** crossed across **BOTH `c10` AND `c1`**, `pos 0` & `1`, `D` & `X_D` (8 cells); **(b) Multi-UTXO `S1` (`u1=10,110, u2..u4=3,450`, `I1=10,000`)** at `c1`, `pos 0` & `1`, `D` & `X_D` (4 cells). | Single `10,110`-sat UTXO selected, `fee=110`, `changepos=-1`, recipient exact `10,000`, registered change unused, `selection_model_fee_sats=110`, `selection_excess_sats=0`, zero structural `D` vs `X_D` diffs. |
| **C02 — BnB near-match with surplus** | **(a) `S2` (`10,150`-sat UTXO, `I2=10,000`)** across `c10` & `c1`, `pos 0` & `1`, `D` & `X_D` (8 cells); **(b) `S1` (`u1=10,110, u2..u4=3,450`, `I1=10,000`)** at `c10`, `pos 0` & `1`, `D` & `X_D` (4 cells). | `S2`: `fee=150` (`selection_model_fee=110`, `selection_excess=40`); `S1-c10`: 3-input `u2,u3,u4`, `fee=350` (`selection_model_fee=246`, `selection_excess=104`, while whole-tx `modeled_vsize=245` recorded separately!), `changepos=-1`, `selection_algorithm` recorded from `debug.log`, zero structural `D` vs `X_D` diffs, zero redraw. |
| **C03 — Remainders at ALL 3 boundaries** | Single confirmed `14,000`-sat P2WPKH UTXO (`S3`: `no_change_fee = 110`, `with_change_fee = 141`). Sweep **9 pinned intents** across **BOTH `c10` & `c1`**, **BOTH `changePosition=0` & `1`**, and **`D` vs `X_D`** (36 `D` + 36 `X_D` = **72 cells**):<br>• **(a) P2WPKH relay dust 294** (modeled threshold; post-change-fee remainder `293 / 294 / 295`): amounts **`13,566 / 13,565 / 13,564`**;<br>• **(b) Change cost 711** (Core BnB window `[target, target+711]`, selection excess before change fee `710 / 711 / 712`; post-change-fee remainder `679 / 680 / 681`): amounts **`13,180 / 13,179 / 13,178`**;<br>• **(c) Min viable change 980** (live funding output transition; post-change-fee remainder `979 / 980 / 981`): amounts **`12,880 / 12,879 / 12,878`**. | Under pinned cold-estimator `discardfee=10 sat/vB`: **(a)** dust (294) & **(b)** cost-of-change (711) remain below `min_viable_change=980` → no change output (surplus-to-fee), with `selection_algorithm` recorded from `debug.log` across the 710/711/712 BnB window transition and explicitly marked `boundary_kind='modeled_or_algorithm_threshold'`; **(c)** exact live output transition `979` (`changepos=-1`, fee `1120`) → `980` (`change=980`, fee `141`) → `981` (`change=981`, fee `141`), marked `boundary_kind='live_output_transition'`. Zero structural `D` vs `X_D` diffs across all 36 pairs; zero wrapper repair. |
| **C04 — Clearly viable change** | Confirmed `20,000`-sat UTXO (`S3` or dedicated `20,000`-sat wallet), `amount=10,000` (change `9,859`). Cross `c10` & `c1`, `pos 0` & `1`, `D` & `X_D` (8 cells). | Recipient exact `10,000`, registered change address at exact keyed position `0` or `1`, `fee=141`, `change=9,859`, exact sat conservation, zero structural `D` vs `X_D` diffs. |
| **C05 — `ON` given `D`'s selected set** | Evaluated across **EVERY `D` / `X_D` pair** in C01, C02, C03 (all 36 pairs), C04, and C10 via **two distinct live Core dispatches** (automatic `D` then `walletcreatefundedpsbt(inputs=D_set, add_inputs=false)` — NEVER cached/copied from `D`!). | `psbt.compare_d_exact(d, x_d, d_fee, x_fee, d_changepos, x_changepos)` returns **zero `'structural'` differences** (retain full `parity_diffs` tuple including any `'metadata'` entry!); if `D` yields no proposal, mark `X_D` `'blocked_by_d_failure'`. Report C01–C04 confirmed parity and C10 unconfirmed parity separately. |
| **C06 — `ON` insufficient set** | Submit `2,000`-sat UTXO (`S4` `u01`) with `add_inputs=false` for `amount=25,013` at `c10` and `c1` (`pos=0`). | Core returns HTTP 200 JSON-RPC error `code == -4`, classified strictly as **`RPC_ERROR`** (never `UNRESOLVED_TRANSIENT`), exact message retained verbatim, zero added inputs, zero repair/replacement. |
| **C07 — `ON` unnecessary eligible input** | **(a)** `S1` 4-UTXO wallet (`u1=10,110, u2..u4=3,450`): submit ALL 4 inputs for `I1=10,000` (where `u1` alone suffices) at `c10` & `c1` (`pos=0`); **(b)** `S4` 16-UTXO wallet (`u01..u16=2,000`): submit ALL 16 inputs for `I4=25,013` at `c10` & `c1` (`pos=0`). | Core preserves EVERY submitted input (4/4 and 16/16), zero dropped/added/replaced inputs, exact sat conservation. |
| **C08 — Invalid exact inputs (all 5 categories, 6 one-defect fixtures)** | Dedicated C08 chain (wallets `S1` & `S2`, tip height 102 with block 102 coinbase mined directly to `S1`; one confirmed `S1` UTXO spent in block 102; one confirmed `S1` UTXO locked on PREP via `lockunspent {unlock:false, transactions:[...], persistent:true}`). Derive ALL registry fields from live Core reads (`listunspent`, `listlockunspent`, `gettxout`, `getrawtransaction`/`getblock`, `getaddressinfo`; merging `listlockunspent` + `gettxout` + `getaddressinfo` for the locked coin so `locked=True, safe=True, solvable=True`). Cross `c10` & `c1`:<br>1. `C08-foreign`: `S2`-owned confirmed UTXO (`owner='S2'` checked on `S1`, `ismine=False`) → adapter **`'ownership'`**;<br>2. `C08-spent`: spent `S1` UTXO (`gettxout == None`) → adapter **`'unspent'`**;<br>3. `C08-locked`: persistently locked `S1` UTXO (asserted present in `listlockunspent` on restored QUOTE BEFORE probe!) → adapter **`'not_locked'`**;<br>4. `C08-reserved`: unlocked confirmed `S1` UTXO marked in application reservation set → adapter **`'not_reserved'`**;<br>5. `C08-duplicate`: valid confirmed `S1` UTXO submitted twice `[u, u]` (`declared=[u]`) → adapter **`'no_duplicate'`**;<br>6. `C08-immature`: block-102 coinbase UTXO owned by `S1` (`confirmations=1 < 100`) → adapter **`'coinbase_maturity'`**. | **Two separate records per fixture:** **(A) Adapter path:** `paper01_runtime.eligibility.validate()` returns `REFUSED` with the exact pinned single reason code BEFORE any funding dispatch (`draw_id=None`, zero Core funding calls). **(B) Neutral raw Core diagnostic probe (disposable clone):** dispatches raw `walletcreatefundedpsbt(inputs=..., add_inputs=false, lockUnspents=false)` directly to Core and records Core's factual outcome (`RPC_ERROR` code/message OR `PROPOSAL`) plus pre/post `listlockunspent` diff (capturing Core's auto-unlock on locked preset inputs and expected proposal on Core-invisible app reservation) WITHOUT assuming expected Core outcome! |
| **C09 — Signing/size variation** | Sign **4 pinned representative proposals** in fresh disposable `VALID` clones (`walletprocesspsbt` + `finalizepsbt` + `decoderawtransaction` + `testmempoolaccept`, **ZERO `sendrawtransaction`**):<br>1. `C09-1in1out`: C01 `S1` `c1` `pos=0` `D` (`1-in/1-out`);<br>2. `C09-1in2out`: C03-at `14,000` `amount=12,879` `c10` `pos=0` `D` (`1-in/2-out`);<br>3. `C09-3in1out`: C02 `S1` `c10` `pos=0` `D` (`3-in/1-out`);<br>4. `C09-16in2out`: C07 `S4` `c1` `pos=0` `X_all` (`16-in/2-out`). | Funded inputs/outputs/fee preserved identically; `final_weight <= modeled_weight`, `final_vsize <= modeled_vsize`; `decoderawtransaction` sizes match `decode_witness_tx(raw_tx)` byte-for-byte; `testmempoolaccept allowed=True`; realized rate & `excess_over_1sat_vb_sats` recorded honestly with zero repair. |
| **C10 — Unconfirmed / shared ancestry (ISOLATED ONLY)** | Dedicated isolated C10 chains (`isolated_o9_only=True, never_scored_stage0=True`). Prepare TWO separate snapshots, preserving `regtest/mempool.dat` across clean shutdown & freeze, and asserting `getmempoolinfo.loaded==True, size==1`, `getmempoolentry(parent_txid)` (`ancestorcount=1, descendantcount=1`), and `listunspent(minconf=0, include_unsafe=True)` on EVERY clone restore:<br>• **`C10-A` (`parent_at_1sat_vb`):** 1-in/2-out P2WPKH unconfirmed parent spending a confirmed `S1` UTXO (`24,350` sats), fee `200` sats (`>= 1 sat/vB`), outputs `p_u1=10,150` & `p_u2=14,000` to `S1`;<br>• **`C10-B` (`parent_sub_1sat_vb`):** 1-in/2-out P2WPKH unconfirmed parent spending a confirmed `S1` UTXO (`24,220` sats), fee **`70` sats** (`~0.50 sat/vB`, strictly between `0.1` minrelaytxfee and `1.0` sat/vB so Core CPFP bump-fee / `SetBumpFeeDiscount` is genuinely exercised!), outputs `q_u1=10,150` & `q_u2=14,000` to `S1`.<br>On BOTH topologies: **(1) Negative controls:** unmodified `eligibility.validate()` refuses `confirmations_range` AND live Core `walletcreatefundedpsbt(minconf=1, include_unsafe=False)` fails `RPC_ERROR` (insufficient funds); **(2) Singleton unconfirmed intent** (`amount=10,000`, forcing 1 unconfirmed output — assert `len(inputs)==1`) AND **Shared-parent 2-input intent** (`amount=20,000`, exceeding either output — assert `len(inputs)==2` and both inputs share `parent_txid`), crossed across `D` & `X_D`, `c10` & `c1`, `pos 0` & `1` (**32 funding cells**); **(3) Disposable VALID signing** of 4 representative children (C10-A singleton, C10-A shared-parent, C10-B singleton, C10-B shared-parent) with `parent_txid` verified in clone mempool and `testmempoolaccept` checked (0 broadcasts!). | Record `getmempoolentry` ancestor/descendant counts/sizes/fees, `bump_fee_sats`, `selection_algorithm`, `parity_diffs`, signed `final_weight`/`final_vsize`, and `testmempoolaccept allowed` **HONESTLY**. If real Core v30.3 exhibits a genuine `D != X_D` bump-fee divergence on `C10-B` shared-parent (e.g., `SetBumpFeeDiscount` applied differently to automatic vs preset-only paths), **RETAIN AND FLAG IT** in `scientific_findings` as an empirical O9 unconfirmed-ancestry finding without failing mechanical `integrity_passed` or hiding the diff! |
| **C11 — Repeated, cache-invalidated & concurrent identical-key quotes** | Certifies R3's local keyed cache over the R3 domain-separated key schema (distinct from `paper01_quote` coordinator) on deterministic `S1` at BOTH `c10` and `c1`:<br>• **(a) Repeat & post-acceptance reuse:** repeat identical `D` success, `X` success, AND `X_short` failure (`RPC_ERROR -4`), plus acceptance lookup → **0 extra Core calls**, byte-identical cached result/error;<br>• **(b) Barrier-synchronized concurrent coalescing:** hold leader inside flight via a `threading.Event` witness until follower thread registers as waiter (proving true overlap!), tested for **(i) concurrent `D` success**, **(ii) concurrent `X` success**, AND **(iii) concurrent `X_short` failure**, plus acceptance after concurrency → **1 Core draw per distinct key**, `waiter_registered=True` witnessed, 0 cross-key coalescing, identical bytes to both threads;<br>• **(c) Stale acceptance refusal:** mutate state (`tip.hash` or `locked`) and attempt acceptance → refused (`STALE_ACCEPTANCE`) with **0 Core funding calls**;<br>• **(d) Single-field key invalidation:** vary ONE field at a time across ALL 10 fields (`tip.hash`, `effective_settings.consolidation`, `amount_sats`, `change_position`, `change_address`, `recipient_address`, `submitted_set`, `confirmations`, `locked`, `reserved`) → **10/10 produce distinct keys** (`construction_key` for all 10; `selection_key` for the 9 selection-relevant fields). | 0 extra Core draws on repeats/acceptance/coalesced waiters (both success & failure); explicit overlap witness recorded; stale acceptance refused with 0 funding calls; 10/10 single-field invalidations verified. |
| **C12 — Settings (`c10` vs `c1`) & arm/technique label invariance** | **(a)** `S1` `I1=10,000` at `c10` vs `c1` produces distinct `selection_key` and distinct Core selection (`u2,u3,u4` fee `350` vs `u1` fee `110`);<br>**(b)** On deterministic `S1` at BOTH `c10` and `c1`, pass 5 distinct arm/technique metadata labels `('D', 'ON', 'P', 'control', 'privacy_prompt_v1')` through request construction, key derivation, cache lookup, and normalization. | Distinct contexts & selections for `c10` vs `c1`; byte-identical RPC params, identical `selection_key`/`construction_key`, and **exactly 1 Core dispatch total per setting** (4 cache hits across the remaining labels) with byte-identical normalized proposals! |
| **C13 — Address allocation across failures, abandonment, no-change & restore** | Pin ONE single intent (`S1`, `amount=10,000`, `change_position=0`, single pre-registered `change_address`) across 4 sequential paths (crossed at BOTH `c10` and `c1`): (1) `X_short` failure (`submitted_set=[u2]`, 3,450 < 10,000 → `-4`), (2) abandoned quote (unaccepted proposal), (3) exact no-change quote (`S1` `c1` `u1`, `changepos=-1`), (4) clean snapshot restore & re-quote. Uses **ONLY existing whitelisted RPCs** (ZERO `listreceivedbyaddress`). | Pre/post `getaddressinfo(registered_change_address)` (`ismine=True, solvable=True, scriptPubKey` identical), `getwalletinfo` (`keypoolsize`, `keypoolsize_hd_internal`, `txcount` unchanged), every funded output script `∈ {registered_recipient_spk, registered_change_spk}`, zero `getnewaddress` in quote traces, and identical pre/post application registration & reservation digests! |
| **C14 — Manual exact-path regression (D19-Q1 preservation)** | Isolated C14 `PREP` clone with scoped manual `createpsbt` builder; assert **ZERO `walletcreatefundedpsbt`, ZERO `sendrawtransaction`, ZERO `generatetoaddress`** in the C14 dispatch trace! Single confirmed `10,110`-sat P2WPKH UTXO:<br>• **(a) Positive manual tx (`C14-exact-110`):** 1-in `10,110` → 1-out `10,000`, `fee=110` signed via `walletprocesspsbt` + `finalizepsbt` + `decoderawtransaction` + `testmempoolaccept`;<br>• **(b) Near-miss negative (`C14-near-miss-111`):** 1-in `10,110` → 1-out `9,999`, `fee=111` (Core `testmempoolaccept` ALLOWS it, proving manual validator independently enforces `fee == final_vsize`!);<br>• **(c) Underpay negative (`C14-underpay-10`):** 1-in `10,110` → 1-out `10,100`, `fee=10`;<br>• **(d) Over-output conservation negative (`C14-over-output`):** 1-in `10,110` → 1-out `10,200`. | Manual validator requires: (i) declared inputs/outputs/fee preserved verbatim, (ii) `testmempoolaccept allowed == True`, AND (iii) exact measured `fee_sats == final_vsize`. If ECDSA low-R produces `109 vB` (`436 WU`) on `C14-exact-110`, retain `MANUAL_REJECTED` (`reason='final_vsize_mismatch'`) honestly with **ZERO re-signing and ZERO fee repair**! All 3 negative fixtures MUST fail visibly (`MANUAL_REJECTED`) with ZERO automatic fee adjustment, input addition, or output repair (`C14-near-miss-111` specifically has `policy_allowed=True` AND `disposition='MANUAL_REJECTED'`!). |

### 4.2 Cross-Case Matrix Completeness (`report.py` — ALL 7 Axes)
`paper01_o9_cases14_v1['matrix_coverage']` MUST validate every prospective cell in `PROSPECTIVE_CELL_INVENTORY` (exact count match, zero missing or extra cells) across ALL 7 axes from `paper-01-stage-minus-1-plan.md:156-164`:
1. `d_vs_xd_parity` — C01, C02, C03 (dust/cost/mvc), C04, C10-A, C10-B (reporting confirmed parity and unconfirmed parity separately!)
2. `unconfirmed_shared_ancestry` — C10-A & C10-B (`D` vs `X_D` × `c10`/`c1` × `pos 0/1` × singleton/shared-parent + negative controls + `getmempoolentry` + signing)
3. `consolidation_c10_vs_c1` — C01 (`S2_exact`), C02 (`S2`), C03 (all 9 intents), C04, C06, C07, C08, C10, C11, C12, C13 (with explicit `not_applicable` reason for C14 manual & `S1` `c1`-exact vs `c10`-surplus asymmetry!)
4. `keyed_change_position_0_vs_1` — C01, C02, C03 (all 3 boundaries), C04, C10 (with explicit `change_position=None` & unused registered destination asserted on no-change outcomes)
5. `quote_side_effects` — pre/post projected equality booleans & SHA-256 digests of `listunspent` (`minconf=0, include_unsafe=True` for C10; `minconf=1, include_unsafe=False` for confirmed), `listlockunspent`, `getwalletinfo`, `getblockchaininfo`, `getmempoolinfo`, `getaddressinfo(registered_change)`, `lockUnspents=False` asserted in request params, plus application reservation & registration digests (NEVER exporting raw `getwalletinfo`/`listunspent` containing `desc`/`descriptors`!)
6. `transient_failures` — two pinned fault cells on an actual registered `S1` key:
   - `X6-closed-port`: closed unused loopback port (zero credentials sent on wire) → `UNRESOLVED_TRANSIENT`
   - `X6-stalled-listener`: harness-owned temporary loopback socket that accepts TCP and stalls past `read_timeout` using a synthetic dummy token (NEVER any real Core password; socket closed cleanly in `finally` before any Core launch!) → `UNRESOLVED_TRANSIENT`
   Retain sanitized request + error detail, assert repeat lookup dispatches **0 extra calls** and returns retained `UNRESOLVED_TRANSIENT`, and record `blocked_optimum_keys`.
7. `concurrent_identical_key_coalescing` — C11 barrier-synchronized `D` success, `X` success, AND `X_short` failure concurrent 2-thread coalescing (1 Core draw per key, `waiter_registered=True`, 0 cross-key coalescing, 0 extra draws on post-concurrency acceptance).

### 4.3 Separation of Mechanical Integrity vs Empirical Scientific Findings
`paper01_o9_cases14_v1` MUST report TWO distinct top-level gates:
- `integrity_passed` (`bool`, **asserted True by `tests_o9_cases`**): every prospective cell in `PROSPECTIVE_CELL_INVENTORY` executed and present; all 14 cases & 7 axes accounted for; every `bitcoind` launch attested pre-auth and stopped cleanly (`rc == 0`); frozen snapshots verified unchanged; zero validation broadcasts; zero quote side effects (Axis 5); zero secret/password/PSBT/rawtx disclosure in sanitized report & zero password disclosure in private raw archive; exact manifest SHA-256 & `0700`/`0600` modes; working root cleaned up cleanly.
- `scientific_summary` (`dict`, **honestly reported, never silently masked**):
  - `confirmed_d_xd_parity_all_matched` (`bool`)
  - `unconfirmed_d_xd_parity_all_matched` (`bool`) + explicit `unconfirmed_parity_divergences` list (e.g. if Core v30.3 diverges on C10-B shared-ancestor bump fee!)
  - `c03_boundary_summary` (exact observed fee/change/algorithm across dust 294, cost-of-change 711, min-viable-change 980)
  - `c08_core_vs_adapter_table` (exact factual Core response & lock side effect vs adapter refusal for all 6 fixtures)
  - `c14_exact_vsize_result` (`MANUAL_OK` vs honest `MANUAL_REJECTED` if 109 vB low-R occurred, plus 3/3 negative rejections)
  - `scientific_findings`: explicit non-empty list if any real Core v30.3 divergence or boundary subtlety was observed (NO invented D10 threshold!).

---

## 5. Export Layout, Disclosure Hygiene & Verification Gate (`tests_o9_cases/`)

1. **Export directory layout (`/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r3-o9-14cases/`):**
   - Refuse if `export_dir` already exists (`O9CaseRefusal('EXPORT_EXISTS')`). Create with `0700`, files `0600`, `fsync` every file and directory.
   - `sanitized/report.json`: canonical JSON of `paper01_o9_cases14_v1` (ZERO raw PSBTs, raw txs, descriptors, or passwords).
   - `sanitized/report.framed`: `b'paper01_o9_cases14_v1\x00' + sanitized_report_bytes`, verified via **`paper01_signing.boundary.check_report(framed, all_launch_passwords)`** BEFORE writing!
   - `raw/<sha256>.json`: private `0700`/`0600` hash-addressed raw request params (auth-stripped) + raw Core response bytes for EVERY RPC dispatch, scanned against ALL launch passwords (zero password bytes anywhere in `raw/`) so every PSBT, signature, and parity claim can be independently re-derived!
   - `manifest.json`: per-file SHA-256 + byte counts for every file under `sanitized/` and `raw/`, plus `code_digest` (SHA-256 of canonical `(filename, file_sha256)` across `paper01_o9_cases/*.py`), verified after export!
2. **`tests_o9_cases/test_o9_14cases.py`:**
   - Runs `run_o9_14cases()` end-to-end against real pinned `bitcoind` v30.3 (supporting optional `PAPER01_R3_EXPORT` env var for authoritative export).
   - Asserts `report['integrity_passed'] is True`, exact prospective cell inventory match (0 missing, 0 extra), all 14 cases & 7 axes covered, zero stray `bitcoind` processes, working root deleted, disclosure scan clean, and exports verified when `PAPER01_R3_EXPORT` is set.
   - Reports `scientific_summary` honestly without mutating or retrying empirical outcomes.
3. **Full Regression & Hygiene Gate:**
   - All 6 earlier offline suites pass across seeds `0`, `1`, `20261127` (`188/188` × 3 = `564/564` PASS).
   - All 7 R2 live tests (`tests_live`) pass with `PAPER01_R2_EXPORT` **unset** (preserving `r2-pre-freeze` and `r2-authoritative` untouched!).
   - All 45 mutation anchors in `tests_profile/seeded_mutations.json` match (`bad=0`).
   - Protected paths & all earlier packages (`paper01_{static,runtime,durable,quote,signing,live}`) have **ZERO diff** against `21379d45cba763e02148c4dadd61923eea8e064b`.
   - `paper01_o9_cases/` ≤ 6 modules, ≤ 72,000 B total.
   - Authoritative live bundle exported to `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r3-o9-14cases/` and fully documented in `R3_REPORT.md` + `PROGRESS.md`.
