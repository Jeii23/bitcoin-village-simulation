# Normative Paper 01 observer case schema v4

Status: O17 prospective freeze candidate for review. Nothing is frozen. This document is self-contained and normative for logical offline cases. It makes no consensus-validity, fee-rate, anonymity or acceptance claim. Development commentary and numerical examples are in DEVELOPMENT_NOTES.md and are excluded from blind-author access.

## Input and exact types

The identity is `paper01_observer_development_v4`. JSON is UTF-8 without a BOM. Duplicate object keys, invalid syntax, NaN, Infinity, overflowing floats and unpaired Unicode surrogates reject. Objects have string keys. Every declared integer has `type(x) is int`; booleans never satisfy an integer field. Rational metric values are strings matching `-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?`, or null with a local reason. Denominators are positive. Unreduced equivalent strings are well-formed but compare literally; authors should use reduced Fraction notation. Floats cannot replace integers or rationals. Unknown keys reject in closed objects. Open maps allow only the specified key and value grammar.

A logical identifier is a nonempty string; transaction, address and script identifiers contain no colon. Outpoint strings are `transaction:vout` with a nonnegative decimal vout. Owner identifiers are nonempty and cannot be `null_reasons`. Identifiers and values must be chosen independently of the development corpus and observer results.

A case is a closed object with all eleven keys: `schema_version` (the identity above), `case_id` (nonempty string matching the file stem when stem validation is requested), `status` (`development`, or `holdout` only through separately authorized sealed acceptance), `provenance` (nonempty string), `blocks` (nonempty ordered block array), `truth`, `cohort`, `reporting`, `expectations`, `derivation` (nonempty string), and `discriminates` (nonempty array of nonempty explanatory strings). The evaluator receives only blocks, truth, cohort and reporting. Case identity, annotations and targets never drive observer computation.

## Public history

A block requires `height` (nonnegative integer) and `transactions` (nonempty ordered array); optional `id` is a nonempty logical string. Supplied block heights are strictly ascending; they are never sorted or normalized. Within a block, array position is the transaction position.

Each transaction requires `id`, `coinbase` (boolean), `inputs` (array), `outputs` (nonempty array), and, for a complete case, `expectation` (annotation below). No other keys are allowed. An input has exactly `transaction` (logical identifier) and `vout` (nonnegative integer). An output has exactly `vout` (integer equal to its zero-based output position), `address`, `script_id`, `script_type` (logical identifiers), and `value_sats` (positive integer). Coinbase inputs are empty; ordinary inputs are nonempty. Transaction IDs are unique. Each input spends an unspent output of a strictly earlier transaction in (height, position) order, including an earlier transaction in the same block. Repeated addresses retain identical script ID/type; one script ID maps to one address. Every ordinary transaction has input sum strictly greater than output sum, representing a positive illustrative fee. Coinbase maturity, signatures, consensus subsidy and fee-rate realization are outside this abstract graph contract.

The immutable `paper01_public_export_v1` shape is an object with only `transactions`, each containing `id`, `coinbase`, `height`, `position`, `inputs` and `outputs` as above. Serialized JSON sequences are arrays; the Python immutable boundary uses tuples and typed transaction/input/output records. It never carries annotation, ownership, enrollment, reporting or evaluator fields. Restricted oracle knowledge is a validated digest-bound array of payer-owned outpoint strings, with no actor labels or manifest.

## Independent truth

Truth has exactly four nonempty object maps: `owner_classes`, `addresses`, `outputs`, `transactions`. Owner classes map owner IDs to `actor`, `technical` or `source`. Address entries require `owner` (registered owner ID) and `purpose` (nonempty unique string array); optional `precommitted` is boolean. Allowed purposes are `bootstrap`, `bootstrap_receipt`, `change`, `coinbase`, `extra_self_output`, `payment`, `receipt`, `recipient`, `self_output`, `source`, `source_funding`, `precommitted_future_receipt`, `invoice`.

Output truth maps every exact supplied outpoint, with no extra or missing entry, to exactly `owner` and `purpose` (one string). It agrees with its address owner and one declared address purpose. Transaction truth maps every transaction ID, with no extra or missing entry, to exactly `payer`: null for coinbase, otherwise a registered owner owning every input. Address truth covers exactly observed output addresses plus declared cohort addresses. Ownership and purposes are independently supplied evidence, never labels inferred from the tested observers.

## Cohort structure and enrollment

Cohort requires `kind` (`arbitrary_set_arithmetic` or `protocol_enrollment`), `actors`, `baseline_after_transaction` (known transaction ID defining inclusive t0), `enrollment_slots`, `conceptual_future_addresses` (unique string array, possibly empty). Optional keys are `exclusions` (nonempty explanatory string), `alternate_cohorts` (label-to-actor-map object, possibly empty), and `enrollment_manifest` (protocol kind only).

