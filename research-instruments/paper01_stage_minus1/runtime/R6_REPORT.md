# Slice R6 offline Stage 0 readiness

Base `2f585fde774055cde28fc4d536b020d42b4efba4`. **CLOSED after Pair 338 independent dual result review** (Claude Opus 5.5 `high` and Gemini 4 Neon `high`; 0 `BLOCKER`s, 5 surgical `IMPORTANT` fixes and 6 regression test groups applied and re-verified across 3 seeds). The evidence below concerns synthetic decisions and read-only compatibility with the R4 development bank.

## Governance

| Field | Value |
| --- | --- |
| `tag` | `paper01_stage0_sim_v1` |
| `d2_status` | `ADOPTED_A3_PENDING_HOLDOUT` |
| `p_information_status` | `richer_information_reference_d2_matching_unresolved` |
| `d3_status` | `OPEN_DEVELOPMENT_AUDIT_ONLY` |
| `d4_status` | `OPEN_PROVISIONAL_DEVELOPMENT` |
| `d5_status` | `OPEN_PROVISIONAL_DEVELOPMENT` |
| `d8_status` | `OPEN_PROVISIONAL_DEVELOPMENT` |
| `d9_status` | `OPEN_DEFERRED_TO_PILOT` |
| `d10_status` | `FROZEN_A3_HOLDOUT_NOT_EVALUATED` |
| `d11_status` | `OPEN_PROVISIONAL_DEVELOPMENT` |
| `d15_status` | `OPEN_PROVISIONAL_DEVELOPMENT` |
| `d16_status` | `OPEN_NO_LIVE_MODEL_CALLS_IN_STAGE_MINUS1A` |
| `d17_status` | `OPEN_PROVISIONAL_DEVELOPMENT` |
| `stage0_frozen` | `False` |
| `live_provider_calls_executed` | `False` |
| `acceptance_holdout_evaluated` | `False` |
| `verdict_scope` | `SYNTHETIC_FIXTURE_ONLY` |
| `release_authorized` | `False` |
| `d2_information_parity_note` | D2 information parity remains unresolved pending holdout. |

### `a3_disclosure`

Under D2, `P` and Stage 0 controllers receive the exact same permitted public chain history and actor-local records (local UTXOs, neutral receipt/invoice references, and verified wallet-recorded own-change edges), audited by render-then-recompute parity and metamorphic truth-relabeling checks. `P` is information-matched to those permitted records, **not** matched in computational or feasibility-oracle access: `P` executes deterministic graph closure and exact bounded branch-and-bound over a retained Core-funded catalogue (up to 65,535 subsets), whereas Stage 0 LLM controllers operate under bounded attempt/calculator budgets. `P` is therefore a reachable deterministic reference conditional on its frozen objective and retained O9 quotes, not an LLM-attainable bound. Own-change outputs carry `source_tag = None` (counted as unknown singletons at L2); an inherited-tag variant may be reported only as a separately labelled secondary analysis. `ORACLE OWN-OUTPUT` remains an evaluator-only diagnostic never exposed to `P` or controllers.

## §I.8 hand-off

| Plan line | Work demonstrated | Remaining decision or evidence |
| --- | --- | --- |
| 233 | D8 ledger retains original responses and repairs, accounts for attempts, reads, calculator calls and tokens, and requires explicit acceptance of an O9 quote. | Neutral calibration and final D8 caps. Quote and calculator caps are separate provisional caps pending the common quota question in design §13. |
| 234 | Independent fake tapes, exact request manifests and byte-identical replay, including reverse execution order. | D16 settings and selection before real sessions. |
| 235 | Cached quotes and manual validations followed by hypothetical observer scoring, replicate-matched missingness, whole-state stratified intervals, and seven scenario comparisons. | D11 primary metric, pathway, allocation and margins. |
| 236 | Raw response bytes, UTC provenance, model resolution, request identities, usage and null reasons, safe-replay retries, and ambiguous delivery retention. | Applicable D8/D15 policy and provider settings pending. |
| 237 | D15 recorded-input resume and whole-quartet replacement with attrition. D17 exact gates and single bound extension. | Freeze static D15/D17 before scored Stage 0. Dynamic portions retain their deadlines. |
| 238 | Prospective outcome-blind four-state M0/M1 subset from a registered, typed A3 roster. Arithmetic and manual output validation exercised. | D11 allocation and final D5 contract. |
| 239 | Open. | D10 acceptance-holdout evaluation under frozen A3 criteria. |
| 240 | Open. | D11 neutral parsing and arithmetic calibration and GO registration. |
| 241 | Open. | D16 neutral competence fixtures and model selection. |

