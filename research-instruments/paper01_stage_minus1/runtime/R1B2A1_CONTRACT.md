# Contract draft: slice R1b-2a1, durable amendments for the O9 quote path (Paper 1, Stage -1a)

Status: final for the R1b-2a1 developer prompt. The second contract review (reviewed together with the byte-level fixtures and expected results of section 13) asked for repairs; the owner decided that its essential findings are repaired here without a further contract review, that the result review of the implementation checks them, and that the remaining findings are recorded limits (section 17). Nothing here is implemented. It grants no authority for configuration, provisioning, Core execution, network use or model calls.

Sources: the plan extracts; spec/isolation_inventory.md, spec/rpc_allowlist.md, spec/o9_prototype_cases.md, spec/source_evidence.md; the R1a contract and package and the R1b-1 contract and package, as committed (project commit f56581ec). Precedence: operator decisions and plan extracts, then the specifications, then the R1a and R1b-1 contracts, then this draft. A difference from a higher source is a defect of this draft, except for the rulings of section 14, which need the operator's adoption when the contract is approved.

## 1. Purpose, claims and limits

R1b-2a1 amends the committed durable core (paper01_durable) so that a later quote layer (slice R1b-2a2) can run the O9 quote catalogue through it. It adds a store profile; durable gate, observation, eligibility and evidence frames; derivation of read and funding outcomes from the stored response bytes; derived records and comparisons; quote stop reasons with verifiable evidence; and a repaired replay of owed frames and owed stops. Every rule that decides what replay accepts lives in paper01_durable, which never imports the quote layer. R1b-2a1 has no transport, sends nothing, and has no coordinator, cache, view or export.

Claims (with a fake dispatcher in tests, and with a test process killed by SIGKILL at the cuts of section 12):
- In a profiled store, no read or funding attempt of a quote context is admitted unless that context's durable gate state allows its method in the current generation.
- The state, output hash, selected set and decision stop of a quote read or funding outcome are derived from the stored response bytes and the sealed registry, live and on replay; the caller declares none of them.
- Observation status, readiness, eligibility, attestation checks and comparisons are re-derived on replay from retained bytes; a caller-declared status cannot pass replay.
- An ACCEPT and a DONE gate are bound to an observation that is the latest of its context, matches the sealed registry, and has no funding admission or completion of that context after it, with no funding attempt of the context outstanding, all under the admission lock.
- Every quote stop is written only with evidence that replay re-derives; when the evidence cannot be written, the store still stops, with the write failure's own reason (section 9).

Side-effect claim, limited: what is claimed is equality of the specified observation projections at the observation checkpoints, and nothing else. Premise P-FROZEN (labelled premise, not a claim): selection-relevant Core state does not change during the reads of one observation, nor during the interval in which concurrent funding attempts of one context are in flight. The mock tests cannot show it for real Core. Reopening condition: before any claim that real Core funding candidates saw frozen state, the mechanism question reopens (it is not answered by this slice or by P-NOWRITER).

Stated limits:
- A funding INTENT admitted before a STOP may still be sent by its caller after the STOP (a send happens outside the lock, after begin returned). Recovery lists these attempts (after_stop_dispatch, section 11). Transport telemetry is R1b-2a2's; a missing telemetry record after a kill means unknown, never zero.
- An unwritable STOP followed by later frames stays INTEGRITY_FAILURE on replay (kept limit of R1b-1, deferred class).
- The caller chooses which completed reads make an observation, a readiness list or an eligibility check, within the rules of section 7: an omitted read is not refused. Every completed read that no OBSERVATION, GATE or ELIGIBILITY lists and no STOP names as evidence is reported in unreferenced_reads (section 11), so that an omission is visible on replay; R1b-2a2 treats a non-empty list as blocking a successful prototype verdict (section 15).
- Everything listed in section 1 of the R1b-1 contract as not claimed stays not claimed.

Not R1b-2a1: the transport, typed read adapter, request bytes, coalescing, coordinator, controller views, exception boundary, SECRET_EXPOSURE and the coverage report (R1b-2a2, which closes the deferred items of section 15 before its developer prompt); preparation and validation contexts, signing checks against actual bytes (R1b-2b); the export record, the LIFE credential, DA12, wallet counters and the redundant-ACCEPT optimization (deferred with reopening conditions).

R1a files do not change. R1b-1 files change only as section 2 lists. If R1b-2a1 cannot be built otherwise, that is a defect to report, not a licence to edit.

## 2. Location, imports, encodings, scope budget

New modules: runtime/paper01_durable/derive.py (pure derivations of section 5) and runtime/paper01_durable/profile.py (profiled admission and replay rules of sections 6 to 10). Changed R1b-1 modules: common.py (tags, reasons), journal.py (field sets), store.py (payload names), clock.py (open record profile field), ledger.py (operations), recovery.py (replay and result). Tests in runtime/tests_profile/, fixtures installed under runtime/tests_profile/fixtures/ with their FORMAT.md. paper01_runtime, runtime/tests/ and the files of runtime/tests_durable/ do not change, except the R1b-1 tests section 10 names. The R1a and R1b-1 suites run unchanged with the amended package, for the three seeds.

Imports of the two new modules: base64, dataclasses, hashlib, json, typing, paper01_runtime, and the paper01_durable modules. No os, no file access, no clock read: file and clock access stay in store.py, ledger.py and recovery.py as in R1b-1. Commands and seeds: R1b-1 section 2.

New tags under the R1b-1 enc rule: paper01_o9_observed_v1 (observation projection), paper01_o9_attestation_v1 (attestation record and settings digest), paper01_o9_record_v1 (derived record). canon(obj) below means the enc body without tag and zero byte: json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False) as ASCII bytes.

