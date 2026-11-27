# Slice R1b-2b2 implementation report

2026-11-27. Implemented on the authorized `main` checkout at base `db35f6d0e881d4f506e48dad5f0f4ba7081803b1`. The installed contract is byte-identical to the Pair-326 FINAL contract. Independent dual result review (Pair 327: Claude Opus 5.5 `high` and Gemini 4 Neon `high`, both access audits clean) unanimously returned `APPROVED WITH NON-BLOCKING OBSERVATIONS` (`0 BLOCKER`, `0 IMPORTANT`).

The runner executes preparation at generation 0, seals eight registries for quote generations 1–8, and signs the three preregistered proposals at validation generations 9–11. The adapter verifies canonical parameter hashes for reads and mutations and binary artifact hashes for signing calls. Preparation performed one broadcast and validation performed zero. The combined report covers offline mock execution (default `evidence_kind='mock_offline_signing_e2e'`, with an optional validated `evidence_kind` parameter on `SigningRunner.__init__` so follow-on Slice R2 live regtest runs can label real Bitcoin Core v30.3 runs without modifying `paper01_signing/`).

## Pair 327 closure refinements

- Fixed the `close_failed` return path in `paper01_signing/report.py` to report `persisted=False` (distinguishing the returned post-close failure report from the pre-close copy on disk).
- Added optional validated `evidence_kind='mock_offline_signing_e2e'` parameter on `SigningRunner.__init__` for Slice R2 forward compatibility.
- Added regression tests in `tests_signing/test_negative_and_blindness.py` for `proposal_failed`, `close_failed`, `getblock` bad preparation inspection, `evidence_kind` validation, and full `._*` private-attribute AST verification across all six `paper01_signing/` modules.
- Recorded non-blocking review notes: pre-`READY` preparation readiness checks fail closed before `gate_ready` per Contract §2.2 step 16 (and align `initialblockdownload=False` with committed `paper01_durable/derive_signing.py:387-388`); `SigningRefusal('INTERNAL')` fails fast during validation signing while flagging `'internal'` and `'validation_gate_not_done'`; `prepare_quote` executes inside the per-context quote attestation callback.

## Verification

Each suite ran in isolated Python 3.12 with `env -i`, `-s -S -B -P`, an explicit runtime import path, and the requested hash seed.

| Suite | Seed 0 | Seed 1 | Seed 20261127 |
| --- | ---: | ---: | ---: |
| `tests` | 26 | 26 | 26 |
| `tests_durable` | 40 | 40 | 40 |
| `tests_profile` | 21 | 21 | 21 |
| `tests_quote` | 45 | 45 | 45 |
| `tests_signing_durable` | 33 | 33 | 33 |
| `tests_signing` | 23 | 23 | 23 |
| **Total** | **188** | **188** | **188** |

All 564 test executions passed with zero failures, errors, and skips. The automated AST check passed for all six signing modules, including the closed import allowlist and verifying every `._*` attribute targets only `self` or `super()`. All 45 mutation anchors matched (`bad=0`). The protected paths have zero diff against the pinned base. The signing package totals **36,175 B** across six modules, under the 38,000 B budget. The four test modules total **46,465 B** and generate their RPC data in memory.

## Mock F4 measurements

| Slot | Serialized bytes | Weight (WU) | Virtual size (vB) | Fee (sats) | Realized rate (sat/vB) | Excess at 1 sat/vB (sats) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Preparation | 873 | 3,165 | 792 | 1,000 | 1000/792 | 208 |
| S1-c1 D no-change | 191 | 437 | 110 | 110 | 1 | 0 |
| S3-c10 I3-at D | 222 | 561 | 141 | 141 | 1 | 0 |
| S4-c1 X_all | 2,442 | 4,626 | 1,157 | 1,157 | 1 | 0 |

The clean run produced 28 dispositions, 13 mechanical accepts, and four `SIGNED` slots. The combined verdict was `{'accepted': True, 'blockers': []}`. The ledger listed 42 unreferenced reads, all verified as accounted preparation inspections. The combined report recorded zero unexpected unreferenced reads and zero after-stop dispatches.

The journal and manifest include both sanitized files. The quote report measured 49,471 B and the combined signing report measured 41,142 B, each under 262,144 B. Both passed the test canary checks. After the runner closed the ledger and the caller released it, recovery returned `CLOSED` with zero orphans and the same 42 preparation read sequences.

The frozen quote history row includes the preparation transaction's position from the confirming verbosity-2 block to satisfy the existing registry key schema. The combined report captures the pre-close ledger snapshot, which records `OPEN` on the clean path. The caller owns `ledger.release()` and calls it before `recover(path)`.

## SHA-256 inventory

| Runtime path | Bytes | SHA-256 |
| --- | ---: | --- |
| `R1B2B2_CONTRACT.md` | 25,377 | `8654909964fa031b81ef168de6cdff5ca0e4ae756e65ade95eb9b65846a786e7` |
| `paper01_signing/__init__.py` | 402 | `b00b97aa6c25704ca934d35d056b30603b854466633858523a829e63f77cdde8` |
| `paper01_signing/adapter.py` | 6,341 | `a8c05ed0615ffb236b222c4e5bc1053acdc8b3a6c08e8d3812fdaea0e2391e1d` |
| `paper01_signing/boundary.py` | 5,255 | `f8a5cacf6d50f089965256ae2a1699ecad1dd43c5ece779c615a406f2cf39b16` |
| `paper01_signing/preparation.py` | 10,773 | `0b5b08bece23ef1c5e55d9b558bc72e91939a6a2214e574eed0a5ea24eb32318` |
| `paper01_signing/report.py` | 9,630 | `d7d1840fbff520d3b35824b876ad3c1ab198c110f6f1ce85804b1525d0095d35` |
| `paper01_signing/validation.py` | 3,774 | `b08f62ab6dc52833c647097f186d033a920c424ad1483529867097eba1480d93` |
| `tests_signing/__init__.py` | 1,888 | `a2e3fe181c31ca073e6d96981883ed006bf6b49164cb90feaece22853dcf30b6` |
| `tests_signing/mock_core.py` | 18,515 | `537e7eba78650ca249f388f8fec288956008cfb4ea537b1f9bc1477ef692172c` |
| `tests_signing/test_end_to_end.py` | 6,385 | `8d4d173d70134bddb10567c6f99c556652676f9904956665c32a260bba26f607` |
| `tests_signing/test_negative_and_blindness.py` | 19,677 | `6597f05af85ac56b376622a8ed39f272501334b563d103f3bf43596082dd1c1a` |

The finalized report’s full-file SHA-256 is recorded in the dated entry in `PROGRESS.md`.
