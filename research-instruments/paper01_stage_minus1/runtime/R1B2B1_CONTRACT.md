# Slice R1b-2b1 Contract — Durable Signing & Preparation Lifecycle Amendment (`paper01_durable`)

- **Status:** FINAL (Pair 324 dual contract review completed & all findings folded; ready for implementation).
- **Base commit (pinned):** `71fe36febfeca7a94514583e4875cc5f3b8e8a22` (Slice R1b-2a2 CLOSED, `bitcoin-village-simulation` `main`).
- **Parent specs:** `spec/o9_prototype_cases.md`, `spec/rpc_allowlist.md`, `spec/isolation_inventory.md`, `runtime/R1B1_CONTRACT.md`, `runtime/R1B2A1_CONTRACT.md`, `runtime/R1B2A2_CONTRACT.md`.
- **Follow-on slice:** **R1b-2b2** (`paper01_signing/` adapter, preparation runner, validation runner, `paper01_o9_signing_v1` verdict/coverage report, and `tests_signing/`). Note: `stop` (LIFE-only) and quote-context `loadwallet`/`unloadwallet` journaling stay deferred to R2.
- **Scope philosophy:** Scientific proportionality (Orchestration v5). Focus strictly on scientific validity, determinism/reproducibility, Bitcoin Core v30.3 PSBT/SegWit/RPC wire accuracy, O9 4-slot signing cap accounting, strict live-vs-replay equivalence, and 100% backwards compatibility with R1a/R1b-1/R1b-2a1/R1b-2a2.

---

## 1. Objective, Profile Discriminator & Scope Boundary

Slice **R1b-2b1** adds an opt-in durable profile **`SIGNING_PROFILE = 'paper01_o9_signing_profile_v1'`** on top of `paper01_durable` so the offline core can **independently derive, verify, journal, and replay** preparation gates/mutations, validation gates/mutations, and all four inclusive signing/size/policy checks (`preparation`, `S1-c1 D no-change`, `S3-c10 I3-at D`, `S4-c1 X_all`) without trusting caller-declared outcomes.

### 1.1 Explicit Profile Discriminator (Backwards Compatibility Guarantee)
- In `common.py`: define `SIGNING_PROFILE = 'paper01_o9_signing_profile_v1'` alongside existing `PROFILE = 'paper01_o9_quote_profile_v1'`.
- In `profile.py`:
  - `self.profile = content.get('profile') in (PROFILE, SIGNING_PROFILE)` (supports all quote-profile features on both profiles).
  - `self.signing_profile = content.get('profile') == SIGNING_PROFILE`.
- **STRICT COMPATIBILITY INVARIANT:**
  - Unprofiled R1b-1 stores (`self.profile is False`) and existing quote-profile stores (`content.get('profile') == PROFILE`, `self.signing_profile is False`, including pinned `P2`!) MUST retain **100% bit-for-bit identical** live admission, replay validation, recovery result dict, and recovery SHA-256 digests!
  - All new R1b-2b1 rules (derived `signing_call`, derived prep/val reads, `begin_mutation`, `preparation_config`/`preparation_manifest` seals, `validation_registry` source equality, generation `0` and `9..11` gates, `SIGNING_REASONS` stops, and signing/mutation entries in `after_stop_dispatch`) activate **ONLY when `self.signing_profile is True`**!

### 1.2 Authorized Files, Byte Budgets & Protected Anchor Hazards
Under `/home/jeii/feina/bitcoin-village-simulation/research-instruments/paper01_stage_minus1/runtime/`:
- **New durable module (1 file):**
  - `paper01_durable/derive_signing.py` — **≤ 18,000 bytes**. Imports stdlib + `paper01_runtime` + `.common` / `.derive` / `.seals` only. Zero filesystem (`os`/`pathlib`/`open`), clock, network, or transport imports.
- **Modified durable modules (5 files; baseline at `71fe36f` = 79,429 bytes):**
  - `paper01_durable/common.py` (base 2,462 B)
  - `paper01_durable/seals.py` (base 1,786 B)
  - `paper01_durable/ledger.py` (base 36,343 B)
  - `paper01_durable/profile.py` (base 17,406 B)
  - `paper01_durable/recovery.py` (base 21,432 B)
  - **Net growth budget across these 5 files:** **≤ +18,000 bytes** (combined 5 files ≤ `97,429` B).
- **One authorized 1-line edit in `tests_profile/test_inventory.py`:**
  - Insert `'paper01_durable/derive_signing.py'` into `INVENTORY` immediately after `'paper01_durable/derive.py'`. No other change to `tests_profile/*`.
- **New test suite (`runtime/tests_signing_durable/`):**
  - `__init__.py` + `test_derive_signing.py`, `test_signing_lifecycle.py`, `test_mutations_and_gates.py` (synthetic in-memory PSBT/witness-tx builders; no large committed JSON fixture dumps).
