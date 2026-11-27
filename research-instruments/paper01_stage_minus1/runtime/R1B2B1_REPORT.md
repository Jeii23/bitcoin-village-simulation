# Slice R1b-2b1 implementation & closure report

2026-11-27. Implemented on `main` at `71fe36febfeca7a94514583e4875cc5f3b8e8a22` and closed after Pair 325 dual independent result review (**Claude Opus 5.5 `high`** + **Gemini 4 Neon `xhigh`**, both access audits verified clean).

The opt-in signing profile (`paper01_o9_signing_profile_v1`) derives all four signing outcomes from retained RPC responses, journals preparation and validation gates, seals, and mutations, replays owed terminal and stop frames, and exposes the five locked read-only signing queries.

## Pair 325 Dual Review & Closure Repair

- **Claude Opus 5.5 (`high`):** `APPROVED WITH NON-BLOCKING OBSERVATIONS` (0 BLOCKER, 0 IMPORTANT, 0 MINOR, 6 OPTIONAL).
- **Gemini 4 Neon (`xhigh`):** caught 1 `IMPORTANT` replay-integrity defect in `recovery.py:236-237` (overly broad `if model.signing_profile and failed_append: pending_stop = None` allowing forged `JOURNAL_FAILURE`/`STORE_IDENTITY` stops to swallow owed stops when `owed_frame` is False) and 1 `MINOR` test-coverage gap.
- **Closure fix applied:** deleted lines 236–237 in `paper01_durable/recovery.py` (-65 B; genuine failed-`TERMINAL` append remains accepted via `owed_frame and failed_append`), and added 3 regression tests (`test_forged_failed_append_stop_rejected_and_real_failed_terminal_accepted`, `test_derive_signing_ast_purity`, `test_signed_psbt_explicit_prevouts_binding`).

## Verification

Each suite ran under isolated Python 3.12 with `env -i`, `-s -S -B -P`, and each of the three hash seeds (`0`, `1`, `20261127`).

| Suite | Seed 0 | Seed 1 | Seed 20261127 |
| --- | ---: | ---: | ---: |
| `tests` | 26 | 26 | 26 |
| `tests_durable` | 40 | 40 | 40 |
| `tests_profile` | 21 | 21 | 21 |
| `tests_quote` | 45 | 45 | 45 |
| `tests_signing_durable` | 33 | 33 | 33 |
| **Total** | **165** | **165** | **165** |

All runs had zero failures, errors, and skips. All 45 seeded mutation anchors matched (`bad=0`). AST purity check passed. Protected files are unchanged.

## Byte budgets

| Module | Base bytes | Current bytes |
| --- | ---: | ---: |
| `common.py` | 2,462 | 2,821 |
| `seals.py` | 1,786 | 3,469 |
| `ledger.py` | 36,343 | 47,005 |
| `profile.py` | 17,406 | 21,665 |
| `recovery.py` | 21,432 | 22,334 |
| **Five-module total** | **79,429** | **97,294** |

Five-module growth is **17,865 B** against the +18,000 B limit (combined limit 97,429 B).
`derive_signing.py` is **17,972 B** against the 18,000 B limit.

## Limits

Verification used synthetic RPC responses and local journal replay. Live Bitcoin Core dispatch, the signing adapter, and the runner are R1b-2b2 / R2 work.
For preparation, the manifest binds the coinbase value and outpoint; a retained matching `gettxout` read before signing supplies its script (failing closed if absent).
The preparation DONE gate verifies one returned block hash from a successful mining call begun after the verified broadcast outcome; explicit confirmation reads are added in R1b-2b2.

## Runtime SHA-256 inventory

| Runtime path | SHA-256 |
| --- | --- |
| `R1B2B1_CONTRACT.md` | `143cd1bc2972afd00537926491cc053718782367901fc9002e9f720aebba52c6` |
| `paper01_durable/common.py` | `847b43494c1b6bc8b673547bf847e6eb339fdb762b0d650612d7d8d4d4837055` |
| `paper01_durable/derive_signing.py` | `288a6ad22607a420cd1d42c81c458a50a4aa8300c44da1cf5a10cb22d8c7c7d8` |
| `paper01_durable/ledger.py` | `53c70d165a21d4e76d0a8601f242fe2b063ca706153a06a2d66d52cae61146e8` |
| `paper01_durable/profile.py` | `31501b65b040c92ee7cd7d4910c2b0a08f093ee98a0f9ffaf6ce1cb1e80bbedd` |
| `paper01_durable/recovery.py` | `c1b0e2f925a5061650c339d6e9efd7b177258bf3a53bd7e99cb0035c6050fc19` |
| `paper01_durable/seals.py` | `b297b0949392d607a243c7d432db2fb652b18aaac58b59a8437fc2f5f4fe9de2` |
| `tests_profile/test_inventory.py` | `aa051e58e545faccf6220642733989b6525d001baba5256d33a8f55223143248` |
| `tests_signing_durable/__init__.py` | `0a3ddcac50e5ca78d395c626323407d0ae8c0f375e0a9f950ffaca5bb4fc63ec` |
| `tests_signing_durable/test_derive_signing.py` | `09a7320f05a5509338e58e842aff1b66b639c9abc5db79fc3a6b23ab6f715f92` |
| `tests_signing_durable/test_mutations_and_gates.py` | `a937db7b91ade5299d1ab78dbe6d42661cc4a33594525cf599616eb641f78691` |
| `tests_signing_durable/test_signing_lifecycle.py` | `9024f7881985625aad0f584fecbcee11d61edb890d709c33e1d1d81b2ae5b349` |