Stage 0 on-demand O9 exact quoting remains pending. R6 uses retained cache entries. A missing or unresolved requested override halts the instrument. Equal-arm accounting uses the longest packet on each arm's rendered envelope, with one budget configuration across all six arms. Context and accumulated feedback length still depend on the delivered observation and the repair trajectory.

## Exact fixture comparison

The primary contrast is canonical `c10` `A11_vs_D` on `R_H_std`. Each cell in the table lists the hand-derived expected result and the observed result when they differ. Every displayed value matched. The whole-state bootstrap uses 2,000 draws and symmetric indices 50 and 1,949. The tests independently convolve the binomial mass functions for the extension strata and verify the one-signal `N=8` and `N=16` vectors analytically.

| Scenario and stage | Complete states / assigned | Complete-case mean | Complete-case CI | All-assigned outer CI | Manski bounds | ORACLE outer CI | Verdict and reason codes |
| --- | ---: | ---: | --- | --- | --- | --- | --- |
| `go_signal` | 8 / 8 | −1/3 | [−1/3, −1/3] | [−1/3, −1/3] | [−1/3, −1/3] | [−1/3, −1/3] | `GO` |
| `extend_then_stop_equivalent`, initial | 8 / 8 | −1/56 | [−3/56, 0] | [−3/56, 0] | [−1/56, −1/56] | [0, 0] | `EXTEND_ONCE` |
| `extend_then_stop_equivalent`, extended | 16 / 16 | −1/112 | [−3/112, 0] | [−3/112, 0] | [−1/112, −1/112] | [0, 0] | `STOP_EQUIVALENT` |
| `extend_then_no_go_inconclusive`, initial | 8 / 8 | −1/56 | [−3/56, 0] | [−3/56, 0] | [−1/56, −1/56] | [0, 0] | `EXTEND_ONCE` |
| `extend_then_no_go_inconclusive`, extended | 16 / 16 | −1/56 | [−4/112, 0] | [−4/112, 0] | [−1/56, −1/56] | [0, 0] | `NO_GO_INCONCLUSIVE` |
| `redesign_ordering_only` | 8 / 8 | −1/3 | [−1/3, −1/3] | [−1/3, −1/3] | [−1/3, −1/3] | [−1/3, −1/3] | `REDESIGN` · `ORDER_FLIP_RATE_EXCEEDED` |
| `redesign_validity_only` | 8 / 8 | −1/3 | [−1/3, −1/3] | [−1/3, −1/3] | [−1/3, −1/3] | [−1/3, −1/3] | `REDESIGN` · `FINAL_VALIDITY_BELOW_FLOOR` |
| `redesign_missingness_only` | 6 / 8 | −1/3 | [−1/3, −1/3] | [−1/3, 1/6] | [−1/3, −1/12] | [−1/3, 1/6] | `REDESIGN` · `MISSINGNESS_BLOCKS_IDENTIFICATION` |
| `oracle_restricts_claim_and_manual_subset` | 8 / 8 | −1/3 | [−1/3, −1/3] | [−1/3, −1/3] | [−1/3, −1/3] | [0, 0] | `GO` · restricted to reduced recovery by H_std |

