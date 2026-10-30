# Paper 01 Stage -1a development instrument

Status: **PAPER01_STAGE_MINUS_1A_SLICE2R9_READY_FOR_REVIEW**. O30 holds the freeze; O31 authorizes pre-freeze slice 2R9: determinate derivation rules in SCHEMA.md and the author extracts, and the code corrections listed there. O32 authorizes the completion of slice 2R9 after its stopped first run, with rules R10 and R11, the amended R6, the grammar correction for declared checkpoint names without the suffix and the 4 MiB transport-header cap. O35 corrects the acceptance of an empty enrollment subset section beside a non-empty one and states the exact unreachable-declaration codes in R7. The reviewed slice-2R8 non-frozen baseline is commit 049bdcd2bdb02b6e4a0c9a6b5e0edb0317f9cba5, tree 5959c06677dc77ea2f9a29fc021b9afbc13ac003. This status line is not changed by a freeze: whether this content is frozen is stated only by the external freeze record. No project freeze, seal, holdout, runtime, Core, Docker, developer network execution or push is authorized by O30–O35. O31 controls the current candidate; only a temporary synthetic freeze clone is permitted for reproduction verification.

[Stage -1 plan](../../docs/research/paper-01-stage-minus-1-plan.md) Part I is APPROVED AS PLAN by operator 2026-10-01 under O13 request 1 only: scope, components, proposed location and scientific/export/cache contracts. O14 accepts request 5 encoding only and authorizes fixture/specification revision and the bounded read-only host probe. O15 approves requests 4 and 6 as design only; request 5 encoding acceptance stands. O16 approves requests 2–3 as design only, with tmpfs inode and swap policy to be pinned in a separate later runtime implementation manifest. Execution remains blocked by unresolved enforcement, provisioning and authorization, not by namespace availability; the operator host probe reports namespace availability. The revised inventory records the O15 design; O16 supplies design approval only, with no configuration or execution authority. [Protocol](../../docs/research/paper-01-experimental-design.md) D1–D20 labels are unchanged; Part II is deferred and not approved; Phase 6 remains NOT_STARTED. There is no selected venue; these are internal scientific specifications, with publication/anonymity reserved to D18.

Review the artifacts in this order:

1. [Observer schema](fixtures/observer_cases/SCHEMA.md) and the twenty-five hand-derived development cases below; held-out cases are deferred to a separate session after observer freeze.
2. [Isolation inventory](spec/isolation_inventory.md), requests 2–3.
3. [RPC allowlist](spec/rpc_allowlist.md), request 4; Core v30.3 static source references and limitations.
4. [Bounded O9 prototype](spec/o9_prototype_cases.md), requests 5–6.
5. [Host capability probe](spec/host_capability_probe.md), sanitized exit codes and unresolved native delegation.
6. [Changed literal register](fixtures/observer_cases/changed_literal_register.md), exhaustive original-fixture old/new values and reasons.
7. [Source evidence](spec/source_evidence.md), reproducible source hashes and reading scope.

