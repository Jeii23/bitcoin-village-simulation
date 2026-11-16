# R1b-1 second repair report — dev-R1b1h, O52, 2026-11-16

Developer implementation evidence for the closed fix list G1–G6. Independent review and the owner's commit decision remain separate; the six contract rulings are provisional for implementation and tests only.

## Contract section 1 (quoted)

> ## 1. Purpose, claims and limits
>
> R1b-1 builds, in Python 3.12 standard library, the durable core every later dispatch goes through: evidence store with budget and reservation (C1), journal (C2), seals (C3), attempt ledger (C4), clock guard (C5), stop, close and recovery (C6). It sends nothing: a caller begins an attempt (durable intent, charge and held capacity), dispatches itself, then completes it.
>
> Claims: with a fake dispatcher in tests, the rules below hold, including when a test process is killed with SIGKILL at the cuts of section 9, and the write and fsync order of section 4 is followed (checked by a recording layer around os). Not claimed: isolation, anything about Core, durability under power loss or a disk that acknowledges unwritten data.
>
> Stated limits of this slice:
> - Recording guarantees hold only while the file system accepts writes and fsync succeeds; after an I/O error or failed fsync the run stops and only what was already fsynced is claimed.
> - Only the allocation model of section 4 is supported; other file systems, copy-on-write and compressing ones included, are unsupported. The storage cap is guaranteed only within a justified allocation envelope for the target configuration; R1b-1 detects a violation of the declared model and stops, but its tests are not evidence that the operational cap holds. Evidence for the target (measured allocation of the payload sizes on the actual E file system) is required at the provisioning gate. The inventory's E path is on btrfs on the current host, which this model does not support, so a supported target must be chosen before the prototype.
> - A damaged journal is refused, never repaired or reconstructed (section 5).
> - Hashes in signing calls, the output hash of a funding PROPOSAL, and the set selected by D that an X_D is bound to, are declared by the caller; their form is checked and their equality is carried through ACCEPT and the signing chain. Checking them against the parameters actually sent and the content actually returned belongs to R1b-2, and must pass before operational acceptance or signing.
> - Continuation across E is unsupported: a new E is a new run with nothing carried over. A later continuation (R2) must carry the charged counters, the consumed identities, triples and slots, and the aggregate clock.
> - Lifecycle calls (loadwallet, unloadwallet, stop), preparation mutations, gate records and caller stop reasons belong to R1b-2 and R2; R1b-1 refuses every method, type, field and reason it does not list.

Five earlier runs stopped; O50 completed but was not approved by its two result reviews, O51 completed its repair but was not approved by its two closure reviews and stopped at packaging, the owner disposed of the packaging scan finding with the narrow exception committed as 915ee6c82136c84b20e8c83a0e254df9471b64f8, and this second repair covers only G1–G6 under O52.

## Modules

| Module | Component |
| --- | --- |
| paper01_durable/__init__.py | Public exports of the offline durable core. |
| paper01_durable/common.py | Canonical encodings, owned snapshots, hashes and refusal vocabulary. |
| paper01_durable/store.py | C1: descriptor identity, allocation accounting, holds and ordered persistence; shared STOP append. |
| paper01_durable/journal.py | C2: closed frame schema, strict numeric forms, chains and checked write retries. |
| paper01_durable/seals.py | C3: seal forms, registry validation and fixed signing slots. |
| paper01_durable/ledger.py | C4: caller-driven admission, consumption, completion and close; integrates C5. |
| paper01_durable/clock.py | C5: injected clock observations, retained component maxima and aggregate checks. |
| paper01_durable/recovery.py | C6: creation prefixes, semantic replay, result computation and final recovery append. |

## Fixed names

FORMAT.md names are used directly: key, slot, remaining_ns, attestation, last_dispatch_seq and last_failure_seq, including the literal R1a slot names. No alternate-name mapping is needed. Refusal names beyond FORMAT item 6 include OPEN_FORM, SEAL_FORM, PAYLOAD_FORM, LOCK_BUSY, ENCODING, CODE_FORM and FRAME_SIZE.

## Checks and tests before STEP 4

STEP 0 exited 0: `STEP0_CHECK PASS (0 failures of 393 checks)`. STEP 1 exited 0: `APPLY_R1B1H PASS (0 failures of 44 checks; files written: 1 of 1)`. The resulting STEP 1 PROGRESS.md SHA-256 was 8006090941975e9856491276c24eb636281751b36d6da7aaf7c0d85e22089cdc. Full fixed-script output, hashes and exit statuses are preserved in the session transcript.

Development first added regressions against the unchanged O51 package. The first run exited 1 (39 tests, 10 failure IDs and 3 error IDs); the second refined run exited 1 (40 tests, 13 failure IDs and 3 error IDs). The second run demonstrated the G1 +60 admission bug while its +120 control passed, G2's pending-STOP acceptance, G3's Boolean counter/reference/CLOSE/RECOVERY acceptance, G4's missing completion and G6's raw payload exceptions. G5's corrected test passed on O51. After the package repairs, development exited 0 with 40 tests. These were ordinary development invocations, not fixed STEP 3 runs. No O50 implementation was executed in this session; the G5 test now supplies the matching payload, isolating the intervening WRITE sequencing defect described by its closure review.

Fixed STEP 3 invocation 1 exited 0. No package, test or mutation-list change followed that pass. The clean-/tmp check exited 0 with CLEAN_TMP_CHECK PASS.

```text
OK   tests: same test count for every seed [26, 26, 26]
OK   tests_durable: same test count for every seed [40, 40, 40]
RUN_TESTS PASS (0 failures of 20 checks; tests per seed: tests 26, tests_durable 40; seeds: 0 1 647555792)
```

The 47 mutation anchors and occurrence counts still match the repaired modules; no mutated line changed, so seeded_mutations.json is unchanged. Every pre-existing F1–F11 regression remains in the 40-test suite. No expected value or contract byte was edited.

## Seeded defects

<!-- seeded-defects begin: written by the fixed script seeded_defects.py; do not edit -->
## Seeded-defect table

Produced by the fixed script seeded_defects.py on a temporary copy of research-instruments/paper01_stage_minus1/runtime (shown as <tmp>), from the mutation list research-instruments/paper01_stage_minus1/runtime/tests_durable/seeded_mutations.json. Control: the unmodified copy passed with 40 tests. For each row one line of a copy of a package module was changed, the R1b-1 suite was run on the copy, the expected failing tests were found among the failures, and the line was restored before the next row. 47 of 47 seeded defects were caught.

Test command (cwd <tmp>): `env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P -m unittest discover -v -s <tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable -t <tmp>/research-instruments/paper01_stage_minus1/runtime`