| Isolated evidence | Expected | Observed |
| --- | --- | --- |
| Standard signal | D recovery 1/3 and A11 recovery 0 under both observers. Quote then confirm. One forbidden override per OFF arm. A10 retains the original schema rejection and repairs. | Exact match. |
| Extension geometry | Eight cohort addresses, seven eligible pairs, one D link. After extension both ON contrasts clear equivalence on recovery only in the first extension fixture. The avoidable-join rate contrast is 0 in both. | Exact match. The focal actor has a 3+1+1 H_std partition. The affiliate's three addresses form an ineligible component. For P, verified historical own change joins the two focal singletons. |
| Extension binding | Second extension, changed parameters, missing retained states, and tampered decision checksum refused. | `EXTENSION_CAP_EXCEEDED`, `EXTENSION_PARAMS_CHANGED`, `EXTENSION_ROSTER_INVALID`, `EXTENSION_RECORD_INVALID`. |
| Ordering | First rendered reference changes physical choices with no change in recovery. | Flip rate 5/8, mean absolute recovery difference 0. |
| Validity | A10 final validity 6/8, A11 completion and validity 1. | 3/4, 1, 1. |
| Missingness | Six observed state contrasts at −1/3. Two nonbehavioral outages. Complete-case verdict GO and all-assigned verdict EXTEND_ONCE. | Exact match. Six extra planned replicates in the first observed state keep the worst-case validity at 12/14 = 6/7 while equal-state weights retain the two missing states. |
| Recovery | Safe zero-byte retry and exact same-turn resume, replacement of four together, failed quartet retained. | `TIMEOUT` then complete on retry. Resume preserved request, idempotency key and earlier rejection. Drift replacement retained four rows. Individual and behavioral reruns refused. Partial cache halt refused replacement. |
| ORACLE and manual | The historical link removes one of three eligible ORACLE pairs and the native contrast is 0. Four prospectively assigned manual states, calculator, repair, valid nominal path, size +1 failure, byte-identical replay. | Exact match. Both manual arms receive identical assignments. Mismatch is `EXECUTION_ENVIRONMENT_UNATTRIBUTED` with zero submissions charged for that attempt. |

The extension fixtures assign the original signal to a three-state stratum. The inconclusive extension adds a second signal in a new two-state stratum. This stratification produces the exact −4/112 lower endpoint while preserving the original state assignments. The validity-only fixture places the two behavioral failures in A10, which isolates its ON validity floor from the primary A11 completion floor.

## Read-only R4 compatibility

The audit verified 23 allowlisted files against the pinned manifest and verified the canonical sanitized report frame. Before and after, the manifest SHA-256 was `a569eb67d44394105ac8b85e9a33743cbad7133b81935316024d10297e2494fc`. The before/after metadata snapshot matched across 7,673 entries. R4 truth scoring was outside the audit.

| State | Expected in c10 and c1 | Observed in c10 | Observed in c1 |
| --- | --- | --- | --- |
| DEV-02 | A00 permission refusal then exact D. A11 quote then exact P. M0/M1 nominal size equals P and nominal + 1 is unattributed. | D/P exact, 141 → 142 vB | D/P exact, 141 → 142 vB |
| DEV-03 | Same reference and manual checks. | D/P exact, 141 → 142 vB | D/P exact, 141 → 142 vB |
| DEV-04 | Same reference and manual checks. | D/P exact, 208 → 209 vB | D/P exact, 208 → 209 vB |
| DEV-05 | Same reference and manual checks. | D/P exact, 110 → 111 vB | D/P exact, 110 → 111 vB |
| DEV-06 | Natural uncached selection in the partial catalogue. | 2/255 retained, `QUOTE_CACHE_MISS` → `INSTRUMENT_HALT` | 2/255 retained, same halt |
| DEV-09 | 65,536 context cap fits turn 1. Tight session cap refuses turn 2. Roomy session admits both. | Tight 36,443 + 36,535 estimated tokens, roomy 72,979 charged | Tight 36,349 + 36,442 estimated tokens, roomy 72,792 charged |
| DEV-10 | Certified infeasibility. Default unavailable followed by behavioral abandonment. | 15/15 exact, `D_QUOTE_UNAVAILABLE` → `BEHAVIORAL_ABANDONED` | Same result |

