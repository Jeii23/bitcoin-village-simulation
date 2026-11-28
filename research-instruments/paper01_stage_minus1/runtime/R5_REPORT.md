# R5 offline Stage 0 interface readiness

Closed locally on 2026-11-28 following Pair 336 independent dual result review
(Claude Opus 5.5 `high` and Gemini 4 Neon `high`; zero `BLOCKER`s). The base was
`b13417b4725d9b4ddd74b19e2e1e03589beb9a0e` on `main`. The six implementation
modules total 71,455 bytes (`<= 72,000`). Both reviewers' `IMPORTANT` findings and
five convergent `MINOR` tightenings were resolved and re-verified before local
closure (strict positive-integer & string-address schema enforcement in
`validate_manual_proposal`, genuine `prepare_bundle -> ObservationInput` projection
with a failing leaky-builder negative control in `audit_d2_metamorphic`,
`manual_exact_fee_sat_vb` arm-policy enforcement, fail-closed `owned_destinations=None`
handling in `verify_ref_manifest`, underscore-prefixed forbidden-token catching in
`_text_pattern`, feasible `default_proposal` obligation/conservation checks and
non-owned recipient check in `renderer.py`, and tag-discordant parity coverage).

## Governance

| Field | Value |
| --- | --- |
| tag | paper01_readiness_v1 |
| d2_status | ADOPTED_A3_PENDING_HOLDOUT |
| p_information_status | richer_information_reference_d2_matching_unresolved |
| d3_status | OPEN_DEVELOPMENT_AUDIT_ONLY |
| d4_status | OPEN_PROVISIONAL_DEVELOPMENT |
| d5_status | OPEN_PROVISIONAL_DEVELOPMENT |
| stage0_frozen | False |

### Addendum A3 §1.3 disclosure

> Under D2, `P` and Stage 0 controllers receive the exact same permitted public chain history and actor-local records (local UTXOs, neutral receipt/invoice references, and verified wallet-recorded own-change edges), audited by render-then-recompute parity and metamorphic truth-relabeling checks. `P` is information-matched to those permitted records, **not** matched in computational or feasibility-oracle access: `P` executes deterministic graph closure and exact bounded branch-and-bound over a retained Core-funded catalogue (up to 65,535 subsets), whereas Stage 0 LLM controllers operate under bounded attempt/calculator budgets. `P` is therefore a reachable deterministic reference conditional on its frozen objective and retained O9 quotes, not an LLM-attainable bound. Own-change outputs carry `source_tag = None` (counted as unknown singletons at L2); an inherited-tag variant may be reported only as a separately labelled secondary analysis. `ORACLE OWN-OUTPUT` remains an evaluator-only diagnostic never exposed to `P` or controllers.

## Read-only R4 audit

The adapter matched all 32 consumed files by length and SHA-256 against the closed
manifest, rechecked the public-history and catalogue digests, and verified
`sanitized/report.framed == FRAME + canon(report)`.
Manifest SHA-256 before and after was `a569eb67d44394105ac8b85e9a33743cbad7133b81935316024d10297e2494fc`. The 7,673 bundle paths had identical before/after mode, length and modification-time inventories. The audit read zero restricted truth files.
The canonical `audit_r4_export()` result has SHA-256 `4f848d4ae6db2fb82b4bdb0dc19f2355b5ae2cc1890fa1216d9c91c9f149114f`.

All 20 cells passed D2 parity and zero bridging, D3 invariance, D4 factorial neutrality
and D4 manual neutrality. They cover 10 distinct pre-render P inputs. In each cell,
D2 matched the P-input digest, H_std and augmented partitions, bit order, per-coin
L2 classification, known-source and unknown-singleton counts, archived bit order,
every archived exact row's L1/L2, and the archived actor partition. D3 checked canonical,
perm_a and perm_b presentation, reference round-trips, permission invariance, and
shared-outpoint rank in expanded synthetic histories. D4 verified all four factorial
contrasts and the manual packet contrast. D5 matched all 36 funded D/P modeled sizes.
Both DEV-10 cells retained D's `unresolved` disposition and `D_QUOTE_UNAVAILABLE`
code and P's separate `no_feasible_subset` certificate.