| # | Rule | Seeded defect | File:line | Failing tests |
| --- | --- | --- | --- | --- |
| 1 | ST-1 | a payload file is opened without O_EXCL, so an existing name is overwritten | paper01_durable/store.py:110 | `test_overwrite_and_identity (tests_durable.test_store.StoreTests.test_overwrite_and_identity) (cause='overwrite')`; `test_payload_collision_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_collision_completion) (mode='collision')`; `test_payload_collision_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_collision_completion) (mode='unsafe_journal')` |
| 2 | ST-2 | the identity recheck of E and its parent before a write is skipped | paper01_durable/store.py:120 | `test_overwrite_and_identity (tests_durable.test_store.StoreTests.test_overwrite_and_identity) (cause='parent')`; `test_overwrite_and_identity (tests_durable.test_store.StoreTests.test_overwrite_and_identity) (cause='root')`; `test_payload_collision_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_collision_completion) (mode='unsafe_journal')`; `test_payload_stop_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_stop_completion)` |
| 3 | ST-3 | the budget admission comparison admits committed + held + reservation = limit + 1 | paper01_durable/store.py:149 | `test_capacity_vectors (tests_durable.test_store.StoreTests.test_capacity_vectors) (section='admission', id=2)`; `test_capacity_vectors (tests_durable.test_store.StoreTests.test_capacity_vectors) (section='admission', id=7)`; `test_capacity_vectors (tests_durable.test_store.StoreTests.test_capacity_vectors) (section='admission', id=8)` |
| 4 | ST-4 | dispatch.log and failure.reserve are not charged at OPEN | paper01_durable/store.py:79 | `test_capacity_vectors (tests_durable.test_store.StoreTests.test_capacity_vectors)` |
| 5 | ST-5 | a payload of 262145 bytes is written | paper01_durable/store.py:169 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A64')`; `test_capacity_vectors (tests_durable.test_store.StoreTests.test_capacity_vectors) (section='payload_size', id=1)` |
| 6 | ST-6 | an actual charge above bound(n) + B is accepted without ALLOCATION_MODEL | paper01_durable/store.py:190 | `test_capacity_vectors (tests_durable.test_store.StoreTests.test_capacity_vectors) (section='allocation', id=1)` |
| 7 | ST-7 | the frame is written before the payload directory fsync | paper01_durable/store.py:214 | `test_payload_order (tests_durable.test_store.StoreTests.test_payload_order)`; `test_procedures (tests_durable.test_procedures.ProcedureTests.test_procedures) (id='P3')` |
| 8 | ST-8 | begin_signing holds journal room for nine maximal frames instead of ten | paper01_durable/store.py:161 | `test_capacity_vectors (tests_durable.test_store.StoreTests.test_capacity_vectors) (section='room', id=1)`; `test_capacity_vectors (tests_durable.test_store.StoreTests.test_capacity_vectors) (section='room', id=3)`; `test_capacity_vectors (tests_durable.test_store.StoreTests.test_capacity_vectors) (section='room', id=5)`; `test_procedures (tests_durable.test_procedures.ProcedureTests.test_procedures) (id='P4')`; `test_procedures (tests_durable.test_procedures.ProcedureTests.test_procedures) (id='P5')` |
| 9 | JO-1 | the frame hash omits the previous frame hash | paper01_durable/journal.py:63 | `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K30')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K31')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K32')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K33')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K34')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K36')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K50')`; `test_dispatch_and_reserve_failure (tests_durable.test_io_repairs.IORepairTests.test_dispatch_and_reserve_failure) (target='dispatch.log')`; `test_e2e (tests_durable.test_vectors.VectorTests.test_e2e)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=0)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=1)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=10)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=11)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=12)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=13)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=14)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=15)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=16)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=2)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=3)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=4)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=5)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=6)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=7)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=8)`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=9)`; `test_intent_after_stop_no_recovery (tests_durable.test_rules.RuleTests.test_intent_after_stop_no_recovery)`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='closed')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='intent')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='manifest')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='outcome')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='payload')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='signing')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='write')`; `test_many_unresolved (tests_durable.test_rules.RuleTests.test_many_unresolved)`; `test_owned_inputs (tests_durable.test_live_repairs.LiveRepairTests.test_owned_inputs)`; `test_payload_collision_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_collision_completion) (mode='collision')`; `test_payload_collision_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_collision_completion) (mode='success')`; `test_payload_stop_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_stop_completion) (fault='allocation')`; `test_payload_stop_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_stop_completion) (fault='fsync')`; `test_payload_stop_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_stop_completion) (fault='identity')`; `test_payload_stop_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_stop_completion) (fault='partial')`; `test_payload_stop_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_stop_completion) (fault=None)`; `test_persistence_order (tests_durable.test_io_repairs.IORepairTests.test_persistence_order)`; `test_procedures (tests_durable.test_procedures.ProcedureTests.test_procedures) (id='P4')`; `test_procedures (tests_durable.test_procedures.ProcedureTests.test_procedures) (id='P5')`; `test_refused_lower_clock_baseline (tests_durable.test_live_repairs.LiveRepairTests.test_refused_lower_clock_baseline) (last=120)`; `test_refused_lower_clock_baseline (tests_durable.test_live_repairs.LiveRepairTests.test_refused_lower_clock_baseline) (last=60)`; `test_sanitized_payload_types (tests_durable.test_live_repairs.LiveRepairTests.test_sanitized_payload_types)`; `test_stop_from_clock (tests_durable.test_clock.ClockTests.test_stop_from_clock) (reason='CLOCK_FAILURE')`; `test_stop_from_clock (tests_durable.test_clock.ClockTests.test_stop_from_clock) (reason='DEADLINE_EXHAUSTED')`; `test_stop_from_clock (tests_durable.test_clock.ClockTests.test_stop_from_clock) (reason='TIP_AGE')`; `test_xd_without_proposal (tests_durable.test_live_repairs.LiveRepairTests.test_xd_without_proposal) (ending='FAILURE')`; `test_xd_without_proposal (tests_durable.test_live_repairs.LiveRepairTests.test_xd_without_proposal) (ending='INELIGIBLE')`; `test_xd_without_proposal (tests_durable.test_live_repairs.LiveRepairTests.test_xd_without_proposal) (ending='INVALID')`; `test_xd_without_proposal (tests_durable.test_live_repairs.LiveRepairTests.test_xd_without_proposal) (ending='UNRESOLVED')`; `test_xd_without_proposal (tests_durable.test_live_repairs.LiveRepairTests.test_xd_without_proposal) (ending='UNRESOLVED_VALIDATION')` |
| 10 | JO-2 | a body length of 0 is accepted on reading | paper01_durable/journal.py:79 | `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K22')`; `test_frames (tests_durable.test_vectors.VectorTests.test_frames) (id=1)`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='close_frame')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='frame')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='manifest_frame')`; `test_unknown_and_zero_frames (tests_durable.test_rules.RuleTests.test_unknown_and_zero_frames)` |
| 11 | JO-3 | a non-zero byte after the last valid frame is ignored | paper01_durable/journal.py:73 | `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K40')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K51')` |
| 12 | JO-4 | an unknown frame type is accepted on reading | paper01_durable/journal.py:43 | `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K42')`; `test_malformed_bodies (tests_durable.test_replay_repairs.ReplayRepairTests.test_malformed_bodies) (field='type', value=[], end=1)`; `test_malformed_bodies (tests_durable.test_replay_repairs.ReplayRepairTests.test_malformed_bodies) (field='type', value={}, end=1)`; `test_unknown_and_zero_frames (tests_durable.test_rules.RuleTests.test_unknown_and_zero_frames)` |
| 13 | SE-1 | a second seal of the same kind and key is accepted | paper01_durable/ledger.py:401 | `test_seal_rules (tests_durable.test_rules.RuleTests.test_seal_rules)` |
| 14 | SE-2 | a context_registry seal payload without tip_time is accepted | paper01_durable/seals.py:29 | `test_seal_rules (tests_durable.test_rules.RuleTests.test_seal_rules) (defect='bad_tip')`; `test_seal_rules (tests_durable.test_rules.RuleTests.test_seal_rules) (defect='extra_field')`; `test_seal_rules (tests_durable.test_rules.RuleTests.test_seal_rules) (defect='missing_tip')` |
| 15 | SE-3 | the sealed registry is not checked with R1a registry_schema | paper01_durable/seals.py:37 | `test_seal_rules (tests_durable.test_rules.RuleTests.test_seal_rules) (defect='bad_registry')` |
| 16 | LE-1 | admission accepts what R1a check_identity accepts instead of only templates() entries | paper01_durable/ledger.py:43 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A17')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A18')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A19')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A20')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A21')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A22')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A52')` |
| 17 | LE-2 | the X_D consumption key carries the bound set instead of "X_D" | paper01_durable/ledger.py:186 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A13')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A33')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A34')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A39')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A68')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A73')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A74')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A87')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K34')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K36')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K38')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K45')`; `test_e2e (tests_durable.test_vectors.VectorTests.test_e2e)`; `test_manifest_close_sequence (tests_durable.test_replay_repairs.ReplayRepairTests.test_manifest_close_sequence)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=19, field='d_outcome_seq')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=26, field='generation')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=26, field='outcome')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='funding', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='funding', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_dispatch_seq', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_dispatch_seq', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_failure_seq', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_failure_seq', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='signing', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='signing', value=True)`; `test_owned_inputs (tests_durable.test_live_repairs.LiveRepairTests.test_owned_inputs)` |
| 18 | LE-3 | an exact template's triple is derived as a selection triple | paper01_durable/ledger.py:149 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A13')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A27')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A32')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A33')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A34')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A35')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A39')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A40')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A43')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A44')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A65')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A66')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A67')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A68')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A73')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A74')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A75')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A87')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K34')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K36')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K38')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K45')`; `test_e2e (tests_durable.test_vectors.VectorTests.test_e2e)`; `test_manifest_close_sequence (tests_durable.test_replay_repairs.ReplayRepairTests.test_manifest_close_sequence)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=19, field='d_outcome_seq')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=26, field='generation')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=26, field='outcome')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='funding', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='funding', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_dispatch_seq', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_dispatch_seq', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_failure_seq', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_failure_seq', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='signing', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='signing', value=True)`; `test_owned_inputs (tests_durable.test_live_repairs.LiveRepairTests.test_owned_inputs)` |
| 19 | LE-4 | the consumed-triple check of begin_funding is skipped | paper01_durable/ledger.py:187 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A33')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A34')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A39')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A87')`; `test_catalogue_and_triple_consumption (tests_durable.test_rules.RuleTests.test_catalogue_and_triple_consumption)`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K34')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K36')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K38')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K45')`; `test_e2e (tests_durable.test_vectors.VectorTests.test_e2e)`; `test_manifest_close_sequence (tests_durable.test_replay_repairs.ReplayRepairTests.test_manifest_close_sequence)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='funding', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='funding', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_dispatch_seq', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_dispatch_seq', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_failure_seq', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_failure_seq', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='signing', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='signing', value=True)` |
| 20 | LE-5 | the IN_FLIGHT refusal is skipped, so an alias is written while the other attempt is in flight | paper01_durable/ledger.py:163 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A33')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A43')` |
| 21 | LE-6 | a signing_call method is accepted by begin_read | paper01_durable/ledger.py:175 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A01')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A02')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A03')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A04')`; `test_final_state_and_refusal_clock (tests_durable.test_live_repairs.LiveRepairTests.test_final_state_and_refusal_clock) (backwards=False)`; `test_final_state_and_refusal_clock (tests_durable.test_live_repairs.LiveRepairTests.test_final_state_and_refusal_clock) (backwards=True)`; `test_refused_lower_clock_baseline (tests_durable.test_live_repairs.LiveRepairTests.test_refused_lower_clock_baseline) (last=120)`; `test_refused_lower_clock_baseline (tests_durable.test_live_repairs.LiveRepairTests.test_refused_lower_clock_baseline) (last=60)` |
| 22 | LE-7 | the funding cap is 33 | paper01_durable/ledger.py:191 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A88')` |
| 23 | LE-8 | the signing cap is 5 | paper01_durable/ledger.py:268 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A89')` |
| 24 | LE-9 | begin_signing_call accepts an index already begun | paper01_durable/ledger.py:283 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A77')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A78')`; `test_procedures (tests_durable.test_procedures.ProcedureTests.test_procedures) (id='P6')` |
| 25 | LE-10 | the input_hash of signing call 3 is not compared with call 2's output | paper01_durable/ledger.py:291 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A82')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A83')` |
| 26 | LE-11 | begin_signing does not compare start with the ACCEPT hash | paper01_durable/ledger.py:266 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A74')` |
| 27 | LE-12 | record_terminal accepts INELIGIBLE for a slot | paper01_durable/ledger.py:395 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A50')` |
| 28 | LE-13 | a reason outside the vocabulary is accepted | paper01_durable/ledger.py:210 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A45')`; `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A46')` |
| 29 | LE-14 | record_accept does not compare the psbt hash with the OUTCOME's output_hash | paper01_durable/ledger.py:246 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A65')` |
| 30 | LE-15 | complete() accepts an attempt that already has an OUTCOME | paper01_durable/ledger.py:299 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A54')` |
| 31 | LE-16 | begin_funding does not require the context seal | paper01_durable/ledger.py:185 | `test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A24')` |
| 32 | CL-1 | a wall reading below the previous one is accepted | paper01_durable/clock.py:70 | `test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C03')`; `test_final_state_and_refusal_clock (tests_durable.test_live_repairs.LiveRepairTests.test_final_state_and_refusal_clock) (backwards=True)`; `test_intent_after_stop_no_recovery (tests_durable.test_rules.RuleTests.test_intent_after_stop_no_recovery)`; `test_recorded_clock (tests_durable.test_replay_repairs.ReplayRepairTests.test_recorded_clock) (defect='wall')`; `test_stop_from_clock (tests_durable.test_clock.ClockTests.test_stop_from_clock) (reason='CLOCK_FAILURE')` |
| 33 | CL-2 | a drift one nanosecond above the tolerance is accepted | paper01_durable/clock.py:53 | `test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C06')`; `test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C07')`; `test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C25')`; `test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C29')`; `test_recorded_clock (tests_durable.test_replay_repairs.ReplayRepairTests.test_recorded_clock) (defect='drift')` |
| 34 | CL-3 | a tip age of exactly one day is accepted | paper01_durable/clock.py:57 | `test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C09')`; `test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C28')`; `test_recorded_clock (tests_durable.test_replay_repairs.ReplayRepairTests.test_recorded_clock) (defect='tip')` |
| 35 | CL-4 | begin_signing reserves one signing_call instead of four | paper01_durable/clock.py:60 | `test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C23')` |
| 36 | CL-5 | complete() is refused by a clock failure instead of recording the OUTCOME and then stopping | paper01_durable/ledger.py:426 | `test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C27')`; `test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C28')`; `test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C29')` |
| 37 | CL-6 | close() is refused by the deadline | paper01_durable/clock.py:56 | `test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C24')` |
| 38 | RE-1 | OPEN_INCOMPLETE is returned without validating the creation prefix | paper01_durable/recovery.py:19 | `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K12')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K13')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K14')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K15')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K16')` |
| 39 | RE-2 | recovery skips a damaged frame instead of reporting INTEGRITY_FAILURE | paper01_durable/recovery.py:299 | `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K18')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K20')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K21')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K22')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K23')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K24')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K25')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K35')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K37')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K40')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K41')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K42')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K43')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K51')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K53')`; `test_dispatch_and_reserve_failure (tests_durable.test_io_repairs.IORepairTests.test_dispatch_and_reserve_failure) (target='dispatch.log')`; `test_dispatch_and_reserve_failure (tests_durable.test_io_repairs.IORepairTests.test_dispatch_and_reserve_failure) (target='failure.reserve')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='close_frame')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='frame')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='manifest_frame')`; `test_malformed_bodies (tests_durable.test_replay_repairs.ReplayRepairTests.test_malformed_bodies) (field='type', value=[], end=1)`; `test_malformed_bodies (tests_durable.test_replay_repairs.ReplayRepairTests.test_malformed_bodies) (field='type', value={}, end=1)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=13, field='ref')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=17, field='counter')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=19, field='d_outcome_seq')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=2, field='attempt')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=26, field='generation')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=26, field='outcome')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=4, field='counter')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=5, field='index')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (end=5, field='parent')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='funding', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='funding', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_dispatch_seq', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_dispatch_seq', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_failure_seq', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_failure_seq', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='signing', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='signing', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='RECOVERY', field='attempts_unresolved')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='RECOVERY', field='orphans')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='RECOVERY', field='signing_incomplete')`; `test_outcome_metadata (tests_durable.test_replay_repairs.ReplayRepairTests.test_outcome_metadata) (defect='size_bool')`; `test_outcome_metadata (tests_durable.test_replay_repairs.ReplayRepairTests.test_outcome_metadata) (defect='size_negative')`; `test_outcome_metadata (tests_durable.test_replay_repairs.ReplayRepairTests.test_outcome_metadata) (defect='size_string')`; `test_stop_and_closed_states (tests_durable.test_rules.RuleTests.test_stop_and_closed_states)`; `test_zero_close_counters_and_stop_reference (tests_durable.test_replay_repairs.ReplayRepairTests.test_zero_close_counters_and_stop_reference)`; `test_zero_close_counters_and_stop_reference (tests_durable.test_replay_repairs.ReplayRepairTests.test_zero_close_counters_and_stop_reference) (field='funding')`; `test_zero_close_counters_and_stop_reference (tests_durable.test_replay_repairs.ReplayRepairTests.test_zero_close_counters_and_stop_reference) (field='last_dispatch_seq')`; `test_zero_close_counters_and_stop_reference (tests_durable.test_replay_repairs.ReplayRepairTests.test_zero_close_counters_and_stop_reference) (field='signing')` |
| 40 | RE-3 | recovery does not recompute the X_D binding | paper01_durable/recovery.py:124 | `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K46')`; `test_malformed_bodies (tests_durable.test_replay_repairs.ReplayRepairTests.test_malformed_bodies) (field='template', value=[], end=17)` |
| 41 | RE-4 | an INTENT without OUTCOME is reported with a state other than DERIVED_UNRESOLVED | paper01_durable/recovery.py:33 | `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K30')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K31')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K39')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='intent')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='payload')`; `test_many_unresolved (tests_durable.test_rules.RuleTests.test_many_unresolved)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='RECOVERY', field='attempts_unresolved')`; `test_owned_inputs (tests_durable.test_live_repairs.LiveRepairTests.test_owned_inputs)` |
| 42 | RE-5 | an unreferenced payload is not listed as an orphan | paper01_durable/recovery.py:43 | `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K31')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K34')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='manifest')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='payload')`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='RECOVERY', field='orphans')`; `test_payload_collision_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_collision_completion) (mode='collision')`; `test_payload_stop_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_stop_completion) (fault='fsync')`; `test_payload_stop_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_stop_completion) (fault='identity')`; `test_payload_stop_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_stop_completion) (fault='partial')` |
| 43 | RE-6 | a repeated recovery appends a RECOVERY with the same digest | paper01_durable/recovery.py:328 | `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K39')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='intent')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='manifest')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='outcome')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='payload')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='signing')`; `test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='write')`; `test_many_unresolved (tests_durable.test_rules.RuleTests.test_many_unresolved)` |
| 44 | RE-7 | a frame after CLOSE is accepted by recovery | paper01_durable/recovery.py:92 | `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K45')` |
| 45 | RE-8 | the manifest lists itself among its payloads | paper01_durable/ledger.py:329 | `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K36')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K38')`; `test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K45')`; `test_e2e (tests_durable.test_vectors.VectorTests.test_e2e)`; `test_manifest_close_sequence (tests_durable.test_replay_repairs.ReplayRepairTests.test_manifest_close_sequence)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='funding', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='funding', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_dispatch_seq', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_dispatch_seq', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_failure_seq', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='last_failure_seq', value=True)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='signing', value=False)`; `test_numeric_replay_fields (tests_durable.test_replay_repairs.ReplayRepairTests.test_numeric_replay_fields) (kind='CLOSE', field='signing', value=True)`; `test_zero_close_counters_and_stop_reference (tests_durable.test_replay_repairs.ReplayRepairTests.test_zero_close_counters_and_stop_reference) (field='funding')`; `test_zero_close_counters_and_stop_reference (tests_durable.test_replay_repairs.ReplayRepairTests.test_zero_close_counters_and_stop_reference) (field='last_dispatch_seq')`; `test_zero_close_counters_and_stop_reference (tests_durable.test_replay_repairs.ReplayRepairTests.test_zero_close_counters_and_stop_reference) (field='signing')` |
| 46 | RE-9 | an INTENT after STOP is accepted by recovery | paper01_durable/recovery.py:96 | `test_intent_after_stop_no_recovery (tests_durable.test_rules.RuleTests.test_intent_after_stop_no_recovery)` |
| 47 | AS-1 | a package module calls a forbidden os attribute (os.unlink) | paper01_durable/store.py:4 | `test_ast_rules (tests_durable.test_rules.RuleTests.test_ast_rules) (module='store.py')` |

