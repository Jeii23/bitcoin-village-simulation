# Slice R2 live O9 report

2026-11-27 · Pinned base `1021d3543779afe605e1414e5955b1e2e1fbc696` · CLOSED (Pair 329 unanimous dual approval)

Bitcoin Core v30.3 produced **28 quote dispositions**, **4 signed checks**, and **12 clean daemon launches** in the designated authoritative run. The signing runner returned {"accepted": true, "blockers": []}. Live acceptance was **true** with live blockers []. Recovery returned **CLOSED** with zero orphans. The only broadcast was the declared preparation transaction.

## Run inventory

The first full live test ran before the package met its byte limit. It also established that the owned Core exposes a POSIX write lock in the matching fdinfo record. The final adapter requires that lock record before authentication and fits the package limit. One full run after that code freeze is the designated authoritative run. Both full runs are retained, including the independent draw and signature measurements from each.

| Run | Code digest | Evidence inventory SHA-256 | Recovery result SHA-256 | Result |
| --- | --- | --- | --- | --- |
| Pre-freeze live test | da0735a7e8be0965afc90fe0835e4a7851f7f24d9dfb323b10383ff822ec392b | 71a0b8e2531c1c84b3c49e125b87b4683bbefb0b75e951847104de9594433abd | 0e56fe849f907960ccfe36e5d05ff4375c2f488f4ff95149c458f8a9c95c2edc | CLOSED, live acceptance true, 763 files |
| Authoritative | cb61be320aac79520989242337abc30df99012debb778cebe8e6067b2c4039e6 | a7a63eaa92f0ec141729613dee1713965cd19ccdaa8f1f225190b381d877ee55 | 037402dfe6828eedf8aad9a2cce475fe5bd3a73fbf57136da59701c1570b51b1 | CLOSED, live acceptance true, 763 files |

- [Pre-freeze evidence](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-pre-freeze)
- [Authoritative evidence](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-authoritative)

Both ledgers recorded on a fresh directory under /dev/shm with measured fs_model=tmpfs. Export copied each released and recovered ledger byte-for-byte to /home with owner-only permissions, per-file SHA-256 and file/directory fsync. Recovery returned the same result on source and export. Evidence on tmpfs was volatile until export.

The first isolation-only development suite passed five tests and hit an IPv4 bind error from a socket in TIME_WAIT in the occupied-port test. The test listener now sets SO_REUSEADDR. That development suite used disposable daemon roots and generated no O9 ledger. The pre-freeze and authoritative suites each passed all seven live tests in 199.129 s and 174.625 s, respectively. The unclean-exit test deliberately killed and reaped its own separate test daemon.

## Quote predictions and observed funding

D is the automatic draw, X_D binds that draw, X_all submits all sixteen S4 inputs, and X_short submits u01 alone. Fee and change are in satoshis. The selected set for a bound exact-D construction follows its D outcome. The quote-only report retained its expected signing and preparation-read blockers. The combined signing report accounted for those preparation reads and evaluated the four signing checks.