| Plan I.2 case | Development JSON |
| --- | --- |
| Known same-owner co-spend | [01](fixtures/observer_cases/01_same_owner_cospend.json) |
| Different owners never co-spent | [02](fixtures/observer_cases/02_separate_owners.json) |
| Two fresh outputs | [03](fixtures/observer_cases/03_two_fresh_outputs.json) |
| Fresh change and reused recipient | [04](fixtures/observer_cases/04_fresh_change_reused_recipient.json) |
| Fresh recipient and reused change | [05](fixtures/observer_cases/05_fresh_recipient_reused_change.json) |
| Change to current input address | [06](fixtures/observer_cases/06_change_to_input_address.json) |
| No change | [07](fixtures/observer_cases/07_no_change.json) |
| Extra owned outputs | [08](fixtures/observer_cases/08_extra_owned_outputs.json) |
| Three outputs, two to one owned address | [09](fixtures/observer_cases/09_three_outputs_two_owned_same_address.json) |
| Delayed change co-spend | [10](fixtures/observer_cases/10_delayed_change_cospend.json) |
| Transitive false merge | [11](fixtures/observer_cases/11_transitive_false_merge.json) |
| Technical/source preparation and multi-output bootstrap | [12](fixtures/observer_cases/12_technical_source_bootstrap.json) |
| Empty/unreachable eligible pairs | [13](fixtures/observer_cases/13_empty_unreachable_pairs.json) |
| No predictions | [14](fixtures/observer_cases/14_no_predictions.json) |
| Saturation | [15](fixtures/observer_cases/15_saturation.json) |
| O14 development 16 same block reuse | [16](fixtures/observer_cases/16_same_block_reuse.json) |
| O14 development 17 same block chained spend | [17](fixtures/observer_cases/17_same_block_chained_spend.json) |
| O14 development 18 macro versus pooled | [18](fixtures/observer_cases/18_macro_versus_pooled.json) |
| O14 development 19 observer baseline exclusions | [19](fixtures/observer_cases/19_observer_baseline_exclusions.json) |
| O14 development 20 script type gate | [20](fixtures/observer_cases/20_script_type_gate.json) |
| O14 development 21 duplicate output address | [21](fixtures/observer_cases/21_duplicate_output_address.json) |
| O14 development 22 zero fresh outputs | [22](fixtures/observer_cases/22_zero_fresh_outputs.json) |
| O14 development 23 distinct input star | [23](fixtures/observer_cases/23_distinct_input_star.json) |
| O14 development 24 noncohort connector | [24](fixtures/observer_cases/24_noncohort_connector.json) |
| O14 development 25 protocol enrollment | [25](fixtures/observer_cases/25_protocol_enrollment.json) |

Expectations were derived by hand from protocol Section 12 and plan I.2, then serialized. No observer implementation generated labels. Sources were read statically; Core was not executed. JSON uses only logical IDs and integer sats, with private truth separate from public graph fields. The offline package uses Python 3.12 standard library only. No dependencies or approved runtime paths were changed. D10 thresholds and the state-bank size are not chosen; no Stage 0 release is claimed.

All original cases 01–15 are explicitly arbitrary-set arithmetic, with no protocol-enrollment claim. Case 25 isolates Section 10 enrollment and reports cohort/full-history B³. All checkpoint views separate public knowledge from declared conceptual cohort singletons and the final observed universe. Successful future prototype completion would be partial; fourteen suites/full matrix/16-input optimum/signing variability remain unverified.

## Offline implementation and validation

[paper01_static](paper01_static/__init__.py) implements typed public exports, transaction-order observers, restricted verified-own-output exports, truth/enrollment validation and exact Fraction metrics. These are application interfaces; they do not protect against malicious same-domain code. No controller or P implementation is added. Public workers accept only PublicExport; oracle workers receive PublicExport and the separate truth-validated VerifiedOwnOutputs list. Evaluator-only completion never enters public observer history.

Use the authoritative O20 commands below from the repository root.

The CLI removes all expectations before computation, compares every supplied expectation afterward (partitions as sets of sets; ordered edge traces exactly), and reports every mismatch at its JSON pointer. The registered conformance command prints canonical JSON to stdout; development evidence is persisted only in the O15 store. Repository acceptance destinations are refused. Each case declares `reporting.b3` and `reporting.named_checkpoints`; these metadata alone select B³ and named checkpoint views. Cases 11, 24 and 25 request cohort/full-history B³; other fixture conformance views explicitly report it as not_computed. The metrics API can compute B³ on any validated evaluation universe. It also reports incremental true/false links, equal actor weights, the component-merge run mean and observer applicability/prediction coverage. C_run is not_applicable for structural fixtures, which supply no obligation/deadline/mempool completion evidence. Additional computed diagnostics have no fixture literal and are identified separately in the conformance report.


## Schema v4 candidate and review boundary

