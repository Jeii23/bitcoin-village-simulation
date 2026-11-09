# Paper 1 Stage −1a — addendum A2, author section: binding readings and excluded constructs

Status: part of the versioned post-freeze addendum A2 (`docs/research/paper-01-addenda/paper-01-addendum-A2.md`). Under that addendum this file is delivered to the blind author together with the three author files, `protocol_extracts.md`, `coverage_and_rejection_contract.md` and `materials_manifest.json`, and is sealed with them. For that delivery it supersedes only the three-file limit of the statements of those three files that limit the delivery or the author's access to them: `protocol_extracts.md` line 3, `coverage_and_rejection_contract.md` line 3 ("Access is restricted to those three files.") and the `delivery` and `blindness` members of `materials_manifest.json`. Every other condition of those statements stays in force, no frozen file is edited, and every other part of the three files applies unchanged. Line numbers below refer to `protocol_extracts.md`. All codes are case_contract codes unless another stage is named.

This file adds no rejection code, invariant or family to the frozen contract. It fixes three readings where the frozen text names more than one code or no order (section 1), and it names four constructs that no case may use (section 2). Every other derivation follows the three author files.

## 1. Binding readings

These readings bind every golden, every rejection oracle and its independent verification.

### B1. Order of the partition checks

A partition target is an observer entry of `final_partitions` or `final_evaluator_completion`, or `public_partitions` or `evaluator_completion` in a checkpoint observer view (line 396). Lines 172, 245, 253, 265 and 269 name the codes without one order between them; the PARTITION_DISJOINT row (line 265) reads "Partition components must contain distinct addresses and share no address". A partition target is validated in this order:

1. The partition is a nonempty array; otherwise ARRAY at the partition (a null partition follows B2).
2. Its groups, in supplied order, each one completely before the next: the group is a nonempty array (otherwise ARRAY at the group); each item, in supplied order, is a nonempty string (otherwise EXACT_TYPE at the item); the group repeats no item (otherwise UNIQUE_ARRAY at the group).
3. Only when every group passes: no address occurs in two groups; otherwise PARTITION_DISJOINT at the partition.

So an address repeated inside one group is UNIQUE_ARRAY, never PARTITION_DISJOINT, and a defect inside any group of a partition precedes an address that two groups share. The first clause of the PARTITION_DISJOINT invariant ("contain distinct addresses") is therefore never the reported failure.

### B2. A null member of an expectation object

This reading concerns a null value in a member whose grammar does not admit null: for example a partition, an observer entry, an actor map, a string array, `level` or `definition`. The FIELD_NULLABILITY row (line 254) and the ARRAY, OBJECT and EXACT_TYPE rows (lines 245, 262 and 253) can each be read as covering such a value.

Scope: every expectation object except the `expectations` object itself, label maps (`alternate_cohorts`, `cohort_subsets`, `cohort_subsets_all_observers`), actor-keyed maps and actor cohort maps (for their actor values), and checkpoint objects (`enrollment_cutoff`, `t_E`, `T`). The objects listed in X3, other than the actor cohort maps, are within the scope; they carry no `null_reasons` member, so none of their members has a reason. B³ objects are within the scope, but they check `precision`, `recall` and `F1` before their local `null_reasons` member (line 468); this matters only for a case with two defects.

Within the scope, the object's local `null_reasons` member is checked first (after the members of a B³ object), with its written codes: a `null_reasons` member that is not an object is OBJECT (line 467), and an entry whose value is not a registered reason, or that names a member that is absent or not null, is NULL_REASON (line 466). Then a null member whose grammar does not admit null is:

- FIELD_NULLABILITY at the member when there is no local `null_reasons` member, when it gives the member no reason, or when it gives `not_computed` or `not_applicable`;
- when it gives `undefined_denominator`: FIELD_NULLABILITY at the member for an integer member (lines 457 and 549; the other integers, `measurement_end_height` and checkpoint heights, lie in objects that carry no reason); for any other member, the member's own grammar code at the member: ARRAY for an array, OBJECT for an object, EXACT_TYPE for a string.

