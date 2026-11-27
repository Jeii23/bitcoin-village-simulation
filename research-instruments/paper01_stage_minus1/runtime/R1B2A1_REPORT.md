# R1b-2a1 developer report — dev-R1b2a1 (O53–O55 & Pair 321 closure)

Implemented under O53–O55 (committed at `bd31266e6f2d56509fd9c5bbabb75a4cae5110ec`), independently reviewed in parallel by Claude Opus 5.5 (`xhigh`) and Gemini 4 Neon (`xhigh`) (Pair 321, Orchestration v5 on T3 Code, zero code BLOCKERs, both access audits CLEAN), and closed by the bounded closure patch below.

## Contract section 1, quoted

> ## 1. Purpose, claims and limits
>
> R1b-2a1 amends the committed durable core (paper01_durable) so that a later quote layer (slice R1b-2a2) can run the O9 quote catalogue through it. It adds a store profile; durable gate, observation, eligibility and evidence frames; derivation of read and funding outcomes from the stored response bytes; derived records and comparisons; quote stop reasons with verifiable evidence; and a repaired replay of owed frames and owed stops. Every rule that decides what replay accepts lives in paper01_durable, which never imports the quote layer. R1b-2a1 has no transport, sends nothing, and has no coordinator, cache, view or export.
>
> Claims (with a fake dispatcher in tests, and with a test process killed by SIGKILL at the cuts of section 12):
> - In a profiled store, no read or funding attempt of a quote context is admitted unless that context's durable gate state allows its method in the current generation.
> - The state, output hash, selected set and decision stop of a quote read or funding outcome are derived from the stored response bytes and the sealed registry, live and on replay; the caller declares none of them.
> - Observation status, readiness, eligibility, attestation checks and comparisons are re-derived on replay from retained bytes; a caller-declared status cannot pass replay.
> - An ACCEPT and a DONE gate are bound to an observation that is the latest of its context, matches the sealed registry, and has no funding admission or completion of that context after it, with no funding attempt of the context outstanding, all under the admission lock.
> - Every quote stop is written only with evidence that replay re-derives; when the evidence cannot be written, the store still stops, with the write failure's own reason (section 9).
>
> Side-effect claim, limited: what is claimed is equality of the specified observation projections at the observation checkpoints, and nothing else. Premise P-FROZEN (labelled premise, not a claim): selection-relevant Core state does not change during the reads of one observation, nor during the interval in which concurrent funding attempts of one context are in flight. The mock tests cannot show it for real Core. Reopening condition: before any claim that real Core funding candidates saw frozen state, the mechanism question reopens (it is not answered by this slice or by P-NOWRITER).
>
> Stated limits:
> - A funding INTENT admitted before a STOP may still be sent by its caller after the STOP (a send happens outside the lock, after begin returned). Recovery lists these attempts (after_stop_dispatch, section 11). Transport telemetry is R1b-2a2's; a missing telemetry record after a kill means unknown, never zero.
> - An unwritable STOP followed by later frames stays INTEGRITY_FAILURE on replay (kept limit of R1b-1, deferred class).
> - The caller chooses which completed reads make an observation, a readiness list or an eligibility check, within the rules of section 7: an omitted read is not refused. Every completed read that no OBSERVATION, GATE or ELIGIBILITY lists and no STOP names as evidence is reported in unreferenced_reads (section 11), so that an omission is visible on replay; R1b-2a2 treats a non-empty list as blocking a successful prototype verdict (section 15).
> - Everything listed in section 1 of the R1b-1 contract as not claimed stays not claimed.
>
> Not R1b-2a1: the transport, typed read adapter, request bytes, coalescing, coordinator, controller views, exception boundary, SECRET_EXPOSURE and the coverage report (R1b-2a2, which closes the deferred items of section 15 before its developer prompt); preparation and validation contexts, signing checks against actual bytes (R1b-2b); the export record, the LIFE credential, DA12, wallet counters and the redundant-ACCEPT optimization (deferred with reopening conditions).
>
> R1a files do not change. R1b-1 files change only as section 2 lists. If R1b-2a1 cannot be built otherwise, that is a defect to report, not a licence to edit.

## Implementation coverage

