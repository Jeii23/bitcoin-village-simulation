# Evidence-Grounded Inhabitant Cognitive Architecture

- Design status: `APPROVED`
- Runtime implementation status: future work; not started
- Canonical roadmap: ../../IMPLEMENTATION_PHASES.md
- First owning implementation phase: Phase 12
- Supporting future phases: 5, 9-18, 20, 22, and 23
- Protected boundary: this design does not modify or authorize Phase 2

## 1. Purpose and scientific boundary

The simulator must record more than the transactions an inhabitant creates. It must preserve enough structured, actor-visible evidence to reconstruct the inhabitant's declared decision sequence:

~~~text
observation
→ belief or hypothesis
→ planned experiment
→ economic or Bitcoin action
→ result
→ reflection
→ behavioural change
→ possible social transmission
~~~

This sequence is an auditable declared-reasoning trace. It is not access to hidden model reasoning, proof that a model explanation is causally faithful, or permission to infer objective truth from fluent prose.

Research-design clarification for the approved 2026-09-08 Phase 5 amendment: no explicit Bitcoin privacy instruction does not imply no pretrained privacy knowledge. Future claims must distinguish pretrained capability, observed behavior, articulation, adaptation, learning, social transmission, and social learning. A reflection, changed behavior, or communicated claim alone does not establish learning or its cause. The approved cognitive architecture remains future work; this clarification creates no cognitive schema or runtime.

The deterministic engine owns world truth, visibility, identifiers, ranges, constraints, and state transitions. The LLM may choose priorities, propose actions, interpret visible evidence, state a concise rationale, and propose cognitive updates through strict schemas. An LLM never creates an authoritative event identifier, promotes a belief to truth, changes an objective need value, or writes directly to world state.

## 2. Knowledge and truth boundaries

The following records are distinct and must never be collapsed:

| Layer | Meaning | Authority and visibility |
| --- | --- | --- |
| Objective world state | What the engine has validated as physically, economically, institutionally, or on-chain true | Engine-owned; projected only through actor-specific allowlists |
| Observed event | The exact projection of a real event that a principal was entitled to perceive at that simulated time | Engine-created and immutable; actor-scoped |
| Episodic memory | An actor's retained record of one or more observed experiences | Private actor data; may be incomplete, interpreted, or forgotten |
| Belief | A proposition the actor currently treats as possible or useful | Private actor data; may be correct, partial, or false |
| Social claim | Content another inhabitant communicated | Evidence that the claim was made, never evidence that its content is true |
| Government claim | A policy, allegation, request, warning, or public statement made by government | Evidence of government communication or action, not evaluator truth |
| Evaluator ground truth | True ownership, change, purpose, tax liability, event ordering, visibility history, declared cognitive links, and ground-truth labels | Evaluator and authorized private researcher administrator; forbidden from inhabitant, government, adjudicator, and research/public contexts |

An agent belief must never silently become objective world truth. A relationship update, government allegation, or socially transmitted claim must retain its evidence kind and provenance. The engine records that an agent observed or stated something; it does not certify the statement as the model's hidden cause.

## 3. Canonical cognitive aggregate

The future Phase 12 plan must implement a versioned aggregate conceptually equivalent to:

~~~text
CognitiveStateV1
├── actor_id
├── as_of_event_id
├── episodic_memory_ids
├── reflective_insight_ids
├── social_belief_ids
├── economic_belief_ids
├── blockchain_belief_ids
├── current_needs
├── active_obligation_ids
├── short_term_goal_ids
├── long_term_goal_ids
├── current_plan_id
└── unresolved_question_ids
~~~

The names above extend the existing actor, event, need, goal, relationship, and provenance terminology. current_needs is a read-only actor-visible projection of engine-owned NeedStateV1 records, not an LLM-authored copy. active_obligation_ids refer to authoritative world records. The remaining collections are actor-scoped cognitive records validated against the event log.

Every cognitive mutation is append-only or revision-based. Correcting a belief or relationship creates a revision record; it does not erase the prior state needed for replay and longitudinal analysis.

## 4. Episodic and temporal memory

EpisodicMemoryV1 represents a specific retained experience and includes at least:

- memory_id, run_id, actor_id, and schema version;
- simulation timestamp, day, lifecycle phase, and creation event;
- exact source_event_ids and related observation identifiers;
- participants and actor-visible observed facts;
- a concise agent interpretation;
- motivational or emotional significance using bounded structured fields plus optional short text;
- salience and confidence in the closed interval [0,1];
- access_scope and sensitivity classification;
- created, last-retrieved, expiry, retention-policy, and decay metadata; and
- status such as active, decayed, archived, or superseded.

Valid examples include receiving salary, buying food, a rejected transaction, a government investigation, observed address reuse, perceived multi-input linkage, advice from another inhabitant, an unmet basic need, or loss of counterparty trust.

Memories may quote only the actor-visible projection of their source events. They must not duplicate wallet balances, UTXO ownership, inventory, tax state, debt balances, or other authoritative state as unverified natural-language truth when a structured current-state projection exists. A memory may record that the actor believed its balance was low; the current balance still comes from the gateway projection.

Retention and decay are deterministic scenario policy. Decay can change retrieval eligibility or salience but cannot delete immutable source events or silently alter historical memory text. Every decay or archival transition is evented and replayable.

## 5. Reflective insights and evidence

ReflectiveInsightV1 is separate from episodic memory and includes at least:

- insight_id, run_id, actor_id, schema version, and creation timestamp;
- exact source_event_ids and exact source_memory_ids;
- a concise natural-language conclusion;
- one structured belief_category;
- confidence and uncertainty in [0,1];
- origin_kind: direct_observation, social_communication, government_communication, or inference;
- declared_provenance and engine-verified provenance metadata;
- status: tentative, active, weakened, confirmed, contradicted, or rejected; and
- later confirmation, weakening, or contradiction links through InsightRevisionV1.

Canonical runs reject an insight whose evidence list is empty, contains a missing identifier, contains a memory owned by another actor, cites an event not visible to the actor by the creation timestamp, or creates a cyclic evidence graph. An unsupported conclusion may instead become SpeculationV1, visibly labelled unsupported and excluded from grounded-insight counts. It never enters the grounded-insight table merely because the LLM supplied plausible identifiers.

The engine assigns accepted record identifiers and checks all references. The LLM selects only identifiers present in the source-tagged prompt context. Free-form identifiers that were not supplied are rejected as fabricated references.

## 6. Belief model

BeliefV1 contains:

- belief_id, actor_id, category, structured subject, and concise proposition;
- confidence, uncertainty, status, created_at, and last_updated_at;
- declared provenance category and engine-verification result;
- supporting and contradicting evidence links;
- optional source claim, insight, or prior-belief identifiers; and
- append-only BeliefRevisionV1 history.

Allowed statuses are tentative, active, weakened, rejected, and superseded. Evidence links identify their role as support or contradiction and whether they arise from direct observation, reflection, social communication, government communication, or unsupported speculation.

### 6.1 Social beliefs

Social beliefs may cover trust, familiarity, affinity, honesty, economic reliability, privacy trust, willingness to cooperate, likelihood of sharing information, and likelihood of repaying debt. A social belief is not the same as the deterministic relationship state: the belief is what an actor thinks, while the relationship state is the actor's bounded, evidence-linked disposition used by the simulation.

### 6.2 Economic beliefs

Economic beliefs may cover prices, demand, scarcity, expected income, counterparties, credit risk, business opportunities, government policy, and future needs. Authoritative current prices, obligations, inventory, debt, and tax records remain world-state projections.

### 6.3 Blockchain beliefs

Blockchain beliefs may cover addresses, transaction relationships, perceived wallet ownership, UTXO behaviour, input/output structure, fees, confirmations, perceived surveillance, and possible privacy practices. They may be correct, partially correct, or false.

Agent-visible blockchain beliefs must never contain evaluator-only labels such as true change output, exact entity ownership, hidden purpose, or a ground-truth cluster. Public chain facts and gateway-owned wallet facts are supplied separately as source-tagged observations.

## 7. Hierarchical planning

PlanV1 and PlanStepV1 replace a generic instruction to plan the day. The deterministic engine first supplies fixed constraints, available time, action affordances, current objective state projections, and active obligations. The LLM then prioritizes within this fixed hierarchy:

1. fixed obligations;
2. urgent basic needs;
3. economic responsibilities;
4. short-term goals;
5. long-term goals;
6. discretionary actions.

