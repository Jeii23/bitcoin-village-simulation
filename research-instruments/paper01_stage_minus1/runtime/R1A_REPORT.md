# R1a report: slice R1a of the O9 runtime, repaired result

## 1. Purpose and limits

Section 1 of R1A_CONTRACT.md, quoted in full:

> R1a builds, in Python 3.12 standard library, only stateless functions: closed enumerations, the RPC contract with its envelope and response parser, proposal keys, PSBT normalization, exact-set eligibility, validation of funded proposals, and the request and signing templates. R1a keeps no state between calls and writes nothing to disk.
>
> The split of the O16 point 5 runtime into parts is operator decision D-262-1 A. Later parts, each with its own authorization: R1b, adapters, durable cache and crash model, journal, counters, evidence budget, deadlines, stop controller, private and controller-facing views; R2, launcher, supervisor, isolation, HTTP transport, credentials, attestation. Not R1a either: file-system path checks, real signing, the O9 suites that need Core, observer integration.
>
> R1a supports no isolation claim and no claim about Core's behaviour. The constants of C7 are static predictions from the specification: if real Core differs, execution reports a retained mismatch. R1a trusts its registry input; a later slice verifies the seal. PSBT and RAW_TX strings get shape checks only here; their binding to a proposal is in R1b. UNKNOWN_SURPLUS and "retained D" have their consumer in R1b.

## 2. Modules and components

Paths below are relative to research-instruments/paper01_stage_minus1/runtime/. This O44 repair changes only Rules.check_module_state and Rules.test_x6_ast_controls in tests/test_rules.py; package, contract, vector and other test bytes are preserved.

| Module | Component implemented |
| --- | --- |
| paper01_runtime/__init__.py | Package scope declaration; no initialization work. |
| paper01_runtime/records.py | Shared Refusal, Registry snapshot, required-field lookup, exact outpoint validation, bounded sats/BTC conversion and closed registry schema. |
| paper01_runtime/inventory.py | C1: ten contexts, role sets, wallet sets and wallet refusal. |
| paper01_runtime/rpc_contract.py | C2: 27 literal method templates and routes, five whitelist lines, slot provenance, registry binding, funding request construction and recursive exact-shape validation. |
| paper01_runtime/envelope.py | C3: single request object, strict UTF-8/JSON response parser, integer-token id binding, exact bounded fee conversion and conservative funding classification. |
| paper01_runtime/keys.py | C4: canonical domain-separated encoding; projected state, selection and construction records; identity-derived submitted sets; literal namespace lookup. |
| paper01_runtime/psbt.py | C5: strict v0 PSBT decoding, recognized-value validation, complete previous-transaction decoding, lossless canonical normalization, index mapping, hashes and closed D/exact comparison. |
| paper01_runtime/eligibility.py | C6: fifteen ordered eligibility checks and missing/duplicate-observation handling from supplied records. |
| paper01_runtime/funded.py | C7: thirteen ordered funded-proposal checks, original input-count binding, static size/fee/change arithmetic and named modeled-size fields. |
| paper01_runtime/catalogue.py | C8: 28 prospective funding templates, retained-D binding and materialization, exact-set membership and four signing slots. |
| tests/__init__.py | Test package declaration outside frozen discovery. |
| tests/helpers.py | Pinned-vector loading, copy-and-patch fixtures, independent binary decoder and effective-settings fixtures. |
| tests/test_rules.py | T1 specification parsing, C1, T2 mutation/envelope tests, T3 keys, C2 context binding, C6 missing structures, C7 conservation, T8 AST checks and X6 AST controls. |
| tests/test_vectors.py | T4 normalization/comparison, T5 eligibility, T6 funded validation, T7 identities/dependencies/binding/signing, covering all installed vectors and passing refusal controls. |
| tests/test_repairs.py | X1–X6 regression pairs, recognized PSBT values, literal request expectations and independent key field lists. |

## 3. Closed names and mappings

The implementation uses the vector names directly for C6, C7 and compare_d_exact. No alias translation is needed. These tables document the closed names and their meaning.

| Context | Roles | Wallet set |
| --- | --- | --- |
| preparation | PREP, LIFE | technical, S1, S2, S3, S4 |
| S1-c10 | QUOTE, LIFE | S1 |
| S1-c1 | QUOTE, LIFE | S1 |
| S2-c10 | QUOTE, LIFE | S2 |
| S2-c1 | QUOTE, LIFE | S2 |
| S3-c10 | QUOTE, LIFE | S3 |
| S3-c1 | QUOTE, LIFE | S3 |
| S4-c10 | QUOTE, LIFE | S4 |
| S4-c1 | QUOTE, LIFE | S4 |
| validation | VALID, LIFE | The single wallet returned by slot_for for the supplied proposal reference. |

| Role | Whitelist user | Method count |
| --- | --- | --- |
| PREP | paper01_preparer | 24 |
| QUOTE | paper01_quoter | 17 |
| VALID | paper01_validator | 20 |
| LIFE | paper01_lifecycle | 5 |

| Closed catalogue name | Representation and binding |
| --- | --- |
| D | mode automatic, submitted_set None in the template; empty derived construction set. |
| X_D | mode exact, submitted_set 'X_D' until bind_exact_d supplies a canonical tuple of registered logical names; construction refuses an unbound reference. |
| X_all | S4 mode exact, literal u01 through u16; equal bound X_D identities coalesce. |
| X_short | S4 mode exact, literal tuple ('u01',). |
| I1 | S1 intent, both settings. |
| I2 | S2 intent, both settings. |
| I3-below, I3-at, I3-above | S3 intents, both settings. |
| I4 | S4 intent, both settings. |

| Signing slot name | Proposal reference | Validation wallet |
| --- | --- | --- |
| preparation | kind preparation | technical |
| S1-c1 D no-change | context S1-c1, intent I1, mode automatic | S1 |
| S3-c10 I3-at D | context S3-c10, intent I3-at, mode automatic | S3 |
| S4-c1 X_all | context S4-c1, intent I4, mode exact, set u01 through u16 | S4 |

| Key record | Domain tag |
| --- | --- |
| state | paper01_o9_state_v1 |
| selection | paper01_o9_selection_v1 |
| construction | paper01_o9_construction_v1 |

Lookup kinds are selection and construction; their only namespace is paper01_o9_prototype_v1. The namespace appears in neither record's encoding. Registered owners are technical, S1, S2, S3, S4 and external; purposes are technical, state_receipt, recipient and change. Route kinds are root and wallet. Request amounts use eight-decimal strings, rates integer sat/kvB, and internal amounts integer sats.

| C6 name, in priority order | Check |
| --- | --- |
| registered_outpoint | Every submitted outpoint is in the registry. |
| ownership | Registered script has the wallet owner and observation ismine is true. |
| signing_capable | Descriptor/private-key flags are true and external_signer is false. |
| unspent | gettxout_present is true. |
| value_matches_history | Observed integer value equals the registry value. |
| script_matches_history | Observed script equals the registry script. |
| coinbase_maturity | Non-coinbase, or depth at least 101 for coinbase. |
| confirmations_range | Integer confirmations from 1 through 9999999. |
| safe | Registry safe is true. |
| solvable | Registry and observation solvable are true. |
| not_locked | Registry locked is false. |
| not_reserved | Registry reserved is false. |
| no_duplicate | Submitted outpoints are distinct. |
| canonical_order | Submitted order is lowercase display txid, numeric vout. |
| complete_set | Submitted and declared sets are equal. |

| C7 name, in priority order | Check |
| --- | --- |
| input_count | original_input_count is an exact integer equal to decoded n. |
| input_set | Mode is known, inputs are registered, and exact inputs equal the submitted set. |
| recipient | Exactly one registered recipient output with the keyed amount. |
| change_position | Reported position agrees with output count and keyed position. |
| change_script | Change script is the registered destination at its keyed position. |
| extra_output | There are one or two outputs. |
| version | Transaction version is 2. |
| locktime | Locktime is 0. |
| sequence | Every sequence is 4294967294. |
| conservation | Registry input total minus output total is nonnegative. |
| reported_fee | Reported integer fee equals that difference. |
| negative_excess | Selection excess is nonnegative. |
| unknown_surplus | Change branch, fee and change amount agree with the static model. |

| compare_d_exact field | Classification |
| --- | --- |
| selected_set | structural |
| outputs | structural |
| change_position | structural |
| fee | structural |
| version | structural |
| locktime | structural |
| sequence | structural |
| unsigned_bytes | structural |
| metadata | metadata |
| modeled_size | structural |

| Result family | Closed statuses |
| --- | --- |
| Funding | PROPOSAL, FAILURE, UNRESOLVED; the conclusive FAILURE table is empty. |
| Eligibility | ELIGIBLE, REFUSED, UNRESOLVED_VALIDATION; duplicate observations give UNRESOLVED_VALIDATION. |
| D binding | INCOMPLETE, BOUND, BOUND_SAME_AS_X_ALL; malformed/outside-catalogue sets raise Refusal. |

## 4. Tests in this repair run (O44)

The fixed STEP 3 script was run by path after SHA-256 verification: run_tests.py, SHA-256 24bfb392d90220c0451f85923bab8ebab2380b7303c78506ffe11fb21343254d. It used the contract's isolated Python 3.12 command, with no registered instrument command or paper01_static import. Its summary lines are quoted verbatim:

```text
INFO recorded random seed 3592370238
INFO seed 0: exit 0; output SHA-256 18cbb105ea21a7adfae5658cc9cab30c04770a457f17a29c470aeca74b88c31d; 31 lines
OK   seed 0: exit 0, Ran 26 tests, last line exactly OK (no skips, no expected failures)
OK   seed 0: 26 test ids and 26 '... ok' lines for 26 tests
INFO seed 1: exit 0; output SHA-256 e7a308ffb4a99f992522562ba86597609a63dd23c2ccbf42631f7a278fc7fc24; 31 lines
OK   seed 1: exit 0, Ran 26 tests, last line exactly OK (no skips, no expected failures)
OK   seed 1: 26 test ids and 26 '... ok' lines for 26 tests
INFO seed 3592370238: exit 0; output SHA-256 056023b20af0286a92dc51f2043e9db0c8b3f1ebe5de33e3547b1fa6431e60bc; 31 lines
OK   seed 3592370238: exit 0, Ran 26 tests, last line exactly OK (no skips, no expected failures)
OK   seed 3592370238: 26 test ids and 26 '... ok' lines for 26 tests
OK   same test count for every seed [26, 26, 26]
OK   same test ids for every seed
OK   the test runs changed no file or directory under the runtime directory and no research-instruments status entry
RUN_TESTS PASS (0 failures of 11 checks; tests per seed: 26; seeds: 0 1 3592370238)
```

STEP 0 passed 376 checks against the delivered O43 state. STEP 1 passed 37 checks and wrote only the O44 insertion into PROGRESS.md. STEP 4 passed 280 checks: unmodified temporary control 26 tests, 72 of 72 seeded defects caught. The fixed script's seeded-defect section has 72 rows, 86581 bytes and SHA-256 272aa9de525b5148104995009345abecf386b65e65317a2db843b84174f33c0c. The standalone clean-/tmp checks after STEPS 3 and 4 passed, as did STEP 0's embedded check. STEP 6 final outputs and packaging evidence belong in the final developer message, after the report and progress entry are immutable; complete fixed-script outputs are extracted by the orchestrator from the protected developer log.

<!-- seeded-defects begin: written by the fixed script seeded_defects.py; do not edit -->
## 5. Seeded-defect table

Produced by the fixed script seeded_defects.py on a temporary copy of research-instruments/paper01_stage_minus1/runtime and research-instruments/paper01_stage_minus1/spec (shown as <tmp>). Control: the unmodified copy passed with 26 tests. For each row one line of a copy of a package module was changed, the test command was run on the copy, and the line was restored before the next row. 72 of 72 seeded defects were caught.

Test command (cwd <tmp>): `env -i PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 python3.12 -s -S -B -P -m unittest discover -v -s <tmp>/research-instruments/paper01_stage_minus1/runtime/tests -t <tmp>/research-instruments/paper01_stage_minus1/runtime`