- **Contract & delivery record:**
  - Install this contract verbatim at `runtime/R1B2B1_CONTRACT.md`, write `runtime/R1B2B1_REPORT.md` (with sizes, SHA-256 inventory, verification results), and append a concise dated entry to `PROGRESS.md`.
- **STRICTLY UNCHANGED / PROTECTED:**
  - `paper01_durable/__init__.py`, `clock.py`, `derive.py`, `journal.py`, `store.py`
  - `paper01_runtime/*`, `paper01_quote/*`, `tests/*`, `tests_durable/*`, `tests_quote/*`, all `tests_profile/*` EXCEPT the 1-line `INVENTORY` entry in `test_inventory.py`
  - `paper01_static/observers.py`, `metrics.py`, 25 observer fixtures.
- **ALL 45 `tests_profile/seeded_mutations.json` ANCHORS MUST MATCH (`bad=0`):**
  Pay special attention to these exact literals/counts:
  - `profile.py:251` (`RC-2`): keep the exact literal `after_stop_dispatch=sorted(s for s, i in self.intents.items() if stopped is not None and i['kind'] in ('read', 'funding') and s < stopped['seq'] and (s not in self.outcomes or self.outcomes[s]['seq'] > stopped['seq']))` byte-identical; when `self.signing_profile`, union in `signing_call` and `mutation` seqs in a separate statement after building the dict!
  - `profile.py` (`PF-1`, count=3): exact 8-space `if not self.profile:` MUST remain exactly 3 occurrences (use `self._profile_required()` or `self.signing_profile` for new checks!).
  - `profile.py` (`LV-2`, `LV-3`/`LV-14` count=3, `LV-1..LV-15`, `RC-1..RC-4`), `ledger.py` (`LV-8`, `LV-12`, `SP-1`, `DA-1` count=2), `recovery.py` (`SP-3..SP-9`): keep every existing anchor line & occurrence count intact!

---

## 2. Pure Signing, Witness-TX & Gate Derivation (`derive_signing.py`)

### 2.1 Strict JSON-RPC 2.0 Envelope Parser (`parse_rpc(raw, expected_id)`)
- Reuses `paper01_runtime.envelope.parse_response` / `IntegerToken` / `amount_sats` (exact decimal/integer parsing, never binary floats!).
- Returns `(kind, value)`:
  - If `raw is None`, invalid UTF-8/JSON, non-dict, wrong `jsonrpc != '2.0'`, wrong `id != expected_id`, or malformed envelope → `('UNRESOLVED', 'transport_unknown')`.
  - If `'error'` is present and not `None`: must be a dict with exact integer `'code'` (`IntegerToken`, exponent 0) and string `'message'`, and `'result'` absent or `None` → `('ERROR', 'rpc_error')`; otherwise `('UNRESOLVED', 'transport_unknown')`.
  - If `'result'` is present and `'error'` absent or `None` → `('OK', parsed['result'])`.
  - Otherwise → `('UNRESOLVED', 'transport_unknown')`.

### 2.2 Strict Signed-PSBT v0 Parser (`decode_signed_psbt(psbt_b64, bound_normalized)`)
- Strict base64 decode (`validate=True`); magic `b'psbt\xff'`; strict `Reader` compact-size parsing; reject trailing bytes, duplicate keys, v2 fields, and malformed key/value lengths.
- Closed per-map key allowlist:
  - **Global map:** `0x00` (`PSBT_GLOBAL_UNSIGNED_TX`, singleton, required, decoded strictly via `psbt.decode_tx`), `0xFB` (`PSBT_GLOBAL_VERSION`, singleton, if present must equal 4-byte LE `0`), plus any global metadata `(k, v)` carried verbatim from `bound_normalized.parsed.global_map` (e.g., `0x01` xpub, `0xFC` proprietary). Reject any other global key.
  - **Input map `i` (`0..n-1`):**
    - `0x00` (`NON_WITNESS_UTXO`, singleton): if present, `psbt.previous_txid(v) == tx.inputs[i].txid`.
    - `0x01` (`WITNESS_UTXO`, singleton): if present, strict 8-byte value + compact-prefixed scriptPubKey; MUST match bound prevout `(value_sats, script_hex)`.
    - `0x02` (`PARTIAL_SIG`): key_data MUST be a 33-byte compressed pubkey (`0x02`/`0x03`); value MUST satisfy `validate_low_r_sig(val)` (strict DER ECDSA + trailing `0x01` `SIGHASH_ALL`, total length **9..71 bytes**: `0x30 <seqlen> 0x02 <rlen> <r> 0x02 <slen> <s> 0x01`, `1 <= rlen <= 32`, `1 <= slen <= 32`, minimal big-endian positive integers — leading `0x00` ONLY when next byte `>= 0x80` — and low-S / `len <= 71`). For P2WPKH, each input MUST have **exactly one** `0x02` entry.
    - `0x03` (`SIGHASH_TYPE`, singleton): if present, MUST be 4-byte LE `1` (`SIGHASH_ALL`).
    - `0x06` (`BIP32_DERIVATION`) or other non-signature metadata: allowed ONLY if carried verbatim from `bound_normalized.parsed.input_maps[i]`.
    - **Reject** `0x07` (`FINAL_SCRIPTSIG`), `0x08` (`FINAL_SCRIPTWITNESS`), and Taproot/MuSig fields (`0x13`, `0x14`, `0x1C`).
  - **Output map `j` (`0..m-1`):** allowed ONLY keys matching `bound_normalized.parsed.output_maps[j]` (or empty).
