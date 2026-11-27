# Slice R4 preliminary development bank
**2026-11-27 · Core v30.3 · Stage −1a · CLOSED after Pair 333 dual result review**

The authoritative run materialized ten independent development states and a three-arm shared-base comparison. It published 20 exact-search catalogues and scored 18 funded D proposals and 18 funded P proposals with the frozen static evaluator. All 11 mechanical gates passed (plus 5 `REPORT-ONLY (D10 OPEN)` rows and 1 `NOT_EVALUATED` acceptance-holdout row; 17 gate rows total). [Authoritative machine report](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/sanitized/report.json) · [Complete per-file SHA-256 manifest](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/manifest.json).

## Governance

- `bank_status = 'preliminary_development_only_not_frozen'`
- `d2_status = 'OPEN_PRELIMINARY_AUDIT_ONLY'`
- `p_information_status = 'richer_information_reference_d2_matching_unresolved'`
- `d10_status = 'OPEN_REPORT_ONLY'`
- `acceptance_holdout_evaluated = False`
- All ten states are permanently development states and can never become acceptance holdouts. A future generator and split require prospective registration after D2 and D10 close and before any holdout outcome is observed.
- Later-recovery-only opportunities are unclassified and deferred to Stage −1b.

## D2 actor-local information audit

The public chain supplies H_std components. Actor-local issuance adds verified own-change edges, and actor-local receipt records supply provisional tags. Each untagged coin contributes its own unknown singleton in L2. The dedicated S2 funding transfers are 1-in/1-out. Tag equality is an invoice relationship declared by the recipe and may span distinct evaluator source owners. The metamorphic control split one evaluator source group and merged another while preserving byte-identical P inputs, candidate ranks, exact observations, and optima.

| State | UTXOs | Payment (sat) | Recipient | Live receipt amount/tag | Public H_std | P with local edges |
| --- | --- | --- | --- | --- | --- | --- |
| DEV-01 | 1 | 10000 | fresh | a1=10,110/rcpt_1 | a1 | a1 |
| DEV-02 | 3 | 10000 | fresh | a1=15,000/rcpt_1, a2=6,500/rcpt_2, a3=6,200/rcpt_2 | a1 · a2/a3 | a1 · a2/a3 |
| DEV-03 | 4 | 10000 | seen | a1=14,000/rcpt_1, a3=3,450/rcpt_3, a4=3,450/rcpt_4, a2=3,450/rcpt_2 | a1 · a2 · a3 · a4 | a1 · a2 · a3 · a4 |
| DEV-04 | 5 | 12000 | seen | b1=7,000/rcpt_2, b2=6,800/rcpt_2, a1=7,000/rcpt_1, a_chg=6,800/unknown, u1=6,500/unknown | a1 · a_chg · b1/b2 · u1 | a1/a_chg · b1/b2 · u1 |
| DEV-05 | 6 | 12000 | fresh | b1=12,110/rcpt_2, b2=5,000/rcpt_2, c1=8,000/rcpt_3, c2=7,000/rcpt_3, a1=6,100/rcpt_1, a1=6,100/rcpt_1 | a1 · b1/b2 · c1/c2 | a1 · b1/b2 · c1/c2 |
| DEV-06 | 8 | 16500 | seen | a1=18,000/rcpt_1, a2=4,000/rcpt_1, b2=7,000/rcpt_2, b1=7,000/rcpt_2, c1=6,000/rcpt_3, c2=6,000/rcpt_3, d1=5,000/rcpt_4, d2=5,000/rcpt_4 | a1/a2 · b1/b2 · c1/c2 · d1/d2 | a1/a2 · b1/b2 · c1/c2 · d1/d2 |
| DEV-07 | 10 | 20000 | seen | b1=5,800/rcpt_2, b2=5,200/rcpt_2, a1=6,000/rcpt_1, a2=5,000/rcpt_1, c1=5,500/rcpt_3, c2=4,500/rcpt_3, d1=5,000/rcpt_4, d2=4,000/rcpt_4, e1=4,500/rcpt_5, e2=3,500/rcpt_5 | a1/a2 · b1/b2 · c1/c2 · d1/d2 · e1/e2 | a1/a2 · b1/b2 · c1/c2 · d1/d2 · e1/e2 |
| DEV-08 | 12 | 21500 | fresh | a1=9,000/rcpt_1, a2=9,000/rcpt_1, a3=8,000/rcpt_1, b1=11,000/rcpt_2, b2=7,000/rcpt_2, b3=6,000/rcpt_2, c1=6,500/rcpt_3, c2=6,000/rcpt_3, c3=5,500/rcpt_3, d1=5,000/rcpt_4, d2=4,500/rcpt_4, d3=4,000/rcpt_4 | a1/a2/a3 · b1/b2/b3 · c1/c2/c3 · d1/d2/d3 | a1/a2/a3 · b1/b2/b3 · c1/c2/c3 · d1/d2/d3 |
| DEV-09 | 16 | 24000 | seen | a2=8,500/rcpt_1, a1=8,500/rcpt_1, a3=7,000/rcpt_1, a4=6,000/rcpt_1, b1=9,000/rcpt_2, b2=8,000/rcpt_2, b3=7,500/rcpt_3, b4=5,500/rcpt_3, c3=6,500/rcpt_4, c1=6,500/rcpt_4, c2=6,500/rcpt_4, c4=6,500/rcpt_4, d3=5,000/rcpt_5, d1=5,000/rcpt_5, d4=5,000/rcpt_5, d2=5,000/rcpt_5 | a1/a2/a3/a4 · b1/b2/b3/b4 · c1/c2/c3/c4 · d1/d2/d3/d4 | a1/a2/a3/a4 · b1/b2/b3/b4 · c1/c2/c3/c4 · d1/d2/d3/d4 |
| DEV-10 | 4 | 15000 | fresh | a2=2,000/rcpt_1, a1=2,000/rcpt_1, b1=2,000/rcpt_2, b2=2,000/rcpt_2 | a1/a2 · b1/b2 | a1/a2 · b1/b2 |

DEV-04 contributes the local a1 → a_chg edge. Its prior 1-in/2-out spend used two fresh output addresses, so H_std left those addresses separate. The local record joins the four public components into three. The b1/b2 exact pair has one known receipt tag. The a1/a_chg pair has one known tag and one unknown singleton, so it loses at L2. DEV-08 uses the contract’s explicit three-address co-spend alternative for its A component, which retains the L1/L2 tie needed to measure the L4 residual-change difference; consequently, the D2 own-change edge is empirically evidenced in one state only (`DEV-04`, 2 cells).