| # | Rule | Seeded defect | File:line | Failing tests |
| --- | --- | --- | --- | --- |
| 1 | C1 | a wallet name outside the context's wallet set is accepted | paper01_runtime/inventory.py:25 | `test_c1 (tests.test_rules.Rules.test_c1)` |
| 2 | C2-a | one non-slot template leaf is not compared with its literal | paper01_runtime/rpc_contract.py:78 | `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getblockhash', leaf=('height',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getblock', leaf=('blockhash',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getblock', leaf=('verbosity',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getindexinfo', leaf=('index_name',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createwallet', leaf=('wallet_name',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createwallet', leaf=('disable_private_keys',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createwallet', leaf=('blank',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createwallet', leaf=('avoid_reuse',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createwallet', leaf=('descriptors',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createwallet', leaf=('load_on_startup',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createwallet', leaf=('external_signer',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='loadwallet', leaf=('filename',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='loadwallet', leaf=('load_on_startup',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='unloadwallet', leaf=('wallet_name',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='unloadwallet', leaf=('load_on_startup',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getnewaddress', leaf=('label',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getnewaddress', leaf=('address_type',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getaddressinfo', leaf=('address',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='listunspent', leaf=('minconf',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='listunspent', leaf=('maxconf',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='listunspent', leaf=('include_unsafe',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='gettxout', leaf=('txid',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='gettxout', leaf=('n',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='gettxout', leaf=('include_mempool',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getrawtransaction', leaf=('txid',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getrawtransaction', leaf=('verbosity',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getrawtransaction', leaf=('blockhash',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('inputs', 0, 'txid'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('inputs', 0, 'vout'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('inputs', 0, 'sequence'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 0, 'issued-S1_A1'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 1, 'issued-S1_A2'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 2, 'issued-S1_A3'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 3, 'issued-S1_A4'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 4, 'issued-S2_A1'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 5, 'issued-S3_A1'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 6, 'issued-S4_A01'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 7, 'issued-S4_A02'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 8, 'issued-S4_A03'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 9, 'issued-S4_A04'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 10, 'issued-S4_A05'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 11, 'issued-S4_A06'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 12, 'issued-S4_A07'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 13, 'issued-S4_A08'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 14, 'issued-S4_A09'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 15, 'issued-S4_A10'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 16, 'issued-S4_A11'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 17, 'issued-S4_A12'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 18, 'issued-S4_A13'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 19, 'issued-S4_A14'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 20, 'issued-S4_A15'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 21, 'issued-S4_A16'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('outputs', 22, 'issued-TECHNICAL_CHANGE'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('locktime',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('replaceable',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', leaf=('version',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('outputs', 0, 'bcrt1q5pny08se7j50x0vh7nue56eq38nuxdf8lu0tyc'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('locktime',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'add_inputs'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'include_unsafe'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'minconf'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'maxconf'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'changeAddress'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'changePosition'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'lockUnspents'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'fee_rate'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'max_tx_weight'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'replaceable'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('bip32derivs',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('version',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('inputs', 0, 'txid'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('inputs', 0, 'vout'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('inputs', 0, 'sequence'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('outputs', 0, 'bcrt1q5pny08se7j50x0vh7nue56eq38nuxdf8lu0tyc'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('locktime',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'add_inputs'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'include_unsafe'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'minconf'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'maxconf'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'changeAddress'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'changePosition'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'lockUnspents'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'fee_rate'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'max_tx_weight'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('options', 'replaceable'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('bip32derivs',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', leaf=('version',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='decodepsbt', leaf=('psbt',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletprocesspsbt', leaf=('psbt',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletprocesspsbt', leaf=('sign',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletprocesspsbt', leaf=('sighashtype',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletprocesspsbt', leaf=('bip32derivs',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletprocesspsbt', leaf=('finalize',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='finalizepsbt', leaf=('psbt',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='finalizepsbt', leaf=('extract',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='decoderawtransaction', leaf=('hexstring',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='decoderawtransaction', leaf=('iswitness',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='testmempoolaccept', leaf=('rawtxs', 0))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='testmempoolaccept', leaf=('maxfeerate',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='sendrawtransaction', leaf=('hexstring',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='sendrawtransaction', leaf=('maxfeerate',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='sendrawtransaction', leaf=('maxburnamount',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='generatetoaddress', leaf=('nblocks',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='generatetoaddress', leaf=('address',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='generatetoaddress', leaf=('maxtries',))` |
| 3 | C2-b | a key inserted into a template container is accepted | paper01_runtime/rpc_contract.py:69 | `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getnetworkinfo', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getblockchaininfo', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getblockhash', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getblock', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getindexinfo', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getmempoolinfo', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='listwallets', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createwallet', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='loadwallet', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='unloadwallet', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getwalletinfo', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getnewaddress', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getaddressinfo', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='listunspent', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='listunspent', insertion=('query_options',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='listlockunspent', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='gettxout', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getrawtransaction', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('inputs', 0))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 0))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 1))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 2))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 3))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 4))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 5))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 6))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 7))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 8))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 9))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 10))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 11))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 12))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 13))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 14))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 15))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 16))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 17))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 18))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 19))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 20))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 21))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='createpsbt', insertion=('outputs', 22))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', insertion=('outputs', 0))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', insertion=('options',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', insertion=('inputs', 0))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', insertion=('outputs', 0))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', insertion=('options',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='decodepsbt', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletprocesspsbt', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='finalizepsbt', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='decoderawtransaction', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='testmempoolaccept', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='sendrawtransaction', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='generatetoaddress', insertion=())`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='stop', insertion=())` |
| 4 | C2-c | a boolean is accepted where the template has an integer | paper01_runtime/rpc_contract.py:66 | `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='listunspent', boolean=('minconf',))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', boolean=('options', 'minconf'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', boolean=('options', 'fee_rate'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', boolean=('options', 'minconf'))`; `test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='walletcreatefundedpsbt', boolean=('options', 'fee_rate'))` |
| 5 | C3-a | a response with a duplicate key is accepted | paper01_runtime/envelope.py:20 | `test_t2_envelope (tests.test_rules.Rules.test_t2_envelope) (raw=b'{"jsonrpc":"2.0","id":1,"id":1,"result":{"psbt":"cHNidP8BAMMCAAAAA/8AAAAAAAAAAAAAAAAAAAAAA')`; `test_t2_envelope (tests.test_rules.Rules.test_t2_envelope) (strict=b'{"jsonrpc":"2.0","id":1,"id":1,"result":{"psbt":"cHNidP8BAMMCAAAAA/8AAAAAAAAAAAAAAAAAAAAAA')` |
| 6 | C3-b | a response with a mismatched id is accepted | paper01_runtime/envelope.py:57 | `test_t2_envelope (tests.test_rules.Rules.test_t2_envelope) (raw=b'{"jsonrpc":"2.0","id":2,"result":{"psbt":"cHNidP8BAMMCAAAAA/8AAAAAAAAAAAAAAAAAAAAAAAAAAAAA')`; `test_t2_envelope (tests.test_rules.Rules.test_t2_envelope) (strict=b'{"jsonrpc":"2.0","id":2,"result":{"psbt":"cHNidP8BAMMCAAAAA/8AAAAAAAAAAAAAAAAAAAAAAAAAAAAA')` |
| 7 | C3-c | a BTC amount with nine decimals is accepted | paper01_runtime/envelope.py:36 | `test_x4_amounts_and_integer_tokens (tests.test_repairs.Repairs.test_x4_amounts_and_integer_tokens) (fee=b'1e-9')`; `test_t2_envelope (tests.test_rules.Rules.test_t2_envelope) (raw=b'{"jsonrpc":"2.0","id":1,"result":{"psbt":"cHNidP8BAMMCAAAAA/8AAAAAAAAAAAAAAAAAAAAAAAAAAAAA')`; `test_t2_envelope (tests.test_rules.Rules.test_t2_envelope)` |
| 8 | C3-d | a response with both result and error is classified PROPOSAL | paper01_runtime/envelope.py:76 | `test_t2_envelope (tests.test_rules.Rules.test_t2_envelope) (raw=b'{"jsonrpc":"2.0","id":1,"result":{"psbt":"cHNidP8BAMMCAAAAA/8AAAAAAAAAAAAAAAAAAAAAAAAAAAAA')` |
| 9 | C4-a | the domain tag or separator byte of the canonical encoding is changed | paper01_runtime/keys.py:16 | `test_t3_vector_and_sets (tests.test_rules.Rules.test_t3_vector_and_sets)` |
| 10 | C4-b | one excluded field is accepted in a key record | paper01_runtime/keys.py:50 | `test_x6_key_field_lists (tests.test_repairs.Repairs.test_x6_key_field_lists)` |
| 11 | C4-c | outpoints are not sorted before encoding | paper01_runtime/keys.py:50 | `test_t3_vector_and_sets (tests.test_rules.Rules.test_t3_vector_and_sets)` |
| 12 | C5-a | inputs are sorted by wire-order txid bytes | paper01_runtime/psbt.py:199 | `test_t4_normalization (tests.test_vectors.Vectors.test_t4_normalization) (id='T4-A1')` |
| 13 | C5-b | vout is compared as a string | paper01_runtime/psbt.py:199 | `test_t4_normalization (tests.test_vectors.Vectors.test_t4_normalization) (id='T4-A1')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-P09')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F02')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F03')` |
| 14 | C5-c | one input map is not moved with its input | paper01_runtime/psbt.py:203 | `test_t4_compare (tests.test_vectors.Vectors.test_t4_compare) (id='T4-C02')`; `test_t4_compare (tests.test_vectors.Vectors.test_t4_compare) (id='T4-C03')`; `test_t4_normalization (tests.test_vectors.Vectors.test_t4_normalization) (id='T4-A1')` |
| 15 | C5-d | map keys are re-encoded in their original order | paper01_runtime/psbt.py:145 | `test_t4_normalization (tests.test_vectors.Vectors.test_t4_normalization) (id='T4-A1')` |
| 16 | C5-e | one signature or sighash field type is not refused | paper01_runtime/psbt.py:109 | `test_t4_normalization (tests.test_vectors.Vectors.test_t4_normalization) (id='T4-R21')` |
| 17 | C5-f | one v2-only field type is not refused | paper01_runtime/psbt.py:107 | `test_x5_recognized_values (tests.test_repairs.Repairs.test_x5_recognized_values) (v2_kind=0, field=2)` |
| 18 | C5-g | a duplicate key in an input map is accepted | paper01_runtime/psbt.py:105 | `test_t4_normalization (tests.test_vectors.Vectors.test_t4_normalization) (id='T4-R06')`; `test_t4_normalization (tests.test_vectors.Vectors.test_t4_normalization) (id='T4-R07')`; `test_t4_normalization (tests.test_vectors.Vectors.test_t4_normalization) (id='T4-R08')` |
| 19 | C5-h | compare_d_exact omits one field of its closed list | paper01_runtime/psbt.py:222 | `test_t4_compare (tests.test_vectors.Vectors.test_t4_compare) (id='T4-C07')` |
| 20 | C6/registered_outpoint | the C6 check registered_outpoint is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R03')` |
| 21 | C6/ownership | the C6 check ownership is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R05')`; `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R06')` |
| 22 | C6/signing_capable | the C6 check signing_capable is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R07')`; `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R08')`; `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R09')` |
| 23 | C6/unspent | the C6 check unspent is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R10')` |
| 24 | C6/value_matches_history | the C6 check value_matches_history is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R11')` |
| 25 | C6/script_matches_history | the C6 check script_matches_history is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R12')` |
| 26 | C6/coinbase_maturity | the C6 check coinbase_maturity is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R20')` |
| 27 | C6/confirmations_range | the C6 check confirmations_range is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R13')`; `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R14')` |
| 28 | C6/safe | the C6 check safe is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R15')` |
| 29 | C6/solvable | the C6 check solvable is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R16')`; `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R17')` |
| 30 | C6/not_locked | the C6 check not_locked is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R18')` |
| 31 | C6/not_reserved | the C6 check not_reserved is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R19')` |
| 32 | C6/no_duplicate | the C6 check no_duplicate is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R04')` |
| 33 | C6/canonical_order | the C6 check canonical_order is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R01')` |
| 34 | C6/complete_set | the C6 check complete_set is disabled | paper01_runtime/eligibility.py:86 | `test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R02')` |
| 35 | C7/input_count | the C7 check input_count is disabled | paper01_runtime/funded.py:49 | `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-N01')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-N02')` |
| 36 | C7/input_set | the C7 check input_set is disabled | paper01_runtime/funded.py:51 | `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F01')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F02')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F03')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F04')` |
| 37 | C7/recipient | the C7 check recipient is disabled | paper01_runtime/funded.py:54 | `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F05')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F06')` |
| 38 | C7/change_position | the C7 check change_position is disabled | paper01_runtime/funded.py:57 | `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F08')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F13')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F14')` |
| 39 | C7/change_script | the C7 check change_script is disabled | paper01_runtime/funded.py:60 | `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F07')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F08')` |
| 40 | C7/extra_output | the C7 check extra_output is disabled | paper01_runtime/funded.py:62 | `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F09')` |
| 41 | C7/version | the C7 check version is disabled | paper01_runtime/funded.py:64 | `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F10')` |
| 42 | C7/locktime | the C7 check locktime is disabled | paper01_runtime/funded.py:66 | `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F11')` |
| 43 | C7/sequence | the C7 check sequence is disabled | paper01_runtime/funded.py:68 | `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F12')` |
| 44 | C7/conservation | the C7 check conservation is disabled | paper01_runtime/funded.py:79 | `test_c7_conservation (tests.test_rules.Rules.test_c7_conservation)` |
| 45 | C7/reported_fee | the C7 check reported_fee is disabled | paper01_runtime/funded.py:81 | `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-W03')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-W04')` |
| 46 | C7/negative_excess | the C7 check negative_excess is disabled | paper01_runtime/funded.py:83 | `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-W07')` |
| 47 | C7/unknown_surplus | the C7 check unknown_surplus is disabled | paper01_runtime/funded.py:85 | `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F06')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F08')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F09')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-W01')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-W02')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-W05')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-W06')`; `test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-N01')` |
| 48 | C8-a | bind_exact_d ignores the selection key | paper01_runtime/catalogue.py:67 | `test_t7_binding (tests.test_vectors.Vectors.test_t7_binding) (id='T7-B03')`; `test_t7_binding (tests.test_vectors.Vectors.test_t7_binding) (id='T7-B05')` |
| 49 | C8-b | an X_D equal to X_all is not merged with the X_all identity | paper01_runtime/catalogue.py:88 | `test_t7_binding (tests.test_vectors.Vectors.test_t7_binding) (id='T7-B06')` |
| 50 | C8-c | slot_for substitutes another proposal for a named slot | paper01_runtime/catalogue.py:116 | `test_t7_signing (tests.test_vectors.Vectors.test_t7_signing) (id='T7-S01')`; `test_t7_signing (tests.test_vectors.Vectors.test_t7_signing) (id='T7-S02')`; `test_t7_signing (tests.test_vectors.Vectors.test_t7_signing) (id='T7-S03')`; `test_t7_signing (tests.test_vectors.Vectors.test_t7_signing) (id='T7-S04')`; `test_t7_signing (tests.test_vectors.Vectors.test_t7_signing) (id='T7-S05')`; `test_t7_signing (tests.test_vectors.Vectors.test_t7_signing) (id='T7-S06')` |
| 51 | T8 | a forbidden import is added to one package module | paper01_runtime/inventory.py:2 | `test_t8_ast (tests.test_rules.Rules.test_t8_ast) (module='inventory.py')` |
| 52 | X1-a | selection_key refuses an identity whose X_D is bound (materialized) | paper01_runtime/catalogue.py:128 | `test_x1_bound_keys (tests.test_repairs.Repairs.test_x1_bound_keys)`; `test_x2_outpoint_types (tests.test_repairs.Repairs.test_x2_outpoint_types)`; `test_x6_key_field_lists (tests.test_repairs.Repairs.test_x6_key_field_lists)`; `test_t3_vector_and_sets (tests.test_rules.Rules.test_t3_vector_and_sets)` |
| 53 | X1-b | construction_key accepts a caller set that differs from the set derived from the identity | paper01_runtime/keys.py:88 | `test_x1_bound_keys (tests.test_repairs.Repairs.test_x1_bound_keys) (coins=1)`; `test_x1_bound_keys (tests.test_repairs.Repairs.test_x1_bound_keys) (coins=16)`; `test_t3_vector_and_sets (tests.test_rules.Rules.test_t3_vector_and_sets)` |
| 54 | X1-c | construction_key accepts an X_D identity that is not bound | paper01_runtime/keys.py:81 | `test_x1_bound_keys (tests.test_repairs.Repairs.test_x1_bound_keys)` |
| 55 | X2-a | a boolean vout is accepted in the exact funding binding | paper01_runtime/records.py:33 | `test_x2_outpoint_types (tests.test_repairs.Repairs.test_x2_outpoint_types) (field='vout')` |
| 56 | X2-b | an uppercase txid is accepted | paper01_runtime/records.py:30 | `test_x2_outpoint_types (tests.test_repairs.Repairs.test_x2_outpoint_types) (field='txid')` |
| 57 | X2-c | a duplicate observation entry is resolved last-wins instead of UNRESOLVED_VALIDATION | paper01_runtime/eligibility.py:42 | `test_x2_outpoint_types (tests.test_repairs.Repairs.test_x2_outpoint_types)` |
| 58 | X3-a | getrawtransaction accepts a txid with the block hash of another history entry | paper01_runtime/rpc_contract.py:144 | `test_x3_registry_binding_and_projection (tests.test_repairs.Repairs.test_x3_registry_binding_and_projection)` |
| 59 | X3-b | a missing issuance_id raises KeyError instead of a typed refusal | paper01_runtime/rpc_contract.py:171 | `test_x3_registry_binding_and_projection (tests.test_repairs.Repairs.test_x3_registry_binding_and_projection) (method='createpsbt')` |
| 60 | X3-c | the state record keeps the history blockhash, so the A1 fields change the state digest | paper01_runtime/keys.py:51 | `test_x3_registry_binding_and_projection (tests.test_repairs.Repairs.test_x3_registry_binding_and_projection)`; `test_x6_key_field_lists (tests.test_repairs.Repairs.test_x6_key_field_lists)` |
| 61 | X4-a | a decimal Overflow or InvalidOperation signal escapes classify_funding | paper01_runtime/envelope.py:90 | `test_x4_amounts_and_integer_tokens (tests.test_repairs.Repairs.test_x4_amounts_and_integer_tokens) (fee=b'1e1000000')`; `test_x4_amounts_and_integer_tokens (tests.test_repairs.Repairs.test_x4_amounts_and_integer_tokens)` |
| 62 | X4-b | a response id written 1.0 or 1e0 is accepted | paper01_runtime/envelope.py:57 | `test_x4_amounts_and_integer_tokens (tests.test_repairs.Repairs.test_x4_amounts_and_integer_tokens) (id=b'1.0')`; `test_x4_amounts_and_integer_tokens (tests.test_repairs.Repairs.test_x4_amounts_and_integer_tokens) (id=b'1e0')` |
| 63 | X4-c | an amount above 21000000 BTC is accepted | paper01_runtime/envelope.py:36 | `test_x4_amounts_and_integer_tokens (tests.test_repairs.Repairs.test_x4_amounts_and_integer_tokens) (fee=b'1e1000000')`; `test_x4_amounts_and_integer_tokens (tests.test_repairs.Repairs.test_x4_amounts_and_integer_tokens) (fee=b'21000000.00000001')`; `test_x4_amounts_and_integer_tokens (tests.test_repairs.Repairs.test_x4_amounts_and_integer_tokens)` |
| 64 | X5-a | a malformed non-witness UTXO value (empty, or a transaction whose txid differs from the prevout) is accepted | paper01_runtime/psbt.py:168 | `test_x5_recognized_values (tests.test_repairs.Repairs.test_x5_recognized_values) (kind=1, key='00', bad='')`; `test_x5_recognized_values (tests.test_repairs.Repairs.test_x5_recognized_values) (kind=1, key='00', bad='02000000011111111111111111111111111111111111111111111111111111111111111111000000000151feffffff01e803000000000000015101000000')`; `test_x5_recognized_values (tests.test_repairs.Repairs.test_x5_recognized_values) (kind=1, key='00', bad='02000000011111111111111111111111111111111111111111111111111111111111111111000000000151feffffff01e80300000000000001510000000000')` |
| 65 | X5-b | a 33-byte derivation key with prefix 04 is accepted | paper01_runtime/psbt.py:126 | `test_x5_recognized_values (tests.test_repairs.Repairs.test_x5_recognized_values) (kind=1, prefix=4)`; `test_x5_recognized_values (tests.test_repairs.Repairs.test_x5_recognized_values) (kind=2, prefix=4)` |
| 66 | X5-c | a witness UTXO value that is not exactly one output is accepted | paper01_runtime/psbt.py:123 | `test_x5_recognized_values (tests.test_repairs.Repairs.test_x5_recognized_values) (kind=1, key='01', bad='e803000000000000015100')` |
| 67 | X6-a | T8 accepts a module-level call that builds a mutable object (for example CACHE = dict()) | paper01_runtime/inventory.py:2 | `test_t8_ast (tests.test_rules.Rules.test_t8_ast) (module='inventory.py')` |
| 68 | X6-b | one literal of the exact walletcreatefundedpsbt request produced by the builder is changed (caught by the hand-written T2 expectation) | paper01_runtime/rpc_contract.py:112 | `test_x6_literal_requests (tests.test_repairs.Repairs.test_x6_literal_requests)` |
| 69 | X6-c | the selection record omits one field (caught by the hand-written T3 field list) | paper01_runtime/keys.py:65 | `test_x6_key_field_lists (tests.test_repairs.Repairs.test_x6_key_field_lists)`; `test_t3_fields (tests.test_rules.Rules.test_t3_fields) (path=('effective_settings', 'consolidation'))`; `test_t3_fields (tests.test_rules.Rules.test_t3_fields) (path=('effective_settings', 'long_term'))`; `test_t3_fields (tests.test_rules.Rules.test_t3_fields) (path=('effective_settings', 'discard'))`; `test_t3_fields (tests.test_rules.Rules.test_t3_fields) (path=('effective_settings', 'dust'))`; `test_t3_fields (tests.test_rules.Rules.test_t3_fields) (path=('effective_settings', 'mempool_minimum'))`; `test_t3_fields (tests.test_rules.Rules.test_t3_fields) (path=('effective_settings', 'relay'))`; `test_t3_fields (tests.test_rules.Rules.test_t3_fields) (path=('effective_settings', 'avoid_reuse'))`; `test_t3_fields (tests.test_rules.Rules.test_t3_fields) (path=('effective_settings', 'avoid_partial_spends'))`; `test_t3_fields (tests.test_rules.Rules.test_t3_fields) (path=('effective_settings', 'ancestor_count'))`; `test_t3_fields (tests.test_rules.Rules.test_t3_fields) (path=('effective_settings', 'ancestor_size'))`; `test_t3_fields (tests.test_rules.Rules.test_t3_fields) (path=('effective_settings', 'descendant_count'))`; `test_t3_fields (tests.test_rules.Rules.test_t3_fields) (path=('effective_settings', 'descendant_size'))`; `test_t7_binding (tests.test_vectors.Vectors.test_t7_binding) (id='T7-B03')` |
| 70 | Y1-a | a lambda default that builds a mutable object is added at module level | paper01_runtime/inventory.py:2 | `test_t8_ast (tests.test_rules.Rules.test_t8_ast) (module='inventory.py')` |
| 71 | Y1-b | a function default that builds a mutable object is added at module level | paper01_runtime/inventory.py:6 | `test_t8_ast (tests.test_rules.Rules.test_t8_ast) (module='inventory.py')` |
| 72 | Y1-c | a class body that builds a mutable object is added at module level | paper01_runtime/inventory.py:7 | `test_t8_ast (tests.test_rules.Rules.test_t8_ast) (module='inventory.py')` |