- **Unsigned-tx equality:** `psbt.encode_tx(parsed_signed.tx) == psbt.encode_tx(bound_normalized.parsed.tx)` (exact `version == 2`, `locktime == 0`, canonical `(txid, vout, sequence=4294967294)` inputs, exact ordered outputs).
- Returns per-input `[(sig_bytes, pubkey_bytes), ...]` and `signed_psbt_bytes`.

### 2.3 Strict Finalized Witness-Transaction Parser (`decode_witness_tx(raw_hex)`)
- Strict lowercase even-length hex decode (`raw_bytes`).
- Requires `version` (4 B LE), SegWit `marker == 0x00`, `flag == 0x01`, `vin_count >= 1`, `vout_count >= 1`, zero duplicate outpoints, zero trailing bytes.
- Every input MUST have empty `scriptSig` (`len == 0`) and a **2-item P2WPKH witness stack** `[sig_bytes, pubkey_bytes]` where `validate_low_r_sig(sig_bytes)` passes (`9..71` B) and `pubkey_bytes` is 33-byte compressed (`0x02`/`0x03`).
- Serialized witness byte count per input (`1 + len(compact(len(sig))) + len(sig) + len(compact(len(pk))) + len(pk)`) MUST be **≤ 107 bytes** (`1 + 1 + 71 + 1 + 33 = 107`).
- Exact metrics:
  - `base_size = len(stripped_bytes)` (non-witness serialization)
  - `total_size = len(raw_bytes)` (full witness serialization)
  - `weight = 3 * base_size + total_size`
  - `vsize = (weight + 3) // 4`
  - `txid = double_sha256(stripped_bytes)[::-1].hex()`
  - `wtxid = double_sha256(raw_bytes)[::-1].hex()`
  - `tx = Transaction(version, inputs, outputs, locktime)` and per-input `witnesses = [(sig_bytes, pubkey_bytes), ...]`.

### 2.4 F4 Slot Targets & Exact Bounds (`spec/o9_prototype_cases.md`)
| Slot | `n_in` | `n_out` | Max WU | Max vB | Fee check |
| --- | ---: | ---: | ---: | ---: | --- |
| `preparation` | 1 | 23 | 3,165 | 792 | exact `1000` sats; 22 state outputs sum = `76,610`; output 22 (technical change) = `4,999,922,390`; total inputs `5,000,000,000` |
| `S1-c1 D no-change` | 1 | 1 | 437 | 110 | exact match to accepted funded fee |
| `S3-c10 I3-at D` | 1 | 2 | 561 | 141 | exact match to accepted funded fee |
| `S4-c1 X_all` | 16 | 2 | 4,626 | 1,157 | exact match to accepted funded fee |

### 2.5 Derived Validation for `signing_call` Outcomes (`derive_signing_call`)
When `self.signing_profile is True` and `intent['kind'] == 'signing_call'`:
- Caller `state`, `output_hash`, `selected_set`, `reason` MUST all be `None` (else `Refused('OUTCOME_FORM')`).
- Both live and replay derive from `kept_raw = payload if name is not None else None` (NEVER placeholder `b''`!).
- First run `parse_rpc(kept_raw, intent['seq'])`:
  - `('UNRESOLVED', 'transport_unknown')` → `state='UNRESOLVED'`, `reason='transport_unknown'`, `output_hash=None`, `check_detail=None`.
  - `('ERROR', 'rpc_error')` → `state='ERROR'`, `reason='rpc_error'`, `output_hash=None`, `check_detail=None`.
  - `('OK', result)` → run exact call-index validator below; on first failure return `state='INVALID'`, `reason='check_failed'`, `output_hash=None`, and exact closed `check_detail` (NEVER raw Core text!):
- **Call 1 (`walletprocesspsbt`, `index == 1`):**
  1. `result` is dict, `result.get('complete') is False`, `type(result.get('psbt')) is str` → else `'result_shape'`.
  2. Strict `decode_signed_psbt(result['psbt'], bound_normalized)` → maps failures in order to `'finalized_unexpected'` (`0x07`/`0x08`), `'sighash_type'`, `'sig_encoding'`, `'missing_partial_sig'`, `'utxo_mismatch'`, `'unsigned_tx_mismatch'`, `'psbt_field'`, `'psbt_decode'`.
  3. On pass: `state='OK'`, `reason=None`, `output_hash=digest(signed_psbt_bytes)`.