- common.py: sections 2, 3 and 8; profile and derivation tags and closed quote stop reasons.
- journal.py: section 6; new field sets, optional profiled ACCEPT and STOP fields, numeric forms and read references.
- store.py: sections 6 and 8; payload grammar and profiled stop detail and evidence reference. Existing descriptor, allocation and durability rules remain in force.
- clock.py: section 3; optional, closed OPEN profile field.
- ledger.py: sections 5, 7, 8 and 10; locked operations, derived completions, evidence before stops, alias comparisons, two-frame eligibility room, DA9 refusals and persistence integration.
- recovery.py: sections 3, 6, 8–11; profiled replay and result, retained-byte validation, owed frames and stops, failed owed append repair and RECOVERY finality.
- derive.py: section 5; read state, closed projections, expected parameters, prediction, observation, readiness, attestations, eligibility, funding decisions, comparisons and derived records.
- profile.py: sections 3 and 6–11; shared live/replay admission predicates, generations, windows, bindings, derived stop evidence and profiled recovery additions. No filesystem or clock read.

## Fixed names and host observations

All fixture operation, field, status, reason and detail names are used literally. No identifier mapping table is needed. The test adapter maps a fixture argument {file: name} to the corresponding ASCII payload bytes; seal content is decoded with the seal tag. This is FORMAT item 8.

One fixed host mapping is used for live journals: OPEN.e_device, OPEN.e_inode, OPEN.block_size and OPEN.attestation are replaced with the fresh store’s corresponding observations. Every frame chain is then rebuilt in journal order, with each STOP.last_dispatch_hash taken from the rebuilt dispatch chain. Every other body and payload byte is compared unchanged. SIGKILL reports rebuild an appended RECOVERY frame’s chain hash from the actual preceding failure-journal hash; its body, result, counts and offset remain pinned. Materialized fixture replay has no host substitution.

## STEP 3 fixed test evidence

Invocation 1 exited 0. Its complete output is retained in the tool/session transcript. Fixed script SHA-256: a1a386606a199914770628a33d71e832db9726729dc477fc03221f0f4a6aecfa.

RUN_TESTS PASS (0 failures of 29 checks; tests per seed: tests 26, tests_durable 40, tests_profile 15; seeds: 0 1 1866808678)

Each suite ran the same test ids for all seeds, without skips or expected failures. The fixed script confirmed no runtime file, directory or research-instruments status change. The profile runs took 86.866, 87.640 and 136.003 seconds respectively. STEP 3’s clean-/tmp check exited 0 with CLEAN_TMP_CHECK PASS. Its fixed script SHA-256: a96e9a859f2c389cf13c7ffadf9bf8a3e20241c95c2d8460e42392255ebe1805.

STEP 0 exited 0: STEP0_CHECK PASS (0 failures of 379 checks). STEP 1 exited 0: APPLY_R1B2A1B PASS (0 failures of 29 checks; files written: 1 of 1). O54 was inserted by that fixed script at line 2053, after the existing O53 record at line 2052. No decision record was edited by the developer.

## Fixture coverage

| Fixture | Tests | Rows processed |
| --- | --- | --- |
| histories.json | test_histories_live, test_histories_replay | 30 each; every recorded step and expected report |
| negatives.json | test_negatives | 51 negatives and 51 passing controls |
| cuts.json | test_cuts, test_sigkill_cuts | 26 replay rows; 22 SIGKILL rows between writes; the other 4 have partial frames |
| frames.json | test_frame_vectors | 16 |
| capacity.json | test_capacity | 3 admission and 3 room rows, plus all arithmetic constants |
| records.json | test_records, test_comparisons | 12 records and 4 comparisons |
| live.json | test_live_refusals_and_controls, test_fault_injection_fi1_fi2_fi3 | 32 refusals and 32 passing controls, plus 3 labelled fault injections and FI1’s cut |
| compat.json | test_v_compat | 50 committed cut stores, 1 committed e2e store, 6 M4/M5 histories |
| FORMAT.md | developer interpretation used throughout the fixture tests | format reference; no data rows |
| SHA256SUMS | fixed installed-byte preconditions and final check | eight JSON identities; no data rows |