### Changes and failure excerpts

#### 1. ST-1

paper01_durable/store.py:110

~~~diff
-        flags = os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
+        flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW
~~~

~~~text
FAIL: test_payload_collision_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_collision_completion) (mode='collision')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_io_repairs.py", line 259, in test_payload_collision_completion
    self.assertIsNone(b['name'])
AssertionError: 'private/out-2.json' is not None
~~~

#### 2. ST-2

paper01_durable/store.py:120

~~~diff
-        for name in ('', parent):
+        for name in ():
~~~

~~~text
FAIL: test_payload_collision_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_collision_completion) (mode='unsafe_journal')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_io_repairs.py", line 239, in test_payload_collision_completion
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 3. ST-3

paper01_durable/store.py:149

~~~diff
-        if self.committed + self.held_budget + needed > LIMIT:
+        if self.committed + self.held_budget + needed > LIMIT + 1:
~~~

~~~text
FAIL: test_capacity_vectors (tests_durable.test_store.StoreTests.test_capacity_vectors) (section='admission', id=2)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_store.py", line 102, in test_capacity_vectors
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 4. ST-4

paper01_durable/store.py:79

~~~diff
-            self.committed = sum(charge(fs.fstat(fd)) for fd in self.fds.values())
+            self.committed = sum(charge(fs.fstat(fd)) for key, fd in self.fds.items() if key not in SIZES)
~~~