Scope budget for implementation code (section 1c of the workflow; this is the baseline for later rounds): at most 8 implementation files added or changed (the 2 new and 6 changed modules above), with a total size after the change of at most 112,000 bytes (the 6 changed modules are 64,035 bytes at f56581ec). Test files do not count, but each added or changed test file is listed with its size.

## 3. Store profile and compatibility (DA14)

The OPEN record may contain one more field, "profile", whose only value is "paper01_o9_quote_profile_v1"; validate_open accepts the record with or without it and refuses any other value (OPEN_FORM). A store whose open record has the field is profiled; recovery reads the profile from private/open.json.

Unprofiled store: every R1b-1 rule, frame, refusal and recovery result stays byte-identical, except the every-store amendments DA9, DA10 and DA11 (section 10), which change no R1b-1 expected value. A new frame type, or the profiled field set of ACCEPT or STOP, in an unprofiled store is INTEGRITY_FAILURE on replay; a profiled operation of section 7 on an unprofiled store is refused (PROFILE).

Profiled store: R1b-1 rules apply except where sections 6 to 11 change them, and only for the eight quote contexts. Preparation, validation, seals, signing and the signing slots keep the R1b-1 rules.

## 4. Inputs added

The context_registry seal content is unchanged. A profiled gate needs these registry fields: tip (hash, height), history, addresses, outpoints, intents, wallet_flags, mempool_size, effective_settings. gate_restore refuses MISSING_ASSUMPTION when one is absent (refusal, nothing written; never a stop). The attestation record (section 5.6) is given to gate_restore and recheck as bytes. No new OPEN input besides profile.

## 5. Derivations (derive.py; pure functions, used live and on replay)

5.1 Read state. For a read attempt of a quote context: no stored payload (none given, oversize, or the payload write failed) gives UNRESOLVED; R1a parse_response(raw, attempt seq) refusing gives UNRESOLVED; an "error" member that is not null gives ERROR; otherwise OK. Reason as R1b-1 (rpc_error, transport_unknown, null).

5.2 Read projection. The result of an OK read is projected by the closed per-method field list pinned in FORMAT.md item 3 of the fixtures (section 13; the lists of the R1b-2a draft, unchanged) (amounts through R1a amount_sats to integer sats; fields outside the list ignored, listunspent spendable and every key-origin field included). A projected field that is missing or of another JSON type is a projection failure (a bool is not an integer).

5.3 Read parameters. The expected params of a read are R1a params_for(method, registry, context, wallet, slots) with the context's wallet for wallet routes, slots {"height": 0} for getblockhash, {"address": a} for getaddressinfo, {"txid", "n"} for gettxout, {"txid", "blockhash"} for getrawtransaction. A read used by a gate, an observation or an eligibility check must have input_hash = SHA-256 of canon(expected params) (READS_FORM otherwise).

5.4 Observation. The read list of a complete observation of context c is: listunspent, listlockunspent, getwalletinfo, getblockchaininfo, getmempoolinfo, then getaddressinfo of every registry address whose owner is c's wallet, in registry order. Projection {"utxos", "locks", "wallet", "tip", "mempool", "addresses"} from those reads. Predicted projection from the sealed registry, pinned in FORMAT.md item 4: unlocked outpoints as utxos, locked ones as locks, wallet flags with lastprocessedblock = tip, tip from the registry with chain regtest, headers = blocks and initialblockdownload false, mempool {loaded true, size mempool_size}, owned addresses with ismine true, solvable true, iswatchonly false. Status: incomplete when some listed read is not OK or its projection fails (the list must end at the first such read; detail read_not_ok or read_projection); otherwise match when the projection equals the prediction, else mismatch with detail the first differing key in the order utxos, locks, wallet, tip, mempool, addresses. observed_digest = SHA-256 of enc(observed tag, projection) for match and mismatch, null for incomplete.

