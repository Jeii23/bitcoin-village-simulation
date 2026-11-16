# Contract draft: slice R1b-1, durable core of the O9 runtime (Paper 1, Stage -1a)

Status: final draft, amended after its closure review by the amendment A1 to A9 of runs/295-R1b1-AMENDMENT.md, and while writing the expected values by the amendment B1 to B4 of runs/296-R1b1-AMENDMENT.md (both folded in below). It is checked next against expected values written before any code, and by the independent review of the implementation. Nothing here is implemented. It grants no authority for configuration, provisioning, Core execution, network use or model calls.

Sources: the plan extracts; spec/isolation_inventory.md, spec/rpc_allowlist.md, spec/o9_prototype_cases.md, spec/source_evidence.md; the R1a contract and package, used unchanged. Precedence: operator decisions and plan extracts, then the specifications, then the R1a contract, then this draft. A difference from a higher source is a defect of this draft, except for the rulings of section 11, which need the operator's adoption when the contract is approved.

## 1. Purpose, claims and limits

R1b-1 builds, in Python 3.12 standard library, the durable core every later dispatch goes through: evidence store with budget and reservation (C1), journal (C2), seals (C3), attempt ledger (C4), clock guard (C5), stop, close and recovery (C6). It sends nothing: a caller begins an attempt (durable intent, charge and held capacity), dispatches itself, then completes it.

Claims: with a fake dispatcher in tests, the rules below hold, including when a test process is killed with SIGKILL at the cuts of section 9, and the write and fsync order of section 4 is followed (checked by a recording layer around os). Not claimed: isolation, anything about Core, durability under power loss or a disk that acknowledges unwritten data.

Stated limits of this slice:
- Recording guarantees hold only while the file system accepts writes and fsync succeeds; after an I/O error or failed fsync the run stops and only what was already fsynced is claimed.
- Only the allocation model of section 4 is supported; other file systems, copy-on-write and compressing ones included, are unsupported. The storage cap is guaranteed only within a justified allocation envelope for the target configuration; R1b-1 detects a violation of the declared model and stops, but its tests are not evidence that the operational cap holds. Evidence for the target (measured allocation of the payload sizes on the actual E file system) is required at the provisioning gate. The inventory's E path is on btrfs on the current host, which this model does not support, so a supported target must be chosen before the prototype.
- A damaged journal is refused, never repaired or reconstructed (section 5).
- Hashes in signing calls, the output hash of a funding PROPOSAL, and the set selected by D that an X_D is bound to, are declared by the caller; their form is checked and their equality is carried through ACCEPT and the signing chain. Checking them against the parameters actually sent and the content actually returned belongs to R1b-2, and must pass before operational acceptance or signing.
- Continuation across E is unsupported: a new E is a new run with nothing carried over. A later continuation (R2) must carry the charged counters, the consumed identities, triples and slots, and the aggregate clock.
- Lifecycle calls (loadwallet, unloadwallet, stop), preparation mutations, gate records and caller stop reasons belong to R1b-2 and R2; R1b-1 refuses every method, type, field and reason it does not list.

## 2. Location, imports, encodings

New package research-instruments/paper01_stage_minus1/runtime/paper01_durable/ (store.py, journal.py, seals.py, ledger.py, clock.py, recovery.py), tests in runtime/tests_durable/. paper01_runtime and runtime/tests/ do not change; the unchanged R1a suite is run with the new package present, for the three seeds. No path in file_hashes of FREEZE_CANDIDATE_MANIFEST.json changes.

Package imports: base64, dataclasses, errno, fcntl, hashlib, json, os, stat, threading, typing, paper01_runtime. os attributes: open, close, read, write, fsync, fstat, fchmod, mkdir, listdir, stat (with dir_fd and follow_symlinks=False), posix_fallocate, lseek, getuid, O_*, SEEK_*. No unlink, rename, replace, remove, rmdir, truncate, chmod by path, built-in open, eval, exec, __import__, importlib, clock or environment read. fcntl only for flock. Tests may also use ast, copy, pathlib, signal, subprocess, sys, tempfile, unittest. Commands: env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONHASHSEED=<seed> PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P, seeds 0, 1 and one recorded random seed, test subprocesses alike.