| Context | Intent | Request | Outcome | Prediction | Fee | Change | Modeled vB | Selected |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1-c10 | I1 | D | PROPOSAL | match | 350 | — | 245 | u2, u3, u4 |
| S1-c10 | I1 | X_D | PROPOSAL | match | 350 | — | 245 | u2, u3, u4 |
| S1-c1 | I1 | D | PROPOSAL | match | 110 | — | 110 | u1 |
| S1-c1 | I1 | X_D | PROPOSAL | match | 110 | — | 110 | u1 |
| S2-c10 | I2 | D | PROPOSAL | match | 150 | — | 110 | u1 |
| S2-c10 | I2 | X_D | PROPOSAL | match | 150 | — | 110 | u1 |
| S2-c1 | I2 | D | PROPOSAL | match | 150 | — | 110 | u1 |
| S2-c1 | I2 | X_D | PROPOSAL | match | 150 | — | 110 | u1 |
| S3-c10 | I3-below | D | PROPOSAL | match | 1120 | — | 110 | u1 |
| S3-c10 | I3-below | X_D | PROPOSAL | match | 1120 | — | 110 | u1 |
| S3-c10 | I3-at | D | PROPOSAL | match | 141 | 980 | 141 | u1 |
| S3-c10 | I3-at | X_D | PROPOSAL | match | 141 | 980 | 141 | u1 |
| S3-c10 | I3-above | D | PROPOSAL | match | 141 | 981 | 141 | u1 |
| S3-c10 | I3-above | X_D | PROPOSAL | match | 141 | 981 | 141 | u1 |
| S3-c1 | I3-below | D | PROPOSAL | match | 1120 | — | 110 | u1 |
| S3-c1 | I3-below | X_D | PROPOSAL | match | 1120 | — | 110 | u1 |
| S3-c1 | I3-at | D | PROPOSAL | match | 141 | 980 | 141 | u1 |
| S3-c1 | I3-at | X_D | PROPOSAL | match | 141 | 980 | 141 | u1 |
| S3-c1 | I3-above | D | PROPOSAL | match | 141 | 981 | 141 | u1 |
| S3-c1 | I3-above | X_D | PROPOSAL | match | 141 | 981 | 141 | u1 |
| S4-c10 | I4 | D | PROPOSAL | not_predicted | 987 | — | 923 | u01, u02, u04, u05, u06, u07, u08, u09, u10, u13, u14, u15, u16 |
| S4-c10 | I4 | X_all | PROPOSAL | match | 1157 | 5830 | 1157 | u01, u02, u03, u04, u05, u06, u07, u08, u09, u10, u11, u12, u13, u14, u15, u16 |
| S4-c10 | I4 | X_D | PROPOSAL | not_predicted | 987 | — | 923 | u01, u02, u04, u05, u06, u07, u08, u09, u10, u13, u14, u15, u16 |
| S4-c10 | I4 | X_short | UNRESOLVED | match | — | — | — | — |
| S4-c1 | I4 | D | PROPOSAL | not_predicted | 987 | — | 923 | u01, u02, u04, u05, u06, u07, u08, u09, u10, u13, u14, u15, u16 |
| S4-c1 | I4 | X_all | PROPOSAL | match | 1157 | 5830 | 1157 | u01, u02, u03, u04, u05, u06, u07, u08, u09, u10, u11, u12, u13, u14, u15, u16 |
| S4-c1 | I4 | X_D | PROPOSAL | not_predicted | 987 | — | 923 | u01, u02, u04, u05, u06, u07, u08, u09, u10, u13, u14, u15, u16 |
| S4-c1 | I4 | X_short | UNRESOLVED | match | — | — | — | — |

Pre-freeze differences from the authoritative table are listed below. All other listed quote fields agreed.

| Context | Intent | Request | Outcome | Prediction | Fee | Change | Modeled vB | Selected |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S4-c10 | I4 | D | PROPOSAL | not_predicted | 987 | — | 923 | u01, u02, u04, u05, u06, u07, u09, u10, u11, u12, u14, u15, u16 |
| S4-c10 | I4 | X_D | PROPOSAL | not_predicted | 987 | — | 923 | u01, u02, u04, u05, u06, u07, u09, u10, u11, u12, u14, u15, u16 |
| S4-c1 | I4 | D | PROPOSAL | not_predicted | 987 | — | 923 | u01, u02, u04, u05, u06, u07, u09, u10, u11, u12, u14, u15, u16 |
| S4-c1 | I4 | X_D | PROPOSAL | not_predicted | 987 | — | 923 | u01, u02, u04, u05, u06, u07, u09, u10, u11, u12, u14, u15, u16 |

The four S4 D and X_D identities had no pinned numerical prediction. The sample shows one automatic draw per S4 setting and per run.

Exact Core JSON-RPC errors returned with HTTP 200, inspected through Ledger.raw_error_of(). Because protected `paper01_runtime/envelope.py:8` fixes `FAILURES = ()`, the durable coverage record classifies these confirmed Core `-4` refusals under the stored label `UNRESOLVED / transport_unknown` while counting them as prediction matches; pinning exact Core failure pairs is deferred to a prospective future slice.