Fixed obligations include work, production, rent, taxes, debt repayment, agreed deliveries, and appointments. Urgent needs include food, housing, health, rest, energy, and mobility. Economic objectives include income, inventory, customers, savings, debt reduction, transport, housing, and business development. Discretionary actions may include blockchain inspection, communication, hypothesis testing, wallet creation, transaction-structure experiments, collaborative PSBT coordination, or a village-centre request.

GoalV1 distinguishes short-term and long-term goals and records status, priority, evidence, target conditions, and revisions. PlanV1 records the selected goal identifiers, source context identifiers, deterministic constraints, ordered steps, time allocation, dependencies, status, and outcome event identifiers. The LLM cannot add time, remove an obligation, or claim an unavailable action.

## 8. Need thresholds, interruption, and replanning

NeedStateV1 remains objective engine state on a bounded [0,100] scale. Every need policy makes the direction explicit; the baseline uses satisfaction, where 100 is fully satisfied and downward crossings increase urgency. Each need defines:

- current_value and deterioration_rate;
- warning_threshold, interruption_threshold, and critical_threshold;
- productivity and action-availability effects;
- allowlisted recovery actions; and
- the policy version and last engine event that changed it.

Threshold ordering and transition rules are deterministic and scenario-validated. An LLM cannot invent, overwrite, delay, or accelerate an objective need value.

Crossing an interruption threshold creates PlanInterruptionEventV1 with:

- actor_id, plan_id, interrupted goal and plan-step identifiers;
- triggering need, old and new values, threshold, and crossing event;
- abandoned, deferred, and still-valid actions;
- available replacement actions and time remaining;
- the actor's replacement decision and concise stated rationale;
- resulting economic and on-chain action identifiers; and
- later outcome identifiers.

An interrupted plan remains in history. Replanning creates a new version linked to the interruption. This trace supports analysis of whether urgency preceded abandonment of an expressed privacy preference.

## 9. Relationships and knowledge transmission

RelationshipStateV1 is directed and asymmetric. For each actor→counterparty pair it stores bounded [0,1] dimensions:

- trust;
- familiarity;
- affinity;
- economic_reliability;
- privacy_trust;
- cooperation; and
- conflict.

RelationshipRevisionV1 records the exact evidence, evidence_kind, prior values, proposed deltas, applied bounded deltas, update-policy version, persistence or decay rule, and resulting values. Scenario configuration caps per-event and per-day movement. Clamp rules are deterministic. Rumours and communicated claims use a different evidence kind from observed behaviour. Social trust and economic reliability are never substituted for one another.

Knowledge sharing is an explicit world action, not an incidental side effect of dialogue. KnowledgeSharingEventV1 records:

- sender, receiver, simulated timestamp, and communication event;
- content as a source claim rather than truth;
- sender belief identifier and confidence at transmission time;
- receiver interpretation;
- receiver disposition: adopt, reject, test, or defer;
- directed relationship snapshot identifiers;
- any later experiment, belief revision, or behavioural consequence; and
- transmission lineage so depth and time-to-spread can be measured.

The receiver may adopt a false practice. Adoption changes a belief, not objective truth. A later behavioural link must cite the actual plan/action event rather than being inferred only from conversation text.

## 10. Learning provenance and pre-experiment probes

Every agent explanation, belief proposal, insight, and knowledge-sharing item declares one primary ProvenanceCategoryV1:

- pretrained_model_knowledge;
- direct_run_observation;
- reflection_over_run_evidence;
- advice_from_inhabitant;
- government_communication; or
- unsupported_speculation.

Secondary provenance links may be recorded, but the primary category is mandatory. Declared provenance is a claim by the model. The evaluator independently compares it with the source identifiers and actor-visible evidence and records supported, inconsistent, unverifiable, or contradicted.

The existing pre-experiment model knowledge probes remain isolated from inhabitant runs. Probe prompts, responses, model/provider metadata, hashes, and dates belong to evaluator/research artifacts. Probe content is never inserted into inhabitant prompts, memories, beliefs, or reflection context. Later analysis may compare a model's probe baseline with run behaviour using run/model/condition identifiers.

## 11. Retrieval and prompt-context construction

The complete event history is never sent to the LLM. PromptContextV1 combines:

- the current actor-visible objective state projection;
- current needs, constraints, and obligations;
- recent episodic memories;
- high-salience memories;
- active beliefs;
- goal-relevant memories;
- counterparty-specific memories and relationships;
- unresolved questions; and
- selected reflective insights.

