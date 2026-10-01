# Blind-author coverage, size and rejection-oracle contract

Status: preregistered draft prepared under O18 for review. No freeze or authoring is authorized. Later authoring requires a separate isolated session after operator-approved normal freeze commit. The author receives only protocol_extracts.md (including the entire normative schema), this brief and materials_manifest.json, with their seals. No observer source, development fixtures, test source, test/conformance results, previous holdout outcomes or candidate implementation details are accessible. No file is copied outside the repository now.

## Fixed allocation and focused coverage

The panel contains exactly 42 independently authored logical cases: 24 valid focused, 12 invalid and 6 valid composite. These are allocation requirements, not cases authored here. Independently verify every golden target from graph, ownership and formulas before any evaluation. Each case states which primary invariant or mechanism it covers.

| Valid focused family | Count | Required variants |
| --- | --- | --- |
| CIOH | 3 | Single-address inputs without distinct merge; multiple distinct inputs with canonical star; closure through a non-cohort connector |
| Freshness | 4 | Two fresh outputs; one fresh/one seen; both seen; earlier same-block appearance with current-transaction outputs excluded |
| Count/type/input-address gates | 4 | Three outputs with only two distinct destinations; duplicate address/scripts; a non-P2WPKH script; output equal to a current input address |
| Oracle own outputs | 3 | No payer-owned output; multiple payer-owned outputs including repeated address; input-identity suppression and no additive H_std prediction |
| Temporal history/closure | 3 | Same-block chained input; delayed co-spend; transitive false contamination with redundant proposed edges retained |
| Metric denominators/universes | 4 | No predictions and undefined precision/FDR; empty eligible actors and saturation; macro versus pooled weights; fixed-cohort versus growing public-history B³ with non-cohort connectors |
| Enrollment | 3 | Bootstrap-only; receipt-only; mixed schedule with receipts before/after baseline and explicit t_E/T |

Focused cases use 1–4 actor principals, 2–12 total public/cohort addresses, 1–8 transactions, 1–8 blocks, at most 4 inputs and 4 outputs per ordinary transaction. Composite cases use 2–6 actors, 8–30 total addresses, 6–24 transactions, 1–12 blocks and at most 6 inputs/outputs per ordinary transaction. Technical/source principals may be added without entering actor denominators. Invalid cases start with a valid companion within these ranges, then make a minimal documented invalidating change; JSON syntax/type cases may have a smaller malformed payload. These bounds control hand-verification effort and subprocess cost. No UTXO graph is executable Core evidence.

The six composites each combine at least three focused mechanisms, collectively covering false merges, delayed own-output linkage, differing observer baseline eligibility, same-block closure, future conceptual singletons and distinct cohort/full-history universes. Include B³ true and false variants, and both empty named-checkpoint maps and at least two distinct named checkpoints across the panel. Include t_E=t0, t0 immediately before T and a valid t0 after t_E; every bootstrap appearance remains ≤ both. Include separate bootstrap/receipt subset denominators, a zero-headroom actor, technical/source processing and a named alternate arithmetic cohort with an unreachable member. Use independently chosen logical IDs, owner names, script identities, amounts and schedule positions. Do not recreate or rename development fixtures.

## Twelve invalid invariant classes

Exactly one invalid case targets each class below. No stage or code is pre-assigned to a family. The blind author selects one concrete primary violation, avoids secondary violations or justifies them under normative precedence, and derives stage, code and payload pointer solely from the normative taxonomy. The oracle primary_invariant field includes that derivation. Internal API identities are never valid holdout oracle identities.