Canonical encoding enc(tag, obj): the rule of R1a C4 (tag, one zero byte, json.dumps with sort_keys=True, separators (",", ":"), ensure_ascii=True, allow_nan=False), implemented here because R1a canonical() accepts only its own tags; a test shows identical bytes for an R1a tag. Tags: paper01_o9_journal_v1 (frame bodies), paper01_o9_open_v1 (open.json), paper01_o9_seal_v1 (seal payloads), paper01_o9_code_v1 (code_digest preimage: the list of [path, SHA-256] of every R1a and R1b-1 module, sorted by path), paper01_o9_recovery_v1 (recovery result), paper01_o9_manifest_v1 (manifest.json). Integers only: sats, nanoseconds (wall_ns, mono_ns), tip_time in seconds. A Template is {"state","setting","intent","mode","submitted_set"} with submitted_set null, a sorted list of logical names, or "X_D". Caller payloads (responses) are stored as given bytes.

## 3. Inputs

OPEN inputs, known before OPEN, stored as private/open.json = enc(open tag, record): anchor (wall_ns, mono_ns of the first authorized provisioning mutation or process launch, produced outside R1b-1); tolerance_ns; reserve_ns for read, funding, signing_call, write and shutdown (shutdown at least 10000000000); expected identity values kept for R1b-2 (version 300300, genesis hash, executable digest, endpoint 127.0.0.1:19443, chain regtest); code_digest; fs_model, one of ext4, xfs, tmpfs (declared by the caller; attested by R2). Missing or ill-typed: OPEN refused, nothing written. The namespace is the R1a literal NAMESPACE, never an input.

Values that exist later are sealed (C3), never required before they exist.

## 4. C1. Evidence store (store.py)

OPEN opens E with O_DIRECTORY|O_NOFOLLOW, takes flock(LOCK_EX|LOCK_NB) on that directory descriptor (the lock target exists before any child; recovery takes the same lock), requires owner getuid(), mode 0700 and no entry, and records device, inode and B = max(4096, st_blksize). It then creates, in this order, each followed by fsync of the file and of its directory: journal/ (0700); journal/dispatch.log (0600, posix_fallocate 15728640 bytes, attested by st_blocks × 512 ≥ size); journal/failure.reserve (0600, 1048576 bytes, same); private/ (0700); sanitized/ (0700); private/open.json; then the OPEN frame. manifest.json (0600) is written only by close(). Nothing else ever exists in E.

Every open is relative to a held directory descriptor with O_NOFOLLOW; new files use O_CREAT|O_EXCL (an existing name is OVERWRITE_ATTEMPT). Before each write, device, inode, owner and mode of E and the parent, and link count 1 of the file, are re-checked (else STORE_IDENTITY). Payload names, a closed grammar: private/open.json, private/seal-<seq>.json, private/out-<seq>.json, sanitized/s-<seq>.json, manifest.json, where <seq> is the decimal seq, without leading zeros, of the frame referencing the payload. A payload and its frame are written inside one admission lock (P10), in this order: payload bytes, fsync file, fsync directory, frame, fsync journal file.