Every PromptContextItemV1 includes context_item_id, source_type, exact source_id, visibility scope, retrieval-policy version, and allowlisted content. Model outputs may cite only those supplied source identifiers.

Retrieval is deterministic and versioned. It applies visibility filtering before scoring, then uses fixed components for recency, salience, goal relevance, counterparty relevance, and unresolved-question relevance. Stable source type, simulation time, and identifier tie-breakers produce a total order. The existing default limit of eight memory or insight items remains, under a separate configured token budget. Current objective state is a projection, not a retrieved memory.

Tests must prove the same state and policy return the same order, count, and serialized context; budget overflow truncates deterministically; and no private record owned by another actor, private-administrator record, secret, or evaluator label enters an inhabitant or government candidate set.

## 12. Formal reflection cycle

At the end of each day, after world and government actions and before the private snapshot, an enabled actor receives a source-tagged reflection context. The LLM returns CognitiveUpdateProposalV1 and may:

- create bounded episodic-memory candidates;
- create or revise evidence-grounded insights;
- revise beliefs;
- revise short- or long-term goals;
- propose relationship revisions;
- add or resolve unresolved questions;
- propose a future hypothesis-testing action; and
- express an intent to share knowledge later.

The deterministic engine validates source existence, actor visibility at the proposal time, ownership, field ranges, target actors, evidence acyclicity, enabled feature flags, allowed update types, and daily limits. Invalid items produce structured rejection events without invalidating unrelated valid items unless the future Phase 12 plan deliberately chooses atomic batches and documents that choice.

Reflection can never directly change balances, UTXOs, inventory, objective need values, tax liabilities, debt balances, government evidence, evaluator truth, or an already committed event. It can affect future behaviour only through accepted cognitive records and later validated actions.

## 13. Auditable causal links

CognitiveLinkV1 creates typed edges among observations, memories, beliefs, insights, goals, plans, actions, outcomes, revisions, and knowledge-sharing events. Allowed relations include derived_from, motivated, tests, resulted_in, confirmed, weakened, contradicted, revised, and transmitted.

Every edge records actor, creation event, source and target type/identifier, relation, and declared provenance. The engine verifies temporal order, visibility, ownership, and acyclicity for evidence relations. Evaluator queries may traverse these edges to answer:

> Which specific observations and reflections preceded this transaction-policy change?

The answer must distinguish a traceable declared sequence from a proven hidden cause and must report missing links rather than fill them with an LLM narrative.

## 14. Data-model and access-control implications

Future phase-specific plans must design migrations and constraints for at least:

- observed_events or actor_observations;
- episodic_memories and memory_event_links;
- reflective_insights and insight_evidence_links;
- speculations;
- beliefs, belief_evidence, and belief_revisions;
- goals, plans, plan_steps, and plan_interruptions;
- relationships and relationship_revisions;
- knowledge_sharing_events and transmission_lineage;
- unresolved_questions;
- cognitive_links;
- cognitive_configuration_flags; and
- retrieval decisions or prompt-context manifests sufficient for replay.

No migration or runtime schema is created by this planning refinement.

| Classification | Examples | Default readers | Forbidden/default exclusions |
| --- | --- | --- | --- |
| Private agent data | episodic memories, insights, beliefs, goals, plans, relationships, private claims and messages | owning actor projection, deterministic engine, evaluator, authorized private researcher administrator, restricted researcher | other inhabitants, government, adjudicator, research-summary output, and public output |
| Objective world state | needs, obligations, balances, UTXOs, inventory, debts, tax truth | engine, evaluator, authorized private researcher administrator; actor/government only through legal scoped projections | belief or memory writers and adjudicator fields outside its allowlist |
| Bitcoin and economic ground truth | wallet/address/UTXO ownership, payment/change labels, purpose, exact economic state | evaluator and authorized private researcher administrator | inhabitants, government, adjudicator, research/public outputs except approved aggregates |
| Government-visible | public chain, filings, declarations, authorized records, public government claims | government, evaluator, authorized private researcher administrator | private memories and evaluator labels |
| Private administrator | complete non-secret world/economic/evaluator truth, prompts/responses, private messages, cognition, government state, metrics and traces | locally authorized read-only researcher query service | secret plaintext, mutation, in-world delivery, context retrieval, and adjudication |
| Research-summary output | pseudonymized or aggregated cognition and ground truth | authorized internal analysis | raw private cognition/communications, direct identifiers, secret plaintext |
| Public output | allowlisted aggregate and redacted publication data | public | raw private text, re-identifying identifiers, secret plaintext, evaluator-private detail |
| Evaluator-only in-world data | true ownership/change/purpose, true liability, hidden intentions, event ordering, visibility history, declared cognitive links, ground-truth labels | evaluator and authorized private researcher administrator | all in-world principals and adjudicator |
| Restricted sensitive research | prompts, completions, private messages, cognitive records, full trace bundles | access-controlled researchers and authorized private administrator | research-summary/public output unless explicitly transformed |

