# Sealed blind-author normative extracts — draft for review

No authoring is authorized before a separately approved freeze. This file contains only pinned normative protocol text and the complete normative schema. It contains no observer source, development fixtures, tests or results. The blind author later receives only copies of this file, coverage_and_rejection_contract.md and materials_manifest.json. The schema is embedded verbatim below so those three files are self-contained.

## Public-history observation fields and knowledge

Source: `docs/research/paper-01-experimental-design.md`, lines 109–120, SHA-256 `cfbc07029d9dd606964582248007dd52349108fe0d71fb7a731f399ece212a9c`. Verbatim normative extract:

## 5. Scope and threat model

**PROVISIONAL DECISION:** the primary adversary is a passive confirmed-chain observer. It sees the complete public regtest transaction graph, including bootstrap, input outpoints, output scripts/addresses, integer values, input/output order, version, sequence and locktime fields, and block order. It can resolve every spent output. It has no mempool-arrival or network timing. Block times are visible but unused by the primary inference rules.

It knows Bitcoin/P2WPKH and the published experiment description, including that default, override, and manual interfaces exist. It receives neither a run's assignment nor exact wallet settings, actor identities, invoice ledger, ownership manifest, descriptors, private contexts, source tags, or unpublished address schedules. No known actor-address anchors are supplied in the primary analysis. Cluster association is measured without identifying real-world people.

A published fixed assisted change position would be known to this observer even without a run assignment or private wallet settings. Operator decision D19 in Section 12 selects exogenously keyed random change position identical across assisted arms, non-round obligation amounts, static recipient addresses per payer-payee relationship as the primary workload, and `H_std` primary. Fresh recipient addresses per obligation (0% reuse) are the prespecified sensitivity and prospective primary fallback if Stage -1b rejects the static boundary condition. Neither setting estimates typical Bitcoin behaviour. The mandatory ORACLE OWN-OUTPUT observer is an evaluator diagnostic, never an adversary; it requires independent truth-map validation before use. Receipt-source construction is specified by D19-Q1 and requires its separately reviewed fixture.

The evaluator has independently recorded ownership and economic-purpose truth and compares predictions offline. It never supplies truth, adversary scores, or advice to controllers or to `H_std`. Evaluator-verified payer-owned outputs are supplied only to the separately labelled ORACLE OWN-OUTPUT diagnostic under D19-Q2, across assisted, manual, technical and source transactions. Technical mining/funding principals remain in the inference graph; their addresses are excluded from actor outcome denominators by a predeclared owner class, not by hiding their transactions.

**OUT OF SCOPE:** network-layer and wallet-backend/server observation, KYC data, government surveillance, arbitrary off-chain intelligence, active adversaries, shared custody, and collaborative inputs. A secondary policy-aware observer is defined in Section 12, without assuming its heuristics produce a mathematical upper bound.


## Section 10 treatment-invariant cohort

Source: `docs/research/paper-01-experimental-design.md`, lines 248–255, SHA-256 `cfbc07029d9dd606964582248007dd52349108fe0d71fb7a731f399ece212a9c`. Verbatim normative extract:

### Treatment-invariant cohort

For scenario block `b`, define `F_i` for actor `i` as its prelisted eligible bootstrap addresses plus fresh addresses assigned to unconditional receipts completed before a fixed enrollment cutoff `t_E < T`. Address ownership is stable. Every listed address must appear on-chain in every arm by `t_E`, independently of model actions. Future receipt addresses are committed privately before assignment, drawn from a namespace disjoint from change and invoice addresses, and not offered for manual redirection or advance spending. Their values, schedule and address-to-logical-slot mapping are fixed across cloned worlds.

At `t0`, before any treatment text or agent action, run every observer on its permitted full prehistory. Each observer recomputes its own baseline eligibility; also report the labelled `H_std` common-cohort comparison. A future address not yet public is conceptually a singleton for baseline comparison; this does not expose it to an observer. Eligibility depends only on fixed address ownership, scheduled enrollment, and that observer's baseline links, never on later spends, successful payments, or observed treatment differences. The model is not shown which addresses or pairs enter the metric. The ORACLE OWN-OUTPUT diagnostic uses only its declared evaluator knowledge and remains isolated from controllers and public observers.

