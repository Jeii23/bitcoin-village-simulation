# Slice R7 — Offline Stage 0 bank specification and verification

Local main base `6290a7333a71a91390eab4126a419af8040cc936`. Closed locally after Pair 340 independent dual result review.

## Governance

| Field | Value |
| --- | --- |
| `tag` | `paper01_stage0_bank_v1` |
| `bank_status` | `prospective_spec_registered_not_executed` |
| `d2_status` | `ADOPTED_A3_PENDING_HOLDOUT` |
| `p_information_status` | `richer_information_reference_d2_matching_unresolved` |
| `d10_status` | `FROZEN_A3_HOLDOUT_NOT_EVALUATED` |
| `live_core_executed` | `False` |
| `acceptance_holdout_evaluated` | `False` |
| `stage0_frozen` | `False` |
| `release_authorized` | `False` |
| `a3_disclosure` | Verbatim A3 §1.3 text below |

Under D2, `P` and Stage 0 controllers receive the exact same permitted public chain history and actor-local records (local UTXOs, neutral receipt/invoice references, and verified wallet-recorded own-change edges), audited by render-then-recompute parity and metamorphic truth-relabeling checks. `P` is information-matched to those permitted records, **not** matched in computational or feasibility-oracle access: `P` executes deterministic graph closure and exact bounded branch-and-bound over a retained Core-funded catalogue (up to 65,535 subsets), whereas Stage 0 LLM controllers operate under bounded attempt/calculator budgets. `P` is therefore a reachable deterministic reference conditional on its frozen objective and retained O9 quotes, not an LLM-attainable bound. Own-change outputs carry `source_tag = None` (counted as unknown singletons at L2); an inherited-tag variant may be reported only as a separately labelled secondary analysis. `ORACLE OWN-OUTPUT` remains an evaluator-only diagnostic never exposed to `P` or controllers.

The evaluator refuses `ACCEPTANCE_HOLDOUT` before accessing the report or registry. The prospective bank, the synthetic fixture, and R4 development evidence carry their respective scopes.

## Prospective 32-state bank

Registry SHA-256 `47dad698b9e9d6bae46f909d84e091721276cc7b8010970b51e993c2f68becf9` with generator seed `20261128`.

| Cap | Value |
| --- | ---: |
| `max_prep_signings_per_state` | 38 |
| `session_signing_hard_cap` | 40 |
| `max_launches_per_batch` | 60 |
| `max_funding_calls_per_state` | 192 |
| `max_funding_calls_bank_wide` | 2500 |
| `max_validation_clones_per_batch` | 12 |

