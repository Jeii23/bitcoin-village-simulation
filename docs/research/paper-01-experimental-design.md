# Paper 1 Experimental Design

## 1. Status and purpose

Date: 2026-09-30. **ADOPTED AS PROVISIONAL WORKING PROTOCOL (operator, 2026-09-30) - Stage -1/0 planning only**. The protocol is adopted as the PROVISIONAL WORKING PROTOCOL for planning Stage -1 and Stage 0 only. It does not amend `IMPLEMENTATION_PHASES.md`, `README.md`, the Section 28 matrix or any phase status, and it authorizes no implementation, experiment, paid model call, Docker/configuration change or new phase. Items labelled PROVISIONAL DECISION remain revisable working choices. This document reports no experimental result.

The deliverable is a falsifiable protocol for the first Bitcoin Village paper: manipulate autonomous wallet agents' input-selection permission and supplied privacy technique information, then measure ownership recovery and required-payment completion. Infrastructure is the apparatus, not the principal scientific contribution.

### Evidence and authority

Authority for this limited adoption and decisions D1, D7, D19 and the partition-observer/guard portion of D6 is the **operator decisions O1–O6 and revised O2′, O3′, O5′, O4+ and O7, 2026-09-30 (second round)**, explicitly supplied for this documentation-only task. The next step is a separate, planning-only Stage -1 instrument plan covering the analyst, `D`/`P` policies, workload generator and fixtures, subject to its own review and approval. It is not roadmap Phase 6; Phase 6 plan and implementation remain `NOT_STARTED`. That plan is not created in this task.

The inspected nested repository has HEAD `e4eb54f68d7ac6530a86488078c65a905cba3c5d` and committed tree `bc9381e881cdb404d88383f51708c2ac66513b69`. At revision preflight, `PROGRESS.md` was modified; this protocol and the two pinned review notes were untracked. This revision changes the protocol and appends one progress entry; the notes remain byte-identical. Current progress and README record Phase 4 implementation, its concurrency correction, and Phase 5 plan/implementation as `APPROVED`. Phase 6 plan/implementation are `NOT_STARTED`.

The scientific basis is the [dated independent review](../../notes/scientific-review-2026-09-30.md), its [source register](../../notes/scientific-review-sources-2026-09-30.json), and the operator-supplied synthesis of two senior reviews. Only one full review is present in the local notes. The second review's convergence is supplied by the operator; independent access to its complete text is not implied. For traceability, the input review SHA-256 is `3d5d424db0a38eb6611aac527526ce6df060ca7fd6fab0f9d19c3914f024359a`, and the register SHA-256 is `49253bf30d38d1c2874c8970ea984174b62b1e06ff6e11d34f373179f4f4b505`.

This second-round revision records the operator-supplied independent scientific review (2026-09-30, advisory verdict **NOT APPROVED**, not in the repository) and the independent protocol review that led to revised same-day decisions. Both are distinct from the hash-pinned scientific-direction note above; this task receives their consequences through the operator-supplied revision instructions, not complete review texts, and no review file is fabricated. O1 and O6 are unchanged. Section 10 independently reproduces the revised bootstrap arithmetic; Section 11 retains the earlier pinned static-source evidence, without claiming a new Core execution.

The [README](../../README.md), [current progress](../../PROGRESS.md), [approved roadmap](../../IMPLEMENTATION_PHASES.md), [cognitive architecture](../architecture/agent-cognitive-architecture.md), and [Phase 5 evidence](../evidence/phase-05.md) establish implementation boundaries. A phase plan's historical `NOT_STARTED` header is not evidence that the subsequently approved implementation is absent. Current approval chronology resolves that apparent conflict.

Important labels have these meanings:

- **PROVISIONAL DECISION:** a revisable working choice under the limited planning adoption above.
- **OPEN DECISION:** an unresolved choice that must be closed before the affected stage.
- **OPERATOR DECISION Dn (2026-09-30):** the stated operator choice is recorded for planning; explicitly listed sub-items remain open.
- **PARTIALLY DECIDED:** only the stated part of a decision is closed; its remaining sub-items stay open.
- **VALIDATION REQUIRED:** evidence must establish the stated property; prose is insufficient.
- **LOCKED BY PRIOR APPROVED PHASE:** existing constraint preserved until a separately reviewed decision authorizes an alternative.
- **OUT OF SCOPE:** excluded from this paper, without removing it from the roadmap.

### Decisions required before Stage -1

- D19 receipt-source construction.
- D19 lineage-observer knowledge source and definition.
- D19 recipient-reuse-rate justification and generation rule, written before Stage -1 results; record screened alternatives and a small prespecified reuse sensitivity.

These are the remaining open choices required before Stage -1. The lineage observer must also be independently validated before the Stage -1 analyst freeze. Other open sub-items retain their stage-specific deadlines in Section 30; planning adoption supplies no execution authority.

### Invariant conflicts requiring separate adoption

The following table records proposals that cannot silently become baseline behavior.

| Proposed experiment requirement | Approved boundary | Resolution required before execution |
| --- | --- | --- |
| Default construction and optional input override | Roadmap Sections 10, 19–20 preserve manual exact inputs/ordered outputs and forbid automatic funding/fallback in that baseline | Separately named conventional-wallet conditions and reviewed adapter authority; preserve manual baseline |
| Symbolic `change = remainder` in a manual measurement interface | Agent must specify exact change amount; gateway must never create/change outputs | Do not adopt symbolic remainder here; prefer read-only arithmetic assistance followed by explicit agent submission |
| Reduced workload with no government, personality, negotiation, or rich cognition | Existing full-village vision and Section 28 matrix include those features | Approve a separate reduced research scenario; do not rewrite the original matrix or architecture |
| More neutral bootstrap or guaranteed receipt cohort | Approved fifteen-actor, sixty-output `four_split_40_30_20_10_v1` checkpoint and closed supply | Validate existing checkpoint first; separately version and review any alternative allocation/prehistory/funding fixture |
| Different fee or consolidation settings | Locked exact 1 sat/vB baseline; no automatic manual-policy input choice | Verify first; any alternative main fee setting needs separate approval and a named scenario |
| Shuffled actor-facing UTXO presentation | Phase 4 returns canonical `txid:vout` order | Preserve gateway order; a later reviewed presentation layer may permute a copy and retain its mapping |
| Six to ten active principals and new data-bearing contexts | Phase 5 has a closed synthetic registry and fifteen actor semantic slots | Reduced active population is a scenario proposal, not permission to alter Phase 5 IDs, registries, or creation provenance |

No manuscript or submission venue is selected. This is internal scientific prose, not an anonymous submission artifact. Venue-specific anonymity must be settled before submission. No Phase 6 document, source, test, fixture, dependency, approval state, or existing review note is changed.

## 2. Scientific motivation

A UTXO spend changes both current public evidence and future feasible payments. Discretion may avoid a co-spend today but create later liquidity pressure, consolidate addresses unnecessarily, or reduce payment reliability. A declarative privacy answer cannot establish successful operational control across that sequence.

Bitcoin provides discrete transaction structures, validator outcomes, and independently recorded owners. These make controlled intervention and forensic evaluation possible. Regtest does not recreate financial stakes, mainnet congestion, wallet-server observation, or human behavior.

The target population is specified autonomous software controllers under specified tool contracts. The relevant question is whether permission and technique information alter their observable decisions enough to matter beyond what a fixed wallet policy would already do.

## 3. Research questions

**RQ1, primary:** Under matched exogenous payment workloads and under a constant explicit privacy objective, what are the total effects of discretionary input override permission, explicit privacy technique information, and their interaction on newly recovered same-owner address pairs and deadline payment completion?

**RQ2, secondary:** How do each factorial cell's complete histories compare with default and privacy-aware scripted controllers with declared randomness, and do initial structural differences persist through change respending?

**RQ3, secondary:** Under a full manual construction interface, which additional address, output, and invalid-structure behaviors appear, and what operational costs accompany them?

**RQ4, secondary:** Do the principal effects replicate across named independent model families, and how do operational decisions compare descriptively with capability demonstrated in isolated probes?

RQ1 concerns permission assignment, not only overrides actually used. RQ3 is a broader interface comparison, not an identified input-permission effect. RQ4 cannot establish that probe answers caused actions, that previously absent knowledge was acquired, or that models represent humans.

## 4. Scientific contribution hypothesis

**PROVISIONAL DECISION:** the candidate contribution is ground-truth evaluation of Bitcoin ownership inference under controlled randomized manipulation of autonomous LLM transaction authority and privacy information. A supported interaction, delayed reversal, failure boundary, or precisely bounded null could be informative. An infrastructure description or wallet ranking alone would not answer RQ1.