[Schema v4](fixtures/observer_cases/SCHEMA.md) defines separate structural ownership validation and protocol-enrollment certification. `validate_ownership` certifies structural labels only; `validate_truth` additionally checks the separately declared enrollment_manifest for protocol cohorts, including unconditional committed receipts, dedicated confirmed source outpoints, first appearances and declared t_E/T. Reports identify which validation level passed. Bootstrap-only and receipt-only cohorts are supported; empty subset recovery is null with an explicit reason. Reporting metadata and enrollment evidence are evaluator-only and never enter public exports. O17 changes only the 25 fixture schema identities and the case-13 alternate-report namespace; the exact old/new literals are logged. Every graph, truth, enrollment and numerical target is preserved.

The unittest command above executes negative enrollment and harness cases, both subset regressions, complete-report ID renaming, fifteen wrong-implementation mutations and property checks on 240 independently generated graphs (fixed seeds 701000–701239). Generated inputs never call an observer to construct graphs or labels. Development conformance retains the 25 reviewed hand-derived cases; it is not acceptance evidence.

[FREEZE_CANDIDATE_MANIFEST.json](FREEZE_CANDIDATE_MANIFEST.json) records permitted offline inputs, exact commands, interpreter and canonical serialization, and SHA-256 for the protocol/plan, schema/register, all fixtures, every package/test file and this README. It excludes itself and PROGRESS.md. Its status is candidate — not frozen; requires review and operator decision. O17's later holdout procedure is preregistered with sealed author materials and the disabled runner; no holdout is authored here. Observer and any later runtime slice keep disjoint file ownership and the shared versioned public-export contract. Runtime launcher/supervisor/adapters/normalization/cache/journal/deadlines/storage accounting and mocked RPC denial tests need separate later authorization. Part II remains deferred; Phase 6 remains NOT_STARTED.


## O17 rejection and review package

The normative SCHEMA.md is self-contained, with exact recursive object/array/scalar types, bootstrap first appearance at or before both t0 and t_E, t0 before T, retained truth binding and all-label reporting collision checks. Development commentary is isolated in DEVELOPMENT_NOTES.md. Alternate reports use expectations.alternate_cohorts. Observer/metric algorithms are unchanged; their existing API-validation raises now carry the common machine rejection identity, the only changes in those two files. Existing raw-PublicExport refusal tests now assert the ValueError-based controlled rejection API.

The complete offline suite includes the original 64 tests, O17 regressions, 240 arithmetic graphs, 120 independently generated protocol-enrollment graphs, recursive malformed-container mutations, hash-seed determinism (0, 1, random), and small synthetic panel/runner tests. Synthetic records and panels are unittest scaffolding, never approved freezes or blind acceptance evidence.

holdout_author_materials contains protocol_extracts.md (including the complete normative schema with clause provenance), coverage_and_rejection_contract.md and materials_manifest.json. Only copies of those three sealed files may be supplied to a later separately authorized blind session. They are not copied externally now. The fixed brief allocates 24 valid focused, 12 invalid and 6 composite cases with size bounds and independent golden/oracle verification. No real holdout exists.

paper01_static.acceptance requires an explicit external panel, an externally sealed approved freeze record, and an explicit external report path. It verifies the record, pinned commit/checkout hashes, interpreter/stdlib/platform and inventory before evaluation. Its worker repeats the freeze gate. Every case is bounded by a 10-second subprocess timeout; wrong rejection codes, calls before rejection, uncontrolled exceptions, crashes and timeouts fail distinctly. The draft FREEZE_CANDIDATE_MANIFEST.json is deliberately unusable for acceptance: approval, UTC time and freeze identity remain placeholders.

Relocatable commands run from the repository root, under the interpreter pinned by the manifest:

See the authoritative O20 command set below.

No runtime-track spec, launcher, supervisor, adapter, Core, Docker, configuration, provisioning, network or model execution is authorized. paper01_public_export_v1 is immutable; runtime ownership remains disjoint. Part II is deferred and Phase 6 is NOT_STARTED. Stop at READY_FOR_REVIEW; no self-approval.

## O18 pre-freeze hardening