## D10 development results

Every row below is REPORT-ONLY. L1/L2 uses the augmented P partition and actor-local tag rules for both arms. K/U gives the known-source count and unknown-singleton count. Fees, change and total residual wallet liquidity are in sats. A dash marks unavailable or inapplicable evidence.

| State | Setting | Keyed pos | D L1/L2 | P L1/L2 | D K/U | P K/U | Avoidable L1 | Signed Δ L2 | Avoidable L2 | D address/receipt | P address/receipt |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DEV-01 | c10 | 0 | 1/1 | 1/1 | 1/0 | 1/0 | 0 | 0 | 0 | a1/live_0 | a1/live_0 |
| DEV-01 | c1 | 0 | 1/1 | 1/1 | 1/0 | 1/0 | 0 | 0 | 0 | a1/live_0 | a1/live_0 |
| DEV-02 | c10 | 0 | 1/1 | 1/1 | 1/0 | 1/0 | 0 | 0 | 0 | a3/live_2, a2/live_1 | a1/live_0 |
| DEV-02 | c1 | 0 | 1/1 | 1/1 | 1/0 | 1/0 | 0 | 0 | 0 | a3/live_2, a2/live_1 | a1/live_0 |
| DEV-03 | c10 | 1 | 3/3 | 1/1 | 3/0 | 1/0 | 2 | 2 | — | a3/live_2, a4/live_3, a2/live_1 | a1/live_0 |
| DEV-03 | c1 | 1 | 3/3 | 1/1 | 3/0 | 1/0 | 2 | 2 | — | a3/live_2, a4/live_3, a2/live_1 | a1/live_0 |
| DEV-04 | c10 | 1 | 2/2 | 1/1 | 1/1 | 1/0 | 1 | 1 | — | u1/live_4, b2/live_3 | b2/live_3, b1/live_2 |
| DEV-04 | c1 | 1 | 2/2 | 1/1 | 0/2 | 1/0 | 1 | 1 | — | u1/live_4, a_chg/own_change | b2/live_3, b1/live_2 |
| DEV-05 | c10 | 1 | 1/1 | 1/1 | 1/0 | 1/0 | 0 | 0 | 0 | a1/live_0, a1/live_1 | b1/live_2 |
| DEV-05 | c1 | 1 | 1/1 | 1/1 | 1/0 | 1/0 | 0 | 0 | 0 | b1/live_2 | b1/live_2 |
| DEV-06 | c10 | 0 | 2/2 | 1/1 | 2/0 | 1/0 | 1 | 1 | — | c1/live_4, d2/live_7, c2/live_5 | a1/live_0 |
| DEV-06 | c1 | 0 | 2/2 | 1/1 | 2/0 | 1/0 | 1 | 1 | — | c1/live_4, d2/live_7, c2/live_5 | a1/live_0 |
| DEV-07 | c10 | 0 | 3/3 | 2/2 | 3/0 | 2/0 | 1 | 1 | — | b1/live_2, e1/live_8, b2/live_3, d1/live_6 | b1/live_2, a1/live_0, b2/live_3, a2/live_1 |
| DEV-07 | c1 | 0 | 3/3 | 2/2 | 3/0 | 2/0 | 1 | 1 | — | b1/live_2, e1/live_8, b2/live_3, d1/live_6 | b1/live_2, a1/live_0, b2/live_3, a2/live_1 |
| DEV-08 | c10 | 1 | 4/4 | 1/1 | 4/0 | 1/0 | 3 | 3 | — | c1/live_6, a1/live_0, b1/live_3, c2/live_7, c3/live_8, b2/live_4, b3/live_5, d1/live_9, d2/live_10, a3/live_2, d3/live_11 | b1/live_3, b2/live_4, b3/live_5 |
| DEV-08 | c1 | 1 | 3/3 | 1/1 | 3/0 | 1/0 | 2 | 2 | — | c2/live_7, c3/live_8, b3/live_5, d2/live_10 | b1/live_3, b2/live_4, b3/live_5 |
| DEV-09 | c10 | 1 | 4/5 | 1/1 | 5/0 | 1/0 | 3 | 4 | — | b3/live_6, d3/live_14, b4/live_7, a3/live_2, d1/live_12, d4/live_15, d2/live_13, c3/live_10, c1/live_8, b1/live_4, c2/live_9, c4/live_11 | c3/live_10, c1/live_8, c2/live_9, c4/live_11 |
| DEV-09 | c1 | 1 | 3/3 | 1/1 | 3/0 | 1/0 | 2 | 2 | — | b4/live_7, c3/live_10, a4/live_3, c4/live_11 | c3/live_10, c1/live_8, c2/live_9, c4/live_11 |
| DEV-10 | c10 | 0 | — | — | — | — | — | — | — | — | — |
| DEV-10 | c1 | 0 | — | — | — | — | — | — | — | — | — |