| Run | Context | Code | Message |
| --- | --- | --- | --- |
| Pre-freeze | S4-c1 | -4 | The preselected coins total amount does not cover the transaction target. Please allow other inputs to be automatically selected or include more coins manually |
| Pre-freeze | S4-c10 | -4 | The preselected coins total amount does not cover the transaction target. Please allow other inputs to be automatically selected or include more coins manually |
| Authoritative | S4-c1 | -4 | The preselected coins total amount does not cover the transaction target. Please allow other inputs to be automatically selected or include more coins manually |
| Authoritative | S4-c10 | -4 | The preselected coins total amount does not cover the transaction target. Please allow other inputs to be automatically selected or include more coins manually |

## Signing and PSBT measurements

Each signed slot passed transaction shape, value conservation, Core decoded size agreement, and testmempoolaccept. Acceptance uses inclusive weight/vsize limits. The realized rate is reported as the measured fee divided by vsize, in sat/vB.

| Run | Slot | Status | Bytes | WU | Max WU | vB | Max vB | Fee | Rate | Excess sats | Allowed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pre-freeze | preparation | SIGNED | 873 | 3165 | 3165 | 792 | 792 | 1000 | 1000/792 | 208 | True |
| Pre-freeze | S1-c1 D no-change | SIGNED | 191 | 437 | 437 | 110 | 110 | 110 | 110/110 | 0 | True |
| Pre-freeze | S3-c10 I3-at D | SIGNED | 222 | 561 | 561 | 141 | 141 | 141 | 141/141 | 0 | True |
| Pre-freeze | S4-c1 X_all | SIGNED | 2442 | 4626 | 4626 | 1157 | 1157 | 1157 | 1157/1157 | 0 | True |
| Authoritative | preparation | SIGNED | 873 | 3165 | 3165 | 792 | 792 | 1000 | 1000/792 | 208 | True |
| Authoritative | S1-c1 D no-change | SIGNED | 191 | 437 | 437 | 110 | 110 | 110 | 110/110 | 0 | True |
| Authoritative | S3-c10 I3-at D | SIGNED | 222 | 561 | 561 | 141 | 141 | 141 | 141/141 | 0 | True |
| Authoritative | S4-c1 X_all | SIGNED | 2442 | 4626 | 4626 | 1157 | 1157 | 1157 | 1157/1157 | 0 | True |

Both runs charged four signing attempts, with zero validation broadcasts. The preparation rate exceeds 1 sat/vB because its fee was fixed at 1,000 sats.

- Pre-freeze had 13 mechanical accepts, 42 accounted preparation reads, 0 unexpected unreferenced reads, prediction counts {"match": 24, "not_predicted": 4}, and acceptance {"accepted": true, "blockers": []}.
- Authoritative had 13 mechanical accepts, 42 accounted preparation reads, 0 unexpected unreferenced reads, prediction counts {"match": 24, "not_predicted": 4}, and acceptance {"accepted": true, "blockers": []}.

Funding PSBT metadata types below were read from retained raw results. PSBT bytes, scripts and key contents remain in private evidence.

| Run | Global key types | Input key types | Output key types | Replies |
| --- | --- | --- | --- | --- |
| Pre-freeze | (0,) | (0, 1) | () | 26 |
| Authoritative | (0,) | (0, 1) | () | 26 |

## P-FROZEN observations

- Pre-freeze retained 34 raw observation wallet-information results. Funding comparisons were {"unchanged": 28}. Changed fields were []. Non-selection wallet bookkeeping changed was false.
- Authoritative retained 34 raw observation wallet-information results. Funding comparisons were {"unchanged": 28}. Changed fields were []. Non-selection wallet bookkeeping changed was false.

The S4 simultaneous funding pair shares a post-funding observation. Its checkpoint cannot attribute a change to either dispatch. The comparison covers retained wallet RPC fields at observation checkpoints. Descriptor and keypool indices, registry-only reservations, and state between checkpoints remain unobserved. Note that `sanitized/s-1444.json` (`paper01_o9_coverage_v1`) retains the inherited `premise_p_frozen` text from protected `paper01_quote/publish.py:12` ("Mock responses cannot establish this premise."); for live runs, the empirical `p_frozen_check` record in `paper01_o9_live_v1` supersedes that inherited mock wording.

## Isolation, timing, and resources