| Family identity | Invariant class |
| --- | --- |
| invalid_01 | JSON input and preregistered bounds |
| invalid_02 | Entry-point envelope |
| invalid_03 | Case-contract target shape and nullability |
| invalid_04 | Public-history spend validity |
| invalid_05 | Public-history value, vout and address/script consistency |
| invalid_06 | Truth completeness |
| invalid_07 | Truth consistency (owner/purpose, payer/input ownership) |
| invalid_08 | Cohort structure (membership, ownership, first-appearance slot, duplicate identity) |
| invalid_09 | Enrollment-manifest membership and purpose |
| invalid_10 | Receipt construction and source outpoint |
| invalid_11 | Enrollment commitment, unconditionality and temporal checkpoints (t0, t_E, T) |
| invalid_12 | Reporting consistency |

Stage and code gate acceptance. Returned location and whether it agrees with the oracle are diagnostics and do not gate acceptance. The independent verifier checks the derivation, minimal edit and precedence without observer execution.

## Coverage limits

The 42-case panel is a bounded conformance gate. It does not establish arbitrary-input robustness. One concrete violation per invalid invariant class cannot cover all violations, identities, combinations or input positions. Broad adversarial validation is deferred to a separately reviewed allocation. Development adversarial checks do not expand this blind allocation or establish acceptance. The valid allocation remains 24 focused cases and six composites.

## File layout and payloads

The later externally stored panel directory is sealed before evaluation:

```text
inventory.json
inventory.json.sha256
cases/<case_id>.json
golden/<valid_case_id>.json
rejections/<invalid_case_id>.json
```

No extra files or symlinks are permitted. Inventory is strict JSON with exactly schema_version=`paper01_sealed_panel_v2`, files (relative-path→SHA-256 object covering every payload/golden/oracle file), cases (ordered row array), provenance (nonempty independent author/verifier/sealing declaration), blindness=true. The external inventory.json.sha256 contains only the lowercase SHA-256 of the exact inventory bytes. Cases rows have exactly case_id, kind (`focused`, `composite` or `invalid`), family (a registered focused/invalid family, or composite), and, for valid cases, mandatory_targets (the exact registered path array); composites additionally record mechanisms (at least three distinct focused family names), payload (relative path), and golden for valid cases or oracle for invalid cases. Case IDs are unique; all sealed files are referenced. Absolute paths and `..` segments are prohibited. Inventory byte hashes, not filename timestamps, determine evidence identity.

A valid payload is a complete schema-v4 case with status=holdout except that top-level expectations and transaction expectation annotations are omitted. Its independent golden file has exactly expectations (complete normative expectation object) and annotations (transaction-ID→complete transaction annotation map). The runner reinserts golden targets only for pre-evaluation contract validation/comparison; computation removes every target. File-stem identity is supplied by panel case identity; independently chosen payload IDs must agree with inventory IDs.

Invalid payload shape is defined by its declared entry point: check_case receives a full annotated case; compute receives exactly blocks/truth/cohort/reporting; export_blocks receives a block array; validate_truth receives blocks/truth/cohort (reporting may be present but is unused); certify_protocol_enrollment receives blocks/truth/cohort with optional certification_address_truth; strict_json receives raw JSON bytes. Syntax-invalid bytes need not parse. Invalid targets reside only in the external rejection sidecar, never inserted into the payload.

A rejection sidecar has exactly these nonempty string fields:

```json
{
  "entry_point": "compute",
  "primary_invariant": "normative invariant description",
  "location": "<RFC 6901 pointer derived from the selected violation>",
  "expected_stage": "<derived from normative taxonomy>",
  "expected_code": "<derived from normative taxonomy>",
  "acceptance_rule": "controlled_rejection_before_evaluation_no_report",
  "valid_companion_or_minimal_change": "independent valid companion reference and/or exact minimal invalidating edit"
}
```

The example is a format declaration, not a holdout payload. Location describes the intended violation; machine acceptance matches stage/code and records the returned location. The oracle identifies the valid companion or exact edit so an independent verifier can establish intended semantics without observer execution.

## Sealing, provenance and acceptance