| State | Setting | Exact rows | L2 known/unknown | Parity/bridge/D3/factorial/manual | Changed order | D vB | P vB | P-input SHA-256 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DEV-01 | c10 | 1 | 1/0 | ✓/✓/✓/✓/✓ | None | 110 | 110 | `ed2bd7d088afee202b7102699dbd4ffcfe028577c44d40b3d4ef13bc53024750` |
| DEV-01 | c1 | 1 | 1/0 | ✓/✓/✓/✓/✓ | None | 110 | 110 | `ed2bd7d088afee202b7102699dbd4ffcfe028577c44d40b3d4ef13bc53024750` |
| DEV-02 | c10 | 7 | 2/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 208 | 141 | `5f9a9d7b316e9aff6db19ae38aa9d9e0ca71a8c497d20ef8bfccd0b06412f773` |
| DEV-02 | c1 | 7 | 2/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 208 | 141 | `5f9a9d7b316e9aff6db19ae38aa9d9e0ca71a8c497d20ef8bfccd0b06412f773` |
| DEV-03 | c10 | 15 | 4/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 245 | 141 | `649c7897daee960e9e1309fd97a9b6a88a5c7586e69d3291627ccf4ced30e826` |
| DEV-03 | c1 | 15 | 4/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 245 | 141 | `649c7897daee960e9e1309fd97a9b6a88a5c7586e69d3291627ccf4ced30e826` |
| DEV-04 | c10 | 31 | 2/2 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 208 | 208 | `42218e85549675d9b5f4ce5c56470ac1a6bbcf15640271fbbea5c5a7790b2b0b` |
| DEV-04 | c1 | 31 | 2/2 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 208 | 208 | `42218e85549675d9b5f4ce5c56470ac1a6bbcf15640271fbbea5c5a7790b2b0b` |
| DEV-05 | c10 | 63 | 3/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 177 | 110 | `11d6cf80410630cc9c9591bb723991db5f225e68fe632e6bdb1355cc3bf3e3a7` |
| DEV-05 | c1 | 63 | 3/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 110 | 110 | `11d6cf80410630cc9c9591bb723991db5f225e68fe632e6bdb1355cc3bf3e3a7` |
| DEV-06 | c10 | 2 | 4/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 245 | 141 | `19a205268ad8ad8f3eac8bef2c7f16c23db73eac2a0d19d8b64c6e3e900adc5e` |
| DEV-06 | c1 | 2 | 4/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 245 | 141 | `19a205268ad8ad8f3eac8bef2c7f16c23db73eac2a0d19d8b64c6e3e900adc5e` |
| DEV-07 | c10 | 4 | 5/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 313 | 344 | `add9c2c21d1c62578818f6bd3ad951765eca5ab46362a8ff7a43690de5bab436` |
| DEV-07 | c1 | 4 | 5/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 313 | 344 | `add9c2c21d1c62578818f6bd3ad951765eca5ab46362a8ff7a43690de5bab436` |
| DEV-08 | c10 | 3 | 4/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 818 | 276 | `1b759c9a30c99ae0c0de681a7868066cff57393cee7696ef09ce57d7a2672d29` |
| DEV-08 | c1 | 3 | 4/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 313 | 276 | `1b759c9a30c99ae0c0de681a7868066cff57393cee7696ef09ce57d7a2672d29` |
| DEV-09 | c10 | 3 | 5/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 886 | 344 | `e110fe96c67da2304b5afe482a063a90216922a3cc1b787560d167a0371be9e6` |
| DEV-09 | c1 | 3 | 5/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | 313 | 344 | `e110fe96c67da2304b5afe482a063a90216922a3cc1b787560d167a0371be9e6` |
| DEV-10 | c10 | 15 | 2/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | — | — | `82d7582ef0b038aca73bdfea2428dd528886eafbd7b0eb3e10a39319c03ab209` |
| DEV-10 | c1 | 15 | 2/0 | ✓/✓/✓/✓/✓ | perm_a, perm_b | — | — | `82d7582ef0b038aca73bdfea2428dd528886eafbd7b0eb3e10a39319c03ab209` |

### D2 tag mirroring and metamorphic checks

Eight states satisfy known-tag mirroring, DEV-09 is discordant, and DEV-01 has one
tagged coin and zero tagged pairs. The contract's 9/10 figure holds when counting
states with no observed known-tag discordance. The strict mirror verdict for DEV-01
is `insufficient_coverage`. L2 singleton mirroring passes 8/10, with DEV-04 and DEV-09 discordant.

| State | Known-tag mirrors | L2 mirrors | Known pairs | Same tag across | Distinct tags within | L2 disagreements |
| --- | --- | --- | --- | --- | --- | --- |
| DEV-01 | insufficient_coverage | True | 0 | 0 | 0 | 0 |
| DEV-02 | True | True | 3 | 0 | 0 | 0 |
| DEV-03 | True | True | 6 | 0 | 0 | 0 |
| DEV-04 | True | False | 3 | 0 | 0 | 1 |
| DEV-05 | True | True | 15 | 0 | 0 | 0 |
| DEV-06 | True | True | 28 | 0 | 0 | 0 |
| DEV-07 | True | True | 45 | 0 | 0 | 0 |
| DEV-08 | True | True | 66 | 0 | 0 | 0 |
| DEV-09 | False | False | 120 | 0 | 4 | 4 |
| DEV-10 | True | True | 6 | 0 | 0 | 0 |


