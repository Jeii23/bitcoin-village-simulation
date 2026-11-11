# Contract draft: slice R1a, pure O9 rules (Paper 1, Stage -1a)

Status: final contract under operator decision D-266-1 A (revision of runs/265-runtime-r1a-CONTRACT.md with the one sentence and test row of runs/266-closure-decision.md), with amendment A1 under operator decision D-274-1 A (2026-11-10): the registry fields of section 3 that C2 needs (history block hash, issuance_id, mining_counts), their exclusion from the key records of C4, and ruling 2 of section 6. The section 1 limits are unchanged. It grants no authority for configuration, provisioning, Core execution, network use or model calls.

Sources: the plan extracts and spec/isolation_inventory.md, spec/rpc_allowlist.md, spec/o9_prototype_cases.md, spec/source_evidence.md. Where this draft and a source differ, the source governs and the difference is a defect of this draft, except for the two rulings of section 6. Among sources, the plan extracts and operator decisions govern the specifications.

## 1. Purpose and limits

R1a builds, in Python 3.12 standard library, only stateless functions: closed enumerations, the RPC contract with its envelope and response parser, proposal keys, PSBT normalization, exact-set eligibility, validation of funded proposals, and the request and signing templates. R1a keeps no state between calls and writes nothing to disk.

The split of the O16 point 5 runtime into parts is operator decision D-262-1 A. Later parts, each with its own authorization: R1b, adapters, durable cache and crash model, journal, counters, evidence budget, deadlines, stop controller, private and controller-facing views; R2, launcher, supervisor, isolation, HTTP transport, credentials, attestation. Not R1a either: file-system path checks, real signing, the O9 suites that need Core, observer integration.

R1a supports no isolation claim and no claim about Core's behaviour. The constants of C7 are static predictions from the specification: if real Core differs, execution reports a retained mismatch. R1a trusts its registry input; a later slice verifies the seal. PSBT and RAW_TX strings get shape checks only here; their binding to a proposal is in R1b. UNKNOWN_SURPLUS and "retained D" have their consumer in R1b.

## 2. Location, imports, interpreter