Independent golden/rejection-oracle verification occurs before inventory sealing and observer evaluation. Record authoring session identity, access restriction/blindness statement, source-material digests, verification method and independent verifier attestation in inventory provenance. The verifier checks graph validity, ownership, partitions, exact fractions, all annotations and every intended rejection against the sealed normative rules, without observer outputs. Preserve the external panel, inventory and seal unchanged.

The externally sealed freeze record must match its separate .sha256 seal and every registered checkout/frozen-commit hash, interpreter/stdlib/platform identity and environment controls before evaluation. A draft record always refuses. Each case runs in a subprocess under a 10-second timeout. A valid case passes only with zero mismatches against all golden targets. An invalid case passes only on Paper01Rejection with the intended stage and code, zero recorded function calls in observer and metric modules, and no computed report. Generic exception wrapping/masking is prohibited. Default holdout refusal, wrong-code rejection, uncontrolled exceptions, crashes, timeouts, accepted invalid payloads and detection after evaluation all fail, with distinct recorded outcomes. sys.setprofile records all Python calls in both observer/metric modules, including calls through imported aliases; this is application instrumentation for trusted offline code, not a malicious-code sandbox.

Acceptance is an all-case gate, not a statistical pass rate. Any failure stops acceptance pending adjudication; the diagnostic report retains every case outcome without claiming acceptance. Valid mismatches are never waived. Exposure-guided observer/schema changes reclassify the entire panel as development evidence and require a fresh blind panel. A demonstrable fixture-only correction with unchanged frozen code is labelled and re-evaluated, and the affected case is replaced by a fresh blind case for acceptance. Retain all original/corrected inventories and reports as content-addressed evidence; never overwrite a report.

The explicit report path and freeze record/panel inputs must be outside the repository. Reports use canonical sorted-key ASCII JSON, compact separators and one trailing newline, created exclusively. Exit 0 means every case passed; 1 means a mismatch or case failure; 2 means usage/refusal, including a draft record or forbidden destination; 3 means integrity failure before case execution. Crash/timeout outcomes appear in the report under exit 1. The worker requires its own sealed approved record and cannot bypass the freeze gate. Evidence destinations are operator-owned directories or /tmp for development/synthetic checks. Nothing here approves freeze, holdout authoring, runtime work, Core, Docker, provisioning, Stage 0, Stage -1b or model execution.

## Acceptance-required coverage paths

The following paths are normative per-family requirements in the sealed v2 inventory. Every registered target must be present in the golden sidecar. Wildcards match escaped pointer components. Empty objects cannot stand in for a registered mechanism comparison; explicitly empty edge arrays and preceding-evidence maps retain their semantic comparisons. Optional development diagnostics remain separate.

| Focused family identity | Mandatory golden paths |
| --- | --- |
| CIOH | /annotations/*/CIOH_only/union_edges; /expectations/final_partitions |
| Freshness | /annotations/*/freshness; /annotations/*/output_freshness; /annotations/*/H_std/predicted_change |
| Count_type_input_address_gates | /annotations/*/predicates; /annotations/*/H_std/applicable |
| Oracle_own_outputs | /annotations/*/ORACLE_OWN_OUTPUT/union_edges; /annotations/*/ORACLE_OWN_OUTPUT/verified_payer_owned_outpoints |
| Temporal_history_closure | /annotations/*/strictly_preceding_output_evidence; /expectations/baseline_partitions; /expectations/final_partitions |
| Metric_denominators_universes | /expectations/metrics; /expectations/baseline_metrics; /expectations/full_history_B3; /expectations/final_observed_universe |
| Enrollment | /expectations/cohort_membership; /expectations/cohort_subsets* |

Composite mandatory paths are /annotations, /expectations/metrics and /expectations/final_partitions, plus the union of the registered paths for their declared mechanisms. Enrollment subset paths permit either shared or per-observer subset reporting as defined in the schema. The allocation is enforced by family counts, six composites and exactly one case for each of the twelve invalid families.
