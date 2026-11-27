# Slice R1b-2b2 Contract — Signing & Preparation Runner (`paper01_signing`)

- **Status:** FINAL (Pair 326 dual contract review completed & all findings folded; ready for implementation).
- **Base commit (pinned):** `db35f6d0e881d4f506e48dad5f0f4ba7081803b1` (Slice R1b-2b1 CLOSED, `bitcoin-village-simulation` `main`).
- **Parent specs:** `spec/o9_prototype_cases.md`, `spec/rpc_allowlist.md`, `spec/isolation_inventory.md`, `runtime/R1B2A2_CONTRACT.md`, `runtime/R1B2B1_CONTRACT.md`.
- **Follow-on slice:** **R2** (real Bitcoin Core v30.3 regtest sandboxed process launcher, HTTP transport, live O9 prototype execution producing real Paper 1 Stage -1a data).
- **Scope philosophy:** Scientific proportionality (Orchestration v5). Focus strictly on scientific validity, determinism/reproducibility, exact interoperability with committed `paper01_durable` (`SIGNING_PROFILE`), `paper01_runtime`, and `paper01_quote`, O9 4-slot signing cap and non-broadcast guarantees, controller/secret blindness, and clean end-to-end orchestration.

---

## 1. Objective & Scope Boundary

Slice **R1b-2b2** implements the offline typed signing & preparation orchestration package **`paper01_signing/`** strictly on top of the **public APIs** of `paper01_durable` (`SIGNING_PROFILE = 'paper01_o9_signing_profile_v1'`), `paper01_runtime`, and `paper01_quote`, plus an in-memory **`tests_signing/`** suite (`mock_core.py` — zero large committed JSON fixture dumps) proving the complete end-to-end lifecycle:

**Preparation (`gen 0`, slot 1) → Seal 8 Frozen Quote Registries → 8-Context Quoting (`QuoteRunner.run_all(close=False)`, `gen 1..8`, 28 dispositions, 13 mechanical accepts) → 3 Validation Signings (`gen 9..11`, slots 2–4, zero broadcast) → Combined Sanitized Report (`paper01_o9_signing_v1`, `scientific_acceptance: {'accepted': True, 'blockers': []}`) → Clean `close()`, `release()`, and `recover()['status'] == 'CLOSED'`.**

### 1.1 Authorized Files & Budgets
Under `/home/jeii/feina/bitcoin-village-simulation/research-instruments/paper01_stage_minus1/runtime/`:
- **New package `paper01_signing/` (≤ 6 modules, combined ≤ 38,000 bytes):**
  1. `__init__.py`: exports `SigningRunner`, `PreparationRunner`, `ValidationRunner`, `SigningRefusal`, `Transport`, `TransportError` (re-exporting `Transport` and `TransportError` from `paper01_quote` so callers share one transport protocol/exception).
  2. `boundary.py`: `SigningRefusal(ValueError)` with closed `.code` in `{'CONFIG', 'STATE', 'TRANSPORT', 'DISCLOSURE', 'STOPPED', 'INTERNAL'}`, 10-key credential validation (`{'preparation', *QUOTE_CONTEXTS, 'validation'}` pairwise-distinct non-empty strings), and fail-closed disclosure scanner for serialized sanitized reports (rejecting all 10 credential strings including JSON-escaped forms, PSBT base64 prefix `cHNidP8`, raw SegWit tx hex `020000000001...`, DER signature blobs, descriptor/xprv/xpub tokens, and forbidden keys such as `psbt`/`raw_tx`/`txinwitness`/`credential`/`credentials` — without falsely flagging legitimate 64-hex `txid`/`wtxid`/`sha256` digests).
  3. `adapter.py`: typed `PREP` and `VALID` one-shot JSON-RPC 2.0 adapter (`SigningAdapter`).
  4. `preparation.py`: `PreparationRunner`.
  5. `validation.py`: `ValidationRunner`.
  6. `report.py`: `SigningRunner` (end-to-end orchestrator facade) and `paper01_o9_signing_v1` verdict/report builder.
- **New test suite `runtime/tests_signing/`:**
  - `__init__.py`
  - `mock_core.py`
  - `test_end_to_end.py`
  - `test_negative_and_blindness.py`