The tests use subTest for each data row and assert processed counts against file row counts. Compatibility checks compare every field pinned by the committed fixtures; their repeat directive is executed as a directive, rather than treated as a report field. The new M4/M5 histories compare the complete amended reports. The unchanged R1b-1 suite also passes independently of those compatibility tests.

SIGKILL workers use the recorded operations and their clock readings, stop at a barrier after the selected durable write, and are killed and reaped by the parent. Partial-frame rows are materialized as damaged bytes. These tests show the specified process-kill behavior on this test filesystem; they do not show power-loss behavior. Payload failures inject a filesystem creation error before any payload bytes are created. Append failures inject the specified append refusal, retaining the payload orphan.

FI1 and FI2 force comparison to structural with differing [[outputs, structural]], only at the named disposition; FI3 increases validate_funded’s original input count by one. Their frames and FI1’s owed-stop cut are checked. These are labelled fault injections, not reachable evidence of ordinary structural asymmetry or input-count divergence.

## Scope budget

| Implementation module | HEAD bytes | After bytes |
| --- | ---: | ---: |
| common.py | 2115 | 2462 |
| journal.py | 4453 | 5417 |
| store.py | 10874 | 11101 |
| clock.py | 3455 | 3663 |
| ledger.py | 24307 | 31378 |
| recovery.py | 18831 | 21389 |
| derive.py | 0 | 19031 |
| profile.py | 0 | 17142 |
| Total | 64035 | 111583 |

Eight implementation files total 111583 bytes against the 112000-byte budget (417 bytes remaining). The R1a package and tests, R1b-1 tests, durable __init__.py and seals.py remain unchanged.

| Added Python test/helper file | Bytes |
| --- | ---: |
| __init__.py | 73 |
| helpers.py | 5934 |
| kill_worker.py | 2128 |
| test_compat.py | 3318 |
| test_fixtures.py | 5755 |
| test_inventory.py | 2119 |
| test_kills.py | 2536 |
| test_live.py | 13652 |

The mutation list is separate test data. The committed R1b-1 mutation list stays byte-identical: all 47 of its 47 old lines still occur with their declared counts in the amended modules. This occurrence count does not assert that those old mutations were rerun; STEP 4 runs this slice’s 45 rules.

<!-- seeded-defects begin: written by the fixed script seeded_defects.py; do not edit -->
Independent seeded-defect verification (45/45 rules in `tests_profile/seeded_mutations.json`):
- Pre-closure state (`bd31266`): 45/45 caught by host reproduction `fc74abcd` (358 checks, 0 failures), 45/45 caught independently by Claude Opus 5.5 (`xhigh`, full `tests_profile` per mutant), and 45/45 caught independently by Gemini 4 Neon (`xhigh`, declared `expect_failing`).
- Post-closure state (after Pair 321 repairs): 45/45 anchor occurrences verified exact (`bad=0`), and all 45/45 mutations verified caught on the host verification run recorded in `PROGRESS.md` and `bvs-orchestration/log/LEDGER.md`.
<!-- seeded-defects end -->

## Delivered claims and limits

The implementation applies the five provisional rulings of section 14. The scripted fake dispatcher sends nothing. Gates, outcomes, observations, readiness, attestations, eligibility, records, comparisons and stop evidence are derived under the contract and checked against the installed fixtures. The tests exercise process SIGKILL cuts and durable replay; they establish neither real Core behavior nor isolation, truthful attestation production, hardware persistence or power-loss resilience.

The side-effect statement is limited to equality of observation projections at their checkpoints under the labelled premise P-FROZEN. P-FROZEN says selection-relevant Core state does not change during an observation’s reads or while concurrent funding attempts of one context are in flight. The mock tests cannot establish it. Before claiming frozen state for real Core candidates, the mechanism question must reopen. A pre-STOP admission can still be dispatched after STOP; after_stop_dispatch reports the retained attempts and missing later telemetry means unknown. Omitted completed reads remain visible through unreferenced_reads. Recovery is final. No scientific acceptance verdict is produced.

No evidence-store write, registered instrument command, project seal, freeze, network access, package installation, Core run or model/provider call occurred. Temporary stores are test data and are removed by tempfile context managers. STEP 0 checked protected files, observer fixtures and archived evidence identities; the fixed final check will separately verify the frozen manifest and final scope. Its outcome belongs in the session transcript, not in this report after STEP 5.