An actor map is a nonempty object from actor owner ID to a nonempty unique address array. Addresses are disjoint within that map and belong to that actor. Different alternate maps may reuse primary addresses. Enrollment slots cover exactly the union of primary and alternate maps. Each observed member has its exact first-output slot: exactly `block_height`, `in_block_position`, `transaction`, `vout`, with three nonnegative exact integers and a transaction ID. An unobserved member is allowed only for arithmetic cohorts, with exactly `scheduled=false` and `slot="precommitted_unreachable"`. Conceptual future addresses equal the union of all enrolled addresses absent from public history at t0. They never enter observer history or freshness.

Structural ownership validation certifies these ownership and first-appearance facts only. Protocol certification additionally requires kind `protocol_enrollment`, rejects alternate cohorts, and consumes the exact address truth retained in the structural validation result. A separately supplied address map, when used by the certification entry point, must be byte-identical under canonical JSON to that retained map; changing an optional flag is a different truth input.

A protocol enrollment manifest has exactly `bootstrap`, `receipts`, `t_E`, `T`. Bootstrap is an actor map, except that an empty object is allowed for receipt-only enrollment. Receipts is an array, allowed empty for bootstrap-only enrollment. Each receipt has exactly `actor`, `address`, `scheduled_slot`, `source_outpoint`, `committed`, `unconditional`. The last two fields are booleans and must be true. `scheduled_slot` is a complete first-output slot as above; `source_outpoint` has exactly `transaction` and nonnegative integer `vout`.

Both t_E and T have exactly `after_transaction` (known ID) and `height` (exact integer agreeing with that transaction). Checkpoints are ordered by transaction index: t_E < T and t0 < T. No t0 ≤ t_E requirement is imposed. Supplied history does not extend beyond T. Every bootstrap member first appears at or before both t0 and t_E, inclusive. Every receipt first appears at its declared slot at or before t_E, spends exactly its one declared dedicated source outpoint created at or before t0, and pays exactly one fresh cohort output without change. Source ownership has class source. Receipt and source addresses each occur only once as confirmed outputs; source points/addresses cannot be shared across receipts. A supplied precommitted flag must be true. Bootstrap and receipts are disjoint; their actor/address union exactly equals the primary actor map and is nonempty. Enrolled address purposes are exactly one of bootstrap or receipt, excluding change, invoice and payment namespaces. Commitment, unconditionality and schedule evidence are declarations checked for internal consistency, not authenticated real-world evidence.

## Observer annotations

Every transaction annotation requires `output_count` and `distinct_address_script_count` (nonnegative integers), `predicates`, `freshness`, `strictly_preceding_output_evidence`, `output_freshness`, and exactly the three observer keys `H_std`, `CIOH_only`, `ORACLE_OWN_OUTPUT`.

Predicates has exactly boolean `exactly_two_outputs`, `exactly_two_distinct_address_scripts`, `both_scripts_P2WPKH`. Freshness maps exactly output addresses to `fresh` or `seen`. Preceding evidence maps exactly those annotated as seen to nonempty ordered unique prior-outpoint arrays; fresh addresses are omitted, so this map may be empty. Per-output freshness is an array with one entry per output, each having exactly `vout` (nonnegative integer), `address` (string), `status` (fresh/seen), `prior_outputs` (unique outpoint string array, empty for fresh). Numeric and semantic targets remain comparisons; they are not rewritten by validation.

Each observer annotation requires `applicable` (boolean), `predicted_change` (nonempty string or structural null), `union_edges` (ordered array, possibly empty, of exactly three nonempty strings `[address,address,rule]`). H_std also requires `abstention_reason` (nonempty string or structural null); the other two require `change_rule` (nonempty string). Oracle additionally requires `verified_payer_owned_outpoints` (unique outpoint array, possibly empty). Structural nulls here need no metric null reasons.

CIOH proposes a star from the first distinct input address to all other distinct inputs. H_std adds the first-input-to-change edge only for ordinary transactions with exactly two outputs, two distinct address/scripts, both P2WPKH, exactly one fresh output and neither output equal to a current input address. Freshness uses strictly preceding output history, including earlier same-block transactions and excluding the current transaction. Oracle uses CIOH plus each independently verified payer-owned output, deduplicating repeated output identities and suppressing self-identity merges. Oracle never adds H_std predictions. Proposed redundant edges remain in the canonical trace. Coinbase makes no ownership merge. Closure partitions retain public non-cohort connector nodes.

## Reporting names and expectation grammar

Reporting has exactly `b3` (boolean) and `named_checkpoints` (object, possibly empty). Named checkpoints map nonempty labels ending `_partitions` to known transaction IDs. All labels are validated together before observer execution: built-in labels, named checkpoints and alternate-cohort labels must be pairwise distinct, even though alternate reports have a separate namespace. Built-ins are:

`baseline_partitions`, `final_partitions`, `final_observed_universe`, `final_evaluator_completion`, `baseline_metrics`, `metrics`, `full_history_B3`, `baseline_full_history_B3`, `eligible_pair_sets`, `H_std_common_cohort_comparison`, `closure_pairs`, `suppressed_identity_edges`, `deduplicated_own_output_edges`, `observer_diagnostics`, `operational_completion`, `validation`, `full_history_pair_counts`, `alternate_cohorts`, `cohort_membership`, `cohort_subsets`, `cohort_subsets_all_observers`.

Expectation objects require baseline_partitions, final_partitions, baseline_metrics, metrics, final_observed_universe and full_history_B3. B³ enabled additionally requires baseline_full_history_B3. Declared named views match named_checkpoints exactly. Optional sections are the remaining built-ins above. Unknown sections reject. Every supplied literal is compared after independent computation. Extra computed diagnostics are allowed. Wrong well-formed numeric targets remain mismatches, including counts outside the graph's attainable range.

An observer map in the mandatory partition/metric/B³ sections contains exactly all three observer names; B³ maps may also contain null_reasons. Every checkpoint observer view has exactly public_partitions, evaluator_completion, conceptual_singletons, final_observed_universe. Partitions are nonempty arrays of nonempty disjoint unique string arrays; their group order is immaterial. Public partitions cover exactly output addresses seen through that checkpoint. Evaluator completion adds only declared not-yet-public cohort singletons. Final partitions cover the final observed universe; final_evaluator_completion, if supplied, uses the same partition grammar over its extended universe. These universe targets are independently compared. The fixed cohort denominator includes future conceptual singletons; full-history B³ uses only public addresses visible at its checkpoint.

Every mandatory metric object requires these integer counts: cohort_addresses, total_pairs, true_pairs, cross_owner_pairs, TP, FP, predicted_pairs, cross_owner_false_links, global_cohort_component_count. It requires rational-or-null pair_recall, precision, FDR, cross_owner_false_link_rate, link_coverage, non_singleton_address_fraction, largest_cluster_owner_purity, R_run, R_micro; B3 is either an object with exactly rational-or-null precision, recall, F1, or null. It requires actor_components, eligible_pairs_by_actor, newly_linked_eligible_pairs_by_actor, pair_recovery_by_actor, one_pair_resolution_by_actor and eligible_actors. Optional computed targets are equal_actor_weights and component_merge_run_mean.

Actor maps exactly match the applicable actor cohort, with optional null_reasons only. Actor component objects require integer k0, kT, headroom and rational-or-null component_merge_fraction, one_join_component_resolution. Pair count maps have nonnegative integers; recovery/resolution/weight maps have rationals or null. Eligible actors is a unique array of registered actor IDs, allowed empty. All metric nulls require a local null_reasons object mapping precisely null-valued keys to undefined_denominator, not_computed or not_applicable; non-null keys cannot have reasons. B³ disabled requires null with not_computed in cohort and full-history B³ targets. Empty subsets use zero counts/empty address arrays and not_applicable recovery; nonempty subsets with no eligible denominator use undefined_denominator.

Optional diagnostic objects use the following recursive grammar. They can select explicit comparison targets where noted; selection never weakens the mandatory sections:

| Section | Shape and required nested fields |
| --- | --- |
| alternate_cohorts | Label map; each value selects cohort (actor map), metrics (complete three-observer metric map), all_observers_metrics (typed shared metric targets), opportunity_status (string). Only declared alternate labels; targets use that alternate actor map. |
| eligible_pair_sets | Three-observer map, each with exactly primary actor keys mapping to arrays of two distinct nonempty address strings. Empty pair arrays allowed. |
| closure_pairs | Selected observer keys; each requires true and false arrays of two-string pairs. Empty arrays allowed. |
| H_std_common_cohort_comparison | definition (string), CIOH_only, ORACLE_OWN_OUTPUT; each observer requires eligible_pairs_by_actor, baseline_linked_by_actor, final_linked_by_actor, newly_linked_since_own_baseline_by_actor (exact actor integer maps), R_run, R_micro, incremental_R_run, incremental_R_micro (rational-or-null). |
| suppressed_identity_edges | ORACLE_OWN_OUTPUT mapping to arrays of three strings [address,address,outpoint]; empty allowed. |
| deduplicated_own_output_edges | Array of three strings [input_address,output_address,outpoint]; empty allowed. |
| full_history_pair_counts | Selected universe (unique string array), integer total_pairs/true_pairs/cross_owner_pairs and observer maps and optional all_observers contain typed count/rational targets. all_observers may include addresses/pairs (integers), recall/coverage (rationals). |
| observer_diagnostics | All three observer keys; each requires integer ordinary_transactions/applicable_transactions, rational-or-null applicability_coverage, integer-or-null change_prediction_count, rational-or-null change_prediction_coverage. |
| operational_completion | C_run (null with not_applicable for this structural instrument). |
| validation | level = structural_ownership or protocol_enrollment. |
| cohort_membership | bootstrap and receipts (actor maps, possibly empty), change_namespace, invoice_namespace, receipt_completed_before_t0, precommitted_future_receipts_at_t0 (unique string arrays), enrollment_cutoff (checkpoint), measurement_end_height (integer); optional t_E/T checkpoints. Required for protocol kind. |
| cohort_subsets | bootstrap_only and receipt_only, each a complete observer map of subset objects. |
| cohort_subsets_all_observers | Selected bootstrap_only/receipt_only shared subset objects where all observers agree. Each subset must be supplied here or in cohort_subsets. |
| subset object | addresses (unique array), integer total_pairs/true_pairs/TP/FP, eligible_pairs_by_actor/newly_linked_eligible_pairs_by_actor (exact subset actor count maps), R_run/R_micro (rational-or-null). |