- **Contract & delivery record:**
  - Install this contract verbatim at `runtime/R1B2B2_CONTRACT.md`, write `runtime/R1B2B2_REPORT.md` (with 3-seed verification, byte budgets, measured F4 table, and SHA-256 inventory), append a concise dated entry to `PROGRESS.md`.
- **STRICTLY UNCHANGED / PROTECTED (ZERO EDITS):**
  - `paper01_durable/*`, `paper01_runtime/*`, `paper01_quote/*`
  - `tests/*`, `tests_durable/*`, `tests_profile/*`, `tests_quote/*`, `tests_signing_durable/*`
  - `paper01_static/*` (`observers.py`, `metrics.py`, 25 observer fixtures)
  - All 45 `tests_profile/seeded_mutations.json` anchors remain `bad=0`.

### 1.2 Closed Import & Private-Attribute Boundaries
- **Closed AST import allowlist on `paper01_signing/*.py`:** ONLY `{'base64', 'dataclasses', 'hashlib', 'json', 're', 'threading', 'typing', 'paper01_runtime', 'paper01_durable', 'paper01_quote'}` (plus relative package imports). Zero `open`, `eval`, `exec`, `os`, `io`, `sys`, `pathlib`, `subprocess`, `socket`, `urllib`, `http`, `time`, `datetime`.
- **Zero private ledger access:** `paper01_signing/*.py` MUST NOT access any private `ledger._*` attribute or call `derive_signing.readiness_specs(ledger, ...)` (which calls private `ledger._signing_handoff`). All ledger interaction uses public `Ledger` methods only!

---

## 2. Exact Adapter, Staged Registry & Runner Specifications

### 2.1 Typed `PREP` / `VALID` Adapter (`adapter.py`)
- **Role/method separation:**
  - `PREP` role: only `PREP` methods in `paper01_runtime.rpc_contract.METHODS` (`context='preparation'`).
  - `VALID` role: only `VALID` methods in `paper01_runtime.rpc_contract.METHODS` (`context='validation'`, `proposal_ref=SLOT_REFS[SLOTS.index(slot)]`). **`VALID` NEVER admits `sendrawtransaction`, `generatetoaddress`, `createwallet`, `getnewaddress`, or `createpsbt`!**
- **Pre-dispatch verification (CRITICAL — differs by intent kind!):**
  - Validate full typed call via `rpc_contract.validate_call(context, role, route, method, params, registry, wallet=wallet, proposal_ref=proposal_ref, **binding)` (where `route = '/wallet/' + wallet` iff `rpc_contract.method(method).route_kind == 'wallet'` else `'/'`).
  - **For `kind in ('read', 'mutation')`:** verify `digest(canon(params)) == attempt_body['input_hash']`.
  - **For `kind == 'signing_call'`:** fetch `params = ledger.signing_params_of(call_seq)` and verify binary artifact digest against `attempt_body['input_hash']`:
    - `index in (1, 2)`: `digest(base64.b64decode(params['psbt'], validate=True)) == attempt_body['input_hash']`
    - `index == 3`: `digest(bytes.fromhex(params['hexstring'])) == attempt_body['input_hash']`
    - `index == 4`: `digest(bytes.fromhex(params['rawtxs'][0])) == attempt_body['input_hash']`
- **One-shot dispatch & completion:** build canonical JSON-RPC 2.0 request `canon(request_object(seq, method, params))`; send ONCE outside `ledger.lock` using role credential (`credentials['preparation']` or `credentials['validation']`); record telemetry `(seq, context, role, method, status, kind, sampled)` with zero credentials/payloads; ALWAYS call `ledger.complete(seq, payload=raw_or_None)` in `try/finally` (never retry). On pre-send validation/hash failure, do NOT send, complete with `payload=None`, and raise `SigningRefusal('INTERNAL')`.

### 2.2 Staged `PREP` Registry Progression & `PreparationRunner` (`preparation.py`)
- **Constructor:** `PreparationRunner(ledger, transport, credentials, settings, attest)`
  - `credentials`: validated 10-key dict (uses `credentials['preparation']`).
  - `settings`: dict `{'preparation': dict, 'c10': dict, 'c1': dict}` where `'c10'` and `'c1'` each carry all 12 `paper01_runtime.keys.SETTING_FIELDS` and `'preparation'` is a non-empty dict matching `preparation_config`.
  - `attest(gate_key, generation) -> bytes`: returns canonical `paper01_o9_attestation_v1` bytes (called with `('preparation', 0)`).
  - Exposes `recheck(gate_key='preparation')` calling `ledger.recheck('preparation', attest('preparation', 0))` (translating identity/attestation failures to `SigningRefusal('CONFIG')` / `'STOPPED'`).
