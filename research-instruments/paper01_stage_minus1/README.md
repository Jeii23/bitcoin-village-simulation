# Paper 01 Stage -1a development instrument

Status: **PAPER01_STAGE_MINUS_1A_SLICE2R_FREEZE_CANDIDATE_READY_FOR_REVIEW**. O16 accepts the committed slice-2 development baseline only and authorizes prospective schema v3 and offline package fixes/tests. The candidate is not frozen and requires independent review and an operator decision. The 25 corrected cases are development targets; observer freeze, acceptance holdouts and instrument acceptance remain deferred.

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

Run from the project root with Python 3.12 and bytecode writes disabled:

```bash
PYTHONDONTWRITEBYTECODE=1 python3.12 -m unittest discover -s research-instruments/paper01_stage_minus1/tests -t research-instruments/paper01_stage_minus1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=research-instruments/paper01_stage_minus1 python3.12 -m paper01_static --report /tmp/paper01-slice2r-conformance.json
```

The CLI removes all expectations before computation, compares every supplied expectation afterward (partitions as sets of sets; ordered edge traces exactly), and reports every mismatch at its JSON pointer. Reports default to /tmp; repository destinations are refused. Each case declares `reporting.b3` and `reporting.named_checkpoints`; these metadata alone select B³ and named checkpoint views. Cases 11, 24 and 25 request cohort/full-history B³; other fixture conformance views explicitly report it as not_computed. The metrics API can compute B³ on any validated evaluation universe. It also reports incremental true/false links, equal actor weights, the component-merge run mean and observer applicability/prediction coverage. C_run is not_applicable for structural fixtures, which supply no obligation/deadline/mempool completion evidence. Additional computed diagnostics have no fixture literal and are identified separately in the conformance report.


## Schema v3 candidate and review boundary

[Schema v3](fixtures/observer_cases/SCHEMA.md) defines separate structural ownership validation and protocol-enrollment certification. `validate_ownership` certifies structural labels only; `validate_truth` additionally checks the separately declared enrollment_manifest for protocol cohorts, including unconditional committed receipts, dedicated confirmed source outpoints, first appearances and declared t_E/T. Reports identify which validation level passed. Bootstrap-only and receipt-only cohorts are supported; empty subset recovery is null with an explicit reason. Reporting metadata and enrollment evidence are evaluator-only and never enter public exports. No existing graph, truth or metric expectation changed; the 51 schema/metadata additions and replacements are recorded in the changed-literal register.

The unittest command above executes negative enrollment and harness cases, both subset regressions, complete-report ID renaming, fifteen wrong-implementation mutations and property checks on 240 independently generated graphs (fixed seeds 701000–701239). Generated inputs never call an observer to construct graphs or labels. Development conformance retains the 25 reviewed hand-derived cases; it is not acceptance evidence.

[FREEZE_CANDIDATE_MANIFEST.json](FREEZE_CANDIDATE_MANIFEST.json) records permitted offline inputs, exact commands, interpreter and canonical serialization, and SHA-256 for the protocol/plan, schema/register, all fixtures, every package/test file and this README. It excludes itself and PROGRESS.md. Its status is candidate — not frozen; requires review and operator decision. O16's later holdout procedure is adopted in the protocol/plan and schema only; no holdout is authored here. Observer and any later runtime slice keep disjoint file ownership and the shared versioned public-export contract. Runtime launcher/supervisor/adapters/normalization/cache/journal/deadlines/storage accounting and mocked RPC denial tests need separate later authorization. Part II remains deferred; Phase 6 remains NOT_STARTED.