No unspecified supplemental value type is permitted. Empty containers are allowed only for maps/arrays explicitly described as empty or selected. An actor address array and a partition group are never empty.

## Metrics and comparison

All pairs = n(n−1)/2 on fixed cohort addresses; true pairs share an independently declared owner, cross-owner pairs are the remainder. TP/FP count closure pairs rather than proposed edges. Recall=TP/true, precision=TP/(TP+FP), FDR=FP/(TP+FP), false-link rate=FP/cross-owner pairs, coverage=(TP+FP)/all. Undefined denominators yield null. Non-singleton fraction counts cohort addresses sharing a full-history component with any other address, including non-cohort nodes. Largest-cluster purity uses cohort members and the minimum purity among equal-size largest ties.

Per-actor k0 and kT count components intersecting its cohort; headroom=k0−1, component fraction=(k0−kT)/(k0−1), one-join resolution=1/(k0−1). Baseline-linked same-owner pairs are excluded separately for each observer. Recovery is newly linked eligible pairs divided by eligible pairs, one-pair resolution is the inverse eligible count. R_run averages predeclared eligible actors equally; R_micro pools their pair counts. No actor is retrospectively dropped because of later outcomes. Common-cohort comparisons explicitly distinguish baseline links from incremental links. B³ averages intersection/predicted-component size for precision and intersection/true-owner-group size for recall over the declared universe; F1 is the harmonic mean. False links, validity, fee and operational completion remain separate dimensions.

Comparison uses every supplied literal, exact types and exact ordered edge traces. Partitions compare as sets of sets with cardinality preserved. Well-formed incorrect partitions, universes and numeric expectations are mismatches; malformed structures reject before observers/metrics. Conformance is development evidence, never holdout acceptance.

## Controlled rejection and canonical precedence

All validation failures use Paper01Rejection(ValueError), carrying stage, stable uppercase code and location (JSON pointer or named API validation location). Any other exception is uncontrolled failure. Stage precedence is: 1 json_input, 2 case_contract, 3 public_history, 4 truth_ownership, 5 cohort_structure, 6 protocol_enrollment, 7 reporting. An entry point starts at the earliest applicable stage: check_case at case_contract after parsing, compute/export_blocks at public_history, certification at retained-evidence validation then protocol_enrollment. Default development holdout refusal is not an invalid holdout pass.

Within a stage, required container/field/type traversal precedes semantic checks. Objects traverse keys lexically, list elements in supplied order; required/unknown key sets are checked together, sorted for diagnostics. Annotation traversal follows supplied blocks/transactions, then counts, predicates, freshness/evidence, per-output annotations, H_std/CIOH_only/ORACLE_OWN_OUTPUT. Expectations traverse top-level keys lexically and nested objects lexically. Public shape traversal follows block order, transaction order, input order, output order; public semantic checks follow the same transaction order, then inputs before outputs and fee last. Truth shape checks precede class/address/payer/outpoint coverage and chain-ordered ownership checks. Cohort shape checks precede kind, baseline, actor ownership/disjointness, slots, address coverage and conceptual completion. Protocol checks run kind, retained-truth binding, manifest shape, alternate refusal, endpoints, t_E<T, t0<T, history bound, member purposes, bootstrap (actor/address order; t_E before t0 checks), receipts in supplied order, then complete membership equality. Reporting checks metadata shape, named labels lexically followed by alternate labels lexically against the complete reserved set, then declaration/B³ coherence. Earlier violations always win. JSON parser precedence follows syntax traversal; duplicate keys are detected when their containing object closes. Do not use multi-defect cases to evade this order; invalid oracles declare a primary invariant and valid companion/minimal change.

The following table preregisters the stage/code contract. Precedence follows the canonical traversal above; table order groups stage then code, rather than inventing global code priority.