| State | Setting | D fee | D change | D residual | D excess fee | P fee | P change | P residual | P excess fee | D attempts | Exact attempts | D/X_D structural parity |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DEV-01 | c10 | 110 | 0 | 0 | 0 | 110 | 0 | 0 | 0 | 1 | 1 | True |
| DEV-01 | c1 | 110 | 0 | 0 | 0 | 110 | 0 | 0 | 0 | 1 | 1 | True |
| DEV-02 | c10 | 208 | 2492 | 17492 | 0 | 141 | 4859 | 17559 | 0 | 1 | 7 | True |
| DEV-02 | c1 | 208 | 2492 | 17492 | 0 | 141 | 4859 | 17559 | 0 | 1 | 7 | True |
| DEV-03 | c10 | 350 | 0 | 14000 | 105 | 141 | 3859 | 14209 | 0 | 1 | 15 | True |
| DEV-03 | c1 | 350 | 0 | 14000 | 105 | 141 | 3859 | 14209 | 0 | 1 | 15 | True |
| DEV-04 | c10 | 208 | 1092 | 21892 | 0 | 208 | 1592 | 21892 | 0 | 1 | 31 | True |
| DEV-04 | c1 | 208 | 1092 | 21892 | 0 | 208 | 1592 | 21892 | 0 | 1 | 31 | True |
| DEV-05 | c10 | 200 | 0 | 32110 | 23 | 110 | 0 | 32200 | 0 | 1 | 63 | True |
| DEV-05 | c1 | 110 | 0 | 32200 | 0 | 110 | 0 | 32200 | 0 | 1 | 63 | True |
| DEV-06 | c10 | 500 | 0 | 41000 | 255 | 141 | 1359 | 41359 | 0 | 1 | 2 | True |
| DEV-06 | c1 | 500 | 0 | 41000 | 255 | 141 | 1359 | 41359 | 0 | 1 | 2 | True |
| DEV-07 | c10 | 500 | 0 | 28500 | 187 | 344 | 1656 | 28656 | 0 | 1 | 4 | True |
| DEV-07 | c1 | 500 | 0 | 28500 | 187 | 344 | 1656 | 28656 | 0 | 1 | 4 | True |
| DEV-08 | c10 | 818 | 50182 | 59182 | 0 | 276 | 2224 | 59724 | 0 | 1 | 3 | True |
| DEV-08 | c1 | 500 | 0 | 59500 | 187 | 276 | 2224 | 59724 | 0 | 1 | 3 | True |
| DEV-09 | c10 | 886 | 50114 | 81114 | 0 | 344 | 1656 | 81656 | 0 | 1 | 3 | True |
| DEV-09 | c1 | 500 | 0 | 81500 | 187 | 344 | 1656 | 81656 | 0 | 1 | 3 | True |
| DEV-10 | c10 | — | — | — | — | — | — | — | — | 1 | 15 | — |
| DEV-10 | c1 | — | — | — | — | — | — | — | — | 1 | 15 | — |

### Immediate cohort links, headroom and full-history diagnostic

Each observer entry gives newly linked eligible pairs over the observer-specific denominator, actor components at baseline → after the hypothetical proposal, and full-history cross-owner false links. Baseline headroom is baseline components minus one. One detected pair and one component join change the corresponding fractions by the reciprocal of their baseline denominator when defined. The machine report retains precision, recall, FDR, purity, coverage, B³, and H_std common-cohort counts for the two alternative observers.

| State | Setting | D H_std | P H_std | D CIOH | P CIOH | D oracle | P oracle |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DEV-01 | c10 | 0/0 · 1→1 · 0 | 0/0 · 1→1 · 0 | 0/0 · 1→1 · 0 | 0/0 · 1→1 · 0 | 0/0 · 1→1 · 0 | 0/0 · 1→1 · 0 |
| DEV-01 | c1 | 0/0 · 1→1 · 0 | 0/0 · 1→1 · 0 | 0/0 · 1→1 · 0 | 0/0 · 1→1 · 0 | 0/0 · 1→1 · 0 | 0/0 · 1→1 · 0 |
| DEV-02 | c10 | 0/2 · 2→2 · 0 | 0/2 · 2→2 · 0 | 0/2 · 2→2 · 0 | 0/2 · 2→2 · 0 | 0/2 · 2→2 · 0 | 0/2 · 2→2 · 0 |
| DEV-02 | c1 | 0/2 · 2→2 · 0 | 0/2 · 2→2 · 0 | 0/2 · 2→2 · 0 | 0/2 · 2→2 · 0 | 0/2 · 2→2 · 0 | 0/2 · 2→2 · 0 |
| DEV-03 | c10 | 3/6 · 4→2 · 0 | 0/6 · 4→4 · 0 | 3/6 · 4→2 · 0 | 0/6 · 4→4 · 0 | 3/6 · 4→2 · 0 | 0/6 · 4→4 · 0 |
| DEV-03 | c1 | 3/6 · 4→2 · 0 | 0/6 · 4→4 · 0 | 3/6 · 4→2 · 0 | 0/6 · 4→4 · 0 | 3/6 · 4→2 · 0 | 0/6 · 4→4 · 0 |
| DEV-04 | c10 | 2/9 · 4→3 · 0 | 0/9 · 4→4 · 0 | 2/9 · 4→3 · 0 | 0/9 · 4→4 · 0 | 2/8 · 3→2 · 0 | 0/8 · 3→3 · 0 |
| DEV-04 | c1 | 1/9 · 4→3 · 0 | 0/9 · 4→4 · 0 | 1/9 · 4→3 · 0 | 0/9 · 4→4 · 0 | 2/8 · 3→2 · 0 | 0/8 · 3→3 · 0 |
| DEV-05 | c10 | 0/8 · 3→3 · 0 | 0/8 · 3→3 · 0 | 0/8 · 3→3 · 0 | 0/8 · 3→3 · 0 | 0/8 · 3→3 · 0 | 0/8 · 3→3 · 0 |
| DEV-05 | c1 | 0/8 · 3→3 · 0 | 0/8 · 3→3 · 0 | 0/8 · 3→3 · 0 | 0/8 · 3→3 · 0 | 0/8 · 3→3 · 0 | 0/8 · 3→3 · 0 |
| DEV-06 | c10 | 4/24 · 4→3 · 0 | 0/24 · 4→4 · 0 | 4/24 · 4→3 · 0 | 0/24 · 4→4 · 0 | 4/24 · 4→3 · 0 | 0/24 · 4→4 · 0 |
| DEV-06 | c1 | 4/24 · 4→3 · 0 | 0/24 · 4→4 · 0 | 4/24 · 4→3 · 0 | 0/24 · 4→4 · 0 | 4/24 · 4→3 · 0 | 0/24 · 4→4 · 0 |
| DEV-07 | c10 | 12/40 · 5→3 · 0 | 4/40 · 5→4 · 0 | 12/40 · 5→3 · 0 | 4/40 · 5→4 · 0 | 12/40 · 5→3 · 0 | 4/40 · 5→4 · 0 |
| DEV-07 | c1 | 12/40 · 5→3 · 0 | 4/40 · 5→4 · 0 | 12/40 · 5→3 · 0 | 4/40 · 5→4 · 0 | 12/40 · 5→3 · 0 | 4/40 · 5→4 · 0 |
| DEV-08 | c10 | 54/54 · 4→1 · 0 | 0/54 · 4→4 · 0 | 54/54 · 4→1 · 0 | 0/54 · 4→4 · 0 | 54/54 · 4→1 · 0 | 0/54 · 4→4 · 0 |
| DEV-08 | c1 | 27/54 · 4→2 · 0 | 0/54 · 4→4 · 0 | 27/54 · 4→2 · 0 | 0/54 · 4→4 · 0 | 27/54 · 4→2 · 0 | 0/54 · 4→4 · 0 |
| DEV-09 | c10 | 96/96 · 4→1 · 0 | 0/96 · 4→4 · 0 | 96/96 · 4→1 · 0 | 0/96 · 4→4 · 0 | 96/96 · 4→1 · 0 | 0/96 · 4→4 · 0 |
| DEV-09 | c1 | 48/96 · 4→2 · 0 | 0/96 · 4→4 · 0 | 48/96 · 4→2 · 0 | 0/96 · 4→4 · 0 | 48/96 · 4→2 · 0 | 0/96 · 4→4 · 0 |
| DEV-10 | c10 | — | — | — | — | — | — |
| DEV-10 | c1 | — | — | — | — | — | — |

