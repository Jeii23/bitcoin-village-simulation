# Slice R2 Contract — Live Bitcoin Core v30.3 Regtest Adapter & O9 Prototype Execution (`paper01_live`)

- **Status:** **FINAL** (Pair 328 dual contract review folded: Codex `gpt-6.2-sol` `high` + Claude `claude-sonnet-5-5` `high`).
- **Pinned Base Commit:** `1021d3543779afe605e1414e5955b1e2e1fbc696` (`bitcoin-village-simulation` `main`, Slice R1b-2b2 CLOSED).
- **Parent Specs:** `spec/o9_prototype_cases.md`, `spec/rpc_allowlist.md`, `spec/isolation_inventory.md`, `spec/source_evidence.md`, `runtime/R1B2A2_CONTRACT.md`, `runtime/R1B2B1_CONTRACT.md`, `runtime/R1B2B2_CONTRACT.md`.
- **Objective:** Connect the verified offline O9 stack (`paper01_runtime`, `paper01_durable`, `paper01_quote`, `paper01_signing`) to the pinned **Bitcoin Core v30.3** daemon (`.tools/bitcoin-core/30.3/linux-amd64/bin/bitcoind`, SHA-256 `30d4fa871a5447be1f57f195c3fd021c6fa44f920693aa4650e61769326edca8`) on isolated local regtest loopback (`127.0.0.1:19443`), execute the bounded O9 prototype end-to-end against real `bitcoind`, and capture the first **real empirical Bitcoin Core v30.3 data** for Paper 1 Stage -1a.
- **Declared Operational Scope (Honest Boundary — NO Fake Sandbox Claims):**
  - Slice R2 runs on **host loopback (`127.0.0.1:19443`)** inside the operator's non-root user environment (without rootless `unshare` mount/network/PID namespace or `systemd-run --scope` cgroup kernel enforcement). Therefore:
    - Attested `pid_ns_inode` and `net_ns_inode` are the host's namespace inodes; `R2_REPORT.md` and `paper01_o9_live_v1` explicitly record this scope boundary and list the unexercised parent isolation controls (mount/net/PID namespaces, kernel tmpfs mount cap, cgroup CPU/RAM hard caps) rather than claiming full sandbox containment.
    - Application-enforced monotonic deadline (60 min total from anchor, 120s startup, 10s graceful shutdown), 2 GiB working-root storage ceiling check, RSS/CPU process monitoring, per-context independent `rpcauth` + Core server-side `rpcwhitelist`, pre-authentication `/proc/<pid>` ownership/listener/lock attestation, and immutable offline snapshot verification ARE enforced live in Slice R2.
    - Because host `/` and `/home` are `btrfs` while `paper01_durable/clock.py:28` accepts only `('ext4', 'xfs', 'tmpfs')`, live ledger recording runs in a fresh `tmpfs` directory outside `R` (with truthful `fs_model='tmpfs'`, never hardcoded), and optionally exports byte-for-byte (`0700`/`0600`, `fsync`, per-file SHA-256 + `recover()` parity check) to a durable destination on `/home` after `release()` and `recover()`. Evidence is explicitly declared **not host-crash durable until exported**.

---

## 1. Strict Additive Scope & Protected Boundaries

- **Zero modifications** to any earlier package, test suite, or protected file:
  - `paper01_static/*` (`observers.py`, `metrics.py`, 25 observer fixtures, pinned notes)
  - `paper01_runtime/*`, `paper01_durable/*`, `paper01_quote/*`, `paper01_signing/*`
  - `tests/*`, `tests_durable/*`, `tests_profile/*`, `tests_quote/*`, `tests_signing_durable/*`, `tests_signing/*`
  - All Phase 1–5 files, Docker files, `bitcoin.conf`, and `secrets/`.
- **Authorized deliverables ONLY:**
  1. `research-instruments/paper01_stage_minus1/runtime/paper01_live/` (**≤ 5 modules, ≤ 45,000 bytes total**):
     - `__init__.py` (exports: `LiveRefusal`, `HttpTransport`, `CoreManager`, `run_live_o9`)
     - `http_transport.py`
     - `attestation.py`
     - `core_process.py`
     - `live_runner.py`
  2. `research-instruments/paper01_stage_minus1/runtime/tests_live/`:
     - `__init__.py`
     - `test_isolation.py`
     - `test_live_o9.py`
  3. `research-instruments/paper01_stage_minus1/runtime/R2_CONTRACT.md` (byte-identical to this FINAL contract)
  4. `research-instruments/paper01_stage_minus1/runtime/R2_REPORT.md` (full real empirical Bitcoin Core v30.3 results, authoritative run record, P-FROZEN accounting, timings, storage/RSS/CPU, declared scope boundaries, SHA-256 inventory)
  5. One dated summary entry appended to `PROGRESS.md`.