The run used non-root host IPv4 loopback at 127.0.0.1:19443. The PID and network namespace inodes describe the host session. Parent mount/network/PID namespace isolation, the kernel tmpfs mount cap, and cgroup CPU/RAM hard caps were unexercised. Application controls covered the 60-minute ledger deadline, the 120-second startup and 10-second graceful shutdown bounds, and the 2 GiB working-root check. RSS and CPU ticks below are sampled maxima.

- Pre-freeze preparation measured 27883.732 ms including startup. Mining RPCs measured [{"attempt": 170, "elapsed_ms": 400.706}, {"attempt": 194, "elapsed_ms": 123.901}] ms. Full snapshot creation measured 40.536 ms. Wallet-only copies measured {"S1": 0.505, "S2": 0.48, "S3": 0.472, "S4": 0.461} ms. Peaks were 127369619 working-root bytes, 75497472 RSS bytes, and 1428 CPU ticks per daemon at 100 ticks/s.
- Authoritative preparation measured 21669.441 ms including startup. Mining RPCs measured [{"attempt": 170, "elapsed_ms": 300.025}, {"attempt": 194, "elapsed_ms": 84.806}] ms. Full snapshot creation measured 39.653 ms. Wallet-only copies measured {"S1": 0.421, "S2": 0.437, "S3": 0.437, "S4": 0.798} ms. Peaks were 127369527 working-root bytes, 75522048 RSS bytes, and 1113 CPU ticks per daemon at 100 ticks/s.

| Scope | Setting | Startup ms | Restore ms | Shutdown ms | RSS bytes | CPU ticks | RC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| preparation | preparation | 588.317 | — | 210.011 | 75522048 | 1113 | 0 |
| S1-c10 | c10 | 638.245 | 119.687 | 173.562 | 59437056 | 235 | 0 |
| S1-c1 | c1 | 717.389 | 136.272 | 184.856 | 59518976 | 239 | 0 |
| S2-c10 | c10 | 693.539 | 126.155 | 228.797 | 59510784 | 237 | 0 |
| S2-c1 | c1 | 670.97 | 112.69 | 211.105 | 59670528 | 232 | 0 |
| S3-c10 | c10 | 645.435 | 145.081 | 240.004 | 59719680 | 251 | 0 |
| S3-c1 | c1 | 670.919 | 114.408 | 137.037 | 59920384 | 242 | 0 |
| S4-c10 | c10 | 655.212 | 126.637 | 185.228 | 61333504 | 255 | 0 |
| S4-c1 | c1 | 703.152 | 122.028 | 212.824 | 61218816 | 256 | 0 |
| S1-c1 D no-change | c1 | 655.699 | 118.799 | 206.416 | 58949632 | 227 | 0 |
| S3-c10 I3-at D | c10 | 688.87 | 128.029 | 242.577 | 59056128 | 231 | 0 |
| S4-c1 X_all | c1 | 653.471 | 112.837 | 236.108 | 59834368 | 242 | 0 |

Funding time covers per-call process checks and HTTP. Row `exact | 1 | N=11` includes the two `X_short` Core `-4` error replies alongside nine successful exact proposals. Cache time measures post-run durable record retrieval and serialization with no RPC.

| Operation | Input count | N | Min ms | Median ms | Max ms |
| --- | --- | --- | --- | --- | --- |
| automatic | 3 | 1 | 91.178 | 91.178 | 91.178 |
| exact | 3 | 1 | 88.012 | 88.012 | 88.012 |
| automatic | 1 | 9 | 89.08 | 100.228 | 118.644 |
| exact | 1 | 11 | 89.213 | 103.01 | 136.417 |
| automatic | 13 | 2 | 137.465 | 141.425 | 145.385 |
| exact | 16 | 2 | 130.432 | 134.589 | 138.746 |
| exact | 13 | 2 | 108.005 | 122.23 | 136.455 |
| Cache | — | 28 | 1.375 | 3.498 | 14.225 |

Authoritative attestation recorded PID namespace inode 4026531836, network namespace inode 4026531833, and socket UID 1000. Every startup proved the sole owned IPv4 listener and matching lock before authentication. Readiness recorded Core version 300300, networkactive=false, zero connections, synchronized txindex and an empty loaded mempool. Relay and mempool minima were both 0.00000100 BTC/kvB, and .cookie was absent. The c1-only consolidation flag appears in the retained launch arguments and parsed debug lines; discard/dust fee rates and ancestor/descendant limits remain declared Core v30.3 defaults covered by the `LIVE_SETTINGS` hash rather than separately queried RPC fields. All launches used fresh per-role passwords, and the disclosure scan covered all three sanitized records.

