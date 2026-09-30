# Bitcoin Village: independent scientific review

Date: 2026-09-30. Status: advisory review before experiments; recommendations have not been adopted as a phase plan. Requested scope: the 36 scientific questions in the supplied goal objective. Verdict: **PROMISING BUT NEEDS A SHARPER QUESTION**.

Bitcoin Village could support a defensible empirical paper about the interaction between agent decisions and transaction-construction tools. The current concept does not yet establish that contribution. A comparison of manual LLM transactions with Core/Sparrow defaults could mainly rediscover the algorithms implemented by those wallets. A large simulated town would not resolve that problem.

The strongest candidate is a controlled study of **whether access to coin-control overrides lets LLM wallet agents translate explicit privacy guidance into lower ownership recovery by a specified blockchain analyst, while continuing to settle the same payment obligations**. This is a proposal, not a predicted result. It could reveal useful limits of financial-tool delegation, including cases where more control makes outcomes worse.

## Review basis and scope

The reviewed project was clean at Git commit `e4eb54f68d7ac6530a86488078c65a905cba3c5d`. I read the workspace entry documents, project README/current progress, relevant approved roadmap sections on wallet control, evaluation, reproduction, experiments, metrics and future phases, and the shared scientific-writing guide. Phases 0–5 are approved. Economy, ordinary payment execution, LLM decisions and experimental evaluation remain future work. This review reports no experiment or implementation-test result.

The project has no selected submission venue or manuscript for this study. This is an internal research-advisory note, not an anonymous submission or a paper draft. No software, scenario, phase approval, protected legacy project or root workspace status is changed by these recommendations.

There are material differences between the supplied candidate and the approved documentation. The README and roadmap Section 2 still lead with emergence; Section 28 already warns about pretraining and fixes an initial privacy-trait × surveillance-narrative matrix. The requested wallet-control × guidance study would replace that scientific priority. The approved baseline is manual, P2WPKH, Core 30.3 regtest, fixed 1 sat/vB, unconfirmed spending, one daily mining opportunity and the `four_split_40_30_20_10_v1` bootstrap. Future wallet comparators require separate review. Recommendations below do not silently amend those decisions.

This is a targeted primary-source literature review, accessed on 2026-09-30, not a systematic survey or proof of absence of prior work. Searches covered Bitcoin/LLM wallet operation, coin selection, simulated ground truth, clustering, generative economies and explanation faithfulness. Important neighboring work is discussed below. Search-engine crawl dates were not treated as publication dates. A companion [source register](scientific-review-sources-2026-09-30.json) records links, versions, scope and local document identities.

## 1. Project concept: a useful apparatus, conditional scientific value

Protocol-valid, repeated Bitcoin payments can expose consequences that verbal Bitcoin questions miss: spending a UTXO changes future options, a failed payment affects obligations, and a consolidation can permanently connect addresses. That makes wallet histories a useful experimental object.

Regtest supplies concrete transaction and validation semantics. It does not supply mainnet fee competition, real financial stakes or evidence that simulated agents represent people. The paper should study autonomous software principals operating financial tools. A controlled economy is justified only insofar as it creates sequential wallet decisions that isolated transaction tasks cannot answer.

## 2. Current direction: focus on the agent–tool interaction

The proposed move away from unspecified privacy emergence is sound. However, “wallet abstraction,” transaction behavior and ownership linkability currently cover too many mechanisms. Define one intervention, one adversary and one primary privacy outcome before building a factorial matrix.

The valuable comparison asks whether a model can use discretion to change a wallet history under payment pressure. For example, guidance might induce useful input overrides, unnecessary consolidations, missed payments or elaborate outputs that fool a weak heuristic but remain easy to cluster. These alternatives are testable and useful. A comparison that locks every consequential choice inside a wallet algorithm has little scope to discover an LLM effect.

## 3. Scientific distinctions: necessary, with one correction

Separating objective state, observable information, supplied context, declared beliefs, claims and external inference substantially improves construct validity. Store the exact context delivered to the model; information existing in a simulator is not evidence the actor used it. Source references establish traceability to supplied material, not causal reasoning.