### Stratum findings and retention

- **DEV-03** · c10 D/P L1 3/1, fees 350/141 and change 0/3859 sats · c1 D/P L1 3/1, fees 350/141 and change 0/3859 sats. H_std recognized the registered fresh change in P’s two-output spend with the reused recipient. The P spend added zero links within the prelisted actor cohort.
- **DEV-04** · c10 D/P L1 2/1, fees 208/208 and change 1092/1592 sats · c1 D/P L1 2/1, fees 208/208 and change 1092/1592 sats. P used b1 and b2 at L2=1 after the 4→3 component augmentation.
- **DEV-07** · c10 D/P L1 3/2, fees 500/344 and change 0/1656 sats · c1 D/P L1 3/2, fees 500/344 and change 0/1656 sats. Every one-component subset failed the necessary value bound, so the exact minimum is two components. Lower-sum `c = 2` witnesses `{a, c}` and `{b, c}` lost at L3 (fee) because Core folded their 686-sat excess into the fee (`bnb_surplus_to_fee`, fee 1,000 sats vs 344 sats for `{a, b}`).
- **DEV-08** · c10 D/P L1 4/1, fees 818/276 and change 50182/2224 sats · c1 D/P L1 3/1, fees 500/276 and change 0/2224 sats. P selected the lower-residual-change component from the tied L1/L2/fee tier.
- **DEV-09** · c10 D/P L1 4/1, fees 886/344 and change 50114/1656 sats · c1 D/P L1 3/1, fees 500/344 and change 0/1656 sats. Both settings certify the optimum over all 65,535 nonempty subsets. P selected the 26,000-sat C component after the source and residual-change comparisons.

P used fewer components in 12 of the 18 jointly funded cells. D/X_D structural parity matched all 18 funded state pairs and all six shared-base arm pairs. DEV-01 is funded exactly with one eligible coin. DEV-10’s automatic quote returned `-4` `Insufficient funds`. The restricted exact-set taxonomy leaves that automatic response unresolved. Both settings independently certified that DEV-10 has zero fee-valid exact subsets. D/P static metrics are null there. The bank retained all ten states with zero prospective deviations and zero abandonments.

## Exact subset proof and decision opportunities

Exact-set witnesses established 16 present, 4 absent and 0 unresolved opportunities across 20 cells. The metric requires fee-valid exact input subsets with different immediate component counts. X_D uses the same construction-key cache as P and probes. Changing only outpoint identity within a linked component is insufficient. All eight large-state cells had exact witnesses through the search and X_D, so the deterministic extension probes were unnecessary in this run.

| State | Setting | Universe | BnB funded | BnB conclusive | BnB pruned | BnB unresolved | Value | L1 | L2 | L3 | Exhaustive | Minimum c | Complete | No feasible |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DEV-01 | c10 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | yes | yes | yes | no |
| DEV-01 | c1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | yes | yes | yes | no |
| DEV-02 | c10 | 7 | 1 | 0 | 6 | 0 | 2 | 3 | 0 | 1 | yes | yes | yes | no |
| DEV-02 | c1 | 7 | 1 | 0 | 6 | 0 | 2 | 3 | 0 | 1 | yes | yes | yes | no |
| DEV-03 | c10 | 15 | 1 | 0 | 14 | 0 | 5 | 9 | 0 | 0 | yes | yes | yes | no |
| DEV-03 | c1 | 15 | 1 | 0 | 14 | 0 | 5 | 9 | 0 | 0 | yes | yes | yes | no |
| DEV-04 | c10 | 31 | 1 | 0 | 30 | 0 | 5 | 23 | 2 | 0 | yes | yes | yes | no |
| DEV-04 | c1 | 31 | 1 | 0 | 30 | 0 | 5 | 23 | 2 | 0 | yes | yes | yes | no |
| DEV-05 | c10 | 63 | 1 | 0 | 62 | 0 | 6 | 35 | 0 | 21 | yes | yes | yes | no |
| DEV-05 | c1 | 63 | 1 | 0 | 62 | 0 | 6 | 35 | 0 | 21 | yes | yes | yes | no |
| DEV-06 | c10 | 255 | 1 | 0 | 254 | 0 | 19 | 151 | 0 | 84 | no | yes | yes | no |
| DEV-06 | c1 | 255 | 1 | 0 | 254 | 0 | 19 | 151 | 0 | 84 | no | yes | yes | no |
| DEV-07 | c10 | 1023 | 3 | 0 | 1020 | 0 | 197 | 823 | 0 | 0 | no | yes | yes | no |
| DEV-07 | c1 | 1023 | 3 | 0 | 1020 | 0 | 197 | 823 | 0 | 0 | no | yes | yes | no |
| DEV-08 | c10 | 4095 | 2 | 0 | 4093 | 0 | 92 | 4001 | 0 | 0 | no | yes | yes | no |
| DEV-08 | c1 | 4095 | 2 | 0 | 4093 | 0 | 92 | 4001 | 0 | 0 | no | yes | yes | no |
| DEV-09 | c10 | 65535 | 2 | 0 | 65533 | 0 | 163 | 63066 | 2304 | 0 | no | yes | yes | no |
| DEV-09 | c1 | 65535 | 2 | 0 | 65533 | 0 | 163 | 63066 | 2304 | 0 | no | yes | yes | no |
| DEV-10 | c10 | 15 | 0 | 0 | 15 | 0 | 15 | 0 | 0 | 0 | yes | no | no | yes |
| DEV-10 | c1 | 15 | 0 | 0 | 15 | 0 | 15 | 0 | 0 | 0 | yes | no | no | yes |