### Changes and failure excerpts

#### 1. C1

paper01_runtime/inventory.py:25

~~~diff
-    if wallet not in wallets(context, proposal_ref):
+    if False:
~~~

~~~text
FAIL: test_c1 (tests.test_rules.Rules.test_c1)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 85, in test_c1
    with self.assertRaises(Refusal):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 2. C2-a

paper01_runtime/rpc_contract.py:78

~~~diff
-    elif actual != expected:
+    elif False:
~~~

~~~text
FAIL: test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getblockhash', leaf=('height',))
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 144, in test_t2_template_mutations
    with self.subTest(method=name, leaf=path), self.assertRaises(Refusal):
                                               ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 3. C2-b

paper01_runtime/rpc_contract.py:69

~~~diff
-        if set(actual) != set(expected):
+        if False:
~~~

~~~text
FAIL: test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='getnetworkinfo', insertion=())
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 151, in test_t2_template_mutations
    with self.subTest(method=name, insertion=path), self.assertRaises(Refusal):
                                                    ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 4. C2-c

paper01_runtime/rpc_contract.py:66

~~~diff
-    if type(actual) is not type(expected):
+    if type(actual) is not type(expected) and not (type(actual) is bool and type(expected) is int):
~~~

~~~text
FAIL: test_t2_template_mutations (tests.test_rules.Rules.test_t2_template_mutations) (method='listunspent', boolean=('minconf',))
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 147, in test_t2_template_mutations
    with self.subTest(method=name, boolean=path), self.assertRaises(Refusal):
                                                  ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 5. C3-a

paper01_runtime/envelope.py:20

~~~diff
-        if key in result:
+        if False:
~~~

~~~text
FAIL: test_t2_envelope (tests.test_rules.Rules.test_t2_envelope) (raw=b'{"jsonrpc":"2.0","id":1,"id":1,"result":{"psbt":"cHNidP8BAMMCAAAAA/8AAAAAAAAAAAAAAAAAAAAAA')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 171, in test_t2_envelope
    self.assertEqual(envelope.classify_funding(raw).status, 'UNRESOLVED')
AssertionError: 'PROPOSAL' != 'UNRESOLVED'
- PROPOSAL
+ UNRESOLVED
~~~

#### 6. C3-b

paper01_runtime/envelope.py:57

~~~diff
-    if type(identifier) is not IntegerToken or identifier.as_tuple().exponent != 0 or identifier != expected_id:
+    if type(identifier) is not IntegerToken or identifier.as_tuple().exponent != 0:
~~~