This is the order that line 548 states for ordinary report objects: the local reason check first, then the member grammar.

Outside the scope, a null value fails its own grammar, subject to the earlier checks of the enclosing object (line 468: "These outcomes are subject to earlier enclosing-object and reason-map checks."). A null actor value in an actor-keyed map fails its own grammar whatever the map's `null_reasons` member says, and so does a null actor value in an actor cohort map, which carries no `null_reasons` member (X3): EXACT_TYPE in a count map (as line 457 states), ARRAY for an address array, OBJECT for an actor component object. When the enclosing object has no `null_reasons` member, a null entry of a label map and a null section directly under `expectations` give OBJECT or ARRAY, and a null member of a checkpoint object gives EXACT_TYPE. A `null_reasons` member in an object whose grammar admits none is checked as a member of that object: in the `expectations` object and in a checkpoint object it is an unknown member, UNKNOWN_KEYS at that object before any member value; in a label map it is a label like any other, and its entries are checked in lexical key order (line 221: "open maps otherwise use lexical keys"; line 245: "maps use lexical key order"). The `null_reasons` entry is then an entry of that map, an ordinary report object (line 548). A null entry under a label that sorts before `null_reasons` keeps its own code. A null entry under a label that sorts after `null_reasons` also keeps its own code when the `null_reasons` entry passes that grammar; when the `null_reasons` entry fails it, that failure is reported first, at the `null_reasons` entry or inside it.

This reading does not touch members whose grammar admits null (rational fields, `B3`, `C_run`, the diagnostics prediction fields and the observer entries of the full-history B³ sections); lines 455–469 and 548 govern them unchanged.

### B3. Integer lower bounds

Line 446 makes a negative integer INTEGER_RANGE "where a nonnegative one is required", and some integers are declared only as integers. Every integer member of a payload and of its targets is nonnegative, and `value_sats` is positive. A negative value (zero or less for `value_sats`) is INTEGER_RANGE at that member, in the stage that validates the member: public_history for block heights, input and output `vout` and `value_sats`; cohort_structure for enrollment slots; protocol_enrollment for the enrollment manifest (`t_E`, `T`, receipt slots and source outpoints); case_contract for transaction annotations and expectation targets. A negative output `vout` is therefore INTEGER_RANGE, not an ordered-vout failure.

## 2. Constructs that no case may use

The acceptance panel gives no evidence for the four constructs below. No case, valid or invalid, may contain them, and an invalid case must reach its intended violation without passing through them.

- **X1.** In a case whose cohort kind is `protocol_enrollment`, a subset section (`cohort_subsets` or `cohort_subsets_all_observers`) that is supplied but is not an object. Every supplied subset section is an object.
- **X2.** An `expectations` object that lacks a section or label required only under a condition (`baseline_full_history_B3` when B³ is enabled; for a `protocol_enrollment` cohort, `cohort_membership`, or a registered subset label `bootstrap_only` or `receipt_only` that neither subset section holds) and that also contains a name outside the case-contract name allowance (lines 170, 424, 483 and 484). A missing conditional section or label may be used alone; it is never combined with an unknown expectation name.
- **X3.** A local `null_reasons` member, empty or not, in any of these objects: `validation`; the `observer_diagnostics` section object itself; `final_evaluator_completion`; the section object of a named checkpoint view (the object named `<name>_partitions` itself, not its observer entries); `suppressed_identity_edges`; `closure_pairs` and each of its observer objects; the `full_history_pair_counts` section object; `cohort_membership`; the `H_std_common_cohort_comparison` section object; the `eligible_pair_sets` section object; and an actor cohort map (`cohort_membership.bootstrap`, `cohort_membership.receipts`, and `cohort` in an ordinary report object).
- **X4.** An `export_blocks` payload whose transactions carry an `expectation` member. Blocks taken from a complete case drop every transaction `expectation` before they are used as an `export_blocks` payload.