New directory research-instruments/paper01_stage_minus1/runtime/, package paper01_runtime, tests in runtime/tests/. No path listed in file_hashes of FREEZE_CANDIDATE_MANIFEST.json changes (freeze decided in O36, after O16); that manifest is the baseline, and spec/* is outside it. The tests are outside the discovery root of the registered frozen tests command. The package does not import paper01_static.

Package imports are exactly: base64, dataclasses, decimal, enum, hashlib, json, re, typing. Tests may also use ast, copy, os, pathlib, unittest. Every test command runs as env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONHASHSEED=<seed> PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P, for seeds 0, 1 and one recorded random seed.

## 3. Inputs

Registry, one frozen typed record per context, closed fields: tip hash and height; ordered confirmed history, each entry (height, block position, txid, blockhash), where blockhash is the hash of the block that contains the transaction; issued addresses with script, owner (technical, S1 to S4, external) and purpose (technical, state_receipt, recipient, change), each optionally with issuance_id, the closed label of the preparation object and of getnewaddress; optionally mining_counts, the closed list of generatetoaddress block counts; outpoints with value in sats, script, confirmations, coinbase flag, origin height, locked, reserved, safe and solvable; recipients, change destinations and positions; wallet flags (descriptors, private_keys_enabled, avoid_reuse, external_signer); mempool_size; effective settings. A field outside this list is refused. A rule that needs an optional field the registry does not carry refuses with a typed refusal (amendment A1).

Observation record, for C6 only: per submitted outpoint, gettxout presence, value and script, the ownership and solvability answers. No function fetches or infers data.

Rates are integer sat/kvB. Amounts are integer sats. Namespace and the C7 constants are module literals, never parameters.

## 4. Components

### C1. Enumerations (inventory.py)

The ten contexts; the roles per context (PREP and LIFE, QUOTE and LIFE, VALID and LIFE); a set of wallets per context: preparation has technical, S1, S2, S3, S4; each quote context has its state; validation has the wallet of the signing slot's state (derived from C8). A name outside these is refused.

### C2. RPC contract (rpc_contract.py)

The 27 methods as data: roles, route kind and the entire params template. The derived output is the five literal lines beginning with rpcwhitelistdefault=1, byte for byte. Check before anything is sent: named parameters only; every path in the template that is not a slot equals the template literal, with recursive exact shape, including empty containers, so fee_rate 2, add_inputs true on an exact set or an entry inserted in query_options is refused. Types are exact: a boolean is never an integer.

Slots, each path with its type and source: wallet_name and filename from the context's wallet set; height, nblocks, txid, n, blockhash, address and label from the registry; changeAddress and changePosition, and the recipient output, from the registry; psbt, hexstring and rawtxs[0] by shape; the preparation createpsbt input txid and output addresses from the registry, its amounts being template literals. The inputs array varies only in exact mode: the canonical sorted list of {txid, vout, sequence 4294967294}. Amounts are eight-decimal strings parsed to integer sats with no binary float.

The closed metavariables are those of the specification plus PREPARATION_COINBASE_TXID, TECHNICAL_CHANGE and the state address names of the preparation object.

### C3. Envelope (envelope.py)

Builds one request object with exactly jsonrpc "2.0", an integer id, method and params. There is no way to build a batch or a notification.

The response parser takes raw bytes, decodes strict UTF-8, and rejects duplicate keys, NaN and infinities, a mismatched id and any key outside jsonrpc, id, result and error. Numbers parse as Decimal; a BTC amount with more than eight decimals is refused.

classify_funding(raw) returns PROPOSAL only when error is absent or null and result is an object with exactly psbt, fee and changepos, each of the right type. FAILURE (conclusive) needs a row in a closed table keyed on code and exact message; the table is empty in R1a, and a row may be added only with pinned Core source evidence. Everything else, including contradictory or malformed responses, is UNRESOLVED, the same as a transport failure.

### C4. Keys (keys.py)

Canonical encoding: domain tag (paper01_o9_state_v1, paper01_o9_selection_v1 or paper01_o9_construction_v1), one zero byte, then json.dumps(obj, sort_keys=True, separators=(",",":"), ensure_ascii=True, allow_nan=False). Vector: tag paper01_o9_selection_v1 and object {"b":1,"a":["x"]} give SHA-256 e061ea0190f41aaf9416f1310db2226b583d8539e9386f6c814f419bf20d2cb2. Arrays that are sets are sorted before encoding: outpoints by (txid, vout), addresses by script, submitted sets canonically; history keeps chain order. Keys are derived only from a registry and a catalogue identity; no caller assembles a key record.

| Selection key field | Source |
| --- | --- |
| state_digest of the state record below | registry |
| intent_id, from the closed list I1, I2, I3-below, I3-at, I3-above, I4 | prototype table |
| recipient script and amount in sats; change script; change position | registry |
| core_identity: version 300300, source commit, binary digest | inventory |
| effective settings (complete record): consolidation, long-term, discard, dust, mempool minimum and relay rates; avoid_reuse, avoid_partial_spends; ancestor and descendant limits | registry |
| requested rate 1 and the funding controls include_unsafe, minconf, maxconf, max_tx_weight, subtractFeeFromOutputs, lockUnspents, replaceable, locktime, version, sequence, bip32derivs | allowlist |

State record: tip hash and height; history as (height, block position, txid); outpoints with value, script, confirmations, coinbase flag, locked, reserved, safe and solvable; registered addresses with owner and purpose; wallet flags. A key is refused unless mempool_size is 0. The registry fields added by amendment A1 (history blockhash, issuance_id, mining_counts) are not key fields: the key records project them out, so a registry that carries them gives the same keys as one that does not.

Construction key: the selection key, mode (automatic or exact, by funding semantics) and the canonical complete submitted set. X_D, X_all, ON and P are not values of mode, so matched exact submissions share a key.

Replication namespace: the single literal paper01_o9_prototype_v1. Lookup identity is the triple (namespace, key kind, key). The namespace is not an input of either key.

Excluded by the closed schema: PID, start time, namespace inode, credential reference, attempt or draw id, clock values, restoration id, wallet database bytes, context name, arm, technique, model response, run id. A restoration with other outpoints gives another state digest.

### C5. PSBT (psbt.py)

Steps 1 to 6 of the specification, including: strict v0 parser; rejection of malformed maps, duplicates, unsupported versions, trailing bytes, signature, final-script and sighash fields; failure rather than dropping a field; whole input records sorted by lowercase display txid, then numeric vout; outputs untouched; the old-to-new index mapping returned; canonical map key order by ascending key bytes; re-encoding, then independent strict decoding; both hashes; the original bytes kept in the private return value.

compare_d_exact reports every difference in a closed field list (selected set, output scripts, amounts and order, change position, fee, version, locktime, sequence, unsigned bytes, metadata, modeled size), classified structural (O9 failure) or metadata (requires explanation).

### C6. Eligibility (eligibility.py)

Every check of "Selected-input eligibility enforcement", from the registry and the observation record: ownership and signing-capable entry, unspent with value and script equal to history, coinbase maturity, confirmations 1 to 9999999, safe and solvable, no lock or reservation, no duplicate, complete canonical set. listunspent.spendable is never consulted. A missing field gives UNRESOLVED_VALIDATION. The caller receives a typed refusal naming the failed check.

### C7. Funded proposal validation (funded.py)

validate_funded(request, registry, original_input_count, normalized, reported_fee, reported_changepos) must pass before a proposal is used. It takes the input count of the original transaction and checks:

- exact mode: the input set equals the submitted set; automatic mode: every input is in the registry for that wallet;
- input values and scripts come from the registry, never from the PSBT;
- exactly one recipient output with the registered script and amount;
- reported_changepos is -1 exactly when there is one output, and otherwise equals the keyed position, with the registered change script there and no other output; with -1 the registered destination is recorded as unused;
- version 2, locktime 0, every sequence 4294967294;
- conservation: inputs equal outputs plus fee, and the fee equals reported_fee.

n and m are counted from the decoded normalized transaction; original_input_count must equal n, otherwise validate_funded fails.

Constants of the specification: selection input 68 vB, non-input 42, change output 31, discard spend 680, change cost 711, minimum viable change 980. Whole-transaction weight W = 4(10+41n+31m)+2+107n, vsize = ceil(W/4). Modeled sizes are separate named fields.

excess = inputs minus recipient minus (68n+42), the selection excess of the specification. Decision: change is required when excess minus 31 is at least 980, and forbidden when below 980; excess must not be negative. With change, the fee equals the whole-transaction vsize and the change amount is inputs minus recipient minus fee. Without change, the fee is inputs minus recipient. Anything else is UNKNOWN_SURPLUS and validate_funded fails; success is never returned with it. There is no threshold on magnitude: that belongs to D10.

### C8. Catalogue (catalogue.py)

The prospective templates of the prototype table: at most 28 funding identities (state, setting, intent, mode, submitted_set), in dependency order. A X_D whose set equals X_all is one identity. X_D holds a reference to the retained D; bind_exact_d(template, d_outcome) requires a D in automatic mode with a selection key equal to the template's and a passed validate_funded, and gives its set; otherwise it gives INCOMPLETE and no request. X_all and X_short are literal sets. A set outside the catalogue is refused.

The four named signing slots: preparation, S1-c1 D no-change, S3-c10 I3-at D, S4-c1 X_all. slot_for(proposal_ref) names one slot or refuses; there is no substitution.

## 5. Required tests

The orchestrator writes the vectors of T4, T5, T6 and T7 before any code, and the developer prompt binds their hashes. Every refusal test shows success with the single defect removed, and each fixture satisfies every check except its target. For each rule, the report names a seeded defect the tests catch, with the failing output retained.

| Id | Test |
| --- | --- |
| T1 | Parse the specification files: 27 rows, 24/17/20/5 methods per role, five lines equal, templates equal. |
| T2 | Each one-leaf change and each insertion into each container refused; batch, notification, positional, alternate or encoded routes refused; responses with duplicates, NaN, wrong id, nine decimals; null result, both result and error, both null; any other code or parse failure gives UNRESOLVED. |
| T3 | Keys: the vector; each field changes the key, with structured sub-fields; permutation of outpoints and addresses leaves it unchanged; each excluded field refused; a label in purpose refused; mempool_size above 0 refused; the namespace is absent from both keys and another value is refused. |
| T4 | PSBT: one vector per rejection and preservation rule, expected bytes, both hashes and metadata associations, decoded by a separate decoder in the tests; txids where display and wire order differ; vouts 2 and 10; compare_d_exact one field at a time. |
| T5 | Eligibility with one defective field per check; spendable flipped has no effect; missing field. |
| T6 | Funded responses with one forbidden mutation each, conservation kept: added, dropped or replaced input, altered recipient or amount, unregistered or misplaced change, extra output, changed version, locktime or sequence, reported_changepos contradicting outputs. Fee vectors: S1-c1 110, S1-c10 350, S2 150, S3 I3-below 1120 no change, S3 I3-at and I3-above 141 with change 980 and 981, S4 X_all 1157 with change 5830. Wrong branch: S3 I3-below with change 979 and fee 141 fails; no change at excess 1011 fails; negative excess; fee plus or minus 1. Count binding: S3 I3-at automatic, one decoded input of 14000, recipient 12879, reported fee 1121, changepos -1, original_input_count 2 fails; the correct S3 I3-at proposal (fee 141, change 980) passes with original_input_count 1 and fails with 2. |
| T7 | Catalogue against a hand list of the 28 identities; D failed gives INCOMPLETE; a c1 D offered to the c10 X_D refused; each signing slot; refused substitution. |
| T8 | AST check of the import list and of forbidden calls (eval, exec, __import__, importlib, open, every os attribute) and no mutable module state; the package writes no file. |

## 6. Rulings on conflicts between sources

1. fee_rate stays the JSON integer 1 of the template: "amounts as decimal strings" applies to BTC amounts.
2. getrawtransaction accepts only a (txid, blockhash) pair taken from one registry history entry, as the specification requires the block that contains the transaction (amendment A1; it replaces "only a block hash from the registry").

## 7. Delivered evidence

The package and tests, changed-file hashes, test counts for each seed, the unchanged hash check against the manifest, the seeded-defect table, and the statement of section 1 in the report. No evidence-store write and no registered frozen command.
