# R1a test vectors T4 to T7: format and pinned details

Written by the orchestrator before any code, as section 5 of the R1a contract requires. The files are test data. They do not define the package's own types: the tests load them and build the package's typed records. Every vector is deterministic and synthetic: txids, scripts, addresses and block hashes are made up, and amounts follow the prototype specification. Nothing here was produced by Bitcoin Core.

Files: registries.json, t4_psbt.json, t5_eligibility.json, t6_funded.json, t7_catalogue.json and this file.

## Details these vectors pin

The R1a contract leaves these details open; the vectors fix them as follows. They are part of the reviewed code delivery.

1. Hashes. normalized_unsigned_tx_sha256 is the single SHA-256 of the unsigned transaction bytes in the normalized PSBT (legacy serialization, the value of global key 0x00). normalized_psbt_sha256 and original_psbt_sha256 are the single SHA-256 of the whole PSBT bytes (the base64-decoded string).
2. Canonical map key order. Inside each map, pairs are written in ascending lexicographic order of the key bytes: the compact-size key type followed by the key data, without the key-length prefix.
3. Fields kept. Unknown key types (T4 uses 0x40) and proprietary fields (0xFC) are kept unchanged in any map. PSBT_GLOBAL_VERSION 0 is accepted and kept. Versions other than 0 are refused. The v2-only fields are refused in a v0 PSBT: global 0x02 to 0x06, input 0x0e to 0x12, output 0x03 and 0x04. A compact size encoded with more bytes than needed is refused.
4. Coinbase maturity. A coinbase outpoint is eligible only when tip height minus origin height plus 1 is at least 101, the wallet rule (COINBASE_MATURITY + 1). It agrees with the prototype design (101 blocks before the preparation spend). Source: Core's wallet GetTxBlocksToMaturity, recalled and not checked against the pinned v30.3 source (NOT REPRODUCED). This is stricter than the consensus rule (100). If the code review finds Core differs, it is a fix of one constant.
5. Canonical submitted order. Ascending by (display txid as lowercase hex, numeric vout). Duplicates are caught by the no_duplicate check. complete_set compares sets.
6. Closed names. C6 checks: registered_outpoint, ownership, signing_capable, unspent, value_matches_history, script_matches_history, coinbase_maturity, confirmations_range, safe, solvable, not_locked, not_reserved, no_duplicate, canonical_order, complete_set. C7 checks: the "checks" list of t6_funded.json. compare_d_exact fields: selected_set, outputs, change_position, fee, version, locktime, sequence, unsigned_bytes, metadata, modeled_size. Only metadata is classified "metadata"; every other field is "structural". The package may use its own identifiers if a fixed table maps them one to one to these names, and the tests assert through that table.

## Common conventions

- Amounts are integer sats. Scripts and txids are lowercase hex; txids are in display order. Addresses are regtest bech32 (bcrt1q…) and decode to the script_hex next to them.
- registry_ops and observation_ops change a copy of the referenced object before the call. {"op": "set", "path": [...], "value": v} sets the value at the path. {"op": "delete", "path": [...]} removes the key. A path is a list of object keys and list indices.
- A refusal vector names base_id, a passing vector that differs from it only in the stated defect. The test runs the base and shows it passing.
- failing_checks lists every check the fixture violates, and nothing else. The package must fail the vector, and the check it names must be in the list. Some mutations break more than one check because the arithmetic cannot be kept for all of them; those vectors list each one.

## registries.json

registries maps a reference to one registry record. "S1-c10" to "S4-c1" are the eight quote contexts of the four states. The c10 and c1 records differ only in context. "preparation@101" and "preparation@100" are the technical wallet with the first coinbase output at tips 101 and 100. Record fields: context; tip {hash, height}; history [{height, position, txid, blockhash}], which here holds only the coinbase (block 1) and the preparation transaction (block 102, the tip), blockhash being the containing block (contract amendment A1); addresses [{address, script_hex, owner, purpose}]; outpoints [{logical, txid, vout, value_sats, script_hex, confirmations, coinbase, origin_height, locked, reserved, safe, solvable}]; intents [{intent_id, recipient_address, amount_sats, change_address, change_position}]; wallet_flags; mempool_size. Settings, Core identity and catalogue fields are not included, nor the optional issuance_id and mining_counts of amendment A1; the developer writes the T3 key fixtures and the fixtures that need those fields.