- **Standard library only** (plus existing `paper01_runtime`, `paper01_durable`, `paper01_quote`, `paper01_signing`). Zero third-party packages. Zero `shell=True`. Zero calls to `bitcoin-cli`.

---

## 2. Module Contracts

### 2.1 `http_transport.py` — Thread-Safe IPv4-Literal HTTP JSON-RPC 2.0 Transport
- `LiveRefusal(Exception)` with `.code: str`.
- `HttpTransport(read_timeout_s=5.0, write_timeout_s=10.0)` implements `send(context, role, route, body, credential_ref) -> bytes` compatible with `paper01_quote.Transport` and `paper01_signing.Transport`.
- **Explicit credential binding API (thread-safe under an internal lock):**
  - `bind_scope(context: str, role_bindings: dict[str, tuple[str, str, str]], expected_identity_check: Callable[[], None] | None = None)`:
    - Maps active `(context, role, credential_ref) -> (username, password)` where `role in ('PREP', 'QUOTE', 'VALID', 'LIFE')`, `username` is strictly `'paper01_preparer' | 'paper01_quoter' | 'paper01_validator' | 'paper01_lifecycle'`, and `credential_ref` is the opaque random token passed to `SigningRunner` (NOT a context name!).
    - Calling `bind_scope(...)` replaces the previous scope's active bindings atomically so a stale context/credential can never authenticate to a new daemon; each of the 3 validation clones rebinds `('validation', 'VALID', credentials['validation'])` to its own fresh clone-specific password!
  - `clear_scope()`: clears all active bindings on daemon stop.