5.5 Readiness. The readiness read list of context c is getnetworkinfo, getblockchaininfo, getblockhash(0), getindexinfo, getmempoolinfo, listwallets, getwalletinfo, then getrawtransaction(txid, blockhash) of every registry history entry in registry order. Checks, in list order and within a read in this order, each with its detail token: any read not OK (read_not_ok) or projection failure (read_projection); getnetworkinfo version 300300 (network_version), networkactive false (network_active), connections 0 (network_connections); getblockchaininfo chain regtest (chain), headers = blocks (headers_blocks), initialblockdownload false (ibd), bestblockhash = registry tip hash (tip_hash), blocks = registry tip height (tip_height); getblockhash = OPEN expected genesis_hash (genesis); getindexinfo txindex.synced true (txindex_synced), best_block_height = tip height (txindex_height); getmempoolinfo loaded true (mempool_loaded), size 0 (mempool_size); listwallets = [c's wallet] (wallets); getwalletinfo lastprocessedblock = registry tip hash and height (wallet_tip); getrawtransaction txid equal (history_txid), blockhash equal (history_blockhash), confirmations = tip height − entry height + 1 (history_confirmations). The first failing check gives READINESS_FAILURE with that detail and, as evidence, that read.

5.6 Attestation. Bytes are well-formed when they are at most 65536 bytes and equal enc(attestation tag, obj) for a JSON object obj (ATTESTATION_FORM otherwise; a refusal). Closed fields and check order: context (str, equal to the gate context), generation (int, equal to the gate generation), executable_sha256 (64 lowercase hex, equal to OPEN expected executable_digest), pid (int ≥ 1), pid_start_ticks (int ≥ 0), pid_ns_inode (int ≥ 1), net_ns_inode (int ≥ 1), endpoint (str, equal to OPEN expected endpoint), socket_owner_uid (int ≥ 0), datadir_lock_inode (int ≥ 1), settings_sha256 (64 lowercase hex, equal to SHA-256 of enc(attestation tag, registry effective_settings)), startup_ns (int, 0 to 120 × 10^9), client_count (int, equal to 1). For each field in this order: absent, wrong type or failed value rule gives that field name; after all fields pass, any other field gives unknown_field. These are consistency checks of the record; they do not prove that its producer told the truth (producer truthfulness is an R2 obligation). Re-check: well-formed bytes equal to the generation's RESTORED GATE payload pass; otherwise the detail is the first field in the order above whose presence or value differs, or unknown_field.

5.7 Eligibility observation. For an exact template with submitted outpoints P (canonical order) and read list gettxout(p) for p in P, the R1a eligibility observation row of p is the object with exactly the fields txid and vout (those of p); gettxout_present, value_sats and script_hex (false, null and null when the projection is null; else true and the projection's value and script_hex); ismine and solvable from the observation's addresses projection entry whose scriptPubKey equals the coin's registry script_hex (false and false when none). FORMAT.md item 14 pins it. A null projection therefore reaches validate and gives INELIGIBLE unspent. The decision is R1a eligibility.validate(registry, c's wallet, declared set, submitted set, rows) with declared = submitted = the template's set (the bound set for X_D) as registry outpoint records. Any gettxout read not OK or with a failed projection gives UNRESOLVED_VALIDATION observation_read_failed before validate is called. Status ELIGIBLE, INELIGIBLE (validate REFUSED, check = its check) or UNRESOLVED_VALIDATION (check = its field).

5.8 Funding decision. For a funding attempt of a quote context: no stored payload gives UNRESOLVED transport_unknown. Otherwise R1a classify_funding(raw, attempt seq): UNRESOLVED gives UNRESOLVED transport_unknown; FAILURE gives FAILURE rpc_error (unreachable while R1a FAILURES is empty); PROPOSAL: R1a normalize(psbt) refusing gives INVALID proposal_invalid with check normalize_refused; else validate_funded(Request(intent, mode, params), registry, original input count = number of inputs of the PSBT's unsigned transaction, normalized, fee, changepos), where params are the funding params of section 7 (begin_funding). Passing gives PROPOSAL with output_hash = normalized_psbt_sha256 and, for an automatic template, selected_set = the sorted registry logical names of the normalized inputs; failing gives INVALID proposal_invalid with check = the first failing check in R1a CHECKS order. Decision stop of an INVALID: input_count and input_set give INPUT_CHANGE; negative_excess and unknown_surplus give UNEXPLAINED_SURPLUS; normalize_refused and every other check give OUTPUT_MISMATCH; detail = the check. The input_count row cannot be reached from stored bytes (both counts come from the same transaction): its test is labelled fault injection and follows live.json injection row FI3 (an original input count one higher than the PSBT's).

5.9 Comparison. Due once for each X_D key disposition (its funding OUTCOME, or its ALIASED TERMINAL) whose bound D OUTCOME is a PROPOSAL; the exact side is the X_D OUTCOME, or the alias target (an OUTCOME, or a pre-attempt TERMINAL). differing = R1a compare_d_exact on the two normalized PSBTs with their reported fees and change positions when both stored responses classify as PROPOSAL envelopes and normalize, else null. Status: no_parity_evidence when the exact side is not a PROPOSAL; otherwise parity (no difference), metadata_only (only metadata differs; retained, review required, no parity declared) or structural (a structural difference: owed stop O9_ASYMMETRY with detail the first structural field). Two proposals that pass validate_funded on the same set cannot differ structurally, so the O9_ASYMMETRY tests are labelled fault injection and follow live.json injection rows FI1 (an ALIASED TERMINAL, with its cut before the STOP) and FI2 (an X_D OUTCOME), each with the comparison forced to structural, differing [[outputs, structural]]. When the exact side is a normalizable INVALID, its differing list is kept as a private diagnostic and the operative stop is the decision stop (no second stop).

5.10 Record. record(model, key) returns enc(record tag, obj) for a disposed consumption key of a quote context, with exactly these fields (null where the table says):

| Field | Value | Null when |
| --- | --- | --- |
| key, triple, bound_set | as in the disposing frame | bound_set unless X_D; triple for INCOMPLETE |
| disposition, ref, state, reason | "outcome" with the OUTCOME seq, or "terminal" with the TERMINAL seq; their state and reason | never |
| attempt, counter, request_params_sha256 | the funding INTENT seq, counter and input_hash | terminal |
| response | {"size", "sha256", "stored"} of the OUTCOME | terminal, or no response |
| decision | {"check", "stop"} of 5.8 | terminal |
| proposal | {"normalized_psbt_sha256", "normalized_unsigned_tx_sha256", "old_to_new", "inputs" [[txid, vout, value_sats, script_hex]] in normalized order with registry values (null for an unregistered outpoint), "outputs" [[script_hex, value_sats]], "fee_sats", "changepos"} | the response does not classify as a PROPOSAL envelope or does not normalize |
| funded | {"fee_sats", "modeled_vsize", "excess_over_modeled_sats" (fee − modeled_vsize), "excess_cause" (none when 0, declared_surplus_to_fee when positive), "maximum_signed_transaction_weight", "selection_model_input_vbytes", "selection_model_noninput_vbytes", "selection_model_with_change_vbytes", "change_sats", "change_destination" (used or registered_unused)} from validate_funded | state is not PROPOSAL |
| selected_set | as in the OUTCOME | not an automatic PROPOSAL |
| observation_before | the latest OBSERVATION of the context at the funding INTENT, or the ELIGIBILITY's observation | INCOMPLETE and ALIASED terminals |
| eligibility | the ELIGIBILITY seq | not exact, or ALIASED or INCOMPLETE |
| alias_of | the ref of an ALIASED TERMINAL | not ALIASED |
| settings | {"registry_settings_sha256", "attestation_settings_sha256"} (the second from the generation's RESTORED GATE payload) | never |
| final_measured | the string not_signed | never |

The record holds only what is known at its disposing frame. It is a derived value: never journaled, never a payload of this slice. Comparisons and post-attempt observations are separate derived values (section 11).

## 6. Frames (journal.py field sets)

New dispatch.log types, allowed only in a profiled store:

| Type | Fields besides seq and type |
| --- | --- |
| GATE | context, generation, from, to, reads, observation, name, size, sha256, wall_ns, mono_ns |
| OBSERVATION | context, generation, reads, status, detail, observed_digest |
| ELIGIBILITY | key, triple, bound_set, observation, reads, status, check |
| EVIDENCE | purpose, context, generation, name, size, sha256 |

GATE: to RESTORED has from INACTIVE, reads [], observation null and the attestation as payload private/gate-<seq>.json; to READY has from RESTORED, reads = the readiness read seqs (5.5) and observation = an OBSERVATION seq, name, size and sha256 null; to DONE has from READY, reads [], observation = an OBSERVATION seq, no payload. wall_ns and mono_ns are the operation's clock reading. There is no INVALIDATED frame: after a STOP the active context's effective state is INVALIDATED (derived, section 11).
OBSERVATION: reads is the list of read seqs (5.4); status match, mismatch or incomplete; detail null for match; observed_digest per 5.4. No payload.
ELIGIBILITY: key is an exact template's consumption key, triple and bound_set derived as for begin_funding, observation an OBSERVATION seq, reads the gettxout read seqs in canonical outpoint order, status and check per 5.7 (check null for ELIGIBLE).
EVIDENCE: purpose restore or recheck; payload private/ev-<seq>.json holding the rejected attestation bytes exactly as presented.

Changed field sets in a profiled store: ACCEPT adds observation (an OBSERVATION seq); STOP adds evidence_ref (a seq or null). evidence_sha256 stays null in every store. The funding INTENT of a profiled quote context has input_hash = SHA-256 of canon(funding params) instead of null. Unprofiled field sets are unchanged. journal.schema accepts the R1b-1 or the profiled field set of ACCEPT and STOP; replay checks that the set matches the store profile.

Payload names (DA8): private/gate-<seq>.json and private/ev-<seq>.json join the closed grammar, seq being that of the referencing GATE or EVIDENCE frame. Integer fields as R1b-1 NUMERIC_FIELDS, plus GATE generation, wall_ns, mono_ns, size (nullable), observation (nullable); OBSERVATION generation; ELIGIBILITY observation; EVIDENCE generation, size; ACCEPT observation; STOP evidence_ref (nullable); every element of a reads list.

## 7. Profiled operations (quote contexts)

Context order and generations: contexts are restored strictly in R1a QUOTE_CONTEXTS order, each at most once; a context can be restored only when every earlier one is DONE; one context is active at a time. generation = the context's position in QUOTE_CONTEXTS (1 to 8). Gate states INACTIVE, RESTORED, READY, DONE (durable, from GATE frames) and INVALIDATED (derived after a STOP).

Methods per state: RESTORED allows the readiness reads, getrawtransaction and the observation reads; READY allows the observation reads, gettxout and funding; nothing else for a quote context (refusal GATE).

Every operation below runs under the one admission lock of R1b-1 (P10), requires the store OPEN (STORE_STATE) and profiled (PROFILE), takes one clock reading at its start and applies the R1b-1 checks with reserve write and the context's tip_time (the 24-hour check), stopping with the R1b-1 reason when one fails. Refusals write nothing and charge nothing. Malformed integer arguments (a bool, a float, a negative value) are refused with the operation's own form code, never INTEGRITY_FAILURE.

Window rule: an OBSERVATION O of context c with first read r1 is in window when no funding attempt of c is in flight at r1 (an INTENT before r1 without an OUTCOME before r1) and no funding INTENT or OUTCOME of c has a seq between r1 and O. O is current for funding when it is c's latest OBSERVATION, has status match, and no funding OUTCOME of c follows it. O is current for acceptance when, in addition, no funding INTENT of c follows it and no funding attempt of c is in flight.

| Operation | Admitted when (else refusal) | Writes |
| --- | --- | --- |
| gate_restore(context, attestation) | quote context with its seal (SEAL_MISSING); context INACTIVE, every earlier context DONE (GATE); registry fields of section 4 (MISSING_ASSUMPTION); attestation well-formed (ATTESTATION_FORM); clock | checks pass: payload, then GATE to RESTORED. A check fails: EVIDENCE (purpose restore), then STOP IDENTITY_MISMATCH, detail per 5.6, evidence_ref = the EVIDENCE seq |
| recheck(context, attestation) | context RESTORED or READY (GATE); well-formed (ATTESTATION_FORM); clock | pass: nothing. Differ: EVIDENCE (purpose recheck), then STOP IDENTITY_MISMATCH |
| begin_read(context, slot, method, input_hash) | R1b-1 rules; then for a quote context the gate state allows the method (GATE) | INTENT kind read |
| observe(context, reads) | context RESTORED or READY (GATE); reads: a list of distinct read seqs of c, each completed, admitted after the generation's RESTORED GATE, in increasing seq order, with the methods and params of 5.4, forming the full list or a prefix ending at its first not-OK or failing read, none used by an earlier OBSERVATION (READS_FORM); in window (STALE_STATE); clock | OBSERVATION with the derived status. mismatch or incomplete: then STOP QUOTE_SIDE_EFFECT, detail the OBSERVATION's detail (mismatch) or observation_incomplete, evidence_ref = the OBSERVATION seq |
| gate_ready(context, reads, observation) | context RESTORED (GATE); reads: the readiness list of 5.5 in that order, each a completed read of c admitted after the RESTORED GATE, with the params of 5.3 (READS_FORM); observation is c's latest OBSERVATION, status match, after the RESTORED GATE (STALE_STATE); clock, then age wall_ns − tip_time × 10^9 ≤ 23 × 3600 × 10^9 (inclusive, isolation_inventory.md "age <=23 hours"; else stop TIP_AGE) | readiness passes: GATE to READY. A readiness check fails: STOP READINESS_FAILURE, detail per 5.5, evidence_ref = the failing read seq |
| check_eligibility(template, d_outcome_seq, observation, reads) | exact template of c (CATALOGUE); context READY (GATE); triple and bound set derived as for begin_funding (BINDING, SEAL_MISSING); key and triple unconsumed (CONSUMED); an X_D whose bound triple is consumed (ALIAS: begin_funding writes the alias) or in flight (IN_FLIGHT); observation current for funding (STALE_STATE); reads: one completed gettxout read of c per submitted outpoint, in canonical outpoint order, each admitted after the observation, params of 5.3 (READS_FORM); room for two maximal frames (else RESERVATION_EXHAUSTED, stop); clock | ELIGIBILITY with the derived status. INELIGIBLE or UNRESOLVED_VALIDATION: then TERMINAL of that state, reason = check, ref = the ELIGIBILITY seq, with the ELIGIBILITY's triple and bound set |
| begin_funding(template, d_outcome_seq) | R1b-1 rules in their order; then context READY (GATE), the alias included; for a non-alias admission: c's latest OBSERVATION current for funding (OBSERVATION_DUE) and, for an exact template, an ELIGIBLE frame for the key whose observation is that OBSERVATION (ELIGIBILITY_DUE); then clock and hold as R1b-1 | INTENT kind funding with input_hash = SHA-256 of canon(funding_params(registry, intent, mode, submitted outpoint records)); or the ALIASED TERMINAL; after an ALIASED TERMINAL whose comparison is structural, STOP O9_ASYMMETRY |
| complete(attempt, state, payload, output_hash, selected_set, reason) | for a read or funding attempt of a quote context: state, output_hash, selected_set and reason all None (OUTCOME_FORM; the outcome is derived, 5.1 and 5.8); other attempts as R1b-1; never refused by the clock or a stop | payload, then OUTCOME with the derived fields; then, when the store is OPEN, at most one STOP chosen by the precedence of section 9 |
| record_terminal(key, state, reason, d_outcome_seq) | for a quote key: INELIGIBLE and UNRESOLVED_VALIDATION refused (TERMINAL_STATE; they come only from check_eligibility); INCOMPLETE needs the context READY (GATE); slots as R1b-1 | TERMINAL |
| record_accept(key, triple, outcome, psbt_hash, observed_digest, generation, observation) (observation is a new keyword argument, default None; required in a profiled store, None in an unprofiled one, else ACCEPT) | R1b-1 rules (ACCEPT); context READY in that generation (GATE); for a D, its X_D key disposed (COMPARISON_DUE); observation current for acceptance and observed_digest equal to its digest (STALE_STATE); clock | ACCEPT with observation |
| gate_done(context, observation) | context READY (GATE); no attempt of c in flight (IN_FLIGHT); observation current for acceptance (STALE_STATE); clock | GATE to DONE |

Queries: outcome_of(attempt) returns a copy of the OUTCOME body (or None), so that a caller learns the derived state without declaring it; unreferenced_reads() returns the current list of section 11.

Capacity: new frames use dispatch.log room without a hold (RESERVATION_EXHAUSTED, stop, when it is missing); the attestation and evidence payloads take reservation(n) of budget like any payload (BUDGET_REFUSAL, stop). check_eligibility checks room for both of its frames before the first. Read and funding holds are unchanged: bound(262144) + B each, so two concurrent funding attempts hold 2 × 274,432 = 548,864 bytes of budget at B = 4096.

## 8. Stops and evidence (DA6 repaired)

| Reason | Written by | Detail (closed tokens) | Evidence (evidence_ref) | Replay re-derives |
| --- | --- | --- | --- | --- |
| IDENTITY_MISMATCH | gate_restore, recheck | an attestation field name of 5.6, or unknown_field | the EVIDENCE seq | the 5.6 detail from the EVIDENCE payload (restore: the checks; recheck: against the RESTORED GATE payload) |
| READINESS_FAILURE | gate_ready | a token of 5.5 | the failing read seq | that read is in RESTORED of this generation, after the RESTORED GATE, has the 5.5 method and params, and its first failing check is the detail |
| QUOTE_SIDE_EFFECT | observe | a projection key, or observation_incomplete | the OBSERVATION seq | the OBSERVATION's status and detail |
| INPUT_CHANGE, UNEXPLAINED_SURPLUS, OUTPUT_MISMATCH | complete (funding) | the 5.8 check | the OUTCOME seq | the 5.8 decision |
| O9_ASYMMETRY | complete or begin_funding (X_D disposition) | the first structural field | the X_D OUTCOME or ALIASED TERMINAL seq | the 5.9 comparison |

An EVIDENCE frame whose payload re-derives no failing field (restore), or equals the RESTORED GATE payload (recheck), is INTEGRITY_FAILURE at that frame.

STALE_STATE and MISSING_ASSUMPTION are refusals only, never stops. SECRET_EXPOSURE is not a reason of this slice (R1b-2a2 adds it by its own amendment). The R1b-1 reasons keep detail = reason and evidence_ref null.

A quote stop is written only after its evidence frame is durable. Expected frames of the failure paths: an evidence payload write that fails writes no EVIDENCE and the STOP of the R1b-1 reason (history V-EV-WRITE-FAIL); an EVIDENCE append that fails leaves the payload an orphan and the STOP JOURNAL_FAILURE or STORE_IDENTITY (V-EV-APPEND-FAIL). If the evidence cannot be written (its payload write, budget, room or append fails), the store stops with that failure's own R1b-1 reason, written by the store as in R1b-1, and the operation returns that refusal; no quote stop is written without its evidence (precedence: the write failure over the quote reason). Admission is never left open meanwhile: the whole operation holds the admission lock, and the store state is STOPPED in memory before the lock is released, whether or not a STOP frame could be written.

Post-STOP allowlist (unchanged from R1b-1): OUTCOME, TERMINAL, WRITE, RECOVERY, CLOSE. No GATE, OBSERVATION, ELIGIBILITY, EVIDENCE or ACCEPT after a STOP. A funding attempt completed after the STOP gets its derived outcome and no stop. Observations a funding attempt was owed and that the STOP made impossible are reported unavailable (section 11).

## 9. Owed obligations and replay (DA10 and DA11 repaired; every store)

Replay keeps, after each frame, an owed frame (at most one) and an owed stop (a set of legal reasons, or none). They are discharged by the matching frame. While something is owed, the only legal next frames are the owed frame, a STOP the rules below allow, or a RECOVERY (a kill between the two).

Owed frames: after a signing-call OUTCOME of state other than OK, or of index 4: the slot's SIGNED or SIGNING_FAILED TERMINAL (R1b-1). After an ELIGIBILITY of status INELIGIBLE or UNRESOLVED_VALIDATION: its TERMINAL. While a frame is owed, a STOP with reason JOURNAL_FAILURE or STORE_IDENTITY is legal whatever stop is owed (the owed append failed); after it the owed frame is abandoned (a signing attempt is recovered INCOMPLETE, an eligibility key stays unconsumed). No other STOP is legal while a frame is owed: a stop owed beside it is written after the owed frame, as the committed complete() does.

In a profiled store, an INELIGIBLE or UNRESOLVED_VALIDATION TERMINAL of a quote key is legal only as the owed frame of its ELIGIBILITY: same key, triple and bound set, state = the ELIGIBILITY status, reason = its check, ref = its seq. Any other such TERMINAL is INTEGRITY_FAILURE.

RECOVERY frames follow R1b-1: a RECOVERY is not an input; its result_sha256 and counts are those of the result at its position; it leaves owed frames and owed stops unchanged; no frame may follow it; a repeat recovery returns the same result and appends nothing.

Owed stop after an OUTCOME written while the store was OPEN, in this precedence, the first applicable being owed:
1. payload write failed (name null, size not null and at most 262144): {FS_ERROR, STORE_IDENTITY, OVERWRITE_ATTEMPT};
2. otherwise the first of: the decision stop (5.8; profiled funding), O9_ASYMMETRY (5.9; profiled X_D), the clock reason of the OUTCOME reading; when one of these applies and the payload is stored, ALLOCATION_MODEL is also legal;
3. otherwise nothing is owed (a STOP ALLOCATION_MODEL that follows is legal under "nothing owed").
Owed stop after other frames: EVIDENCE gives {IDENTITY_MISMATCH}; an OBSERVATION of status mismatch or incomplete gives {QUOTE_SIDE_EFFECT}; an ALIASED TERMINAL with a structural comparison gives {O9_ASYMMETRY}. The owed stop's detail and evidence_ref must be the re-derived ones.

With nothing owed, a STOP is legal with any R1b-1 reason (detail = reason, evidence_ref null), or with READINESS_FAILURE when its evidence re-derives (section 8). Any other quote reason is legal only as an owed stop.

R1b-1 consequence: the payload-failure reasons are owed only after an OUTCOME whose payload write failed, clock reasons after an OUTCOME whose own reading fails the check (with or without payload), ALLOCATION_MODEL only beside them or with nothing owed (M4). A signing-call OUTCOME followed by a failed TERMINAL append and STOP JOURNAL_FAILURE is legal: the attempt is recovered INCOMPLETE and the store RECOVERED (M5). Damaged frame bytes stay INTEGRITY_FAILURE with their offset.

## 10. Every-store amendments and R1b-1 compatibility

| Id | Change | Effect on committed R1b-1 tests and expected values |
| --- | --- | --- |
| DA9 (M3) | A bool, float or negative value where a seq or index is expected is refused with the operation's own code: COMPLETED (complete), ACCEPT (record_accept), BINDING (d_outcome_seq), CONSUMED (begin_signing_call), never INTEGRITY_FAILURE; nothing written | none: no committed test asserts the code of such a call (tests_durable searched); test_replay_repairs.test_numeric_replay_fields concerns replay of journaled values and is unchanged |
| DA10 (M4) | Section 9 owed stop after an OUTCOME | none: every history in cuts.json and e2e.json was written by the committed code and stays legal; test_pending_stop_fresh_terminal stays valid (a fresh TERMINAL while a stop is owed is still INTEGRITY_FAILURE); shown by running the amended replay over both files (section 13, V-COMPAT) |
| DA11 (M5) | Section 9 failed owed-frame append | none: the M5 history is not in the committed fixtures; a new regression test reproduces it (compat.json M5 histories) and expects RECOVERED with the slot INCOMPLETE |
| DA13 | Code digest inventory: every .py file under runtime/paper01_runtime and runtime/paper01_durable (paths relative to runtime/, __pycache__ excluded), sorted by path; a test lists the files on disk, requires equality with the pinned inventory list in tests_profile and recomputes code_digest | none |

DA12 of the previous draft is removed (deferred). DA1 to DA8 and DA14 of the previous draft are replaced by sections 3 to 9; RECORD, COMPARISON and GATE-INVALIDATED frames are not introduced. Any other R1b-1 test or expected value that would have to change is a defect of this contract to report, not a licence to edit.

## 11. Recovery result (profiled stores only)

The R1b-1 result keeps its fields and computation. A profiled store's result adds exactly:
- "profile": "paper01_o9_quote_profile_v1";
- "gates": [context, generation, state] for each restored context, sorted by generation; state from its last GATE, or INVALIDATED for the active RESTORED or READY context of a store with a STOP;
- "observations": [seq, context, status, detail, observed_digest] sorted by seq;
- "eligibility": [seq, key, status, check] sorted by seq;
- "fundings": [attempt seq, key, state, decision stop or null, post_observation] sorted by attempt, where state is the OUTCOME state or DERIVED_UNRESOLVED, and post_observation is [seq, status] of the first OBSERVATION of that context whose first read follows the OUTCOME, or null (unavailable: no such observation exists);
- "comparisons": [d OUTCOME seq, exact ref seq, status, differing] sorted by the X_D disposition seq;
- "stop": null, or [reason, detail, evidence_ref];
- "owed_stop": null, or the sorted list of legal reasons of a stop owed at the end of the journal and not written (a kill between an evidence frame or OUTCOME and its STOP);
- "after_stop_dispatch": the sorted seqs of read and funding attempts admitted before the STOP without an OUTCOME before it (possible sends after the stop); [] without a STOP;
- "unreferenced_reads": the sorted seqs of read attempts with an OUTCOME that no OBSERVATION, GATE or ELIGIBILITY lists in its reads and no STOP names as its evidence_ref.

There is no acceptance verdict in the result. Everything else of R1b-1 stays, including RECOVERED being final: no history expects live continuation after recovery.

## 12. Kill cuts (additions)

| Cut (SIGKILL) | Recovered |
| --- | --- |
| attestation or evidence payload written, no frame | payload orphan; context INACTIVE (restore) or unchanged (recheck) |
| after EVIDENCE, before its STOP | owed_stop [IDENTITY_MISMATCH]; store RECOVERED, no STOP |
| after an OBSERVATION mismatch or incomplete, before its STOP | owed_stop [QUOTE_SIDE_EFFECT] |
| after a funding OUTCOME with a decision stop, before the STOP | the OUTCOME's derived state; owed_stop [ALLOCATION_MODEL, the decision stop] |
| after a non-eligible ELIGIBILITY, before its TERMINAL | key unconsumed; eligibility row kept |
| after the ALIASED TERMINAL with a structural comparison, before its STOP (fault injection) | owed_stop [O9_ASYMMETRY] |
| after any GATE | its state; gates row |
| inside any new frame | INTEGRITY_FAILURE at that offset |
| funding INTENT admitted, STOP written by another operation, no OUTCOME | the attempt DERIVED_UNRESOLVED and listed in after_stop_dispatch |
| after an OUTCOME without a stored payload whose reading fails the clock, before the STOP | owed_stop [the clock reason] (no ALLOCATION_MODEL) |
| after an OUTCOME whose payload write failed and whose reading fails the clock, before the STOP | owed_stop [FS_ERROR, OVERWRITE_ATTEMPT, STORE_IDENTITY] |
| the TERMINAL owed by a non-eligible ELIGIBILITY fails to append: STOP JOURNAL_FAILURE or STORE_IDENTITY | key unconsumed, eligibility row kept, store RECOVERED |
| after a RECOVERY | repeat recovery: the same result, owed_stop kept, nothing appended |

## 13. Acceptance evidence and fixtures (reviewed with this contract)

Fixtures, written by the orchestrator before any code and bound by hash in the developer prompt, installed under runtime/tests_profile/fixtures/ with their FORMAT.md, which pins what this contract leaves open. Every mock response is a labelled premise about Core. The R1b-2a fixtures F2 to F4 (runs/316-R1b2a-fixtures) are the source of read results, funding responses and decision rows, with the v2-field row (F4 index 7) corrected to insert its field into the PSBT's global map.

The fixture files are histories.json (P2 and 29 variants, each with its recorded live steps; P5 is among the variants), negatives.json (N01 to N51), cuts.json (K01 to K26), frames.json (P1), capacity.json (P6), records.json (P7), live.json (P8, L01 to L32, and the fault-injection rows FI1 to FI3) and compat.json (V-COMPAT); FORMAT.md pins their layout, the clock rule (one reading per operation of section 7 at its start, refused calls included; none for record_terminal), the projections and the predicted projection.

- P1 frame vectors: one body and its exact frame bytes for each new type and changed field set, chained.
- P2 profiled run: a complete store of all eight contexts (gates, readiness and observation reads, eligibility, fundings, the S4 concurrent pair, aliases, accepts, DONE, close), as journal frames with their offsets and every payload file, and its expected recovery result (R1b-1 fields and section 11).
- P3 negative histories: each a prefix of P2 or of a variant with one frame changed or inserted, the offending frame's seq and offset, the expected INTEGRITY_FAILURE, and a passing control (the history without the defect). One per replay rule of sections 5 to 9, including a caller-declared status, a wrong read list or params, a stale observation, a readiness or attestation detail that does not re-derive, a quote stop without evidence, a frame after a STOP outside the allowlist, a profiled field set in an unprofiled store, a stand-alone pre-attempt TERMINAL, a funding INTENT, an INCOMPLETE or ALIASED TERMINAL and a recheck EVIDENCE outside their gate states, a GATE to READY on an observation that is not the latest, gettxout reads admitted before the eligibility observation, a wrong STOP after an OUTCOME whose clock fails, a wrong STOP while an eligibility TERMINAL is owed, a frame after a RECOVERY and a RECOVERY with a wrong result.
- P4 kill-cut matrix: every row of section 12 and of section 9, as concrete truncated or damaged stores with expected results.
- P5 clock: the 23-hour gate at limit − 1 ns, limit, limit + 1 ns, and the 24-hour check at the same three points, each a complete clock history from the anchor within the one-hour cap (tip_time chosen accordingly).
- P6 capacity: the arithmetic of section 7 at B = 4096, with the two-hold case and each named obligation.
- P7 records and comparisons: expected record bytes for each disposition (PROPOSAL, INVALID, UNRESOLVED, INELIGIBLE, UNRESOLVED_VALIDATION, ALIASED, INCOMPLETE) and each comparison status.
- P8 live operation rows: each refusal code of section 7 with its single defect and a passing control (a P2 step, or an explicit control call when P2 has none), and the stop paths of section 8 with the expected frames. The fault-injection rows FI1 to FI3 pin the injected value, the procedure and the frames the injected call writes.
- V-COMPAT: the amended replay run over R1b-1 cuts.json and e2e.json gives unchanged results.

Each fixture's expected values are computed by the orchestrator's builder and checked by an independent verifier that shares no code with the builder and does not import the R1a or R1b-1 packages (3535 checks, 0 discrepancies; its stated limits are in FORMAT.md). The package's tests drive a fresh store with each history's recorded steps and require the history's bytes, replay every stored history, negative and cut through recover() and require the expected report, and run every live row. Every refusal test shows success with the single defect removed. A fixed seeded-defect script applies one defect per rule and records which tests catch it.

## 14. Rulings (for the operator's adoption)

1. An incomplete observation stops the run (QUOTE_SIDE_EFFECT observation_incomplete): no observation is ever replaced by sealed values.
2. An attestation that is not well-formed is a refusal (nothing restored, nothing written); a well-formed attestation that fails a check is a stop.
3. When a quote stop's evidence cannot be written, the write failure's own stop is written instead (section 8).
4. Observations are taken after every funding attempt (before the next funding admission, ACCEPT and DONE), not around each dispatch, so the S4 concurrent pair shares one observation before and one after.
5. The 23-hour gate is inclusive (age ≤ 23 hours), following the source.

## 15. Obligations passed to R1b-2a2

Closed in the R1b-2a2 contract before its developer prompt:
- the quote-layer findings of the previous review deferred to R1b-2a2: exception and value disclosure at the controller boundary, and the quote portions of observation timing for concurrent funding, record and alias publication, request-byte and transport fixtures, capacity holds for quote operations, coverage of quote stops, and the asymmetry diagnostics; and the remaining MINOR items of the quote layer;
- the S4 overlap barrier: the first funding response is held until both funding INTENTs are durable, so the two attempts are concurrent by construction;
- transport telemetry of every send, including sends after a STOP; missing telemetry after a kill is reported as unknown;
- premise P-FROZEN stated wherever the side-effect claim is reported, with its reopening condition;
- mechanical ACCEPT reported apart from scientific acceptance: no_parity_evidence, metadata_only (review_required), an unavailable observation, missing signing checks and a prediction mismatch each block a successful prototype verdict;
- alias and refusal publication only after the durable frame (alias consumption before publication);
- SECRET_EXPOSURE with its evidence rule;
- a non-empty unreferenced_reads (section 11) blocks a successful prototype verdict, and the coverage report lists those reads;
- a D whose X_D key ends in a pre-attempt TERMINAL (INELIGIBLE, UNRESOLVED_VALIDATION or INCOMPLETE) has no comparison row; it counts as no_parity_evidence;
- copy-returning queries for OBSERVATION and ELIGIBILITY bodies, gate states and comparison rows; R1b-2a2 opens only profiled stores;
- the projection cannot see an address-registration advance (keypool or descriptor index): reported as not observed;
- after_stop_dispatch lists read and funding attempts only; signing calls are R1b-2b's.

## 16. Delivered evidence

The amended package and tests, changed-file hashes (R1a unchanged; R1b-1 changes limited to section 2), the scope-budget table (files and bytes; tests listed with sizes), counts per seed, the R1a and R1b-1 suites with the amended package, the fixture checks, the seeded-defect table, the unchanged manifest check, the statement of section 1. No evidence-store write and no registered frozen command.

## 17. Recorded limits (accepted without change)

The remaining findings of the second contract review are accepted as they stand. Each is a stated limit of this slice:

1. Replay accepts a STOP READINESS_FAILURE whose evidence read fails its check, even when the full readiness list and a matching observation were never written (section 8 row). Replay is weaker than the live gate_ready for this stop.
2. Live precedence between admission conditions is pinned only where a fixture exercises it: ALLOCATION_MODEL against a decision, O9 or clock stop in complete(); readiness checks against the clock and the 23-hour check in gate_ready (the fixtures evaluate readiness first); PROFILE against the clock reading. Any order that reproduces every fixture is conformant.
3. The payload names gate-<seq>.json and ev-<seq>.json join the grammar of every store: in an unprofiled store such a stray file is an orphan, not INTEGRITY_FAILURE. If a committed test depends on this, it is reported as section 10 requires.
4. V-COMPAT covers the R1b-1 cuts.json and e2e.json only. The other committed expected files and test modules are checked by running the unchanged R1a and R1b-1 suites (section 2).
5. Text precision: P-NOWRITER and the mechanism question are named, not defined; they only frame the reopening condition of P-FROZEN. The precedence that claim 5 cites is stated in section 8. The form code of a malformed new argument (context, observation, reads) is not mapped: any code of the operation's row is conformant, provided the call is refused, writes nothing and is never INTEGRITY_FAILURE. record() is used only for disposed quote keys. When a key has several ELIGIBLE frames, the record's eligibility field is the one whose observation admitted the funding INTENT (the fixtures have one). In 5.10, "never" for reason means the field is always present; its value is the disposing frame's reason and may be null (PROPOSAL records).
6. The capacity row "gate_restore payload with two funding holds outstanding" is arithmetic only: it cannot be reached, since DONE needs no attempt in flight.