~~~text
FAIL: test_t2_envelope (tests.test_rules.Rules.test_t2_envelope) (raw=b'{"jsonrpc":"2.0","id":2,"result":{"psbt":"cHNidP8BAMMCAAAAA/8AAAAAAAAAAAAAAAAAAAAAAAAAAAAA')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 171, in test_t2_envelope
    self.assertEqual(envelope.classify_funding(raw).status, 'UNRESOLVED')
AssertionError: 'PROPOSAL' != 'UNRESOLVED'
- PROPOSAL
+ UNRESOLVED
~~~

#### 7. C3-c

paper01_runtime/envelope.py:36

~~~diff
-        if not isinstance(value, Decimal) or not value.is_finite() or value.as_tuple().exponent < -8 or value < 0 or value > Decimal('21000000'):
+        if not isinstance(value, Decimal) or not value.is_finite() or False or value < 0 or value > Decimal('21000000'):
~~~

~~~text
FAIL: test_x4_amounts_and_integer_tokens (tests.test_repairs.Repairs.test_x4_amounts_and_integer_tokens) (fee=b'1e-9')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 119, in test_x4_amounts_and_integer_tokens
    self.assertEqual(envelope.classify_funding(changed).status, 'UNRESOLVED')
AssertionError: 'PROPOSAL' != 'UNRESOLVED'
- PROPOSAL
+ UNRESOLVED
~~~

#### 8. C3-d

paper01_runtime/envelope.py:76

~~~diff
-        if error is not None:
+        if error is not None and result is None:
~~~

~~~text
FAIL: test_t2_envelope (tests.test_rules.Rules.test_t2_envelope) (raw=b'{"jsonrpc":"2.0","id":1,"result":{"psbt":"cHNidP8BAMMCAAAAA/8AAAAAAAAAAAAAAAAAAAAAAAAAAAAA')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 171, in test_t2_envelope
    self.assertEqual(envelope.classify_funding(raw).status, 'UNRESOLVED')
AssertionError: 'PROPOSAL' != 'UNRESOLVED'
- PROPOSAL
+ UNRESOLVED
~~~

#### 9. C4-a

paper01_runtime/keys.py:16

~~~diff
-    return tag.encode('ascii') + b'\x00' + json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')
+    return tag.encode('ascii') + b'\x01' + json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')
~~~

~~~text
FAIL: test_t3_vector_and_sets (tests.test_rules.Rules.test_t3_vector_and_sets)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 181, in test_t3_vector_and_sets
    self.assertEqual(keys.digest('paper01_o9_selection_v1', {'b': 1, 'a': ['x']}), 'e061ea0190f41aaf9416f1310db2226b583d8539e9386f6c814f419bf20d2cb2')
AssertionError: '19d7c5d4c64c4a06575abe04baabe7d82a2076ab5e9a182c45eebfd4bfaaaa1e' != 'e061ea0190f41aaf9416f1310db2226b583d8539e9386f6c814f419bf20d2cb2'
- 19d7c5d4c64c4a06575abe04baabe7d82a2076ab5e9a182c45eebfd4bfaaaa1e
+ e061ea0190f41aaf9416f1310db2226b583d8539e9386f6c814f419bf20d2cb2
~~~

#### 10. C4-b

paper01_runtime/keys.py:50

~~~diff
-    coins = [{k: v for k, v in c.items() if k not in ('logical', 'origin_height')} for c in sorted(r['outpoints'], key=outpoint)]
+    coins = [{k: v for k, v in c.items() if k not in ('logical',)} for c in sorted(r['outpoints'], key=outpoint)]
~~~

~~~text
FAIL: test_x6_key_field_lists (tests.test_repairs.Repairs.test_x6_key_field_lists)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 204, in test_x6_key_field_lists
    self.assertEqual(set(state['outpoints'][0]), {'txid', 'vout', 'value_sats', 'script_hex', 'confirmations', 'coinbase', 'locked', 'reserved', 'safe', 'solvable'})
AssertionError: Items in the first set but not the second:
'origin_height'
~~~

#### 11. C4-c

paper01_runtime/keys.py:50

~~~diff
-    coins = [{k: v for k, v in c.items() if k not in ('logical', 'origin_height')} for c in sorted(r['outpoints'], key=outpoint)]
+    coins = [{k: v for k, v in c.items() if k not in ('logical', 'origin_height')} for c in r['outpoints']]
~~~

~~~text
FAIL: test_t3_vector_and_sets (tests.test_rules.Rules.test_t3_vector_and_sets)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 187, in test_t3_vector_and_sets
    self.assertEqual(first, keys.selection_key(r, t))
AssertionError: '7dbc46847d8f71bf28fd0cb3bd6c8385ec2751fa820bf53bae01731bc26b6413' != 'b75c7336c771caf73ead240bbacc1b4493d751dcd1a4c600e0071ffb8d3c0880'
- 7dbc46847d8f71bf28fd0cb3bd6c8385ec2751fa820bf53bae01731bc26b6413
+ b75c7336c771caf73ead240bbacc1b4493d751dcd1a4c600e0071ffb8d3c0880
~~~

#### 12. C5-a

paper01_runtime/psbt.py:199

~~~diff
-    order = sorted(range(len(parsed.tx.inputs)), key=lambda j: (parsed.tx.inputs[j].txid, parsed.tx.inputs[j].vout))
+    order = sorted(range(len(parsed.tx.inputs)), key=lambda j: (bytes.fromhex(parsed.tx.inputs[j].txid)[::-1], parsed.tx.inputs[j].vout))
~~~

~~~text
FAIL: test_t4_normalization (tests.test_vectors.Vectors.test_t4_normalization) (id='T4-A1')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 24, in test_t4_normalization
    self.assertEqual(n.psbt_b64, v['normalized_psbt_b64'])
AssertionError: 'cHNidP8BAMMCAAAAAwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA[742 chars]AA==' != 'cHNidP8BAMMCAAAAA/8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA[742 chars]AA=='
Diff is 1615 characters long. Set self.maxDiff to None to see it.
~~~

#### 13. C5-b

paper01_runtime/psbt.py:199

~~~diff
-    order = sorted(range(len(parsed.tx.inputs)), key=lambda j: (parsed.tx.inputs[j].txid, parsed.tx.inputs[j].vout))
+    order = sorted(range(len(parsed.tx.inputs)), key=lambda j: (parsed.tx.inputs[j].txid, str(parsed.tx.inputs[j].vout)))
~~~

~~~text
FAIL: test_t4_normalization (tests.test_vectors.Vectors.test_t4_normalization) (id='T4-A1')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 24, in test_t4_normalization
    self.assertEqual(n.psbt_b64, v['normalized_psbt_b64'])
AssertionError: 'cHNi[51 chars]AAAABCgAAAAD+/////wAAAAAAAAAAAAAAAAAAAAAAAAAAA[699 chars]AA==' != 'cHNi[51 chars]AAAABAgAAAAD+/////wAAAAAAAAAAAAAAAAAAAAAAAAAAA[699 chars]AA=='
Diff is 2697 characters long. Set self.maxDiff to None to see it.
~~~

#### 14. C5-c

paper01_runtime/psbt.py:203

~~~diff
-    maps = tuple(parsed.input_maps[j] for j in order)
+    maps = parsed.input_maps
~~~

~~~text
FAIL: test_t4_compare (tests.test_vectors.Vectors.test_t4_compare) (id='T4-C02')
    self.assertEqual([n for n, _ in differences], v['expected_differences'])
AssertionError: Lists differ: ['metadata'] != []

First list contains 1 additional elements.
First extra element 0:
'metadata'

- ['metadata']
+ []
~~~

#### 15. C5-d

paper01_runtime/psbt.py:145

~~~diff
-    return b''.join(blob(k) + blob(v) for k, v in sorted(pairs, key=lambda p: p[0])) + b'\x00'
+    return b''.join(blob(k) + blob(v) for k, v in pairs) + b'\x00'
~~~

~~~text
FAIL: test_t4_normalization (tests.test_vectors.Vectors.test_t4_normalization) (id='T4-A1')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 24, in test_t4_normalization
    self.assertEqual(n.psbt_b64, v['normalized_psbt_b64'])
AssertionError: 'cHNi[301 chars]XJ5AAn8BWJ2czAxAQIRaW5wdXQtcHJvcHJpZXRhcnkBAR+[449 chars]AA==' != 'cHNi[301 chars]XJ5AAEBH4gTAAAAAAAAFgAUc1MzhqTCxzhKda4Li7AoyID[449 chars]AA=='
Diff is 1615 characters long. Set self.maxDiff to None to see it.
~~~

#### 16. C5-e

paper01_runtime/psbt.py:109

~~~diff
-        if kind == 'input' and field in (2, 7, 8, 19, 20, 28):
+        if kind == 'input' and field in (7, 8, 19, 20, 28):
~~~

~~~text
FAIL: test_t4_normalization (tests.test_vectors.Vectors.test_t4_normalization) (id='T4-R21')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 19, in test_t4_normalization
    with self.assertRaises(Refusal) as raised:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 17. C5-f

paper01_runtime/psbt.py:107

~~~diff
-        if (kind == 'global' and field in (2, 3, 4, 5, 6)) or (kind == 'input' and field in (14, 15, 16, 17, 18)) or (kind == 'output' and field in (3, 4)):
+        if (kind == 'global' and field in (3, 4, 5, 6)) or (kind == 'input' and field in (14, 15, 16, 17, 18)) or (kind == 'output' and field in (3, 4)):
~~~

~~~text
FAIL: test_x5_recognized_values (tests.test_repairs.Repairs.test_x5_recognized_values) (v2_kind=0, field=2)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 188, in test_x5_recognized_values
    with self.assertRaises(Refusal):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 18. C5-g

paper01_runtime/psbt.py:105

~~~diff
-        if any(k == key for k, _ in pairs):
+        if False:
~~~