- **Strict transport discipline:**
  - Hardcoded IPv4 literal `'127.0.0.1'` and port `19443` via `http.client.HTTPConnection('127.0.0.1', 19443, timeout=timeout_s)`. Zero DNS, zero redirects, zero proxies, zero retries, zero `urllib`.
  - Fresh `HTTPConnection` per `send()` call, closed in `finally` (thread-safe for `QuoteRunner`'s concurrent S4 two-thread `D` + `X_all` dispatch).
  - HTTP method `'POST'`, header `'Content-Type': 'application/json'`, `'Authorization': 'Basic ' + b64(user + ':' + pw)` computed in-memory only; **never** logs, formats, or leaks credentials/headers in exceptions.
  - Per-call socket timeout derived from role/operation within ledger reserves (`<= 5.0s` for `read`, `<= 10.0s` for `funding`/`signing_call`/`mutation`, optionally capped further by remaining phase deadline).
  - Validates `type(body) is bytes`, `role in ('PREP', 'QUOTE', 'VALID', 'LIFE')`, and `route` is strictly `'/'` or `'/wallet/' + w` for `w in ('technical', 'S1', 'S2', 'S3', 'S4')` (no `..`, no `%`, no query/fragment). Unknown/swapped `(context, role, credential_ref)` raises `TransportError('other')` BEFORE opening any socket.
  - **Bitcoin Core v30.3 JSON-RPC 2.0 HTTP status semantics:**
    - Reads at most `262145` bytes (`resp.read(262145)`); if `len(raw) > 262144`, raises `TransportError('size_limit')`.
    - Valid JSON-RPC 2.0 calls (including application errors such as `-28` warmup and `X_short` insufficient preselected coins!) return **HTTP `200`** with unchanged JSON bytes → return `raw` verbatim!
    - Any non-`200` HTTP status (`401`, `403`, `404`, `500`, `503`) raises `TransportError('other')` without leaking credentials!
    - `TimeoutError` / `socket.timeout` → `TransportError('timeout')`; `OSError` / `http.client.HTTPException` → `TransportError('connection')`.
- Also exposes `probe_raw(username, password, route, body, timeout_s=5.0, *, identity_check=None) -> tuple[int, bytes]`:
  - If `identity_check` is provided, invokes `identity_check()` BEFORE opening the socket or sending the `Authorization` header!
  - Uses the exact same IPv4-literal `127.0.0.1:19443` `POST` (`Content-Type: application/json`), bounded `262145`-byte read, and returns `(http_status, raw_bytes)` cleanly for lifecycle control (`LIFE`), pre-gate setup/readiness, and negative isolation tests (`tests_live/test_isolation.py`).

### 2.2 `attestation.py` — Real Linux `/proc/<pid>` Identity, Sole Listener & Lock Attestation
- `EXPECTED_EXE_SHA256 = '30d4fa871a5447be1f57f195c3fd021c6fa44f920693aa4650e61769326edca8'`
- `GENESIS_HASH = '0f9188f13cb7b2c71f2a335e3a4fc328bf5beb436012afca590b1a11466e2206'`
- `verify_binary(path) -> tuple[Path, str]`: rejects symlinked target (and verifies regular executable file), computes SHA-256, requires exact match to `EXPECTED_EXE_SHA256` (else `LiveRefusal('BINARY_HASH')`).
- `detect_fs_model(path) -> str`: parses `/proc/mounts` longest mount-point prefix of `os.path.realpath(path)` and returns `'ext4'`, `'xfs'`, or `'tmpfs'` (else `LiveRefusal('FS_MODEL')`; NEVER hardcodes `fs_model`!).
- `port_has_listener(port=19443) -> bool`: inspects `/proc/self/net/tcp` and `/proc/self/net/tcp6` for ANY `LISTEN` (`st == '0A'`) socket bound to `port` (IPv4 or IPv6, any address). Used BEFORE launching `bitcoind` to refuse occupied port (`LiveRefusal('PORT_BUSY')`)!
- `verify_live_process(pid, datadir, expected_exe_sha256, expected_start_ticks=None) -> dict`:
  - Verifies `/proc/<pid>/exe` resolves to the exact binary whose SHA-256 equals `expected_exe_sha256` (`LiveRefusal('EXE_MISMATCH')`).
  - Reads `/proc/<pid>/stat` (splitting after `rfind(')')`) → integer field 22 (`pid_start_ticks >= 0`). If `expected_start_ticks is not None` and differs, raises `LiveRefusal('PID_REUSE')`.
  - Reads `os.stat(f'/proc/{pid}/ns/pid').st_ino` (`pid_ns_inode`) and `os.stat(f'/proc/{pid}/ns/net').st_ino` (`net_ns_inode`).
  - Scans `/proc/<pid>/fd/*` socket inodes (`socket:[<ino>]`) and parses `/proc/<pid>/net/tcp` and `/proc/<pid>/net/tcp6`:
    - Collects ALL `LISTEN` (`st == '0A'`) sockets owned by `pid` across both IPv4 and IPv6.
    - Requires the owned listener set to be **exact singleton** `{'127.0.0.1:19443'}` (IPv4 `0100007F:4BF3`, zero IPv6 listeners including `::1:19443`, zero other ports/interfaces!) and `socket_owner_uid == os.getuid()` (`LiveRefusal('SOCKET_BOUNDARY')`).
  - Verifies `datadir / 'regtest' / '.lock'` is a regular non-symlink file, extracts `(st_dev, st_ino)`, confirms `/proc/<pid>/fd/*` holds an open FD with that exact `(st_dev, st_ino)` (`LiveRefusal('LOCK_MISMATCH')`), and records plain positive integer `datadir_lock_inode = st_ino`!
  - Also collects live RSS (`VmRSS` bytes from `/proc/<pid>/status`) and CPU ticks (`utime + stime` from `/proc/<pid>/stat`) for operational monitoring.
  - Returns the verified OS identity dict.
- `build_attestation_bytes(identity_dict, context, generation, effective_settings, startup_ns) -> bytes`:
  - Computes `settings_sha256 = digest(enc('paper01_o9_attestation_v1', effective_settings))`.
  - Verifies `0 <= startup_ns <= 120_000_000_000`, sets `endpoint = '127.0.0.1:19443'`, declared `client_count = 1`, and encodes ONLY the exact 13 `derive.ATT_FIELDS` with `enc('paper01_o9_attestation_v1', obj)`.
  - Note: `startup_ns` is measured and cached ONCE per daemon launch so any `recheck()` within the same generation reproduces identical attestation bytes!

### 2.3 `core_process.py` — Isolated `bitcoind` v30.3 Lifecycle, Credentials & Verified Snapshots
- `CoreManager(bitcoind_path, work_root=None, transport=None, deadline_mono_ns=None, storage_cap_bytes=2 * 1024**3)`:
  - Verifies `bitcoind_path` via `verify_binary()` before creating any directory or process.
  - Creates fresh exclusive working root `R` via `os.mkdir(R, 0o700)` (rejects pre-existing path, symlinks, `..` → `LiveRefusal('WORK_ROOT')`); default `/tmp/bvs-paper01-stage-minus1a-<16-hex>`. Records `(st_dev, st_ino, st_uid)` of `R` at creation.
  - **Pre-launch port guard:** BEFORE spawning ANY `bitcoind`, calls `port_has_listener(19443)` and refuses (`LiveRefusal('PORT_BUSY')`) if anything is listening on IPv4 or IPv6 port 19443!
  - **Finite path layout under `R`** (using literal `validation` scope name, NEVER slot names with spaces!):
    - `R/credentials/<scope>/server-auth.conf` (`0600` under `0700`) for `<scope>` in `('preparation', *QUOTE_CONTEXTS, 'validation')` (rewritten fresh per validation clone!).
    - `R/core-data/<scope>/` (`0700`) and `R/wallets/<scope>/` (`0700`), BOTH explicitly created before `bitcoind` launch (`bitcoind` refuses a missing `-walletdir`!).
    - `R/scratch/frozen/{preparation,S1,S2,S3,S4}/{core-data,wallets}`.
    - `R/scratch/process/<scope>.log` (`0600`; validation clones may append generation suffix e.g. `validation-9.log`..`validation-11.log` or overwrite cleanly while retaining `debug.log` summary in memory before reset).
  - **Per-context credentials & literal server-side whitelists:**
    - Generates independent `secrets.token_hex(24)` passwords for ONLY the two active roles (`PREP+LIFE`, `QUOTE+LIFE`, or `VALID+LIFE`) on EVERY daemon launch (all 12 launches get distinct passwords!).
    - Writes global-section `server-auth.conf` (`0600`):
      - `rpcwhitelistdefault=1`
      - Exact literal `rpcwhitelist=paper01_<role>:...` lines extracted verbatim from `paper01_runtime.rpc_contract.whitelist()` for ONLY the two active roles.
      - Standard Bitcoin Core `rpcauth=<user>:<32-hex-salt>$<hmac-sha256-hex>` where HMAC-SHA256 is keyed by `salt.encode('ascii')` with message `password.encode('ascii')`.
    - Tracks EVERY generated password (all active roles + all `LIFE` passwords across every launch) in an in-memory secret list for final disclosure scanning, and retains the sanitized whitelist lines (WITHOUT `rpcauth` verifiers/salts/passwords!) and launch `argv` in operational records.
  - **Exact `bitcoind` v30.3 CLI flags:**
    - Common flags:
      `-regtest=1 -server=1 -daemon=0 -txindex=1 -norpccookiefile=1 -nosettings=1`
      `-datadir=<core_data> -walletdir=<wallets> -conf=<server-auth.conf>`
      `-rpcbind=127.0.0.1:19443 -rpcport=19443 -rpcallowip=127.0.0.1/32`
      `-networkactive=0 -listen=0 -listenonion=0 -connect=0 -dnsseed=0 -fixedseeds=0 -discover=0 -natpmp=0 -maxconnections=0`
      `-fallbackfee=0 -printtoconsole=0`
    - Setting-specific consolidation flag:
      - `c1` quote contexts (`S1-c1`, `S2-c1`, `S3-c1`, `S4-c1`) and `c1` validation slots (`S1-c1`, `S4-c1`): add `-consolidatefeerate=0.00001000` (exact 1 sat/vB in BTC/kvB; NEVER `-consolidatefeerate=1`!).
      - `preparation`, `c10` quote contexts (`S1-c10..S4-c10`), and `c10` validation slot (`S3-c10`): **OMIT** `-consolidatefeerate` (retaining Core v30.3 built-in default `0.00010000` BTC/kvB = 10 sat/vB!).
    - Minimal sanitized subprocess `env={'PATH': ''}` (zero `HOME`, proxy, or ambient env vars).
  - **PROVE LOCAL IDENTITY BEFORE FIRST AUTHENTICATED PROBE (HARD RULE):**
    1. Immediately after `Popen`, poll ONLY local `/proc/<pid>` (`verify_live_process`) — sending **ZERO** HTTP packets or credentials — until the owned child has BOTH opened `regtest/.lock` AND bound the exact sole listener `{127.0.0.1:19443}` (failing fast if child exits or exceeds `min(120s, remaining_run_deadline)`!). Cache initial `pid_start_ticks`!
    2. ONLY AFTER local OS ownership of `127.0.0.1:19443` is proven, begin authenticated readiness polling via `transport.probe_raw(..., identity_check=...)` (every `probe_raw` call is recorded in an in-memory secret-free trace `[scope, role, method, http_status, elapsed_ms]`!):
       - Poll active role (`PREP`/`QUOTE`/`VALID`) within the shared `min(120s, remaining_run_deadline)` cap until ALL hold (retrying ONLY on JSON-RPC error code `-28` warmup or transient index/mempool loading; failing immediately on child exit or any other RPC/HTTP error!):
         - `getnetworkinfo` → HTTP 200, `error is None`, `version == 300300`, `networkactive is False`, `connections == 0`.
         - `getblockchaininfo` → HTTP 200, `error is None`, `chain == 'regtest'`, `blocks == headers == expected_height` (`0` for prep, `102` for clones), and for clones: `initialblockdownload is False` AND `bestblockhash == frozen_tip_hash`.
         - `getindexinfo({"index_name": "txindex"})` → HTTP 200, `error is None`, `txindex.synced is True`, `txindex.best_block_height == expected_height`.
         - `getmempoolinfo` → HTTP 200, `error is None`, `loaded is True`, `size == 0`, AND verify `minrelaytxfee` / `mempoolminfee` match `LIVE_SETTINGS` (100 sat/kvB = `0.00000100` BTC/kvB; record observed values and refuse on mismatch!).
       - Verify NO `.cookie` file exists under `<core_data>/regtest/`.
    3. Measure & cache `startup_ns = monotonic_ns() - launch_mono_ns` (`<= 120_000_000_000`), and call `transport.bind_scope(...)` with the active context's credentials!
  - **Clean shutdown (NEVER copy live SQLite wallets!):**
    - Before sending `LIFE` `stop`, re-verify owned child identity (`verify_live_process` with cached `pid_start_ticks`!).
    - Send `LIFE` `stop` via `probe_raw` (timeout `min(10.0s, remaining_deadline)`), wait up to `10.0s` for `proc.wait()`, verify `returncode == 0`, clear active transport bindings (`transport.clear_scope()`), and capture bounded `debug.log` SHA-256 + parsed-argument/consolidatefeerate evidence lines before any directory removal!
    - If `stop` fails or `returncode != 0`, escalate to `terminate()`/`kill()` + `wait()` for cleanup, mark `clean_shutdown = False`, and **refuse** snapshot freezing (`LiveRefusal('UNCLEAN_SHUTDOWN')`).
  - **Deterministic tree digest, immutable snapshots & non-root-safe clone/cleanup:**
    - `tree_digest(root) -> tuple[str, int, int]`: walks `root` deterministically in sorted POSIX relative path order (refusing symlinks), hashes canonical list of `[relpath, 'd'|'f', file_sha256_or_none]` → `(sha256_hex, file_count, total_bytes)`.
    - `freeze_preparation(expected_tip_hash)`:
      - Requires prior clean preparation shutdown (`returncode == 0`); verifies `R/wallets/preparation/` contains exact child set `{'technical', 'S1', 'S2', 'S3', 'S4'}`.
      - Copies offline `core-data` (excluding transient `.lock` and `debug.log`) + wallets into `R/scratch/frozen/preparation`, and builds per-state snapshots `R/scratch/frozen/{S1,S2,S3,S4}` containing ONLY `core-data` + `wallets/<S_i>` (`technical` and sibling state wallets **strictly absent**!).
      - Computes and stores `tree_digest` for `preparation` and `S1..S4`, measures `full_snapshot_ms` and `wallet_only_copy_ms`, verifies working-root storage `< storage_cap_bytes` (2 GiB), and seals frozen trees read-only (`0500` dirs / `0400` files).
    - `prepare_quote(context)`:
      - Checks remaining 60-min deadline & 2 GiB storage cap.
      - Stops active daemon cleanly (`freeze_preparation()` on first quote context `S1-c10`; removes prior active quote clone on subsequent contexts).
      - Copies frozen `R/scratch/frozen/<state>` to writable `R/core-data/<context>` (`0700`/`0600`) + `R/wallets/<context>` (`0700`/`0600`), verifies `os.listdir(wallets) == [state]`, AND verifies `tree_digest(clone) == frozen_digest[state]` (`LiveRefusal('SNAPSHOT_MISMATCH')` on any mismatch!).
      - Launches `bitcoind` (`QUOTE+LIFE`, `-consolidatefeerate=0.00001000` iff `-c1`), proves local identity, completes full readiness at height 102 + `frozen_tip_hash`, loads ONLY `<state>` via `QUOTE` `loadwallet({"filename": state, "load_on_startup": False})`, and polls `QUOTE` `getwalletinfo` until `lastprocessedblock == {'hash': frozen_tip_hash, 'height': 102}`!
      - Records `restore_ms`, clone bytes, and peak RSS/CPU.
    - `prepare_clone(slot)`:
      - Stops previous daemon cleanly and removes prior `R/core-data/validation` + `R/wallets/validation`.
      - Maps `slot` → source context via `SLOT_REFS[SLOTS.index(slot)]['context']`, extracts `<state>` and `<setting>` (`c1` vs `c10`).
      - Copies frozen `R/scratch/frozen/<state>` to writable `R/core-data/validation` (`0700`/`0600`) + `R/wallets/validation` (`0700`/`0600`), verifies `os.listdir(wallets) == [state]` and `tree_digest(clone) == frozen_digest[state]`.
      - Launches `bitcoind` with literal scope `'validation'`, fresh per-clone `VALID+LIFE` credentials (rebound in `HttpTransport`!), and `-consolidatefeerate=0.00001000` iff source context ends with `-c1`.
      - Proves local identity and completes full readiness at height 102 + `frozen_tip_hash`, leaving **ZERO wallets loaded** (`listwallets == []`) so `ValidationRunner` executes `loadwallet` inside the durable ledger!
    - `verify_frozen_unchanged()`: re-computes `tree_digest` on `R/scratch/frozen/{preparation,S1..S4}` before cleanup and requires exact equality to freeze-time digests!
    - `export_replay_bundle(dest_dir)`: optional copy of frozen snapshots + sanitized `LIVE_SETTINGS` (ZERO credentials/auth configs!) to `dest_dir` (`0700`/`0600`) with `fsync` + digest verification BEFORE `cleanup()`.
    - `cleanup()`: ensures active child is stopped and reaped, verifies `R` `(st_dev, st_ino, st_uid)` matches creation identity, restores owner-write (`0700`) on owned frozen directories immediately prior to unlinking, and deletes ONLY `R`!

### 2.4 `live_runner.py` — Authoritative Live Wiring, Operational Report & Export
- **Pinned Bitcoin Core v30.3 `LIVE_SETTINGS`** (sat/kvB integers matching `paper01_runtime.keys.SETTING_FIELDS`):
  - `'preparation'`: `{'networkactive': False, 'txindex': True}`
  - `'c10'`: `{'consolidation': 10000, 'long_term': 10000, 'discard': 10000, 'dust': 3000, 'mempool_minimum': 100, 'relay': 100, 'avoid_reuse': False, 'avoid_partial_spends': False, 'ancestor_count': 25, 'ancestor_size': 101000, 'descendant_count': 25, 'descendant_size': 101000}`
  - `'c1'`: same with `'consolidation': 1000, 'long_term': 1000`.
- **Complete `Ledger` open record (passes `paper01_durable/clock.py:8-30` with ZERO edits):**
  - Sample `anchor_wall, anchor_mono = real_clock()` ONCE just before opening the ledger and BEFORE any daemon launch (`deadline_mono_ns = anchor_mono + 3_600_000_000_000`).
  - `open_record = {'profile': SIGNING_PROFILE, 'anchor': {'wall_ns': anchor_wall, 'mono_ns': anchor_mono}, 'tolerance_ns': 1_000_000_000, 'reserve_ns': {'read': 5_000_000_000, 'funding': 10_000_000_000, 'signing_call': 10_000_000_000, 'write': 5_000_000_000, 'shutdown': 10_000_000_000}, 'expected_identity': {'version': 300300, 'genesis_hash': GENESIS_HASH, 'executable_digest': EXPECTED_EXE_SHA256, 'endpoint': '127.0.0.1:19443', 'chain': 'regtest'}, 'code_digest': common.code_digest(module_hashes), 'fs_model': detect_fs_model(evidence_dir)}`
    - `module_hashes`: sorted `(relpath, sha256)` over ALL `.py` files in `paper01_{runtime,durable,quote,signing,live}`.
  - Open `Ledger(str(evidence_dir), open_record, real_clock)` (NEVER pass `profile=` as a kwarg!).
- **Opaque credential refs:**
  - `credentials = {ctx: 'ref-' + secrets.token_hex(16) for ctx in ('preparation', *QUOTE_CONTEXTS, 'validation')}` (values are opaque random tokens, NEVER context names!).
- **Execution, post-shutdown verification, `paper01_o9_live_v1`, close & optional durable export (`run_live_o9(evidence_dir, bitcoind_path=..., work_root=None, export_evidence_dir=None, replay_export_dir=None, keep_work_root=False)`):**
  1. Verify `evidence_dir` (fresh empty/new `0700` dir on supported `ext4`/`xfs`/`tmpfs`, outside `work_root`) and `bitcoind_path`.
  2. Open `Ledger`, initialize `HttpTransport` + `CoreManager`, start preparation `bitcoind` (height 0).
  3. Construct `SigningRunner(ledger, transport, credentials, LIVE_SETTINGS, attest_cb, prepare_quote=manager.prepare_quote, prepare_clone=manager.prepare_clone, evidence_kind='live_bitcoind_v30_3_regtest')`.
     - `attest_cb(gate_key, generation)` translates `gate_key in SLOTS[1:]` → `context='validation'` (with that slot's `c1`/`c10` settings), else `context=gate_key`, and uses cached `startup_ns` for `recheck()` stability.
  4. Execute `report = runner.run_all(close=False)` (so live shutdown, disclosure scan, `X_short` inspection, and operational report persistence happen BEFORE `ledger.close()`!).
  5. Stop the final active `bitcoind` cleanly (`rc == 0`), verify frozen snapshots unchanged (`verify_frozen_unchanged()`), and optionally export private replay bundle (`replay_export_dir`).
  6. Inspect both `X_short` attempts (`S4-c10` and `S4-c1`) via `ledger.raw_error_of()` and record their exact real Core v30.3 `(code, message)` (verifying both returned real Core RPC errors, without hardcoding exact text!).
  7. Inspect retained raw `getwalletinfo` before/after payloads across quote contexts to produce an explicit **`p_frozen_check`** section (recording whether any non-selection wallet bookkeeping field changed, plus the S4 shared-observation caveat).
  8. Build sanitized operational evidence payload **`paper01_o9_live_v1`** (containing: `tag='paper01_o9_live_v1'`, `code_digest`, `fs_model`, `scope_deviations` list, `launches` list with sanitized `argv`, literal whitelist lines WITHOUT `rpcauth`, `startup_ns`, `clean_shutdown`, `debug_log_sha256` & parsed-arg lines, `probe_raw_trace`, `frozen_digests`, `clone_verifications`, `x_short_errors`, `p_frozen_check`, `timings_ms` including prep/mining/snapshot/wallet-only-copy/restore/funding-by-mode-and-inputs/cache-retrieval, `peaks` including RSS/CPU/working-root bytes, `first_refusal_code`, and `live_blockers`).
  9. Run `boundary.check_report` on `enc('paper01_o9_live_v1', live_report)` AND on EVERY existing file in `evidence_dir/sanitized/*.json` against **ALL** secrets (`credentials.values()` + EVERY generated `PREP`/`QUOTE`/`VALID`/`LIFE` password across all launches!). If clean and ledger allows writes, persist via `ledger.write_sanitized(enc('paper01_o9_live_v1', live_report))`.
  10. Compute final live acceptance (`report['scientific_acceptance']['accepted']` AND `not live_blockers` AND zero disclosure findings AND all launched daemons stopped cleanly with `rc == 0` AND frozen snapshots unchanged). If accepted AND `ledger.live_snapshot()['state'] == 'OPEN'`, call `ledger.close()`!
  11. In independent `finally` blocks: (a) stop/reap any lingering `bitcoind` and clean up `R` (unless `keep_work_root=True`), AND (b) `ledger.release()` — so failure in one NEVER prevents the other!
  12. Run `recovered = recover(str(evidence_dir))`. If `export_evidence_dir` is provided, copy `evidence_dir` byte-for-byte preserving `0700`/`0600`, `fsync` every file and directory, verify per-file SHA-256 equality, and verify `recover(str(export_evidence_dir)) == recovered`!
  13. Return `{'report': report, 'live_report': live_report, 'recovered': recovered, 'exported': export_summary}`.

---

## 3. Verification Suite (`tests_live/`) & Scientific Integrity Gate

1. **`tests_live/test_isolation.py` (real `bitcoind` v30.3 negative & isolation tests):**
   - Wrong binary SHA-256 refuses BEFORE launching any process.
   - Pre-existing or symlink `work_root` refuses BEFORE creating files or launching any process.
   - **Occupied-port test:** bind a local Python listener on `127.0.0.1:19443`, invoke `CoreManager` startup, verify it refuses with `PORT_BUSY` and that **zero** HTTP bytes / `Authorization` headers ever hit the pre-existing listener!
   - **Live `bitcoind` v30.3 server-side `rpcwhitelist` & auth denials:**
     - `VALID` calling `sendrawtransaction` or `generatetoaddress` → HTTP `403`
     - `QUOTE` calling `walletprocesspsbt` or `createwallet` → HTTP `403`
     - `LIFE` calling `getrawtransaction` → HTTP `403`
     - JSON-RPC batch containing an unauthorized method → HTTP `403`
     - Unlisted username, wrong password, unauthenticated request, or dummy `__cookie__` auth → HTTP `401`
     - Absent `.cookie` file (`-norpccookiefile=1` confirmed!).
   - **Live `/proc/<pid>` attestation & non-root lifecycle tests:**
     - Verifies all 13 `ATT_FIELDS` (integer `datadir_lock_inode`, sole owned `127.0.0.1:19443` listener, `networkactive=False`, `connections=0`, cached `startup_ns` stable across repeated attestation).
     - Non-root freeze → clone restore (writable `0700`/`0600` + digest match + sibling wallet absent/unloadable) → tampered clone digest refused (`SNAPSHOT_MISMATCH`) → unclean shutdown refuses freeze (`UNCLEAN_SHUTDOWN`) → clean `cleanup()` deletes read-only frozen dirs cleanly!
   - **Tmpfs → export verification test:** verifies `fs_model` detection refuses unsupported fs, and byte-for-byte export reproduces identical SHA-256 + `recover()` output.
2. **`tests_live/test_live_o9.py` (full live O9 prototype against real `bitcoind` v30.3):**
   - Runs `run_live_o9()` end-to-end against real `.tools/bitcoin-core/30.3/linux-amd64/bin/bitcoind` in a fresh `tmpfs` directory with verified export to a separate temp dir.
   - **Mechanical assertions (MUST pass regardless of empirical outcome):**
     - `report['evidence_kind'] == 'live_bitcoind_v30_3_regtest'`
     - Every launched daemon stopped cleanly (`rc == 0`), `R` cleaned up, zero leaked passwords across ALL `sanitized/*.json` files (`paper01_o9_coverage_v1`, `paper01_o9_signing_v1`, `paper01_o9_live_v1`).
     - Zero validation broadcasts (`0` `sendrawtransaction` calls on `VALID`), `signing_counter <= 4`, frozen snapshots verified unchanged, `recovered` matches report state with zero orphans, exported copy has identical file SHA-256s and `recover()` output.
     - For every signed slot: asserts tx shape, fee conservation, decoded size agreement, and **measured `weight <= max_weight` and `vsize <= max_vsize`** (`(3165/792, 437/110, 561/141, 4626/1157)` as upper bounds!).
     - If no stop occurred: asserts 12 clean launches, 28 quote dispositions, and both `X_short` calls returned parseable real Core v30.3 JSON-RPC errors (recording exact observed code & message!).
   - **HONEST EMPIRICAL RECORDING RULE:** Record `scientific_acceptance`, every `prediction_status` (all 28 identities including S1 c1/c10, S2 fee 150, S3 I3-below 1120 / I3-at 980 / I3-above 981, S4 X_all 5830 & X_short), and every measured F4 weight/vsize/fee/rate honestly in `R2_REPORT.md`. **NEVER tune amounts, NEVER alter static expectations, and NEVER hide any Core v30.3 empirical surprise!**
   - **Authoritative Run Discipline:** After code freeze (`code_digest`), execute ONE designated authoritative live run (with durable export to `/home/jeii/feina/bvs-paper01-evidence/stage-minus1a/r2-authoritative/` or recorded test run inventory), list EVERY live run executed with its outcome and evidence digest in `R2_REPORT.md`, and never rerun to fish for a different draw.
3. **Regression gate:** All 6 earlier suites (`tests` 26, `tests_durable` 40, `tests_profile` 21, `tests_quote` 45, `tests_signing_durable` 33, `tests_signing` 23 = 188/188 per seed across seeds `0`, `1`, `20261127`), 45/45 mutation anchors (`bad=0`), and ZERO diff on all protected paths!