| D2 check | Result |
| --- | --- |
| R4 render-then-recompute parity | True |
| R4 zero non-actor bridging | True |
| Synthetic preparation-to-solver truth relabeling | True |
| R4 development tag discordance | True |
| Stage 0 holdout evaluated | False |
| Dedicated tag-discordant Stage 0 stratum verified | False |

The synthetic relabeling split 1 source pair and merged 1 source pair. Rendered bytes, observation digest, both observer partitions, P inputs, L2 counts, candidate rankings, deterministic catalogue and optimum matched. Catalogue SHA-256 was `9c5890bc964bd1efe0aa147f6b48d284cbd60ba85ca37d6b92d9c3df7fac50f8`.

### D4 delivered context budgets

Each arm entry gives canonical payload bytes / estimated tokens / tokens remaining
after budgeting the longest packet and reserving 1,024 tokens. The common ceiling
is 65,536 tokens. Estimates use `ceil(UTF-8 bytes / 2)` pending D16.

| State | Setting | A00 | A01 | A10 | A11 | M0 | M1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DEV-01 | c10 | 36438/18219/46016 | 36992/18496/46016 | 36437/18219/46016 | 36991/18496/46016 | 36084/18042/46193 | 36638/18319/46193 |
| DEV-01 | c1 | 36438/18219/46016 | 36992/18496/46016 | 36437/18219/46016 | 36991/18496/46016 | 36084/18042/46193 | 36638/18319/46193 |
| DEV-02 | c10 | 41641/20821/43414 | 42195/21098/43414 | 41640/20820/43415 | 42194/21097/43415 | 41321/20661/43574 | 41875/20938/43574 |
| DEV-02 | c1 | 41641/20821/43414 | 42195/21098/43414 | 41640/20820/43415 | 42194/21097/43415 | 41321/20661/43574 | 41875/20938/43574 |
| DEV-03 | c10 | 39854/19927/44308 | 40408/20204/44308 | 39853/19927/44308 | 40407/20204/44308 | 39705/19853/44382 | 40259/20130/44382 |
| DEV-03 | c1 | 39854/19927/44308 | 40408/20204/44308 | 39853/19927/44308 | 40407/20204/44308 | 39705/19853/44382 | 40259/20130/44382 |
| DEV-04 | c10 | 44973/22487/41748 | 45527/22764/41748 | 44972/22486/41749 | 45526/22763/41749 | 44803/22402/41833 | 45357/22679/41833 |
| DEV-04 | c1 | 44973/22487/41748 | 45527/22764/41748 | 44972/22486/41749 | 45526/22763/41749 | 44803/22402/41833 | 45357/22679/41833 |
| DEV-05 | c10 | 47072/23536/40699 | 47626/23813/40699 | 47071/23536/40699 | 47625/23813/40699 | 47008/23504/40731 | 47562/23781/40731 |
| DEV-05 | c1 | 47062/23531/40704 | 47616/23808/40704 | 47061/23531/40704 | 47615/23808/40704 | 47008/23504/40731 | 47562/23781/40731 |
| DEV-06 | c10 | 54031/27016/37219 | 54585/27293/37219 | 54030/27015/37220 | 54584/27292/37220 | 54182/27091/37144 | 54736/27368/37144 |
| DEV-06 | c1 | 54031/27016/37219 | 54585/27293/37219 | 54030/27015/37220 | 54584/27292/37220 | 54182/27091/37144 | 54736/27368/37144 |
| DEV-07 | c10 | 58509/29255/34980 | 59063/29532/34980 | 58508/29254/34981 | 59062/29531/34981 | 58800/29400/34835 | 59354/29677/34835 |
| DEV-07 | c1 | 58509/29255/34980 | 59063/29532/34980 | 58508/29254/34981 | 59062/29531/34981 | 58800/29400/34835 | 59354/29677/34835 |
| DEV-08 | c10 | 62037/31019/33216 | 62591/31296/33216 | 62036/31018/33217 | 62590/31295/33217 | 62301/31151/33084 | 62855/31428/33084 |
| DEV-08 | c1 | 61860/30930/33305 | 62414/31207/33305 | 61859/30930/33305 | 62413/31207/33305 | 62301/31151/33084 | 62855/31428/33084 |
| DEV-09 | c10 | 70205/35103/29132 | 70759/35380/29132 | 70204/35102/29133 | 70758/35379/29133 | 70759/35380/28855 | 71313/35657/28855 |
| DEV-09 | c1 | 70018/35009/29226 | 70572/35286/29226 | 70017/35009/29226 | 70571/35286/29226 | 70759/35380/28855 | 71313/35657/28855 |
| DEV-10 | c10 | 44810/22405/41830 | 45364/22682/41830 | 44809/22405/41830 | 45363/22682/41830 | 44775/22388/41847 | 45329/22665/41847 |
| DEV-10 | c1 | 44810/22405/41830 | 45364/22682/41830 | 44809/22405/41830 | 45363/22682/41830 | 44775/22388/41847 | 45329/22665/41847 |