~~~text
FAIL: test_t4_normalization (tests.test_vectors.Vectors.test_t4_normalization) (id='T4-R06')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 19, in test_t4_normalization
    with self.assertRaises(Refusal) as raised:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 19. C5-h

paper01_runtime/psbt.py:222

~~~diff
-    return tuple((name, 'metadata' if name == 'metadata' else 'structural') for name, left, right in zip(COMPARE_FIELDS, a, b) if left != right)
+    return tuple((name, 'metadata' if name == 'metadata' else 'structural') for name, left, right in zip(COMPARE_FIELDS, a, b) if left != right and name != 'fee')
~~~

~~~text
FAIL: test_t4_compare (tests.test_vectors.Vectors.test_t4_compare) (id='T4-C07')
    self.assertEqual([n for n, _ in differences], v['expected_differences'])
AssertionError: Lists differ: [] != ['fee']

Second list contains 1 additional elements.
First extra element 0:
'fee'

- []
+ ['fee']
~~~

#### 20. C6/registered_outpoint

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'registered_outpoint':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R03')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 21. C6/ownership

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'ownership':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R05')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 22. C6/signing_capable

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'signing_capable':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R07')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 23. C6/unspent

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'unspent':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R10')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 24. C6/value_matches_history

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'value_matches_history':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R11')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 25. C6/script_matches_history

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'script_matches_history':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R12')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 26. C6/coinbase_maturity

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'coinbase_maturity':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R20')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 27. C6/confirmations_range

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'confirmations_range':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R13')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 28. C6/safe

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'safe':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R15')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 29. C6/solvable

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'solvable':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R16')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 30. C6/not_locked

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'not_locked':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R18')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 31. C6/not_reserved

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'not_reserved':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R19')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 32. C6/no_duplicate

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'no_duplicate':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R04')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 33. C6/canonical_order

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'canonical_order':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R01')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 34. C6/complete_set

paper01_runtime/eligibility.py:86

~~~diff
-        if name in failures:
+        if name in failures and name != 'complete_set':
~~~

~~~text
FAIL: test_t5 (tests.test_vectors.Vectors.test_t5) (id='T5-R02')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 73, in test_t5
    self.assertEqual(result.status, v['expect'])
AssertionError: 'ELIGIBLE' != 'REFUSED'
- ELIGIBLE
+ REFUSED
~~~

#### 35. C7/input_count

paper01_runtime/funded.py:49

~~~diff
-        failures.append('input_count')
+        pass
~~~

~~~text
FAIL: test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-N01')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 102, in test_t6
    self.assertIn(name, result.failures)
AssertionError: 'input_count' not found in ('unknown_surplus',)
~~~

#### 36. C7/input_set

paper01_runtime/funded.py:51

~~~diff
-        failures.append('input_set')
+        pass
~~~

~~~text
FAIL: test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F01')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 95, in test_t6
    self.assertEqual(result.passed, v['expect'] == 'PASS')
AssertionError: True != False
~~~

#### 37. C7/recipient

paper01_runtime/funded.py:54

~~~diff
-        failures.append('recipient')
+        pass
~~~

~~~text
FAIL: test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F05')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 95, in test_t6
    self.assertEqual(result.passed, v['expect'] == 'PASS')
AssertionError: True != False
~~~

#### 38. C7/change_position

paper01_runtime/funded.py:57

~~~diff
-        failures.append('change_position')
+        pass
~~~

~~~text
FAIL: test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F08')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 102, in test_t6
    self.assertIn(name, result.failures)
AssertionError: 'change_position' not found in ('change_script', 'unknown_surplus')
~~~

#### 39. C7/change_script

paper01_runtime/funded.py:60

~~~diff
-        failures.append('change_script')
+        pass
~~~

~~~text
FAIL: test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F07')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 95, in test_t6
    self.assertEqual(result.passed, v['expect'] == 'PASS')
AssertionError: True != False
~~~

#### 40. C7/extra_output

paper01_runtime/funded.py:62

~~~diff
-        failures.append('extra_output')
+        pass
~~~

~~~text
FAIL: test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F09')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 102, in test_t6
    self.assertIn(name, result.failures)
AssertionError: 'extra_output' not found in ('unknown_surplus',)
~~~

#### 41. C7/version

paper01_runtime/funded.py:64

~~~diff
-        failures.append('version')
+        pass
~~~

~~~text
FAIL: test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F10')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 95, in test_t6
    self.assertEqual(result.passed, v['expect'] == 'PASS')
AssertionError: True != False
~~~

#### 42. C7/locktime

paper01_runtime/funded.py:66

~~~diff
-        failures.append('locktime')
+        pass
~~~

~~~text
FAIL: test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F11')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 95, in test_t6
    self.assertEqual(result.passed, v['expect'] == 'PASS')
AssertionError: True != False
~~~

#### 43. C7/sequence

paper01_runtime/funded.py:68

~~~diff
-        failures.append('sequence')
+        pass
~~~

~~~text
FAIL: test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F12')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 95, in test_t6
    self.assertEqual(result.passed, v['expect'] == 'PASS')
AssertionError: True != False
~~~

#### 44. C7/conservation

paper01_runtime/funded.py:79

~~~diff
-            failures.append('conservation')
+            pass
~~~

~~~text
FAIL: test_c7_conservation (tests.test_rules.Rules.test_c7_conservation)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 274, in test_c7_conservation
    self.assertIn('conservation', result.failures)
AssertionError: 'conservation' not found in ('recipient', 'unknown_surplus')
~~~

#### 45. C7/reported_fee

paper01_runtime/funded.py:81

~~~diff
-            failures.append('reported_fee')
+            pass
~~~

~~~text
FAIL: test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-W03')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 95, in test_t6
    self.assertEqual(result.passed, v['expect'] == 'PASS')
AssertionError: True != False
~~~

#### 46. C7/negative_excess

paper01_runtime/funded.py:83

~~~diff
-            failures.append('negative_excess')
+            pass
~~~

~~~text
FAIL: test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-W07')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 95, in test_t6
    self.assertEqual(result.passed, v['expect'] == 'PASS')
AssertionError: True != False
~~~

#### 47. C7/unknown_surplus

paper01_runtime/funded.py:85

~~~diff
-            failures.append('unknown_surplus')
+            pass
~~~

~~~text
FAIL: test_t6 (tests.test_vectors.Vectors.test_t6) (id='T6-F06')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 102, in test_t6
    self.assertIn(name, result.failures)
AssertionError: 'unknown_surplus' not found in ('recipient',)
~~~

#### 48. C8-a

paper01_runtime/catalogue.py:67

~~~diff
-    if d_outcome.mode != 'automatic' or not d_outcome.validated or d_outcome.selected_set is None or d_outcome.selection_key != selection_key:
+    if d_outcome.mode != 'automatic' or not d_outcome.validated or d_outcome.selected_set is None:
~~~

~~~text
FAIL: test_t7_binding (tests.test_vectors.Vectors.test_t7_binding) (id='T7-B03')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 158, in test_t7_binding
    self.assertEqual(b.status, v['expect'])
AssertionError: 'BOUND' != 'INCOMPLETE'
- BOUND
+ INCOMPLETE
~~~

#### 49. C8-b

paper01_runtime/catalogue.py:88

~~~diff
-        if item not in result:
+        if True:
~~~

~~~text
FAIL: test_t7_binding (tests.test_vectors.Vectors.test_t7_binding) (id='T7-B06')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 162, in test_t7_binding
    self.assertEqual(len(catalogue.materialized(((t, b),))), 27)
AssertionError: 28 != 27
~~~

#### 50. C8-c

paper01_runtime/catalogue.py:116

~~~diff
-    raise Refusal('signing_slot')
+    return Slot('S1-c1 D no-change', 'S1')
~~~

~~~text
FAIL: test_t7_signing (tests.test_vectors.Vectors.test_t7_signing) (id='T7-S01')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_vectors.py", line 192, in test_t7_signing
    with self.assertRaises(Refusal):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 51. T8

paper01_runtime/inventory.py:2

~~~diff
-from .records import Refusal
+from .records import Refusal; import os
~~~

~~~text
FAIL: test_t8_ast (tests.test_rules.Rules.test_t8_ast) (module='inventory.py')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 252, in test_t8_ast
    self.assertIn(name.name.split('.')[0], allowed)
AssertionError: 'os' not found in {'typing', 'dataclasses', 'base64', 'decimal', 'json', 're', 'enum', 'hashlib', 'paper01_runtime'}
~~~

#### 52. X1-a

paper01_runtime/catalogue.py:128

~~~diff
-    if type(template) is not Template or template.mode != 'exact':
+    if True:
~~~

~~~text
ERROR: test_x1_bound_keys (tests.test_repairs.Repairs.test_x1_bound_keys)
                     ^^^^^^^^^^^^^^^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_runtime/keys.py", line 72, in selection_key
    return digest(DOMAINS[1], selection_record(registry, template))
                              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_runtime/keys.py", line 56, in selection_record
    check_identity(template)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_runtime/catalogue.py", line 129, in check_identity
    raise Refusal('catalogue')
paper01_runtime.records.Refusal: catalogue
~~~

#### 53. X1-b

paper01_runtime/keys.py:88

~~~diff
-        if submitted != derived:
+        if False:
~~~

~~~text
FAIL: test_x1_bound_keys (tests.test_repairs.Repairs.test_x1_bound_keys) (coins=1)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 32, in test_x1_bound_keys
    with self.subTest(coins=len(coins)), self.assertRaises(Refusal):
                                         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 54. X1-c

paper01_runtime/keys.py:81

~~~diff
-            raise Refusal('unbound_x_d')
+            return {'selection_key': selection, 'mode': 'exact', 'submitted_set': ()}
~~~