| Stage (rank) | Code | Normative invariant | Precedence |
| --- | --- | --- | --- |
| json_input (1) | `DUPLICATE_KEY` | 'duplicate JSON key' | Stage rank, then canonical traversal above |
| json_input (1) | `JSON_SYNTAX` | 'invalid JSON syntax' | Stage rank, then canonical traversal above |
| json_input (1) | `JSON_TEXT` | 'input must be JSON bytes or text' | Stage rank, then canonical traversal above |
| json_input (1) | `NONFINITE` | 'NaN/Infinity prohibited' | Stage rank, then canonical traversal above |
| json_input (1) | `UNICODE_SCALAR` | 'unpaired Unicode surrogate' | Stage rank, then canonical traversal above |
| json_input (1) | `UTF8` | 'input must be UTF-8' | Stage rank, then canonical traversal above |
| case_contract (2) | `ARRAY` | array shape and declared nonempty requirement | Stage rank, then canonical traversal above |
| case_contract (2) | `CASE_ID_DIFFERS_FROM_FILE_STEM` | 'case_id differs from file stem' | Stage rank, then canonical traversal above |
| case_contract (2) | `CASE_OBJECT` | f'{location}: expected object' | Stage rank, then canonical traversal above |
| case_contract (2) | `EDGE_TRIPLE` | 'edge must be a triple' | Stage rank, then canonical traversal above |
| case_contract (2) | `ELIGIBLE_ACTOR` | 'unknown eligible actor' | Stage rank, then canonical traversal above |
| case_contract (2) | `EXACT_TYPE` | exact scalar type, bool never int | Stage rank, then canonical traversal above |
| case_contract (2) | `FRESHNESS_STATUS` | 'invalid freshness status' | Stage rank, then canonical traversal above |
| case_contract (2) | `INTEGER_RANGE` | declared integer lower bound | Stage rank, then canonical traversal above |
| case_contract (2) | `INVALID_CASE_ID` | 'invalid case_id' | Stage rank, then canonical traversal above |
| case_contract (2) | `INVALID_DUPLICATE_CASE_ID` | 'invalid/duplicate case_id' | Stage rank, then canonical traversal above |
| case_contract (2) | `INVALID_METRIC_COHORT` | 'invalid metric cohort' | Stage rank, then canonical traversal above |
| case_contract (2) | `INVALID_PARTITION` | 'invalid partition' | Stage rank, then canonical traversal above |
| case_contract (2) | `INVALID_SCHEMA_VERSION` | 'invalid schema_version' | Stage rank, then canonical traversal above |
| case_contract (2) | `NULL_REASON` | 'missing or invalid null_reason' | Stage rank, then canonical traversal above |
| case_contract (2) | `OBJECT` | object with string keys | Stage rank, then canonical traversal above |
| case_contract (2) | `OUTPUT_FRESHNESS_LENGTH` | 'incomplete per-output freshness annotations' | Stage rank, then canonical traversal above |
| case_contract (2) | `PAIR_SHAPE` | 'pair must have two strings' | Stage rank, then canonical traversal above |
| case_contract (2) | `PARTITION_DISJOINT` | 'partition groups must be disjoint' | Stage rank, then canonical traversal above |
| case_contract (2) | `RATIONAL` | 'expected exact rational string or null' | Stage rank, then canonical traversal above |
| case_contract (2) | `REQUIRED_KEYS` | 'missing required keys expectation' | Stage rank, then canonical traversal above |
| case_contract (2) | `STATUS_MUST_BE_DEVELOPMENT_HOLDOUT_EVALUATION_DISABLED` | 'status must be development; holdout evaluation disabled' | Stage rank, then canonical traversal above |
| case_contract (2) | `UNIQUE_ARRAY` | unique array members | Stage rank, then canonical traversal above |
| case_contract (2) | `UNKNOWN_KEYS` | closed-object field allowlist | Stage rank, then canonical traversal above |
| public_history (3) | `ADDRESS_SCRIPT_INCONSISTENCY` | 'address/script inconsistency' | Stage rank, then canonical traversal above |
| public_history (3) | `ARRAY` | array shape and declared nonempty requirement | Stage rank, then canonical traversal above |
| public_history (3) | `CHAIN_ORDER_OR_DUPLICATE_TRANSACTION` | 'chain order or duplicate transaction' | Stage rank, then canonical traversal above |
| public_history (3) | `DUPLICATE_BLOCK_HEIGHT` | 'duplicate block height' | Stage rank, then canonical traversal above |
| public_history (3) | `EXACT_TYPE` | exact scalar type, bool never int | Stage rank, then canonical traversal above |
| public_history (3) | `EXPECTED_BLOCK_LIST_NOT_A_FIXTURE_TRUTH_OBJECT` | 'expected block list, not a fixture/truth object' | Stage rank, then canonical traversal above |
| public_history (3) | `INPUT_NOT_STRICTLY_PRIOR_OR_ALREADY_SPENT` | 'input not strictly prior or already spent' | Stage rank, then canonical traversal above |
| public_history (3) | `INTEGER_RANGE` | declared integer lower bound | Stage rank, then canonical traversal above |
| public_history (3) | `INVALID_CHAIN_SLOT` | 'invalid chain slot' | Stage rank, then canonical traversal above |
| public_history (3) | `INVALID_COINBASE_INPUT_STRUCTURE` | 'invalid coinbase/input structure' | Stage rank, then canonical traversal above |
| public_history (3) | `INVALID_INPUT` | 'invalid input' | Stage rank, then canonical traversal above |
| public_history (3) | `INVALID_LOGICAL_IDENTIFIER` | 'invalid logical identifier' | Stage rank, then canonical traversal above |
| public_history (3) | `INVALID_ORDERED_VOUT` | 'invalid ordered vout' | Stage rank, then canonical traversal above |
| public_history (3) | `INVALID_OUTPUT_VALUE` | 'invalid output value' | Stage rank, then canonical traversal above |
| public_history (3) | `INVALID_PUBLIC_TRANSACTION_STRUCTURE` | 'invalid public transaction structure' | Stage rank, then canonical traversal above |
| public_history (3) | `INVALID_PUBLIC_TRANSACTION_TYPE` | 'invalid public transaction type' | Stage rank, then canonical traversal above |
| public_history (3) | `INVALID_TRANSACTION_SEQUENCE` | 'invalid transaction sequence' | Stage rank, then canonical traversal above |
| public_history (3) | `NONPOSITIVE_ILLUSTRATIVE_FEE` | 'nonpositive illustrative fee' | Stage rank, then canonical traversal above |
| public_history (3) | `OBJECT` | object with string keys | Stage rank, then canonical traversal above |
| public_history (3) | `OBSERVER_REQUIRES_PUBLICEXPORT_RAW_FIXTURE_TRUTH_INPUT_REFUSED` | 'observer requires PublicExport; raw fixture/truth input refused' | Stage rank, then canonical traversal above |
| public_history (3) | `ORACLE_REQUIRES_SEPARATE_TRUTH_VALIDATED_OWN_OUTPUT_EXPORT` | 'oracle requires separate truth-validated own-output export' | Stage rank, then canonical traversal above |
| public_history (3) | `PUBLIC_FIELDS` | f'{location}: invalid public fields' | Stage rank, then canonical traversal above |
| public_history (3) | `PUBLIC_OBSERVERS_REFUSE_ORACLE_INPUT` | 'public observers refuse oracle input' | Stage rank, then canonical traversal above |
| public_history (3) | `PUBLIC_SEQUENCES` | 'invalid public input/output sequence' | Stage rank, then canonical traversal above |
| public_history (3) | `REQUIRED_KEYS` | every mandatory key present | Stage rank, then canonical traversal above |
| public_history (3) | `SCRIPT_ADDRESS_INCONSISTENCY` | 'script/address inconsistency' | Stage rank, then canonical traversal above |
| public_history (3) | `TRANSACTIONS_MUST_BE_IMMUTABLE` | 'transactions must be immutable' | Stage rank, then canonical traversal above |
| public_history (3) | `UNIQUE_ARRAY` | unique array members | Stage rank, then canonical traversal above |
| public_history (3) | `UNKNOWN_CHECKPOINT` | 'unknown checkpoint' | Stage rank, then canonical traversal above |
| public_history (3) | `UNKNOWN_KEYS` | closed-object field allowlist | Stage rank, then canonical traversal above |
| public_history (3) | `UNKNOWN_OBSERVER` | 'unknown observer' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `ARRAY` | array shape and declared nonempty requirement | Stage rank, then canonical traversal above |
| truth_ownership (4) | `EXACT_TYPE` | exact scalar type, bool never int | Stage rank, then canonical traversal above |
| truth_ownership (4) | `INTEGER_RANGE` | declared integer lower bound | Stage rank, then canonical traversal above |
| truth_ownership (4) | `INVALID_ADDRESS_PURPOSES` | 'invalid address purposes' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `INVALID_ADDRESS_TRUTH_FIELDS` | 'invalid address truth fields' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `INVALID_COHORT_KIND` | 'invalid cohort kind' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `INVALID_OUTPUT_TRUTH_FIELDS_ADDRESS` | 'invalid output truth fields/address' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `INVALID_OWNER_CLASS` | 'invalid owner class' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `INVALID_OWNER_IDENTIFIER` | 'invalid owner identifier' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `INVALID_PAYER_FIELDS` | 'invalid payer fields' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `INVALID_PRECOMMITTED_FLAG` | 'invalid precommitted flag' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `INVALID_TRUTH_FIELDS` | 'invalid truth fields' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `METRICS_REQUIRE_INDEPENDENTLY_VALIDATED_TRUTH` | 'metrics require independently validated truth' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `MISSING_ADDRESS_OWNER_CLASS` | 'missing address owner class' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `MISSING_EXTRA_OUTPUT_TRUTH` | 'missing/extra output truth' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `MISSING_EXTRA_TRANSACTION_PAYER` | 'missing/extra transaction payer' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `MISSING_INVALID_PAYER` | 'missing/invalid payer' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `MISSING_MISMATCHED_VALIDATED_TRUTH` | 'missing/mismatched validated truth' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `OBJECT` | object with string keys | Stage rank, then canonical traversal above |
| truth_ownership (4) | `OUTPUT_OWNER_PURPOSE_INCONSISTENT_WITH_ADDRESS` | 'output owner/purpose inconsistent with address' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `OWN_OUTPUTS_REQUIRE_TRUTH_VALIDATION` | 'own outputs require truth validation' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `PAYER_INPUT_OWNERSHIP_INCONSISTENCY` | 'payer/input ownership inconsistency' | Stage rank, then canonical traversal above |
| truth_ownership (4) | `REQUIRED_KEYS` | every mandatory key present | Stage rank, then canonical traversal above |
| truth_ownership (4) | `UNIQUE_ARRAY` | unique array members | Stage rank, then canonical traversal above |
| truth_ownership (4) | `UNKNOWN_KEYS` | closed-object field allowlist | Stage rank, then canonical traversal above |
| cohort_structure (5) | `ARRAY` | array shape and declared nonempty requirement | Stage rank, then canonical traversal above |
| cohort_structure (5) | `COHORT_ADDRESS_OWNERSHIP_CONFLICT` | 'cohort/address ownership conflict' | Stage rank, then canonical traversal above |
| cohort_structure (5) | `DUPLICATE_EMPTY_COHORT` | 'duplicate/empty cohort' | Stage rank, then canonical traversal above |
| cohort_structure (5) | `ENROLLMENT_IS_NOT_FIRST_OUTPUT_SLOT` | 'enrollment is not first output slot' | Stage rank, then canonical traversal above |
| cohort_structure (5) | `EXACT_TYPE` | exact scalar type, bool never int | Stage rank, then canonical traversal above |
| cohort_structure (5) | `INCORRECT_CONCEPTUAL_FUTURE_ADDRESSES` | 'incorrect conceptual future addresses' | Stage rank, then canonical traversal above |
| cohort_structure (5) | `INTEGER_RANGE` | declared integer lower bound | Stage rank, then canonical traversal above |
| cohort_structure (5) | `INVALID_ACTOR_COHORT` | 'invalid actor cohort' | Stage rank, then canonical traversal above |
| cohort_structure (5) | `INVALID_BASELINE_CHECKPOINT` | 'invalid baseline checkpoint' | Stage rank, then canonical traversal above |
| cohort_structure (5) | `INVALID_UNREACHABLE_ENROLLMENT` | 'invalid unreachable enrollment' | Stage rank, then canonical traversal above |
| cohort_structure (5) | `MISSING_EXTRA_ENROLLMENT_SLOT` | 'missing/extra enrollment slot' | Stage rank, then canonical traversal above |
| cohort_structure (5) | `OBJECT` | object with string keys | Stage rank, then canonical traversal above |
| cohort_structure (5) | `PROTOCOL_ENROLLMENT_REQUIRES_COMPLETE_ENROLLMENT_MANIFEST` | 'protocol enrollment requires complete enrollment_manifest' | Stage rank, then canonical traversal above |
| cohort_structure (5) | `REQUIRED_KEYS` | every mandatory key present | Stage rank, then canonical traversal above |
| cohort_structure (5) | `UNIQUE_ARRAY` | unique array members | Stage rank, then canonical traversal above |
| cohort_structure (5) | `UNKNOWN_KEYS` | closed-object field allowlist | Stage rank, then canonical traversal above |
| cohort_structure (5) | `UNREGISTERED_OR_EXTRA_ADDRESS_TRUTH` | 'unregistered or extra address truth' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `ARRAY` | array shape and declared nonempty requirement | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `BASELINE_BEFORE_END` | 'protocol enrollment requires t0 before T' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `BOOTSTRAP_ADDRESS_AFTER_T0` | 'bootstrap address after t0' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `BOOTSTRAP_BY_ENROLLMENT_CUTOFF` | 'bootstrap address after t_E' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `CERTIFICATION_KIND` | 'certification requires protocol_enrollment' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `CERTIFICATION_TRUTH_BINDING` | 'certification truth differs from validated evidence' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `ENROLLMENT_ENDPOINT` | f'invalid declared {name} checkpoint' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `ENROLLMENT_MANIFEST_ACTOR_MISMATCH` | 'enrollment manifest/actor mismatch' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `ENROLLMENT_REQUIRES_T_E_T` | 'enrollment requires t_E < T' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `EXACT_TYPE` | exact scalar type, bool never int | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `HISTORY_EXTENDS_BEYOND_T` | 'history extends beyond T' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `INTEGER_RANGE` | declared integer lower bound | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `INVALID_DECLARED_RECEIPT_SOURCE_OUTPOINT` | 'invalid declared receipt source outpoint' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `INVALID_ENROLLMENT_MANIFEST_MEMBERSHIP` | 'invalid enrollment manifest membership' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `INVALID_PRELISTED_BOOTSTRAP_ADDRESSES` | 'invalid prelisted bootstrap addresses' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `INVALID_RECEIPT_MANIFEST_RECORD` | 'invalid receipt manifest record' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `MANIFEST_ACTOR_ADDRESS_OWNERSHIP_MISMATCH` | 'manifest actor/address ownership mismatch' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `MANIFEST_ENROLLMENT_PURPOSE_MISMATCH` | 'manifest enrollment purpose mismatch' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `OBJECT` | object with string keys | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `PROTOCOL_COHORT_INCLUDES_CHANGE_INVOICE_PAYMENT_OR_NON_ENROLLMENT_PURPOSE` | 'protocol cohort includes change/invoice/payment or non-enrollment purpose' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `PROTOCOL_ENROLLMENT_CANNOT_BE_UNREACHABLE` | 'protocol enrollment cannot be unreachable' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `RECEIPT_AFTER_T_E` | 'receipt after t_E' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `RECEIPT_DOES_NOT_OCCUR_AT_SCHEDULED_FIRST_APPEARANCE_SLOT` | 'receipt does not occur at scheduled first-appearance slot' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `RECEIPT_INPUT_DIFFERS_FROM_DEDICATED_SOURCE_OUTPOINT` | 'receipt input differs from dedicated source outpoint' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `RECEIPT_MUST_BE_COMMITTED_IN_ADVANCE_AND_UNCONDITIONAL` | 'receipt must be committed in advance and unconditional' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `RECEIPT_MUST_PAY_EXACTLY_ONE_FRESH_COHORT_OUTPUT_WITH_NO_CHANGE` | 'receipt must pay exactly one fresh cohort output with no change' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `RECEIPT_MUST_SPEND_EXACTLY_ONE_INPUT` | 'receipt must spend exactly one input' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `RECEIPT_PRECOMMITTED_FLAG_CONTRADICTS_MANIFEST` | 'receipt precommitted flag contradicts manifest' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `RECEIPT_SOURCE_OUTPOINT_CREATED_AFTER_T0` | 'receipt source outpoint created after t0' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `RECEIPT_SOURCE_PRINCIPAL_MUST_HAVE_CLASS_SOURCE` | 'receipt source principal must have class source' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `REQUIRED_KEYS` | every mandatory key present | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `REUSED_ENROLLMENT_RECEIPT_ADDRESS` | 'reused enrollment/receipt address' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `REUSED_RECEIPT_ADDRESS_IN_CONFIRMED_HISTORY` | 'reused receipt address in confirmed history' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `REUSED_RECEIPT_SOURCE_ADDRESS_OUTPOINT` | 'reused receipt source address/outpoint' | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `UNIQUE_ARRAY` | unique array members | Stage rank, then canonical traversal above |
| protocol_enrollment (6) | `UNKNOWN_KEYS` | closed-object field allowlist | Stage rank, then canonical traversal above |
| reporting (7) | `ALTERNATE_DECLARATION` | 'unknown alternate cohort target' | Stage rank, then canonical traversal above |
| reporting (7) | `ARRAY` | array shape and declared nonempty requirement | Stage rank, then canonical traversal above |
| reporting (7) | `B3_DECLARATION` | f'{location}: reporting b3=false requires null' | Stage rank, then canonical traversal above |
| reporting (7) | `CHECKPOINT_LABEL_SUFFIX` | 'invalid named checkpoint report label' | Stage rank, then canonical traversal above |
| reporting (7) | `EXACT_TYPE` | exact scalar type, bool never int | Stage rank, then canonical traversal above |
| reporting (7) | `INTEGER_RANGE` | declared integer lower bound | Stage rank, then canonical traversal above |
| reporting (7) | `OBJECT` | object with string keys | Stage rank, then canonical traversal above |
| reporting (7) | `REPORTING_B3_REASON_INCONSISTENT_WITH_EXPECTATIONS` | 'reporting B3 reason inconsistent with expectations' | Stage rank, then canonical traversal above |
| reporting (7) | `REPORTING_FULL_HISTORY_B3_REASON_INCONSISTENT` | 'reporting full-history B3 reason inconsistent' | Stage rank, then canonical traversal above |
| reporting (7) | `REPORTING_NAMED_CHECKPOINTS_INCONSISTENT_WITH_EXPECTATIONS` | 'reporting named checkpoints inconsistent with expectations' | Stage rank, then canonical traversal above |
| reporting (7) | `REPORT_CHECKPOINT` | 'unknown reporting checkpoint transaction' | Stage rank, then canonical traversal above |
| reporting (7) | `REPORT_LABEL_COLLISION` | 'report label conflicts with built-in or declared report field' | Stage rank, then canonical traversal above |
| reporting (7) | `REQUIRED_KEYS` | every mandatory key present | Stage rank, then canonical traversal above |
| reporting (7) | `UNIQUE_ARRAY` | unique array members | Stage rank, then canonical traversal above |
| reporting (7) | `UNKNOWN_KEYS` | closed-object field allowlist | Stage rank, then canonical traversal above |

The same taxonomy is machine-readable in the observer package rejection_contract.json and hash-bound by the freeze record. Taxonomy changes require a new schema/observer candidate and review. Uncontrolled exceptions are never assigned a controlled code.