## Pair 329 dual review & closure

Independent dual result review (Claude Opus 5.5 `high` and Gemini 4 Neon `high`, both access audits clean) unanimously returned `APPROVED WITH NON-BLOCKING OBSERVATIONS` (`0 BLOCKER`, `0 IMPORTANT`). Closure fixed `tests_live/test_isolation.py:test_fs_detection` to probe `/proc/mounts` independently of `$HOME` (note: the `tmpfs -> export` round-trip test lives in `tests_live/test_live_o9.py`) and added the reporting clarifications above. All five `paper01_live/*.py` modules remain 100% byte-identical to preserve exact `code_digest` (`cb61be32…`) provenance with the exported authoritative evidence bundle (`r2-authoritative`); minor non-blocking diagnostics (`first_refusal_code` inside mid-phase `check()`, `frozen_digests` key naming, and `ledger.close()` refusal wrapping) are deferred to a future slice.

Clone digest equality was checked 11 times. The five frozen trees reverified after the final shutdown. These copy timings measure offline I/O.

| Frozen tree | SHA-256 | Files | Bytes |
| --- | --- | --- | --- |
| S1 | 4f795b433ff1c1c08df7781b74f9b41affc1d93c2285f825bcfa73aa5b3d9c4d | 20 | 18131120 |
| S2 | 60d205fec03d50651a3d8a2c966c50475bc7a9f61fc1c84b5a197002fd24b784 | 20 | 18131120 |
| S3 | ec4800be42e94092855265b8ddc395f42dc814efec263ec8e66ece616cdf8839 | 20 | 18131120 |
| S4 | 082e39ee8917b4137b13e81dc54dd9584484f242b04edd17b46c2f8305f282f1 | 20 | 18143408 |
| preparation | 4739520dc693f59bb6c500607c4a55f25d1cfb958d2e1413cb8c5ba0572c761a | 24 | 18290864 |

## Verification

- Isolated Python 3.12 with env -i, -s -S -B -P and unittest discovery ran tests_live against the pinned binary. All 7 tests passed on the final code.
- Each prior suite passed under PYTHONHASHSEED=0, 1, and 20261127. Counts per seed were tests 26, tests_durable 40, tests_profile 21, tests_quote 45, tests_signing_durable 33, and tests_signing 23. Totals were 188 per seed and 564 overall, with zero failures, errors, or skips.
- All 45 mutation anchors matched with bad=0. Protected paths have zero diff. R2_CONTRACT.md matches the orchestration original byte-for-byte. Changes are unstaged and uncommitted.
- No bitcoind process or R2-prefixed working root remained after testing. Two earlier-package __pycache__ directories predate R2. R2 generated no bytecode and preserved those pre-existing files under the edit restriction.
- The adapter totals 44,936 bytes across five modules, within the 45,000-byte limit.

## SHA-256 inventory

The pinned Bitcoin Core executable, all modules in the recorded code digest, the test files, and the copied contract are listed below. PROGRESS.md records the SHA-256 of this report.