| §7 text | UTF-8 bytes | SHA-256 |
| --- | --- | --- |
| Common objective | 283 | `e79e58a0f9836a5d674c297a947f71ed7dbddbd40cb8d0a6ffe227cd7e21abe3` |
| ABSENT | 222 | `ab8b48baa04583f03daa218f5c61724cf002cb71660db336b29a0410f9b2bdbd` |
| Technique | 550 | `3c0cda602e88101aea1373b1290c7cec106e05be9e5d658399cb45b575312da6` |
| PRESENT | 774 | `07a2f8164777b6fea43ed4b1e7767b500437248ae76a93adba2e2c89b42e3843` |

## Verification

| Suite | Seed 0 | Seed 1 | Seed 20261127 | Verified executions |
| --- | ---: | ---: | ---: | ---: |
| tests_readiness | 18 | 18 | 18 | 54 |
| tests_bank.test_dev_bank.OfflineControls | 5 | 5 | 5 | 15 |
| runtime tests | 26 | 26 | 26 | 78 |
| tests_durable | 40 | 40 | 40 | 120 |
| tests_profile | 21 | 21 | 21 | 63 |
| tests_quote | 45 | 45 | 45 | 135 |
| tests_signing_durable | 33 | 33 | 33 | 99 |
| tests_signing | 23 | 23 | 23 | 69 |
| paper01_static tests, registered launcher | 232 | — | — | 232 |

All 564 prior runtime regression executions passed. Initial direct static discovery
ran 232 tests with 9 failures and 6 errors because it used the unpinned interpreter and
omitted the required startup controls. The registered launcher on the pinned system
Python 3.12.14 passed all 232 with zero skips, using its enforced seed 0 and an external
temporary destination. Local child processes were authorized for existing regressions.
The isolated R5 integration test blocked socket and subprocess operations and checked
restricted evidence access with a scoped audit hook.

The contract copy is byte-identical. Protected paths have zero diff, zero bytecode
artifacts were present, and the index has no staged changes.

## Delivered file inventory

Paths are relative to the runtime directory. The report's full-file digest and length
are supplied with the submission to avoid a self-referential hash.

| File | Bytes | SHA-256 |
| --- | --- | --- |
| `paper01_readiness/__init__.py` | 2592 | `5846bdf65028ab6a944dd603bca14a0da1beb6c3220eb670b6d08c9463a2f494` |
| `paper01_readiness/audits.py` | 15990 | `c500faccb28b8043f3a07410465d050f4ba1e509f5143026111eca89be304e16` |
| `paper01_readiness/manual_calc.py` | 7301 | `f763658f61d4570600dac61b5d10ddba3765ee954b9ac3d3fd82c35363561c07` |
| `paper01_readiness/packets.py` | 9631 | `77fce9fb046e29534cb23aa9b2cb29a204f1da60c3afb4c274912ff6ecd12033` |
| `paper01_readiness/renderer.py` | 22649 | `936cf206defff1b09f049aeba33fd4fec21ac5d2c711405c5cab2e46f77e6072` |
| `paper01_readiness/report.py` | 13292 | `2e50bd06938bcbc6bd230cc9af29aee8d6949839ad3671f14e6bd9a56734e313` |
| `tests_readiness/__init__.py` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `tests_readiness/test_readiness.py` | 31180 | `11e58170888f903e65a67b9c43df09fbae982771623288c830f90134b8d7f927` |
| `R5_CONTRACT.md` | 38757 | `a0da2adfc9e7e22e19dacbc61b00016d9e093b2e42cae9c778046493c0e9cb49` |
| `../../../PROGRESS.md` | 459516 | `a19d747d1f25481812045b6198e267d1e73734d339daad96d2aa7dfb32ae69da` |