- **Exact preparation sequence & progressive in-memory `PREP` `Registry`:**
  1. Seal `('preparation_config', 'preparation')` with `{'effective_settings': settings['preparation']}`.
  2. Call `ledger.gate_restore('preparation', attest('preparation', 0))`.
  3. Initialize staged in-memory `prep_reg = {'context': 'preparation', 'outpoints': [], 'addresses': [], 'history': [], 'tip': {'height': 0, 'hash': GENESIS}, 'mining_counts': [101, 1]}`.
  4. Execute the 6 ordered readiness reads via `begin_read('preparation', None, m, digest(canon(params)))`: `getnetworkinfo`, `getblockchaininfo`, `getblockhash(0)`, `getindexinfo('txindex')`, `getmempoolinfo`, `listwallets`. Call `ledger.gate_ready('preparation', reads, None)`. Record `prep_ready_seq` (the `GATE('preparation', to='READY')` seq).
  5. Create the 5 wallets in order `('technical', 'S1', 'S2', 'S3', 'S4')` via `begin_mutation('preparation', None, 'createwallet', ...)`.
  6. Issue all 36 P2WPKH addresses in deterministic order via `begin_mutation('preparation', None, 'getnewaddress', ...)` (pre-declaring each `{'issuance_id': label}` in `prep_reg['addresses']` before calling `validate_call`) and verify each via `begin_read('preparation', None, 'getaddressinfo', ...)` on its actual issuing wallet (registering `{'issuance_id': label, 'address': addr, 'owner': wallet, 'purpose': purpose}` before `getaddressinfo`; verifying `ismine is True`, `solvable is True`, `iswatchonly is False`, and `scriptPubKey` P2WPKH `0014`+40 hex):
     - `technical` (8): `TECH_MINE` (`purpose='technical'`), `TECHNICAL_CHANGE` (`purpose='technical'`), plus 6 recipient addresses `RECIP_I1`, `RECIP_I2`, `RECIP_I3_BELOW`, `RECIP_I3_AT`, `RECIP_I3_ABOVE`, `RECIP_I4` (`owner='technical'` during prep `getaddressinfo`, projected to `owner='external', purpose='recipient'` when freezing quote registries!).
     - `S1` (5): `S1_A1..S1_A4`, `S1_I1_CHG`
     - `S2` (2): `S2_A1`, `S2_I2_CHG`
     - `S3` (4): `S3_A1`, `S3_I3_BELOW_CHG`, `S3_I3_AT_CHG`, `S3_I3_ABOVE_CHG`
     - `S4` (17): `S4_A01..S4_A16`, `S4_I4_CHG`
  7. Mine 101 initial blocks via `begin_mutation('preparation', None, 'generatetoaddress', ...)` with `wallet='technical'` (root-routed yet bound to `wallet='technical'`!), `nblocks=101`, `address=TECH_MINE`. Capture `blockhash_1 = result[0]`.
  8. Update `prep_reg['tip'] = {'height': 1, 'hash': blockhash_1}`. Run `getblockhash(height=1)` (verify `== blockhash_1`) and `getblock(blockhash=blockhash_1, verbosity=2)` (parse returned JSON directly in runner — do NOT call `ledger.read_status_of` on `getblock`!) to extract `coinbase_txid = block1['tx'][0]['txid']`.
  9. Register coinbase outpoint `{'txid': coinbase_txid, 'vout': 0, 'coinbase': True}` in `prep_reg['outpoints']`, then execute retained `begin_read('preparation', None, 'gettxout', ...)` on `(coinbase_txid, 0, include_mempool=True)` verifying `confirmations >= 100`, `value == 5_000_000_000`, and `scriptPubKey.hex == TECH_MINE_script`. (This binds `derive_signing.preparation_prevout` for Call 1 `0x01` witness UTXO!)
  10. Call `begin_mutation('preparation', None, 'createpsbt', ...)` (outputs in exact `rpc_contract` template order `S1_A1..S4_A16`, `TECHNICAL_CHANGE`), normalize returned PSBT via `psbt.normalize`, and seal:
      - `('preparation_psbt', 'preparation')` with `{'normalized_psbt_sha256': norm.normalized_psbt_sha256}`
      - `('preparation_manifest', 'preparation')` with `{coinbase_txid, coinbase_vout: 0, coinbase_value_sats: 5_000_000_000, expected_fee_sats: 1000, output_scripts: [23 verified scripts], createpsbt_attempt: createpsbt_intent_seq, normalized_psbt_b64: norm.psbt_b64, normalized_psbt_sha256: norm.normalized_psbt_sha256}`.
  11. Execute signing slot 1 (`'preparation'`): `attempt = ledger.begin_signing('preparation', norm.normalized_psbt_sha256)`, then 4 sequential calls (`walletprocesspsbt` on `/wallet/technical`, `finalizepsbt`, `decoderawtransaction`, `testmempoolaccept`) chained via `ledger.slot_state('preparation')['calls'][i-1]['output_hash']` and dispatched using `ledger.signing_params_of(call_seq)`. Require `slot_state('preparation')['status'] == 'SIGNED'`.
  12. Obtain Call 2's verified raw tx hex via public `ledger.signing_params_of(call3_seq)['hexstring']`. Broadcast ONCE via `begin_mutation('preparation', None, 'sendrawtransaction', ...)` (`maxfeerate='0.00100000'`, `maxburnamount='0.00000000'`).
  13. Mine 1 confirming block via `begin_mutation('preparation', None, 'generatetoaddress', ...)` (`wallet='technical'`, `nblocks=1`, `address=TECH_MINE`), capturing `blockhash_102 = result[0]`.
  14. Update `prep_reg['tip'] = {'height': 102, 'hash': blockhash_102}` and `prep_reg['history'] = [{'txid': prep_txid, 'blockhash': blockhash_102, 'height': 102}]`. Run `getblockhash(102)`, `getblock(blockhash_102, verbosity=2)` (extracting `tip_time = derive.scalar(block102['time'], int)` >= 1), and `getrawtransaction(txid=prep_txid, verbosity=2, blockhash=blockhash_102)` verifying `confirmations >= 1` and `blockhash == blockhash_102`!
  15. Unload all 5 wallets via `begin_mutation('preparation', None, 'unloadwallet', ...)`, then call `ledger.gate_done('preparation', None)`.
  16. **Fail-closed preparation reads:** Any non-`OK` or semantically mismatched preparation read immediately raises `SigningRefusal('STATE' | 'TRANSPORT')` without advancing to `createpsbt`/`sendrawtransaction`/`gate_done`!
  17. Return `{context_registries: {ctx: {'registry': reg, 'tip_time': tip_time} for ctx in QUOTE_CONTEXTS}, accounted_preparation_reads: [exact ordered list of post-READY OK preparation read seqs]}` where each frozen `reg` pins the exact O9 state outpoints (logical `u1..u4` for S1, `u1` for S2/S3, `u01..u16` for S4, confirmed at `prep_txid` vouts `0..21`), intents (`I1`, `I2`, `I3-below/at/above`, `I4` with exact amounts/positions/recipient/change), `owner='external'` on recipients, `wallet_flags` (`descriptors=True, private_keys_enabled=True, avoid_reuse=False, external_signer=False`), `mempool_size=0`, `history=[{'txid': prep_txid, 'blockhash': blockhash_102, 'height': 102}]`, and `effective_settings=settings['c10' if ctx.endswith('-c10') else 'c1']`.