The current rejection contract is v2, with normative payload identities separated from internal Python API identities. Every rejection construction has a literal registered stage/code and an executable test witness. The change register reconciles prior identities, newly bounded-input failures, curated names, API reclassification and unreachable branch retirement. Stage-specific grammar helpers keep those construction identities explicit; dispatch wrappers perform no exception recoding. The v4 development fixture identities, all 25 JSON bytes, public-export v1 and the observer/metric algorithms remain unchanged.

Input limits, entry envelopes, field-specific nullability and full escaped JSON pointers are preregistered in SCHEMA.md. Manifest membership is validated before slot/truth dereference. Earlier-stage validation completes before later stages. Deterministic pairwise development mutants exercise precedence; fixed-seed adversarial development mutations cover the six entry points. These checks are development evidence and do not extend the blind panel or establish arbitrary-input robustness.

The acceptance inventory is paper01_sealed_panel_v2. A separate coverage contract requires the existing 24 focused / 6 composite / 12 invalid allocation, exact family membership and mandatory golden paths. Golden annotations exactly equal the payload transaction-ID set. Every panel input is read once, hashed, and the verified bytes are passed to workers. Stage/code gate invalid acceptance; location agreement is diagnostic. The twelve invalid families are invariant classes; the author selects a violation and derives its identity from the normative taxonomy, with no pre-assigned family codes.

The draft freeze candidate preregisters the exact frozen path set and exact external record fields. External records with missing or extra scope hashes or fields refuse. Execution identity gates implementation/version, executable/libpython, Python standard-library sources, native standard-library extensions, system and machine. Platform text and kernel release are diagnostic only. Workers use exactly -s -S -B -P, without -I or -E, with a fresh environment containing only PATH, LANG, LC_ALL, PYTHONHASHSEED=0, PYTHONDONTWRITEBYTECODE=1 and PYTHONNOUSERSITE=1. Startup verifies no_site/no_user_site/safe_path/dont_write_bytecode=1 and effective hash_randomization=0, the exact declared PYTHON variables, no site/sitecustomize modules, and exact standard-library/native-extension/instrument paths. Loaded-module audits run before and after evaluation; -S prevents host .pth processing. Every control/audit failure is a distinct worker_integrity_failure. The external record records relocatable root identities; each worker reports its actual resolved sys.path.

Development evidence and the file-level hash inventory are in the append-only project PROGRESS.md entry and historical slice-2R3 evidence (superseded by the O20 durable evidence below). FREEZE_CANDIDATE_MANIFEST.json remains draft with approval, timestamp and normal-freeze commit/tree placeholders. A separate operator decision is required for freeze or any blind authoring. No fixture field was left permissive because its existing bytes conflicted with the normative nullability rules. Optional typed diagnostic selections remain permitted under their existing schema grammar.


## O19 final pre-freeze corrections