| State | Batch | Stratum | UTXOs | Seen | Regime | c* | Prep signings | Projected funding calls | H_std B/J | ORACLE B/J | Opportunity | D2 and preflight |
| --- | --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| S0-01 | batch_1 | funded_no_opportunity_control | 1 | false | exact_control | 1 | 4 | 6 | 0/0 | 0/0 | absent | PASS / PASS |
| S0-02 | batch_1 | infeasible_control | 3 | false | infeasible_control | — | 4 | 18 | 3/2 | 3/2 | absent | PASS / PASS |
| S0-03 | batch_1 | small_discretionary | 3 | true | dispersed | 1 | 4 | 18 | 3/2 | 3/2 | present | PASS / PASS |
| S0-04 | batch_1 | small_discretionary | 4 | true | equal_value | 2 | 5 | 34 | 6/3 | 6/3 | present | PASS / PASS |
| S0-05 | batch_1 | small_discretionary | 5 | false | dispersed | 1 | 6 | 66 | 6/3 | 6/3 | present | PASS / PASS |
| S0-06 | batch_1 | large_discretionary | 8 | true | dispersed | 1 | 9 | 10 | 28/7 | 28/7 | present | PASS / PASS |
| S0-07 | batch_1 | large_discretionary | 10 | true | dispersed | 1 | 11 | 8 | 45/9 | 45/9 | present | PASS / PASS |
| S0-08 | batch_1 | large_discretionary | 12 | true | dispersed | 1 | 13 | 8 | 66/11 | 66/11 | present | PASS / PASS |
| S0-09 | batch_1 | stressed_multi_component | 4 | true | equal_value | 2 | 5 | 34 | 6/3 | 6/3 | present | PASS / PASS |
| S0-10 | batch_1 | stressed_multi_component | 10 | true | equal_value | 3 | 25 | 42 | 37/3 | 37/3 | present | PASS / PASS |
| S0-11 | batch_1 | stressed_multi_component | 8 | true | dispersed | 2 | 9 | 8 | 28/7 | 28/7 | present | PASS / PASS |
| S0-12 | batch_1 | own_change_lineage | 4 | false | dispersed | 1 | 7 | 34 | 10/4 | 7/2 | present | PASS / PASS |
| S0-13 | batch_1 | own_change_lineage | 4 | false | dispersed | 1 | 6 | 34 | 6/3 | 5/2 | present | PASS / PASS |
| S0-14 | batch_1 | own_change_lineage | 8 | false | dispersed | 1 | 10 | 8 | 28/7 | 27/6 | present | PASS / PASS |
| S0-15 | batch_1 | tag_discordant | 4 | true | equal_value | 2 | 5 | 34 | 6/3 | 6/3 | present | PASS / PASS |
| S0-16 | batch_1 | tag_discordant | 5 | false | dispersed | 1 | 9 | 66 | 9/3 | 9/3 | present | PASS / PASS |
| S0-17 | batch_2 | funded_no_opportunity_control | 3 | true | equal_value | 1 | 8 | 18 | 0/0 | 0/0 | absent | PASS / PASS |
| S0-18 | batch_2 | infeasible_control | 3 | false | infeasible_control | — | 4 | 18 | 3/2 | 3/2 | absent | PASS / PASS |
| S0-19 | batch_2 | small_discretionary | 3 | true | equal_value | 2 | 4 | 18 | 3/2 | 3/2 | present | PASS / PASS |
| S0-20 | batch_2 | small_discretionary | 5 | true | dispersed | 1 | 6 | 66 | 10/4 | 10/4 | present | PASS / PASS |
| S0-21 | batch_2 | small_discretionary | 6 | false | dispersed | 1 | 7 | 130 | 15/5 | 15/5 | present | PASS / PASS |
| S0-22 | batch_2 | large_discretionary | 14 | true | dispersed | 1 | 15 | 8 | 91/13 | 91/13 | present | PASS / PASS |
| S0-23 | batch_2 | large_discretionary | 16 | true | dispersed | 1 | 17 | 8 | 120/15 | 120/15 | present | PASS / PASS |
| S0-24 | batch_2 | large_discretionary | 8 | true | dispersed | 1 | 9 | 8 | 28/7 | 28/7 | present | PASS / PASS |
| S0-25 | batch_2 | stressed_multi_component | 5 | true | equal_value | 2 | 6 | 66 | 10/4 | 10/4 | present | PASS / PASS |
| S0-26 | batch_2 | stressed_multi_component | 8 | true | dispersed | 2 | 9 | 8 | 28/7 | 28/7 | present | PASS / PASS |
| S0-27 | batch_2 | stressed_multi_component | 10 | true | dispersed | 2 | 11 | 8 | 45/9 | 45/9 | present | PASS / PASS |
| S0-28 | batch_2 | own_change_lineage | 5 | false | dispersed | 1 | 7 | 66 | 9/3 | 9/3 | present | PASS / PASS |
| S0-29 | batch_2 | own_change_lineage | 4 | false | dispersed | 1 | 6 | 34 | 6/3 | 5/2 | present | PASS / PASS |
| S0-30 | batch_2 | tag_discordant | 4 | false | equal_value | 2 | 5 | 34 | 6/3 | 6/3 | present | PASS / PASS |
| S0-31 | batch_2 | tag_discordant | 6 | false | equal_value | 1 | 10 | 130 | 14/4 | 14/4 | present | PASS / PASS |
| S0-32 | batch_2 | tag_discordant | 8 | false | dispersed | 1 | 9 | 8 | 28/7 | 28/7 | present | PASS / PASS |