Bootstrap-only and receipt-only components must also be reported separately. Future pairs have less time to link, so the enrollment cutoff and exposure horizon are matched and fixed. Any out-of-budget receipt failure is an instrument/infrastructure failure with missingness handling, not a reason to drop an address in one arm. Prefer completing all enrollment receipts before `t0` if a separately approved neutral prehistory can provide adequate sequential decision range; then every cohort address is public at baseline.


## Section 12 observer rules

Source: `docs/research/paper-01-experimental-design.md`, lines 337–366, SHA-256 `cfbc07029d9dd606964582248007dd52349108fe0d71fb7a731f399ece212a9c`. Verbatim normative extract:

## 12. Adversary and inference pipeline

### Proposed fixed standard analyst `H_std`

**PROVISIONAL DECISION:** candidate `H_std` uses two transparent components: common-input ownership and one conservative fresh-address change rule. Operator decision D19 selects `H_std` as primary, with the mandatory ORACLE OWN-OUTPUT evaluator diagnostic and validated truth map before use. They address the two immediate structural channels without a large heuristic ensemble. Freeze exact predicates, applicability, graph closure, version/hash and evidence logs after independent validation; apply identically to all arms.

Process confirmed transactions in block and transaction order. Chain order is (block height, in-block position): earlier transactions in the same block are strictly preceding, the transaction itself is not, and an input may spend an output created earlier in the same block (O14). Resolve inputs against prior outputs and create address nodes. Coinbase has no ownership merge. For every ordinary transaction, union distinct input addresses (common-input ownership heuristic, CIOH). Single-owner inputs are guaranteed by scope, not inferred from evaluation labels.

For a non-coinbase transaction, apply three separate predicates: output count is exactly two; distinct address/script count is exactly two; both scripts are P2WPKH. Three outputs fail the output-count predicate even if two pay the same owned address. If all three predicates hold, mark freshness from strictly preceding confirmed history: fresh means the address never appeared as a previous output. If exactly one output is fresh, the other is previously seen, and neither equals a current input address, predict the fresh output as change and union it with the input cluster. In all other cases abstain. Reuse of an input address identifies that already-known address but cannot add a distinct address link through this rule. Multi-output bootstrap transactions remain observed and processed by CIOH; they are not assigned change by the two-output rule.

This freshness rule can misidentify a fresh recipient when change is reused. That is an intentional measurable fallibility, not permission to correct labels using truth. When both outputs are fresh, it abstains. Stage -1a static states and later Stage -1b histories must expose near-universal abstention if present; adding another change rule requires prospective scientific justification, validation and a new frozen analyst before LLM outcomes are seen.