### 2.3 `ValidationRunner` (`validation.py`)
- **Constructor:** `ValidationRunner(ledger, transport, credentials, attest, prepare_clone=None)`
  - `attest(slot, generation) -> bytes`: called with `(slot, 9|10|11)` returning canonical `paper01_o9_attestation_v1` bytes carrying `context='validation'` and slot-specific `settings_sha256`.
  - Optional `prepare_clone(slot) -> None`: optional callback invoked before restoring each validation clone (e.g. for mock/live clone switching).
  - Exposes `recheck(slot)` calling `ledger.recheck(slot, attest(slot, 8 + SLOTS.index(slot)))`.
- **Exact validation sequence (`SLOTS[1:]` in order):**
  1. Check `ledger.live_snapshot()['state'] == 'OPEN'` before each slot; if `STOPPED`, exit the outer loop cleanly without calling `record_terminal` or `gate_restore` on remaining slots.
  2. Look up `ref = SLOT_REFS[SLOTS.index(slot)]` (`source_context = ref['context']`). Read `handoff = ledger.signing_handoff(slot)`.
  3. If `handoff is None`: determine reason (`'proposal_failed'` if source template has a non-`PROPOSAL` disposition via `ledger.disposition_of(...)`, else `'proposal_missing'`) and call `ledger.record_terminal(slot, 'INCOMPLETE', reason)` (NEVER substitute another proposal!), then `continue` to next slot.
  4. Build `validation_registry` from `src = ledger.registry_of(source_context)`: copy `src['registry']` with `context='validation'` and keep identical `tip_time = src['tip_time']`; seal `('validation_registry', slot)`.
  5. If `prepare_clone` provided, call `prepare_clone(slot)`. Call `ledger.gate_restore(slot, attest(slot, 8 + SLOTS.index(slot)))`.
  6. Load target wallet via `begin_mutation('validation', slot, 'loadwallet', ...)` with `proposal_ref=ref`.
  7. Execute the exact `8 + len(handoff['prevouts'])` ordered readiness + outpoint-revalidation reads (`context='validation'`, `slot=slot`, `proposal_ref=ref`, building specs directly from public `handoff['prevouts']` — NOT calling `derive_signing.readiness_specs`!): `getnetworkinfo`, `getblockchaininfo`, `getblockhash(0)`, `getindexinfo('txindex')`, `getmempoolinfo`, `listwallets`, `getwalletinfo`, `listlockunspent`, plus `gettxout(txid, vout, include_mempool=True)` per prevout in handoff order. Call `ledger.gate_ready(slot, reads, None)`.
  8. Execute signing slot: `attempt = ledger.begin_signing(slot, handoff['normalized_psbt_sha256'])`, then inner loop `index = 1..4`:
     - `input_hash = handoff['normalized_psbt_sha256']` if `index == 1` else `ledger.slot_state(slot)['calls'][0 if index == 2 else 1]['output_hash']`
     - `call_seq = ledger.begin_signing_call(attempt, index, CALL_METHODS[index - 1], input_hash)`
     - Dispatch via `SigningAdapter` (`role='VALID'`, `context='validation'`, `wallet=handoff['wallet']`, `proposal_ref=ref`)
     - Check `ledger.outcome_of(call_seq)['state']`: if `!= 'OK'`, **break inner 4-call loop immediately**!
  9. After inner loop: refresh `ledger.live_snapshot()['state']`. If still `'OPEN'` (e.g. `SIGNED`, or `ERROR`/`UNRESOLVED` which leaves store `OPEN` with `SIGNING_FAILED`), unload target wallet via `begin_mutation('validation', slot, 'unloadwallet', ...)` (`proposal_ref=ref`) and call `ledger.gate_done(slot, None)`. If `'STOPPED'` (e.g. `INVALID` → `SIGNING_CHECK_FAILURE`), exit outer loop cleanly!

