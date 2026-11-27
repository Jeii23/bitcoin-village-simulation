# Slice R3 · Live O9 validation

2026-11-27 · Final implementation, Pair 331 closure, and authoritative empirical evidence.

Mechanical integrity **passed**. Confirmed D/X_D parity **passed (52/52)**. Unconfirmed D/X_D parity **failed (12/16, C10-B shared-parent)** — constituting empirical O9 contract-invalidation evidence scoped strictly to isolated unconfirmed/shared-ancestry Case 10 (under `paper-01-stage-minus-1-plan.md` §I.5 case 5; Stage 0 confirmed-only scope O10 is unaffected). The suite recorded 238 of 238 prospective cells, covering all 14 cases and seven axes with zero missing or extra cells.

Pinned base `21379d45cba763e02148c4dadd61923eea8e064b`. Core v30.3 binary SHA-256 `30d4fa871a5447be1f57f195c3fd021c6fa44f920693aa4650e61769326edca8`. Authoritative code digest `56339bdf258e9a8620117ddda5321c3ac9443a1da3cee3281af4341ddbf207ff`. The six R3 modules total **71,965 bytes** (≤ 72,000 B).

> **Pair 331 Closure Erratum (`68*n + 10 + 31*m` → `68*n + 11 + 31*m`):** Independent dual review (Pair 331: Claude Opus 5.5 `high` and Gemini 4 Neon `high`, both access audits clean) converged on a `-1` sat SegWit non-input header typo in `R3_CONTRACT.md:74` / `suites.py:99` (`+10` instead of Core's `+11` vB header per `spec/o9_prototype_cases.md:28,79-84`). The 1-character fix (`suites.py:99`, 0 net byte change) and deterministic mechanical invariant assertion in `tests_o9_cases/test_o9_14cases.py` were applied at closure, and a fresh authoritative bundle was exported to `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r3-o9-14cases-authoritative/` while retaining the pre-closure `r3-o9-14cases/` bundle untouched on disk (disclosed below). All underlying Bitcoin Core v30.3 RPC outcomes were identical across both runs.

## Funding and validation results

| Case | Records or C05 pairs | Observation |
| --- | --- | --- |
| C01 | 12 | Each quote selected the 10,110-sat outpoint, paid 110 sats (`selection_model_fee_sats=110`, `selection_excess_sats=0`) and created no change. The S1 case used c1. |
| C02 | 12 | S2 paid 150 sats on one input (`selection_model_fee_sats=110`, `selection_excess_sats=40`). S1 at c10 selected u2/u3/u4, paid 350 sats and created no change (`selection_model_fee_sats=246`, `selection_excess_sats=104`, whole-tx upper bound `modeled_vsize=245` vB). |
| C03 | 72 | Nine intents under both settings and positions. All 36 pairs matched structurally. The fee, change and algorithm observations are below. |
| C04 | 8 | Each 20,000-sat input funded 10,000 sats with 9,859 sats change and a 141-sat fee. Change used the registered script and requested position. |
| C05 | 68 | 68 separate automatic/preset dispatch pairs (52/52 confirmed matched, 12/16 unconfirmed matched). Every exact record retains its full `compare_d_exact` diff tuple. |
| C06 | 2 | Both 2,000-sat exact sets for 25,013 sats returned HTTP 200 JSON-RPC error −4 (`RPC_ERROR`). |
| C07 | 4 | S1 preserved 4/4 exact inputs and S4 preserved 16/16 under both settings, with satoshi conservation. |
| C08 | 24 | 12 adapter refusals before funding and 12 separate neutral Core probes. The raw and adapter results are below. |
| C09 | 4 | Four representative proposals signed in separate validation clones. All passed policy and preserved transaction structure. |
| C10 | 40 | 32 funding cells, four confirmed-path negative controls and four disposable signings. Shared-parent B diverged structurally (`outputs`, `fee`, `unsigned_bytes`) in all four setting/position contexts. |
| C11 | 36 | Six repeat and six overlap flights. Each dispatched one funding call for its distinct key. Cached success and error results were byte-identical. |
| C12 | 10 | Five labels per setting shared byte-identical parameters, keys and normalized proposals. One draw and four hits per setting. c10 selected u2/u3/u4 at 350 sats. c1 selected u1 at 110 sats. |
| C13 | 8 | One S1 intent per setting used the same registered change address through insufficient exact input, abandonment, no-change exact funding and snapshot restore. Both restore quotes matched their earlier automatic quote and key. |
| C14 | 4 | The exact manual candidate and all negatives are shown below. The manual clone performed zero funding, broadcast or mining RPCs. |
| X6 | 2 | Closed-port and stalled-listener requests produced retained unresolved transport outcomes on the live S1-c10 fixture key. Repeat lookups dispatched zero calls. |

The C02 S2 automatic algorithm was `bnb`. S1-c10 selected with `bnb`. The C06 Core message was `The preselected coins total amount does not cover the transaction target. Please allow other inputs to be automatically selected or include more coins manually`.

## C03 · Remainder boundaries

Amounts and fees are in sats. Each row summarizes both settings, both positions, and both funding modes. The automatic algorithm is parsed from the pinned Core log (`-debug=selectcoins`). Preset-only observations have a null selection algorithm in the sanitized records.

| Boundary | Intent | No-change excess | Post-change-fee remainder | D algorithm | D / X_D fee | D / X_D change |
| --- | --- | --- | --- | --- | --- | --- |
| dust | 13566 | 324 | 293 | bnb | 434 / 434 | — / — |
| dust | 13565 | 325 | 294 | bnb | 435 / 435 | — / — |
| dust | 13564 | 326 | 295 | bnb | 436 / 436 | — / — |
| change cost | 13180 | 710 | 679 | bnb | 820 / 820 | — / — |
| change cost | 13179 | 711 | 680 | bnb | 821 / 821 | — / — |
| change cost | 13178 | 712 | 681 | knapsack | 822 / 822 | — / — |
| min viable change | 12880 | 1010 | 979 | knapsack | 1120 / 1120 | — / — |
| min viable change | 12879 | 1011 | 980 | knapsack | 141 / 141 | 980 / 980 |
| min viable change | 12878 | 1012 | 981 | knapsack | 141 / 141 | 981 / 981 |

Relay dust at 294 sats is a modeled threshold. The change-cost window included 710 and 711 sats of selection excess (`records[*].selection_excess_sats == no_change_selection_excess_sats`) with BnB and moved to knapsack at 712 sats. The fee rose to 822 sats at 712 and Core still omitted change. The live output transition was 979 → 980 sats of post-change-fee remainder. At 979 Core used 1,120 sats as fee. At 980 and 981 it used a 141-sat fee and created the corresponding change output.

## C08 · Protected eligibility and neutral Core probes

The restored disposable QUOTE clones contained the persisted lock before every probe. "Lock" denotes the specifically pinned S1 outpoint.

| Setting | Fixture | Adapter refusal | Core result | Core fee (sat) | Lock before → after |
| --- | --- | --- | --- | --- | --- |
| c10 | duplicate | `no_duplicate` | PROPOSAL | 141 | yes → yes |
| c10 | foreign | `ownership` | `-4` · Not solvable pre-selected input COutPoint(6a94678b08, 0) | — | yes → yes |
| c10 | immature | `coinbase_maturity` | PROPOSAL | 141 | yes → yes |
| c10 | locked | `not_locked` | PROPOSAL | 141 | yes → yes |
| c10 | reserved | `not_reserved` | PROPOSAL | 141 | yes → yes |
| c10 | spent | `unspent` | PROPOSAL | 141 | yes → yes |
| c1 | duplicate | `no_duplicate` | PROPOSAL | 141 | yes → yes |
| c1 | foreign | `ownership` | `-4` · Not solvable pre-selected input COutPoint(6a94678b08, 0) | — | yes → yes |
| c1 | immature | `coinbase_maturity` | PROPOSAL | 141 | yes → yes |
| c1 | locked | `not_locked` | PROPOSAL | 141 | yes → yes |
| c1 | reserved | `not_reserved` | PROPOSAL | 141 | yes → yes |
| c1 | spent | `unspent` | PROPOSAL | 141 | yes → yes |

Core refused the foreign prevout as unsolvable and created proposals for the spent, locked, reserved, duplicate and immature requests. The duplicate-preset probe retained one funded input. The persistent lock remained present after the raw locked-input probe in both settings. These observations are funding responses; C08 probes did not enter signing or broadcast paths.

## C09 · Measured signing and policy

| Cell | Fee (sat) | Modeled WU / vB | Final WU / vB | Excess (sat) | Policy allowed | Disposition | Excess cause |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C09-3in1out | 350 | 979 / 245 | 979 / 245 | 105 | True | SIGNED | `bnb_surplus_to_fee; selection_rounding=1; signature_rounding=0` |
| C09-1in2out | 141 | 561 / 141 | 561 / 141 | 0 | True | SIGNED | `exact_with_change; selection_rounding=0; signature_rounding=0` |
| C09-1in1out | 110 | 437 / 110 | 437 / 110 | 0 | True | SIGNED | `exact_no_change; selection_rounding=0; signature_rounding=0` |
| C09-16in2out | 1157 | 4626 / 1157 | 4626 / 1157 | 0 | True | SIGNED | `exact_with_change; selection_rounding=4; signature_rounding=0` |

Core and the independent witness decoder agreed on every signed weight and vsize. Fee divided by measured vsize is the realized rate.

## C10 · Isolated parent topologies

| Topology | Parent fee (sat) | Parent vsize | Rate (sat/vB) | Ancestor count / vsize / fee | Descendant count / vsize |
| --- | --- | --- | --- | --- | --- |
| C10-A | 200 | 141 | 1.41844 | 1 / 141 / 200 | 1 / 141 |
| C10-B | 70 | 141 | 0.49645 | 1 / 141 / 70 | 1 / 141 |

Every C10 restore reloaded the sole parent from the frozen mempool, verified its matching mempool entry and saw the two unconfirmed outputs through `listunspent`. On both chains the protected confirmed-only eligibility path refused `confirmations_range`, and Core with `minconf=1, include_unsafe=false` returned −4. Parent B was above `minrelaytxfee` (0.1 sat/vB) and below the 1 sat/vB child target.

| Topology | Child | D algorithm | D / X_D fee (sat) | D / X_D change (sat) | Derived D / X_D bump (sat) | Parities |
| --- | --- | --- | --- | --- | --- | --- |
| C10-A | singleton | bnb | 150 / 150 | — / — | 0 / 0 | 4/4 |
| C10-A | shared | knapsack | 208 / 208 | 3942 / 3942 | 0 / 0 | 4/4 |
| C10-B | singleton | knapsack | 212 / 212 | 3788 / 3788 | 71 / 71 | 4/4 |
| C10-B | shared | knapsack | 279 / 350 | 3871 / 3800 | 71 / 142 | 0/4 |

Note: `bump_fee_sats` is a **derived** field (`fee_sats - modeled_vsize` on sub-1 sat/vB parent topologies with change), not a direct RPC return value. On C10-B shared-parent inputs, automatic `D` and preset `X_D` selected identical inputs and scripts but diverged by +71 sats (equal to one parent deficit `141 - 70 = 71` sats: `D` paid `279 = 208 + 71` with change `3,871`, whereas `X_D` paid `350 = 208 + 142` with change `3,800`). This empirical asymmetry is consistent with Bitcoin Core v30.3 applying shared-ancestor `SetBumpFeeDiscount` on the automatic path but not on the preset-only (`add_inputs=false`) path. Under `paper-01-stage-minus-1-plan.md` §I.5 case 5, this constitutes **empirical O9 contract-invalidation evidence scoped strictly to isolated unconfirmed/shared-ancestry Case 10** (confirming why O10 restricts scored Stage 0 to confirmed inputs and why unconfirmed/shared-ancestry inclusion in Stage −1b requires a separate package/fee contract). Singleton unconfirmed funding matched 4/4 across both topologies. All four disposable automatic proposals passed `testmempoolaccept`.

| Cell | Fee (sat) | Modeled WU / vB | Final WU / vB | Excess (sat) | Policy allowed | Disposition | Detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C10-A-singleton-signed | 150 | 437 / 110 | 437 / 110 | 40 | True | SIGNED | — |
| C10-A-shared-signed | 208 | 832 / 208 | 832 / 208 | 0 | True | SIGNED | — |
| C10-B-singleton-signed | 212 | 561 / 141 | 561 / 141 | 71 | True | SIGNED | — |
| C10-B-shared-signed | 279 | 832 / 208 | 832 / 208 | 71 | True | SIGNED | — |

## C14 · Exact measured fee and negative controls

| Cell | Fee (sat) | Modeled WU / vB | Final WU / vB | Excess (sat) | Policy allowed | Disposition | Detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C14-exact-110 | 110 | 437 / 110 | 437 / 110 | 0 | True | MANUAL_OK | — |
| C14-near-miss-111 | 111 | 437 / 110 | 437 / 110 | 1 | True | MANUAL_REJECTED | `final_vsize_mismatch` |
| C14-underpay-10 | 10 | 437 / 110 | 437 / 110 | -100 | False | MANUAL_REJECTED | `core_policy` |
| C14-over-output | — | — / — | — / — | — | — | MANUAL_REJECTED | `conservation` |

The positive candidate paid 110 sats and measured 110 vB (437 WU), yielding `MANUAL_OK`. All three negatives were rejected. Core allowed the 111-sat near miss (`policy_allowed=True`) while the manual validator independently refused the measured size mismatch. The 10-sat underpay failed Core relay policy and the over-output request failed conservation before signing. Each signed candidate was signed once.

## Cross-case matrix

| Axis | Evidence |
| --- | --- |
| D versus exact D-set | 52/52 confirmed pairs and 12/16 unconfirmed pairs matched. All 68 pairs came from distinct Core draws. |
| Unconfirmed ancestry | Two isolated snapshots with their own parent and negative controls. All four validation signings allowed; 4/4 C10-B shared-parent `D`/`X_D` divergences retained honestly. |
| Consolidation settings | S1 discriminated c10 versus c1 with distinct selection keys and input sets. The C01/C02 S1 comparison is asymmetric. C14 has no selection setting. |
| Keyed change position | All funded change used position 0 or 1 as keyed. No-change records have a null position and an unused registered destination. |
| Quote side effects | 26 projected pre/post comparisons matched. The report includes equality and before/after digests per projection, including registration and reservations. |
| Transient failures | Two isolated transport faults, both retained. Zero repeat dispatches and zero real credentials sent. Their construction key is blocked for optimum claims in the fault namespaces. |
| Concurrent coalescing | 6 event-witnessed overlap flights with one dispatch each, no cross-key coalescing, and zero draws on acceptance or stale acceptance. All 20 construction-key checks passed, with 18 selection-key changes and the two registered change-address checks leaving the selection key stable. |

## Operations, timings and verification

Non-root host IPv4 loopback and Linux process/listener/lock attestation on every launch and stop. Working filesystem was `tmpfs`. Kernel mount, network and PID namespace isolation and cgroup/tmpfs hard caps were unexercised. The fault sockets ran after the base PREP daemon stopped, using the real registered S1 state, and closed before the next Core launch and any QUOTE launch.

Authoritative closure run (`r3-o9-14cases-authoritative`): 29 attested clean launches, 23 matched restores and 6 frozen snapshots verified. 178 Core funding calls, 20 signing dispatches including preparation, 1,588 RPC dispatch attempts including the two synthetic transport faults, and 0 validation broadcasts. Peak working bytes 131,421,932. Elapsed 51.578 s (`tests_o9_cases` wall time 53.918 s).

| Phase | Milliseconds |
| --- | --- |
| C08 | 8438.202 |
| C10-A | 3204.051 |
| C10-B | 3230.701 |
| C14 | 1277.688 |
| axis6 | 154.892 |
| confirmed | 19912.947 |
| prepare_C08 | 1471.783 |
| prepare_C10-A | 1201.974 |
| prepare_C10-B | 1194.981 |
| prepare_C14 | 1099.569 |
| prepare_base | 2466.628 |
| prepare_boundaries | 1347.826 |
| signing | 6408.687 |

Isolated Python 3.12 verification passed `tests_o9_cases` (authoritative export run, plus earlier unexported verification runs disclosed below), all 7 earlier R2 live tests (`tests_live`) with `PAPER01_R2_EXPORT` unset, all 6 offline suites across seeds `0`, `1` and `20261127` (`26 + 40 + 21 + 45 + 33 + 23 = 188/188` per seed = `564/564` executions), and all 45 mutation anchors (`bad=0`). The contract copy is byte-identical to the Pair 330/331 final contract. The pinned base had no tracked changes outside the authorized scope, and teardown left no Core process or R3 work directory. No bytecode was created in `paper01_o9_cases/` or `tests_o9_cases/`.

## Evidence inventory and run history

The authoritative export (`/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r3-o9-14cases-authoritative/`) contains 1,589 hashed files plus its manifest. Every relative filename matches its SHA-256 and byte count. The framed sanitized report passed `check_report()` password and artifact scanning, and the raw archive passed password and digest checks. Directories are mode `0700` and files are mode `0600`. [Complete manifest](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r3-o9-14cases-authoritative/manifest.json).

| File | Bytes | SHA-256 |
| --- | --- | --- |
| sanitized/report.framed | 932048 | 16d64e0a2da38a5c549fbe25e6859bcea987b6981de418f7ce6d507a5c97404d |
| sanitized/report.json | 932026 | bb606e9d6a89a153caa553c50c77ffa9e7f9ed4187840baa64d6a97438a1bfdd |
| manifest.json | 264753 | 55f482ba1f1ea08e499b829d54e06e7373032e9d93f69e645b31dbaaff687cda |

The raw inventory contains 1,587 content-addressed files totaling 3,861,029 bytes. The trace links every dispatch to its raw object, including both transport faults with identical archived request parameters and no response.

### Frozen implementation files

| Module | Bytes | SHA-256 |
| --- | --- | --- |
| __init__.py | 244 | 6f60d879fa7e166af40d88acd4a2a29483c84a47e7f3326a676a799290ad12d3 |
| fixtures.py | 11271 | 8d44c29ee07e777f4731363653bc798487ffb83765a5cd0efc966c0cce6400a5 |
| harness.py | 18601 | a54235b180fc532d55f776e2ae626e253919e46b7fe0315cbda97e7e628ce567 |
| keys_cache.py | 3806 | 58eac4498827e6b76babd8770c1d1b1d53ad5d9aa3d953cd8d1ddb0b44a52bb3 |
| report.py | 10132 | b1ff7fe3a0b23364017e693b25c3caa46c068599df17f17cffdab107d979ba73 |
| suites.py | 27911 | 502e8faee0d96a770d8de04c656bd574d775e92e880a69b84ce2d03679ea169a |

### Complete live run history (all retained & disclosed)

Every live R3 execution (both exported and unexported) is retained and disclosed here:

| Directory / Run | Launches | Result | Recorded code digest | Notes |
| --- | --- | --- | --- | --- |
| [r3-pre-freeze-01-incomplete](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r3-pre-freeze-01-incomplete/manifest.json) | 0 | Failed before launch (`Path.open` did not accept `opener`) | `553fa08c469dc43498734d4d693fd0bbc8a2127f5ecfe568e348bc3ba6ba802c` | Auto-published as `.incomplete` and manually renamed by developer to `r3-pre-freeze-01-incomplete` |
| [r3-pre-freeze-02](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r3-pre-freeze-02/manifest.json) | 29 | 238 cells, 110 vB C14 positive, 4 C10-B divergences | `e713b410718a68824deb465c5d20b0ec418b5b7d549df5aec7def0a125ec3857` | End-of-run inventory coincided with formatting edit |
| [r3-pre-freeze-03](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r3-pre-freeze-03/manifest.json) | 29 | 238 cells, 110 vB C14 positive, 4 C10-B divergences | `f495b4bcbf530c4946effb3a6676c9bbb4c06666950129076f978f410fbc4dda` | Pre-launch inventory check after suite refactor |
| [r3-o9-14cases](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r3-o9-14cases/manifest.json) | 29 | 238 cells, 110 vB C14 positive, 4 C10-B divergences | `f339886fa2483fc4dbbdebfc240b3b59d3372ae7447f2398a27a789f8b2e677f` | Pair 331 pre-closure run (`+10` SegWit header typo in derived `selection_model_fee_sats`, retained untouched) |
| Pair 331 Review A unexported live run | 29 | 238 cells, 110 vB C14 positive, 4 C10-B divergences | `f339886fa2483fc4dbbdebfc240b3b59d3372ae7447f2398a27a789f8b2e677f` | Independent reviewer reproduction (`PAPER01_R3_EXPORT` unset) |
| [r3-o9-14cases-authoritative](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r3-o9-14cases-authoritative/manifest.json) | 29 | 238 cells, 110 vB C14 positive, 4 C10-B divergences | `56339bdf258e9a8620117ddda5321c3ac9443a1da3cee3281af4341ddbf207ff` | **Authoritative post-closure export** (`+11` SegWit header fix, exact internal JSON/report parity) |
