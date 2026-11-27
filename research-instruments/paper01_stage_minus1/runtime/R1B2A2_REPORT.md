# R1b-2a2 delivery report

## Verification

Isolated Python 3.12 with `-s -S -B -P` across three `PYTHONHASHSEED` values (`0`, `1`, `20261127`) passed all 132 tests on every seed with zero failures, errors, or skips.

| Suite | Tests |
| --- | ---: |
| `tests` | 26 |
| `tests_durable` | 40 |
| `tests_profile` | 21 |
| `tests_quote` | 45 |

All six quote modules passed the AST import boundary check. All eight retained profile fixtures matched `SHA256SUMS`. All 45 seeded mutation anchors matched their exact recorded counts (`bad=0`). Protected files (`paper01_static/observers.py`, `metrics.py`, 25 observer fixtures, `paper01_runtime/`, `tests/`, `tests_durable/`, `tests_profile/`) are unchanged from base `f4e1091`.

## Dual Independent Review & Closure (Pair 323)

Independent read-only dual result review across two model families external to the Codex developer (**Claude Opus 5.5 `high`** and **Gemini 4 Neon `xhigh`**, both access audits CLEAN with 0 outside hits) returned unanimous `APPROVED WITH NON-BLOCKING OBSERVATIONS` (0 BLOCKER, 0 IMPORTANT). Bounded closure updates folded all non-blocking observations plus the R1b-2b integration hook:
- `coordinator.py`: added `run_incomplete` blocker on non-stop/non-disclosure `run_all()` aborts, added `close=True` parameter to `run_all(close=True)` so R1b-2b validation signing can run in the same open store, and refused direct `fund()` observation while a funding attempt is `DERIVED_UNRESOLVED` in context.
- `adapter.py` / `funding.py`: tracked `Dispatch.sent` so zero-send pre-send `INTERNAL` refusals do not issue wasted observation reads while partial S4 sends still observe; checked runner-level `_flights` in `_reject_bound_in_flight`.
- `tests_quote/test_views_and_verdict.py`: added 3 regression tests covering `run_incomplete`, `run_all(close=False)`, and pre-send `INTERNAL` non-observation.
- `R1B2A2_CONTRACT.md`: aligned the 3 minor contract-text errata (`X_D` before `X_short` in S4 matching P2, 10 change proposals in Q1, `tag` in base view keys).

## Mock P2 result and limits

The runner reproduced the journal byte prefixes and referenced payloads through `gate_done` at sequence 1174 using the pinned P2 fixture, accounting for the fixture's documented environment-specific OPEN fields. It persisted a 51,562-byte coverage report, then closed and recovered with status `CLOSED`. Coverage SHA-256 is `960a4adc6471cb3b0c69c55a57a731688d27f95ef538f252445043cd4cc5ce1f`.

The run recorded 28 dispositions, 27 funding sends, one zero-send alias, 513 read sends, zero unreferenced reads, and 13 mechanical accepts. Every disposition had one sequential and two concurrent retrieval probes with identical pre-accept view digests. Each S4 setting had two concurrently dispatched cold keys with one coalesced waiter per key and one shared post-funding observation.

Scientific acceptance remains blocked by `signing_checks_not_implemented` on P2 until Slice R1b-2b completes the four signing/size/policy checks. Mocks assume P-FROZEN during observation and concurrent funding. Real Core selection, signing, isolation, and unobserved keypool, descriptor, and registry-only reservation state remain outside the measured result.

## File inventory

The six quote modules total **37,274 bytes** against a 42,000-byte ceiling. The eight durable modules in the contract baseline total **116,948 bytes**, up **4,779 bytes** from 112,169. Including `__init__.py` and `seals.py`, the complete durable package totals **118,936 bytes**, below 121,169.