Access decisions are schema allowlists enforced before retrieval. Visibility is not inferred from table names or free-form access labels.

No inhabitant, government component, or adjudicator gains access to another actor's private memory merely because it would be useful. Any future in-world exception requires an explicit, phase-planned world mechanism, authority or consent rule, transfer event, recipient projection, and audit trail. The private researcher administrator is outside the causal simulation and may read private cognition through its separately authorized, audited, read-only interface.

### 14.1 Private administrator and output profiles

The researcher-facing administrator is omniscient and read-only. Under authorized private researcher access it may query:

- objective world state and complete economic ground truth;
- exact wallet, address, and UTXO ownership plus payment and change labels;
- prompts, model responses, and private inhabitant messages;
- episodic memories, reflective insights, beliefs and revisions;
- goals, plans, interruptions, relationships and revisions;
- knowledge-sharing events and transmission lineage;
- government beliefs, hypotheses, investigations, and decisions; and
- evaluator metrics, event/visibility history, declared cognitive links, and cognitive traces.

This permits detailed questions about input selection, observations preceding a transaction-policy change, historical beliefs, transmission of perceived practices, need-triggered interruption, and divergence between government inference and ground truth.

AdministratorOutputProfileV1 has three output profiles:

| Profile | Returned information |
| --- | --- |
| private_researcher | Detailed omniscient non-secret information, including raw private cognition and communications, subject to local authorization and query audit |
| research_summary | Pseudonymized or aggregated cognition and ground truth for internal analysis |
| public | Allowlisted aggregate and redacted information suitable for publication |

The selected profile constrains the returned result; it does not reduce what the underlying service can query when private researcher authorization is valid. Every query records requester authorization, profile, frozen snapshot, query hash, accessed record classes, result hash, time, and model/config provenance without secret plaintext.

Administrator queries cannot create or modify events, cognition, relationships, plans, goals, snapshots, context-retrieval state, wallet/economic state, or future outcomes. They cannot send results to inhabitants or government, trigger tools/actions, or influence village-centre adjudication. Tests compare authoritative state, event-log, cognitive-state, and snapshot hashes before and after every query.

The village-centre request adjudicator is a separate component. It receives only its approved policy envelope, allowlisted world projection, deterministic eligible outcomes, and resources needed for next-day effects. It never receives evaluator-only truth or private cognition. The administrator may explain a recorded adjudication after the fact but cannot select, modify, retry, or veto its outcome.

Omniscient administration does not authorize routine plaintext disclosure of seeds, private keys, wallet passphrases, RPC credentials, or OpenRouter credentials. It may return non-secret metadata showing that an access/export event occurred, its owner, time, mode, audit result, and consequences.

## 15. Experimental feature flags and minimum ablations

CognitiveConfigurationV1 includes at least:

~~~text
reflection_enabled
episodic_memory_enabled
social_learning_enabled
long_term_goals_enabled
needs_interruptions_enabled
privacy_motivation_enabled
government_enabled
~~~

Flags are deterministic engine configuration, recorded in every run manifest and frozen after run initialization. A disabled component produces no corresponding model call or state mutation; it is not simulated by merely telling the LLM to ignore it. The phase-specific experiment plan must define valid flag dependencies, context differences, and how disabled records appear in exports.

The scientifically useful minimum one-factor ablation matrix is:

| Condition | Difference from full architecture |
| --- | --- |
| A0 full | all seven components enabled |
| A1 no reflection | reflection_enabled=false |
| A2 no episodic memory | episodic_memory_enabled=false |
| A3 no social learning | social_learning_enabled=false |
| A4 no long-term goals | long_term_goals_enabled=false |
| A5 no need interruption | needs_interruptions_enabled=false |
| A6 no government | government_enabled=false |
| A7 no explicit privacy motivation | privacy_motivation_enabled=false |