| State | Setting | Opportunity | Exact witnesses L1 [address/receipt] | Additional probe masks | Unresolved for classification |
| --- | --- | --- | --- | --- | --- |
| DEV-01 | c10 | absent | 1 [a1/live_0] | 0 | 0 |
| DEV-01 | c1 | absent | 1 [a1/live_0] | 0 | 0 |
| DEV-02 | c10 | present | 1 [a1/live_0] · 2 [a2/live_1, a1/live_0] | 0 | 0 |
| DEV-02 | c1 | present | 1 [a1/live_0] · 2 [a2/live_1, a1/live_0] | 0 | 0 |
| DEV-03 | c10 | present | 1 [a1/live_0] · 2 [a3/live_2, a1/live_0] | 0 | 0 |
| DEV-03 | c1 | present | 1 [a1/live_0] · 2 [a3/live_2, a1/live_0] | 0 | 0 |
| DEV-04 | c10 | present | 1 [b2/live_3, b1/live_2] · 2 [a1/live_0, b1/live_2] | 0 | 0 |
| DEV-04 | c1 | present | 1 [b2/live_3, b1/live_2] · 2 [a1/live_0, b1/live_2] | 0 | 0 |
| DEV-05 | c10 | present | 1 [b1/live_2] · 2 [c1/live_4, b1/live_2] | 0 | 0 |
| DEV-05 | c1 | present | 1 [b1/live_2] · 2 [c1/live_4, b1/live_2] | 0 | 0 |
| DEV-06 | c10 | present | 1 [a1/live_0] · 2 [c1/live_4, d2/live_7, c2/live_5] | 0 | 0 |
| DEV-06 | c1 | present | 1 [a1/live_0] · 2 [c1/live_4, d2/live_7, c2/live_5] | 0 | 0 |
| DEV-07 | c10 | present | 2 [b1/live_2, a1/live_0, b2/live_3, a2/live_1] · 3 [b1/live_2, e1/live_8, b2/live_3, d1/live_6] | 0 | 0 |
| DEV-07 | c1 | present | 2 [b1/live_2, a1/live_0, b2/live_3, a2/live_1] · 3 [b1/live_2, e1/live_8, b2/live_3, d1/live_6] | 0 | 0 |
| DEV-08 | c10 | present | 1 [a1/live_0, a2/live_1, a3/live_2] · 4 [c1/live_6, a1/live_0, b1/live_3, c2/live_7, c3/live_8, b2/live_4, b3/live_5, d1/live_9, d2/live_10, a3/live_2, d3/live_11] | 0 | 0 |
| DEV-08 | c1 | present | 1 [a1/live_0, a2/live_1, a3/live_2] · 3 [c2/live_7, c3/live_8, b3/live_5, d2/live_10] | 0 | 0 |
| DEV-09 | c10 | present | 1 [a3/live_2, a2/live_1, a1/live_0, a4/live_3] · 4 [b3/live_6, d3/live_14, b4/live_7, a3/live_2, d1/live_12, d4/live_15, d2/live_13, c3/live_10, c1/live_8, b1/live_4, c2/live_9, c4/live_11] | 0 | 0 |
| DEV-09 | c1 | present | 1 [a3/live_2, a2/live_1, a1/live_0, a4/live_3] · 3 [b4/live_7, c3/live_10, a4/live_3, c4/live_11] | 0 | 0 |
| DEV-10 | c10 | absent | — | 0 | 0 |
| DEV-10 | c1 | absent | — | 0 | 0 |

The separate unpruned controls funded all 264 exact sets across 12 small cells. The BnB replay computed each prune before consulting the exact cache. All exhaustive optimum tuples and soundness checks matched. The proof catalogues retain bit ordering, disjoint mask regions, incumbent tuples, fee/value bounds, exact draw provenance, and separate control/probe observations. Bank totals by pruning rule are `PRUNE_VALUE_LB` 1,008, `PRUNE_DOMINATED_L1` 136,222, `PRUNE_DOMINATED_L2` 4,612, `PRUNE_DOMINATED_L3` 212.

The injected unresolved c<c* candidate blocked both optimum certificates. The independent c=c* injection preserved minimum-component certification and blocked the complete lexicographic optimum. The result retained both partial catalogues and the existing exact witness.

## Shared-base chain independence

All three arms cloned Core’s block-102 snapshot `9ccd58a440856a0431b1a7a4c9b61ec5a3b49fc69602c0351a2d07c538a05e19`. Logical outpoints, target-normalized lineage, target-cohort partitions for all three observers, address freshness and wallet registrations matched across arms. Moving the unrelated spend changed the exact chain tip, target confirmations, public digest, and every tested selection and construction key. The exact key and proposal before/after values are retained in the pairwise diff. Wallet ownership and common logical lineage therefore do not establish a reusable quote context across preparation orders.

| Arm | Height | Exact tip hash | Confirmations t_a1/t_a2/t_a3 | Public SHA-256 | U present |
| --- | --- | --- | --- | --- | --- |
| shared_target_first | 106 | `5c15a11b69d2a1ec4856ac1827b29edb844f27076d6b95f72472371c4eecf64d` | 4/2/2 | `7650b19b52bf610f5d9344ab4107c13bde801222a00320873f3fbc3ca417840a` | yes |
| shared_target_last | 106 | `3fb20cb281d51abd75751355ee233eb605b791c0b0ac5e2e87e2baa573b9c966` | 3/1/1 | `8880c9991b76f0ece3d0d1cb0a39aa1f48294c69c4b56a4854978a934ced4699` | yes |
| per_state_isolated | 105 | `4b2cb8ad4b17600e92aff2a62dddc78739c9b2724875a29f355142ed2894f1c3` | 3/1/1 | `df4120932f83598366619a84b7c15ef1fe93beea5a9e76ab75ce3770ba25005e` | no |

| Arm | Setting | D inputs | X_D inputs | D fee | X_D fee | D change | X_D change | Structural parity |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| shared_target_first | c10 | live_1, live_2 | live_1, live_2 | 208 | 208 | 2492 | 2492 | yes |
| shared_target_first | c1 | live_1, live_2 | live_1, live_2 | 208 | 208 | 2492 | 2492 | yes |
| shared_target_last | c10 | live_1, live_2 | live_1, live_2 | 208 | 208 | 2492 | 2492 | yes |
| shared_target_last | c1 | live_1, live_2 | live_1, live_2 | 208 | 208 | 2492 | 2492 | yes |
| per_state_isolated | c10 | live_1, live_2 | live_1, live_2 | 208 | 208 | 2492 | 2492 | yes |
| per_state_isolated | c1 | live_1, live_2 | live_1, live_2 | 208 | 208 | 2492 | 2492 | yes |