~~~text
FAIL: test_capacity_vectors (tests_durable.test_store.StoreTests.test_capacity_vectors)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_store.py", line 83, in test_capacity_vectors
    self.assertGreaterEqual(store.committed, sum(SIZES.values()))
AssertionError: 4214 not greater than or equal to 16777216
~~~

#### 5. ST-5

paper01_durable/store.py:169

~~~diff
-        if len(data) > PAYLOAD_MAX:
+        if len(data) > PAYLOAD_MAX + 1:
~~~

~~~text
FAIL: test_capacity_vectors (tests_durable.test_store.StoreTests.test_capacity_vectors) (section='payload_size', id=1)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_store.py", line 119, in test_capacity_vectors
    self.assertEqual((Path(d)/('private/out-%s.json' % out)).exists(), row['expect'] == 'admitted')
AssertionError: True != False
~~~

#### 6. ST-6

paper01_durable/store.py:190

~~~diff
-            if actual > reserve:
+            if actual > reserve + 1:
~~~

~~~text
FAIL: test_capacity_vectors (tests_durable.test_store.StoreTests.test_capacity_vectors) (section='allocation', id=1)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_store.py", line 133, in test_capacity_vectors
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 7. ST-7

paper01_durable/store.py:214

~~~diff
-        self._payload(fields['name'], data, owner); return self._append(fields, content, owner)
+        result = self._append(fields, content, owner); self._payload(fields['name'], data, owner); return result
~~~

~~~text
FAIL: test_procedures (tests_durable.test_procedures.ProcedureTests.test_procedures) (id='P3')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_procedures.py", line 118, in test_procedures
    self.seal_race()
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_procedures.py", line 151, in seal_race
    self.assertNotIn(('context_registry', 'S1-c10'), store.seals)