| Runtime-relative file | Bytes | SHA-256 |
| --- | ---: | --- |
| `R1B2A2_CONTRACT.md` | 27,132 | `fcccccdb0ee0d5bf68f1fc48c1e234a89ac8116833773d62e5de8a820533424b` |
| `paper01_durable/__init__.py` | 202 | `5b0481de08ae9db9cdd73ed9feede86eeb029d48e20ab213484b2b068598f4f1` |
| `paper01_durable/clock.py` | 3,663 | `f33cb8e898be4eb780d3c0b6d59d9c42d075bfdec846835dee0d2ecd29632950` |
| `paper01_durable/common.py` | 2,462 | `36254dcd08b792c9fdb09a017701d83010344df4c04aa6d7658e2d039e526f74` |
| `paper01_durable/derive.py` | 19,124 | `9619b8b483c97b4a4ae628644bbe556f45c4519d550187c059f6920a6897fdb5` |
| `paper01_durable/journal.py` | 5,417 | `42cf969b5365befaf329911c19451bb19f07a0a5f6bb1668a2c69c6cb484e0a4` |
| `paper01_durable/ledger.py` | 36,343 | `84a9229a86dd1de41933196e5ce9be12ed7f4f201c9308e9c4413b71f1cb177a` |
| `paper01_durable/profile.py` | 17,406 | `123017bc6c44ab9340f1e15be9d85f00d2b8d1a5f62f941c58ca22dec98ad381` |
| `paper01_durable/recovery.py` | 21,432 | `e40cc67d4303cc419e3b03ac77c502acb56ae8c1e4e8916b3aa15b6bd4576d86` |
| `paper01_durable/seals.py` | 1,786 | `038bebc7e5858063d7ca8149a806820ff803a5cc3e6ef7ce6945b5370987e81c` |
| `paper01_durable/store.py` | 11,101 | `57b5492273a51ac2f2cb1f14fea1dd41918ec625724fd551400942190b2538a4` |
| `paper01_quote/__init__.py` | 264 | `3182f79d1405680d9b886839929eba95714c03b64c707e0c4b9728a7894361b5` |
| `paper01_quote/adapter.py` | 6,508 | `80a0cbccf2010f32fa4393fd8ba4dd183477999344665c53fbf1dccead2e90d4` |
| `paper01_quote/boundary.py` | 2,320 | `851d2e41711aab443cc370f0916234a81b06e1aa5e94262cf3d802dd11d708fa` |
| `paper01_quote/coordinator.py` | 11,024 | `45f3110e15fdef4c16ee016a6d8fdc6ff2e47cfb2827883362f30e35e36ed6b5` |
| `paper01_quote/funding.py` | 9,794 | `f531004dfd34cd1a3b48e89b89b095e475cab1f10291b974927f075684ce5490` |
| `paper01_quote/publish.py` | 7,364 | `f9654a066a8ceaa27bb9e7260176a7c764f50fe74df9fa615d99bb8803c5d82c` |
| `tests_quote/__init__.py` | 3,036 | `843db97a06eb120aef9405e680428fdf67ed50bca9a2fa76aa4e2ba73faa5b98` |
| `tests_quote/test_adapter.py` | 6,145 | `af8f537a7046e6377bdd7b5d23c30de1157da1e10c5144deae10bd9fcb2f8c2d` |
| `tests_quote/test_concurrency.py` | 10,722 | `324b10624c25068bc1aa64f700231a604749527ab1c41d9e1a9b4c73449cfec1` |
| `tests_quote/test_golden_p2.py` | 3,953 | `b90635dabb410233bed8cf0af15c8ff61a0e5b947f1057a55e61134581f1ee75` |
| `tests_quote/test_queries.py` | 5,654 | `fbda6a684ffa15cb9135a0e119db8bed1ecadfeae5db2504c46309a6795f4ed3` |
| `tests_quote/test_views_and_verdict.py` | 12,550 | `5595e652483997bdb23cc385d8ca4ca1a0bded9ede577370a034d21970ca8c3e` |