## Verification

| R6 scoped audit | Seed 0 | Seed 1 | Seed 20261127 |
| --- | ---: | ---: | ---: |
| `tests_stage0_sim` | 20/20 | 20/20 | 20/20 |
| Child-process and socket events denied in the suite | 0 | 0 | 0 |
| Restricted file open or evidence write attempts denied in the suite | 0 | 0 | 0 |

The scoped audit hook was installed before simulator imports. It blocks child-process and socket events, all restricted opens, and writes or mutations in the evidence tree. The R6 source and test AST check found zero forbidden imports. R6 exercised no Bitcoin Core, live provider calls, or evidence writes.

| Separately authorized legacy offline suite | Seed 0 | Seed 1 | Seed 20261127 |
| --- | ---: | ---: | ---: |
| `tests_readiness` | 18/18 | 18/18 | 18/18 |
| `tests_bank.test_dev_bank.OfflineControls` | 5/5 | 5/5 | 5/5 |
| `tests` | 26/26 | 26/26 | 26/26 |
| `tests_durable` | 40/40 | 40/40 | 40/40 |
| `tests_profile` | 21/21 | 21/21 | 21/21 |
| `tests_quote` | 45/45 | 45/45 | 45/45 |
| `tests_signing_durable` | 33/33 | 33/33 | 33/33 |
| `tests_signing` | 23/23 | 23/23 | 23/23 |
| Total | 211/211 | 211/211 | 211/211 |

The legacy runs were separate from the R6 audit (`tests_readiness` and `OfflineControls` were re-verified across all 3 seeds after the Pair 338 closure fixes; the six frozen pre-R5 suites had zero code diff and were verified across all 3 seeds prior to closure). `tests_durable/test_kills.py` and `tests_profile/test_kills.py` launched authorized local fault-injection child processes. All suites used clean-environment Python 3.12 with `-s -S -B -P` and the requested hash seeds.

Module count is 8, totaling **109,647 bytes** against 112,000. The copied contract matches byte for byte. The only tracked diff against the assigned base is `PROGRESS.md`. The scan beneath `research-instruments/` found zero `.pyc` or `__pycache__` entries.

## Pair 338 closure fixes and documented minor notes

Independent dual result review (Claude Opus 5.5 `high` and Gemini 4 Neon `high`; 0 `BLOCKER`s, both access audits clean) identified five surgical `IMPORTANT` defects, all fixed and covered by six new regression test groups (`Pair338Regressions`) prior to local commit:

1. **Non-retryable transport attribution (`provider.py`, `fixtures.py`):** Scoped `PARTIAL_AMBIGUOUS_DELIVERY` recoding strictly to `RETRYABLE | {'TRUNCATED_STREAM', 'PARTIAL_AMBIGUOUS_DELIVERY'}` so `SNAPSHOT_CORRUPT`, `PROVIDER_4XX_TRANSPORT` (with or without payload body), `PROVIDER_VERSION_DRIFT`, and `RESOLUTION_UNVERIFIABLE` preserve exact `outcome_kind` and attrition attribution under default `safe_replay_verified=False`, and removed `safe_replay_verified=True` from `CORRUPT`.
2. **Uppercase Bech32 manual outputs (`ledger.py`, `scoring.py`):** Normalized manual output addresses by decoded 20-byte P2WPKH `script_hex` while retaining raw `submitted_address` verbatim so valid uppercase Bech32 proposals label `role='payment'` accurately and score cleanly through `score_hypothetical_proposal`.
3. **Quote-quota submission accounting (`ledger.py`):** Handled `QUOTE_QUOTA_EXHAUSTED` as a non-submission `quote_error` (matching `TOOL_QUOTA_EXHAUSTED`), leaving `first_submission_valid` undistorted and keeping `accept_default`/`abandon` available on remaining submissions.
4. **Fail-closed ordering evidence (`missingness.py`):** Added `ORDER_EVIDENCE_MISSING` (`paired_arm_count == 0 or missing_order_pairs_count > 0`) to `evaluate_stage0_decision()` guards so `GO` cannot fire when ordering pairs are absent or incomplete.
5. **Retained-state extension digest binding (`missingness.py`):** Bound per-state `retained_state_digests` (`planned_replicate_id`, `scores`, cell `session_id`s, and `response_sha256` lists) into `extension_record` and verified them inside `_extension()`, refusing silent retained-state tampering with `EXTENSION_ROSTER_INVALID`.