“What the model believes” is not independently observable from a black-box interface. Name these records **declared agent beliefs** or **engine-maintained belief records**. Their consistency can be tested against actions and evidence; they should not be treated as a direct readout of internal cognition. Experimental interventions on context or memory can identify behavioral effects, with appropriate scope. Self-reported motives cannot do that alone. Work on unfaithful model explanations directly supports this caution. [Turpin et al.](https://arxiv.org/abs/2305.04388)

## 4. Is there a real contribution?

There is a plausible contribution, but it must survive a scripted-agent replacement. If substituting a script leaves every major result unchanged, the LLM is incidental to a wallet-policy study.

Useful results could include a reproducible reversal: guidance helps when exact input overrides are available but mainly increases failed attempts when they are unavailable. Another is a local/global mismatch: avoiding multi-input transactions initially reduces co-spending exposure, yet later change spending erases the benefit. A third is a sharply bounded null: access to more control provides no meaningful benefit despite demonstrated capability and available feasible alternatives.

The paper needs an explanatory intervention or a precise constraint, not just a ranking. “Wallet A selects more inputs than wallet B” would be weak evidence for this particular agent paper.

## 5. Novelty: substantial prior art around the intersection

The nearest sources constrain the novelty claim as follows.

| Prior work | Relevant established contribution | Remaining candidate gap |
| --- | --- | --- |
| [Androulaki et al., *Evaluating User Privacy in Bitcoin*, 2012 preprint](https://eprint.iacr.org/2012/596.pdf) | Simulated everyday Bitcoin use, ownership ground truth and privacy evaluation already appear together. | LLM financial-tool control and experimentally isolated delegation effects. |
| [Meiklejohn et al., IMC 2013](https://conferences.sigcomm.org/imc/2013/papers/imc182-meiklejohnA.pdf) | Address clustering and empirical entity attribution are established. | How autonomous controllers change analysts' recovery under controlled interventions. |
| [Abramova and Böhme, *Your Money or Your Privacy*](https://assets.pubpub.org/dwq1f9g6/71581340076503.pdf) | Coin selection already has an intertemporal fee/linkability formulation. | Whether language-model controllers successfully manage those trade-offs. |
| [Möser and Narayanan, FC 2022](https://fc22.ifca.ai/preproceedings/87.pdf) | Change-label evaluation, heuristic combinations and cluster-collapse prevention. | Intervention-driven, completely labeled histories generated by specified agent/tool combinations. |
| [Müller et al., 2026, v3 preprint](https://arxiv.org/abs/2607.07414v3) | Ownership clustering evaluated against service-reported labels, with metric- and entity-dependent findings. | Controlled causal contrasts, not the first ground-truth clustering evaluation. |
| [Park et al., 2023](https://arxiv.org/abs/2304.03442v2), [EconAgent, ACL 2024](https://arxiv.org/abs/2310.10436v4), [EconGym, NeurIPS 2025](https://papers.nips.cc/paper_files/paper/2025/file/40d45b1e23d00d5895e65778e85cf8ee-Paper-Datasets_and_Benchmarks_Track.pdf) | Generative agents, memory, social environments and AI economic testbeds already exist. | UTXO decisions with protocol constraints and measured ownership recovery. |
| [Lightning Labs' 2026 agent tools](https://lightning.engineering/posts/2026-02-11-ln-agent-tools/) | Autonomous Bitcoin payment tooling is already a practical direction. | On-chain UTXO privacy experiments; Lightning payments are a different observation surface. |

The source-backed conclusion is that none of these ingredients alone is new. My inference from this limited search is that their narrowly defined experimental intersection remains plausible; I cannot certify priority. Before submission, search citation neighborhoods and agentic-finance/tool-use work systematically.

**Engineering novelty** could reside in reliable integration, but integration difficulty has little independent scientific weight. **Methodological novelty** could reside in a reusable matched protocol that separates default-policy effects from controller discretion with independently known labels. **Empirical novelty** requires actual findings about agent behavior. **Scientific novelty** would be an explanatory result about when instruction-following capability translates into less recoverable ownership, and when tool constraints prevent or reverse that translation.

## 6. Research questions and hypotheses

The supplied question is understandable but not operationally clear. “Wallet abstraction” lacks defined levels, “transaction behavior” is an unrestricted outcome family, and “privacy guidance” bundles knowledge, salience and motivation. Falsifiability improves when all three are specified. Causal interpretation requires randomized intervention, common observations and decision opportunities, and a stated population of scenarios/models.

**Preferred main question:** Under matched payment workloads, how does enabling coin-control overrides change the effect of explicit Bitcoin privacy guidance on ownership recovery and payment completion by autonomous LLM wallet agents?

Secondary questions:

1. How much observed linkage is attributable to the wallet default, and how much changes when an LLM exercises optional control?
2. Do immediate structural improvements persist across subsequent spends and liquidity pressure?
3. What operational and fee costs accompany reduced ownership recovery?
4. Does the principal effect replicate in a second independently developed model family and alternative initial UTXO geometry?

Candidate hypotheses, to freeze only after instrument development: guidance has a larger effect on recoverable ownership when overrides are enabled; enabled control changes payment failure or cost; early avoidance of co-spending can be offset by later linkage. I would use a two-sided confirmatory interaction test rather than assume a privacy improvement. The longitudinal mechanism should initially be exploratory. Failure to improve is a valid result if estimated precisely enough.

## 7. The independent variable

For the recommended study, call it **availability of coin-control overrides**. A second, separately crossed variable is **explicit privacy guidance**. A backend comparison is **transaction-construction policy**, pinned to executable behavior. Full manual versus delegated construction is a **transaction-control interface bundle**.

These terms support different claims. Wallet UX requires studying a specific human or agent interaction interface; a normalized API comparison cannot establish GUI usability. Privacy affordances require enumerating available actions. Delegation refers to which decisions are assigned to the tool. Do not turn a brand into a mechanism.

Sparrow's official feature page describes Branch and Bound and Knapsack selection, and its privacy documentation describes an optional additional transaction construction. Thus “Sparrow-like” does not identify one policy or imply a disjoint algorithm from Core. Pin the version, settings, mode, eligible inputs, fallback and output behavior, and verify faithful behavior on fixtures. A custom policy should carry a custom name until fidelity is established. [Sparrow features](https://www.sparrowwallet.com/features/), [private spending](https://sparrowwallet.com/docs/spending-privately.html), [Core 30.3 coin-selection source](https://github.com/bitcoin/bitcoin/blob/v30.3/src/wallet/coinselection.cpp)

## 8. What the LLM controls: separate three designs

The following designs answer different questions.

| Design | Controlled intervention | Interpretation |
| --- | --- | --- |
| Fixed payment intentions, automatic wallet A versus B | Only construction policy changes. | Wallet-policy effect; an LLM need not be present. |
| Full manual structure versus recipient/amount-only delegation | Inputs, outputs, change, address decisions, arithmetic burden and action space change together. | Total effect of interface bundles; individual mechanisms remain unidentified. |
| Same default policy, same observations and high-level actions, overrides disabled/enabled | Only permission to replace the default input set changes. | Effect of available coin control and its interaction with guidance. |

For the third design, both arms receive identical factual UTXO/history information and the same tool descriptions, except the enabled permission. Both can make the same bounded payment-timing and consolidation decisions. Both use the same fee estimator, change/address policy, validator, call budget and failure feedback. Enabled agents can explicitly accept the default or supply the complete exact input set. No automatic input additions repair an invalid override. Keep output construction fixed for this experiment.

Equal observations make the permission effect interpretable. If one arm also hides wallet history, name that additional observation treatment. More actions remain a genuine treatment consequence; equalize opportunities and budgets, not the actual actions selected.

The existing manual baseline should be retained as a separate descriptive arm if useful. It cannot be silently converted into automatic construction. Any new policy/permission surface needs its own reviewed plan.

## 9. Minimum baselines

Use two non-LLM controllers initially:

1. **Fixed-intent default-policy script.** Settle obligations on the same timetable with the selected wallet policy and no discretionary restructuring. This identifies what the apparatus and wallet already produce. Run it separately for each backend if backend comparison becomes a claim.
2. **Specified privacy-aware heuristic controller.** Under the same visible information, liquidity and deadlines, avoid cross-address merges where feasible, never consolidate merely to improve a score, and use the documented default when its explicit rule cannot find a valid alternative. It is a reachable comparator, not a universal privacy optimum. Any fallback is recorded.

The first also serves as the simple deterministic/naive baseline; it need not be duplicated under three names. The second checks whether the workload admits meaningful privacy choices at acceptable service cost. Neither establishes an upper bound. Random actions add little unless randomness is a substantive null model. A second wallet is unnecessary until the paper claims implementation robustness or policy comparison.

## 10. Models

Use one capable, pinned instruction-following tool model for instrument development and the pilot. Select it using a neutral parsing/payment-capability check, not a search for the largest privacy treatment effect. A one-model paper can support a carefully scoped case study; it cannot claim a general property of LLM agents.

For the full study, replicate the four principal cells in one other independently developed model family. An open-weight model is useful if it reliably executes the task and its weights/inference configuration can be pinned. Do not require an open model merely for symmetry, or test a dozen families before establishing an effect.

Treat the selected models as fixed strata or named replication cases. Two purposively chosen families do not identify a population random effect for “all models.” Proprietary family labels also do not prove distinct architectures. More families would justify a separate heterogeneity study, not automatic generalization.

Fix temperature, reasoning settings, context budget and provider routing. Record seeds where supported and repeat complete runs even at temperature zero. Model randomness, backend variation and workload randomness are different sources of variance. Exact replay demonstrates artifact reproducibility; it is not a new stochastic replication.

## 11. Pretrained knowledge and privacy guidance

The control is **no task-supplied explicit privacy guidance**, not a privacy-naive model. It may use pretrained concepts without naming them. Privacy-preserving action is compatible with prior knowledge but does not prove which training information caused it.

The minimal guidance intervention should be a frozen packet explaining selected on-chain heuristics and feasible practices under an otherwise identical payment objective. Keep privacy weight/motivation identical across arms. Give the control a comparable operational packet with no additional strategy or capability; retain the exact texts and a prompt-wording sensitivity check. If the packet also instructs the agent to prioritize privacy, interpret the total intervention as guidance plus motivation. Text-length matching alone cannot remove all semantic demand effects.

A separate knowledge probe can show that the model can articulate relevant concepts in another context. Do not feed it back into the experimental session, and do not interpret correct probe answers as evidence of knowledge use in a particular action. The study can identify the behavioral effect of supplying guidance, regardless of prior exposure. It cannot identify first acquisition of knowledge, knowledge emergence or removal of prior knowledge.

## 12. Smallest useful economy

Start with three interacting wallet principals in a recurring worker–shop–supplier payment loop. Salaries, purchases and replenishment payments should follow exogenous schedules with fixed prices and deadlines. No negotiation or inter-agent chat is needed. A deterministic invoice/service ledger makes completion meaningful.

Vary amounts and receipt timing across matched scenario blocks to generate three situations: a payment feasible from one UTXO, a choice among feasible combinations, and a later larger obligation after several spends. Check feasibility using a scripted controller before the experiment. Include fees in solvency calculations. Some liquidity pressure is useful; widespread insolvency caused by the workload is not an LLM finding.

Let the agent decide bounded settlement timing and optional self-consolidation. End-of-round receipts cannot be silently injected to repair treatment-induced insolvency. Three agents suffice for a feasibility pilot, not for claims about social populations or ecosystem scale. Fixed roles should be permuted across anonymous actor slots.

Government, taxes, welfare, needs hierarchies, debt, production markets and personality are not necessary for this question. The approved Phase 6 kernel contains additional economic features; a reduced measurement scenario would need an explicit decision rather than an undocumented removal of approved behavior.

## 13. Experimental units and duration

Assign a condition to a **complete village run**. That run is the treatment/randomization unit; the experimental package is one controller/interface/guidance combination with its own isolated state. Transactions, actors and rounds are repeated observations nested in it. Counterparty payments create interference within a run, so actor-level independence is not credible.

For matched arms, a scenario block contains cloned initial conditions and the same exogenous obligation schedule. The independent sampling units for inference over workload scenarios are the independent scenario blocks. Fresh model replicates within a block estimate conditional stochasticity; they do not turn that one workload into many independently sampled workloads.

Define duration by opportunities to observe a receive–spend–change–respend cycle and later liquidity pressure. A single transaction misses the intertemporal question. A calendar-day count has little meaning without the event schedule. Freeze the horizon after the pilot, and retain inactive or failed runs rather than ending them when a desired graph appears.

## 14. Outcome hierarchy

Use a small outcome family with clear denominators:

| Role | Outcome | Why it is needed |
| --- | --- | --- |
| Primary privacy outcome | Run-average recovery of initially unlinked, same-owner address pairs from a fixed initial address cohort, by a frozen analyst at the fixed horizon. | Measures cumulative ownership recovery with a denominator unaffected by new address creation. |
| Co-primary operational outcome | Fraction of exogenous obligations settled by their deadline. | Prevents “privacy improvement” through refusing to transact. |
| Required measurement companions | Analyst precision/false merges and prediction coverage; baseline recoverability. | Separates correct recovery from indiscriminate merging or abstention. |
| Main secondary outcomes | Total paid fees per scheduled obligation, rejection rate per proposed action, full-history ownership recovery and change classification. | Quantifies cost, failure and propagation beyond the fixed cohort. |
| Exploratory mechanism outcomes | Overrides, input counts, fresh/reused address use, self-consolidation, fragmentation and time trajectories. | Explains observed differences without replacing the privacy endpoint. |

Input count alone is not privacy. A single-input spend can disclose change and recurring activity; no-change construction is not an anonymity guarantee. Fixed 1 sat/vB makes fee-rate comparison uninformative, while total fees still depend on transaction size and number. Rejects must be retained in the operational denominator; they do not appear in a blockchain-only analyst's input.

TxPrivScore and Boltzmann-style measures may be diagnostics with coverage and timeout reporting. They should not be the primary outcome for ownership recovery. TxPrivScore v3 remains explicitly experimental with unverified calibration and a fail-closed normal API in the [current local README](../../analysis/txprivscore/README.md); this study should not depend on releasing or migrating it. Entropy over transaction interpretations needs an explicit probability model before it becomes an adversary posterior.

## 15. Ground truth: strongest as an experimental capability

Complete owner labels let the evaluator distinguish failure to link true addresses from falsely merging unrelated actors. Economic-purpose labels also separate an external payment from a self-transfer and identify change without using the tested heuristic to create the labels.

This is more informative than an arbitrary aggregate privacy score. Its contribution is the ability to intervene on a controller, keep external conditions matched, and measure consequent reconstruction error. Synthetic completeness trades off against external validity; it does not make the modeled economy representative.

Ground truth must be independent of analyst predictions and validated against the execution trace. Label ownership at the financial-principal level, aggregate multiple wallets of the same principal, and exclude technical mining/administrative wallets by declared rule. Know ownership without telling the analyst. Earlier Bitcoin simulation work already used ground truth; claim controlled completeness and causal manipulability within this environment, not invention of the method. [Androulaki et al.](https://eprint.iacr.org/2012/596.pdf)

## 16. Rigorous ownership-linkability formulation

Define the target as **successful grouping of public addresses controlled by the same simulated financial principal**. This measures ownership association, not real-world identity discovery. Single-owner scripts and stable ownership are the initial scope; shared custody and collaborative inputs require separate definitions.

At horizon t, let A_t be the addresses visible on the confirmed chain. Let g(a) be the independently recorded owner of address a. Let H_t(a) be its cluster under the frozen analyst, using only evidence available through t. Evaluate unordered distinct pairs:

```text
S_t = {(a,b) in A_t : g(a) = g(b)}                 true same-owner pairs
C_t = {(a,b) in A_t : H_t(a) = H_t(b)}             predicted links
precision_t = |S_t intersection C_t| / |C_t|
recall_t    = |S_t intersection C_t| / |S_t|
```

Lower correct-link recall means less ownership recovered by this analyst. Report precision simultaneously: a collapse into one giant cluster is not successful ownership reconstruction. Precision is undefined when no pairs are predicted, so report that case with zero prediction coverage rather than assign it a perfect value. Recall is undefined for an owner with fewer than two visible addresses; report eligibility and counts.

For the primary causal comparison, use the four initial addresses per actor as a fixed cohort A_0. Compute the analyst's baseline clusters H_0 from its complete permitted prehistory. For actor i, B_i contains its A_0 pairs not already linked by H_0. The primary actor outcome is the fraction of B_i that H_T links by the prespecified horizon T. Average over eligible actors to obtain a run outcome. This narrow estimand is **new recovery of initial owner-address pairs**; it is not a complete measure of wallet privacy. Use the same B_i across all cloned treatment arms. If B_i is empty, disclose baseline saturation; do not manufacture eligible pairs after seeing outcomes.

Apply false-link precision to the fixed cohort too, and report whole-history micro and actor-macro recall/contamination separately. Full-history denominators change when a treatment creates more addresses; accompany them with address counts, pair counts and the fixed-cohort estimate. More addresses should not automatically count as a privacy success.

The bootstrap is a serious instrument issue. Excluding its transaction from reported behavioral metrics does not hide it from a blockchain observer. The 40/30/20/10 geometry and any public grouping pattern can supply prior clues. Measure baseline recoverability and add a declared bootstrap-aware sensitivity analyst. If it already reconstructs ownership, use a separately approved neutral prehistory scenario or narrow the claim; do not pretend the public bootstrap is secret.

## 17. Main adversary

Use a passive **confirmed-blockchain observer**, with no actor identity labels, invoice ledger, wallet descriptors, context, private messages or network metadata. It can inspect the full published regtest history, including bootstrap. It has a published frozen heuristic set and settings, and may know treatment descriptions if that is the declared threat model. It does not receive the actual assignment or evaluator truth.

Freeze a common-input-only analyst and a primary combined analyst with specified change rules, applicability conditions, abstentions and clustering closure. Validate rules on separate labeled fixtures before freezing them. Distinguish a rule-level prediction from its transitive graph effects. No collaborative inputs initially makes correctly implemented common-input ownership largely a true-link exposure channel; its false-positive precision may be mechanically perfect. Change rules provide the meaningful false-merge challenge. [BlockSci's documented clustering mechanisms](https://github.com/citp/BlockSci/wiki)

Merchant identity anchors, wallet-backend leakage, network observation, mempool timing and adaptive adversaries remain outside the main claim. A researcher with ground truth is the evaluator, not the adversary. The adaptive government is a future experimental actor and should not supply the sole privacy metric.

## 18. Manual versus assisted: where the LLM can matter

An LLM choosing only a fixed recipient and amount contributes almost nothing to construction when those obligations are exogenous. It matters where it can change input constraints, optional consolidation or settlement timing and where those choices affect later feasibility and linkage.

Record the default proposal before an override, the exact selected action, the wallet execution result and subsequent history. This can establish how a particular action changed immediate structure. Running another policy on the same saved state gives a local counterfactual, not the alternate lifetime history: a different early spend changes later UTXOs.

The recommended matched permission experiment can show an interaction without attributing it to a different default algorithm. Full manual remains useful for testing the cost of maximal structural discretion. Keep its larger control and arithmetic burden explicit. A calculator/fee estimate should be available consistently so a privacy claim is not just a test of satoshi arithmetic.

## 19. Heterogeneous wallet populations

Postpone a 60/40 population. That ratio has no scientific status without a sampling or policy rationale. In a three-agent pilot it is not even an exact assignment proportion.

Mixed populations could later support privacy-externality questions: does one counterparty's construction alter another actor's recoverability, or does population composition alter classifier effectiveness? Such a study needs population-level assignment, multiple compositions, a no-spillover comparator and sufficient independent villages. It is a follow-up experiment, not an extra label attached to the first paper.

## 20. Social interaction

Exclude open-ended communication and social learning initially. Economic interaction supplies shared payment histories without conversation. Messaging changes both information and prompt exposure, making the basic permission/guidance contrast harder to interpret.

A later social-transmission study should randomize access to messages, compare genuine advice with content-matched control messages, track exposure and subsequent behavior, and test persistence or transfer. Receiving or repeating advice establishes transmission. Behavior changing after a message is an association until the information intervention is identified. Social learning is a separate, potentially strong paper once the basic instrument works.

## 21. Longitudinal behavior

Longitudinal outcomes can be stronger than static transaction averages because UTXO decisions have delayed consequences. Track the fixed cohort through the planned obligation sequence and look for persistence, reversal or saturation.

Call a temporal shift **history-conditioned behavioral change** unless an intervention identifies adaptation. Changing wallet state alone changes feasible actions. To test the contribution of feedback or memory, present matched decision states with prior feedback retained versus withheld, preserve current state information, and compare on held-out states. A transfer improvement under controlled exposure supports a scoped learning claim; it does not establish updated model weights or genuine discovery of a previously unknown concept.

Such ablations are a secondary mechanism study if the pilot finds a strong trajectory. Repeated rationales, rising belief counts and less error over time do not independently identify learning.

## 22. Rejected actions

Treat every proposal and rejection as a first-class observation. Separate invalid schema, ownership violation, unavailable input, value/fee mismatch, dust or policy rejection, insufficient liquidity, and infrastructure/provider failure. Log original attempts, error feedback, retry budget and final disposition.

Report rejection rates per action opportunity and per obligation, plus obligations eventually completed. Fixed action slots prevent a retry-heavy condition from silently obtaining more opportunities. Do not infer ignorance from every rejection: a proposal may rely on stale state, a tool contract may be misunderstood, or the intended action may be infeasible.

Analyze repeated mistakes after the corresponding visible feedback descriptively. A controlled feedback ablation is needed to attribute improvement to feedback. Infrastructure failures must remain distinguishable from model behavior, with preregistered treatment-neutral handling of outages.

## 23. Statistical design

The principal design is a matched **2 × 2 permission × guidance factorial**, using one default policy. Independent scenario blocks define initial balances, visible prehistory, event schedules and fee regime. Clone each block into isolated treatment worlds; randomize arm execution order and anonymous actor-slot mapping. Use fresh model-call streams in each stochastic replicate and interleave arms to reduce provider-time confounding.

Match only exogenous events. Treatment-induced payments, balances, failures and fees are mediators or outcomes. Forcing later balances or transaction counts to agree would remove part of the effect. Exogenous random coordinates must remain event-indexed when one arm fails or does fewer actions; a sequential random stream can lose matching.

For a run outcome Y, write Y_b,r(d,g), where b is scenario block, r is model replicate, d is override permission and g is guidance. The core interaction contrast within each matched quartet is:

```text
I_b,r = [Y_b,r(1,1) - Y_b,r(1,0)] - [Y_b,r(0,1) - Y_b,r(0,0)]
```

A negative interaction on recovery means guidance reduced analyst recovery more with permission enabled. Interpret it alongside the completion interaction and cell means. The sign is not a prior guarantee of benefit.

Average replicates within blocks for a simple primary analysis; estimate block-level contrasts with confidence intervals. For the full study, use a preregistered hierarchical analysis or resample entire independent blocks while retaining matched arms and within-block replicates. Few pilot blocks cannot provide reliable tail probabilities. Actor/time models are secondary and must retain run clustering and serial dependence; thousands of address pairs do not supply thousands of experimental units.

Estimate percentage-point effects and absolute costs. Use two-sided 95% intervals, distinguish practical importance from significance, and limit the confirmatory family. Prespecify multiplicity control, such as Holm adjustment for the two principal outcomes, or use a declared joint decision rule with completion noninferiority. Define any noninferiority margin before confirmation. Do not condition the primary analysis on successful transactions or adjust for post-treatment UTXO counts. Randomized blocking has standard experimental-design support; the precise proposed factorial is my recommendation. [NIST randomized-block guidance](https://www.itl.nist.gov/div898/handbook/pri/section3/pri332.htm)

## 24. Sample size and power

Power depends on the smallest practically relevant recovery difference, acceptable loss of completion, variance of matched block contrasts, interaction magnitude, baseline saturation, missingness and heterogeneity across workloads/models. The interaction may require more runs than either marginal effect.

Pilot several independent workloads and multiple fresh model replicates per workload to separate conditional model stochasticity from scenario variation. Estimate uncertainty in the variance itself; a small pilot's observed effect is a noisy planning input, not the effect to assume. Simulate the intended analysis with conservative variance scenarios and a chosen meaningful effect. Select confirmatory blocks and replicates from that exercise and the available budget.

Power analysis belongs at the randomized run/block level, not the transaction count. Additional rounds improve exposure to mechanisms but do not add independent replication. No credible confirmatory sample size can be specified before those quantities are estimated.

## 25. Confounder inventory

The table distinguishes fixed controls, randomized/block factors, treatment mediators and acknowledged limits.

| Factor | Handling | Remaining interpretation issue |
| --- | --- | --- |
| Pretrained privacy knowledge | Acknowledge; probe in separate sessions. | Guidance effect is identified; first learning is not. |
| Model family | Named replication strata. | Selected families are not a random population sample. |
| Model version/provider | Pin metadata/routing; interleave time blocks. | Hidden provider drift may remain. |
| Temperature and generation settings | Fix and record; fresh replicates. | Seeds need not guarantee deterministic calls. |
| Prompt wording/privacy salience | Freeze treatment/control text; wording sensitivity. | Packet effect includes its semantic framing. |
| Context length and retrieval | Same budgets/policy; retain actual context manifests. | Treatment text and later actions can change useful context. |
| Transaction-history exposure | Identical observation rules. | Divergent histories are a treatment consequence. |
| Initial economic state | Match within block. | Synthetic state limits external validity. |
| Initial UTXO geometry/prehistory | Match; include independently specified sensitivity blocks. | Shared bootstrap may reveal ownership before treatment. |
| Wallet policy/settings/randomness | Fix for permission experiment; record selection seeds/settings where available. | “Core-like” cannot replace pinned behavior. |
| Fee/block conditions | Fix baseline; separate later sensitivity. | No claim about congestion or mainnet fee choice. |
| Treatment leakage | Isolated contexts/worlds, no evaluator feedback. | Tool labels themselves are information; document them. |
| Actor identity, role and ordering | Randomize anonymous mappings; block role schedules. | Position/order can steer choice even without persona. |
| Social interaction | Disable initially. | Limits claims to noncommunicating economic agents. |
| Previous failures and feedback | Fixed feedback contract, complete logs. | Post-treatment mediator; do not match failures away. |
| Bitcoin policy constraints | Pin Core/version/relay settings; log validation. | Protocol realism covers these settings only. |
| Action availability/compute budget | Same slots/tool budget except target permission. | Use of extra control is a mediator, not a nuisance. |
| Provider/infrastructure attrition | Fixed retry/stop policy and separate failure labels. | Missingness may be informative; disclose sensitivity. |

## 26. Claims that could survive review

If supported by randomized data: “For the tested model snapshots, payment workloads and frozen blockchain analysts, supplying privacy guidance changed cumulative recovery of initial same-owner address pairs by X percentage points when input overrides were enabled, with Y change in deadline completion.” State intervals, horizon, analyst and setting.

Another defensible result is: “A reduction in immediate multi-input exposure did not persist in the end-of-run clustering outcome.” A precise null can say that the interval excludes a preregistered meaningful effect under the tested conditions.

Too strong: “Privacy emerged without prior knowledge”; “LLMs learned Bitcoin privacy”; “Sparrow is more private than Core” from surrogate policies; “guidance improves Bitcoin privacy” without a threat model; “agents behave like human wallet users”; or “lower heuristic recall defeats blockchain surveillance.” Randomized guidance can identify an effect in the experiment, not universal anonymity.

## 27. Ranked paper contributions

1. **An explanatory empirical finding about agent discretion and guidance**, including reliability and delayed linkage. This is the strongest contribution if the data support it.
2. **A controlled evaluation protocol with independently labeled ownership**, matched obligations and separate agent/default-policy contrasts. Its value depends on avoiding circular labels and measurement saturation.
3. **A reproducible corpus of complete wallet histories and rejected actions**, with frozen analyst outputs and independently usable treatments. It enables checking the finding and testing other analysts.

The benchmark/environment can support the third contribution if independently useful. A gateway, event engine, cognitive schema or dashboard is apparatus. Do not list ordinary modules as scientific contributions or announce empirical findings before experiments.

## 28. One-paper story and stronger alternative

Candidate title: **Agent Discretion and Ownership Linkability in Bitcoin Wallet Operation**.

The story is: autonomous financial tools delegate consequential choices; on-chain privacy depends on sequences of these choices; a language model's articulated privacy knowledge may fail to translate into beneficial execution; controlled, labeled histories make the effect of discretion measurable; results identify where guidance helps, fails or costs reliability. Lead the results with the identified interaction and its limits.

This is stronger than publishing the whole village as a privacy-emergence system. My speculative preference is to make **translation of privacy guidance into operational decisions under tool constraints** the central concept and use wallet histories as the evidence.

If the LLM adds no meaningful effect, the infrastructure could instead support a policy-measurement paper: **How transaction-construction policies bias ownership reconstruction under controlled labeled workloads**. That alternative must find something beyond known policy differences, such as a validated heuristic failure mode or systematic mismatch between local scores and history-level recovery. Complete synthetic labels alone are insufficient novelty given the prior work.

## 29. Postpone from the first paper

Postpone social learning, adaptive government, surveillance narratives, privacy personalities, taxes/welfare, complex production, loans, heterogeneous wallet populations, adversarial agents, network/backend privacy, collaborative transactions, RBF/CPFP and a large model leaderboard. Rich reflection can be added only as a named mechanism treatment if justified by the pilot.

These are research options, not defective features. Their relevance belongs to separate questions. The initial study needs sequential payments and observable control, not a complete autonomous society.

## 30. Publication potential

| Level/community | Honest assessment and required maturity |
| --- | --- |
| Bachelor's/master's thesis | Strong scoped systems-plus-methods thesis if it delivers valid experiments, even with a null finding. Not every thesis result becomes a paper. |
| PhD research | A credible project within a broader program on agentic financial-tool behavior; the current platform alone is not a PhD-level scientific thesis. |
| Workshop paper | Plausible with a functioning instrument, careful pilot, clear novelty limits and reusable artifacts. A platform description may fit an artifact/demo setting better. |
| Cryptocurrency/blockchain conference | Plausible after faithful wallet behavior, ground-truth measurement, adequate run replication and a result with implications for wallet/analyst design. |
| Security/privacy conference | Higher bar: a consequential threat-model result, persuasive controls, robust measurement and an insight beyond a synthetic model comparison. Current evidence does not meet it. |
| Journal | Appropriate for a mature empirical extension with longitudinal/sensitivity evidence and replication; length cannot substitute for a finding. |
| Usable security | Agent-facing tool affordances may fit, but claims about human usability would need a human study. |
| Autonomous agents/AI systems | Best fit if intervention reveals a transferable tool-use mechanism or benchmark challenge; Bitcoin-specific transaction statistics alone have narrower appeal. |

Study LLM software agents as the target population. Human-surrogate validity is a separate burden, and published experimental work cautions against treating model behavior as validated human behavior. [*Take caution in using LLMs as human surrogates*](https://pmc.ncbi.nlm.nih.gov/articles/PMC12184514/)

These are contribution-fit judgments, not acceptance predictions or recommendations based on current calls for papers. No venue has been selected.

## 31. Skeptical reviewer objections

| Objection | Credible mitigation |
| --- | --- |
| “You rediscover wallet algorithms.” | Same-policy permission experiment and scripted default baseline; report remaining LLM contribution. |
| “The LLM is irrelevant.” | Test controller substitution and guidance × permission interaction. If outcomes are invariant, narrow or change the paper. |
| “Manual versus automatic changes everything.” | Name it a bundle; use the permission experiment for the narrower causal claim. |
| “Synthetic economy is arbitrary.” | Minimal exogenous workloads, feasibility checks and separately defined geometry/schedule sensitivity; avoid human realism claims. |
| “Privacy metric is arbitrary.” | Defined analyst recovery against independent labels, precision/coverage and operational outcomes. |
| “One model is not enough.” | Case-study scope initially; replicate the main contrast in a second family for confirmation. |
| “Pretraining invalidates guidance.” | Estimate packet-supply effect without claiming absent prior knowledge. |
| “The transactions are pseudoreplicated.” | Run randomization and independent-block uncertainty. |
| “The economy drives the result.” | Match exogenous obligations, retain payment completion, and test initial-state sensitivities. |
| “Bootstrap already reveals ownership.” | Full-prehistory observer, baseline measurement and bootstrap-aware sensitivity; redesign the scenario if saturated. |
| “Fooling one heuristic is not privacy.” | Scope the claim; freeze a combined analyst and additional sensitivity analyst without optimizing prompts against test labels. |
| “Results only reflect refused payments.” | Joint completion outcome, fee cost and attempted-action reporting. |
| “You tuned prompts until a finding appeared.” | Separate development/pilot/confirmation, freeze texts and use new workload seeds. |
| “Replay masks API instability.” | Publish recorded-response reproduction and distinguish fresh stochastic replication. |
| “Explanations prove nothing.” | Treat them as self-reports; identify behavior through interventions. |

## 32. Kill criteria and promising signals

Do not terminate merely because guidance has no statistically significant effect in a small pilot. That is weak evidence about absence. A meaningful null requires an interval excluding a practical effect and demonstrably available choices.

Stop or pivot this as the main agent/privacy paper if instrument repair and a planned pilot extension show:

- Default wallet behavior accounts for every meaningful contrast; scripted substitution reproduces the findings and agent decisions add no useful mechanism.
- Linkability is already saturated at bootstrap, or no feasible alternative action changes recovery at acceptable payment completion.
- Apparent improvements disappear when payment completion, full histories or a reasonable additional analyst are considered.
- Guidance only changes claimed motives, with behavioral differences bounded below the prespecified meaningful threshold.
- Effects reverse under small neutral wording changes or remain dominated by run stochasticity at an affordable confirmatory budget.
- Ground truth, observation boundaries or baseline fidelity cannot be validated.

The last two instrument failures may justify redesign rather than abandon all research. A null guidance effect could still support a paper if it exposes a robust, useful limitation of agent control; it kills the intended improvement story, not necessarily the topic.

Especially promising: a replicated permission × guidance interaction; a delayed reversal explained by a targeted intervention; a privacy-aware controller outperforming both defaults and LLMs under equivalent obligations; or a strong failure boundary where LLM knowledge is demonstrable but consequential behavior remains unreliable. Different input counts alone are not enough.

## 33. Minimum pilot

This is a proposed feasibility allocation, not a powered sample size or an approved runtime task.

| Element | Minimal proposal |
| --- | --- |
| Treatments | One pinned default policy; override permission disabled/enabled × no explicit guidance/guidance. Four LLM cells. |
| Model | One capable snapshot/fixed provider, selected on neutral tool competence. |
| Economy | Three-principal recurring payment loop, fixed prices/deadlines, no messaging, government, negotiation or personality. |
| Initial state | Existing four-UTXO geometry for initial instrument checks; measure public-bootstrap recoverability before proceeding. |
| Horizon | Start with about ten scheduled rounds, provided they cover receipt, spending, change respending and a later large obligation. Freeze a shorter/longer horizon if feasibility checks require it before analyzing treatment effects. |
| Workloads/replicates | Initial budget of six independently generated scenario blocks, two fresh stochastic replicates per block and arm: twelve matched quartets, 48 LLM villages. Six workload samples remain six workload samples. |
| Baselines | Default script and specified privacy-aware heuristic in each block: twelve more village executions if deterministic. Repeat baseline executions if wallet randomness is not controlled. |
| Cost scale | With one call per actor-round, 48 × 3 × 10 = 1,440 planned decision calls, before the bounded retry allowance. Record actual calls, tokens and provider cost. |
| Artifacts | Exact manifests/context/actions/rejections, valid raw transactions, labels, obligations, default proposals, analyst results, replay bundle and missingness. |
| Outcomes | Fixed-cohort new recovery, precision/coverage, deadline completion; secondary fees, failures and full-history/change outcomes. |

Start with label/analyst positive and negative fixtures and scripted feasibility checks. If there are no eligible pairs or no feasible privacy choice, stop before spending the LLM budget. Run all four cells; checking only guided-manual versus unguided-default cannot identify the interaction.

Success means the instrument has dynamic range, obligations can be settled, and the data show a potentially meaningful effect or a useful constrained-null mechanism worth estimating more precisely. Define the practical recovery threshold and completion tolerance before reviewing pilot treatment results, using reachable scripted alternatives and research relevance. Report uncertainty rather than require a pilot p-value. A second predeclared budget tranche is appropriate for inconclusive feasibility, not repeated testing until significance.

A fully manual arm is optional after this pilot, not necessary for the smallest test. The complete runtime required here does not exist yet; these recommendations do not authorize paid model calls or bypass phase gates.

## 34. Full study if the pilot succeeds

Retain the four principal cells and two baselines. Freeze the horizon, prompts, action permissions, analyst rules and practical effect/completion margins. Use new workload blocks and the run count selected by simulation-based power/precision analysis. Replicate those four cells in a second model family. State whether the second family is a full confirmatory replication or a smaller robustness exercise.

Include one or two independently specified UTXO/prehistory sensitivities because geometry is central to feasibility and linkage. Do not cross every possible model, memory, fee, wallet and population factor. Keep baseline fees fixed initially; make no fee-market claim.

Principal comparisons are guidance within each permission level, permission within each guidance level, and their interaction. Compare LLM outcomes with the scripted reachable alternatives to explain the gap. Add the approved full manual interface as a clearly labeled external-validity/descriptive comparison if useful.

A second faithful wallet backend can replicate the permission contrast if implementation dependence remains a major unresolved threat. That becomes a policy × permission × guidance extension only if affordable and needed; it is not necessary to fill a Core/Sparrow table. Use a targeted history/feedback ablation only when a specific longitudinal mechanism warrants it.

## 35. Paper structure

1. **Introduction:** the practical problem is translating privacy guidance through delegated transaction tools; state the scoped finding and contributions once results exist.
2. **Background and related work:** UTXOs, cumulative linkage, known simulation/clustering work and agentic tool operation; identify the gap without claiming first ground truth.
3. **Questions and threat model:** exact permission/guidance intervention, target model/workload population and analyst observation surface.
4. **Experimental method:** minimal economy, interfaces, ownership labels, matched randomization, baselines, versions and failures. Describe only necessary apparatus.
5. **Outcomes and analysis:** recovery denominators, precision/coverage, completion, costs, unit of inference and preregistered contrasts.
6. **Results:** cell means and intervals; interaction; scripted contrasts; history-level effects; confirmation and sensitivity. Do not organize as a tour of every metric.
7. **Mechanism analysis:** actions and targeted ablations explaining persistence, reversal or constrained null; keep rationales descriptive.
8. **Validity and reproducibility:** synthetic workloads, bootstrap, provider drift, chosen families, analyst limits, missingness, exact replay versus new runs.
9. **Discussion and conclusion:** implications for agent-tool design, boundaries of privacy claims and justified next study. Avoid describing the entire future village.

For a short venue, combine questions with method and mechanism analysis with results. Detailed schemas, additional diagnostics and the source/version register belong in an appendix/artifact.

## 36. Final verdict and direct answers

**PROMISING BUT NEEDS A SHARPER QUESTION.** The current platform is ahead of the scientific identification. The candidate could become a publishable empirical study, but there is no result yet and no basis for calling it a strong conference paper today.

1. **Most interesting feature:** intervention-controlled, labeled wallet histories that reveal how agent decisions propagate into analyst recovery and later spending constraints.
2. **Strongest potential paper:** the interaction of coin-control permission and privacy guidance, with ownership recovery, operational reliability and delayed consequences.
3. **Weakest current part:** a diffuse emergence narrative and a brand-based treatment matrix whose mechanisms are not separated.
4. **Biggest confound:** manual versus assisted conditions change algorithm, control, information and task burden together. For measurement, public-bootstrap recoverability is the largest immediate risk.
5. **First experiment:** scripted measurement/feasibility fixtures followed by the four-cell matched pilot in Section 33.
6. **Interesting result:** a replicated, practically consequential interaction or delayed reversal that survives completion and analyst checks and has a defensible mechanism.
7. **Mostly trivial result:** fixed wallet algorithms explain transaction differences, and replacing the LLM with a script preserves the conclusion.
8. **Keep wallet abstraction central?** Keep delegation/control as the broad subject; replace the variable name with exact permission or policy. Do not retain undefined abstraction as the causal factor.
9. **Keep privacy guidance?** Yes, as a randomized packet-supply intervention with a fixed payment objective; no claim of absent pretrained knowledge.
10. **Include social learning first?** No. Economic multi-agent interaction is sufficient; social learning belongs to a separate information intervention.
11. **Change before serious data collection:** freeze the estimand, threat model, control surface, baseline semantics, bootstrap treatment, failure denominator and pilot decision rules. Separate instrument development from confirmation.
12. **Supervisor advice for the next 3–6 months:** first resolve the measurement and interface design; then build only the reviewed payment/LLM/evaluator path needed for the pilot; run the pilot and make a documented continue/pivot decision; use the remaining period for powered fresh-block confirmation and a second-family replication if justified. If gated development cannot reach that point, reduce the research scope rather than rush evidence or fill in unimplemented phases.

### Evidence-supported requirements versus advisory preferences

The following separates recommendations that follow from prior work or experimental identification from choices that are my research judgment.

| Proposed roadmap change | Evidence or design requirement | Advisory preference |
| --- | --- | --- |
| Move away from knowledge/privacy emergence | Pretraining and self-reports cannot establish first acquisition; generative agents and Bitcoin ground-truth simulation have prior art. | Center the paper on operational translation of guidance. |
| Replace brand-based abstraction levels | Bundled interfaces do not isolate algorithm/control effects; brand labels underdefine executable behavior. | Start with one policy and enabled/disabled coin control. |
| Put ownership recovery ahead of aggregate scores | The research target requires independent labels, an adversary and error/coverage measures. | Use incremental fixed-initial-cohort recovery as the primary estimand, with whole-history outcomes secondary. |
| Add scripted baselines and run-level replication | Controller attribution and dependent observations require appropriate controls and units. | The two-controller baseline set and six-block initial feasibility budget are economical starting choices. |
| Delay social/government/economic richness | Each additional information/action intervention complicates attribution and increases scope. | Exclude them from the first paper rather than test their contributions now. |
| Replicate in a second family | Claims about multiple models require actual model evidence. | Two named families offer a practical scope; they are not a universal requirement for a case study. |

The practical next deliverable should be a reviewable experimental specification, not a new broad implementation phase. It should resolve bootstrap visibility, permitted override actions, exact guidance text, label construction, analyst definitions, estimands, attrition and pilot thresholds. Adoption would require an explicit roadmap decision under the project's existing review process. This advisory review makes that decision concrete; it does not adopt it.