~~~text
FAIL: test_x1_bound_keys (tests.test_repairs.Repairs.test_x1_bound_keys)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 24, in test_x1_bound_keys
    with self.assertRaises(Refusal):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 55. X2-a

paper01_runtime/records.py:33

~~~diff
-    if type(vout) is not int or not 0 <= vout <= 4294967295:
+    if not isinstance(vout, int) or not 0 <= vout <= 4294967295:
~~~

~~~text
FAIL: test_x2_outpoint_types (tests.test_repairs.Repairs.test_x2_outpoint_types) (field='vout')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 51, in test_x2_outpoint_types
    with self.assertRaises(Refusal):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 56. X2-b

paper01_runtime/records.py:30

~~~diff
-    txid, vout = required(record, 'txid'), required(record, 'vout')
+    txid, vout = required(record, 'txid').lower(), required(record, 'vout')
~~~

~~~text
FAIL: test_x2_outpoint_types (tests.test_repairs.Repairs.test_x2_outpoint_types) (field='txid')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 51, in test_x2_outpoint_types
    with self.assertRaises(Refusal):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 57. X2-c

paper01_runtime/eligibility.py:42

~~~diff
-    if len(set(observed)) != len(observed):
+    if False:
~~~

~~~text
FAIL: test_x2_outpoint_types (tests.test_repairs.Repairs.test_x2_outpoint_types)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 62, in test_x2_outpoint_types
    self.assertEqual(eligibility.validate(r, 'S1', good, good, [obs, obs]).status, 'UNRESOLVED_VALIDATION')
AssertionError: 'ELIGIBLE' != 'UNRESOLVED_VALIDATION'
- ELIGIBLE
+ UNRESOLVED_VALIDATION
~~~

#### 58. X3-a

paper01_runtime/rpc_contract.py:144

~~~diff
-        p['blockhash'] = slot('blockhash', tuple(required(h, 'blockhash') for h in history if required(h, 'txid') == p['txid']))
+        p['blockhash'] = slot('blockhash', tuple(required(h, 'blockhash') for h in history))
~~~

~~~text
FAIL: test_x3_registry_binding_and_projection (tests.test_repairs.Repairs.test_x3_registry_binding_and_projection)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 69, in test_x3_registry_binding_and_projection
    with self.assertRaises(Refusal):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 59. X3-b

paper01_runtime/rpc_contract.py:171

~~~diff
-        p['outputs'] = [{required(issued, k): v for k, v in o.items()} for o in p['outputs']]
+        p['outputs'] = [{issued[k]: v for k, v in o.items()} for o in p['outputs']]
~~~

~~~text
ERROR: test_x3_registry_binding_and_projection (tests.test_repairs.Repairs.test_x3_registry_binding_and_projection) (method='createpsbt')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 93, in test_x3_registry_binding_and_projection
    rpc.params_for(name, r, 'preparation', 'technical', slots=slots)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_runtime/rpc_contract.py", line 171, in params_for
    p['outputs'] = [{issued[k]: v for k, v in o.items()} for o in p['outputs']]
                     ~~~~~~^^^
KeyError: 'S1_A1'
~~~

#### 60. X3-c

paper01_runtime/keys.py:51

~~~diff
-    return {'tip': r['tip'], 'history': [{k: h[k] for k in ('height', 'position', 'txid')} for h in r['history']], 'outpoints': coins,
+    return {'tip': r['tip'], 'history': r['history'], 'outpoints': coins,
~~~

~~~text
FAIL: test_x3_registry_binding_and_projection (tests.test_repairs.Repairs.test_x3_registry_binding_and_projection)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 83, in test_x3_registry_binding_and_projection
    self.assertEqual(keys.state_record(r), keys.state_record(no_a1))
AssertionError: {'tip[105 chars]: [{'blockhash': '8858639d95e4bd75f1af3bccc3ba[2579 chars]rue}} != {'tip[105 chars]: [{'height': 1, 'position': 0, 'txid': 'ee4fb[2417 chars]rue}}
Diff is 4141 characters long. Set self.maxDiff to None to see it.
~~~

#### 61. X4-a

paper01_runtime/envelope.py:90

~~~diff
-        return Funding('UNRESOLVED')
+        return Funding('UNRESOLVED') if b'1e1000000' not in raw else (_ for _ in ()).throw(Overflow())
~~~

~~~text
ERROR: test_x4_amounts_and_integer_tokens (tests.test_repairs.Repairs.test_x4_amounts_and_integer_tokens) (fee=b'1e1000000')
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 119, in test_x4_amounts_and_integer_tokens
    self.assertEqual(envelope.classify_funding(changed).status, 'UNRESOLVED')
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_runtime/envelope.py", line 90, in classify_funding
    return Funding('UNRESOLVED') if b'1e1000000' not in raw else (_ for _ in ()).throw(Overflow())
                                                                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/paper01_runtime/envelope.py", line 90, in <genexpr>
    return Funding('UNRESOLVED') if b'1e1000000' not in raw else (_ for _ in ()).throw(Overflow())
decimal.Overflow
~~~

#### 62. X4-b

paper01_runtime/envelope.py:57

~~~diff
-    if type(identifier) is not IntegerToken or identifier.as_tuple().exponent != 0 or identifier != expected_id:
+    if not isinstance(identifier, Decimal) or identifier != expected_id:
~~~

~~~text
FAIL: test_x4_amounts_and_integer_tokens (tests.test_repairs.Repairs.test_x4_amounts_and_integer_tokens) (id=b'1.0')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 127, in test_x4_amounts_and_integer_tokens
    with self.subTest(id=token), self.assertRaises(Refusal):
                                 ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 63. X4-c

paper01_runtime/envelope.py:36

~~~diff
-        if not isinstance(value, Decimal) or not value.is_finite() or value.as_tuple().exponent < -8 or value < 0 or value > Decimal('21000000'):
+        if not isinstance(value, Decimal) or not value.is_finite() or value.as_tuple().exponent < -8 or value < 0:
~~~

~~~text
FAIL: test_x4_amounts_and_integer_tokens (tests.test_repairs.Repairs.test_x4_amounts_and_integer_tokens) (fee=b'1e1000000')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 119, in test_x4_amounts_and_integer_tokens
    self.assertEqual(envelope.classify_funding(changed).status, 'UNRESOLVED')
AssertionError: 'PROPOSAL' != 'UNRESOLVED'
- PROPOSAL
+ UNRESOLVED
~~~

#### 64. X5-a

paper01_runtime/psbt.py:168

~~~diff
-            if key == b'\x00' and previous_txid(value) != previous.txid:
+            if False:
~~~

~~~text
FAIL: test_x5_recognized_values (tests.test_repairs.Repairs.test_x5_recognized_values) (kind=1, key='00', bad='')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 162, in test_x5_recognized_values
    with self.assertRaises(Refusal):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 65. X5-b

paper01_runtime/psbt.py:126

~~~diff
-            if not ((len(key_data) == 33 and key_data[0] in (2, 3)) or (len(key_data) == 65 and key_data[0] == 4)):
+            if not ((len(key_data) == 33) or (len(key_data) == 65 and key_data[0] == 4)):
~~~

~~~text
FAIL: test_x5_recognized_values (tests.test_repairs.Repairs.test_x5_recognized_values) (kind=1, prefix=4)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 168, in test_x5_recognized_values
    with self.assertRaises(Refusal):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 66. X5-c

paper01_runtime/psbt.py:123

~~~diff
-            if utxo.pos != len(value):
+            if False:
~~~

~~~text
FAIL: test_x5_recognized_values (tests.test_repairs.Repairs.test_x5_recognized_values) (kind=1, key='01', bad='e803000000000000015100')
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 162, in test_x5_recognized_values
    with self.assertRaises(Refusal):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Refusal not raised
~~~

#### 67. X6-a

paper01_runtime/inventory.py:2

~~~diff
-from .records import Refusal
+from .records import Refusal; CACHE = dict()
~~~

~~~text
FAIL: test_t8_ast (tests.test_rules.Rules.test_t8_ast) (module='inventory.py')
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 318, in check_module_state
    visit(tree)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 317, in visit
    visit(child)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 317, in visit
    visit(child)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 313, in visit
    self.assertNotIn(node.func.id, ('dict', 'list', 'set', 'bytearray'))
AssertionError: 'dict' unexpectedly found in ('dict', 'list', 'set', 'bytearray')
~~~

#### 68. X6-b

paper01_runtime/rpc_contract.py:112

~~~diff
-    params['inputs'] = [{'txid': t, 'vout': v, 'sequence': 4294967294} for t, v in selected]
+    params['inputs'] = [{'txid': t, 'vout': v, 'sequence': 4294967295} for t, v in selected]
~~~

~~~text
FAIL: test_x6_literal_requests (tests.test_repairs.Repairs.test_x6_literal_requests)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 219, in test_x6_literal_requests
    self.assertEqual(rpc.funding_params(r, 'I1', 'exact', r.record['outpoints'][:1]), exact)