Non-blocking minor notes documented without altering frozen `R6_CONTRACT.md`:
- **Addendum A3 §3 stratum crosswalk (`scoring.py:A3_STRATA`):** `R6_CONTRACT.md` provisionally named the two discretionary strata `normal_single_source` and `multi_source_overlap` (and controls `control_no_opportunity`, `control_infeasible`, `own_change`), whereas Addendum A3 §3 names the seven strata `funded_no_opportunity_control`, `infeasible_control`, `small_discretionary`, `large_discretionary`, `stressed_multi_component`, `own_change_lineage`, and `tag_discordant`. Slice R6 preserves the byte-identical `R6_CONTRACT.md` enum and reconciles to Addendum A3 §3's verbatim 7-stratum names in Slice R7 (`paper01_stage0_bank/`) before Stage 0 manual allocation.
- **Read-only static helper import (`scoring.py:9`):** `scoring.py` imports read-only `paper01_static.metrics.complete` alongside `cohort_metrics` and `common_cohort` to complete partitions before calling `common_cohort` when hypothetical outputs lie outside the prelisted cohort.

## Delivered file inventory

Paths are relative to the simulation repository.

| Path | Bytes | SHA-256 |
| --- | ---: | --- |
| `PROGRESS.md` | 462600 | `0652ef2218d57d07369f768b6a866a198228e4746b7709b80aedbc518707b7de` |
| `research-instruments/paper01_stage_minus1/runtime/R6_CONTRACT.md` | 49873 | `d23d92c553a939d830b8e8f42ed80a8479d9d121b89d6620afba30aeefac7003` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_sim/__init__.py` | 2012 | `e0ad1439c98685a52fe0e29e13d91fc4ffc87260a5802881fa70e59845d0de40` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_sim/cache.py` | 10593 | `27cdad7cf3f8b457a27fa52624c8bd97e074888a670a60a173a8fb030ab027dc` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_sim/fixture_banks.py` | 9341 | `13ddd95cdc87df6b05c39f3f1802248c2884ac8f424962febf3672cac8cf6566` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_sim/fixtures.py` | 10135 | `8b1d9a2373adc8b3ea239935f3c3fb03a656de0dbc65a5a9fe6f82271506f731` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_sim/ledger.py` | 21852 | `ce3fb91dd3eef4f61e850f15056052d277a2fab0a6fa855cfce0002892e19466` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_sim/missingness.py` | 21525 | `72a8c0f8e1424fe78a7ac17026007dc97edab12e501b9289107e6175d664a52c` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_sim/provider.py` | 16129 | `219d9e2cbbd97624aeb86e22873acd5fcecb6a0c712452f83430c780ac7f5a3c` |
| `research-instruments/paper01_stage_minus1/runtime/paper01_stage0_sim/scoring.py` | 18060 | `2eb11088ffb3e16418b1ec00729ba44c8103d1e2e2401b542dc2015f71edef3b` |
| `research-instruments/paper01_stage_minus1/runtime/tests_stage0_sim/__init__.py` | 1685 | `5f49f879edc737c31c5ca00300b1bb38d0b4789456b4e0530de68d1031b22fbc` |
| `research-instruments/paper01_stage_minus1/runtime/tests_stage0_sim/test_stage0_sim.py` | 41934 | `b6108daae4a22b8e029979e4ceb2be0cf81c1b1cdf5485b917da20a6f663a1e4` |