AssertionError: ('context_registry', 'S1-c10') unexpectedly found in {('context_registry', 'S1-c10'): ({'registry': {'addresses': [{'address': 'bcrt1qzzqa8rgqxs6hfxul3wrpku6d6nr2z4xl6yr3aj', 'owner': 'S1', 'purpose': 'state_receipt', 'script_hex': '00141081d38d003435749b9f8b861b734dd4c6a154df'}, {'address': 'bcrt1qea2mcly66gkphxznmtrtjen58un5awv5hn5l9g', 'owner': 'S1', 'purpose': 'state_receipt', 'script_hex': '0014cf55bc7c9ad22c1b9853dac6b966743f274eb994'}, {'address': 'bcrt1q8umdmff9f2rlrpeatrsqutvcp7mwuhxrmq4unq', 'owner': 'S1', 'purpose': 'state_receipt', 'script_hex': '00143f36dda5254a87f1873d58e00e2d980fb6ee5cc3'}, {'address': 'bcrt1qa98lhngkyx8veq6zsqmw8dta2p36rh0xudv5xx', 'owner': 'S1', 'purpose': 'state_receipt', 'script_hex': '0014e94ffbcd16218ecc83428036e3b57d5063a1dde6'}, {'address': 'bcrt1q5pny08se7j50x0vh7nue56eq38nuxdf8lu0tyc', 'owner': 'external', 'purpose': 'recipient', 'script_hex': '0014a066479e19f4a8f33d97f4f99a6b2089e7c33527'}, {'address': 'bcrt1qearhuqyyv7zj2g4edwxfwpyt254u528n92882l', 'owner': 'S1', 'purpose': 'change', 'script_hex': '0014cf477e008467852522b96b8c97048b552bca28f3'}], 'context': 'S1-c10', 'effective_settings': {'ancestor_count': 1000, 'ancestor_size': 1000, 'avoid_partial_spends': False, 'avoid_reuse': False, 'consolidation': 10000, 'descendant_count': 1000, 'descendant_size': 1000, 'discard': 1000, 'dust': 1000, 'long_term': 10000, 'mempool_minimum': 1000, 'relay': 1000}, 'history': [{'blockhash': '8858639d95e4bd75f1af3bccc3ba99d982e4d871c0448bfd0e7ad8de6f84e0bf', 'height': 1, 'position': 0, 'txid': 'ee4fbbe6d74531260b87a9df1d29160ece6302969265a305e63c65932a7fdd06'}, {'blockhash': 'd8cdc92653bd53ac557efba484184e607ae8b9dc7d82582b0f13a8ae8151a9e9', 'height': 102, 'position': 1, 'txid': '6c89431108c19014a412e8b0e85bf994d9ce06f135c3d69b2f4ff80c6b37494c'}], 'intents': [{'amount_sats': 10000, 'change_address': 'bcrt1qearhuqyyv7zj2g4edwxfwpyt254u528n92882l', 'change_position': 0, 'intent_id': 'I1', 'recipient_address': 'bcrt1q5pny08se7j50x0vh7nue56eq38nuxdf8lu0tyc'}], 'mempool_size': 0, 'outpoints': [{'coinbase': False, 'confirmations': 1, 'locked': False, 'logical': 'u1', 'origin_height': 102, 'reserved': False, 'safe': True, 'script_hex': '00141081d38d003435749b9f8b861b734dd4c6a154df', 'solvable': True, 'txid': '6c89431108c19014a412e8b0e85bf994d9ce06f135c3d69b2f4ff80c6b37494c', 'value_sats': 10110, 'vout': 0}, {'coinbase': False, 'confirmations': 1, 'locked': False, 'logical': 'u2', 'origin_height': 102, 'reserved': False, 'safe': True, 'script_hex': '0014cf55bc7c9ad22c1b9853dac6b966743f274eb994', 'solvable': True, 'txid': '6c89431108c19014a412e8b0e85bf994d9ce06f135c3d69b2f4ff80c6b37494c', 'value_sats': 3450, 'vout': 1}, {'coinbase': False, 'confirmations': 1, 'locked': False, 'logical': 'u3', 'origin_height': 102, 'reserved': False, 'safe': True, 'script_hex': '00143f36dda5254a87f1873d58e00e2d980fb6ee5cc3', 'solvable': True, 'txid': '6c89431108c19014a412e8b0e85bf994d9ce06f135c3d69b2f4ff80c6b37494c', 'value_sats': 3450, 'vout': 2}, {'coinbase': False, 'confirmations': 1, 'locked': False, 'logical': 'u4', 'origin_height': 102, 'reserved': False, 'safe': True, 'script_hex': '0014e94ffbcd16218ecc83428036e3b57d5063a1dde6', 'solvable': True, 'txid': '6c89431108c19014a412e8b0e85bf994d9ce06f135c3d69b2f4ff80c6b37494c', 'value_sats': 3450, 'vout': 3}], 'tip': {'hash': 'd8cdc92653bd53ac557efba484184e607ae8b9dc7d82582b0f13a8ae8151a9e9', 'height': 102}, 'wallet_flags': {'avoid_reuse': False, 'descriptors': True, 'external_signer': False, 'private_keys_enabled': True}}, 'tip_time': 1793999400}, 'dc79a9de2fdc5804bb8e526994714b907bf5465862a997a44c856e3ea2e3cdba')}
~~~

#### 8. ST-8

paper01_durable/store.py:161

~~~diff
-        room = (10 if signing else 2) * MAX_FRAME
+        room = (9 if signing else 2) * MAX_FRAME
~~~

~~~text
FAIL: test_procedures (tests_durable.test_procedures.ProcedureTests.test_procedures) (id='P4')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_procedures.py", line 120, in test_procedures
    self.capacity_procedure(row['id'])
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_procedures.py", line 190, in capacity_procedure
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 9. JO-1

paper01_durable/journal.py:63

~~~diff
-    hashed = hashlib.sha256(previous + raw).digest()
+    hashed = hashlib.sha256(raw).digest()
~~~

~~~text
ERROR: test_persistence_order (tests_durable.test_io_repairs.IORepairTests.test_persistence_order)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_io_repairs.py", line 217, in test_persistence_order
    self.assertIsNotNone(report['appended'])
                         ~~~~~~^^^^^^^^^^^^
KeyError: 'appended'
~~~

#### 10. JO-2

paper01_durable/journal.py:79

~~~diff
-        if not 1 <= n <= MAX_BODY: return rows, offset, offset
+        if n == 0: return rows, offset + 40, None
~~~

~~~text
FAIL: test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='frame')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_kills.py", line 35, in test_kill_cuts
    self.assertEqual(report['status'], status)
AssertionError: 'RECOVERED' != 'INTEGRITY_FAILURE'
- RECOVERED
+ INTEGRITY_FAILURE
~~~

#### 11. JO-3

paper01_durable/journal.py:73

~~~diff
-            if any(remaining):
+            if False:
~~~

~~~text
ERROR: test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K51')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_vectors.py", line 127, in test_cuts
    actual = recover(str(root))
             ^^^^^^^^^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_durable/recovery.py", line 345, in recover
    raise Refused('INTEGRITY_FAILURE')
paper01_durable.common.Refused: INTEGRITY_FAILURE
~~~

#### 12. JO-4

paper01_durable/journal.py:43

~~~diff
-    if type(kind) is not str or kind not in FIELDS: raise Refused('INTEGRITY_FAILURE')
+    if type(kind) is not str or kind not in FIELDS: return
~~~

~~~text
ERROR: test_malformed_bodies (tests_durable.test_replay_repairs.ReplayRepairTests.test_malformed_bodies) (field='type', value=[], end=1)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_replay_repairs.py", line 177, in test_malformed_bodies
    self.check_history(bodies, end)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_replay_repairs.py", line 60, in check_history
    report = recover(d)
             ^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_durable/recovery.py", line 305, in recover
    if body['seq'] in seen or ((body['type'] in FAILURE_TYPES) != (name == 'failure.reserve')):
                                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
TypeError: unhashable type: 'list'
~~~

#### 13. SE-1

paper01_durable/ledger.py:401

~~~diff
-            if (kind, key) in self.seals:
+            if False:
~~~

~~~text
FAIL: test_seal_rules (tests_durable.test_rules.RuleTests.test_seal_rules)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_rules.py", line 78, in test_seal_rules
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 14. SE-2

paper01_durable/seals.py:29

~~~diff
-        _registry_payload(content)
+        content = dict(content, tip_time=content.get('tip_time', 1))
~~~

~~~text
FAIL: test_seal_rules (tests_durable.test_rules.RuleTests.test_seal_rules) (defect='missing_tip')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_rules.py", line 67, in test_seal_rules
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 15. SE-3

paper01_durable/seals.py:37

~~~diff
-            registry_schema(Registry.from_dict(content['registry']))
+            pass
~~~

~~~text
FAIL: test_seal_rules (tests_durable.test_rules.RuleTests.test_seal_rules) (defect='bad_registry')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_rules.py", line 67, in test_seal_rules
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 16. LE-1

paper01_durable/ledger.py:43

~~~diff
-    if t not in templates():
+    if check_identity(t) != t:
~~~

~~~text
ERROR: test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A18')
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_durable/ledger.py", line 122, in _derive
    t = template_value(value)
        ^^^^^^^^^^^^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_durable/ledger.py", line 43, in template_value
    if check_identity(t) != t:
       ^^^^^^^^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_runtime/catalogue.py", line 129, in check_identity
    raise Refusal('catalogue')
paper01_runtime.records.Refusal: catalogue
~~~

#### 17. LE-2

paper01_durable/ledger.py:186

~~~diff
-        key = snapshot(template)
+        key = template_dict(t)
~~~

~~~text
ERROR: test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A13')
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_durable/ledger.py", line 373, in begin_funding
    b = self._funding(template, d_outcome_seq)
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_durable/ledger.py", line 187, in _funding
    ref = self._consumption(key, triple)
          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_durable/ledger.py", line 156, in _consumption
    raise Refused('CONSUMED')