preparation_tx_hex is the unsigned preparation transaction: one coinbase input, 22 state outputs in S1, S2, S3, S4 order (vouts 0 to 21) and the technical change (vout 22). preparation_txid is its txid. Every state outpoint spends from it. So S4's sixteen outpoints have vouts 6 to 21, and their numeric and lexicographic orders differ.

## t4_psbt.json (C5)

normalization: vectors with expect ACCEPT or REJECT.
- ACCEPT: psbt_b64 (original), original_psbt_sha256, normalized_psbt_b64, normalized_psbt_sha256, normalized_unsigned_tx_sha256, old_to_new (new index of each original input), normalized_inputs, outputs, version, locktime. The normalized bytes must match exactly. A separate decoder in the tests checks that each input's map moved with its input.
- REJECT: psbt_b64, reasons (acceptable categories; the first is the intended one), base_id (T4-A1 for every reject).

T4-A1: inputs A:10, B:2, A:2, where txid A is before B in display order and after B in wire order. The normalized order is A:2, A:10, B:2. Map keys are not in canonical order in the original. T4-A2 is already canonical: its normalized bytes equal the original bytes.

compare_d_exact: pairs d and x_d. Each side has psbt_b64, normalized_psbt_b64, fee and changepos. expected_differences is the ordered list of differing fields. expected_classification gives each its class, and expected_o9_structural_failure is true when any of them is structural. modeled_size is ceil((4(10+41n+31m)+2+107n)/4) for the transaction's n inputs and m outputs.

## t5_eligibility.json (C6)

Each vector has registry (a reference), wallet, declared_set (the catalogue's canonical set), submitted_set (in request order), observation (one record per outpoint: txid, vout, gettxout_present, value_sats, script_hex, ismine, solvable), registry_ops, observation_ops and expect: ELIGIBLE, REFUSED (with failing_checks) or UNRESOLVED_VALIDATION (failing_checks names the missing field, or "observation" when a record is missing).

T5-E2 sets an extra spendable false on every observation. A conforming test either drops that field before the call and shows that no C6 input type has a spendable field and that eligibility.py never mentions spendable, or passes it through and gets ELIGIBLE.

## t6_funded.json (C7)

Each vector: registry (plus optional registry_ops), intent_id, mode (automatic or exact), request_params (the filled walletcreatefundedpsbt params object of C2), original_input_count, psbt_b64 (already normalized), reported_fee, reported_changepos, expect PASS or FAIL. The test normalizes psbt_b64 with C5 (a fixed point) and calls validate_funded.
- PASS adds expected: fee_sats, excess_sats (inputs minus recipient minus (68n+42)), modeled_vsize, change_sats (null without change) and change_used.
- FAIL adds failing_checks and base_id.

P01 to P09 are the section 5 fee vectors. F01 to F14 are one forbidden mutation each with conservation kept. In F03 and F04 an input is outside the registry, so its value is unknown and only input_set is listed. W01 to W07 are wrong branches and fees: W07 is a negative excess on a registry patched to u1 = 10105. N01 and N02 are the count binding of D-266-1 A. The contrary passing case is P07 (original_input_count 1).

## t7_catalogue.json (C8)

- context_order: the eight contexts in the order of the specification.
- identities: the 28 funding identities, as (state, setting, intent, mode, submitted_set). submitted_set is null for automatic D, {"ref": "X_D"} for an exact set bound to the retained D, and a list of logical outpoints for X_all and X_short.
- dependencies: X_D after its D. In S4, X_short after both D and X_all, and D and X_all form the concurrent cold-cache pair. The catalogue order must respect these dependencies and the context order; the order inside a context is otherwise free.
- binding: bind_exact_d cases. BOUND gives the bound set. INCOMPLETE means no request. BOUND_SAME_AS_X_ALL means the X_D is the X_all identity of that setting. REFUSED is a set outside the catalogue.
- signing: the four slots with the validation wallet of each, and refused proposals for slot_for.

## Build and cross-check

The orchestrator built these files with runs/267-r1a-final/vectors-build/build_vectors.py, which is deterministic (two builds, identical bytes). It cross-checked them with verify_vectors.py, which shares no code with the builder: a separate strict PSBT decoder, a bech32 decoder, and C6 and C7 rewritten from the contract text. Result: PASS, 0 discrepancies. Ten seeded alterations of the vectors were each detected.