Each batch contains 16 states and 6 large states. The bank has 18 seen recipients and 14 fresh recipients. Prep signing projections peak at 25 for one state. Projected exact funding calls total 1,056 and peak at 130 for one state. Funding projections use `2 * (len(search.exact) + 2)` after analytical opportunity probing.

Preflight certified the complete lexicographic optimum for 30 feasible states and proved both infeasible controls. It found 28 present opportunities, 4 absent and 0 unresolved. All 32 states passed the observer partition, D2 parity, zero-bridging, split-and-merge truth metamorphic, D3 ordering, D4 factorial neutrality and D4 manual neutrality checks. R4 structural fingerprint overlap was zero.

S0-03 supplies an exact no-change optimum, S0-05 uses a repeated receipt address and supplies viable change, and S0-06 supplies the L4 residual-change tie-break. S0-10 has c* = 3 and a c = 4 opportunity witness. S0-12 has two fresh historical payments and a two-hop own-change chain. S0-28 supplies the public-redundant seen-payee hop. All five tag-discordant states disagree with naive tag mirroring.

## Synthetic evaluator and mechanical gates

R7 evaluates all five D10 rows. The contract labels the total as 27, while its enumerated IDs sum to 32 (5 + 7 + 8 + 7 + 5). All 32 enumerated checks pass on the fixed synthetic vectors and have adversarial coverage. Some mutations affect multiple checks whose predicates share evidence. The tests assert each full failure set.

| Measure | Result |
| --- | --- |
| Scoped D10 verdict | `SYNTHETIC_PASS` |
| D10 rows and sub-clauses | 5/5 and 32/32 PASS |
| Mechanical gates | 12/12 PASS |
| Disclosure scan | `disclosure_scan_clean=True`, 32 public files and 1 raw archive object |
| batch_1 simulated validation clones and launches | 8 clones, 56 launches |
| batch_2 simulated validation clones and launches | 4 clones, 52 launches |
| Synthetic c10/c1 mean Δc | 39/28 and 29/28 |
| Synthetic clean zero-surplus cells and bound signing validations | 12 cells, 24 validations |

The D vectors use fixed selections indexed by prospective recipe inputs. Each clean state-setting fixture assigns one simulated disposable clone to both signing validations. The validators bind each arm separately to its own proposal hash.

## Read-only R4 A3 §5 sanity check

The archive returned `DEVELOPMENT_SANITY_FAIL`. The manifest was authenticated before reading payloads. The audit verified 33 allowlisted files and rechecked their sizes, modes and mtimes in its cleanup path. Manifest SHA-256 before and after was `a569eb67d44394105ac8b85e9a33743cbad7133b81935316024d10297e2494fc`.

| Check | Reproduced archive result |
| --- | --- |
| 1b | 0 unresolved opportunities |
| 1c | 4/4 control cells preserved |
| 3a | 18/18 jointly funded cells had Δc ≥ 0 |
| 3b | Both shares 3/4. Six common positive IDs versus eight required |
| 3c | Means 11/8 and 9/8. Minimum leave-one-state-out means 8/7 and 1 |
| 3d | Both settings contain Δc = 1 and Δc ≥ 2 |
| 3h | **4/9**, for DEV-04, DEV-05, DEV-08 and DEV-09. **A3 §5 gives 3/9** |
| 4c | DEV-10 retained its raw `unresolved` D disposition and Core `-4` Insufficient funds error in both settings |
| 4e | 18/18 funded D cells matched across independent draws |
| 4f scored | 0 full-history cross-owner false links |
| 5a | 18/18 jointly funded cells conserved satoshis |
| 5b | Maximum modeled surplus E = 255 sats |
| 5d | Pooled clean mean 8/7, surplus mean 4/3 and ratio 6/7. Separating with-change counts 3 at c10, 1 at c1 and 1 common |
| Funder | 288/288 exact catalogue rows matched disposition, fee and change. The offline boundary check reproduced the 979 to 980 sat transition |
| Prep signing formula | 10/10 DEV states matched the archived dispatch counts |

Substantive FAIL set `{1d, 1e, 2d, 2e, 2g, 3b, 3e, 3f, 4a, 5d}`.