The transport is a four-byte big-endian header length, strict JSON header (4 MiB cap, equal to the worker's strict-JSON parse bound) and raw declared-length payload (8 MiB panel-file cap). It carries oversized normative inputs to json_input/INPUT_SIZE and reports transport_failure separately. Panel files above 8 MiB fail integrity verification. Invalid-family sets are disjoint and semantic with a dispatch witness for every permitted pair. Mandatory target arrays denote exact sets, with duplicates refused. The author brief discloses all registered entry points, identity sets, counts, target sets, composite unions, pointer rules and byte caps. Freeze verification reads scope and required fields with git show from the frozen commit. SCHEMA.md has one bounded-input section. No protected observer/metric/fixture bytes or numerical semantics change.

For freeze commands, use the same enforced flags and declared environment as the worker, registering the instrument path explicitly (safe_path removes implicit current-directory imports):

See the authoritative O20 command set below.

This command remains a refusal unless a separate approved frozen record exists. Development unittest discovery uses the same flags/environment and explicit instrument path.


## O20 authoritative commands and cache audit

These are the exact manifest commands. Tests, conformance, evidence and acceptance share the same startup environment, flags and explicit registered sys.path roots. Acceptance remains unauthorized and refuses draft records.

tests:

```bash
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P -X pycache_prefix=/dev/null/paper01-bootstrap research-instruments/paper01_stage_minus1/run_controlled.py tests
```

conformance:

```bash
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P -X pycache_prefix=/dev/null/paper01-bootstrap research-instruments/paper01_stage_minus1/run_controlled.py conformance
```

evidence:

```bash
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P -X pycache_prefix=/dev/null/paper01-bootstrap research-instruments/paper01_stage_minus1/run_controlled.py evidence --pre-freeze-development
```

holdout_acceptance_after_separate_authorization:

```bash
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P -X pycache_prefix=/dev/null/paper01-bootstrap research-instruments/paper01_stage_minus1/run_controlled.py acceptance --panel /EXTERNAL/SEALED-PANEL --freeze-record /EXTERNAL/APPROVED-RECORD.json --report /EXTERNAL/NEW-ACCEPTANCE.json
```

For reverse discovery order, append `--reverse` to the tests command. `run_controlled.py` uses Python tempfile context managers to create and remove each command’s fresh empty external cache directory. Its own bootstrap prefix is `/dev/null/paper01-bootstrap`: `/dev/null` is a non-directory character device, so no bytecode cache can exist below it. This is the equivalent no-read mechanism for launcher imports, including the standard library. Children and every worker start with `-X pycache_prefix=<fresh empty external directory>` and `-B`. Startup assertions check the prefix and audits require it to remain empty; no loaded module may have an existing spec cache file or bytecode origin. The 10-second case timeout remains unchanged. Workers receive PATH=/usr/bin:/bin independently of the interpreter directory. Every panel frame is checked before any case is evaluated.

Development evidence is content-addressed in `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r9/`, below 256 MiB. Pinned bytes exclude absolute checkout paths and measured timings. `diagnostics.json` retains local execution paths and timing and is explicitly unpinned. Test scratch files are owned per-test and removed; no retained development evidence is under /tmp. Run the declared tests command, then the same command with `--reverse`, then conformance and evidence. Successful test command harnesses persist content-addressed bundles from owned scratch outputs in the O15 store. The evidence command checks both bundles against current frozen-source hashes, records every module’s results, regenerates the prior witness artifacts and checks both unchanged numerical digests. Mutable receipt pointers are explicitly unpinned; their referenced bundles are pinned. Nested regression invocations use explicit recursion guards and do not persist receipts. The regression whole-suite timeout is 900 seconds, separate from the unchanged 10-second per-case timeout.

After a separately authorized freeze, frozen documents are never edited. Later operator decisions are recorded verbatim in PROGRESS.md and in versioned addenda under docs/research/paper-01-addenda/, both outside the frozen scope. Addenda may resolve decisions the frozen documents leave open, but may not change frozen measurement semantics: observers, metrics, public export, the rejection contract or acceptance machinery. Such changes require a new instrument version and fresh blind acceptance. Acceptance runs from a clean checkout of the freeze commit.

## O21 interpreter preservation and restoration

The operator locks both installed packages from now (including the freeze period) through the end of Paper 1 review and reproduction. This is an operator procedure, not an instruction to the development agent to execute package operations. The executable preservation commands are:

```bash
rpm -q python3.12 python3.12-libs
sudo dnf versionlock add python3.12-3.12.14-1.fc44 python3.12-libs-3.12.14-1.fc44
dnf versionlock list
```

Require both installed versions to be 3.12.14-1.fc44 and both versionlocks to appear. The two operator-archived RPMs are registered in interpreter_preservation.archived_rpms with package NEVRA, durable path and SHA-256. The operator preserves these archives and both versionlocks through the end of Paper 1 review and reproduction. Before restoration, verify each archive against its registered SHA-256 and the adjacent SHA256SUMS file.

Verified by the orchestrator 2026-10-04: Fedora Koji signed copies (key 6d9f90a6); rpm -K digests and signatures OK; SHA256HEADER equal to the installed packages; rpm --dump file lists identical; extracted /usr/bin/python3.12 and libpython3.12.so.1.0 match the manifest identity. SHA256SUMS is alongside the RPMs. The operator archives and maintains both RPMs and versionlocks through the end of Paper 1 review and reproduction.

- `python3.12-3.12.14-1.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/python3.12-3.12.14-1.fc44.x86_64.rpm`, SHA-256 `93e6c00596cdb5fb19747d80382a34039ff7bdf64c342175e248f51661d3531c`.
- `python3.12-libs-3.12.14-1.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/python3.12-libs-3.12.14-1.fc44.x86_64.rpm`, SHA-256 `eac23f6d96051e1c41ad72e332e5a58a43590ec6259248b794ef46ced28f8b59`.

If any identity field differs, stop frozen reproduction and retain the differing-field report. On a disposable host, the operator restores both exact packages with `sudo dnf reinstall /home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/python3.12-3.12.14-1.fc44.x86_64.rpm /home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/python3.12-libs-3.12.14-1.fc44.x86_64.rpm` (or `sudo dnf downgrade /home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/python3.12-3.12.14-1.fc44.x86_64.rpm /home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/python3.12-libs-3.12.14-1.fc44.x86_64.rpm` for a newer installed version). Restore the manifest-matching Python-source/native standard library and host system/architecture, reapply the two versionlocks, and rerun the registered tests and conformance commands. Do not edit the interpreter pin to make a mismatch pass. A run counts as frozen reproduction only when every interpreter identity field matches the manifest. Tests and conformance report match/mismatch and differing fields on stderr; tests also retain the comparison in their JSON summary and durable bundle. Evidence refuses a mismatch before reading test receipts or writing anything. Acceptance retains its sealed-record identity enforcement.

## O21 disposable evidence regeneration

Run pre-freeze development evidence only in a disposable checkout, never in the clean checkout used for acceptance. The command rewrites its tracked candidate manifest. Materialize the current review files in a Python `tempfile.TemporaryDirectory`, preserving relative paths, and use a `.git` text file pointing to the repository's read-only Git directory for baseline `git show` reads. Include the complete frozen scope, candidate manifest and both protected review notes. The preregistered test bundles from the source checkout are reusable only when every copied frozen-source byte matches. Run the exact registered evidence command from that disposable repository root, validate its generated manifest pins, then copy only the resulting FREEZE_CANDIDATE_MANIFEST.json back to the pre-freeze review working tree. Remove the disposable directory by exiting the tempfile context. For later frozen reproduction, use a clean checkout of the sealed freeze commit and the external mode below.

`--pre-freeze-development` permits candidate rewriting only at O31 baseline HEAD 049bdcd2bdb02b6e4a0c9a6b5e0edb0317f9cba5 and when both the working and committed candidate manifests are drafts with placeholder approval. Development rewriting without that flag, or after a committed freeze, refuses. Evidence generation is a development operation; acceptance runs only from its separately authorized clean freeze checkout and never invokes evidence. Historical 2r5, 2r6, 2r7 and 2r8 evidence stay untouched. Current development evidence goes only to `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/2r9/`.

## O22 external frozen reproduction

The registered frozen_reproduction command verifies the sealed external record with acceptance.verify_record and requires a clean checkout of its freeze commit with assert_clean_freeze_checkout before any output. Supply a new absolute external destination; destinations inside the repository and existing destinations refuse. Both registered test orders regenerate their bundles in that leaf, then every pinned evidence object is regenerated and compared by exact object set, SHA-256 and size against the candidate read from the sealed commit. No stored evidence object is copied as reproduction evidence. The external leaf also receives unpinned receipts and reproduction.json. The checkout and candidate manifest are never written. This registers a later reproduction procedure; O22 authorizes only synthetic development regressions now.

```bash
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P -X pycache_prefix=/dev/null/paper01-bootstrap research-instruments/paper01_stage_minus1/run_controlled.py evidence --frozen-reproduction --freeze-record /EXTERNAL/APPROVED-RECORD.json --destination /EXTERNAL/NEW-REPRODUCTION
```

## O23 startup evidence, interpreter binding and runtime archives

Both evidence modes capture startup-controls.json through one registered fresh subprocess, with a fixed import sequence (launcher, commands, evidence, startup_snapshot). Its flags, cache controls and normalized module inventory are pinned. The live command and acceptance module audits still run before and after evaluation. Frozen reproduction reports every object-set, SHA-256 and size comparison on stderr and in external evidence-comparisons.json before refusing; reproduction.json includes the complete successful comparison. Acceptance requires the external record, the candidate interpreter pin read from the frozen commit, and the live identity to agree.

Registered startup_controls command:

```bash
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P -X pycache_prefix=/dev/null/paper01-bootstrap research-instruments/paper01_stage_minus1/run_controlled.py startup-controls
```

The runtime dependency set is registered in interpreter_preservation.dependency_rpms. Derivation: RPM requirements of python3.12 and python3.12-libs resolved with rpm --whatprovides on this host; exclude i686 and python3.12-libs itself. python-pip-wheel is required but not installed and therefore not archived. Verified by the orchestrator 2026-10-05: Fedora Koji signed copies (key 6d9f90a6) of the exact installed builds; rpm -K digests and signatures OK; SHA256HEADER equal to the installed packages; rpm --dump file lists identical. SHA256SUMS is alongside the dependency RPMs.

- `bzip2-libs-1.0.8-23.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/bzip2-libs-1.0.8-23.fc44.x86_64.rpm`, SHA-256 `ead652ccea75f1345305c82e97759a360da5e4f46b2f1862a18ebf0f8547d2b9`.
- `expat-2.8.3-1.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/expat-2.8.3-1.fc44.x86_64.rpm`, SHA-256 `e33cc17f17d2b45c7ed2c62eff063737b8d0e0ff8479ed80efcdaf01159d5e25`.
- `gdbm-libs-1.23-11.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/gdbm-libs-1.23-11.fc44.x86_64.rpm`, SHA-256 `3fb13a4e2d4292ef3482732f51de572ded34bdf4c657c2dc4dbafe8d0ba2d4b8`.
- `glibc-2.43-9.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/glibc-2.43-9.fc44.x86_64.rpm`, SHA-256 `594ef5114f0713bdba2a819b70e662e67321755889247ffec2bed31ad6ca4d9f`.
- `libb2-0.98.1-15.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/libb2-0.98.1-15.fc44.x86_64.rpm`, SHA-256 `00566517f36595c3187a19634bd54359197879ce909431cf73a2c71779962e86`.
- `libffi-3.5.2-2.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/libffi-3.5.2-2.fc44.x86_64.rpm`, SHA-256 `a7dae96d30d007140c7dab605df40e55f90ef16f04392dd8ded32fa230c10dd6`.
- `libnsl2-2.0.1-5.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/libnsl2-2.0.1-5.fc44.x86_64.rpm`, SHA-256 `23373b28ffac80ed35b4d39f0e7133c05b9cf72b7e45811ecda1decd3489ad1a`.
- `libtirpc-1.3.8-0.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/libtirpc-1.3.8-0.fc44.x86_64.rpm`, SHA-256 `3a9bb07325da4ca2d3ff3e2a44cd758f5a67c4e8b300ef34e1878e10cdbafa4e`.
- `libuuid-2.41.5-1.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/libuuid-2.41.5-1.fc44.x86_64.rpm`, SHA-256 `766313b4be6b60e5f4ef22346f29aeb2c0b6a4d2d13931733ba7e6111f401c3a`.
- `libxcrypt-4.5.2-3.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/libxcrypt-4.5.2-3.fc44.x86_64.rpm`, SHA-256 `4be1ebfa6079b11d5b4e5119c702df69153788cef8c5b71600482617bdc4ab25`.
- `mpdecimal-4.0.1-3.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/mpdecimal-4.0.1-3.fc44.x86_64.rpm`, SHA-256 `f9495b4a3f05e370f6ad6fea7632c83473d94609fe9f8d508a8696bcecf5ab6f`.
- `ncurses-libs-6.6-1.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/ncurses-libs-6.6-1.fc44.x86_64.rpm`, SHA-256 `d9afd13714bac08fdfbe9b9f5bc5d298497fc1c3fee31fb2e1274ed95ab3d96a`.
- `openssl-libs-3.5.8-1.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/openssl-libs-3.5.8-1.fc44.x86_64.rpm`, SHA-256 `b77403edb99b33c5e9cc5956b84323b6f3dcf26db5c7ca3a194b9c526108b408`.
- `readline-8.3-4.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/readline-8.3-4.fc44.x86_64.rpm`, SHA-256 `d1f99a29cb7d03781bdf69ae8dcc7aebe7fe45205a36f3756bc67bbe26609608`.
- `sqlite-libs-3.51.2-2.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/sqlite-libs-3.51.2-2.fc44.x86_64.rpm`, SHA-256 `c1c6c6cb5258e361068379c9eeef6897e256b3d99a8d65cbb9c3cff29d9bf775`.
- `tzdata-2026c-2.fc44.noarch`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/tzdata-2026c-2.fc44.noarch.rpm`, SHA-256 `ba94cb4a2601ee913801ceee8213614563c2dc7277e941431892e73bc9176ce9`.
- `xz-libs-5.8.2-2.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/xz-libs-5.8.2-2.fc44.x86_64.rpm`, SHA-256 `dfe774d950f79fd04deb36c3ff3863c6b8072a41ba578de1c20d33b8e2c2aa45`.
- `zlib-ng-compat-2.3.3-3.fc44.x86_64`: `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/interpreter/deps/zlib-ng-compat-2.3.3-3.fc44.x86_64.rpm`, SHA-256 `53ee3cd7082b1a34e4901f13079b1840648113c809effb5b78e7725235a7d939`.

If host runtime dependencies changed, restore the pinned interpreter together with these exact archived dependency RPMs after verifying all registered SHA-256 values and SHA256SUMS. Use, for example, a disposable Fedora 44 container or host; supply the interpreter archives and the dependency_rpms paths together to the operator restoration procedure, without obtaining newer dependencies. No container or package operation is authorized in this slice. Rerun the registered tests and conformance after restoration. A run counts as frozen reproduction only when the interpreter identity matches the frozen candidate pin. The archived dependency set preserves installed runtime libraries; the uninstalled python-pip-wheel requirement is recorded and excluded. Never revise the identity pin to accommodate a changed host.

O23 permits a full unmocked reproduction demonstration with a scratch commit and synthetic sealed record in an owned temporary clone only. It grants no project freeze or actual holdout authority. Development evidence and unpinned diagnostics go to the new 2r8 leaf; prior leaves and all RPM archives remain unchanged. Under O31–O35 development evidence is in the 2r9 leaf.

## O31 determinate derivation rules (slice 2R9)

SCHEMA.md and holdout_author_materials/protocol_extracts.md end with the section "Determinate derivation rules" (O30, reviewed in 020, 020b and 020c). It states how every golden target, comparison and controlled rejection is derived, and supersedes conflicting earlier grammar, comparison and precedence statements. The slice-2R9 code corrections are those the section names; tests/test_o30.py holds one regression test per rule and per correction. Compute digest f73f8d89ff76ddb14ca154e2a797d843b7c25b839ec3480812a00b5753128643 and conformance digest 35ea700df8da134b871116a901ac9bde1fe05fb2fe873b0413bde60918add200 differ from 2R8 only through the shared full-history alias null reasons.

O32 completes slice 2R9 after the stopped O31 run. It adds Determinate derivation rules R10 (actor-key sets at the case-contract stage) and R11 (ordinary report objects), amends R6, makes a declared checkpoint name without the `_partitions` suffix an ordinary report object whatever its spelling (code), and raises the worker transport-header cap from 64 KiB to 4 MiB, the strict-JSON bound the worker applies to the header (code). Neither correction changes the compute or conformance digest. The coverage contract states the resulting precedence dependencies.