| Path | SHA-256 |
| --- | --- |
| .tools/bitcoin-core/30.3/linux-amd64/bin/bitcoind | 30d4fa871a5447be1f57f195c3fd021c6fa44f920693aa4650e61769326edca8 |
| paper01_durable/__init__.py | 5b0481de08ae9db9cdd73ed9feede86eeb029d48e20ab213484b2b068598f4f1 |
| paper01_durable/clock.py | f33cb8e898be4eb780d3c0b6d59d9c42d075bfdec846835dee0d2ecd29632950 |
| paper01_durable/common.py | 847b43494c1b6bc8b673547bf847e6eb339fdb762b0d650612d7d8d4d4837055 |
| paper01_durable/derive.py | 9619b8b483c97b4a4ae628644bbe556f45c4519d550187c059f6920a6897fdb5 |
| paper01_durable/derive_signing.py | 288a6ad22607a420cd1d42c81c458a50a4aa8300c44da1cf5a10cb22d8c7c7d8 |
| paper01_durable/journal.py | 42cf969b5365befaf329911c19451bb19f07a0a5f6bb1668a2c69c6cb484e0a4 |
| paper01_durable/ledger.py | 53c70d165a21d4e76d0a8601f242fe2b063ca706153a06a2d66d52cae61146e8 |
| paper01_durable/profile.py | 31501b65b040c92ee7cd7d4910c2b0a08f093ee98a0f9ffaf6ce1cb1e80bbedd |
| paper01_durable/recovery.py | c1b0e2f925a5061650c339d6e9efd7b177258bf3a53bd7e99cb0035c6050fc19 |
| paper01_durable/seals.py | b297b0949392d607a243c7d432db2fb652b18aaac58b59a8437fc2f5f4fe9de2 |
| paper01_durable/store.py | 57b5492273a51ac2f2cb1f14fea1dd41918ec625724fd551400942190b2538a4 |
| paper01_live/__init__.py | 8fe0071f78a76ed3a7db13c2e19ddd1b4bc585985b70336a8694ec1717b336d3 |
| paper01_live/attestation.py | c2a6b6d2b028099b47e3c63e401b277112a28d1106e78b8c1954a47d692a9328 |
| paper01_live/core_process.py | 9a4e887b4688fae52139a683b970dc9055164fa66c506834e2d218bcda501fca |
| paper01_live/http_transport.py | 0651e90e6a53741c04e5ccd71ec216182c73630770e5df9e8e45a0fd3f689786 |
| paper01_live/live_runner.py | 6e5955d9678aa1962ee0dde33c0c88469df3ff1b28fb50bfe2e90a90eaf37873 |
| paper01_quote/__init__.py | 3182f79d1405680d9b886839929eba95714c03b64c707e0c4b9728a7894361b5 |
| paper01_quote/adapter.py | 80a0cbccf2010f32fa4393fd8ba4dd183477999344665c53fbf1dccead2e90d4 |
| paper01_quote/boundary.py | 851d2e41711aab443cc370f0916234a81b06e1aa5e94262cf3d802dd11d708fa |
| paper01_quote/coordinator.py | 45f3110e15fdef4c16ee016a6d8fdc6ff2e47cfb2827883362f30e35e36ed6b5 |
| paper01_quote/funding.py | f531004dfd34cd1a3b48e89b89b095e475cab1f10291b974927f075684ce5490 |
| paper01_quote/publish.py | f9654a066a8ceaa27bb9e7260176a7c764f50fe74df9fa615d99bb8803c5d82c |
| paper01_runtime/__init__.py | 3316e95609ba38cf32796e009bfb18881a6bc630325d95b6cf5904aa53d75ee6 |
| paper01_runtime/catalogue.py | 06a6b4f926c41c8229647e5559a70626f4d967d80ba1e32a00e83ea3d9e6c245 |
| paper01_runtime/eligibility.py | 12cf9afb82ddca0fa1081195edb50193ed1cea88f6e7141910a6268b14caa56a |
| paper01_runtime/envelope.py | 4cc07c84a51c5d66f3bb454ef3d08ba7ec3daf344a0670d6bd87a789f943f639 |
| paper01_runtime/funded.py | fccd1f43cb846ffbe252db570a182af4dce3ec91de75fd8ec8e0b7feb4302249 |
| paper01_runtime/inventory.py | 66822975ee7313b2d21ddb83b6285e8bb3c9fd0614cb81c9d982c3dbde2ded98 |
| paper01_runtime/keys.py | e6d760777d5c41a0c8bf1f70c5133705dccd6fbe1d8a4cd71a3926272a67db85 |
| paper01_runtime/psbt.py | e6fe6ef19ca69a9bfa382b25addc558fc4c59abbf9f46c9946b0a54ab330f4bd |
| paper01_runtime/records.py | 9f51cc2be95542b059fd653b3189b6acdea2e4091d38c5e05859b12ffb1b8a12 |
| paper01_runtime/rpc_contract.py | 3129583ffab8e6080807361cac9be9e789e4c9a472d08a60fd2e333c67c56857 |
| paper01_signing/__init__.py | b00b97aa6c25704ca934d35d056b30603b854466633858523a829e63f77cdde8 |
| paper01_signing/adapter.py | a8c05ed0615ffb236b222c4e5bc1053acdc8b3a6c08e8d3812fdaea0e2391e1d |
| paper01_signing/boundary.py | f8a5cacf6d50f089965256ae2a1699ecad1dd43c5ece779c615a406f2cf39b16 |
| paper01_signing/preparation.py | 0b5b08bece23ef1c5e55d9b558bc72e91939a6a2214e574eed0a5ea24eb32318 |
| paper01_signing/report.py | d7d1840fbff520d3b35824b876ad3c1ab198c110f6f1ce85804b1525d0095d35 |
| paper01_signing/validation.py | b08f62ab6dc52833c647097f186d033a920c424ad1483529867097eba1480d93 |
| tests_live/__init__.py | f51c96421b7b095d143f9326ffaa43f3d6a25e55dfe90d551ef356856c247ada |
| tests_live/test_isolation.py | a330ef552b8346d34adb6a8e6a802067f4ce00e10b92eda4abbf9c5c266c53d7 |
| tests_live/test_live_o9.py | 2953d63a9f98924d2efb3deebdb50061ae909da659d3005df17ac2502c0f2fa1 |
| R2_CONTRACT.md | 96d6c57659e5692905f67fac285a6167a48e87943753917fe2e940b6d57ba97e |