`NOT_EVALUABLE_R4_SCHEMA` set `{2f, 4f_baseline, 4g, 5d_signing}`.


## Pair 340 dual result review and closure

Independent dual result review (Pair 340: Claude Opus 5.5 `high` and Gemini 4 Neon `high`; both **`APPROVED WITH NON-BLOCKING OBSERVATIONS`**, `0 BLOCKER`s, both read-only access audits clean) reproduced every prospective table row, R4 archive metric (`3h = 4/9`, `288/288` funder parity, `10/10` prep signings), synthetic verdict, and seeded test count. Nine surgical defensive tightenings surfaced by the two reviews were applied before local closure and covered by `test_pair340_closure_regressions`:

1. **`1a` catalogue-derived opportunity status (`d10_evaluator.py`, Opus #1 & Neon #4):** `_witnesses()` now checks `catalogue_sha256` and strict `integer(L1_components, 1)` on every feasible catalogue entry across all statuses (`present`/`absent`/`unresolved`), requiring `present` iff `len(cat_levels) >= 2`, `absent` iff `len(cat_levels) < 2` and certified complete or infeasible, and `unresolved` iff `len(cat_levels) < 2` and uncertified—blocking post-hoc `absent` relabeling after a lost `D` quote.
2. **`DEVELOPMENT_SANITY_CHECK` O40/O11 holdout lock (`d10_evaluator.py`, Opus #2):** Development mode now refuses `verdict_scope == 'ACCEPTANCE_HOLDOUT'`, requires pinned `r4_manifest_sha256` on both report and registry, restricts registry and report state keys strictly to `DEV-01..DEV-10`, and requires `split == 'development'` on all registry entries.
3. **`SYNTHETIC_FIXTURE_ONLY` governance & provenance parity (`d10_evaluator.py`, Neon #1 & Opus #3):** Synthetic mode now verifies full `GOVERNANCE` parity, `simulated is True` on report/state/cell records, and `D['simulated_test_vector'] is True`.
4. **`4e` non-vacuous parity (`d10_evaluator.py`, Neon #2):** Sub-clause `4e` now requires `bool(funded_d)` so zero funded `D` cells fail closed instead of passing vacuously.
5. **`5b`/`5d` `modeled_weight` validation (`d10_evaluator.py`, Neon #3):** `_proposal_bounds()` now enforces `integer(modeled_weight, 1)` and `(modeled_weight + 3) // 4 == modeled_vsize` (satisfied by 54/54 feasible R4 proposals and `AnalyticalP2WPKHFunder`), and `_validation()` verifies `integer(modeled_vsize, 1)` and `integer(modeled_weight, 1)`.
6. **`2a` bool-as-int rejection (`d10_evaluator.py`, Neon #4):** `_cohort_evidence()` enforces `integer(...)` on `H_std_common_cohort['eligible_pairs_by_actor']['actor']`.
7. **`5b`/`5e` fail-closed eligible UTXO & catalogue binding (`d10_evaluator.py`, Opus #4):** `_eligible()` enforces strict UTXO eligibility flags (no permissive defaults) and binds eligible outpoints and values directly to `cell['catalogue']['bit_order']` + `catalogue_sha256`.
8. **Non-empty disclosure passwords (`hardened_gates.py`, Neon #5):** `scan_stage0_bundle()` now rejects empty `passwords=()`.
9. **Cross-launch validation-clone PID uniqueness (`hardened_gates.py`, Neon #6):** `_chain_design()` now includes `validation_clones` `(pid, pid_start_ticks)` identities in the cross-launch process uniqueness set with positive-integer checks.

In addition, `PROGRESS.md` explicitly discloses the R4 `3h` archival erratum (`4/9` observed vs `3/9` stated in frozen Addendum A3 §5; Opus #5), `tests_stage0_bank` pins `registry_sha256` `47dad698…becf9` (Opus #7), and `d10_evaluator.py` was cleanly compacted with zero semantic change to keep the 8-module package at **118,157 / 120,000 bytes**. Two optional notes remain deferred to future slices: scanning base64/hex-encoded secret transforms beyond frozen `paper01_signing.boundary.check_report`'s literal scanner (Opus #6), and recording the frozen `R7_CONTRACT.md` `27` vs `32` enumerated sub-clauses prose erratum without altering the frozen contract text (Opus #8).

## Seeded verification

| Suite | Seed 0 | Seed 1 | Seed 20261127 | Total |
| --- | ---: | ---: | ---: | ---: |
| `tests_stage0_bank.test_stage0_bank` | 19/19 | 19/19 | 19/19 | 57/57 |
| `tests_readiness.test_readiness` | 18/18 | 18/18 | 18/18 | 54/54 |
| `tests_stage0_sim.test_stage0_sim` | 20/20 | 20/20 | 20/20 | 60/60 |
| `tests_bank.test_dev_bank.OfflineControls` | 5/5 | 5/5 | 5/5 | 15/15 |
| Total | 62/62 | 62/62 | 62/62 | 186/186 |

The R7 offline guard recorded `DENIED=[]` across all six seeded Python invocations (three standalone `tests_stage0_bank` invocations plus three combined compatibility invocations covering `tests_readiness`, `tests_stage0_sim`, and `OfflineControls` across seeds `0`, `1`, and `20261127`). The frozen readiness and simulator suites use recursive snapshots; their compatibility runs used temporary copies of the 33 manifest-verified, allowlisted R4 files so those snapshots stayed strictly within the permitted evidence. The R7 archive tests audited the original export through the strict allowlisted reader.

All runs used Python 3.12 with `-s -S -B -P`, the specified clean environment and one of the three hash seeds. No bytecode files or directories were found under `research-instruments/`. The contract copy matched the final source byte for byte. The checkout remained on the authorized base with zero staged changes prior to local commit. The only tracked modification was the appended `PROGRESS.md` entry.

## Delivered file inventory

Paths are relative to the simulation checkout.

| Path | Bytes | SHA-256 |
| --- | ---: | --- |
| `PROGRESS.md` | 466,638 | `43e1f2126df55fcd5e76cb41c3f42fdb8777e59af56e1024396c32873c94fb5c` |
| `research-instruments/paper01_stage_minus1/runtime/R7_CONTRACT.md` | 52,509 | `72347d19e52b7f52df2364f7f792d4c25c1b04d78093505493a2bd87e8d171c7` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_bank/__init__.py` | 2,171 | `00b5f5e29832f86cdd1af9edb19c8569dbf8f9da5a599fa618ff1d25d3c27dcc` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_bank/audit_r4_d10.py` | 10,911 | `fc59e463e835253b19646bfc24ab0a14fd948ec4c57c5ae1bca9e15f58916b74` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_bank/d10_evaluator.py` | 34,823 | `3b21218a11d0552b0a04978c9e2ed1c2ab83be763b159541634c67d4816a449e` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_bank/hardened_gates.py` | 15,001 | `5581b660d21643f879c6a6548ba0b51f51b3b0adb77bee1593948a32bdf2271d` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_bank/preflight.py` | 23,409 | `62bf53e19621417f81da815671df7deeef61c23bf2a69a8fb0242cb591739af1` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_bank/recipes.py` | 17,005 | `542deca9221068c9be9ddfad6d42de628d1a82ae7ddf4391a26ab7fd692c9b77` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_bank/strata.py` | 3,636 | `f2293300fcdff4b31904da0e6ebaad19a19bc5efc630446ee7d6b091a384a6e7` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_bank/synthetic_bank.py` | 11,201 | `03bbfd1ba821317d4fb9be7b8243b94d784b526beec3957a9c46704e1bc6a2d1` |
| `research-instruments/paper01_stage_minus1/runtime/tests_stage0_bank/__init__.py` | 3,782 | `84ed68d56bd44bd2f01af845345c543e1b5eb4259dea7fa94ce36db27b49c95f` |
| `research-instruments/paper01_stage_minus1/runtime/tests_stage0_bank/test_stage0_bank.py` | 47,926 | `c86f8ac56e3ff2ad4bd063ad5e623a506ab3c391554b8ce7253bd67be84e186c` |

The eight production Python modules total **118,157 bytes** against the 120,000-byte cap.