The observed D and X_D draws are separate, including when their funded proposals match. The shared-chain comparison addresses these three empirical arms. Every bank state used its own S1, technical and S2 wallet files, datadir and independently attested Core processes. They share Core’s fixed regtest genesis. The first mined block, tip, wallet identities, address inventories and preparation transaction IDs were disjoint. Projection verified zero foreign preparation transactions in the ten state histories.

## Mechanical and reporting gates

| Gate | Result |
| --- | --- |
| acceptance_holdout_evaluation | NOT_EVALUATED (D2 & D10 open; development only) |
| chain_design_check | PASS |
| cohort_headroom_resolution | REPORT-ONLY (D10 OPEN) |
| decision_opportunities | REPORT-ONLY (D10 OPEN) |
| dev_d_vs_p_range | REPORT-ONLY (D10 OPEN) |
| dev_retention_service_levels | REPORT-ONLY (D10 OPEN) |
| dev_surplus_liquidity_dominance | REPORT-ONLY (D10 OPEN) |
| disclosure_hygiene | PASS |
| exhaustive_vs_bnb_validation | PASS |
| matching_restoration | PASS |
| o9_confirmed_scope_o10 | PASS |
| p_search_certification | PASS |
| retention_classification_integrity | PASS |
| state_materialization | PASS |
| surplus_cache_invariant_integrity | PASS |
| truth_ownership_isolation | PASS |
| unresolved_blocking_control | PASS |

## Verification, timings and run history

- Authoritative `tests_bank` passed 6/6 including the full Core run, destination refusal before a workdir is created, proof controls, and exact-digest export verification.
- `tests_o9_cases` passed 1/1 in 52.074 s with `PAPER01_R3_EXPORT` unset. `tests_live` passed 7/7 in 23.602 s with `PAPER01_R2_EXPORT` unset.
- Python 3.12 used `-s -S -B -P` with `PYTHONPATH=.:..` (required because `-P` omits CWD from `sys.path`: `env -i PATH="$PATH" PYTHONPATH=.:.. PYTHONHASHSEED=$seed PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P -m unittest discover -s <suite> -t .`). All 188 offline tests passed per seed 0, 1 and 20261127, for 564/564 across the six suites. Counts were 26 runtime, 40 durable, 21 profile, 45 quote, 33 signing-durable and 23 signing per seed. Mutation anchors matched 45/45 (bad=0).
- 40 clean launches in 14 sessions, 29 exact restores, 320 funding dispatches, 182 preparation signings and 7,624 raw archive objects. Working storage peaked at 92,677,634 bytes. The 320 funding dispatches map to 317 distinct raw `walletcreatefundedpsbt` objects because three responses were byte-identical across `shared_target_first` and `shared_target_last` and deduplicated in the content-addressed archive; all 8,021 trace entries resolve to raw files.
- **Disclosed contract deviation (errata — prep signings):** The largest session used 128 funding calls and the bank used 320 of the 2,500-call cap. However, `DEV-06` through `DEV-09` used 21, 26, 29, and 37 preparation signings, exceeding `R4_CONTRACT.md:47`'s `<= 15` prep-signing expectation because each required 1-in/1-out receipt and prior co-spend uses one inherited signing RPC. All sessions stayed within `Session`'s inherited 40-signing hard cap (`DEV-09` at `37/40`); future Stage 0 16-UTXO generators with more than four prior co-spends must account for that 40-signing cap prospectively.
- Cloned PREP arms admitted the inherited loadwallet RPC only for the fixed test wallets and kept per-launch rpcauth, whitelist-default deny, and pre-auth loopback attestation. The frozen quote restores used the inherited QUOTE role.
- **Pair 333 closure & Stage 0 gate-hardening notes:** Independent dual result review (Claude Opus 5.5 `high` and Gemini 4 Neon `high`; both `APPROVED WITH NON-BLOCKING OBSERVATIONS`, 0 blockers, 0 importants, both access audits clean) independently verified all 7,666 manifest files, all 142,080 disjoint subset masks, all 264 exhaustive controls, and all 162/162 `paper01_static` observer records directly from raw PSBTs. Zero code changes were made to `paper01_bank/*.py` at closure, preserving exact `code_digest` parity with `r4-dev-bank/`. Non-blocking Stage 0 gate-hardening items carried forward: enforce `parity['matched'] is True` inside `matching_restoration` and `chain_independence.py` (all 24/24 observed R4 pairs matched with `diffs == []`), run an in-run metamorphic check inside `truth_ownership_isolation` (verified offline in `test_truth_relabel_from_materialization`), and compute disclosure gate flags directly from `scan()`.
- An independent export audit rehashed 7,666 artifacts, reconstructed all 142,080 disjoint subset dispositions, and reconciled 320 funding trace entries and 20 certified cells.
- The package has 6 modules and 87,387 bytes. The copied contract is byte-identical. Protected paths have zero diff against the pinned base. The new directories contain zero bytecode files. Teardown left no bitcoind processes or /tmp/bvs-paper01-* working directories.

| Chain/session | Launches | Restores | Funding | Prep sign | Session seconds | c10 total / BnB ms | c1 total / BnB ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DEV-01 | 3 | 2 | 4 | 2 | 6.722 | 1236.6 / 0.0 | 1270.5 / 0.0 |
| DEV-02 | 3 | 2 | 16 | 7 | 8.775 | 1852.2 / 0.0 | 1940.0 / 0.0 |
| DEV-03 | 3 | 2 | 32 | 5 | 9.730 | 2251.5 / 0.0 | 2396.5 / 0.0 |
| DEV-04 | 3 | 2 | 64 | 10 | 11.695 | 2858.4 / 0.1 | 3088.2 / 0.1 |
| DEV-05 | 3 | 2 | 128 | 13 | 14.038 | 3765.3 / 0.1 | 4139.4 / 0.1 |
| DEV-06 | 3 | 2 | 6 | 21 | 13.952 | 3334.2 / 17.8 | 3648.5 / 21.9 |
| DEV-07 | 3 | 2 | 10 | 26 | 16.157 | 3971.5 / 57.3 | 4306.1 / 65.5 |
| DEV-08 | 3 | 2 | 8 | 29 | 17.948 | 4598.5 / 39.5 | 5072.5 / 42.2 |
| DEV-09 | 3 | 2 | 8 | 37 | 22.051 | 5917.5 / 55.0 | 6732.8 / 57.3 |
| DEV-10 | 3 | 2 | 32 | 11 | 10.439 | 2312.2 / 0.0 | 2436.4 / 0.0 |
| chain_indep_base | 1 | 0 | 0 | 1 | 22.289 | — | — |
| per_state_isolated | 3 | 3 | 4 | 6 | 6.772 | — | — |
| shared_target_first | 3 | 3 | 4 | 7 | 6.855 | — | — |
| shared_target_last | 3 | 3 | 4 | 7 | 6.919 | — | — |