- **Call 2 (`finalizepsbt`, `index == 2`):**
  1. `result` is dict, `result.get('complete') is True`, `type(result.get('hex')) is str` → else `'result_shape'`.
  2. Strict `decode_witness_tx(result['hex'])` → maps failures in order to `'witness_encoding'`, `'tx_decode'`.
  3. Structural match against bound unsigned tx (`encode_tx(parsed.tx) == expected_unsigned_tx_bytes`) → else `'tx_structure_mismatch'`.
  4. Exact per-input `(sig, pubkey)` continuity against Call 1's signed PSBT → else `'sig_continuity'`.
  5. Input/output counts match F4 table → else `'shape_mismatch'`.
  6. Fee conservation (`sum(bound_input_values_sats) - sum(o.value_sats for o in tx.outputs) == expected_fee_sats`) and for `preparation` exact 23 output values & scripts → else `'fee_mismatch'` / `'prep_output_mismatch'`.
  7. F4 bounds: `weight <= max_weight` (else `'weight_bound'`), `vsize <= max_vsize` (else `'vsize_bound'`). *(Note: measured `txid`, `wtxid`, `size`, `weight`, `vsize`, `fee_sats` are STILL computed and retained in `slot_state(slot)['derived']` when steps 3–7 fail after valid `decode_witness_tx` so evidence is preserved!)*
  8. On pass: `state='OK'`, `reason=None`, `output_hash=digest(raw_tx_bytes)`.
- **Call 3 (`decoderawtransaction`, `index == 3`):**
  1. `result` is dict with required fields (`txid`, `hash`, `version`, `size`, `vsize`, `weight`, `locktime`, `vin`, `vout`) using `derive.scalar` (`IntegerToken` for ints) and `amount_sats` for `vout[j]['value']` → else `'result_shape'`.
  2. Exact matches in order against Call 2's parsed witness tx:
     - `txid == c2.txid` → else `'txid_mismatch'`
     - `hash == c2.wtxid` → else `'wtxid_mismatch'`
     - `size == c2.total_size` → else `'size_mismatch'`
     - `weight == c2.weight` → else `'weight_mismatch'`
     - `vsize == c2.vsize` → else `'vsize_mismatch'`
     - `version == 2`, `locktime == 0`, `len(vin) == len(c2.tx.inputs)`, each `vin[i]` matches `(txid, vout, sequence)` → else `'vin_mismatch'`
     - Each `vin[i]['txinwitness'] == [sig.hex(), pk.hex()]` → else `'witness_mismatch'`
     - `len(vout) == len(c2.tx.outputs)`, each `vout[j]` has `n == j`, `amount_sats(value) == outputs[j].value_sats`, `scriptPubKey['hex'] == outputs[j].script_hex` → else `'vout_mismatch'`.
  3. On pass: `state='OK'`, `reason=None`, `output_hash=None`.
- **Call 4 (`testmempoolaccept`, `index == 4`):**
  1. `result` is a list of length 1, `r0 = result[0]` is a dict with `txid: str`, `wtxid: str`, `allowed: bool` → else `'result_shape'`.
  2. `r0['txid'] == c2.txid` → else `'txid_mismatch'`.
  3. `r0['wtxid'] == c2.wtxid` → else `'wtxid_mismatch'`.
  4. `r0['allowed'] is True` → else `'not_allowed'`.
  5. `r0['vsize']` (`IntegerToken`) `== c2.vsize` → else `'vsize_mismatch'`.
  6. `r0.get('fees')` is dict with `'base'` and `amount_sats(r0['fees']['base']) == expected_fee_sats` → else `'fee_mismatch'`.
  7. On pass: `state='OK'`, `reason=None`, `output_hash=None`.

---

## 3. Durable Core Amendments (`common.py`, `seals.py`, `ledger.py`, `profile.py`, `recovery.py`)

### 3.1 Vocabulary & Signing Terminal Bug Fix (`common.py`, `ledger.py`)
- Add `SIGNING_REASONS = frozenset(('SIGNING_CHECK_FAILURE', 'PREPARATION_FAILURE'))` and include `SIGNING_REASONS` in `STOP_REASONS`.
- On `signing_profile`, `STOP` frames for `SIGNING_REASONS` carry `(detail, evidence_ref)` identically to `QUOTE_REASONS`. Outside `signing_profile`, `SIGNING_REASONS` are rejected (`INTEGRITY_FAILURE` on replay).
- For `signing_call` outcomes on `signing_profile`: allowed `(state, reason)` pairs are `('OK', None)`, `('ERROR', 'rpc_error')`, `('UNRESOLVED', 'transport_unknown')`, `('INVALID', 'check_failed')`. Unprofiled & quote-profile stores keep `('OK', 'ERROR', 'UNRESOLVED')` unchanged.
- For `mutation` outcomes on `signing_profile`: allowed `(state, reason)` pairs are `('OK', None)`, `('ERROR', 'rpc_error')`, `('UNRESOLVED', 'transport_unknown')`, `('INVALID', 'check_failed')`.
- For signing `TERMINAL` frames: add `'check_failed'` alongside `'signed'`, `'call_error'`, `'call_unresolved'`.
- **Fix latent bug at `ledger.py:475-482`:** branch signing-call terminal emission on derived `b['state']` (`out_state = b['state']`), NOT caller arg `state`!
  - Emit `TERMINAL` when `out_state != 'OK' or intent['index'] == 4`:
    - `state = 'SIGNED'` if `out_state == 'OK'` else `'SIGNING_FAILED'`
    - `reason = {'OK': 'signed', 'ERROR': 'call_error', 'UNRESOLVED': 'call_unresolved', 'INVALID': 'check_failed'}[out_state]`.