### 2.4 `SigningRunner` & Combined Sanitized Report (`report.py`)
- **Constructor:** `SigningRunner(ledger, transport, credentials, settings, attest, prepare_quote=None, prepare_clone=None)`
  - Validates `credentials` (10 pairwise-distinct non-empty strings) and `settings` (`{'preparation', 'c10', 'c1'}`) up front (raising `SigningRefusal('CONFIG')` on invalid config).
- **`run_all(close=True) -> dict`:**
  1. Runs `PreparationRunner.run()` (catching `SigningRefusal`/`Refused` cleanly; if preparation fails, records `'preparation_not_done'` / `'quote_phase_not_run'` / `'undisposed_identities'` and skips quoting & validation).
  2. On clean preparation: seals all 8 frozen `('context_registry', ctx)` payloads into `ledger`, optionally calls `prepare_quote(ctx)` before quoting (or per-context wrapper), constructs `QuoteRunner(ledger, transport, quote_credentials, quote_attest)` and executes `quote_report = quote_runner.run_all(close=False)`.
  3. On `ledger.live_snapshot()['state'] == 'OPEN'`, executes `ValidationRunner.run()`.
  4. Builds closed **`paper01_o9_signing_v1`** report dict:
     - Top-level closed keys:
       `tag` (`'paper01_o9_signing_v1'`), `evidence_kind` (`'mock_offline_signing_e2e'`), `persisted` (`bool`), `store_state` (`str`), `stop` (`list | None`), `stop_note` (`str | None` — explains durable `'PREPARATION_FAILURE'` label if a validation wallet mutation caused stop), `gates` (`list`), `quote_coverage` (`dict | None` — sanitized quote coverage summary), `signing_counter` (`int`), `slots` (`list` of 4 ordered dicts `{slot, status, attempt, check_detail, derived}` where `check_detail` is the first non-`None` check detail from `calls` or `derived`, and `derived` is `None` before Call 2 measures), `ledger_unreferenced_reads` (`list[int]` — verbatim raw ledger list), `accounted_preparation_reads` (`list[int]`), `unexpected_unreferenced_reads` (`list[int]`), `after_stop_dispatch` (`list[int] | 'unknown'`), `telemetry` (`list`), `scientific_acceptance` (`{'accepted': bool, 'blockers': list[str]}`).
  5. **Accounted preparation reads rule (keeps `paper01_durable` & `paper01_quote` 100% protected!):**
     - Independently verify every `seq` in `accounted_preparation_reads` via `ledger.attempt_of(seq)` and `ledger.outcome_of(seq)`: MUST have `context == 'preparation'`, `kind == 'read'`, `method in ('getaddressinfo', 'getblockhash', 'getblock', 'gettxout', 'getrawtransaction')`, `seq > prep_ready_seq`, and `outcome['state'] == 'OK'`.
     - `unexpected_unreferenced_reads = sorted(set(snap['unreferenced_reads']) - set(verified_accounted))`.
  6. **Combined `scientific_acceptance` blockers:**
     - If `quote_report is not None`: start with `set(quote_report['scientific_acceptance']['blockers']) - {'signing_checks_not_implemented'}`; drop `'unreferenced_reads'` ONLY if every seq in `quote_report['unreferenced_reads']` is in `verified_accounted`. Also check all 8 `QUOTE_CONTEXTS` gates reached `'DONE'` (else add `'quote_gate_not_done'`).
     - If `quote_report is None`: add `'quote_phase_not_run'` and `'undisposed_identities'`.
     - Add: `'preparation_not_done'` (gate `'preparation'` != `'DONE'`), `'signing_slot_incomplete'` (any of 4 `SLOTS` status != `'SIGNED'`), `'signing_check_failed'` (any slot status == `'SIGNING_FAILED'` or non-`None` `check_detail`), `'signing_counter_mismatch'` (`signing_counter != 4`), `'validation_gate_not_done'` (any gate in `SLOTS[1:]` != `'DONE'`), `'store_stopped'` (`state == 'STOPPED'` or `stop` or `owed_stop`), `'unreferenced_reads'` (`bool(unexpected_unreferenced_reads)`), `'after_stop_dispatch'` (non-empty or `'unknown'`), plus any run-level `'disclosure'`, `'report_not_persisted'`, `'internal'`, `'config_or_attestation'`, `'close_failed'`.
     - `accepted = (len(blockers) == 0)`.
  7. **Disclosure check, persistence & close/release handoff:**
     - Encode `raw_report = enc('paper01_o9_signing_v1', report)` and run `boundary.check_report(raw_report, credentials.values())`. If disclosure trips: do **NOT** call `write_sanitized`, record `'disclosure'` + `persisted=False`, and raise `SigningRefusal('DISCLOSURE')`!
     - Otherwise attempt `ledger.write_sanitized(raw_report)` (guaranteed `<= 262,144` B; note a clean run creates **two** `sanitized/s-<seq>.json` files — quote coverage + combined signing report — both journaled in `manifest.json` with 0 orphans!). On write refusal, refresh snapshot, set `persisted=False`, add `'report_not_persisted'`.
     - If `close and clean and snap['state'] == 'OPEN'`: call `ledger.close()` (if close fails, add `'close_failed'`).
     - **Caller owns `ledger.release()`** (callers call `ledger.release()` after `run_all()` returns and before calling `recover(path)` so `LOCK_BUSY` is never hit; document this cleanly!).