| Retained run | Code digest | Elapsed before publication (s) | Funding calls | Opportunities P/A/U | Result |
| --- | --- | --- | --- | --- | --- |
| [Pre-freeze integration](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-pre-freeze-01/sanitized/report.json) | `725946e78735f5841703fdbdbfcebf44cb01e8f4744f506b72a046aa056d22f9` | 159.408 | 320 | 16/4/0 | All mechanical gates PASS |
| [Authoritative export](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/sanitized/report.json) | `5f4c3fc1a14083b894e2fce59703afc5bb3ba783a36f80938fee1b90e8054e43` | 153.832 | 320 | 16/4/0 | All mechanical gates PASS |

The pre-freeze integration export preceded final accounting, evidence linkage, and control hardening. It remains a separately retained run with independently generated wallet keys and draws. D/P disposition, fee or change changed in 0 of 20 cells between these runs. The authoritative run used the final source inventory and published once. The existing-destination refusal launched no daemon.

## SHA-256 inventory

Authoritative code digest `5f4c3fc1a14083b894e2fce59703afc5bb3ba783a36f80938fee1b90e8054e43`. The run captured module hashes before any Core execution and verified the same inventory after execution. The manifest inventories all 7,666 exported files including 7,624 raw objects. Manifest SHA-256 `a569eb67d44394105ac8b85e9a33743cbad7133b81935316024d10297e2494fc`.

| Delivered source | SHA-256 | Bytes |
| --- | --- | --- |
| [paper01_bank/__init__.py](/home/jeii/feina/bitcoin-village-simulation/research-instruments/paper01_stage_minus1/runtime/paper01_bank/__init__.py) | `9a56302005f5893a0f7c314bd0a7ede38747fa053753a987d59070a12c246d2a` | 272 |
| [paper01_bank/bank_spec.py](/home/jeii/feina/bitcoin-village-simulation/research-instruments/paper01_stage_minus1/runtime/paper01_bank/bank_spec.py) | `51c77ca1448167ecbe1020320a097081eb06d239b80a1fd5e8e17aa1518ac52c` | 6471 |
| [paper01_bank/chain_independence.py](/home/jeii/feina/bitcoin-village-simulation/research-instruments/paper01_stage_minus1/runtime/paper01_bank/chain_independence.py) | `f154f3718f1fbed183b0448f6b97e1454a2946f060ec0fa9254e10aa34eb0f67` | 6869 |
| [paper01_bank/materialize.py](/home/jeii/feina/bitcoin-village-simulation/research-instruments/paper01_stage_minus1/runtime/paper01_bank/materialize.py) | `cef54ed8f8d43e424d9850355c93e9dd32f4d7a6f9c559260783ccfa7a575d8e` | 31522 |
| [paper01_bank/metrics_report.py](/home/jeii/feina/bitcoin-village-simulation/research-instruments/paper01_stage_minus1/runtime/paper01_bank/metrics_report.py) | `a06a02f588762735705f78fb65480696c70b70696c4424a2a861e7c151ee3ee8` | 27263 |
| [paper01_bank/solver_p.py](/home/jeii/feina/bitcoin-village-simulation/research-instruments/paper01_stage_minus1/runtime/paper01_bank/solver_p.py) | `8a5e30fc821972117fef4af34e746774ec473b9c8a5a3f755067ae1bb315701e` | 14990 |
| [tests_bank/__init__.py](/home/jeii/feina/bitcoin-village-simulation/research-instruments/paper01_stage_minus1/runtime/tests_bank/__init__.py) | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 0 |
| [tests_bank/test_dev_bank.py](/home/jeii/feina/bitcoin-village-simulation/research-instruments/paper01_stage_minus1/runtime/tests_bank/test_dev_bank.py) | `61ad34ebaaa988d79474c861a61a96b1700000e072de74acd3078db556028993` | 10865 |
| [R4_CONTRACT.md](/home/jeii/feina/bitcoin-village-simulation/research-instruments/paper01_stage_minus1/runtime/R4_CONTRACT.md) | `cb7a91be13f0d1e763257693d86b5a52558624abe36b1530c2d9902588438e5f` | 35748 |