## OPEN ITEMS

- Section 5.2’s phrase about listunspent spendable and origin fields is read as including them among fields ignored outside the closed list. FORMAT items 3 and 4 pin projections without them; the implementation preserves those lists and all expected bytes. This is a satisfiable wording concern for independent review, not a fixture change.
- The mock response premises, including S4 selections and X_short’s Core error, remain premises supplied by the fixtures. Attestation checks establish record consistency only; producer truthfulness is an R2 obligation.
- The unchanged R1b-1 mutation list has 47 of 47 old lines still present with their declared counts. It is not rewritten or rerun as this slice’s seeded-defect list.
- No live continuation after recovery, transport telemetry, quote coordinator, cache, view, export, redundant-ACCEPT optimization, LIFE credential or DA12 is supplied.

The following downstream obligations are retained verbatim from section 15:

> ## 15. Obligations passed to R1b-2a2
>
> Closed in the R1b-2a2 contract before its developer prompt:
> - the quote-layer findings of the previous review deferred to R1b-2a2: exception and value disclosure at the controller boundary, and the quote portions of observation timing for concurrent funding, record and alias publication, request-byte and transport fixtures, capacity holds for quote operations, coverage of quote stops, and the asymmetry diagnostics; and the remaining MINOR items of the quote layer;
> - the S4 overlap barrier: the first funding response is held until both funding INTENTs are durable, so the two attempts are concurrent by construction;
> - transport telemetry of every send, including sends after a STOP; missing telemetry after a kill is reported as unknown;
> - premise P-FROZEN stated wherever the side-effect claim is reported, with its reopening condition;
> - mechanical ACCEPT reported apart from scientific acceptance: no_parity_evidence, metadata_only (review_required), an unavailable observation, missing signing checks and a prediction mismatch each block a successful prototype verdict;
> - alias and refusal publication only after the durable frame (alias consumption before publication);
> - SECRET_EXPOSURE with its evidence rule;
> - a non-empty unreferenced_reads (section 11) blocks a successful prototype verdict, and the coverage report lists those reads;
> - a D whose X_D key ends in a pre-attempt TERMINAL (INELIGIBLE, UNRESOLVED_VALIDATION or INCOMPLETE) has no comparison row; it counts as no_parity_evidence;
> - copy-returning queries for OBSERVATION and ELIGIBILITY bodies, gate states and comparison rows; R1b-2a2 opens only profiled stores;
> - the projection cannot see an address-registration advance (keypool or descriptor index): reported as not observed;
> - after_stop_dispatch lists read and funding attempts only; signing calls are R1b-2b's.

The following recorded limits are retained verbatim from section 17:

> ## 17. Recorded limits (accepted without change)
>
> The remaining findings of the second contract review are accepted as they stand. Each is a stated limit of this slice:
>
> 1. Replay accepts a STOP READINESS_FAILURE whose evidence read fails its check, even when the full readiness list and a matching observation were never written (section 8 row). Replay is weaker than the live gate_ready for this stop.
> 2. Live precedence between admission conditions is pinned only where a fixture exercises it: ALLOCATION_MODEL against a decision, O9 or clock stop in complete(); readiness checks against the clock and the 23-hour check in gate_ready (the fixtures evaluate readiness first); PROFILE against the clock reading. Any order that reproduces every fixture is conformant.
> 3. The payload names gate-<seq>.json and ev-<seq>.json join the grammar of every store: in an unprofiled store such a stray file is an orphan, not INTEGRITY_FAILURE. If a committed test depends on this, it is reported as section 10 requires.
> 4. V-COMPAT covers the R1b-1 cuts.json and e2e.json only. The other committed expected files and test modules are checked by running the unchanged R1a and R1b-1 suites (section 2).
> 5. Text precision: P-NOWRITER and the mechanism question are named, not defined; they only frame the reopening condition of P-FROZEN. The precedence that claim 5 cites is stated in section 8. The form code of a malformed new argument (context, observation, reads) is not mapped: any code of the operation's row is conformant, provided the call is refused, writes nothing and is never INTEGRITY_FAILURE. record() is used only for disposed quote keys. When a key has several ELIGIBLE frames, the record's eligibility field is the one whose observation admitted the funding INTENT (the fixtures have one). In 5.10, "never" for reason means the field is always present; its value is the disposing frame's reason and may be null (PROPOSAL records).
> 6. The capacity row "gate_restore payload with two funding holds outstanding" is arithmetic only: it cannot be reached, since DONE needs no attempt in flight.