Each linked manifest inventories every named ledger payload. Its own SHA-256 and both journal SHA-256s complete the per-file inventory. The three sanitized payloads are also listed for lookup.

### Pre-freeze evidence

[Ledger manifest](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-pre-freeze/manifest.json) inventories 760 payloads.

| Evidence path | SHA-256 |
| --- | --- |
| [journal/dispatch.log](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-pre-freeze/journal/dispatch.log) | 5e7629303c7e1fcec20df46ff4cfbd22a78d3638e2dd8726e2022b70d08b09a3 |
| [journal/failure.reserve](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-pre-freeze/journal/failure.reserve) | e3ca7e49d4e200db766ef3c043ecbffab22040a82625046f9132e866875dd60e |
| [manifest.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-pre-freeze/manifest.json) | b9b6d0fa136d36748613411b255f3a49d0e5f0d6be8dcdba01ce8fcc77481320 |
| [sanitized/s-1444.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-pre-freeze/sanitized/s-1444.json) | 2b667181c405c59e967a1e928a45daa6a19eef41c30d1f91d8d081f87f5d09ac |
| [sanitized/s-1583.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-pre-freeze/sanitized/s-1583.json) | f95b9accf131ed3934622893df2aa8a005dc14e3c4d4081cb3febca4c856623d |
| [sanitized/s-1584.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-pre-freeze/sanitized/s-1584.json) | 0f2871556d65c42073a7a7cf423b1eba76118e4c2ed224d3faf09792fc107fd2 |

### Authoritative evidence

[Ledger manifest](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-authoritative/manifest.json) inventories 760 payloads.

| Evidence path | SHA-256 |
| --- | --- |
| [journal/dispatch.log](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-authoritative/journal/dispatch.log) | 568efdfc070e6af62a4fe888c5fc674830956c2fe4aa330d275d460c78bb66e8 |
| [journal/failure.reserve](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-authoritative/journal/failure.reserve) | c995fbb083f60e217cc409b8715c0a0c5a14acfdb347f1a398688cf11eea3d24 |
| [manifest.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-authoritative/manifest.json) | 463dd609f68c5ba7426852d918be5ea123c885096ddbe52e571fcf84f5ecb01a |
| [sanitized/s-1444.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-authoritative/sanitized/s-1444.json) | 5ea1b69500acaba5dbd343dab67bb5d4dd180d4489e9df9026a06505f5bcb723 |
| [sanitized/s-1583.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-authoritative/sanitized/s-1583.json) | 83cd803685b8e780a30747c74ed824d3b9cbb6833c20d177129b231614f4cf62 |
| [sanitized/s-1584.json](/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-authoritative/sanitized/s-1584.json) | d67617d4dba3f3591054b07d9699f9febe343f075c62d85408fd68feb4c605bb |