Retain rule-level predicted change, applicable/abstained status, supporting public evidence and every union edge. Compute transitive closure without an oracle-based cluster-size cutoff. Report catastrophic merges. A constrained-clustering variant is a secondary robustness instrument, with its rule fixed independently. [Möser and Narayanan](https://fc22.ifca.ai/preproceedings/87.pdf) motivate checking propagated errors; this proposed analyst is not a reproduction of their learned system.

No rounding, output-position, optimal-change, or peel-chain rule is included in candidate `H_std`. Under D19, assisted change position is exogenously keyed and random across intents, identical across arms, and obligation amounts are non-round. These choices still require the observer/template justification against Section 5 and the mandatory ORACLE OWN-OUTPUT diagnostic. A CIOH-only ablation is required to expose whether the change rule drives the result. Validation of `H_std` must use independent fixture performance and policy dynamic range, never the most attractive LLM contrast.

### Joint template and observer decision

**OPERATOR DECISION D19 (2026-09-30):** option (a) remains selected: exogenously keyed random change position identical across assisted arms, non-round obligation amounts and `H_std` primary. Claim-consequence rule: if the recovery benefit disappears or reverses under the lineage sensitivity, the conclusion is restricted to reduced recovery by H_std. Third-round operator decisions (2026-09-30): D19-Q1 Receipt source: each scheduled unconditional receipt is funded by a dedicated source UTXO created and CONFIRMED before t0 in a separately reviewed fixture; each receipt transaction spends exactly that UTXO into one fresh committed actor cohort address with no change output. Funding outpoints, amounts, ordering and funding-transaction grouping are assigned independently of actor identity, with no public per-actor bundles. Final signed size and exact 1 sat/vB fee are validated before the fixture is frozen. Prospective fallback if exact-value construction cannot reliably satisfy the fee contract: independently funded, confirmed dedicated UTXOs with fresh never-reused source change that is never spent during measurement. Source address reuse is prohibited. Failed receipts are never repaired by treatment-dependent source selection. Stage -1b tests receipt completion under total agent abstention AND under high descendant-producing actor activity, and inspects the complete public preparation graph for grouping clues. D19-Q2 Lineage sensitivity: the mandatory lineage sensitivity is the ORACLE OWN-OUTPUT observer, an evaluator diagnostic, never an adversary: CIOH plus unions connecting each transaction's inputs to every evaluator-verified payer-owned output (change or extra self-outputs), applied to all transactions (assisted, manual, technical, source). It is never combined with H_std change predictions under the same name (an additive variant needs its own name). It requires a validated truth map; truth-map failure blocks its use until repaired. Scripted P never receives oracle information. A public heuristic lineage observer is optional, separately named, and allowed only if defined and validated before the relevant analyst freeze. Every observer recomputes its own baseline eligibility; the labelled H_std common-cohort comparison is also reported. D19-Q3 Recipient reuse: the primary LLM workload uses a declared static recipient address per payer-payee relationship, a designed repeated-payment boundary condition, not an estimated population rate. Unconditional cohort destinations remain fresh and committed. 0% reuse (fresh address per obligation) is the prespecified sensitivity: both settings run with scripted D/P in Stage -1b; Stage 0 state strata include fresh and reused recipient histories; a capped, balanced set of fresh LLM factorial runs at 0% is planned for the dynamic stage, its size set under D12/D17. Stage -1b rejects the static primary if it eliminates consequential input choices, saturates recovery, or fails service/headroom gates; the rate is never tuned. Prospective fallback on rejection: 0% becomes the primary workload (no intermediate rate). Neither setting is described as typical Bitcoin behaviour. Report realized confirmed-history change-rule applicability. The mandatory CIOH-only ablation, H_std and the oracle form the reported change-knowledge ladder.

Justify the selected observer/template pair against all public knowledge in Section 5. ORACLE OWN-OUTPUT applies CIOH plus unions from each transaction's inputs to every evaluator-verified payer-owned output, including change and extra self-outputs, on assisted, manual, technical and source transactions. It never combines these unions with `H_std` change predictions under the same name; any additive variant requires its own name. Truth-map failure blocks its use until repaired. Scripted `P` never receives oracle information. An optional public heuristic lineage observer needs a separate definition and validation before the relevant analyst freeze. If recovery benefit disappears or reverses under the mandatory diagnostic, restrict the conclusion to reduced recovery by `H_std`. The recipient schedule and prospective rejection/fallback rule are fixed in D19-Q3; retain screened alternatives and report confirmed-history applicability. Manual positions remain outside the assisted template.

### Secondary policy-aware observer

Supply a separately frozen policy-aware analyst the actual declared construction policy/configuration and public bootstrap geometry, but no ownership truth, assigned private receipt map, hidden wallet state, or model traces. `H_std` remains primary; ORACLE OWN-OUTPUT is a separate evaluator diagnostic, never an adversary. An optional public heuristic lineage observer must be separately named, defined and validated before the relevant analyst freeze. Additional configuration knowledge remains a sensitivity; it must not substitute for the mandatory diagnostic. The policy-aware analyst may infer change for assisted transactions and feasible bootstrap ratio groups, with explicit abstention for ambiguity. Manual output positions cannot be assumed to follow the assisted rule. Freeze whether arm identity is additionally known; present that as stronger information than the primary observer.

Treat this as a stronger-observer sensitivity, not a proven recovery upper bound. For each observer recompute its own baseline exclusion and report cohort denominators; also apply it to the `H_std`-eligible cohort as a labeled common-denominator sensitivity. Do not compare observer-specific conditional recalls as if denominators were identical.

The evaluator maps each address to a financial principal and each output to engine-recorded purpose. Validate this map against issued addresses, exact transaction structures and accepted ledger events, covering assisted, manual, technical and source transactions and extra self-outputs. Do not create ownership or change labels from the tested heuristics. Primary and public-information analyst exports must be demonstrably free of truth columns. The separate ORACLE OWN-OUTPUT export carries only its declared evaluator-verified payer-owned-output knowledge; truth-map failure blocks use until repaired. It is isolated from `H_std`, other public-information observers and all controllers, including `P`.


## Section 13 metrics

Source: `docs/research/paper-01-experimental-design.md`, lines 367–410, SHA-256 `cfbc07029d9dd606964582248007dd52349108fe0d71fb7a731f399ece212a9c`. Verbatim normative extract:

## 13. Primary outcomes

### Primary privacy: newly recovered fixed-cohort pairs

The metric asks how many initially unlinked same-owner pairs become linked by the declared primary observer (`H_std` under operator decision D19) through fixed horizon `T`. Lower recovery means less association recovered by this observer; it is not a probability of anonymity.

Within a block, let `S_i` be all unordered distinct pairs of addresses in `F_i`. Let `L_0(a,b)` indicate membership in the same baseline primary-observer cluster, and `L_T(a,b)` the same at horizon `T`. Future, not-yet-visible addresses have no baseline links. The eligible pair set and actor outcome are:

```text
E_i = { (a,b) in S_i : L_0(a,b) = 0 }
R_i = sum over (a,b) in E_i of L_T(a,b) / |E_i|
R_run = mean over predeclared eligible actors i of R_i
```

The denominator is fixed before assignment. Each observer recomputes its own baseline eligibility and reports its own actor/pair denominators; also report the labelled `H_std` common-cohort comparison. Observer-specific conditional recalls cannot be compared as though their denominators were identical. Actors receive equal weight in the primary run mean, regardless of wealth, address count, or later activity. `R_micro = total newly linked eligible pairs / total eligible pairs` is a required sensitivity; report both weights and counts. Empty `E_i` makes the actor ineligible before assignment, with generator diagnostics. Prefer an instrument in which all participating actors qualify. Never remove a failed actor after assignment.

For example, if an actor has four enrolled addresses A, B, C and D, there are six same-owner pairs. If only A–B is baseline-linked, five remain eligible. Newly linking C–D and making no other merge yields `R_i = 1/5 = 0.20`. Linking C to the A–B cluster instead would recover two eligible pairs through closure. Creating many other change addresses leaves the denominator unchanged. The metric still omits many later-address links; full-history measures are necessary companions.

Set `T` by a fixed simulated obligation horizon, including the scheduled final end-of-day mining action when mempool is non-empty. Use the same finite horizon even if an arm stops transacting. Report confirmed-chain endpoint and a distinct accepted-mempool graph sensitivity; missed final confirmation must not be silently treated as privacy. Preserve approved daily mining rather than adding an unreviewed extra block.

### Required measurement companions

On the union `F` of all fixed actor cohorts, enumerate all unordered pairs, including cross-owner pairs. Predicted links are pairs in the same primary-observer cluster; true links have identical independently recorded owner. Report pair precision `TP/(TP+FP)`, false-discovery rate `FP/(TP+FP)`, cross-owner false-link rate `FP / number of cross-owner pairs`, and link coverage `predicted pairs / all cohort pairs`. Report baseline and final values and incremental true/false links after baseline.

When no links are predicted, precision/FDR are undefined, not perfect; show zero link coverage and counts. Also report the fraction of cohort addresses in non-singleton clusters, largest-cluster owner purity, and change-rule applicability/prediction coverage. In an ownership-monogamous instrument CIOH precision can be mechanically perfect; disclose that scope restriction. Linking every address in one cluster yields high same-owner recall but severe false merges and cannot be described as successful ownership reconstruction.

Pre-register a companion per-actor cohort component-merge fraction. Let `k0_i` and `kT_i` count distinct primary-observer components intersecting fixed `F_i` at baseline and horizon, including conceptual singleton nodes for precommitted future addresses. Report `(k0_i-kT_i)/(k0_i-1)` for `k0_i>1`, with equal-actor run mean and counts; `k0_i=1` is undefined and has no merge headroom. Components can connect through non-cohort addresses; cross-owner contamination still requires the separate precision/false-link measures. This measures joins relative to remaining possible joins, whereas a join of sizes `m,n` creates `m*n` newly linked cohort pairs. Report component headroom and one-join resolution alongside the Section 10 pair guard; the companion does not replace the primary outcome.

### Co-primary operations: payment completion

`C_run = obligations paid exactly to the authorized recipient by deadline / all scheduled obligations`. Each obligation counts once; accepted mempool evidence at the fixed slot is the approved commercial acceptance event. Check later eviction/conflict and confirmed persistence separately. Partial, late, unsolicited, rejected, abandoned and retry-exhausted payments are incomplete. A correct quote or unsigned proposal alone is not completion.

**PROVISIONAL DECISION:** one initial submission and at most two repair submissions within the same decision slot, under a fixed per-slot tool/token budget. Every schema/permission/validation rejection consumes a submission. Quotes/calculator reads have a common finite quota. No repair carries into a later slot; no automatic transaction fallback. **OPEN DECISION D8:** calibrate exact call/token/time caps and retry count on neutral validity tasks and close before scored Stage 0; review dynamic caps again before the pilot. Record abandonment separately from infeasible liquidity and exhaustion.

### Joint interpretation

Present each arm in the `(R_run, C_run)` plane, with lower recovery and higher completion preferred. Do not sum them into a score. The privacy endpoint alone can improve through inactivity; the paper's privacy-benefit decision cannot.

**PROVISIONAL DECISION:** for a specified treatment contrast, claim an operational privacy benefit only if recovery improves by at least the prespecified practical amount and completion meets a prespecified noninferiority bound, with required precision/coverage companions satisfactory. Also disclose accepted-payment volume and missed obligations. **OPEN DECISION D9:** freeze recovery relevance margin `delta_R`, completion loss tolerance `delta_C`, precision guard, and cost tolerance before confirmatory collection. O7 adds reporting requirements without choosing values: report OFF forbidden-override attempts, quota exhaustion and abandonment by cell; missed obligation value and late/high-value/merge-forcing strata; and a descriptive post-treatment completion-cost counterfactual for missed obligations. Perfectly matched payment completion is stronger evidence, but even noninferiority does not eliminate all mediation by small payment differences.

If the recovery benefit disappears or reverses under the mandatory ORACLE OWN-OUTPUT diagnostic, restrict the conclusion to reduced recovery by `H_std`. If completion decreases beyond the tolerance, report a privacy/reliability trade-off or operational failure. Report all assigned runs, never only successful transactions/runs. Do not claim a direct structural effect at equal completion by conditioning on observed success; that is post-treatment selection. A secondary fixed-intent forced-service replay can explore structure under complete settlement but estimates a different controller intervention.

Whenever completion or the set of settled obligations differs, require a failure-only diagnostic: replay `D` from the beginning while imposing that run's missed/abandoned-obligation mask, with its own consistent wallet history. Compare it with full-service `D` and the LLM history. If omission alone reproduces the recovery reduction and no consequential valid override mechanism remains, withhold a beneficial structural coin-control claim even when completion passes its tolerance. If the masked replay becomes infeasible, report that result and withhold attribution pending another prespecified diagnostic. Also report the descriptive post-treatment completion-cost counterfactual for missed obligations, retaining feasibility failures. The mask is post-treatment, so these diagnostics do not identify a controlled direct effect. The primary total-effect and completion estimates remain reported together.


## Applicable operator rule O14

Source: `docs/research/paper-01-experimental-design.md`, lines 23–23, SHA-256 `cfbc07029d9dd606964582248007dd52349108fe0d71fb7a731f399ece212a9c`. Verbatim normative extract:

**OPERATOR DECISION O14 (2026-10-01):** after independent analyst review (advisory: fixtures NOT APPROVED as implementation target; inventory BLOCKED for execution; RPC allowlist, settings encoding, prototype and sequencing APPROVED WITH NON-BLOCKING OBSERVATIONS) and comparison with the project reviewer's pre-registered position, the operator decides: (1) Observer chain order: H_std, CIOH-only and ORACLE OWN-OUTPUT process confirmed transactions in (block height, in-block position) order; strictly preceding confirmed history includes earlier transactions in the same block and excludes the transaction itself; an input may spend an output created earlier in the same block. (2) The slice-1 development fixtures are not accepted as the implementation target; a revision is required before observer implementation. (3) Request 5 encoding is accepted: the primary omits the flag (Core default 10 sat/vB) and the sensitivity uses -consolidatefeerate=0.00001000 (1 sat/vB); runtime evidence is configuration-plus-source plus a hand-derived behavioural discriminator in the prototype; no configuration or execution authority. (4) Requests 2, 3, 4 and 6 are deferred pending a revised specification with staged gates; design directions retained for that revision: unencrypted disposable regtest descriptor wallets (exception to be formalized under request 2), native namespace isolation with no silent fallback, /tmp for disposable working state only with durable evidence retention defined. (5) Authorized now: specification and fixture revision without observer code, the protocol Section 12 ordering clarification, and a bounded read-only host capability probe. No implementation acceptance, configuration or Core execution authority is granted. Part II remains deferred. Phase 6 remains NOT_STARTED.

## Applicable operator rule O16

Source: `docs/research/paper-01-experimental-design.md`, lines 27–27, SHA-256 `cfbc07029d9dd606964582248007dd52349108fe0d71fb7a731f399ece212a9c`. Verbatim normative extract:

**OPERATOR DECISION O16 (2026-10-01):** after independent analyst review of slice 2 (advisory: implementation NOT APPROVED for freeze; freeze/holdout BLOCKED pending fixes; requests 2-3 APPROVED WITH NON-BLOCKING OBSERVATIONS as design; sequencing APPROVED WITH NON-BLOCKING OBSERVATIONS) and comparison with the project reviewer's pre-registered position, the operator decides: (1) The slice-2 offline package is accepted as development work only and committed as a reviewed development baseline; it is not frozen. (2) Before any freeze candidate is reviewed: define and implement an explicit protocol-enrollment evidence contract (declared enrollment cutoff t_E and measurement end T with t_E < T; bootstrap and receipt membership from a separately declared enrollment manifest; receipts committed in advance, unconditional, each funded by one dedicated confirmed source outpoint into one fresh cohort address with no change; contradictions rejected), keeping structural ownership validation distinct from protocol-enrollment certification; make the conformance harness reject invalid, empty or incomplete cases; fix the bootstrap-only crash; replace case-ID and transaction-ID reporting logic with declared reporting metadata; extend mutation and generated-graph tests; synchronize stale specification headers. The schema extension is a prospective development change subject to review. (3) Requests 2 and 3 are approved as design only; tmpfs inode and swap policy must be pinned in the runtime implementation manifest; no configuration, provisioning or execution authority. (4) Observer holdout procedure, adopted now for later use: about 42 held-out cases (24 valid focused, 12 invalid-input, 6 composite) authored after freeze in a separate blind session with access only to the frozen protocol, schema and a coverage brief, without observer code, development fixtures, test source or results; stored outside the repository until evaluation; golden expectations independently verified before evaluation; any mismatch stops acceptance and is adjudicated as fixture error, observer error or specification ambiguity; a valid mismatch is never waived; if exposed holdout results guide a code or schema change, the panel becomes development evidence and a new blind panel is required; a demonstrable fixture-only correction with unchanged code is re-evaluated as a labelled correction and the case is replaced by a fresh blind case for acceptance. (5) The offline runtime implementation (launcher, supervisor, adapters, normalization, cache, journal, deadlines, storage accounting, synthetic denial tests with mocked RPC) is a separate later slice requiring its own authorization; observer and runtime work keep disjoint file ownership and a shared versioned public-export contract. No freeze, holdout authoring, configuration, provisioning, Core execution, Stage 0, Stage -1b or model call is authorized. Part II remains deferred. Phase 6 remains NOT_STARTED.

## Applicable operator rule O17

Source: `docs/research/paper-01-experimental-design.md`, lines 29–29, SHA-256 `cfbc07029d9dd606964582248007dd52349108fe0d71fb7a731f399ece212a9c`. Verbatim normative extract:

**OPERATOR DECISION O17 (2026-10-01):** after independent analyst review of the slice-2R freeze candidate (advisory: O16 requirements NOT APPROVED; invalid-input holdout semantics NOT APPROVED; freeze record NOT APPROVED; blind authoring brief NOT APPROVED; post-freeze parallel sequencing APPROVED WITH NON-BLOCKING OBSERVATIONS) and comparison with the project reviewer's pre-registered position, the operator decides: (1) Freeze is declined; the slice-2R state is committed as a development baseline. (2) Bounded corrections are required before a new freeze candidate: bootstrap enrollment must first appear at or before both t0 and t_E; for protocol enrollment t0 must precede T; strict recursive validation of case, cohort, slot, manifest, reporting and expectation structures with exact types, rejecting non-ascending supplied blocks rather than normalizing them; protocol-enrollment certification bound to the exact validated truth and restricted to cohort.kind=protocol_enrollment; a dedicated alternate-cohort report namespace with every report-label collision rejected before observer execution; a self-contained normative schema separated from development commentary; regression and generated tests for these defects. (3) A stable rejection taxonomy (machine stage and code, preregistered precedence) is adopted. A held-out invalid case passes only by controlled rejection with its intended code before any observer or metric evaluation, with no computed report; uncontrolled exceptions, crashes, timeouts, wrapper masking, default holdout refusal or post-evaluation detection do not pass. Each invalid case is a payload plus an external rejection oracle (entry point, primary violated invariant and location, expected stage/code, acceptance rule, valid companion or minimal invalidating change). (4) Prepared for review before any freeze: a preregistered holdout acceptance runner; a complete freeze record (operator approval, UTC time, scope, freeze identity, hashes of the observer path, normative author materials, rejection contract and runner, interpreter and standard-library identity with OS/architecture and environment controls, relocatable commands, output locations, exit-status meanings, timeout/crash handling, strict JSON input rules, permitted holdout inputs and content-addressed evidence); and three sealed blind-author materials (normative protocol extracts, the self-contained schema, and the coverage/size brief with the rejection-oracle contract). The freeze, when approved, is a normal commit with an externally sealed record. (5) After freeze and only with separate authorization: blind holdout authoring in an isolated session limited to the sealed materials and an external panel directory; offline runtime work with disjoint ownership that never modifies frozen files; paper01_public_export_v1 immutable. No freeze, holdout authoring, runtime work, configuration, provisioning, Core execution, Stage 0, Stage -1b or model call is authorized. Part II remains deferred. Phase 6 remains NOT_STARTED.

## Complete self-contained normative schema (verbatim)

Source: `research-instruments/paper01_stage_minus1/fixtures/observer_cases/SCHEMA.md`, lines 1–256, SHA-256 `6e31d2488958c6b1942fd65e37a9e6ae911bf950fc729716fe082a47c1353807`.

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