---

## 3. In-Memory `mock_core.py` & Verification Suite (`tests_signing/`)

- **`tests_signing/mock_core.py`:** deterministic stateful in-memory Bitcoin Core v30.3 regtest mock:
  - Enforces per-role RPC allowlists (`PREP`/`QUOTE`/`VALID`) and per-context clone isolation (`'preparation'` mutates 0→102 and unloads all 5 wallets; each `QUOTE_CONTEXTS` sees the frozen height-102 clone with its target state wallet loaded; `'validation'` sees a disposable height-102 clone starting with `listwallets=[]`).
  - Thread-safe for `QuoteRunner`'s S4 two-thread concurrent barrier (`D` + `X_all`), returns exact Decimal BTC numbers (`exponent >= -8`) and well-formed JSON-RPC error (`code=-4`, `message='Insufficient funds'`) for `X_short`.
  - Produces real valid P2WPKH `0014`+20B scripts, canonical PSBT v0 responses, and deterministic valid low-R/low-S DER P2WPKH signatures (`71` B including `0x01`, `107` B witness stack, exact F4 measurements `(3165/792/1000, 437/110/110, 561/141/141, 4626/1157/1157)`).
- **`tests_signing/test_end_to_end.py`:**
  - Full end-to-end run via `SigningRunner.run_all()` → `ledger.release()` → `recover(path)`:
    - `report['persisted'] is True`, `report['scientific_acceptance'] == {'accepted': True, 'blockers': []}`
    - Exact 4 F4 slot measurements `(3165/792/1000, 437/110/110, 561/141/141, 4626/1157/1157)`
    - 28 quote dispositions, 13 mechanical accepts, 4 `SIGNED` slots, `signing_counter == 4`, 0 broadcast calls on `VALID`
    - 2 sanitized files in `sanitized/` both listed in `manifest.json` (`<= 262,144` B), zero credential canaries
    - `recovered['status'] == 'CLOSED'`, `recovered['result']['orphans'] == []`, `recovered['result']['unreferenced_reads'] == report['accounted_preparation_reads']`, `report['unexpected_unreferenced_reads'] == []`.