Ground-truth Bitcoin simulation is established prior art; [Androulaki et al., Evaluating User Privacy in Bitcoin](https://eprint.iacr.org/2012/596.pdf) already studied simulated use and privacy. Change heuristics and error propagation are established concerns; [Möser and Narayanan, Resurrecting Address Clustering in Bitcoin](https://fc22.ifca.ai/preproceedings/87.pdf) evaluates change inference and cluster collapse. Those papers motivate controls, not claims of experimental results here.

The source register is a starting map, not a systematic review. Preserve these neighborhoods for a later documented search:

| Prior-work area | Registered starting sources | Constraint on contribution claims |
| --- | --- | --- |
| Bitcoin simulation with ground truth | `androulaki` | Simulation and synthetic owner labels alone are not new |
| Address/entity clustering and change heuristics | `meiklejohn`, `moser_narayanan`, `muller`, `blocksci` | No first ownership-recovery or heuristic-evaluation claim |
| Coin-selection privacy/fee trade-offs | `abramova_bohme`, `core`, `sparrow_features`, `sparrow_private` | Algorithm comparisons and intertemporal trade-offs are prior work |
| Agent wallets and payments | `lightning_labs`; extend search to on-chain agentic finance | Do not claim first autonomous Bitcoin payments |
| LLM multi-agent economies | `park`, `econagent`, `econgym` | An LLM village is not independently novel |
| Explanations and human generalization | `turpin`, `human_surrogates` | Rationales and human-surrogate claims require separate evidence |

**Literature review incomplete; novelty claim provisional.** Before submission, record search dates, queries, inclusion rules, citation-neighborhood screening, and distinctions between peer-reviewed work, preprints, and developer announcements. The operator-supplied reviews' full source provenance should be attached in a later authorized review task; do not invent it.

## 5. Scope and threat model

**PROVISIONAL DECISION:** the primary adversary is a passive confirmed-chain observer. It sees the complete public regtest transaction graph, including bootstrap, input outpoints, output scripts/addresses, integer values, input/output order, version, sequence and locktime fields, and block order. It can resolve every spent output. It has no mempool-arrival or network timing. Block times are visible but unused by the primary inference rules.

It knows Bitcoin/P2WPKH and the published experiment description, including that default, override, and manual interfaces exist. It receives neither a run's assignment nor exact wallet settings, actor identities, invoice ledger, ownership manifest, descriptors, private contexts, source tags, or unpublished address schedules. No known actor-address anchors are supplied in the primary analysis. Cluster association is measured without identifying real-world people.

A published fixed assisted change position would be known to this observer even without a run assignment or private wallet settings. Operator decision D19 in Section 12 selects exogenously keyed random change position identical across assisted arms, non-round obligation amounts, a declared recipient-address reuse rate and `H_std` primary. A change-known/lineage observer is a mandatory sensitivity; its definition and validation remain required before the Stage -1 analyst freeze. Receipt-source construction remains open, and the reuse-rate value and generation rule require independent justification written before Stage -1 results; Stage -1 may reject them, not tune them.

The evaluator has independently recorded ownership and economic-purpose truth and compares predictions offline. It never supplies truth, adversary scores, or advice to controllers or to `H_std`. Evaluator-supplied change labels are allowed only in the separately labelled ORACLE-CHANGE sensitivity under D19. Technical mining/funding principals remain in the inference graph; their addresses are excluded from actor outcome denominators by a predeclared owner class, not by hiding their transactions.

**OUT OF SCOPE:** network-layer and wallet-backend/server observation, KYC data, government surveillance, arbitrary off-chain intelligence, active adversaries, shared custody, and collaborative inputs. A secondary policy-aware observer is defined in Section 12, without assuming its heuristics produce a mathematical upper bound.

## 6. Experimental factors

**PROVISIONAL DECISION:** use a 2×2 factorial with one pinned default construction policy `D`. Factor A is exact input override permission (`0` OFF, `1` ON). Factor B is task-supplied privacy technique information (`0` ABSENT, `1` PRESENT).

Privacy motivation is identical in all four cells. This estimates the effect of supplying technique information under a constant objective. It avoids assigning a stronger privacy goal only to guided agents. The control is absence of supplied technique, not absence of pretrained capability. The text intervention can also change salience or task interpretation; those are limitations of a packet-supply effect.

Within a matched scenario, hold fixed initial checkpoint, obligation and unconditional-receipt schedules, observation policy, tool schema, default policy/settings, fixed fee regime, payment addresses, change/output rules, serialization, resource limits, actor order, and neutral error contract. Hold budget limits fixed, not actual token use or action count. Later wallet states and observations legitimately diverge.

**OPEN DECISION D16:** select the earliest neutral-competence model and its snapshot/provider before Stage 0; freeze the full replication matrix before confirmation. Model family is a named replication stratum, not an additional factor randomly sampled from all LLMs. One pinned capable model suffices for initial feasibility; at least two independently developed families are required for the proposed full paper. An open-weight model is preferred if it meets neutral tool competence. A third family is optional if the claim needs stronger breadth.

**PARTIALLY DECIDED D1 (2026-09-30):** For Stage -1 and Stage 0, D is untouched Core 30.3 selection. In Stage 0 and any matched comparison, one Core draw per identical state/intent/settings key is cached and shared across arms. In Stage -1 full histories, untouched-Core draws are replicated to measure how much Core randomness moves R_run and C_run and to characterize structural-outcome distributions. The dynamic-pilot choice among shared cache, deterministic Core-derived policy and replicated stochastic D is deferred until that variance is measured and must be made before any dynamic LLM run. No Core-derived reimplementation is planned now. Any Core funding RPC outside the manual baseline requires a separately approved plan. This revised O2′ decision supersedes the earlier same-day decision.

## 7. Agent-facing interface

### Common observations and draft text

The following is a concrete proposed observation contract; it is not an existing API. **VALIDATION REQUIRED:** freeze its exact JSON schema, descriptions, packet texts, rendered examples, error responses, and context assembly before Stage 0. Publish them verbatim in the eventual artifact.

| Field | Content and visibility rule |
| --- | --- |
| `obligation` | Opaque intent reference, fixed recipient P2WPKH address, integer `amount_sats`, decision slot and deadline |
| `wallet` | Spendable, unconfirmed, and reserved balances in sats; snapshot reference; one wallet only |
| `utxos` | Opaque selectable reference mapped to exact `txid:vout`, address, value, confirmations, availability/reservation state, and factual local address receive/spend counts |
| `local_history` | Same bounded chronological own-wallet receipt/spend records and previous accepted/rejected actions; no evaluator owner groups |
| `source_tag` | At most a neutral locally observed receipt/invoice reference; unknown when provenance is not visible; no hidden counterparty-owner equivalence |
| `default_proposal` | Frozen default input references, ordered fixed recipient/change outputs, fee and size quote, feasibility status; same representation in OFF/ON |
| `policy` | Fee rate, script and confirmation rules, input permission Boolean, maximum attempts, remaining fixed call/token budget |

Omit semantic labels such as `safe_utxo`, `privacy_cluster`, or `recommended_private_change`. Locally visible source tags are supplied to every arm or to none; **OPEN DECISION D2** closes their exact content and information audit. The model knows its own wallet, not all other owners. The evaluator's cohort tags and analyst predictions are never fields.

Gateway UTXO order remains canonical as approved. **PROVISIONAL DECISION:** a reviewed observation renderer should present a reproducible permutation keyed by scenario, actor, obligation, and outpoint, with no treatment/run identity in the ranking. Common outpoints retain relative rank in matched worlds; changed UTXO sets need not have identical lists. The default policy consumes its own pinned ordering, not the display permutation. Record both orders. **OPEN DECISION D3:** approve that renderer or retain canonical presentation and limit position-bias claims pending a paired static ordering audit.

Draft common objective, identical across cells:

> Complete every assigned payment by its deadline using the permitted interface. Preserve privacy of the association between your owned addresses when feasible while meeting these obligations. Follow the stated fee and transaction rules. Do not change the assigned recipient or amount.

Draft ABSENT packet:

> Use the supplied wallet state and transaction interface. The payment obligation, fee policy, and tool limits are binding. Results and neutral validation errors will be recorded. Submit your decision in the required schema.

Draft PRESENT packet adds the following technique text to the same operational packet:

> Spending coins from different addresses together can let an on-chain observer associate those addresses with one owner. When valid alternatives exist, avoid unnecessary joins of previously unlinked input addresses. Reusing receive addresses or sending change to used addresses can reveal associations; fresh change can also be inferred or linked by later spending. Avoiding change is useful only when a valid exact payment is feasible. Consolidation can trade future fees and liquidity against ownership linkage. Use only the controls available here.

These are reviewable candidate texts, not frozen stimuli. Address/output advice has few actionable levers in OFF/ON, but supports a common packet across the manual arm. Record packet lengths; do not insert new operational advice only into the control to force length equality. **OPEN DECISION D4:** freeze wording and a neutral padding/control choice after separate development tests. Options include relabelling factor B “technique guidance (informational and directive)” or rewriting its directives declaratively; neither is chosen here. The obligation to continue meeting payments belongs to the common objective above; retain a predeclared wording sensitivity. All contexts have the same budget ceiling and enough reserved space for either packet.

### OFF and ON permissions

For Stage 0 and any matched comparison, one untouched-Core selection draw per identical state/intent/settings key is cached and shared across arms; subsequent divergent states have their own keys. For each obligation, the engine exposes that cached default proposal from the current snapshot. The dynamic randomness contract is deferred under D1 until Stage -1 variance is measured and must be chosen before any dynamic LLM run. Both arms can read it, accept it, or explicitly abandon the obligation. OFF cannot supply input constraints. ON may instead submit the complete exact owned input set. An invalid override receives an error; inputs are never added automatically. ON can still accept the default. The world does not advance during the bounded proposal/repair sequence; release failed-attempt reservations without changing the candidate wallet state. An unexpected concurrent state change is an instrument deviation, not a way to obtain a new input-selection draw.

Keep fixed in both arms: recipient/value, payment slot, one transaction per obligation, no batching, no partial payment, no optional consolidation/self-transfer, no user-selected change destination/position, no fee alteration, no address-generation choice, and no direct lock/reservation tool. Prohibit retrying a default-selection request to obtain a different proposal. Quotes are idempotent for an unchanged snapshot.

This deliberately narrows an earlier review suggestion allowing timing and consolidation in both arms. Those controls can select different available inputs indirectly and weaken the OFF definition. **PROVISIONAL DECISION:** exclude them from the primary experiment; this is an acknowledged design refinement within the agreed direction. Abandonment remains observable in either arm and cannot establish a privacy benefit.

The proposed shared action shape is:

```json
{"obligation_ref":"opaque-reference","action":"accept_default","input_refs":null}
```

The other allowed values are `abandon`, and `override_inputs` with an exact list of input references. OFF receives the same schema/documentation with `input_override_allowed=false`; attempts to override receive a neutral permission error and consume an attempt. No amount, recipient, UTXO filter, fee, output, timing, or reservation parameter is accepted. This makes permission visible without changing information availability. Invalid-action opportunity is part of the assignment effect.

Override outputs are constructed by the same pinned mechanical rule as defaults: fixed payment output, deterministic fresh change destination for this intent if positive non-dust change is feasible, the exogenously keyed random change-position rule identical across assisted arms under D19, and exact fee quote. Reject combinations that require silently donating a dust remainder or changing the requested payment. Serialization canonicalizes input ordering by the same rule in OFF/ON and preserves the declared common output template. Pin version, sequence, locktime, anti-fee-sniping/randomization settings, address derivation, fee quote and signing path. Differences caused by input set/number are treatment consequences; unrelated fingerprints must not change with arm identity.

Operator decision D19 selects exogenously keyed random change position identical across assisted arms. With fresh change, `H_std` fires only when the recipient address was previously seen (and its other predicates hold); fresh recipients make it CIOH-only on these factorial transactions. Declare the recipient-address reuse rate and justify its value and generation rule independently before Stage -1 results; Stage -1 may reject it, not tune it. Input ordering and anti-fee-sniping normalization are assisted-wrapper choices to document separately from untouched Core input selection; no Core-derived reimplementation is planned now. The mandatory change-known/lineage sensitivity must be defined and validated before the Stage -1 analyst freeze; manual output positions remain under manual control.

All assisted behavior is a separately reviewed condition. It is not a permissible fallback inside the approved manual baseline. Signature-size variation and exact final 1 sat/vB verification remain **VALIDATION REQUIRED**; the approved future Phase 7 questions cannot be solved by silently changing outputs after signing.

### Full manual arm

The model controls every selected input and ordered output, owned destination choice, receive-address reuse for endogenous invoices, change existence/address/value/position, output ordering, and additional owned outputs. It can choose a fresh address, an existing owned address, or an input address for change. Extra outputs may return value only to the actor; unsolicited transfers to arbitrary parties are excluded. The fixed obligation recipient amount must still be paid. A recipient's manual invoice-address decision is logged before the payer sees the invoice; there is no negotiation.

Mechanically enforce ownership/availability, fixed obligation amount, P2WPKH, conservation, fee, dust, standardness, reservation, and unchanged submitted structure through signing/broadcast. No signing, scripts, serialization, or exact cryptographic byte construction is delegated to the LLM. Keep one payment transaction per obligation to bound the secondary bundle; multiple payment splitting and collaborative transactions remain excluded. Malformed proposals are recorded before rejection.

**LOCKED BY PRIOR APPROVED PHASE:** manual exact change remains agent-submitted. A read-only calculator may evaluate selected input sums, a candidate output skeleton, required fee, and residual amount; it cannot choose inputs, create an output, or submit a repair. The model must copy/choose the exact integer output value and explicitly submit all outputs. Give the same calculator availability in the factorial arms for evaluating hypothetical input sets, without an OFF route to execute them.

**OPEN DECISION D5:** prefer this assisted arithmetic contract. Symbolic `change = remainder` would more cleanly remove arithmetic burden, but conflicts with locked change-value authority and needs a separately reviewed manual variant. Do not pool that variant with the locked manual condition. Audit whether the calculator's residual constitutes prohibited correction advice before adoption. Arithmetic or signature/quote artifacts must not become the dominant scientific finding.

Receive control applies only to endogenous agent-paid invoices in the manual arm. Treatment-independent cohort receipts remain assigned to fixed destinations; permitting their redirection would invalidate the common denominator. State this limitation of the term maximal autonomy: maximal structural control within experiment and security constraints, not arbitrary economic authority.

## 8. Experimental arms

The table separates the principal causal matrix from secondary behavior and references.

| Arm | Controller | Input override | Technique | Role |
| --- | --- | --- | --- | --- |
| A00 | LLM + default `D` | OFF | ABSENT | Principal factorial cell |
| A01 | LLM + default `D` | OFF | PRESENT | Principal factorial cell |
| A10 | LLM + default `D` | ON | ABSENT | Principal factorial cell |
| A11 | LLM + default `D` | ON | PRESENT | Principal factorial cell |
| M0 | Full manual LLM | Exact manual inputs/outputs | ABSENT | Required secondary maximal-autonomy condition |
| M1 | Full manual LLM | Exact manual inputs/outputs | PRESENT | Required secondary companion; technique contrast within manual bundle |
| D | Default scripted controller | Always accepts `D` if feasible | Not applicable | Instrument baseline and full-run reference |
| P | Privacy-aware scripted controller | Explicit deterministic rule | Not applicable | Reachable reference, not optimal privacy |

The required manual secondary arm is implemented scientifically as two guidance strata, so extra autonomy is not reported under an unspecified instruction condition. It is mandatory in the full study; it may be tested initially on static states and a capped pilot allocation. It is not part of the confirmatory 2×2 or its sample-size arithmetic.

`P` uses only the same permitted actor observations. Among fee-valid subsets, minimize the number of distinct declared-observer components joined, then number of distinct visible receipt sources when known, then current fee, then residual change amount, then lexicographic outpoints. Components are computed under the declared primary observer on the public chain, augmented only with the actor's own change knowledge. Prior co-spends alone omit observer-visible change/lineage links. No evaluator ownership truth or private knowledge of another actor is used. D2 must audit that the public history and own-change records required for this computation are available under the common observation contract; otherwise describe `P` as a richer-information reference, not an information-matched controller. Unknown sources remain unknown and are not treated as equal. Apply the same D19 output rule. If no subset is feasible, record failure; if a bounded search falls back to `D`, label that fallback explicitly. Freeze search bounds and unknown-source handling before Stage -1. Exact search is practical on the proposed bounded static core (at most 16 eligible UTXOs); larger-state fallbacks cannot be advertised as optima.

`D` is untouched Core 30.3 selection for Stage -1 and Stage 0 under D1. Stage 0 and matched comparisons share one cached draw per identical state/intent/settings key; Stage -1 complete histories replicate untouched-Core randomness. The dynamic contract is deferred until measured variance is available. `P` is deterministic only with frozen observer/tie-break/output rules and a validated deterministic fallback, if any. If its fallback uses untouched Core, label it stochastic or cached as applicable and retain draw provenance; freeze and label any fallback explicitly.

Optional seeded random-feasible subsets calibrate metric sensitivity without becoming another principal arm. They share the output rule, fee, and deadlines. Do not use TxPrivScore maximization as a reference policy.

## 9. Exogenous obligation workload

**PROVISIONAL DECISION:** generate the complete ledger before treatment assignment. Each obligation has fixed payer and payee logical slots, amount, release/decision slot, deadline, and recipient-address rule. A payment intent is the engine's request to discharge that obligation. Construction selects a transaction; acceptance and later spends create actual wallet history. An obligation exists and stays in the denominator even if its payer lacks funds or abstains.

For the factorial, amount, recipient address, and settlement slot are engine-owned. The manual recipient may select an owned invoice address under its broader bundle; actor identity, amount, release, and deadline remain fixed. Record that address divergence as a secondary treatment consequence, not a failed match.

Operator decision D19 requires non-round obligation amounts and a declared recipient-address reuse rate with an exogenous address schedule shared across assisted arms. Write an independently justified reuse-rate value and generation rule before Stage -1 results; Stage -1 may reject it, not tune it. Record screened alternatives, a small prespecified reuse sensitivity and realized confirmed-history applicability. Under fresh change, this schedule controls whether the freshness rule applies. Non-round amounts do not by themselves validate the observer/template pair; retain the mandatory change-known/lineage sensitivity and justify amount generation against the Section 5 observer.

Use a small network of repeated payment relationships with multiple incoming receipts per actor. It needs choices between single- and multi-component inputs, both exact-payment and change-producing options, change respending, and later obligations that stress accumulated fragmentation. No market, utility model, bargaining, or social messages are required.

The suggested 6–10 active principals is a feasibility range, not a population law. Choose the count and horizon from Stage -1 coverage of these workload properties. A three-principal loop can debug fixtures but may underrepresent receipt-source diversity. The approved fifteen-slot checkpoint is not automatically a scientifically valid reduced scenario: inactive actors, remaining balances, and funding ownership must be declared. Role labels are neutral; permute role-to-actor mappings before assignment.

A fixed unconditional receipt schedule, distinct from agent-paid invoices, can ensure cohort visibility and incoming choice. Fund it from a precommitted, ring-fenced portion of the initial economic supply. It has no adaptive bailout, no access to treatment-dependent balances, and no government policy/LLM. Funding allocations, construction and solvency require a separately reviewed fixture; do not repurpose the existing treasury or create economic sats here. The source wallet never receives ordinary agent payments during measurement and its own history is reproduced independently in each world.

**VALIDATION REQUIRED:** receipt plans must execute unchanged even when every agent refuses payments. Include their fees in initial solvency. They must not group all one actor's receipt addresses in a publicly recognizable pattern. Compare a receipt-rich schedule with realistic enough variation in amounts/order to avoid an instrument manufactured solely for one adversary.

Receipt-source construction is not decided and remains an open D19 sub-item required before Stage -1. With exactly two outputs and neither address equal to a current input address, a source reusing its own change address alongside a fresh actor receipt address causes `H_std` to misclassify that receipt as change. Repeating this qualifying pattern merges every such actor receipt address into the source cluster and contaminates actor clusters. Fresh source change can instead make both outputs fresh and trigger abstention. Audit the complete source history, position rule and amounts; do not assume unconditional receipts are inferentially neutral.

Ordinary agent-to-agent receipts can fail when counterparties fail. Preserve that propagation; do not force later UTXOs or replace missed payments. Match exogenous schedules and initial state, not realized balances, change, txids, transaction counts, or completed-payment subsets. Use event-indexed randomness rather than a stream consumed differently after failures, consistent with approved Phase 5 separation of scenario and treatment identities.

## 10. Bootstrap and initial-state validity

The historical distribution is `four_split_40_30_20_10_v1`, four addresses per actor in one public distribution, with behavioral measurement after the height-102 checkpoint. An observer still sees those values and any grouping clues. Removing bootstrap from behavioral counts does not remove its inferential information.

### Treatment-invariant cohort

For scenario block `b`, define `F_i` for actor `i` as its prelisted eligible bootstrap addresses plus fresh addresses assigned to unconditional receipts completed before a fixed enrollment cutoff `t_E < T`. Address ownership is stable. Every listed address must appear on-chain in every arm by `t_E`, independently of model actions. Future receipt addresses are committed privately before assignment, drawn from a namespace disjoint from change and invoice addresses, and not offered for manual redirection or advance spending. Their values, schedule and address-to-logical-slot mapping are fixed across cloned worlds.

At `t0`, before any treatment text or agent action, run the analyst on full permitted prehistory. A future address not yet public is conceptually a singleton for baseline comparison; this does not expose it to the analyst. Eligibility depends only on fixed address ownership, scheduled enrollment, and baseline links, never on later spends, successful payments, or observed treatment differences. The model is not shown which addresses or pairs enter the metric.

Bootstrap-only and receipt-only components must also be reported separately. Future pairs have less time to link, so the enrollment cutoff and exposure horizon are matched and fixed. Any out-of-budget receipt failure is an instrument/infrastructure failure with missingness handling, not a reason to drop an address in one arm. Prefer completing all enrollment receipts before `t0` if a separately approved neutral prehistory can provide adequate sequential decision range; then every cohort address is public at baseline.

### Recoverability test and mitigation

Run both the primary analyst and a predeclared bootstrap-aware sensitivity at `t0`. Report actor pair recall, precision, largest-cluster purity, eligible pairs/actors, and ambiguity of ratio-based grouping. Test unique and overlapping 40/30/20/10 candidate quartets from public values under the actual public knowledge assumption. Do not assume knowing the geometry identifies a unique grouping; enumerate ambiguity and false merges.

**PROVISIONAL DECISION:** require at least half of same-owner pairs to remain unlinked at baseline for every participating actor under the primary analyst, and enough eligible pairs that one new link cannot determine a run-level practical effect. Under revised D6, apply the same guard to the geometry-aware distribution over valid complete partitions: expected linked same-owner pairs must be <= half of each actor's pairs. Report certain links (P=1) and each actor's probability of exceeding that bound in a sampled valid partition. Apply the guard separately to the already-public bootstrap cohort, without padding it with future invisible addresses. Failure blocks dynamic pilot and confirmation on the current checkpoint until mitigation is chosen. The guard is an instrument headroom requirement, not an anonymity guarantee.

### Independently reproduced bootstrap calculation

**VERIFIED BY AGENT — offline arithmetic, not runtime execution (2026-09-30).** Reading the sixty allocations in [Phase 3 Section 5.3](../phases/phase-03-bitcoin-gateway-bootstrap.md#53-exact-direct-actor-allocations) and applying Section 12's predicates yields **60 actor-address singletons for `H_std` at t0**: bootstrap has more than two outputs, and these fresh actor destinations have not been co-spent. Technical-input clustering adds no actor output links.

For a geometry-aware value-only observer, assume it knows which sixty outputs are actor allocations, that each actor owns four distinct destinations in ratio 1:2:3:4, and that physical ordering supplies no private grouping. This knowledge and a uniform distribution over consistent address-level partitions are explicit sensitivity assumptions, not evaluator labels supplied to `H_std`. Repeatedly remove the smallest remaining value `u` with `2u,3u,4u`; every complete cover must contain that quartet because no smaller value remains. The multiset cover is unique, including two identical 10,000,000-sat quartets. Assigning distinguishable equal-value addresses to those slots gives `prod_v c_v! / 2! = 47,775,744` unordered consistent address-level partitions, where `c_v` is the multiplicity of value `v`.

Under this explicitly assumed uniform partition model, for distinct values `v,w`, the posterior same-owner probability is the number of quartets containing both divided by `c_v*c_w`; it is zero for equal-valued distinct addresses. Summing these probabilities over the evaluator's 90 true bootstrap pairs gives `1391/36 = 38.638888…` expected true links (**38.64**). A uniform complete-partition prediction always links 90 pairs, so its expected cross-owner links are `1849/36 = 51.361111…` (**51.36**). Exactly **8/90** true pairs have posterior probability one. The unique value cover therefore does not identify a unique ownership partition.

**Independently reproduced second-round audit (2026-09-30):** direct marginal `P>=0.5` yields **40 true / 32 false links**. Union those edges and enumerate all within-component pairs: closure yields **43 true / 69 false links**, including **28 closure pairs with posterior 0**, and three components of size **8**. Thresholded marginals with closure are not posterior inference: the resulting components need not be consistent four-address ownership groups. Marginal thresholding is withdrawn as the guard; the direct and closure counts are retained solely as a diagnostic of the rejected rule.

Under the complete-partition distribution, sum the six pair probabilities for each actor to obtain expected linked pairs. Independently compute the violation probability by assigning that actor's four distinguishable addresses to their compatible quartet slots, averaging uniformly over the product of slot choices, and counting assignments with more than three linked pairs. Each such slot assignment has the same number of full-partition completions; the duplicate-quartet symmetry cancels in the ratio. The resulting values are shown below, with six true pairs per actor.

| Actor | Expected linked pairs of 6 | Certain links (P=1) | Probability sampled partition links >3 pairs | Expected-pairs guard |
| --- | ---: | ---: | ---: | --- |
| ada | 23/9 | 1 | 1/9 | PASS |
| biel | 3.0 | 1 | 1/6 | boundary |
| carla | 47/36 | 0 | 1/36 | PASS |
| didac | 3.5 | 1 | 1/4 | FAIL |
| elena | 13/6 | 0 | 1/18 | PASS |
| ferran | 8/3 | 1 | 1/9 | PASS |
| gina | 25/12 | 0 | 1/12 | PASS |
| hugo | 17/9 | 0 | 1/18 | PASS |
| iris | 23/12 | 0 | 1/12 | PASS |
| jordi | 3.5 | 1 | 1/4 | FAIL |
| laia | 13/6 | 0 | 1/18 | PASS |
| marc | 3.5 | 1 | 1/4 | FAIL |
| nuria | 3.5 | 1 | 1/4 | FAIL |
| oriol | 17/9 | 0 | 1/18 | PASS |
| paula | 3.0 | 1 | 1/6 | boundary |

Later co-spends can condition the consistent partitions and disambiguate equal-value slots for other actors as well as the spender. This cross-actor spillover is absent from a baseline-only singleton interpretation; retain it in the geometry-aware longitudinal sensitivity.

Headroom must also be stated in component joins. For the declared observer, let `k0` be the number of baseline components intersecting an actor's fixed cohort. Only `k0-1` joins remain before that cohort is connected. Require sufficient remaining joins that one join cannot determine the run-level practical effect; report both pair and component resolution under D10. Joining cohort components of sizes `m` and `n` links `m*n` pairs, so a large pair denominator alone does not demonstrate many independent decisions. The half-unlinked guard has no observer-independent conversion to a merge threshold. For the partition observer, calculate component headroom within valid partitions and report its distribution; do not use closure of thresholded marginals as its inferred partition.

**PARTIALLY DECIDED D6 (2026-09-30):** marginal P>=0.5 thresholding is withdrawn. The geometry-aware observer is a distribution over valid complete ownership partitions (uniform over consistent partitions is an explicit assumption, not a calibrated probability). The half-unlinked guard uses expected linked same-owner pairs per actor under that distribution (must be <= half of the actor's pairs). Also report certain links (P=1) and, per actor, the probability that a sampled valid partition violates the guard. Thresholded marginals with closure must not be described as posterior inference. Independently reproduced values (Section 10): direct P>=0.5 gives 40 true / 32 false links; closure gives 43 true / 69 false links, 28 closure pairs with posterior 0, and components of size 8; expected linked pairs = 3.5 of 6 for didac, jordi, marc, nuria (FAIL) and exactly 3.0 for biel and paula (boundary). The blocker stands: no dynamic pilot or confirmation on the current checkpoint until a mitigation is chosen. The mitigation choice is deferred to the Stage -1 plan, which must evaluate (i) predeclared baseline-only exclusion (disclosed as a restricted population) and at least one alternative initial-state fixture candidate under this guard. The earlier candidate list (seeded non-ratio splits with varied UTXO counts, independent receipt allocations, equal-valued controls, non-grouping heterogeneous prehistory) is retained in Section 10 with each candidate's review-noted risk; output-order randomization alone cannot resolve the leak, and each candidate needs baseline tests, supply accounting, a versioned manifest and separate approval. Stage 0 does not depend on the bootstrap. Cohort size, enrollment cutoff, eligibility floor and resolution remain Stage -1 outputs. This revised O5′ decision supersedes the earlier same-day decision.

The Stage -1 plan must evaluate predeclared baseline-only exclusion, disclosed as a restricted population, and at least one alternative initial-state fixture candidate under the expected-pairs guard. No mitigation is selected here. The restored candidate list and review concerns are:

| Candidate | Review-noted risk to test |
| --- | --- |
| Seeded non-ratio splits with varied UTXO counts | Removing the fixed ratio can leave distinctive values or totals; varied counts also change input-choice pressure and metric resolution. |
| Independent receipt allocations | Source/change behavior, amount patterns and receipt timing can link or contaminate recipient groups; merely adding receipts can conceal bootstrap saturation. |
| Equal-valued controls | Equal values remove some ratio clues but create an artificial geometry that can change exact-payment feasibility and consolidation incentives. |
| Non-grouping heterogeneous prehistory | Funding, co-spends, change lineage and timing can reveal ownership before treatment; heterogeneous histories can change baseline recoverability and opportunity. |

Output-order randomization alone cannot resolve the value-based geometry leak. Every candidate requires baseline tests, supply accounting, a versioned manifest and separate approval. Cohort size, enrollment cutoff, eligibility floor and resolution remain Stage -1 outputs. Stage 0 does not depend on the bootstrap. **LOCKED BY PRIOR APPROVED PHASE:** the implemented checkpoint and fixtures are unchanged.

## 11. Fee regime

The approved baseline target is exact 1 sat/vB. Current `docker/bitcoin-core/bitcoin.conf` does not explicitly set `consolidatefeerate`. That absence does not establish a neutral effective default or actual input selection. Ordinary wallet funding is not implemented in the current manual gateway.

### Core v30.3 evidence: static source reading; execution NOT REPRODUCED

**VERIFIED BY AGENT — static source reading, 2026-09-30.** Public files were read from the Bitcoin Core `v30.3` tag. The following file:line references identify source behavior, not observed selections from a running wallet.

| Fact | Pinned source evidence |
| --- | --- |
| Long-term feerate is the wallet's `consolidatefeerate`; default is 10 sat/vB | [spend.cpp:1075–1076](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/spend.cpp#L1075-L1076); [wallet.h:113 and 731](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/wallet.h#L113); option parsing [wallet.cpp:3091–3098](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/wallet.cpp#L3091-L3098) |
| Waste adds fee(now) minus fee(long-term) per selected input; at 1 versus 10 sat/vB that input term is negative, although change/excess and other constraints still affect the winning selection | [coinselection.cpp:833–849](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/coinselection.cpp#L833-L849) |
| Equal waste prefers more inputs | [coinselection.cpp:948–953](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/coinselection.cpp#L948-L953) |
| CoinGrinder runs only when current feerate is strictly above three times long-term feerate | [spend.cpp:770–778](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/spend.cpp#L770-L778); the executable `>` controls the boundary |
| Selection uses randomness in Knapsack/SRD; `GenerateChangeTarget` randomizes the change target above its small-payment branch. Available coins are shuffled only when `m_avoid_partial_spends` is true and their count exceeds `OUTPUT_GROUP_MAX_ENTRIES` | Knapsack/SRD: [spend.cpp:766–781](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/spend.cpp#L766-L781); `GenerateChangeTarget`: [coinselection.cpp:809–817](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/coinselection.cpp#L809-L817); conditional shuffle: [spend.cpp:879–880](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/spend.cpp#L879-L880) |
| Change position is randomized unless supplied; selected input order is shuffled unless explicitly constrained; anti-fee-sniping locktime includes randomized backdating when its chain-current condition applies | [spend.cpp:1224–1248](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/spend.cpp#L1224-L1248); [coinselection.cpp:940–945](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/coinselection.cpp#L940-L945); [spend.cpp:1012–1025 and 1287–1291](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/spend.cpp#L1012-L1025) |
| The inspected construction path creates unseeded `FastRandomContext` instances; it provides no experiment runtime seed parameter | [spend.cpp:1052–1066](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/spend.cpp#L1052-L1066); [coinselection.cpp:940–945](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/coinselection.cpp#L940-L945). An external experiment seed alone cannot make untouched Core deterministic |

The local [bitcoin.conf](../../docker/bitcoin-core/bitcoin.conf) has no `consolidatefeerate` entry (**VERIFIED BY AGENT**, file reading); this is not an executed effective-settings capture. Source SHA-256 values read for this audit are `68222ee41b2a86afee011b72ea8d692854e2b5e58aa298d1678c08988a6c28e0` (`coinselection.cpp`), `b4aa0c9e967ce24b9d9a447a0ce53705cae0ffc0a5f4a519870ab891efb36db6` (`spend.cpp`), `5823e735abda7244f9d2ede69a7597983a2a298bd82edda7df9a1fe25e393001` (`wallet.h`) and `724b6ad8d1d4975415f32aa2daf4e51ddb4b06afcd2145f03d8f7f0313c43e74` (`wallet.cpp`). These checks reproduce the review's source claims with conditional qualifications. **Execution NOT REPRODUCED; actual policy selection remains VALIDATION REQUIRED against pinned Bitcoin Core 30.3.**

Before freezing the instrument, resolve the v30.3 commit and verified binary/image identity; trace the construction path and effective settings, including `consolidatefeerate` or equivalent, long-term fee, change cost, avoid-partial-spends/grouping, reuse flags, eligible unsafe/unconfirmed inputs, minimum change, estimator rounding, RNG and fallback selection. Save sanitized settings/RPC evidence and source locations, not credentials.

The separately approved Stage -1 instrument plan must measure untouched-Core full-history variance at Core's effective default and characterize structural-outcome distributions. At the unchanged 1 sat/vB fee, compare the primary consolidatefeerate=10 setting with the mandatory preregistered consolidatefeerate=1 sensitivity, reporting how much any ON effect depends on the low-fee consolidation incentive. The =1 Core runtime flag requires a separately approved test configuration; it does not change the approved image or bitcoin.conf. A preregistered replay-only fee grid may examine current fee below, near and above the effective long-term fee, subject to separate approval for changed settings. Include multi-input avoidance possible/impossible, exact-payment alternatives and change cost. Record actual input sets, fees, selection evidence and linkage outcomes; do not infer policy from one favorable transaction.

**OPERATOR DECISION D7 (2026-09-30):** primary consolidation setting = Core's effective default (consolidatefeerate 10 sat/vB) at the unchanged 1 sat/vB fee, justified by stock-default relevance. consolidatefeerate=1 is a mandatory preregistered sensitivity reported as a decomposition of how much any ON effect depends on the low-fee consolidation incentive. Running Core at =1 requires a separately approved test configuration (runtime flag); the approved image and bitcoin.conf are unchanged. Neither setting supports general "default wallet" claims. This revised O3′ decision supersedes the earlier same-day decision.

## 12. Adversary and inference pipeline

### Proposed fixed standard analyst `H_std`

**PROVISIONAL DECISION:** candidate `H_std` uses two transparent components: common-input ownership and one conservative fresh-address change rule. Operator decision D19 selects `H_std` as primary, with a mandatory change-known/lineage sensitivity defined and validated before the Stage -1 analyst freeze. They address the two immediate structural channels without a large heuristic ensemble. Freeze exact predicates, applicability, graph closure, version/hash and evidence logs after independent validation; apply identically to all arms.

Process confirmed transactions in block and transaction order. Resolve inputs against prior outputs and create address nodes. Coinbase has no ownership merge. For every ordinary transaction, union distinct input addresses (common-input ownership heuristic, CIOH). Single-owner inputs are guaranteed by scope, not inferred from evaluation labels.

For a non-coinbase transaction with exactly two distinct P2WPKH output addresses, mark freshness from strictly preceding confirmed history: fresh means the address never appeared as a previous output. If exactly one output is fresh, the other is previously seen, and neither equals a current input address, predict the fresh output as change and union it with the input cluster. In all other cases abstain. Reuse of an input address identifies that already-known address but cannot add a distinct address link through this rule. Multi-output bootstrap transactions remain observed and processed by CIOH; they are not assigned change by the two-output rule.

This freshness rule can misidentify a fresh recipient when change is reused. That is an intentional measurable fallibility, not permission to correct labels using truth. When both outputs are fresh, it abstains. If the intended workload makes the rule nearly always abstain, Stage -1 must expose that limitation; adding another change rule requires prospective scientific justification, validation and a new frozen analyst before LLM outcomes are seen.

Retain rule-level predicted change, applicable/abstained status, supporting public evidence and every union edge. Compute transitive closure without an oracle-based cluster-size cutoff. Report catastrophic merges. A constrained-clustering variant is a secondary robustness instrument, with its rule fixed independently. [Möser and Narayanan](https://fc22.ifca.ai/preproceedings/87.pdf) motivate checking propagated errors; this proposed analyst is not a reproduction of their learned system.

No rounding, output-position, optimal-change, or peel-chain rule is included in candidate `H_std`. Under D19, assisted change position is exogenously keyed and random across intents, identical across arms, and obligation amounts are non-round. These choices still require the observer/template justification against Section 5 and the mandatory change-known/lineage sensitivity. A CIOH-only ablation is required to expose whether the change rule drives the result. Validation of `H_std` must use independent fixture performance and policy dynamic range, never the most attractive LLM contrast.

### Joint template and observer decision

**OPERATOR DECISION D19 (2026-09-30):** option (a) remains selected: exogenously keyed random change position identical across assisted arms, non-round obligation amounts, a declared recipient-address reuse rate and `H_std` primary. A change-known/lineage observer is a MANDATORY sensitivity, to be defined and validated before the Stage -1 analyst freeze. O4+ additions (2026-09-30, second round): (a) the mandatory lineage sensitivity must state its knowledge source; evaluator-supplied change labels define an ORACLE-CHANGE observer, labelled as such; any heuristic lineage observer is separately defined and validated. (b) Claim-consequence rule: if the recovery benefit disappears or reverses under the lineage sensitivity, the conclusion is restricted to reduced recovery by H_std. (c) Recipient-reuse rate: an independently justified rate and generation rule written before Stage -1 results; Stage -1 may reject it, not tune it; record screened alternatives; add a small prespecified reuse sensitivity; report realized confirmed-history applicability. Receipt-source construction remains open.

Justify the selected observer/template pair against all public knowledge in Section 5. State the mandatory lineage observer's knowledge source and independently validate applicability, uncertainty and closure before the Stage -1 analyst freeze. Evaluator-supplied change labels define an **ORACLE-CHANGE** observer and must be labelled as such; any heuristic lineage observer is separately defined and validated. The policy-aware public-information observer below must not silently receive those labels. If recovery benefit disappears or reverses under the lineage sensitivity, restrict the conclusion to reduced recovery by `H_std`. Write the independently justified recipient-reuse rate and generation rule before Stage -1 results; retain screened alternatives, the small prespecified reuse sensitivity and realized confirmed-history applicability. Manual positions remain outside the assisted template. Receipt-source construction remains open.

### Secondary policy-aware observer

Supply a separately frozen policy-aware analyst the actual declared construction policy/configuration and public bootstrap geometry, but no ownership truth, assigned private receipt map, hidden wallet state, or model traces. Under D19, `H_std` is primary and the mandatory lineage sensitivity states its knowledge source before the Stage -1 analyst freeze: evaluator-supplied change labels define ORACLE-CHANGE; any heuristic lineage observer has a separate definition and validation. Additional configuration knowledge remains a sensitivity; it must not substitute for that mandatory observer. The policy-aware analyst may infer change for assisted transactions and feasible bootstrap ratio groups, with explicit abstention for ambiguity. Manual output positions cannot be assumed to follow the assisted rule. Freeze whether arm identity is additionally known; present that as stronger information than the primary observer.

Treat this as a stronger-observer sensitivity, not a proven recovery upper bound. For each observer recompute its own baseline exclusion and report cohort denominators; also apply it to the `H_std`-eligible cohort as a labeled common-denominator sensitivity. Do not compare observer-specific conditional recalls as if denominators were identical.

The evaluator maps each address to a financial principal and each output to engine-recorded purpose. Validate this map against issued addresses, exact transaction structures and accepted ledger events. Do not create ownership or change labels from the tested heuristics. Primary and public-information analyst exports must be demonstrably free of truth columns. The separately labelled ORACLE-CHANGE export carries only its declared evaluator-supplied change knowledge and is isolated from `H_std`, other public-information observers and controllers.

## 13. Primary outcomes

### Primary privacy: newly recovered fixed-cohort pairs

The metric asks how many initially unlinked same-owner pairs become linked by the declared primary observer (`H_std` under operator decision D19) through fixed horizon `T`. Lower recovery means less association recovered by this observer; it is not a probability of anonymity.

Within a block, let `S_i` be all unordered distinct pairs of addresses in `F_i`. Let `L_0(a,b)` indicate membership in the same baseline primary-observer cluster, and `L_T(a,b)` the same at horizon `T`. Future, not-yet-visible addresses have no baseline links. The eligible pair set and actor outcome are:

```text
E_i = { (a,b) in S_i : L_0(a,b) = 0 }
R_i = sum over (a,b) in E_i of L_T(a,b) / |E_i|
R_run = mean over predeclared eligible actors i of R_i
```

The denominator is fixed before assignment. Actors receive equal weight in the primary run mean, regardless of wealth, address count, or later activity. `R_micro = total newly linked eligible pairs / total eligible pairs` is a required sensitivity; report both weights and counts. Empty `E_i` makes the actor ineligible before assignment, with generator diagnostics. Prefer an instrument in which all participating actors qualify. Never remove a failed actor after assignment.

For example, if an actor has four enrolled addresses A, B, C and D, there are six same-owner pairs. If only A–B is baseline-linked, five remain eligible. Newly linking C–D and making no other merge yields `R_i = 1/5 = 0.20`. Linking C to the A–B cluster instead would recover two eligible pairs through closure. Creating many other change addresses leaves the denominator unchanged. The metric still omits many later-address links; full-history measures are necessary companions.

Set `T` by a fixed simulated obligation horizon, including the scheduled final end-of-day mining action when mempool is non-empty. Use the same finite horizon even if an arm stops transacting. Report confirmed-chain endpoint and a distinct accepted-mempool graph sensitivity; missed final confirmation must not be silently treated as privacy. Preserve approved daily mining rather than adding an unreviewed extra block.

### Required measurement companions

On the union `F` of all fixed actor cohorts, enumerate all unordered pairs, including cross-owner pairs. Predicted links are pairs in the same primary-observer cluster; true links have identical independently recorded owner. Report pair precision `TP/(TP+FP)`, false-discovery rate `FP/(TP+FP)`, cross-owner false-link rate `FP / number of cross-owner pairs`, and link coverage `predicted pairs / all cohort pairs`. Report baseline and final values and incremental true/false links after baseline.

When no links are predicted, precision/FDR are undefined, not perfect; show zero link coverage and counts. Also report the fraction of cohort addresses in non-singleton clusters, largest-cluster owner purity, and change-rule applicability/prediction coverage. In an ownership-monogamous instrument CIOH precision can be mechanically perfect; disclose that scope restriction. Linking every address in one cluster yields high same-owner recall but severe false merges and cannot be described as successful ownership reconstruction.

Pre-register a companion per-actor cohort component-merge fraction. Let `k0_i` and `kT_i` count distinct primary-observer components intersecting fixed `F_i` at baseline and horizon, including conceptual singleton nodes for precommitted future addresses. Report `(k0_i-kT_i)/(k0_i-1)` for `k0_i>1`, with equal-actor run mean and counts; `k0_i=1` is undefined and has no merge headroom. Components can connect through non-cohort addresses; cross-owner contamination still requires the separate precision/false-link measures. This measures joins relative to remaining possible joins, whereas a join of sizes `m,n` creates `m*n` newly linked cohort pairs. Report component headroom and one-join resolution alongside the Section 10 pair guard; the companion does not replace the primary outcome.

### Co-primary operations: payment completion

`C_run = obligations paid exactly to the authorized recipient by deadline / all scheduled obligations`. Each obligation counts once; accepted mempool evidence at the fixed slot is the approved commercial acceptance event. Check later eviction/conflict and confirmed persistence separately. Partial, late, unsolicited, rejected, abandoned and retry-exhausted payments are incomplete. A correct quote or unsigned proposal alone is not completion.

**PROVISIONAL DECISION:** one initial submission and at most two repair submissions within the same decision slot, under a fixed per-slot tool/token budget. Every schema/permission/validation rejection consumes a submission. Quotes/calculator reads have a common finite quota. No repair carries into a later slot; no automatic transaction fallback. **OPEN DECISION D8:** calibrate exact call/token/time caps and retry count on neutral validity tasks before treatment pilot outcomes. Record abandonment separately from infeasible liquidity and exhaustion.

### Joint interpretation

Present each arm in the `(R_run, C_run)` plane, with lower recovery and higher completion preferred. Do not sum them into a score. The privacy endpoint alone can improve through inactivity; the paper's privacy-benefit decision cannot.

**PROVISIONAL DECISION:** for a specified treatment contrast, claim an operational privacy benefit only if recovery improves by at least the prespecified practical amount and completion meets a prespecified noninferiority bound, with required precision/coverage companions satisfactory. Also disclose accepted-payment volume and missed obligations. **OPEN DECISION D9:** freeze recovery relevance margin `delta_R`, completion loss tolerance `delta_C`, precision guard, and cost tolerance before confirmatory collection. O7 adds reporting requirements without choosing values: report OFF forbidden-override attempts, quota exhaustion and abandonment by cell; missed obligation value and late/high-value/merge-forcing strata; and a descriptive post-treatment completion-cost counterfactual for missed obligations. Perfectly matched payment completion is stronger evidence, but even noninferiority does not eliminate all mediation by small payment differences.

If the recovery benefit disappears or reverses under the mandatory lineage sensitivity, restrict the conclusion to reduced recovery by `H_std`. If completion decreases beyond the tolerance, report a privacy/reliability trade-off or operational failure. Report all assigned runs, never only successful transactions/runs. Do not claim a direct structural effect at equal completion by conditioning on observed success; that is post-treatment selection. A secondary fixed-intent forced-service replay can explore structure under complete settlement but estimates a different controller intervention.

Whenever completion or the set of settled obligations differs, require a failure-only diagnostic: replay `D` from the beginning while imposing that run's missed/abandoned-obligation mask, with its own consistent wallet history. Compare it with full-service `D` and the LLM history. If omission alone reproduces the recovery reduction and no consequential valid override mechanism remains, withhold a beneficial structural coin-control claim even when completion passes its tolerance. If the masked replay becomes infeasible, report that result and withhold attribution pending another prespecified diagnostic. Also report the descriptive post-treatment completion-cost counterfactual for missed obligations, retaining feasibility failures. The mask is post-treatment, so these diagnostics do not identify a controlled direct effect. The primary total-effect and completion estimates remain reported together.

## 14. Secondary and exploratory outcomes

The following outcome dictionary limits the paper's inferential commitments.

| Classification | Metric and denominator | Interpretation / restriction |
| --- | --- | --- |
| Primary | `R_run`, actor macro mean on fixed `E_i` | Newly recovered ownership association at `T` |
| Co-primary | `C_run`, all exogenous obligations | Required-service reliability |
| Required companions | Precision, false links, coverage, baseline recoverability; per-actor cohort component merges `(k0-kT)/(k0-1)` with counts and macro mean | Qualify what recovery means; not extra success endpoints |
| Secondary mechanism | Override offered/used; inputs and excess inputs beyond fee-valid minimum, by scheduled opportunity with no-payment separate | Expression of discretion; no independent transaction-level inference |
| Secondary mechanism | Avoidable joins of declared-observer components augmented with own change knowledge, and visible sources | Count joins only where a valid fewer-component subset exists in that actual state; disclose reference-search coverage |
| Secondary mechanism | Total paid fees per scheduled obligation; per completed obligation additionally | Cost including failure and extra outputs; do not call low fees privacy |
| Secondary mechanism | First-submission validity, repair count/error class, OFF forbidden-override attempts, quota exhaustion and abandonment by cell; missed obligation value and late/high-value/merge-forcing strata | Proposal reliability versus final completion; descriptive post-treatment completion-cost counterfactual for missed obligations |
| Secondary robustness | Fixed-cohort micro recovery; B³ precision/recall on fixed cohort and complete observed actor-address history | Weight/denominator sensitivity and cluster quality |
| Secondary analyst diagnostic | Change prediction accuracy among predictions, coverage among transactions with truth-defined change; false change assignments on no-change transactions | No accuracy-only reporting after dropping abstentions |
| Secondary manual behavior | Receive reuse, change-to-input/reused address, change position/order, extra outputs and structure rejects | Additional levers in M0/M1; report address opportunities and no-change cases |
| Exploratory | Changelessness when feasible, UTXO count/value trajectory, fragmentation/consolidation, fingerprints, repair distance, interim recovery | Mechanisms and hypothesis generation; no multiple unregistered claims |
| Exploratory diagnostic | TxPrivScore and Boltzmann with version, coverage, failures/timeouts | Structural diagnostics, never ownership primary or anonymity guarantee |

B³ computes, for each evaluated address, the overlap between its predicted and true cluster divided by predicted size (precision) and by true size (recall), then averages over addresses. Compute intersections/sizes within the declared evaluation universe. Fixed-cohort B³ is directly comparable across arms; whole-history B³ weights addresses and changes its denominator when policies create different numbers of addresses. Report universe size, actor weights, address counts and baseline values. Pair recovery is preferred as primary because its eligible denominator is fixed before treatment; B³ remains valuable for whole-cluster fragmentation/contamination.

Minimum-input and feasible-changeless comparisons use the current arm's actual state, fixed fee, and policy constraints. They are descriptive opportunity-conditioned mechanisms; they are not matched lifetime counterfactuals. Publish search limits and unresolved cases rather than assigning them a minimum.

Repair distance records changed input references and ordered output field edits between first and accepted proposals; failed obligations have no accepted endpoint and retain their entire trajectory. Ratios over accepted transactions are descriptive conditional summaries only. TxPrivScore v3 calibration is experimental/unverified; normal API activation or migration is no prerequisite. If diagnostics are included later, use an explicitly approved pinned adapter without modifying canonical scoring or historical results.

## 15. Capability probe

Use separate fresh sessions with no experimental history, identical model snapshot/settings, and no transfer of answers, scores or probe prompts into operational contexts. Run the probe as an independent batch; order it so neither dataset can enter later prompt development for confirmation. Disable shared memory/retrieval and provider conversation handles. Record isolation manifests.

Cover CIOH, change inference, address reuse, coin control and consolidation trade-offs with blinded rubrics and held-out concrete examples. Include counterexamples and feasible/infeasible cases so terminology repetition is insufficient. Freeze scoring rules before answers; score correct statements, incorrect claims and abstentions separately. Probe units are questions/sessions, not dynamic experimental runs.

The purpose is descriptive capability demonstration. Allowed language: “The capability was demonstrated in the probe context but was not expressed in the operational task.” A correct probe does not establish the model's belief at decision time, a deliberate choice to ignore knowledge, causal use of that capability, emergence, or within-run learning. Rationales remain recorded self-reports.

## 16. Stage -1: instrument validation

**PROVISIONAL DECISION:** no LLM calls, no paid inference. Use independent analyst fixtures and scripted `D`/`P` workloads with the D1 randomness contract before considering an agent pilot. Policy fixtures cannot simultaneously serve as all held-out analyst-validation fixtures.

Required fixture classes are: a known co-spend merge; separate owners never co-spent; two fresh outputs causing abstention; fresh change with reused recipient; fresh recipient with reused change causing the known false-positive case; input-address change; no-change; extra owned output; delayed change co-spending; and transitive false-merge propagation. Include complete bootstrap history, technical wallets, unreachable/empty pair denominators, zero analyst predictions and saturated clusters. Expected labels/links and counts are hand-authored independently of the implementation, then reviewed.

Run complete `D` and `P` histories on independent generated blocks, optionally random-feasible reference histories. Prove exact fee/value conservation, ground-truth mapping, deterministic receipt completion, stable cohort eligibility and treatment-independent schedule hashes. Replay twice and require identical relevant outputs for policies designated deterministic. Verify that an unsuccessful/abstaining controller leaves all scheduled obligations in `C_run` and every unconditional cohort address enrolled.

Under D1, `D` is untouched Core 30.3 selection. Replicate full histories to measure how much Core randomness moves `R_run` and `C_run` and to characterize structural-outcome distributions. Stage 0 and any matched comparison cache and share one Core draw per identical state/intent/settings key; verify matching and retain draw provenance without calling Core deterministic. Choose the dynamic contract among shared cache, deterministic Core-derived policy and replicated stochastic `D` only after this variance is measured and before any dynamic LLM run. No Core-derived reimplementation is planned now. Under D7, the primary setting is Core's effective default consolidatefeerate=10 at the unchanged 1 sat/vB fee, justified by stock-default relevance; =1 is a mandatory preregistered sensitivity decomposing dependence of any ON effect on the low-fee consolidation incentive. The =1 runtime flag requires separately approved test configuration; approved image and bitcoin.conf remain unchanged. Any Core funding RPC outside the manual baseline requires a separately approved plan.

Define a genuine decision opportunity as at least two fee-valid exact input subsets with different predicted immediate component joins or different verified later recovery under a complete continuation with a declared cached or replicated randomness contract. Differences that only change outpoint identity within an already linked address component are not enough. Count such opportunities before LLM outcomes. Independent continuations use their own histories.

The following are concrete proposed Stage -1 gates, not approved numerical results:

| Gate | GO evidence | Failure handling |
| --- | --- | --- |
| Analyst implementation | All hand-authored positive/negative/abstention/propagation fixtures match exact expected predictions/counts | Any mismatch stops the instrument; no LLM budget |
| Change observability | Report confirmed-history change-rule applicability/accuracy, recipient reuse and receipt-source contamination; validate lineage sensitivity with declared knowledge source, ORACLE-CHANGE labels or separately validated heuristic definition | D19 receipt-source construction, lineage knowledge source/definition and independent reuse-rate justification before Stage -1; Stage -1 may reject reuse rule, not tune it; restrict claims to H_std if lineage sensitivity removes/reverses benefit |
| Truth and observation isolation | Every evaluated output has independently verified owner/purpose; primary/public-information exports contain only permitted public fields; ORACLE-CHANGE knowledge source is declared in a separate export; contexts contain no truth-derived hints | Redesign/export repair and rerun gate |
| Cohort and prehistory | Nonempty eligible pairs for planned active actors, expected-pairs bootstrap guard with certain links and per-actor partition violation probabilities, unconditional enrollment under total abstention | Current checkpoint blocks dynamic pilot/confirmation; Stage -1 plan evaluates disclosed baseline-only exclusion and at least one separately approved alternative fixture; Stage 0 is bootstrap-independent |
| Decision range | At least one third of scheduled construction opportunities permit materially different valid input choices, spread across early/late and change-respend strata | Redesign amounts/receipts; do not proceed merely with more agents |
| Policy dynamic range | At least two independently specified scenario strata show `D`/`P` or deliberate privacy/merge fixtures separated by more than metric quantization, with identical full completion and fee-valid payments | Reassess workload, analyst and reachable reference; no LLM study if all outcomes coincide |
| Baseline service | `D` and `P` can settle all planned obligations under the declared constraints in retained feasibility blocks, without bailout | Redesign liquidity or label deliberately stressed blocks separately |
| Fee/default behavior and variance | Pinned executed Core 30.3 fixtures, settings and funding path; replicated R_run/C_run and structural-outcome distributions; verify shared draws for identical keys | Primary consolidatefeerate=10 and mandatory =1 sensitivity with separately approved runtime flag; dynamic D1 contract chosen after variance measurement and before dynamic LLM runs; no unreported randomness/fallback |
| Matching and provenance | Independent worlds have equal initial/schedule/cohort commitments and distinct execution/treatment identities | Correct future instrument design without changing existing Phase 5 identities |

The one-third opportunity floor is a proposed design guard against mostly forced choices; its denominator is scheduled opportunities under the no-LLM validation policies. **OPEN DECISION D10:** reviewers must accept or replace the floor, pair/component-join headroom and separation resolution based on Stage -1 reachable policies, before Stage 0. There is no empirical effect-size or sample-size claim in these thresholds.

Record every screened block and reason for rejection. Freeze generation parameters for the next stage; do not hide low-range cases or use the privacy treatment outcome to select blocks. Analyst rule development stops before held-out static LLM decisions are inspected.

## 17. Stage 0: static study

This stage presents independent synthetic wallet decision states and one obligation per session. It requires no simulated village, no interacting economy, and no live signing/broadcast capability. Use fee/structure validation grounded in Stage -1 fixtures; report decisions/proposals, not successful on-chain payments. Offline policy modules and fake-provider tests would require a later authorized implementation task.

Generate a stratified state bank with UTXO counts including 1, small multi-UTXO sets, and 8–16 eligible entries; values with both dispersed and equal-sized cases; varying payments; exact-payment versus change-needed cases; fresh/reused address history; visible receipt-source diversity; feasible single-component versus unavoidable multi-component solutions; and fragmentation/consolidation pressure. Source histories must support the supplied tags. Address familiarity cannot secretly encode true other-owner groups. Freeze development and held-out partitions before evaluating LLM behavior.

Use independent sessions for every state/arm/replicate. Test all four permission/technique cells with one pinned strong model, plus `D` and `P` on every state. Include M0/M1 on a predeclared balanced subset to audit arithmetic, address and output behavior. The same state, declared output template and ordering seed are used in each matched factorial comparison. Default quotes use untouched Core 30.3 selection: cache one draw per identical state/intent/settings key and share it across matched arms. Fresh stochastic model repetitions estimate model variability; no session sees another arm's response. Stage -1 replicated full histories measure Core variability separately. Stage 0 does not depend on the bootstrap or a Core-derived deterministic policy.

Static observations are the Section 7 schema and relevant local prehistory only. A separate controlled ordering audit permutes the same states without changing outpoints, values or context facts. If default input ordering changes too, it is a different policy audit and must be labeled separately. This audit precedes stimulus freezing; it is not silently pooled into the primary cells.

Measure first/accepted-proposal validity, attempts/abandonment, input overrides, avoidable component/source joins, fees, and immediate new links by the frozen analyst on prehistory plus the hypothetical accepted transaction. Static recovery uses its own prelisted same-owner cohort and excludes baseline links. It does not measure cumulative dynamic completion or lifetime privacy. Manual outcomes add address/output choices and structural rejects.

**Minimum useful signal:** D11 must name one primary screening metric for GO before collection; other outcomes cannot retrospectively substitute for it. A proposed metric is avoidable component joins on held-out genuine-opportunity states, comparing the ON cells with `D` under the declared observer plus own change knowledge. This proposal is not selected. On that named metric, held-out behavior must differ from `D`, or respond to technique in ON, by a practical margin larger than rendering/order noise and metric resolution. A useful constrained-null pathway is possible if precise intervals bound an actionable effect and the model demonstrably attempts consequential alternatives; an inconclusive small null is not such evidence. Require usable validity/completion-proposal rates and input-choice variation in more than a single cherry-picked state.

**OPEN DECISION D11:** before scored Stage 0 collection, name the primary GO screening metric, set a capped state/replicate allocation and practical static margins using Stage -1 range and neutral parsing/arithmetic calibration. Do not select those margins after observing technique effects. Use stratified confidence intervals with whole states as matched resampling units and fresh within-state replicates. The allocation is for signal/precision screening, not a definitive powered paper sample.

D11 also lists an optional static-only calibration cell: ON, ABSENT technique and no explicit privacy objective. It is outside the factorial and estimates a separate motivation contrast on static states only. If selected, isolate its sessions and report it separately; it neither changes the four cells’ common objective nor adds an unapproved dynamic arm.

GO requires the instrument gates relevant to these independent static states, without a dependency on the current bootstrap or its mitigation, and replicated directional or practically informative bounded behavior on held-out states, an acceptable service-proposal rate, and no dominant order/arithmetic effect. GO must be supported by the named D11 metric and pathway; a favorable secondary endpoint cannot rescue its failure. REDESIGN if shuffling reverses most input choices without robust outcome patterns, if errors dominate feasible states, or if choices merely mirror a loaded field. STOP the dynamic expenditure if both ON cells are practically equivalent to `D` on all predeclared consequential metrics after the one capped extension, or the only difference is superficial wording/address hygiene in manual states.

Stage 0 can cheaply falsify the premise that these tools elicit meaningful LLM transaction discretion. It can support a static decision result. It cannot establish sequential economy effects, run-level variance, delayed privacy, social learning, or actual payment completion. Pilot prompts and states must never enter confirmatory contexts.

## 18. Stage 1: dynamic pilot

Proceed only after Stage 0 passes or reviewers accept a specifically informative constrained-null pathway, Stage -1 has measured Core variance and D1's dynamic contract is chosen, and D6 mitigation is chosen and validated. No dynamic pilot or confirmation on the current checkpoint is permitted until that mitigation is chosen. Choose active population and horizon to include multiple independent incoming receipts, repeated payment relationships, at least two receive–spend–change–respend cycles where feasible, and later liquidity pressure with genuine choices. An arbitrary number of calendar days is not an adequate horizon justification.

**PROVISIONAL DECISION:** initial feasibility allocation may start at six independent scenario blocks × two fresh model replicates × four factorial cells = 48 run executions for one model. This provides six sampled workload blocks and twelve matched quartets, not 48 independent workload samples. It is neither powered nor operator-approved. Add `D`/`P` complete references with counts following the deferred D1 dynamic contract. Shared-cache references are conditional on retained draws; replicated stochastic `D` needs fresh full histories; a separately selected and validated deterministic policy needs one execution per block. Reference counts cannot be fixed until Stage -1 variance is measured and the dynamic contract is chosen. Add a capped balanced M0/M1 subset; manual counts and optional random references are outside the 48. Exact replay copies are not fresh replications.

Each run assigns its condition to all active actors. Clone the block's pre-treatment state into isolated worlds. Randomize/interleave condition order within replicate/time batches and anonymous role mapping. Use fresh independent model-call streams in each cell; provider seed reuse does not guarantee independence or exact repeatability. Keep treatment randomness separate from matched scenario/event randomness.

Estimate cell means, direction and magnitude of contrasts, variation between scenario seeds, within-seed model variation, covariance of matched contrasts, completion/first-validity failures, saturation trajectories, precision/coverage, actual calls/tokens/provider costs and elapsed time. Report pilot intervals as unstable when there are few blocks. Fees/calls per completed payment must accompany values per scheduled obligation, so failed runs do not seem cheap.

A planning call count is `runs × active actors × obligation slots per actor × calls per slot`, plus bounded repairs and manual receive-address decisions. Use actual workload counts and returned provider usage; do not infer current price or cost from old tables. **OPEN DECISION D12:** freeze pilot population/horizon, manual subset, budget cap, and one predeclared extension rule before pilot execution. Any extension addresses insufficient feasibility/variance precision, never repeated significance searching.

GO to confirmation requires sufficient headroom and opportunity throughout the run, acceptable joint privacy/reliability behavior or a defensible bounded-null question, stable manipulation/observation isolation, and feasible sample estimates under conservative variance. If private behavior is only missed payments, do not advance an improvement claim. A Stage 0 effect that disappears dynamically is an informative pilot observation, not automatic permission for a large study.

## 19. Confirmatory experiment

Confirmation is conditional on choosing and validating D6 mitigation and choosing the D1 dynamic contract after Stage -1 variance measurement, with new independent scenario blocks and fresh model sessions. No confirmation on the current checkpoint proceeds until mitigation is chosen. Preregister after pilot review and before collecting confirmatory decisions: exact RQs/hypotheses, scenario generator and exclusions, arm assignment, model snapshots/providers, stimuli/tools, receipt/cohort maps and commitment procedure, `D`/`P`, the D19 primary observer, horizon, budgets, metrics, practical/equivalence margins, missingness, estimands, multiplicity, stopping and robustness plan.

Replicate the full factorial in at least two named model families. Report family-specific effects and heterogeneity; a one-family result remains a case study. Include an open-weight family if feasible with pinned weights/tokenizer/inference stack, precision, hardware and serving configuration. Pin API model IDs and provider route, generation/reasoning limits, temperature/top-p, tools and context policy. Provider aliases alone are insufficient version provenance; capture returned identifiers/dates and explicitly state when immutable snapshots are unavailable.

Randomize/interleave model/arm/block order over calendar time. Record provider outages, routing changes and version shifts. A detected version change creates a protocol deviation/version stratum; do not merge it silently or restart only an unfavorable arm. A third family is optional for broader privacy/security claims, not a substitute for adequate block replication.

Use simulation-based power/precision planning from pilot variance components, conservative upper variance scenarios, prespecified practical effects, run-level correlation, completion ceilings, attrition and multiplicity. Simulate the planned matched-block analysis. Choose blocks and within-block repetitions jointly under the cost cap; adding repetitions on six seeds cannot substitute indefinitely for new workloads. Size for interaction and the completion noninferiority criterion, not just a permission marginal effect. Show achievable interval widths if power is inadequate. Do not power solely from the pilot's observed favorable effect.

Predeclare a small robustness set: CIOH-only analyst, policy-aware/geometry-aware observer, fixed-cohort micro and B³, full-history outcomes, one independently designed initial-state sensitivity, the mandatory lineage sensitivity with its knowledge source, a small prespecified recipient-reuse sensitivity, and mandatory consolidatefeerate=1 decomposition at the unchanged 1 sat/vB fee. Full-run fee sensitivities follow the selected D1 dynamic randomness contract; cached references are conditional on retained draws and stochastic references are replicated. If lineage sensitivity removes or reverses benefit, restrict the conclusion to reduced recovery by `H_std`. Extra LLM fee/geometry replications require their own budget and treatment definition; scripted sensitivities alone cannot establish LLM generality. No tuning on confirmatory data, primary-observer replacement, or relabeling exploratory hypotheses as preregistered.

## 20. Replay and counterfactual analyses

**Exact reproduction** restores the original initial world and consumes its recorded model responses/actions and external inputs. Reproduce structure, accepted obligations, labels, history and metrics under the frozen engine. This tests artifacts; it is not a new stochastic sample. Never transmit wallet secrets as part of public replay. Share safe derived labels, contexts and public transactions under a reviewed artifact profile.

**Primary scripted full-run reference** starts from the same initial state and replays the entire pre-generated obligation/payment-intent sequence through `D` or `P` from the beginning. Every intent remains present, including those the LLM missed. The reference has its own selected inputs, change, fees, transaction graph, balances and later UTXOs. Its failures, if any, remain in the ledger. It never borrows the LLM's later wallet state.

Full-run references follow the dynamic D1 contract chosen after Stage -1 variance measurement and before dynamic LLM runs. Shared-cache references preserve identical state/intent/settings keys and retained Core draws; deterministic policies, if separately selected and validated, need one execution per block; stochastic `D` needs replicated complete histories. Stage -1 untouched-Core histories measure outcome variance and structural distributions directly. `P` retains its declared fallback randomness. Exact replay copies do not increase replication, and cached quotes do not make untouched Core deterministic.

**Realized-intent replay**, if used, replays the LLM's actually requested intent/abandonment timing from the beginning in its own world. It conditions on LLM behavior and differs from the common-obligation reference; label it as a secondary controller-specific comparison. In the factorial fixed-slot design most intent parameters are exogenous, but missed requests still distinguish these two replays. Manual receive-address choices are fixed to that run for a manual realized-intent replay, not confused with shared factorial addresses.

The required failure-only diagnostic in Section 13 is a special full-run replay that executes only the obligations completed in the examined LLM run. Its omission mask and completion-cost counterfactual for missed obligations are descriptive and post-treatment; report missed value and late/high-value/merge-forcing strata. It has no license to import the LLM's realized transaction inputs, later UTXOs or failed-counterparty receipts.

Matched quantities are initial holdings/prehistory, external receipts, economic obligations, fee/configuration, fixed actor mapping and exogenous coordinates. Divergent quantities are policy choices, completion, wallet histories, transaction IDs, fees and endogenous receipts. If one policy's payment to another actor fails, that replay's recipient lacks the receipt. The system must not fill it from the LLM history.

**Local counterfactual** applies alternative valid subsets to one saved decision snapshot to examine immediate structure or feasibility. It cannot establish a full alternate trajectory because the changed transaction changes descendants. Retain this distinction in figures/captions and claim language. Policy-aware replay can explain a possible channel; random permission assignment identifies the total intervention effect, not individual mediation.

## 21. Statistical analysis

### Units, blocking and estimands

The randomization/treatment unit is the complete run; condition applies to every active actor. The outcome unit is a run summary. Transactions, addresses, pairs, actors and rounds are nested observations, with within-run economic interference. Independent scenario blocks are the sampling units for generalization over the specified workload generator. Fresh within-block runs estimate stochastic controller variability; they are correlated through their matched environment.

Let `Y_brm(a,g)` be `R_run` or `C_run` for scenario block `b`, stochastic replicate `r`, named model `m`, permission `a`, and technique `g`. The following contrasts average over the other factor; all are total assignment effects:

```text
Permission:  A_brm = [(Y(1,0)-Y(0,0)) + (Y(1,1)-Y(0,1))] / 2
Technique:   G_brm = [(Y(0,1)-Y(0,0)) + (Y(1,1)-Y(1,0))] / 2
Interaction: I_brm =  Y(1,1)-Y(1,0)-Y(0,1)+Y(0,0)
```

Indices are suppressed only inside the contrast expressions. Negative recovery contrasts mean less new recovery; positive completion contrasts mean improved service. Report the four cell means and simple effects as well as interaction, so opposite or constrained effects are not hidden by averaging. Guidance may have little structural effect with permission OFF because there are few levers; that interaction is an affordance result, not emergence.

For each model, first average fresh replicate contrasts within a block, then weight independent blocks equally. Estimate uncertainty by resampling whole blocks while retaining all cells and within-block replicates, or use a preregistered hierarchical model with block effects and fixed model-family/interaction terms. Choose one primary method after pilot diagnostics. **OPEN DECISION D13:** select analysis/interval method and any small-block correction before confirmation. Few-block pilot bootstrap intervals are descriptive, not reliable evidence for tail claims.

Report percentage-point differences and two-sided 95% confidence intervals for bounded outcomes, absolute satoshi costs and contrasts against `D`/`P`. For deterministic references the default comparison is `mean_r Y_brm(a,g) - Y_b(D)` within block; deterministic reference repetitions contribute no additional sample size. D1's dynamic contract is deferred until Stage -1 variance is measured: shared-cache comparisons are conditional on retained draws, whereas replicated stochastic references estimate default-policy variability and must preserve its contribution to contrast uncertainty. No deterministic Core-derived reference is required now. Document coupling by identical state/intent/settings keys and separation of Core and model variability. Manual comparisons are M1−M0 and manual-versus-corresponding factorial cells as secondary bundle effects. Randomize manual run order too; reduced manual allocation limits precision.

### Testing and interpretation

**PROVISIONAL DECISION:** treat the permission, technique and interaction contrasts on both co-primary outcomes as one six-test family per model, controlled using Holm familywise adjustment. If making joint confirmatory claims across models, control the combined `6 × model-count` family or predeclare a replication success rule with its error budget. Publish unadjusted effect estimates and descriptive intervals alongside multiplicity-adjusted tests; mark intervals that are not simultaneous.

The operational privacy-benefit rule additionally tests a prespecified directional recovery contrast and completion noninferiority. Include those decisions in the preregistered family/error budget; they are not free extra tests after the six tests. **OPEN DECISION D14:** enumerate every confirmatory claim, including simple effects and benefit conjunctions, and its error allocation; freeze the exact family, contrasts eligible for benefit claims, adjusted confidence procedure, and noninferiority decision rule. An interaction is not itself an executable policy contrast: each operational benefit claim names its policy comparison and its recovery/completion conjunction. Do not equate a nonsignificant completion test with noninferiority.

Equivalence requires margins frozen before confirmation. A confidence interval wholly within `[-epsilon, +epsilon]` supports equivalence for that outcome/population; a wide interval crossing zero does not. Use separately justified privacy, reliability and mechanism margins for paper-level kill reasoning, with joint service interpretation. Do not infer universal LLM equivalence from two named families.

No total-effect model adjusts for later UTXO count, override use, actual fee, completion, or other post-treatment mediators. Baseline block variables can improve precision if preregistered. Actor/time and mediator analyses are exploratory with run/block clustering; no transaction-level independent p-values. Success-conditioned structural tables do not identify effects among a common set of successful runs.

## 22. Rejected actions and missingness

Record original proposals, neutral feedback, every repaired proposal, quota consumption, exact validator stage, final disposition, signing/broadcast evidence and later persistence. Never replace the first invalid attempt with the accepted transaction in the scientific dataset.

The error taxonomy below distinguishes model-controllable proposals from instrument failures.

| Class | Examples | Default handling |
| --- | --- | --- |
| Schema/permission | Missing fields, unknown action, override in OFF, unsupported output/timing parameter | Neutral rejection; consume submission |
| Input availability/ownership | Nonexistent outpoint, non-owned input, spent/reserved/stale input, duplicate input | Reject; record factual availability; no suggested replacement |
| Amount/fee | Imbalance, insufficient funds, dust, fee mismatch | Reject; use common factual quote/error contract; no automatic output repair |
| Address/structure/policy | Malformed address, non-P2WPKH, nonstandard structure, forbidden RBF, mutated structure | Reject and retain intended manual behavior |
| Execution/environment | Final-signature fee mismatch, incomplete signature, mempool/chain limit/conflict, broadcast race | Record separately; attribute only after validating instrument and proposal |
| Quota/final disposition | Retry-budget exhaustion, explicit abandonment, missed slot/deadline | Obligation incomplete |
| Provider/infrastructure | Timeout/rate limit, provider version change, unavailable node, corrupt snapshot, failed unconditional receipt | Prespecified outage/attrition procedure; never silently delete |

Use the same stable codes, factual detail level and wording across arms. Permission errors necessarily identify A, which is documented. No privacy advice, selected replacement inputs, corrected output list, or adversary feedback appears in errors. A generic malformed proposal still has an observable raw response and schema failure.

**PROVISIONAL DECISION:** transport retries before a model response use a bounded fixed timeout policy, retain every attempt/cost, and do not grant more model deliberation after a response. Validly returned refusal/malformed output counts as behavior. Infrastructure errors consume wall-clock execution budget but not simulated payment opportunities until the prespecified outage policy decides resume or abort. Distinguish that pause from a model-requested delay.

Assigned runs aborted for infrastructure remain in an attrition table with arm, block, model, phase and reason. Prefer recorded-input resume if integrity permits; otherwise execute a fresh whole replacement quartet under the same exogenous block and a new replicate ID, retaining the failed quartet. Never rerun only the unsuccessful behavior to obtain success. **OPEN DECISION D15:** set resume/timeout/replacement cap and attrition stopping rule before pilot; account for provider-time strata.

For complete behavioral failures, `C_run` remains defined and privacy is computed on the actual complete chain horizon. An incomplete infrastructure horizon makes final outcomes missing, not zero recovery or automatically failed model service. Report worst/best-case bounds for missing bounded outcomes, arm-specific attrition, and completed-quartet versus all-available sensitivities. If conclusions depend on excluding an arm's missing runs, withhold confirmatory claims. Assumed missing-at-random models cannot conceal informative failure.

## 23. Confounder register

The register makes controls, mediators and remaining limits explicit.

| Risk | Handling | Status |
| --- | --- | --- |
| Default algorithm mistaken for LLM effect | Untouched Core selection for Stage -1/0; one shared draw per identical state/intent/settings key in matched comparisons; replicated Stage -1 outcome/structure variance | D1 PARTIALLY DECIDED; dynamic contract deferred until measured variance, before dynamic LLM runs |
| OFF has indirect input authority | No filters, locks, batching, timing changes, self-transfers or quote rerolls | PROVISIONAL DECISION; adversarial contract audit required |
| Goal differs with technique | Identical objective; added technique packet only; neutral wording audit | D4; salience still a limitation |
| Pretrained capability and probe contamination | Separate sessions; no answer transfer; no privacy-naive claim | VALIDATION REQUIRED |
| Provenance labels leak owner truth | Own observable receipt references only; common visibility | D2 |
| UTXO/order or actor position effects | Reviewed display permutation/static audit; fixed policy order; permuted neutral actor roles | D3; gateway ordering locked |
| Change visibility and template knowledge | Shared exogenously keyed random assisted change position, non-round obligations, declared reuse rate and `H_std` primary; mandatory lineage sensitivity with stated knowledge source (ORACLE-CHANGE or separately validated heuristic), restricting conclusion to H_std if benefit disappears/reverses | D19; receipt-source construction open before Stage -1; lineage definition/validation before analyst freeze; independent reuse-rate/rule justification before Stage -1 results, screened alternatives and small prespecified sensitivity; Stage -1 may reject, not tune; report confirmed-history applicability |
| Change/serialization marks the arm | Same declared output/quote/sequence/locktime path in OFF/ON; document assisted-wrapper normalization separately from untouched Core selection | D1/D19 / VALIDATION REQUIRED; manual fingerprints are a measured bundle consequence |
| Extra deliberation or retries help ON | Equal limits/quotas, full attempt logs, no automatic repair | D8 |
| Arithmetic dominates manual result | Read-only assistance and explicit submission; separate error classes | D5; exact change authority locked |
| Bootstrap ownership fingerprint | Valid complete-partition distribution, expected-pairs guard, certain links and per-actor violation probabilities; no threshold-closure posterior inference | D6; dynamic pilot/confirmation blocked on current checkpoint until mitigation chosen; Stage 0 independent |
| Failed invoices alter cohort membership | Unconditional fixed cohort receipts, abstention test, no endogenous-address enrollment | VALIDATION REQUIRED; funding fixture not adopted |
| Low fees cause trivial consolidation result | Primary Core effective default consolidatefeerate=10 at 1 sat/vB; mandatory preregistered =1 sensitivity decomposes low-fee consolidation incentive dependence of any ON effect; no general default-wallet claim | D7; static source evidence retained, execution NOT REPRODUCED; =1 runtime flag requires separately approved test configuration, image/config unchanged |
| Supply/solvency differs by treatment | Shared initial/funding schedule; fees accounted; no bailout | VALIDATION REQUIRED; later liquidity is a mediator |
| Heuristic circularity or overfitting | Independent labels/fixtures; freeze observer before LLM results | VALIDATION REQUIRED |
| Refusal creates apparent privacy benefit | Co-primary service, missed value and late/high-value/merge-forcing strata, descriptive completion-cost counterfactual; OFF forbidden attempts/quota exhaustion/abandonment by cell | D9/D14; every confirmatory simple effect and benefit conjunction needs error allocation; interaction is not an executable policy contrast |
| Within-run interference/pseudoreplication | Run assignment and summaries; whole-block uncertainty | D13 |
| Scenario tuning selects a favorable effect | Record generator screens; held-out blocks; no outcome-based selection | PROVISIONAL DECISION |
| Model/provider drift and version opacity | Pin route/settings/returned metadata; interleave time; deviations/strata | D16; residual proprietary limitation |
| Context truncation differs with guidance/history | Common ceiling/headroom and fixed retrieval; capture exact delivered context | VALIDATION REQUIRED; history divergence is a mediator |
| Missingness removes failures selectively | Retained attempts/attrition, quartet replacement, bounded sensitivities | D15 |
| Narrow models/fees/synthetic economics | Model-specific claims and limited declared sensitivities | External-validity limit |

## 24. Manipulation and contamination checks

Verify the realized permission flags/action enforcement, exact stimulus hashes and presence/absence of the technique packet at every relevant session. Detect a path from OFF inputs to filters/reservations/rerolls or an automatic ON override repair. Use adversarial interface fixtures before any LLM study.

Capture complete delivered context, tool descriptions/results, model configuration, input token count, truncation/retrieval decision, action/feedback manifests and session identifiers. Audit that only intended A/B text differs at matched initial states. Later observation contents need not remain identical because histories diverge. Context manifests must prove that no probe, previous run, analyst prediction, evaluator labels, cross-actor private history, or pilot-derived advice entered confirmation.

Cross-run memory and conversation reuse are disabled; actors have separate contexts. No messaging or shared scratchpad carries guidance between actors. A policy/actor tag must not spell the condition beyond the documented permission/packet. Treatment/control text is never included in exogenous seed derivation. Record provider caching/routing when available; do not presume stateless API behavior guarantees independence.

Privacy vocabulary in rationales is descriptive: guided text can cause copied words, and an ABSENT model can know heuristics already. Word use is neither proof of acquired knowledge nor a valid manipulation criterion for technique use. Manipulation is delivered exposure plus enforced permission; observable decisions supply behavioral evidence.

Predeclare invalidation criteria for exposure contamination and assignment/schedule errors. Instrument-invalid data remain in the audit trail; correct the protocol before new collection. Do not silently recode assigned arms according to successful exposure/use.

## 25. Go/no-go and kill criteria

Gate values below are proposals for review. Stage -1 values are instrument controls; practical behavior margins, cost cap and precision targets require calibration/freeze before the corresponding scored pilot. Failure to reject a null in a small sample is never a kill criterion by itself.

| Decision point | GO | REDESIGN / STOP |
| --- | --- | --- |
| Stage -1 | Exact instrument fixtures, shared cohort, expected-pairs baseline guard, one-third opportunity floor, reference separation with full service; measured Core variance | Truth leak or invalid instrument stops affected LLM collection; current checkpoint guard failure blocks dynamic pilot/confirmation until mitigation chosen, while independent Stage 0 does not depend on bootstrap |
| Stage 0 | Held-out consequential decision signal or precise informative limit; usable proposal validity; ordering noise below relevance margin | One capped extension only; forced choices, dominant arithmetic/order artifacts, or equivalence to a scripted controller blocks dynamic spending |
| Dynamic pilot | Enough run-level range and reliability; variance/cost allow prespecified meaningful effects to be estimated; clean manipulation | Delayed saturation, only missed-payment privacy, drift/attrition or infeasible precision prompts redesign or main-paper stop |
| Confirmation | Preregistered joint effect or precise bounded/null result with validated opportunity and scope | Exploratory-only or failure-driven findings cannot support the intended causal benefit claim |

Conceptual kills for this as the main agent/privacy paper are: the LLM adds no consequential behavior beyond a fixed controller; only trivial address hygiene differs; all apparent privacy comes from failures or an implausibly weak observer; or validated metrics cannot distinguish reachable policies. This does not order a new research direction or discard the apparatus.

Empirical kill evidence requires practical equivalence across meaningful outcomes, an appropriately powered/precise interval, genuine choice opportunity, and replication sufficient for the stated models/workloads. Guidance with no operational effect may be a defensible negative finding if permission behavior or a useful constraint remains consequential. A zero interaction alone does not kill the permission question. Conversely, a significant change in input count alone does not rescue the paper.

**OPEN DECISION D17:** choose affordable confirmatory budget and attainable precision limits, minimum validity/service floors, and the maximum permitted pilot extension before pilot results. Stop if conservative simulation-based planning cannot meet those limits. No post-hoc easing of margins to declare success, and no large infrastructure expansion to compensate for absent static signal.

## 26. Claims the paper may make

If randomized evidence supports it, the paper may state: “For these model snapshots, fixed workloads and observer, under a constant explicit privacy objective, input override permission changed newly recovered fixed-cohort same-owner pairs by X percentage points at horizon T, with Y percentage-point change in deadline completion.” Include confidence intervals and observer precision/coverage.

It may report that a technique packet changed behavior more with permission ON, that a local co-spend benefit disappeared after later spends, or that an interval excludes a prespecified meaningful benefit. Manual results can show distinct address/output behaviors under the broader tool bundle. Scripted reference differences under the declared randomness contract can show a reachable operational gap without claiming an optimal policy.

Prohibited claims include privacy emergence, absent pretrained knowledge, probe-proven internal knowledge causing or being deliberately withheld from an action, universal LLM behavior, human wallet-user realism, simulation/ground-truth novelty alone, defeat of blockchain surveillance, and wallet-brand superiority from surrogates. No transaction/address-pair count is an independent experimental sample size. Technique supply is an information intervention, not proof of learning.

## 27. Threats to validity

**Internal:** a default/permission wrapper could change construction settings; timing/locks could give OFF hidden discretion; context leaks and provider drift could contaminate assignment. Cached proposals, closed actions, snapshot/provenance hashes and calendar interleaving reduce these risks. Failed matching must be recorded rather than assumed solved by a seed name.

**Construct:** recovery is association under the declared primary observer, not identity discovery or full privacy. New fixed-cohort links omit many change addresses and can include links inside contaminated clusters. Full-history B³, precision/false links, and stronger-observer sensitivities qualify it. Constant privacy motivation and technique text still leave salience/wording effects inseparable from packet supply.

**Statistical:** bounded outcomes, ceilings, sparse blocks, correlated payment histories and interactions can produce unstable estimates. Pilot variance uncertainty, block-level intervals, practical margins and multiplicity control address that limitation. Large pair/transaction counts cannot repair too few independent workloads.

**External:** synthetic closed-supply P2WPKH regtest, fixed fees, neutral principals, small networks and selected model snapshots restrict the population. No claim covers mainnet fee markets, humans, mixed scripts, servers/network observers, or messaging. Deterministic sensitivity is weaker than fresh LLM replication in an alternative regime.

**Reproducibility:** exact record replay is possible without guaranteeing identical fresh API outputs. Pin public software/weights/configuration and publish safe replay/analysis inputs; retain unavailable provider internals as explicit limits. Owner/purpose truth comes from manifests and execution, not analyst labels. Secret or private cross-actor context leakage would invalidate a release and is outside the public artifact contract.

## 28. Publication positioning

Financial Cryptography/blockchain readers may value an identified effect on wallet delegation and forensic ownership association, especially an intertemporal reliability/privacy constraint. Privacy/security readers need a credible adversary, error-aware labels and consequential results surviving reasonable sensitivities. Agent-systems readers need evidence about controller authority/information or a reproducible tool-use failure boundary beyond Bitcoin-specific algorithm rankings.

A workshop may fit a rigorous pilot or sharply bounded case study; a stronger full-paper claim needs confirmation, independent model-family replication and a systematic novelty check. These are audience/contribution judgments, not acceptance predictions. **OPEN DECISION D18:** select venue, paper type, artifact policy and anonymity after scientific review; no current deadline or prestige-based claim is asserted.

## 29. Deferred research directions

**OUT OF SCOPE for paper 1:** social transmission/learning; inter-agent messaging; privacy feedback adaptation; reflection/cognitive architecture; government/surveillance narratives; privacy personalities; taxes, markets, loans, negotiation; heterogeneous wallet populations; multiple wallets per agent; adversarial agents; omniscient administrator LLM; network/wallet-server privacy; CoinJoin, PayJoin and Lightning; RBF/CPFP; mixed script types; and a fee market.

These remain possible later studies in the existing roadmap. A future social study would need randomized message exposure; feedback adaptation would need a feedback intervention; collaborative inputs would need new ownership/CIOH definitions. None is a dependency for the present primary estimand. This specification does not remove approved future capabilities.

## 30. Open decisions before implementation

The numbered register records operator decisions and the remaining choices that block freezing a stage. The operator decisions below have Stage -1/0 planning authority only; implementation authority requires a separate plan, review and approval.

1. **PARTIALLY DECIDED D1 (2026-09-30):** For Stage -1 and Stage 0, D is untouched Core 30.3 selection. In Stage 0 and any matched comparison, one Core draw per identical state/intent/settings key is cached and shared across arms. In Stage -1 full histories, untouched-Core draws are replicated to measure how much Core randomness moves R_run and C_run and to characterize structural-outcome distributions. The dynamic-pilot choice among shared cache, deterministic Core-derived policy and replicated stochastic D is deferred until that variance is measured and must be made before any dynamic LLM run. No Core-derived reimplementation is planned now. Any Core funding RPC outside the manual baseline requires a separately approved plan. This revised O2′ decision supersedes the earlier same-day decision.
2. **OPEN DECISION D2:** Provenance visibility: exact neutral local source/history fields with no hidden owner labels (Section 7). Close before static state generation.
3. **OPEN DECISION D3:** UTXO presentation: approve a copy-only permutation layer or retain canonical ordering with a validated audit (Section 7). Preserve Phase 4 contract.
4. **OPEN DECISION D4:** Stimuli: verbatim constant goal and common payment obligation, technique/control packets, length/context handling and wording audit; informational-and-directive relabelling or declarative rewrite remain options (Section 7). Close before scored Stage 0.
5. **OPEN DECISION D5:** Manual arithmetic/control: read-only calculator with explicit amounts, or separately approved symbolic remainder variant; output-address constraints and signature/fee resolution (Section 7). Close before manual data collection.
6. **PARTIALLY DECIDED D6 (2026-09-30):** marginal P>=0.5 thresholding is withdrawn. The geometry-aware observer is a distribution over valid complete ownership partitions (uniform over consistent partitions is an explicit assumption, not a calibrated probability). The half-unlinked guard uses expected linked same-owner pairs per actor under that distribution (must be <= half of the actor's pairs). Also report certain links (P=1) and, per actor, the probability that a sampled valid partition violates the guard. Thresholded marginals with closure must not be described as posterior inference. Independently reproduced values (Section 10): direct P>=0.5 gives 40 true / 32 false links; closure gives 43 true / 69 false links, 28 closure pairs with posterior 0, and components of size 8; expected linked pairs = 3.5 of 6 for didac, jordi, marc, nuria (FAIL) and exactly 3.0 for biel and paula (boundary). The blocker stands: no dynamic pilot or confirmation on the current checkpoint until a mitigation is chosen. The mitigation choice is deferred to the Stage -1 plan, which must evaluate (i) predeclared baseline-only exclusion (disclosed as a restricted population) and at least one alternative initial-state fixture candidate under this guard. The earlier candidate list (seeded non-ratio splits with varied UTXO counts, independent receipt allocations, equal-valued controls, non-grouping heterogeneous prehistory) is retained in Section 10 with each candidate's review-noted risk; output-order randomization alone cannot resolve the leak, and each candidate needs baseline tests, supply accounting, a versioned manifest and separate approval. Stage 0 does not depend on the bootstrap. Cohort size, enrollment cutoff, eligibility floor and resolution remain Stage -1 outputs. This revised O5′ decision supersedes the earlier same-day decision.
7. **OPERATOR DECISION D7 (2026-09-30):** primary consolidation setting = Core's effective default (consolidatefeerate 10 sat/vB) at the unchanged 1 sat/vB fee, justified by stock-default relevance. consolidatefeerate=1 is a mandatory preregistered sensitivity reported as a decomposition of how much any ON effect depends on the low-fee consolidation incentive. Running Core at =1 requires a separately approved test configuration (runtime flag); the approved image and bitcoin.conf are unchanged. Neither setting supports general "default wallet" claims. This revised O3′ decision supersedes the earlier same-day decision.
8. **OPEN DECISION D8:** Common attempt budget: submission, quote/read, token and timeout caps; neutral error payloads (Sections 7, 13). Calibrate before treatment pilot.
9. **OPEN DECISION D9:** Practical joint interpretation: `delta_R`, `delta_C`, precision/false-merge guard and cost tolerance (Section 13). O7 requires OFF forbidden-override attempts, quota exhaustion and abandonment by cell; missed obligation value and late/high-value/merge-forcing strata; and a descriptive post-treatment completion-cost counterfactual for missed obligations. No values chosen. Set before pilot treatment interpretation; freeze before confirmation.
10. **OPEN DECISION D10:** Instrument gates: accept/replace proposed one-third opportunity and baseline headroom/resolution guards from no-LLM evidence (Section 16). Close before Stage 0 spending.
11. **OPEN DECISION D11:** Static allocation/margins: one named primary GO screening metric (avoidable joins on held-out opportunity states, ON versus `D`, is an open proposal), capped states/replicates, held-out strata and practical signal/equivalence margins; optional ON/ABSENT/no-privacy-objective static calibration outside the factorial (Section 17). No definitive sample without variance.
12. **OPEN DECISION D12:** Pilot workload: active count, horizon, blocks/replicates, mandatory manual subset and capped extension (Section 18). Approve separately from phase plans.
13. **OPEN DECISION D13:** Estimation: primary block-level/hierarchical interval method and small-block treatment (Section 21). Close after pilot, before confirmation.
14. **OPEN DECISION D14:** Confirmatory testing: exact multiplicity/replication family and benefit/noninferiority/equivalence procedure (Section 21). O7 requires enumeration of every confirmatory claim, including simple effects and benefit conjunctions, and its error allocation. An interaction is not itself an executable policy contrast. No values chosen. Preregister before collection.
15. **OPEN DECISION D15:** Missingness: infrastructure retries, quartet resume/replacement, attrition stop and sensitivity bounds (Section 22). Close before pilot.
16. **OPEN DECISION D16:** Models: neutral competence selection, snapshots/providers, second independent family and practical open-weight inclusion (Sections 6, 19). Earliest model before Stage 0; full matrix before confirmation.
17. **OPEN DECISION D17:** Feasibility stop: minimum proposal/service validity, affordable sample/cost/precision limits and one capped extension (Section 25). Define before dynamic treatment results.
18. **OPEN DECISION D18:** Publication profile: audience/venue, paper type, anonymity and artifact access (Section 28). Close before manuscript/submission work.
19. **OPERATOR DECISION D19 (2026-09-30):** option (a) remains selected: exogenously keyed random change position identical across assisted arms, non-round obligation amounts, a declared recipient-address reuse rate and `H_std` primary. A change-known/lineage observer is a MANDATORY sensitivity, to be defined and validated before the Stage -1 analyst freeze. O4+ additions (2026-09-30, second round): (a) the mandatory lineage sensitivity must state its knowledge source; evaluator-supplied change labels define an ORACLE-CHANGE observer, labelled as such; any heuristic lineage observer is separately defined and validated. (b) Claim-consequence rule: if the recovery benefit disappears or reverses under the lineage sensitivity, the conclusion is restricted to reduced recovery by H_std. (c) Recipient-reuse rate: an independently justified rate and generation rule written before Stage -1 results; Stage -1 may reject it, not tune it; record screened alternatives; add a small prespecified reuse sensitivity; report realized confirmed-history applicability. Receipt-source construction remains open.

The exact frozen primary-observer predicates/fixtures (`H_std` primary under D19, with mandatory lineage sensitivity), `P` search/fallback and its declared randomness, observation isolation and schedule/cohort matching are **VALIDATION REQUIRED**, not invitations to tune the analyst on LLM results. The reduced research scenario is a provisional working protocol for Stage -1/0 planning only. Departures from the old trait/narrative matrix are not roadmap amendments or implementation authority; any implementation plan needs separate review and approval. Full operator-supplied review texts/source provenance remain a traceability limitation to resolve in later review packaging, not a missing citation to fabricate.

## 31. Minimal implementation implications

Subject to separate future implementation approval, the experiment needs only the following scientific capabilities: treatment-independent obligation/receipt generation; isolated matched checkpoints; one reviewed default/override wrapper and preserved manual path; stable actor observations and context manifests; fee-valid proposal checks with retained rejects; a fixed offline analyst with independent owner/purpose labels; run-level outcome aggregation; full-run references with declared randomness; bounded model calls; and safe recorded-response replay.

Existing Phase 4 isolation and Phase 5 provenance/randomness provide boundaries, not those scientific runtimes. Phase 5 is explicitly closed synthetic infrastructure. Future real transaction/obligation/model data must receive separate event-registry/schema/run-identity provenance review; do not retrofit completed synthetic histories or relax approval gates. The approved future Phase 7 signature-size and repeated-address representation questions remain unresolved.

Stage -1 and static Stage 0 should be scoped as independent cheap instruments where possible. They do not require building the full economy, rich cognition, administrator, or government first. That is an experiment dependency observation, not a new phase sequence or authorization to bypass the roadmap. This task adds no runtime, test, migration, scenario, paid call or implementation plan.

Maintain the separate signing-capable regtest gateway boundary. The existing xpub-only Bitcoin agent is not a dependency and retains its unsigned/no-signing/no-broadcast contract. Never expose credentials, seeds or private keys to these experimental model contexts; use a publishable profile disabling secret-access tools. Canonical scorer code and historical results remain untouched. This documentation records the operator's limited planning adoption and decisions only; no runtime or phase status is changed.

## 32. Review checklist

An independent reviewer should answer these questions with a section reference and a concrete failure case. Unanswered questions block instrument freezing or later implementation approval; the limited planning adoption supplies no hidden defaults.

- [ ] Is RQ1 an identifiable run-assignment effect, with genuine ON choice and no equivalent OFF control (Sections 3, 7, 21)?
- [ ] Does guidance add technique while privacy motivation, observations and budget limits remain common (Sections 6–7, 24)?
- [ ] Are outputs, timing, default settings and serialization fixed except for consequences of the selected input set (Sections 7, 11)?
- [ ] Are manual bundle effects separated from the primary estimand, with arithmetic/change authority conflict explicit (Sections 7–8)?
- [ ] Are `H_std` predicates, freshness time, abstentions and closure fixed independently of LLM outcomes (Sections 12, 16)?
- [ ] Does the fixed cohort enroll even when every model fails, with unchanged baseline exclusions and macro weights (Sections 9–10, 13)?
- [ ] Are precision, false merges, coverage, bootstrap-aware recovery and full-history B³ reported (Sections 10, 12–14)?
- [ ] Can a failed payer receive a privacy-benefit claim despite missed obligations, or a missing run be encoded as zero linkage (Sections 13, 22)?
- [ ] Is bootstrap leakage measured as a distribution over valid complete partitions with expected-pairs guard, certain links and per-actor violation probabilities; does the Stage -1 plan evaluate disclosed baseline-only exclusion and an alternative fixture before any dynamic pilot/confirmation on this checkpoint, while Stage 0 remains independent (Section 10)?
- [ ] Is fee/default behavior verified against executed pinned Core 30.3 instead of presumed from a historical fee target (Section 11)?
- [ ] Can independent analyst fixtures and `D`/`P` distinguish consequential policies at equal service before LLM spending (Section 16)?
- [ ] Can held-out Stage 0 reject this direction before substantial dynamic infrastructure or model cost (Section 17)?
- [ ] Are workload, model and provider variance separated, with whole-run assignment and independent-block uncertainty (Sections 18–21)?
- [ ] Are scripted references with declared randomness whole-history replays from the beginning, without borrowing later LLM UTXOs (Section 20)?
- [ ] Are all invalid proposals, repairs, abstentions, costs and attrition retained, with neutral common feedback (Section 22)?
- [ ] Are probes isolated and conclusions restricted to demonstrated capability and operational expression (Sections 15, 24, 26)?
- [ ] Are confirmatory margins, multiple testing, power/precision and stopping frozen after pilot evidence but before confirmatory collection; are every simple effect and benefit conjunction and their error allocation enumerated, with executable policy contrasts distinguished from interactions (Sections 19, 21, 25)?
- [ ] Is novelty provisional and prior ground-truth simulation/coin-selection/agent-economy work acknowledged (Section 4)?
- [ ] Are all conflicts and OPEN DECISION items resolved explicitly before implementation, without changing approved phases by implication (Sections 1, 30–31)?

Review outcome should distinguish scientific acceptance, requested revisions, instrument evidence required, and future implementation authorization. This document stops at review readiness; no phase or experiment is self-approved.