| Evidence file | SHA-256 | Bytes |
| --- | --- | --- |
| [catalogues/DEV-01_c1.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-01_c1.json) | `7e3699caf7eb97ccc1c3438824fdceae11c0965aa722cf2b63e4779f7f69b324` | 3277 |
| [catalogues/DEV-01_c10.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-01_c10.json) | `f0db4266e440be542db37278708cb0537a329608a38abbc71f624930f825ffa8` | 3282 |
| [catalogues/DEV-02_c1.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-02_c1.json) | `0961a32921071a4a4502b3c7df086f4c173a85529f6f0b58cce019d63a85d7fd` | 19173 |
| [catalogues/DEV-02_c10.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-02_c10.json) | `fc932df234991ec138f27f435f3e94008f95f6930cb8203b3d25fc4c2e406a01` | 19201 |
| [catalogues/DEV-03_c1.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-03_c1.json) | `4d6d246e7739811f79e29c89c6f850e7e955b8ca5d611a8a666464fdacb7e526` | 38919 |
| [catalogues/DEV-03_c10.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-03_c10.json) | `f87a754b6fb1508858b2f574a1096903a2895de4e7841b86e54fb5fa7b781b82` | 38996 |
| [catalogues/DEV-04_c1.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-04_c1.json) | `2bb8f02fc0e899c8e44244a30ea9bd24c17ce2031c8260aa9df4282dd8dd7ecc` | 86282 |
| [catalogues/DEV-04_c10.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-04_c10.json) | `72286370a4353df84860ce52834f36825b56a99fcce61c169697aca648e1c6e7` | 86436 |
| [catalogues/DEV-05_c1.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-05_c1.json) | `21b40d7ce5be338cc5e20f6f2751a738672fb9e7fc63ab0accce9c533457215d` | 173410 |
| [catalogues/DEV-05_c10.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-05_c10.json) | `65e3815850f54fc27d3235d6d578bd04e68af642d1a595ce9c0ca9532496385b` | 173729 |
| [catalogues/DEV-06_c1.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-06_c1.json) | `f206fe80702a33e85e3c48416e2a3085fd5d436bf5902ff8a4c6c23c114ec0dc` | 15262 |
| [catalogues/DEV-06_c10.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-06_c10.json) | `d24da5c1c26d83b6fad6d64db7ab94200389ef4943920e7ce1501c8676a42aa2` | 15272 |
| [catalogues/DEV-07_c1.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-07_c1.json) | `515ee87b4992edc91991a20330ff36d7ae9c7d5b4b004c48fae45cd2501a3aca` | 124397 |
| [catalogues/DEV-07_c10.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-07_c10.json) | `6e7a48fba19ceb305317ca92666f285b9aeaa3893464a078781397f151fb2b90` | 124417 |
| [catalogues/DEV-08_c1.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-08_c1.json) | `e289bf111a3b2a87a98de044baa4d2c0c607633c9d02f11da82305321f821bc0` | 66344 |
| [catalogues/DEV-08_c10.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-08_c10.json) | `793f5d4b2f7fd70bda6de92e83622a5c488a77ff1266fe61d6ee6794e13b96db` | 67989 |
| [catalogues/DEV-09_c1.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-09_c1.json) | `b08556a4987a9fa50882a587741015badfd632e9aae5bd4eb3c2745e00cbf8d0` | 161642 |
| [catalogues/DEV-09_c10.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-09_c10.json) | `97d9fa54a8ede554107c4377fbd9752fbd58c158c0611ea6e2d931ccf781399a` | 163504 |
| [catalogues/DEV-10_c1.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-10_c1.json) | `f03165fe8b8dd0a33093a17c703da13a1543ca2b75b4c42a370337952b2eb5f6` | 33019 |
| [catalogues/DEV-10_c10.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/catalogues/DEV-10_c10.json) | `99afe5729962e0fac7e38ba55bf4e9b1a1ff7d78451d0dc3da27881e91438d74` | 33095 |
| [public/DEV-01.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/public/DEV-01.json) | `50641cdcde55a3d04d4078ad9fad37f1cee6f4bff570db78db5be317d5bf731f` | 33229 |
| [public/DEV-02.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/public/DEV-02.json) | `6e5d05a78b8e8dec053fa194e005d2af8630c287e91a4dc0cdcbb2e3bf23d49d` | 36626 |
| [public/DEV-03.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/public/DEV-03.json) | `22257ace4f032ce654d638e7c3660f7825c1cef91d0c7e7d9a8710fb58a6192e` | 35101 |
| [public/DEV-04.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/public/DEV-04.json) | `2bfd3cf524113b9414e53035022ba0c6ab3e4e655501dc8de5db99beff463099` | 38498 |
| [public/DEV-05.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/public/DEV-05.json) | `d1fda3ecfb5597826c67b040925405aafcb8af154fde113e8d8e5d4121c17910` | 39964 |
| [public/DEV-06.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/public/DEV-06.json) | `f38c5d5db15b6bdd2e068c155bc30c4b521f394661858b31bdbc05db2d6e25cb` | 44547 |
| [public/DEV-07.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/public/DEV-07.json) | `ae987d09ad0958850cc3ab83d2c0bf27064ca77d16480885e61610772021c71c` | 47324 |
| [public/DEV-08.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/public/DEV-08.json) | `583a04b3bf4140fbdeb6758b83bfd752c31c7a072ec70668b34d0ebbdc0ef728` | 49320 |
| [public/DEV-09.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/public/DEV-09.json) | `337f1620054b013553fa2f1d4c64832ad03e263044ebc6df04120ccbbe1c0f03` | 54431 |
| [public/DEV-10.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/public/DEV-10.json) | `7f4f00a78eb2b99155110811aad9438036ed4b6dd4739b7b05e18a6fb0488fc9` | 38825 |
| [restricted/DEV-01_truth.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/restricted/DEV-01_truth.json) | `14eff1f12408a41de61168fad2e6f56704c11ecdc45b53e9d2abe47d117d5399` | 21442 |
| [restricted/DEV-02_truth.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/restricted/DEV-02_truth.json) | `67e48ef366779421191a679f268b74d0644858f8729b8b909094b2447431388d` | 24508 |
| [restricted/DEV-03_truth.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/restricted/DEV-03_truth.json) | `a25d150107140f992cde03728d471edfd92a0730cc298a006d2f32a61fa02cb8` | 23927 |
| [restricted/DEV-04_truth.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/restricted/DEV-04_truth.json) | `f8b2e390f470c85a34e7a349db47bb1a46da7d70635dd5e1a7ce411639783872` | 26664 |
| [restricted/DEV-05_truth.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/restricted/DEV-05_truth.json) | `b0b4175d05363aa081182164daebc2cd6d96e4c93fb3cef515514c0a1317ac26` | 27624 |
| [restricted/DEV-06_truth.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/restricted/DEV-06_truth.json) | `8dd06fd81b831f718713262aa4a5c170d523eda94a5798dbe417d0e9bdaf44d7` | 32031 |
| [restricted/DEV-07_truth.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/restricted/DEV-07_truth.json) | `f2d26ea6335d66964b0c7f7d98f51162589df2ed9e20553cee75e6226846fb7d` | 34714 |
| [restricted/DEV-08_truth.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/restricted/DEV-08_truth.json) | `0ac112c4074e43bc99d2dfe16468a0542f6e9fff549366e071fd4d82d42b3b32` | 36569 |
| [restricted/DEV-09_truth.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/restricted/DEV-09_truth.json) | `828e69c598fc86787a9b40432e5d0db361980501aea36d92d0f221c3e103c17e` | 41582 |
| [restricted/DEV-10_truth.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/restricted/DEV-10_truth.json) | `52124ab0fd9cada36df3976410fb088be7603ef9a4eef3e647ffc97c2047284c` | 26435 |
| [sanitized/report.framed](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/sanitized/report.framed) | `b7083fe325b421f9597c835f2b91cf4d0dddb85130504b1f0ac5fd690334094d` | 3167955 |
| [sanitized/report.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r4-dev-bank/sanitized/report.json) | `7be796f441176c99e828ae2b10e082919c396ff961845e4286d1b39b5fb2ebcb` | 3167935 |