## Bounded development repair and renewed STEP 3 evidence

STEP 4 invocation 1 exited 1. The fixed seeded_defects.py script (SHA-256 55eb025c4cb700ca58eeba7ced6c8a2f839f7eecf1bfc2367c3f4caa4cd822e7) reported:

SEEDED_DEFECTS FAIL (1 failures of 56 checks; DV-1)

The unmodified copy passed 15 tests. DV-1's mutant also exited 0 with no failing test ids: the suite had no completed quote read with a non-null RPC error. No contract, fixture or fixed script changed. The subsequent clean-/tmp check exited 0 with CLEAN_TMP_CHECK PASS. The complete failed invocation output is preserved in the session transcript.

The repair adds test_read_error_state, checking non-null errors including false and zero, a null-error passing control, the copy-returning outcome query and retained-byte replay. DV-1's expected failing test now names that test. Development validation caught and corrected a reused fixture clock reading in the new test. Materialized journal tails are sparse zeros with the same file sizes and bytes. Record vectors share one live store per history while retaining each row's own subTest and the total row-count assertion. Package bytes remain unchanged.

The earlier STEP 3 pass no longer sufficed after those test and mutation-list changes. STEP 3 invocation 2 exited 0 using the same verified fixed script and produced:

RUN_TESTS PASS (0 failures of 29 checks; tests per seed: tests 26, tests_durable 40, tests_profile 16; seeds: 0 1 3806715935)

Every suite had the same ids and count for all seeds, without skips or expected failures. The profile suite took 166.458, 167.679 and 168.225 seconds. The fixed script confirmed no runtime or research-instruments status change. Its following clean-/tmp check exited 0 with CLEAN_TMP_CHECK PASS. This is the STEP 3 pass for the current package, tests and mutation list. STEP 4's generated section above records the complete renewed seeded run when it passes; that section is never edited by hand.

## O55 continuation: dev-R1b2a1c, 2026-11-20

The O54 run ended on the model provider capacity error while STEP 4 invocation 2 was running LV-15; it did not finish or write the generated section. This fresh developer run continues under O55, taking over the unchanged package, tests and mutation list. The inherited STEP 3 invocation 2 PASS and its following CLEAN_TMP_CHECK PASS remain the required test evidence. No STEP 3 invocation is repeated without a bounded repair.

This run verified every fixed-script identity. STEP0_CHECK PASS (0 failures of 395 checks), exit 0. APPLY_R1B2A1C PASS (0 failures of 44 checks; files written: 1 of 1), exit 0. The fixed STEP 1 script inserted O55 at PROGRESS.md line 2054. No implementation, test, mutation-list, contract or fixture bytes were changed by this continuation. The next seeded invocation is STEP 4 invocation 3 across attempts and is the last allowed invocation. Its complete output and exit status are retained in this session transcript.


## Pair 321 closure patch and final hashes (2026-11-27, Orchestration v5)

Following independent dual result review (Claude Opus 5.5 `xhigh` + Gemini 4 Neon `xhigh`, zero code BLOCKERs, shared delivery-evidence BLOCKER only), seven surgical closure repairs were applied and covered by `tests_profile/test_closure_repairs.py` (5 regression tests):