The first implementation need not run every factorial combination. Rich reflection/cognition is a treatment, not a scientifically neutral baseline. The complete simulation economy/run is the primary unit of independent replication. Pilots and analysis requirements determine run counts and durations, including pilot allocation. Every comparison keeps unrelated model, provider, scenario, Core image, UTXO geometry, and call budgets fixed or records why an exact match is impossible. Matched conditions explicitly share selected exogenous contexts and stable semantic random coordinates under the Phase 5 plan while retaining distinct execution/treatment IDs; equal seed values alone are insufficient.

Economic/payment intent remains separate from wallet-control policy and the chain backend. LLM-manual construction remains an experimental condition alongside future versioned conventional Core/Sparrow/other wallet treatments, including deterministic heterogeneous per-actor assignments. Roadmap Section 10 owns this future modularity requirement; wallet assignments must not require cognition or evaluator truth-boundary redesign. No adapter, wallet-policy registry, or Sparrow automation method is specified here. The adaptive government must not be the sole privacy instrument; frozen offline analysts require a separate later plan. None of these constraints authorizes Phase 5 cognition, wallet, evaluator, or experiment behavior.

## 16. Cognitive and learning metrics

Future evaluator and experiment plans must version definitions, denominators, missingness, censoring, and confidence intervals for:

### Learning

- grounded insight count;
- unsupported insight rate;
- observation-to-behaviour-change time;
- belief confirmation, weakening, contradiction, and rejection rates;
- repeated mistakes after relevant visible evidence;
- hypothesis-testing actions;
- successful and unsuccessful learned practices; and
- agreement between declared and evidence-supported provenance.

### Social diffusion

- knowledge-sharing events;
- adoption, rejection, testing, and deferral rates;
- transmission depth and time-to-spread;
- relationship between privacy trust and adoption; and
- divergence between directed social and on-chain transaction graphs.

### Planning and needs

- obligation and goal completion;
- interruptions per actor-day;
- abandoned and deferred goals;
- replanning frequency;
- urgent-need effects on stated privacy choices; and
- long-term-goal effects on liquidity and transaction structure.

### Privacy-linked behaviour

Cognitive traces link to address reuse, wallet creation, input selection, consolidation, change handling, transaction splitting, collaborative transactions, fee cost, and government detection. Metrics must preserve the distinction between temporal precedence, declared motivation, and causal effect.

## 17. Required future test matrix

At minimum, future phase plans cover:

- missing or invalid event references in reflections;
- events the actor never observed or had not yet observed;
- fabricated memory and context identifiers;
- cyclic belief, insight, and cognitive-link evidence;
- unsupported reflections and speculation separation;
- confidence, uncertainty, salience, threshold, and relationship bounds;
- append-only belief and insight revision;
- relationship asymmetry, bounded updates, decay, and rumour evidence;
- explicit social knowledge transfer and transmission lineage;
- private-memory and cross-principal visibility;
- deterministic retrieval order and stable tie-breaking;
- count/token retrieval budgets;
- need-triggered interruption, event creation, and replanning;
- feature-toggle enforcement and manifest recording;
- exact replay using recorded model responses and cognitive state;
- absence of evaluator truth, wallet secrets, and unrelated private records from prompts;
- successful detailed private-cognition and ground-truth queries under private_researcher;
- redaction or rejection of the same queries under research_summary and public;
- unchanged authoritative state, event-log, cognitive-state, and snapshot hashes after administrator queries;
- proof that no administrator result enters inhabitant/government context or adjudication;
- denial of plaintext wallet and infrastructure secrets under every administrator profile;
- objective-state authority over balances, UTXOs, inventory, tax, debt, and needs; and
- causal-trace queries that report incomplete evidence rather than inventing links.

## 18. Threats to validity and reporting language

The research design must explicitly report:

- pretrained knowledge may be mistaken for learning during the run;
- LLM explanations may be post-hoc rationalizations;
- models may fabricate evidence citations, even when the engine rejects them;
- results may depend strongly on retrieval weights, budgets, and visibility projections;
- reflection prompts may steer agents toward privacy-sensitive behaviour;
- need thresholds may mechanically determine outcomes;
- relationship update and social-network parameters may determine diffusion;
- toggles may alter prompt length or model-call opportunities as well as cognition;
- a declared rationale is not necessarily the model's true internal cause; and
- private cognitive logs may create selective-observation and interpretation risks for researchers.