Allocation model (supported only on fs_model): a file of n bytes written once with O_EXCL occupies at most bound(n) = ceil(n / B) × B + 2B, and a new directory entry grows its directory by at most B. Budget 268435456 bytes, of which 16777216 are the reservation (below) and 1048576 a margin never admitted to anything. Committed charge of an entry: max(st_size, st_blocks × 512), files and directories. A payload above 262144 bytes is refused before any write (the attempt's completion records state, size and SHA-256 without the payload). Admission of a payload of n bytes reserves bound(n) + B; after the write the actual charge of the file and the directory growth replace the reservation; an actual charge above bound(n) + B is ALLOCATION_MODEL (stop): the file is kept and charged, and the margin absorbs it only if the excess is within 1048576 bytes, which is not guaranteed outside the model. A failed or partial write keeps its reservation as charge. When committed + held + this reservation would exceed 268435456 − 1048576, the write is refused before any open (BUDGET_REFUSAL, stop). File-system errors (ENOSPC, EDQUOT, EIO, any other OSError) are FS_ERROR (stop).

Reservation: dispatch.log and failure.reserve, charged in full at OPEN; frames inside them are not charged again; payloads never use them.

Held capacity (P6): begin_read and begin_funding hold bound(262144) + B of budget and two maximal frames of dispatch.log room (65576 bytes each, section 5); begin_signing needs room for ten maximal frames (its own INTENT, then four call INTENTs, four OUTCOMEs and one TERMINAL held) and holds four times that budget. Other operations cannot use held capacity. A completed write converts its part of the hold into committed charge; the rest is released when the obligation ends (OUTCOME for read and funding, TERMINAL for signing). Admission fails when the free capacity, held capacity excluded, cannot cover the new hold: BUDGET_REFUSAL (stop) for budget, RESERVATION_EXHAUSTED (stop) for journal room.

## 5. C2. Journal (journal.py)

Frame: magic b"P9J1"; body length, 4 bytes big-endian, 1 to 65536; body; 32-byte SHA-256 of (previous frame hash of the same file, or 32 zero bytes) concatenated with the body; at most 65576 bytes. Frames are written only into zero bytes. Body = enc(journal tag, object) with the common envelope "seq" (one counter across both files, strictly increasing from 0) and "type", plus the closed fields of its type.

Reading a file: frames are read in order from offset 0 while valid; the end is reached at four zero bytes where a magic is expected, and everything from there to the end of the file must be zero. Any invalid frame or non-zero byte after the last valid frame is INTEGRITY_FAILURE: all bytes are kept, the valid prefix is returned only as diagnostic evidence, nothing is reconstructed, truncated or appended afterwards (P1). Under the claims of section 1 a kill during a frame write leaves either the complete frame or a damaged one; the damaged case is therefore reported as INTEGRITY_FAILURE with its offset, not repaired.

dispatch.log holds OPEN, SEAL, INTENT, OUTCOME, TERMINAL, ACCEPT, WRITE; failure.reserve holds STOP, RECOVERY, CLOSE (at most one STOP and one CLOSE; a RECOVERY is refused when fewer than two maximal frames of room would remain).

| Type | Fields besides seq and type |
| --- | --- |
| OPEN | open_sha256, e_device, e_inode, block_size, attestation (allocated bytes of each journal file) |
| SEAL | kind, key, name, size, sha256 |
| INTENT | kind (read, funding, signing, signing_call), context, slot or null, consumption key or null, template or null, bound_set or null, triple or null, d_outcome_seq or null, parent or null, index or null, method, input_hash or null, counter or null, wall_ns, mono_ns, remaining_ns |
| OUTCOME | attempt (an INTENT seq), state, name or null, size or null, sha256 or null, output_hash or null, selected_set (sorted logical names, for a PROPOSAL of an automatic template; else null), reason or null, wall_ns, mono_ns |
| TERMINAL | consumption key or slot, triple or null, bound_set or null, state, reason, ref (an OUTCOME or TERMINAL seq, or null) |
| ACCEPT | consumption key, triple, outcome (a PROPOSAL OUTCOME seq), normalized_psbt_sha256, observed_digest, generation |
| WRITE | name, size, sha256, purpose (sanitized, manifest) |
| STOP | reason, detail, evidence_sha256 or null, last_dispatch_seq, last_dispatch_hash |
| RECOVERY | result_sha256, counts (attempts_unresolved, signing_incomplete, orphans) |
| CLOSE | manifest_sha256, funding, signing, last seq of each file |

Reasons are a closed vocabulary, checked against the state (any other is refused): TERMINAL INELIGIBLE takes an R1a eligibility CHECKS name, outpoint_txid or outpoint_vout; UNRESOLVED_VALIDATION a field name R1a validate returns (tip, addresses, outpoints, wallet_flags, height, descriptors, private_keys_enabled, external_signer, avoid_reuse, script_hex, owner, txid, vout, value_sats, confirmations, coinbase, origin_height, locked, reserved, safe, solvable, gettxout_present, ismine), duplicate_observation, observation or observation_read_failed; INCOMPLETE d_without_proposal (X_D), proposal_missing, proposal_failed or recheck_failed (slot); ALIASED aliased; SIGNED signed; SIGNING_FAILED call_error or call_unresolved. OUTCOME reasons: null for PROPOSAL and OK, proposal_invalid for INVALID, rpc_error for FAILURE and ERROR, transport_unknown for UNRESOLVED.

Bodies hold names, hashes, identifiers, codes and integers only: no PSBT or transaction bytes, responses, Core error text, credential references or payload content. An append or fsync failure is JOURNAL_FAILURE (stop).

## 6. C3. Seals (seals.py)

| Kind | Key | Payload enc(seal tag, …), checked at sealing | Required before |
| --- | --- | --- | --- |
| preparation_psbt | preparation | {"normalized_psbt_sha256": 64 lowercase hex} | the preparation signing attempt |
| context_registry | S1-c10 … S4-c1 | {"registry": R1a registry record, registry_schema passes, context equals the key; "tip_time": positive integer} | every read and funding attempt in that context |
| validation_registry | each non-preparation slot name of R1a slot_for | {"registry": R1a record with context validation, registry_schema passes; "tip_time"} | every read in the clone and that slot's signing attempt |

tip_time stays beside the unchanged R1a record. A seal is written once (a second of the same kind and key is refused) and becomes usable only after its frame is durable.

## 7. C4. Ledger (ledger.py)

Counters exist from OPEN and are never reset (ruling 1): funding cap 32, signing cap 4. Admission identities are exactly the 28 entries of R1a templates(); check_identity is not an admission gate. Consumption keys: a Template's catalogue identity, where an X_D entry is always (state, setting, intent, "exact", "X_D") whatever set is bound to it (P2); a slot name. Triples are derived by the ledger from the sealed registry: lookup("selection", selection_key(registry, template)) for automatic, lookup("construction", construction_key(registry, template)) for exact, with the bound template for X_D.

Method classes (P3): read = getnetworkinfo, getblockchaininfo, getblockhash, getblock, getindexinfo, getmempoolinfo, listwallets, getwalletinfo, getaddressinfo, listunspent, listlockunspent, gettxout, getrawtransaction, decodepsbt; funding = walletcreatefundedpsbt; signing_call = walletprocesspsbt, finalizepsbt, decoderawtransaction, testmempoolaccept. Any other method is refused by every begin.

| Operation | Admitted when (else the refusal code; nothing written, nothing charged) | Writes |
| --- | --- | --- |
| begin_read(context, slot, method, input_hash) | method in read (METHOD_CLASS); a quote context has its context_registry seal, the validation context a slot and its validation_registry seal, preparation needs none (SEAL_MISSING); clock (C5); hold available | INTENT kind read |
| begin_funding(template, d_outcome_seq) | template equal to an entry of R1a templates() (CATALOGUE); for the X_D entry: d_outcome_seq is the PROPOSAL OUTCOME of the automatic entry of the same context and intent, and bind_exact_d(X_D entry, DOutcome(that entry's selection key, automatic, validated, the OUTCOME's selected_set), registry) gives BOUND or BOUND_SAME_AS_X_ALL (BINDING); the bound set is recorded in the INTENT; context seal (SEAL_MISSING); no INTENT or TERMINAL for its consumption key and none for its triple (CONSUMED), except the X_D alias below; funding below 32 (CAP_REACHED); clock; hold | INTENT kind funding, counter + 1 |
| X_D alias | the bound triple was consumed by another entry (set equal to X_all or X_short): by its funding OUTCOME, whatever its state, or by a pre-attempt TERMINAL; while that entry's attempt is in flight the begin is refused (IN_FLIGHT) and may be repeated after its completion | TERMINAL ALIASED for the X_D key with the bound set, ref that OUTCOME or TERMINAL, no dispatch, no charge |
| record_terminal(key, state, reason, d_outcome_seq) | key a catalogue entry (CATALOGUE) or a slot; no INTENT and no TERMINAL for that key (CONSUMED); state INELIGIBLE (R1a eligibility REFUSED), UNRESOLVED_VALIDATION (eligibility UNRESOLVED_VALIDATION or a failed observation read; never INELIGIBLE) or INCOMPLETE (X_D whose D ended without PROPOSAL, triple null; slot whose proposal is missing or failed or whose pre-attempt recheck failed); a slot takes only INCOMPLETE; reason from the vocabulary of section 5. INELIGIBLE and UNRESOLVED_VALIDATION apply begin_funding's seal, binding and consumption rules, the X_D alias row included: the ledger derives the triple from the sealed registry, and for X_D the bound set from d_outcome_seq (BINDING); the caller supplies no triple | TERMINAL with the derived triple and bound set, no charge |
| complete(attempt, state, payload, output_hash, selected_set, reason) | attempt is an INTENT without OUTCOME (COMPLETED); funding: state PROPOSAL, INVALID, FAILURE or UNRESOLVED, a PROPOSAL with a payload and a caller-declared output_hash (64 lowercase hex; section 1), and for an automatic entry its selected_set (caller-declared); read and signing_call: OK, ERROR or UNRESOLVED. Never refused by the clock or by a stop | payload, OUTCOME; for signing_call 4 OK, or any call ERROR or UNRESOLVED: the attempt's TERMINAL (SIGNED or SIGNING_FAILED) |
| record_accept(key, triple, outcome, psbt_hash, observed_digest, generation) | outcome is the PROPOSAL OUTCOME of that triple and psbt_hash its output_hash; no ACCEPT for the triple yet (ACCEPT) | ACCEPT |
| begin_signing(slot, start) | slot is one of R1a's four, with no INTENT or TERMINAL (CONSUMED); preparation: preparation_psbt seal and start equal to it; other slots: validation_registry seal, an ACCEPT for the proposal R1a slot_for names, start equal to its psbt_hash (SEAL_MISSING, CHAIN); signing below 4 (CAP_REACHED); clock; hold of section 4 | INTENT kind signing, counter + 1 |
| begin_signing_call(attempt, index, method, input_hash) | attempt is an open signing attempt; (attempt, index) has no INTENT yet and index is the next unissued one, with no earlier call outstanding (CONSUMED); index 1 to 4 in the order walletprocesspsbt, finalizepsbt, decoderawtransaction, testmempoolaccept; previous call OK; input_hash = start for 1, call 1's output_hash (signed PSBT) for 2, call 2's output_hash (raw transaction) for 3 and 4 (CHAIN) | INTENT kind signing_call, no charge |

Hash meanings: SHA-256 of the decoded bytes, base64 for a PSBT, hex for a raw transaction; calls 3 and 4 have no output hash. Every refusal returns its code; a refusal is not a stop. Capacity left under a cap gives no authority outside the R1a catalogue and slots.

## 8. C5. Clock (clock.py)

An injected clock returns (wall_ns, mono_ns). Each begin, seal, accept, close and sanitized write checks, inside the admission lock: no reading below the previous one (CLOCK_FAILURE); |(wall_ns − anchor wall) − (mono_ns − anchor mono)| ≤ tolerance_ns (CLOCK_FAILURE; the tolerance must allow normal slew, about 2 seconds per hour at 500 ppm, and is chosen before the prototype); when the attempt's context or slot has a sealed tip_time, wall_ns − tip_time × 1000000000 < 86400000000000 (TIP_AGE; the 23-hour gate check is R1b-2's; preparation has no tip); anchor mono + 3600000000000 − mono_ns ≥ the operation's reserve + the shutdown reserve (DEADLINE_EXHAUSTED). Each is a stop. Reserves: begin_read read; begin_funding funding; begin_signing 4 × signing_call (an allowance, not a guarantee that the attempt completes); begin_signing_call signing_call; seal, record_accept and sanitized writes write. close() checks only the first two; the deadline and tip age never prevent closure. complete() is never refused by the clock: it applies all four checks (deadline with write + shutdown), records the reading in the OUTCOME and, if a check fails, stops after the OUTCOME is durable.