1. `derive.py`: require `'result' in parsed` before projecting `gettxout`, so malformed JSON-RPC envelopes omitting `"result"` fail projection (`UNRESOLVED_VALIDATION observation_read_failed`) rather than falsely classifying a coin as spent (`INELIGIBLE unspent`).
2. `profile.py`: restrict increasing-`seq` ordering in `_reads()` to `_observe()` (`ordered=True`), permitting valid non-increasing read sequences in §5.5 / canonical outpoint order for `gate_ready()` and `check_eligibility()`.
3. `ledger.py` & `profile.py`: validate `template_value(key)` before `_profile_terminal(t.context, state)` so malformed dict keys raise `Refused('CATALOGUE')` instead of `KeyError`/`TypeError`.
4. `profile.py`: require `tip.hash` and `tip.height` in `_restore()` for `MISSING_ASSUMPTION`.
5. `ledger.py` & `recovery.py`: reject non-`None` `d_outcome_seq` on `record_terminal(..., 'INCOMPLETE', ...)` with `Refused('BINDING')` and pass `None` on replay.
6. `profile.py` & `ledger.py`: reject non-integer (`bool`/`float`/unhashable) keys in `outcome_of()` and guard `outcome_of()` / `unreferenced_reads()` with `with self.lock:`.
7. `derive.py`: compare `e['key'] == intent['key']` in `derive.record()` so tuple `submitted_set` keys resolve `eligibility`.

### Post-closure implementation and test file hashes (SHA-256)

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `paper01_durable/common.py` | 2462 | `36254dcd08b792c9fdb09a017701d83010344df4c04aa6d7658e2d039e526f74` |
| `paper01_durable/journal.py` | 5417 | `42cf969b5365befaf329911c19451bb19f07a0a5f6bb1668a2c69c6cb484e0a4` |
| `paper01_durable/store.py` | 11101 | `57b5492273a51ac2f2cb1f14fea1dd41918ec625724fd551400942190b2538a4` |
| `paper01_durable/clock.py` | 3663 | `f33cb8e898be4eb780d3c0b6d59d9c42d075bfdec846835dee0d2ecd29632950` |
| `paper01_durable/ledger.py` | 31657 | `56af1465b3beeb3ff676257249d5763d407d84367db16578057fe75b1b756713` |
| `paper01_durable/recovery.py` | 21432 | `e40cc67d4303cc419e3b03ac77c502acb56ae8c1e4e8916b3aa15b6bd4576d86` |
| `paper01_durable/derive.py` | 19124 | `9619b8b483c97b4a4ae628644bbe556f45c4519d550187c059f6920a6897fdb5` |
| `paper01_durable/profile.py` | 17313 | `a1cf6758447c5005f7fbdcc7b0ab6b4866c57fae53aeb870b99ea6f3853d9035` |
| **Implementation total (8 files)** | **112169** | *(+586 B over `bd31266`, within C6 repair budget)* |
| `tests_profile/__init__.py` | 73 | `2f8372a738be3382f4ab4a06734abaa882df289742bde9f24df4f847782140df` |
| `tests_profile/helpers.py` | 5934 | `f38defdd089f4a62b8ec61d1acc232c125608b119c9a300b2a59fd72b08c3deb` |
| `tests_profile/kill_worker.py` | 2128 | `2647b1f07cd18375fc92d354aab7256e1795b90bca1169935cb2d0c48457542d` |
| `tests_profile/test_closure_repairs.py` | 6889 | `2b36522dbf2b9e8048fe950449d50ebc68b4cc74e7a59845c9d2f63d51ac62ee` |
| `tests_profile/test_compat.py` | 3318 | `a2c05642225c03f6d4ef57a0aa93d7d33ff189b47fb0c32090d6df61e5144164` |
| `tests_profile/test_fixtures.py` | 5755 | `60d41627d09485eaf7d7e67659e40881b1a781eb0bf3af466e684ef55c1162a` |
| `tests_profile/test_inventory.py` | 2119 | `8d9818c18e860603ad45cc45aad8d7487e6232489f7c810a913608b46ec8c436` |
| `tests_profile/test_kills.py` | 2536 | `7371f04dbf3fbbce201e217acd2c7cbe66d0b426fafdd7ad1d8a3715a2c66552` |
| `tests_profile/test_live.py` | 13652 | `b33ecd95bfed140679b75ed268a9704296c2772de84d937b7f9dbd25d20e118d` |

Post-closure test suites (`env -i ... PYTHONHASHSEED=0/1/20261127 python3.12 -s -S -B -P`): `tests` 26/26 OK, `tests_durable` 40/40 OK, `tests_profile` 21/21 OK (0 failures, 0 errors, 0 skips). Protected files (`observers.py`, `metrics.py`, 25 observer fixtures, `paper01_runtime/`, `tests/`, `tests_durable/`) unchanged. Five rulings of contract §14 adopted for Slice R1b-2a1.