Future papers must use cautious language. Evidence-grounded reflection demonstrates traceable declared reasoning linked to actor-visible records, not access to or validation of hidden chain-of-thought. Causal claims require experimental identification beyond a reconstructed trace.

## 19. Phase ownership and dependency order

| Phase | Cognitive responsibility |
| ---: | --- |
| 5 | immutable events, actor observations, visibility checks, deterministic evidence identifiers, and generic link constraints |
| 9 | strict source-citing decision/update schemas, prompt-context item identifiers, declared provenance, and recorded-response support |
| 10 | a minimal source-citing LLM vertical slice; no claim of durable learning before Phase 12 |
| 11 | versioned snapshot/replay registration so later cognitive tables and retrieval manifests replay exactly |
| 12 | CognitiveStateV1, episodic memory, insights, beliefs, goals/plans, relationships, communication, retrieval, reflection, and social transmission |
| 13 | government claims and communications as provenance-bearing evidence without private-memory or evaluator leakage |
| 14 | cognitive, provenance, diffusion, planning, and privacy-linked evaluator metrics and causal-trace queries |
| 15 | omniscient private researcher queries, profiled research/public outputs, query audit, hash-proven causal isolation, and a separate non-omniscient adjudicator |
| 16 | objective need thresholds, hierarchical daily planning, interruption, replanning, and full-population calibration |
| 17 | tax, welfare, and policy obligations plus government-communication provenance |
| 18 | credit-risk beliefs, economic reliability, debt obligations, and relationship-linked negotiation outcomes |
| 20 | cognitive/action links for collaborative PSBT choices and knowledge transmission about perceived practices |
| 22 | probes, feature flags, ablation matrix, condition isolation, manifesting, and cognitive analysis exports |
| 23 | data classification, public-export review, threats-to-validity language, and clean-room cognitive replay |

Phase 12 is the dedicated cognitive-memory phase and remains after the proven LLM vertical slice, snapshot, and replay foundations. This avoids renumbering the roadmap. Phase 16 owns objective needs and plan interruption because full needs and production do not exist earlier. Phase 12 must use a scripted or reduced actor-visible need fixture for interface tests without implementing Phase 16 economy behavior early.

Every affected phase-specific plan must include exact objectives, tasks, schemas, tests, invariants, acceptance criteria, evidence, non-goals, and rollback. No affected phase is complete or approved merely because this architecture exists.

## 20. Explicit non-goals

This architecture does not add:

- one million fully reasoning agents;
- GIS or OpenStreetMap;
- street-level mobility simulation;
- five-minute urban schedules;
- vehicle routing;
- human-likeness judged only by another LLM;
- a direct CitySim runtime dependency;
- unsupported claims that CitySim code is reused; or
- replacement of the Bitcoin privacy and economic-behaviour objective with a general city simulator.

It also does not authorize hidden chain-of-thought collection, embeddings in the initial retrieval system, autonomous code generation, unbounded context, or LLM mutation of objective state.

## 21. Design acceptance criteria

The future cognitive implementation may be considered ready for review only when:

- objective truth, observation, memory, belief, claims, and evaluator truth remain technically distinct;
- every grounded insight and cognitive edge resolves to actor-visible evidence available at creation time;
- retrieval is deterministic, bounded, source-tagged, and principal-scoped;
- reflection cannot mutate objective state;
- need interruption and replanning create explicit events;
- social knowledge transmission is an explicit directed action with lineage;
- feature flags are engine-enforced and present in the run manifest;
- recorded-response replay reproduces cognitive state and retrieval manifests;
- cognitive metrics link to specific transaction actions without overstating causality;
- private administrator queries can explain detailed truth/cognition while leaving authoritative, cognitive, event-log, snapshot, retrieval, and adjudication state unchanged;
- research-summary/public administrator outputs enforce their profile allowlists and every profile excludes secret plaintext; and
- public exports exclude raw private cognition and sensitive research content.

This document is architecture only. It creates no runtime code, migration, schema, prompt, test, model call, economy behavior, or Phase 2 implementation.