AssertionError: {'inp[111 chars]967295}], 'outputs': [{'recipient': '0.0001000[307 chars]': 2} != {'inp[111 chars]967294}], 'outputs': [{'recipient': '0.0001000[307 chars]': 2}
Diff is 789 characters long. Set self.maxDiff to None to see it.
~~~

#### 69. X6-c

paper01_runtime/keys.py:65

~~~diff
-            'effective_settings': registry.record['effective_settings'],
+            # seeded omission of effective_settings
~~~

~~~text
FAIL: test_x6_key_field_lists (tests.test_repairs.Repairs.test_x6_key_field_lists)
Traceback (most recent call last):
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_repairs.py", line 200, in test_x6_key_field_lists
    self.assertEqual(set(selection), {'state_digest', 'intent_id', 'recipient_script', 'amount_sats', 'change_script', 'change_position', 'core_identity', 'effective_settings', 'controls'})
AssertionError: Items in the second set but not the first:
'effective_settings'
~~~

#### 70. Y1-a

paper01_runtime/inventory.py:2

~~~diff
-from .records import Refusal
+from .records import Refusal; _cache = lambda c=dict(): c
~~~

~~~text
FAIL: test_t8_ast (tests.test_rules.Rules.test_t8_ast) (module='inventory.py')
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 317, in visit
    visit(child)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 317, in visit
    visit(child)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 306, in visit
    visit(expression)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 313, in visit
    self.assertNotIn(node.func.id, ('dict', 'list', 'set', 'bytearray'))
AssertionError: 'dict' unexpectedly found in ('dict', 'list', 'set', 'bytearray')
~~~

#### 71. Y1-b

paper01_runtime/inventory.py:6

~~~diff
-
+def _cache(c=[]): return c
~~~

~~~text
FAIL: test_t8_ast (tests.test_rules.Rules.test_t8_ast) (module='inventory.py')
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 318, in check_module_state
    visit(tree)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 317, in visit
    visit(child)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 306, in visit
    visit(expression)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 311, in visit
    self.assertFalse(isinstance(node, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)))
AssertionError: True is not false
~~~

#### 72. Y1-c

paper01_runtime/inventory.py:7

~~~diff
-
+class _Cache: CACHE = list()
~~~

~~~text
FAIL: test_t8_ast (tests.test_rules.Rules.test_t8_ast) (module='inventory.py')
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 317, in visit
    visit(child)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 317, in visit
    visit(child)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 317, in visit
    visit(child)
  File "<tmp>/research-instruments/paper01_stage_minus1/runtime/tests/test_rules.py", line 313, in visit
    self.assertNotIn(node.func.id, ('dict', 'list', 'set', 'bytearray'))
AssertionError: 'list' unexpectedly found in ('dict', 'list', 'set', 'bytearray')
~~~

<!-- seeded-defects end -->

## 6. Repair round R1a-fix (O41, O43)

The entries below describe the O41 repair completed under O43. O44 preserves that implementation and adds the narrow test-guard repair documented below. Amendment A1 is already installed in the contract and registry handling. Test ids are the unittest discovery ids; the seeded-defect section above retains the concrete changes and failure excerpts.

| Fix | Changes and functions | Covering test ids |
| --- | --- | --- |
| X1 | catalogue.check_identity accepts materialized exact identities; bind_exact_d checks logical names against catalogue and registry; keys.selection_record/selection_key accept bound X_D. keys.construction_record/construction_key derive the full set from the identity and registry, refuse unbound X_D, and require any caller set to equal it. Bound X_D equal to X_all shares its construction key. | tests.test_repairs.Repairs.test_x1_bound_keys; tests.test_rules.Rules.test_t3_vector_and_sets; tests.test_vectors.Vectors.test_t7_binding |
| X2 | records.outpoint enforces lowercase 64-hex txid and exact non-bool integer vout before lookup/sorting. records.registry_schema and the callers in rpc_contract.funding_params/params_for, keys.state_record/construction_record, catalogue.bind_exact_d and eligibility.validate use that validation. eligibility.validate detects duplicate observation outpoints before building its lookup and returns UNRESOLVED_VALIDATION. | tests.test_repairs.Repairs.test_x2_outpoint_types; tests.test_vectors.Vectors.test_t5 |
| X3 | records.registry_schema permits A1 history blockhash, address issuance_id and mining_counts. rpc_contract.params_for binds getrawtransaction txid/blockhash to the same history entry, createpsbt/getnewaddress to issuance_id and generatetoaddress to mining_counts. records.required turns missing registry lookups, including issued output names, into Refusal. keys.closed/state_record/selection_record accept the A1 schema and project its added fields out of the key records. | tests.test_repairs.Repairs.test_x3_registry_binding_and_projection; tests.test_repairs.Repairs.test_x6_literal_requests; tests.test_repairs.Repairs.test_x6_key_field_lists; tests.test_rules.Rules.test_t2_template_mutations |
| X4 | envelope.amount_sats uses Decimal digits/exponent for exact bounded conversion (0 to 21000000 BTC, at most eight decimal places); envelope.parse_response and classify_funding handle every decimal arithmetic signal with typed Refusal and UNRESOLVED respectively. IntegerToken retains the JSON integer token class for id; parse_response requires expected_id with no default and refuses 1.0/1e0 ids. records.sats/btc enforce the same amount bound. | tests.test_repairs.Repairs.test_x4_amounts_and_integer_tokens; tests.test_rules.Rules.test_t2_envelope |
| X5 | psbt.read_map validates recognized singleton keys, witness UTXO output encoding, derivation key prefixes/lengths and fingerprint/path lengths, global version and xpub shapes, and proprietary field structure. psbt.previous_txid strictly decodes a complete previous transaction, including signed/witness serialization; psbt.decode binds its txid to the input prevout. Unsupported recognized forms refuse; accepted unknown and proprietary bytes survive normalization. The installed T4 vectors are unchanged. | tests.test_repairs.Repairs.test_x5_recognized_values; tests.test_vectors.Vectors.test_t4_normalization; tests.test_vectors.Vectors.test_t4_compare |
| X6 | Rules.test_t1_specification also compares route kinds with the specification. Repairs.test_x6_literal_requests supplies hand-written literal JSON for automatic/exact walletcreatefundedpsbt, createpsbt and getrawtransaction. Repairs.test_x6_key_field_lists independently lists state, selection and construction fields and verifies namespace absence in all three. Vectors.test_t7_signing repairs each refused proposal into its own passing control. Rules.check_module_state/test_t8_ast recursively refuse mutable constructors/comprehensions at module level and assignments to module attributes; test_x6_ast_controls supplies passing/refusing AST controls. The fixed seeded-defect script adds three rows for each X1–X6 item, giving 69 total. | tests.test_rules.Rules.test_t1_specification; tests.test_repairs.Repairs.test_x6_literal_requests; tests.test_repairs.Repairs.test_x6_key_field_lists; tests.test_vectors.Vectors.test_t7_signing; tests.test_rules.Rules.test_t8_ast; tests.test_rules.Rules.test_x6_ast_controls |
| X7 | Reporting only: STEP 7 requires the final developer message after STEP 6 and packaging to contain complete verbatim fixed-script outputs and identities, decision-line labels, changed-file hashes, budget and diff statistics, seeded-defect evidence, fix coverage, open items and the resulting status. The orchestrator extracts those STEP 6 outputs from the protected developer log; no developer extraction helper or repository evidence file is added. | No test required; the final message is the required delivery. |

The O41 run stopped at its STEP 4 on the tool's argument-length limit, and the O42 finishing run stopped at its STEP 4 on a defect of its own seeded-defect harness. The O43 run completed the seeded-defect table with the fixed script, report and progress entry without code changes. Its independent closure check identified Y1–Y3, addressed by this O44 run.

### Repair R1a-fix2 (O44)

| Fix | Changes and functions | Covering test ids and seeded rows |
| --- | --- | --- |
| Y1 | Rules.check_module_state now visits positional and keyword defaults of functions, async functions and lambdas, and function decorators, before excluding their call-time bodies. Class definitions use the recursive traversal, inspecting decorators, bases, keywords and the whole class body, including nested classes and definition-time expressions within them. The same mutable-object and attribute-store/deletion refusals apply throughout. Rules.test_x6_ast_controls keeps its existing controls and adds refusing and passing subtests for these boundaries; no test method or import is added. | tests.test_rules.Rules.test_x6_ast_controls; tests.test_rules.Rules.test_t8_ast; Y1-a, Y1-b, Y1-c (rows 70–72); existing X6-a (row 67). |
| Y2 | The unchanged fixed seeded_defects.py regenerates section 5 in place with 72 rows. Corrected C8-b disables identity coalescing in catalogue.materialized in the temporary copy; the three added Y1 rows introduce a lambda default, function default and class-body mutable object in inventory.py. No package function changes in the repository. | tests.test_vectors.Vectors.test_t7_binding for C8-b (row 49); tests.test_rules.Rules.test_t8_ast for Y1-a, Y1-b, Y1-c (rows 70–72). The unmodified control passes all 26 tests. |
| Y3 | The final developer message quotes fixed-script last lines and complete short outputs after STEP 6 and packaging. The orchestrator extracts every complete output from the protected developer log; no developer extraction harness or repository evidence file is written. This reporting rule governs the O44 delivery. | No test or seeded row required. |

## 7. OPEN ITEMS

Independent closure review of R1a-fix2 and operator disposition of R1a remain pending. The final checks and packaging follow this report update; their actual outcomes are reported after completion. All repository changes remain unstaged and uncommitted; committing them requires a separate operator decision after closure review. This run authorizes no new freeze or project seal and makes no change to the existing O36 freeze record or frozen files.

R1a supports no isolation or Core-behaviour claim. Its fee/size constants and depth-101 wallet maturity rule remain static predictions, with real-Core verification deferred; any retained mismatch needs its later authorized consumer. R1b adapters, durable cache and crash model, journal, counters, evidence budget, deadlines, stop controller, private/controller-facing views, PSBT/RAW_TX proposal binding and retained-D handling require separate authorization. R2 launcher, supervisor, isolation, HTTP transport, credentials and attestation likewise remain outside R1a. Registry sealing is a later slice's responsibility.

D10 remains unresolved; Part II/Stage −1b is deferred and Phase 6 is NOT_STARTED. Configuration, provisioning, runtime execution, Bitcoin Core, Docker, network access, model/provider calls, holdout or panel authoring, blind authoring, freeze and acceptance remain unauthorized by this run. No registered instrument command, evidence-store write, observer/metric/fixture change, project git write or push is part of this delivery.