- **`tests_signing/test_negative_and_blindness.py`:**
  - Missing prerequisite quote accept → `INCOMPLETE` (no substitution) + `'signing_slot_incomplete'` blocker
  - `testmempoolaccept` `allowed=False` → `SIGNING_CHECK_FAILURE` + `'signing_check_failed'` with retained `derived` measurements
  - Oversized witness (`72`-byte sig) → `SIGNING_CHECK_FAILURE` (`witness_encoding`, `derived is None`) AND Call-3 reported weight/vsize mismatch → `SIGNING_CHECK_FAILURE` with retained `derived` measurements!
  - `VALID` forbidden method (`sendrawtransaction` / `generatetoaddress`) refused before send
  - Transport error/timeout during preparation (`PREPARATION_FAILURE`) and during validation (`SIGNING_FAILED` / `call_unresolved`, store stays `OPEN`, gate finishes `DONE`, remaining slots still execute!)
  - `recheck` identity failure (`IDENTITY_MISMATCH`) on preparation and validation
  - Disclosure scanner rejects credential canary / PSBT base64 (`cHNidP8`) / raw witness hex before `write_sanitized` and raises `SigningRefusal('DISCLOSURE')`
  - Write failure sets `persisted=False` and `'report_not_persisted'`
  - Automated AST check verifying closed import allowlist + zero `ledger._*` private attribute access across all `paper01_signing/*.py`!

---

## 4. Verification & Acceptance Criteria
- Isolated Python 3.12 (`-s -S -B -P`) across `PYTHONHASHSEED` = `0`, `1`, `20261127`: all 6 suites pass (`tests` 26, `tests_durable` 40, `tests_profile` 21, `tests_quote` 45, `tests_signing_durable` 33, `tests_signing`).
- `paper01_signing/` ≤ 38,000 B (≤ 6 modules), AST import & zero-private-access check clean, 45/45 mutation anchors `bad=0`, protected files untouched.