paper01_durable.common.Refused: CONSUMED
~~~

#### 18. LE-3

paper01_durable/ledger.py:149

~~~diff
-                triple = list(lookup('construction', construction_key(registry, t)))
+                triple = list(lookup('selection', selection_key(registry, t)))
~~~

~~~text
ERROR: test_owned_inputs (tests_durable.test_live_repairs.LiveRepairTests.test_owned_inputs)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_live_repairs.py", line 31, in test_owned_inputs
    self.assertEqual(store.intents[seq]['bound_set'], original)
                     ~~~~~~~~~~~~~^^^^^
KeyError: 19
~~~

#### 19. LE-4

paper01_durable/ledger.py:187

~~~diff
-        ref = self._consumption(key, triple)
+        ref = self._consumption(key, triple) if token(key) in self.keys else None
~~~

~~~text
ERROR: test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A87')
                               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/helpers.py", line 68, in replay_to
    dispatcher.step(store, step)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/helpers.py", line 55, in step
    result = getattr(store, op)(**arguments(step['args']))
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_durable/ledger.py", line 478, in close
    raise Refused('IN_FLIGHT')
paper01_durable.common.Refused: IN_FLIGHT
~~~

#### 20. LE-5

paper01_durable/ledger.py:163

~~~diff
-            raise Refused('IN_FLIGHT')
+            return other
~~~

~~~text
FAIL: test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A33')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_vectors.py", line 96, in test_admission
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 21. LE-6

paper01_durable/ledger.py:175

~~~diff
-        if method not in READ_METHODS:
+        if method not in READ_METHODS | set(CALL_METHODS):
~~~

~~~text
FAIL: test_final_state_and_refusal_clock (tests_durable.test_live_repairs.LiveRepairTests.test_final_state_and_refusal_clock) (backwards=False)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_live_repairs.py", line 174, in test_final_state_and_refusal_clock
    self.refused('METHOD_CLASS', lambda: store.begin_read('preparation', None, 'walletprocesspsbt', '1'*64))
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_live_repairs.py", line 13, in refused
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 22. LE-7

paper01_durable/ledger.py:191

~~~diff
-        if self.counters['funding'] >= 32:
+        if self.counters['funding'] >= 33:
~~~

~~~text
FAIL: test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A88')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_vectors.py", line 96, in test_admission
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 23. LE-8

paper01_durable/ledger.py:268

~~~diff
-        if self.counters['signing'] >= 4:
+        if self.counters['signing'] >= 5:
~~~

~~~text
FAIL: test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A89')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_vectors.py", line 96, in test_admission
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 24. LE-9

paper01_durable/ledger.py:283

~~~diff
-        if (attempt, index) in self.calls: raise Refused('CONSUMED')
+        if (attempt, index) in self.calls: return self._intent('signing_call', parent['context'], slot=parent['slot'], parent=attempt, index=index, method=method, input_hash=input_hash)
~~~

~~~text
FAIL: test_procedures (tests_durable.test_procedures.ProcedureTests.test_procedures) (id='P6')
First differing element 1:
'admitted'
'refused'

- ['admitted', 'admitted']
?               ^^^^^^

+ ['admitted', 'refused']
?               ^^^^^
~~~

#### 25. LE-10

paper01_durable/ledger.py:291

~~~diff
-        expected = parent['input_hash'] if index == 1 else self.outcomes[self.calls[(attempt, 1 if index == 2 else 2)]]['output_hash']
+        expected = input_hash if index == 3 else parent['input_hash'] if index == 1 else self.outcomes[self.calls[(attempt, 1 if index == 2 else 2)]]['output_hash']
~~~

~~~text
FAIL: test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A82')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_vectors.py", line 96, in test_admission
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 26. LE-11

paper01_durable/ledger.py:266

~~~diff
-        if start != expected:
+        if slot == 'preparation' and start != expected:
~~~

~~~text
FAIL: test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A74')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_vectors.py", line 96, in test_admission
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 27. LE-12

paper01_durable/ledger.py:395

~~~diff
-            return self._append(self._terminal(key, state, reason, d_outcome_seq))
+            return self._append(dict(type='TERMINAL', key=key, triple=None, bound_set=None, state=state, reason=reason, ref=None)) if type(key) is str and state == 'INELIGIBLE' else self._append(self._terminal(key, state, reason, d_outcome_seq))
~~~

~~~text
FAIL: test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A50')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_vectors.py", line 96, in test_admission
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 28. LE-13

paper01_durable/ledger.py:210

~~~diff
-        if reason not in TERMINAL_REASONS[state]:
+        if False:
~~~

~~~text
FAIL: test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A45')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_vectors.py", line 96, in test_admission
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 29. LE-14

paper01_durable/ledger.py:246

~~~diff
-            or psbt_hash != b['output_hash'] or token(triple) in self.accepts
+            or token(triple) in self.accepts
~~~

~~~text
FAIL: test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A65')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_vectors.py", line 96, in test_admission
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 30. LE-15

paper01_durable/ledger.py:299

~~~diff
-        if intent is None or attempt in self.outcomes or intent['kind'] == 'signing':
+        if intent is None or intent['kind'] == 'signing':
~~~

~~~text
FAIL: test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A54')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_vectors.py", line 96, in test_admission
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 31. LE-16

paper01_durable/ledger.py:185

~~~diff
-        t, triple, bound = self._derive(template, d_outcome_seq)
+        t, triple, bound = self._derive(template, d_outcome_seq) if ('context_registry', template_value(template).context) in self.seals else (template_value(template), list(lookup('selection', '0'*64)), None)
~~~

~~~text
FAIL: test_admission (tests_durable.test_vectors.VectorTests.test_admission) (id='A24')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_vectors.py", line 96, in test_admission
    with self.assertRaises(Refused) as caught:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refused not raised
~~~

#### 32. CL-1

paper01_durable/clock.py:70

~~~diff
-        return wall < old_wall or mono < old_mono
+        return mono < old_mono
~~~

~~~text
FAIL: test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C03')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_clock.py", line 30, in test_clock_vectors
    self.assertEqual(reason, expected)
AssertionError: None != 'CLOCK_FAILURE'
~~~

#### 33. CL-2

paper01_durable/clock.py:53

~~~diff
-        if drift > self.record['tolerance_ns']:
+        if drift > self.record['tolerance_ns'] + 1:
~~~

~~~text
FAIL: test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C06')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_clock.py", line 30, in test_clock_vectors
    self.assertEqual(reason, expected)
AssertionError: None != 'CLOCK_FAILURE'
~~~

#### 34. CL-3

paper01_durable/clock.py:57

~~~diff
-        if tip_time is not None and wall - tip_time * 1000000000 >= DAY:
+        if tip_time is not None and wall - tip_time * 1000000000 > DAY:
~~~

~~~text
FAIL: test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C09')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_clock.py", line 30, in test_clock_vectors
    self.assertEqual(reason, expected)
AssertionError: None != 'TIP_AGE'
~~~

#### 35. CL-4

paper01_durable/clock.py:60