## 9. C6. Stop, close, recovery (recovery.py)

Admission atomicity (P10): one lock covers the clock reading and checks, the admission rules, consumption, holds, seq allocation, payload and frame writes with fsync, and the update of in-memory state, which changes only after the frame is durable. Dispatch happens outside the lock, after begin returned.

Store states and permitted operations:

| State | Permitted | Entered by |
| --- | --- | --- |
| OPEN | everything of section 7, close() | the OPEN frame |
| STOPPED | complete() of attempts in flight (while journal room and holds allow), sanitized writes within budget, close() once none is in flight | STOP frame, or a stop that cannot be written (failure.reserve full or damaged: the state is kept in memory and reported) |
| CLOSED | nothing; recovery reports read-only | CLOSE frame |
| RECOVERED | nothing; recovery again reports read-only | a RECOVERY frame |

Stop reasons: OVERWRITE_ATTEMPT, STORE_IDENTITY, ALLOCATION_MODEL, BUDGET_REFUSAL, FS_ERROR, JOURNAL_FAILURE, RESERVATION_EXHAUSTED, INTEGRITY_FAILURE, CLOCK_FAILURE, TIP_AGE, DEADLINE_EXHAUSTED. No other reason is accepted.

close(): needs no attempt in flight; writes manifest.json = enc(manifest tag, {"counters", "last_seq" (the last seq before the manifest's WRITE frame, per file), "payloads" (sorted [name, size, sha256] of every payload referenced by a frame with a lower seq, manifest.json itself excluded)}), fsync, WRITE frame, then CLOSE. A manifest without its WRITE stays an orphan (O_EXCL forbids a second one) and the store stays in its state.

recover(E): takes the directory lock. OPEN_INCOMPLETE only when E holds a legitimate creation prefix: a prefix of journal/, dispatch.log, failure.reserve, private/, sanitized/, private/open.json in that order, where each journal file is all zero bytes (possibly shorter than its preallocated size), private/ holds at most open.json (possibly partial), sanitized/ is empty and manifest.json is absent; then, under the claims of section 1, no begin can have returned, E is kept and nothing is written. Any other content without a valid OPEN frame is INTEGRITY_FAILURE with a read-only report. Otherwise it reads both files (section 5; damage gives INTEGRITY_FAILURE and a read-only report), checks each referenced payload's size and SHA-256, and rejects unknown types or fields and illegal transitions (an INTENT before its required seal or for a consumed key, a second OUTCOME or TERMINAL, a second INTENT for a signing (attempt, index), an X_D INTENT, alias or pre-attempt TERMINAL whose bound set differs from bind_exact_d recomputed from the D OUTCOME's selected_set, a triple that differs from the one derived from the sealed registry, a reason outside the vocabulary of section 5 or not belonging to its state, a call out of chain order, any dispatch.log frame after STOP other than OUTCOME, TERMINAL or WRITE, anything after CLOSE): INTEGRITY_FAILURE. It then computes the result, an object with exactly: "counters" {"funding", "signing"}; "keys", a list of [key, state, ref seq or null] sorted by the enc bytes of key; "slots", [slot, state, attempt seq or null] sorted by slot; "attempts", [seq, kind, state] sorted by seq; "seals", [kind, key, sha256] sorted by kind then key; "orphans", names sorted; "damage", null or {"file", "offset"}. States: read, funding and signing_call attempts take their OUTCOME state, or DERIVED_UNRESOLVED without one; a signing attempt takes its TERMINAL state (SIGNED, SIGNING_FAILED), or INCOMPLETE without one; keys and slots take the state of their attempt or TERMINAL. Orphans are files without a referencing frame (kept and charged, never promoted). result_sha256 = SHA-256 of enc(recovery tag, result); RECOVERY frames are not inputs. If the store is OPEN or STOPPED and room allows, it appends one RECOVERY (counts and result_sha256) unless the last RECOVERY already has that digest; the full result is returned to the caller. Recovery never dispatches. RECOVERED is final (ruling 4).

| Cut (SIGKILL) | Recovered |
| --- | --- |
| before the OPEN frame bytes exist | OPEN_INCOMPLETE |
| inside any frame | INTEGRITY_FAILURE at that offset, read-only report |
| after an INTENT, before its payload | attempt UNRESOLVED; signing attempt INCOMPLETE |
| after a payload, before its frame | as above, payload orphan |
| after the OUTCOME or TERMINAL | its recorded state |
| between signing calls | attempt INCOMPLETE, slot consumed |
| manifest written, no valid WRITE frame | manifest orphan, store not CLOSED |
| WRITE frame of the manifest damaged | INTEGRITY_FAILURE |
| valid WRITE, no CLOSE bytes | manifest referenced, not CLOSED; recovery finalizes as RECOVERED |
| CLOSE damaged | INTEGRITY_FAILURE |
| valid CLOSE | CLOSED |
| after a RECOVERY | repeat appends nothing |

## 10. Acceptance examples (written as expected results before code)

1. Corrupt short frame then a valid frame; stray non-zero byte in the free region; frame cut by a kill: INTEGRITY_FAILURE, bytes unchanged.
1a. A concrete exact subset accepted by R1a check_identity but absent from templates() (for example S1 exact (u2)): CATALOGUE, nothing written or charged.
2. Second funding attempt for the same X_D entry: CONSUMED; X_D bound to the X_all set after X_all's OUTCOME (any state) or pre-attempt TERMINAL: ALIASED with the bound set, no dispatch, no charge; while X_all is in flight: IN_FLIGHT; recovery of each case reconstructs the same binding, and an inconsistent recorded set is INTEGRITY_FAILURE.
3. begin_read with each non-read method: METHOD_CLASS.
4. Each staged OPEN prefix: its recovery result; a second OPEN or recovery while the lock is held: refused.
5. Injected allocation above bound(n) + B: ALLOCATION_MODEL (stop), file kept and charged; a payload above 262144 bytes refused before any write.
6. A concurrent writer between signing calls cannot take the attempt's held capacity, shown with a competing writer that does reach admission; begin_signing refused when the parent INTENT plus nine maximal frames do not fit.
6a. begin_signing_call for an index already begun, before and after its completion, and concurrently: CONSUMED.
7. Frame bodies of every type with the envelope; OUTCOME with clock fields; seal payload with tip_time beside the record.
8. A run with many outstanding reads: RECOVERY body within 65536 bytes, and the returned result equal, field by field, to the expected result written in advance.
9. close() with an attempt in flight refused; each close cut of the table in section 9 gives its listed result; recovery of a damaged failure.reserve twice: same read-only report.
9a. Staged OPEN prefixes, each partial write included: OPEN_INCOMPLETE; later evidence with dispatch.log missing or an unexpected entry: INTEGRITY_FAILURE.
10. Two threads beginning the same template or slot: exactly one admitted; a seal and a begin racing: the begin refused before the seal frame is durable and admitted after it.
11. record_terminal after an INTENT or TERMINAL; complete() twice: refused.
12. Call 3 or 4 with any input other than call 2's output, and call 2 with any input other than call 1's output: CHAIN.
13. Unknown frame type or field, INTENT before its seal, frame after CLOSE: INTEGRITY_FAILURE; triples derived from the sealed registry, not supplied.

Tests U1 to U11 of the implementation cover these examples plus: the store and fsync order (recording layer), budget rounding at limit − 1, limit and limit + 1, injected and real-file-system writes, the frame vectors, seal rules, every admission rule with one defect and without it, the caps through begin_funding and begin_signing where reachable and by labelled fault injection where not, clock boundaries at limit − 1, limit, limit + 1, each stop from its real cause, AST rules, the unchanged R1a suite, and an end-to-end scripted run of the 28 templates and four slots whose frame bodies equal the expected list (host-dependent OPEN fields compared with host observations). Deterministic cuts, barriers and dispatcher events in traces are fixed in the pre-code fixtures. A fixed seeded-defect script records which tests catch each rule.

## 11. Rulings (for the operator's adoption)

1. The journal, both counters and the aggregate clock exist from OPEN; "start counters/cache only after this gate" governs only the quote cache.
2. The authoritative record of every attempt is the journal plus private/ in E; nothing is written in volatile R.
3. Reservation dispatch.log 15 MiB and failure.reserve 1 MiB, preallocated, plus a 1 MiB margin never admitted.
4. Recovery ends the run; continuation across E is unsupported here (section 1).
5. Eligibility REFUSED consumes the identity without charge; UNRESOLVED_VALIDATION is never INELIGIBLE.
6. Atomic temporary copies are replaced by O_EXCL files written once and referenced by a frame; an unreferenced file is an orphan, kept and charged.

## 12. Delivered evidence

The package and tests, changed-file hashes (R1a unchanged), counts per seed, the R1a suite with the package present, the seeded-defect table, the unchanged manifest check, the statement of section 1. No evidence-store write and no registered frozen command.