### 3.2 Seals (`seals.py`, `ledger.py`)
Existing `context_registry`, `validation_registry`, `preparation_psbt` remain unchanged on unprofiled & quote-profile stores. On `signing_profile`:
1. **`preparation_config`** (key `'preparation'`): closed fields `('effective_settings',)` where `effective_settings` is a non-empty JSON dict. Unprofiled/quote-profile live seal raises `Refused('SEAL_FORM')` (replay raises `INTEGRITY_FAILURE`).
2. **`preparation_manifest`** (key `'preparation'`): closed fields `('coinbase_txid', 'coinbase_vout', 'coinbase_value_sats', 'expected_fee_sats', 'output_scripts', 'createpsbt_attempt', 'normalized_psbt_b64', 'normalized_psbt_sha256')`.
   - Validates:
     - `coinbase_txid` is 64-hex, `coinbase_vout == 0`, `coinbase_value_sats == 5_000_000_000`, `expected_fee_sats == 1000`.
     - `output_scripts` is a list of 23 distinct lowercase P2WPKH `scriptPubKey` hex strings (`len == 44`, starting with `'0014'`).
     - `createpsbt_attempt` is a completed `OK` `'createpsbt'` mutation intent in `'preparation'` whose stored response `result` normalizes to `normalized_psbt_b64` (`normalize(b64).psbt_b64 == b64`, `normalized_psbt_sha256 == normalized.normalized_psbt_sha256`).
     - Decoded unsigned tx has `version == 2`, `locktime == 0`, exact 1 input `(coinbase_txid, 0, 4294967294)`, and exact 23 outputs matching `PREP_OUTPUT_SATS = (10110, 3450, 3450, 3450, 10150, 14000) + (2000,)*16 + (4999922390,)` and `output_scripts[0..22]` in order.
   - `begin_signing('preparation', start)` on `signing_profile` refusal order:
     1. `CONSUMED` (unknown or already used slot)
     2. `SEAL_MISSING` (requires BOTH `('preparation_psbt', 'preparation')` and `('preparation_manifest', 'preparation')`)
     3. `GATE` (requires `'preparation'` gate in `'READY'`)
     4. `CHAIN` (`start` equals both seals' `normalized_psbt_sha256`)
     5. `CAP_REACHED` (`counters['signing'] >= 4`).
3. **`validation_registry`** (key `slot in SLOTS[1:]`):
   - On `signing_profile`, validates in shared model method (live & replay) that the source `('context_registry', source_context)` seal (mapped via `SLOT_REFS`) exists, has identical `tip_time`, and has identical `registry` dict on EVERY field except `registry['context'] == 'validation'` (else `Refused('SEAL_FORM')` live, `INTEGRITY_FAILURE` on replay).
   - `begin_signing(slot, start)` refusal order on `signing_profile`: `CONSUMED` → `SEAL_MISSING` → `GATE` (requires gate `slot` in `'READY'`) → `CHAIN` → `CAP_REACHED`.

### 3.3 Preparation & Validation Gates and Derived Reads (`derive_signing.py`, `profile.py`, `ledger.py`, `recovery.py`)
Quote-context gates (`S1-c10..S4-c1`, generations `1..8`) remain **100% unchanged** (`S1-c10` still starts directly without requiring generation 0!). On `signing_profile`:

| Gate key (`GATE.context`) | `generation` | Prerequisite for `RESTORED` | Attestation `context` & `settings_sha256` | `READY` reads (ordered, `seq > restored_seq`, `observation=None`) | `READY` 23h tip check | `DONE` prerequisite (`observation=None`) |
| --- | ---: | --- | --- | --- | --- | --- |
| `'preparation'` | `0` | `('preparation_config', 'preparation')` sealed | `context='preparation'`, `prep_config.effective_settings` | 6 reads (`context='preparation', slot=None`): `getnetworkinfo`, `getblockchaininfo` (regtest, h=0, blocks=headers=0, genesis; IBD any bool), `getblockhash(0)`, `getindexinfo('txindex')` (synced, h=0), `getmempoolinfo` (loaded, size=0), `listwallets` (`[]`) | None (`tip=None`) | 0 in-flight prep attempts; `'preparation'` slot `SIGNED`; 1 `OK` `sendrawtransaction`; 1 `OK` confirming `generatetoaddress` after broadcast |
| `slot` in `SLOTS[1:]` | `9, 10, 11` (`8 + SLOTS.index(slot)`) | `('validation_registry', slot)` sealed AND slot's `ACCEPT` exists | `context='validation'`, `val_reg.effective_settings` | 8 + `n_in` reads (`context='validation', slot=slot`): `getnetworkinfo`, `getblockchaininfo` (regtest, `val_reg.tip`, `ibd=False`), `getblockhash(0)`, `getindexinfo('txindex')` (`synced`, `tip.height`), `getmempoolinfo` (`loaded`, `mempool_size`), `listwallets` (`[slot.wallet]`), `getwalletinfo` (`wallet_flags` + `lastprocessedblock==tip`), `listlockunspent` (`[]`), plus `gettxout(txid, vout)` for each input of the accepted normalized unsigned tx (unspent, `confirmations >= 1`, exact bound `value_sats` & `script_hex`) | Yes (`tip_time` from `validation_registry`) | 0 in-flight `('validation', slot)` attempts; slot terminated (`SIGNED` or `SIGNING_FAILED`) |

- **`recheck(gate_key, attestation)`:** works for `'preparation'` and `slot in SLOTS[1:]` when in `('RESTORED', 'READY')` using the exact same `derive_signing` attestation check + matching stored `RESTORED` identity (emits `EVIDENCE` + `STOP('IDENTITY_MISMATCH', detail, ev_seq)` on failure).
- **Readiness failure:** if any `READY` read fails projection or value check, live emits `STOP('READINESS_FAILURE', detail, failing_read_seq)` and raises `Refused('READINESS_FAILURE')`; replay verifies `_readiness_evidence` identically via `derive_signing`!
- **Profiled reads for `'preparation'` and `'validation'`:**
  - `begin_read('preparation', None, method, input_hash)` requires gate `'preparation'` in `('RESTORED', 'READY')`.
  - `begin_read('validation', slot, method, input_hash)` requires `slot in SLOTS[1:]` and gate `slot` in `('RESTORED', 'READY')`.
  - Allowed methods: `{'getnetworkinfo', 'getblockchaininfo', 'getblockhash', 'getblock', 'getindexinfo', 'getmempoolinfo', 'listwallets', 'getwalletinfo', 'getaddressinfo', 'listunspent', 'listlockunspent', 'gettxout', 'getrawtransaction', 'decodepsbt'}`.
  - On `signing_profile`, `complete()` for `'preparation'`/`'validation'` reads requires caller `state/output_hash/selected_set/reason` all `None` and derives `(state, reason)` via `derive_signing.parse_rpc(kept_raw, seq)`.

### 3.4 Closed Mutation Journaling (`begin_mutation(context, slot, method, input_hash)`)
- Requires `self.signing_profile` (else `Refused('PROFILE')`), store `OPEN`, `is_hash(input_hash)`.
- Allowed `(context, slot, gate_state, method)`:
  - `context == 'preparation'`: `slot is None`, gate `'preparation'` in `'READY'`, `method in ('createwallet', 'getnewaddress', 'createpsbt', 'sendrawtransaction', 'generatetoaddress', 'unloadwallet')`.
    - For `sendrawtransaction`: requires `'preparation'` slot `SIGNED`, zero prior `sendrawtransaction` mutation intents, and `input_hash == digest(canon({'hexstring': call2_raw_tx_hex, 'maxfeerate': '0.00100000', 'maxburnamount': '0.00000000'}))` (else `Refused('CHAIN')` or `Refused('CONSUMED')` if already broadcast!).
  - `context == 'validation'`: `slot in SLOTS[1:]`, `('validation_registry', slot)` sealed, `method == 'loadwallet'` (gate `slot` in `'RESTORED'`) or `method == 'unloadwallet'` (gate `slot` in `'READY'`). Strictly NO `sendrawtransaction`, `generatetoaddress`, `createwallet`, `getnewaddress`, or `createpsbt` in `'validation'`!
- **Clock & hold (ZERO edit to `clock.py`!):**
  - Both live and replay check clock with operation `'begin_signing_call'` and `tip = self._tip(context, slot)` (`None` for `'preparation'`, `validation_registry` `tip_time` for `'validation'`).
  - `_begin()` reserves capacity via `self._hold(seq, False)` (released at `OUTCOME`).
- **Closed `INTENT` frame:** `self._intent('mutation', context, slot=slot, method=method, input_hash=input_hash)` plus `wall_ns`, `mono_ns`, `remaining_ns`.
- **Derived `complete(seq, payload=raw_bytes)` for `mutation`:**
  - Requires caller `state/output_hash/selected_set/reason` all `None` (else `OUTCOME_FORM`).
  - Runs `parse_rpc(kept_raw, seq)`:
    - `UNRESOLVED` → `('UNRESOLVED', 'transport_unknown')`
    - `ERROR` → `('ERROR', 'rpc_error')`
    - `OK`:
      - For `sendrawtransaction`: `result` MUST be str equal to Call 2's derived `txid` (else `('INVALID', 'check_failed')`, detail `'broadcast_txid_mismatch'`).
      - For `getnewaddress`: `result` MUST be non-empty `str` (else `'INVALID'`, `'result_shape'`).
      - For `createpsbt`: `result` MUST be base64 PSBT `str` (else `'INVALID'`, `'result_shape'`).
      - For `generatetoaddress`: `result` MUST be non-empty list of 64-hex block hash strings (else `'INVALID'`, `'result_shape'`).
      - For `createwallet`: `result` MUST be dict with `name: str` (else `'INVALID'`, `'result_shape'`).
      - For `loadwallet`: `result` MUST be dict with `name: str` (else `'INVALID'`, `'result_shape'`).
      - For `unloadwallet`: `result` is `None` or dict (else `'INVALID'`, `'result_shape'`).

### 3.5 Owed `TERMINAL` / `STOP` Precedence & Live-vs-Replay Equivalence (`ledger.py`, `recovery.py`)
- **Frame ordering on `complete()`:** `OUTCOME` → owed `TERMINAL` (if `signing_call` and `(b['state'] != 'OK' or index == 4)`) → owed `STOP` (only if `self.state == 'OPEN'`).
- **Stop precedence when `self.state == 'OPEN'`:**
  1. Payload-write failure (`FS_ERROR`, `STORE_IDENTITY`, `OVERWRITE_ATTEMPT`, `ALLOCATION_MODEL`) — takes precedence over semantic and clock stops.
  2. Semantic signing/preparation stop (owed whenever there was NO payload-write failure, including `size is None` timeout or `size > 262144` oversize!):
     - `signing_call` with `b['state'] == 'INVALID'` → `('SIGNING_CHECK_FAILURE', check_detail, outcome_seq)`
     - `preparation` `signing_call` with `b['state'] in ('ERROR', 'UNRESOLVED')` → `('PREPARATION_FAILURE', b['reason'], outcome_seq)`
     - `mutation` with `b['state'] != 'OK'` → `('PREPARATION_FAILURE', check_detail or b['reason'], outcome_seq)`
     *(When a payload WAS stored `body['name'] is not None`, `pending_stop` also admits `'ALLOCATION_MODEL'` alongside the semantic stop, matching R1b-2a1.)*
  3. Clock stop (`CLOCK_FAILURE`, `TIP_AGE`, `DEADLINE_EXHAUSTED`).
- **Already `STOPPED` store:** `complete()` appends `OUTCOME` (and owed `TERMINAL` for `signing_call`), releases hold, and emits NO second `STOP`.
- **Kill-cut prefixes vs forged journals in `recovery.py`:**
  - A clean interruption prefix ending immediately after `OUTCOME` (with `pending_terminal` or `pending_stop` open) or immediately after `TERMINAL` (with `pending_stop` open) recovers cleanly as `RECOVERED` with `owed_stop` populated in `result` (NOT `INTEGRITY_FAILURE`!).
  - Any *subsequent* non-`RECOVERY` frame that bypasses an owed `TERMINAL` or owed `STOP` (except failed-append `STOP('JOURNAL_FAILURE'|'STORE_IDENTITY')`), or any `STOP` whose `(reason, detail, evidence_ref)` fails to rederive, raises `INTEGRITY_FAILURE`!
- **`after_stop_dispatch`:** on `signing_profile`, unions in `signing_call` and `mutation` intents whose `s < stopped['seq']` and `(s not in outcomes or outcomes[s]['seq'] > stopped['seq'])` (preserving `RC-2` anchor line intact!).

---

## 4. Closed Read-Only Public Queries (`Ledger`, for R1b-2b2)

All 5 new query methods acquire `self.lock`, perform **zero** clock reads, **zero** journal/file writes, **zero** state mutations, and return deep copies (`snapshot(...)`):

1. **`validation_registry_of(slot) -> dict | None`:** returns copy of `self.seals[('validation_registry', slot)][0]` or `None`.
2. **`signing_handoff(slot) -> dict | None`:**
   - Returns `None` if `slot not in SLOTS` or prerequisites missing (`preparation_manifest` for `'preparation'`; slot's `ACCEPT` + accepted funding outcome + source `context_registry` for `SLOTS[1:]`).
   - Closed return dict:
     `{slot, context, wallet, accept_seq, funding_outcome_seq, normalized_psbt_b64, normalized_psbt_sha256, unsigned_tx_sha256, prevouts: [{txid, vout, value_sats, script_hex}, ...], expected_fee_sats, expected_inputs, expected_outputs, max_weight, max_vsize}`.
     (`accept_seq` and `funding_outcome_seq` are `None` for `'preparation'`, integer seqs for validation slots.)
3. **`signing_params_of(call_seq) -> dict | None`:**
   - For a `signing_call` intent `call_seq`, returns the exact `rpc_contract.params_for` dict (`walletprocesspsbt` using bound `normalized_psbt_b64`, `finalizepsbt` using Call 1's signed `psbt`, `decoderawtransaction` / `testmempoolaccept` using Call 2's finalized `hex`), or `None` if unknown/unavailable.
4. **`slot_state(slot) -> dict | None`:**
   - Returns `None` if `slot not in SLOTS`.
   - Closed return dict:
     - `slot`: str
     - `status`: `'UNSTARTED' | 'IN_FLIGHT' | 'INCOMPLETE' | 'SIGNED' | 'SIGNING_FAILED'` (`'INCOMPLETE'` when consumed by a pre-attempt `record_terminal`!)
     - `attempt`: signing intent seq or `None`
     - `terminal`: copy of terminal frame dict or `None`
     - `calls`: list of `{index, method, intent_seq, outcome_seq, state, reason, output_hash, check_detail}` ordered by `index` (`1..4`)
     - `derived`: `None` before Call 2 decodes a valid witness tx; once Call 2 parses a witness tx (even if a later bound/Call-3/Call-4 check fails!), closed dict `{txid, wtxid, size, weight, vsize, fee_sats, realized_rate_num, realized_rate_den, excess_over_1sat_vb, allowed, check_detail}` where `realized_rate_num = fee_sats`, `realized_rate_den = vsize`, `excess_over_1sat_vb = fee_sats - vsize`, `allowed = True | False | None` (populated after Call 4).
5. **`signing_summary() -> dict`:**
   - Closed return dict: `{signing_counter: int, slots: {slot: self.slot_state(slot) for slot in SLOTS}}`.

*(Note: to start call `index > 1` via `begin_signing_call(attempt, index, method, input_hash)`, the runner reads `slot_state(slot)['calls'][0]['output_hash']` for `index == 2` and `slot_state(slot)['calls'][1]['output_hash']` for `index in (3, 4)` — zero private ledger access needed!)*

---

## 5. Verification & Acceptance Criteria (`tests_signing_durable/`)

Run in isolated Python 3.12 (`-s -S -B -P`) across `PYTHONHASHSEED` = `0`, `1`, `20261127`:
1. **`test_derive_signing.py`:** valid signed PSBT & witness tx for all 4 F4 shapes (`1/23`, `1/1`, `1/2`, `16/2`); negative cases covering every `check_detail` (finalized PSBT on Call 1, wrong sighash, 72-byte / non-DER / high-R sig, >107 B witness, Call 1→Call 2 sig/pubkey mismatch, mutated tx structure, fee/prep-output mismatch, weight/vsize over F4 bound, Call 3 `txid`/`hash`/`size`/`weight`/`vsize`/`vin`/`vout`/`txinwitness` mismatch, Call 4 `txid`/`wtxid`/`allowed=False`/`vsize`/`fees.base` mismatch, `0x01` UTXO mismatch, float/bool token rejection).
2. **`test_signing_lifecycle.py`:** end-to-end 4-call signing chains on `SIGNING_PROFILE` for `'preparation'` and all 3 validation slots (`S1-c1`, `S3-c10`, `S4-c1`), verifying `SIGNED`, exact `signing_summary()` metrics, `close()` + `recover() == CLOSED`; `ERROR`/`UNRESOLVED`/`INVALID` paths (including `PREPARATION_FAILURE` on prep signing error/timeout, `SIGNING_CHECK_FAILURE` on `INVALID`, retained `derived` metrics on failed bound check, `INCOMPLETE` pre-attempt terminal in `slot_state`, 4-slot cap enforcement); replay tampering tests (forged `OK`, forged `output_hash`, bypassed `TERMINAL`/`STOP`, mismatched `validation_registry`, wrong `SIGNING_REASONS` outside `SIGNING_PROFILE`) → `INTEGRITY_FAILURE`; payload-write failure & oversize precedence (`name=None` derives from `None`, never `b''`).
3. **`test_mutations_and_gates.py`:** preparation gen-0 gate (`RESTORED` → `READY` → mutations → `signing` → single bound `sendrawtransaction` → confirming `generatetoaddress` → `DONE`) & validation gen 9–11 gates (including 23h tip check, readiness-failure stop + replay, `recheck` identity mismatch, outpoint revalidation); mutation allowlist (`sendrawtransaction` forbidden in `validation`, forbidden before prep `SIGNED`, forbidden twice, forbidden with wrong hash, bad broadcast txid → `PREPARATION_FAILURE`); kill-cut recovery mid-mutation and mid-signing-call (`RECOVERED`, `owed_stop`, `after_stop_dispatch`, `signing_incomplete`); strict query read-only check (0 clock reads, 0 writes, deep copy).
4. **Full regression & invariants:**
   - All existing suites pass across 3 seeds: `tests` (26), `tests_durable` (40), `tests_profile` (21, with 1-line `INVENTORY` update), `tests_quote` (45) + new `tests_signing_durable/`.
   - All **45/45 `tests_profile/seeded_mutations.json` anchors match (`bad=0`)**.
   - Byte budgets satisfied (`derive_signing.py <= 18,000 B`, 5 modified durable files net growth `<= +18,000 B`), AST import check clean on `derive_signing.py`, protected files untouched.