~~~diff
-        needed = 4 * reserve['signing_call'] if operation == 'begin_signing' else reserve[{
+        needed = 1 * reserve['signing_call'] if operation == 'begin_signing' else reserve[{
~~~

~~~text
FAIL: test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C23')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_clock.py", line 30, in test_clock_vectors
    self.assertEqual(reason, expected)
AssertionError: None != 'DEADLINE_EXHAUSTED'
~~~

#### 36. CL-5

paper01_durable/ledger.py:426

~~~diff
-            stop = self.guard.check(reading, 'complete', self._context(intent['context'], intent['slot']))
+            self._checked(reading, 'complete', self._context(intent['context'], intent['slot'])); stop = None
~~~

~~~text
ERROR: test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C27')
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_clock.py", line 42, in test_clock_vectors
    seq = store.complete(attempt, 'OK', b'answer')
          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_durable/ledger.py", line 426, in complete
    self._checked(reading, 'complete', self._context(intent['context'], intent['slot'])); stop = None
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_durable/ledger.py", line 350, in _checked
    raise Refused(reason)
paper01_durable.common.Refused: DEADLINE_EXHAUSTED
~~~

#### 37. CL-6

paper01_durable/clock.py:56

~~~diff
-            return None
+            return 'DEADLINE_EXHAUSTED' if self.remaining(reading) < 0 else None
~~~

~~~text
FAIL: test_clock_vectors (tests_durable.test_clock.ClockTests.test_clock_vectors) (id='C24')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_clock.py", line 30, in test_clock_vectors
    self.assertEqual(reason, expected)
AssertionError: 'DEADLINE_EXHAUSTED' != None
~~~

#### 38. RE-1

paper01_durable/recovery.py:19

~~~diff
-    if names != set(PREFIX[:len(names)]):
+    if False:
~~~

~~~text
FAIL: test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K12')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_vectors.py", line 129, in test_cuts
    self.assertEqual(actual['status'], expected['status'])
AssertionError: 'OPEN_INCOMPLETE' != 'INTEGRITY_FAILURE'
- OPEN_INCOMPLETE
+ INTEGRITY_FAILURE
~~~

#### 39. RE-2

paper01_durable/recovery.py:299

~~~diff
-        if damage is not None:
+        if False:
~~~

~~~text
ERROR: test_dispatch_and_reserve_failure (tests_durable.test_io_repairs.IORepairTests.test_dispatch_and_reserve_failure) (target='failure.reserve')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_io_repairs.py", line 138, in test_dispatch_and_reserve_failure
    self.assertEqual(recover(d)['status'], 'INTEGRITY_FAILURE')
                     ^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_durable/recovery.py", line 345, in recover
    raise Refused('INTEGRITY_FAILURE')
paper01_durable.common.Refused: INTEGRITY_FAILURE
~~~

#### 40. RE-3

paper01_durable/recovery.py:124

~~~diff
-        _same(expected, body)
+        _same(dict(expected, bound_set=body['bound_set'], template=body['template'], triple=body['triple']), body)
~~~

~~~text
FAIL: test_malformed_bodies (tests_durable.test_replay_repairs.ReplayRepairTests.test_malformed_bodies) (field='template', value=[], end=17)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_replay_repairs.py", line 177, in test_malformed_bodies
    self.check_history(bodies, end)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_replay_repairs.py", line 64, in check_history
    self.assertEqual(report, dict(status='INTEGRITY_FAILURE', damage=offsets[bad]))
AssertionError: {'status': 'RECOVERED', 'result': {'counters': {'fund[1506 chars]e2'}} != {'status': 'INTEGRITY_FAILURE', 'damage': {'file': 'd[25 chars]273}}
Diff is 2405 characters long. Set self.maxDiff to None to see it.
~~~

#### 41. RE-4

paper01_durable/recovery.py:33

~~~diff
-            state = model.outcomes.get(seq, {}).get('state', 'DERIVED_UNRESOLVED')
+            state = model.outcomes.get(seq, {}).get('state', 'UNRESOLVED')
~~~

~~~text
FAIL: test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='intent')
AssertionError: Lists differ: [[1, 'read', 'UNRESOLVED']] != [[1, 'read', 'DERIVED_UNRESOLVED']]

First differing element 0:
[1, 'read', 'UNRESOLVED']
[1, 'read', 'DERIVED_UNRESOLVED']

- [[1, 'read', 'UNRESOLVED']]
+ [[1, 'read', 'DERIVED_UNRESOLVED']]
?               ++++++++
~~~

#### 42. RE-5

paper01_durable/recovery.py:43

~~~diff
-        orphans=sorted(name for name in files if not name.startswith('journal/') and name not in model.payloads),
+        orphans=[],
~~~

~~~text
FAIL: test_payload_collision_completion (tests_durable.test_io_repairs.IORepairTests.test_payload_collision_completion) (mode='collision')
    self.assertEqual(report['result']['orphans'], ['private/out-2.json'] if mode == 'collision' else [])
AssertionError: Lists differ: [] != ['private/out-2.json']

Second list contains 1 additional elements.
First extra element 0:
'private/out-2.json'

- []
+ ['private/out-2.json']
~~~

#### 43. RE-6

paper01_durable/recovery.py:328

~~~diff
-        if model.state != 'CLOSED' and last_recovery != result_sha256:
+        if model.state != 'CLOSED':
~~~

~~~text
FAIL: test_kill_cuts (tests_durable.test_kills.KillTests.test_kill_cuts) (cut='intent')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_kills.py", line 51, in test_kill_cuts
    self.assertEqual(again, dict(report, appended=None))
AssertionError: {'sta[283 chars]ed': {'file': 'failure.reserve', 'offset': 242[694 chars]1a'}} != {'sta[283 chars]ed': None}
Diff is 1345 characters long. Set self.maxDiff to None to see it.
~~~

#### 44. RE-7

paper01_durable/recovery.py:92

~~~diff
-        if model.state == 'CLOSED':
+        if False:
~~~

~~~text
FAIL: test_cuts (tests_durable.test_vectors.VectorTests.test_cuts) (id='K45')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_vectors.py", line 129, in test_cuts
    self.assertEqual(actual['status'], expected['status'])
AssertionError: 'CLOSED' != 'INTEGRITY_FAILURE'
- CLOSED
+ INTEGRITY_FAILURE
~~~

#### 45. RE-8

paper01_durable/ledger.py:329

~~~diff
-                    payloads=sorted([name, *v] for name, v in self.payloads.items() if name != 'manifest.json'))
+                    payloads=sorted([[name, *v] for name, v in self.payloads.items()] + [['manifest.json', 0, digest(b'')]]))
~~~

~~~text
FAIL: test_manifest_close_sequence (tests_durable.test_replay_repairs.ReplayRepairTests.test_manifest_close_sequence)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_replay_repairs.py", line 134, in test_manifest_close_sequence
    self.check_history(bodies)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_replay_repairs.py", line 62, in check_history
    self.assertIn(report['status'], ('RECOVERED', 'CLOSED'))
AssertionError: 'INTEGRITY_FAILURE' not found in ('RECOVERED', 'CLOSED')
~~~

#### 46. RE-9

paper01_durable/recovery.py:96

~~~diff
-        if model.state == 'STOPPED' and kind not in ('OUTCOME', 'TERMINAL', 'WRITE', 'RECOVERY', 'CLOSE'):
+        if False:
~~~

~~~text
FAIL: test_intent_after_stop_no_recovery (tests_durable.test_rules.RuleTests.test_intent_after_stop_no_recovery)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_rules.py", line 209, in test_intent_after_stop_no_recovery
    self.assertEqual(recover(d), expected)
AssertionError: {'status': 'RECOVERED', 'result': {'counters': {'fund[975 chars]c4'}} != {'status': 'INTEGRITY_FAILURE', 'damage': {'file': 'd[24 chars]283}}
Diff is 1412 characters long. Set self.maxDiff to None to see it.
~~~

#### 47. AS-1

paper01_durable/store.py:4

~~~diff
-import os
+import os; forbidden_unlink = lambda path: os.unlink(path)
~~~

~~~text
FAIL: test_ast_rules (tests_durable.test_rules.RuleTests.test_ast_rules) (module='store.py')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests_durable/test_rules.py", line 36, in test_ast_rules
    self.assertTrue(node.attr in os_ok or node.attr.startswith(('O_', 'SEEK_')), node.attr)
AssertionError: False is not true : unlink
~~~

<!-- seeded-defects end -->

## Closed fix list and regression evidence

Locations are relative to runtime/. These are developer regressions, not an independent approval. Refusals are paired with the corresponding legal controls. Independently hashed illegal histories assert the offending frame's exact offset and unchanged evidence bytes.

| Item | Change (file:line) | Regression evidence |
| --- | --- | --- |
| G1 | paper01_durable/clock.py:42 and :49 retain component-wise maxima in read() and check(), without moving clock checks ahead of semantic gates. | tests_durable/test_live_repairs.py:183, test_refused_lower_clock_baseline: begin at anchor+100, complete at +110, METHOD_CLASS refusal at +50, then +60 gives CLOCK_FAILURE and STOP; +120 is admitted, completed and recovered. Both histories recover without INTEGRITY_FAILURE. Existing test_final_state_and_refusal_clock retains the higher-refused-reading and final-state controls. |
| G2 | paper01_durable/recovery.py:174 rejects fresh pre-attempt TERMINALs while STOP is pending, preserving required signing TERMINALs and crash prefixes. | tests_durable/test_replay_repairs.py:179, test_pending_stop_fresh_terminal: read OUTCOME seq 2 with wall anchor−1 followed by fresh slot TERMINAL seq 3, and a STOP followed by fresh TERMINAL without a signing obligation, are rejected at that TERMINAL. Each prefix alone recovers; removing the clock defect permits the TERMINAL. Existing test_outcome_clock_and_stop preserves completion-generated TERMINAL after STOP. |
| G3 | paper01_durable/journal.py:26 and :39 validate integer/null counters and references, and exact RECOVERY count keys/integer values, before comparisons or lookups. | tests_durable/test_replay_repairs.py:203 and :265, test_numeric_replay_fields and test_zero_close_counters_and_stop_reference: Boolean funding counter at seq 17 and read attempt reference at seq 2 fail at their exact offsets with bytes unchanged, with valid integer controls. Additional counter/parent/index/d_outcome_seq/ref/outcome/generation forms, CLOSE counters/references and all three RECOVERY counts are checked. Empty-run CLOSE counters false vs 0 and last_dispatch_seq true vs 1 isolate numeric aliasing; STOP false vs seq 0 does likewise. The ordinary CLOSE null last_failure_seq remains valid. |
| G4 | paper01_durable/store.py:196 honors defer_stop on a collision; paper01_durable/ledger.py:440 records the completion's absent-payload metadata before STOP; paper01_durable/recovery.py:135 and :152 permit the matching overwrite STOP reason. | tests_durable/test_io_repairs.py:221, test_payload_collision_completion: precreated private/out-2.json remains unchanged; completion records OUTCOME seq 2 with null name, supplied size/hash/state/clock fields, unchanged counters, released hold and retained failed-write reservation charge, followed by durable OVERWRITE_ATTEMPT STOP. Recovery reports the read OK and the existing file orphan. Ordinary success stores the payload; identity-invalid journal fails closed without promising an OUTCOME. Existing test_payload_stop_completion still covers allocation, partial-write, fsync and local identity failures. |
| G5 | tests_durable/test_replay_repairs.py:132 supplies the copied sanitized payload for the intervening WRITE. No implementation change is required for this item. | test_manifest_close_sequence now fails solely on sequencing at the intervening WRITE, with correct size/hash/bytes. Ordinary close recovers CLOSED; manifest WRITE without CLOSE recovers. This corrects the earlier F2 report's unsupported discriminating-coverage claim: the old test could fail on missing payload bytes even on O50; the corrected test isolates the pending manifest WRITE/CLOSE obligation enforced by the retained O51 repair. |
| G6 | paper01_durable/ledger.py:463 checks bytes type before len/hash preflight, retaining the existing clock observation/check order. | tests_durable/test_live_repairs.py:226, test_sanitized_payload_types: str and None receive PAYLOAD_FORM, with no new file/frame/accounting/state change; each clock reading is observed and retained; a following bytes call writes successfully and recovers. |

A failed payload write retains its reservation as charge. The collision OUTCOME's size/hash describe the supplied completion bytes, not the unchanged existing orphan. Fully persisted allocation excess keeps its reference and actual charge. Completion cannot promise an OUTCOME when journal identity, write or fsync safety fails. Replay sees only recorded clock evidence and cannot reconstruct refused calls' unjournalled observations.

The earlier X_D clarification remains implemented: the corresponding automatic D may end by a non-PROPOSAL OUTCOME or applicable pre-attempt TERMINAL before unconsumed X_D gets d_without_proposal with null triple/binding and no funding charge. The existing tests retain absent/in-flight/context/intent/consumption controls. Existing host-field tests independently observe E device/inode/block size and both journals' allocated bytes before fixture substitution and assert reservation minima.

## Scope size

paper01_durable/: 8 Python files, 66023 bytes.

tests_durable/: 12 Python files, 103476 bytes.

Implementation is 1,434 bytes above the 64,589-byte O51 baseline, below the 80,736-byte limit, with the same eight implementation files. Tests have no byte cap under O52. Combined: 20 Python files, 169,499 bytes.

| Test file | Bytes | Growth from O51 |
| --- | ---: | ---: |
| __init__.py | 77 | 0 |
| helpers.py | 4298 | 0 |
| kill_worker.py | 2565 | 0 |
| test_clock.py | 4989 | 0 |
| test_io_repairs.py | 15665 | 3723 |
| test_kills.py | 2943 | 0 |
| test_live_repairs.py | 14491 | 3932 |
| test_procedures.py | 11092 | 0 |
| test_replay_repairs.py | 15386 | 6763 |
| test_rules.py | 11834 | 0 |
| test_store.py | 12754 | 0 |
| test_vectors.py | 7382 | 0 |

## OPEN ITEMS

- Closure REVIEW-2 m-3: replay remains stricter than live after an unwritable STOP or a failed CLOSE. A completion may be recorded after an unrecordable STOP, and live may continue after manifest WRITE/CLOSE failure; replay can reject those histories. This repair does not resolve that deferred lifecycle mismatch.
- Closure REVIEW-2 m-4: deeply nested JSON can escape as RecursionError; normalization remains deferred. Closure m-5: failed OPEN may write STOP before OPEN, giving INTEGRITY_FAILURE instead of OPEN_INCOMPLETE. Closure m-6: O51 changed the package after a passing STEP 3; it reran STEP 3 fully and disclosed that sequence, but its historical authorization interpretation remains deferred. This run does not erase that deviation.
- Closure REVIEW-2 o-1–o-5 remain deferred. Closure REVIEW-1's additional short-write controls are optional and remain deferred. Deferral establishes neither full conformance nor a waiver of a requirement.
- Earlier REVIEW-1 #10 and REVIEW-2 M5: recovery exposes status/damage without the diagnostic valid prefix in its report; the frame reader retains it internally, without repair or reconstruction.
- Earlier REVIEW-2 M6: RECOVERED can be reported when no RECOVERY frame fits, without durable entry into that final state. M7: further malformed-caller normalization remains deferred; some invalid caller shapes may raise type/lookup errors. M8: only gaps required by F1–F11 and G1–G6 are addressed; public budget-refusal no-open assertions and remaining procedure trace assertions stay deferred. M9: e2e compares all frames and the final result, with per-step expect/frames_after assertions still deferred.
- Earlier REVIEW-2 M10–M12: seeded excerpts may contain host-dependent digest fragments, so the generated section is bound to this run and need not match another host byte for byte. The O50 runner post-check withheld packages after finding retained packaging staging directories, and its packaging scan reported the fixture inventory-path/hash finding. O51 again stopped at the same scan finding. The owner has since disposed of that single public digest finding with the narrow scan exception at HEAD; previous staging-directory disposition remains the owner's. The unchanged packaging script must still pass on this result. STEP 6 and packaging outputs for this run belong only in the transcript/final response; the report is frozen from STEP 5.
- Earlier REVIEW-2 O1–O8 remain deferred except for overlaps actually resolved by required fixes: OPEN failure STOP behavior before OPEN; hold rollback after failed INTENT; fuller injected-filesystem AST inspection; recovery descriptor access modes; additional refusal-name documentation; broader-than-rule mutation effects; labelled A88 cap-injection special case; malformed complete() clock handling. The required regressions and refusal-name disclosure resolve only their limited overlaps.
- All contract section 1 limitations remain. Synthetic offline tests establish no isolation, Core or power-loss claim. Allocation is declared, not measured; provisioning must attest a supported allocation envelope and select a supported target rather than the inventory's btrfs E path. Caller-declared parameter/output hashes and selected-set fidelity require R1b-2 validation before operational acceptance or signing. Continuation, lifecycle/preparation/gate records and caller stop reasons remain outside this slice.
- The six rulings and X_D clarification remain subject to the owner's adoption. No independent approval, full-conformance or acceptance claim follows from these developer regressions or the seeded defects. No evidence-store write, registered frozen command, network use, provider call, provisioning, Docker or Bitcoin Core execution is part of this run. Everything remains uncommitted and unstaged for separate review and operator decision.
