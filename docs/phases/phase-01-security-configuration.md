# Phase 1 Plan — Security and Configuration Foundation

- Plan status: `APPROVED`
- Implementation status: `APPROVED`
- Canonical architecture: `IMPLEMENTATION_PHASES.md`
- Supported implementation platform: Linux, Python 3.12, POSIX filesystem semantics
- Default Gitleaks release: `v8.30.0`

## 1. Objective and rationale

Phase 1 establishes the configuration, credential, secret-scanning, redaction, and file-permission boundaries that every later simulator phase must use. These controls must exist before adding Docker, Bitcoin Core, wallets, RPC clients, persistence, LLM adapters, or economy behavior because retrofitting them after secret-bearing runtime paths exist would create avoidable leakage and compatibility risk.

This phase defines and tests security policy only. It does not create a simulator runtime, access a real credential, contact OpenRouter, start Bitcoin Core, create a wallet, export a secret, or implement the later `inspect_plaintext` transport.

## 2. Dependencies, assumptions, and gates

- Phase 0 has received explicit user approval, but the pre-existing Phase 0 documentation changes and commit are outside this plan-correction run.
- This phase-specific plan must be explicitly approved before Phase 1 implementation may enter `IN_PROGRESS`.
- Python remains constrained to `>=3.12,<3.13`.
- Runtime configuration uses Pydantic `2.11.7` and PyYAML `6.0.2`.
- Development security hooks use pre-commit `4.6.0`.
- Gitleaks is an external native tool, not a Python package and not a Docker image.
- The initial selected Gitleaks release is `v8.30.0`. `v8.30.1` is prohibited by the approved security correction.
- A later fixed Gitleaks release may replace `v8.30.0` only when it is explicitly selected rather than auto-updated, pinned in `.gitleaks-version`, installed from an identified source, checksum-verified, and proven by the complete installation canary in this plan.
- Tests use only synthetic values generated during the test run. No real API key, RPC credential, wallet seed, private key, mnemonic, passphrase, or historical workspace credential may be read or copied.
- `bitcoin-agent-project/` is reference-only and remains completely untouched; there is no import, `.env`, package, process, or runtime coupling.

## 2.1. RPC calls, service endpoints, and external I/O

Phase 1 defines no Bitcoin RPC call, HTTP request, OpenRouter call, service endpoint, listening socket, database connection, wallet operation, or provider transport. Configuration and credential tests use local temporary files and in-memory synthetic values only. The sole implementation-time network operation is the deliberate acquisition of the selected Gitleaks release artifact and its official checksum manifest from the recorded upstream release source; the installed scanner then operates locally. No network access is permitted during unit, integration, security, canary, repository, or history tests.

## 3. Exact implementation files

### Files to create

- `.env.example`
- `.env.bitcoin-gateway.example`
- `.gitleaks.toml`
- `.gitleaks-version`
- `.pre-commit-config.yaml`
- `scenarios/profiles/public_v1.yaml`
- `scenarios/profiles/research_v1.yaml`
- `scenarios/profiles/private_v1.yaml`
- `src/bitcoin_village/config.py`
- `src/bitcoin_village/security/__init__.py`
- `src/bitcoin_village/security/credentials.py`
- `src/bitcoin_village/security/redaction.py`
- `src/bitcoin_village/security/secret_scan.py`
- `scripts/gitleaks_gate.py`
- `tests/unit/test_config.py`
- `tests/unit/test_credentials.py`
- `tests/unit/test_redaction.py`
- `tests/integration/test_configuration_boundary.py`
- `tests/security/test_gitleaks_installation.py`
- `tests/security/test_secret_hygiene.py`
- `docs/evidence/phase-01.md`

### Files to modify

- `.gitignore`
- `pyproject.toml`
- `requirements.in`
- `requirements.lock`
- `README.md`
- `PROGRESS.md`

No other file is in Phase 1 scope. In particular, Phase 1 must not create `compose.yaml`, Dockerfiles, service definitions, wallet files, RPC code, database files, LLM clients, prompt files, or economy modules.

## 4. Dependencies and lock policy

Add exact direct runtime pins:

- `pydantic==2.11.7`
- `PyYAML==6.0.2`

Retain `pytest==8.4.1` and add exact development pin:

- `pre-commit==4.6.0`

Regenerate `requirements.lock` under Python 3.12 and pin all transitive Python dependencies. Record the Python version, direct versions, transitive lock, and lock-file SHA-256 in Phase 1 evidence. Do not add `python-dotenv`, `pydantic-settings`, an OpenRouter SDK, an HTTP client, a Bitcoin library, SQLAlchemy, or Docker dependencies.

## 5. Configuration architecture and schemas

All Pydantic models use strict validation, immutable instances, forbidden extra fields, and hidden input values in validation errors through the equivalent of `ConfigDict(strict=True, frozen=True, extra="forbid", hide_input_in_errors=True)`. Scenario configuration is non-secret and serializable; credential objects use `SecretStr` and must never be merged into, nested under, or serialized with scenario models.

### `ScenarioConfigV1`

```text
ScenarioConfigV1
  schema_version: Literal["scenario-config-v1"]
  scenario_id: constrained non-empty identifier
  security: ScenarioSecurityV1
```

`scenario_id` accepts only lowercase ASCII letters, digits, `_`, and `-`, begins with an alphanumeric character, and has a maximum length of 64 characters.

### `ScenarioSecurityV1`

```text
ScenarioSecurityV1
  data_profile: DataProfile
  wallet_secret_access: WalletSecretAccessPolicyV1
```

### Enumerations

```text
DataProfile = "public" | "research" | "private"
WalletSecretAccessMode = "disabled" | "sealed_export" | "inspect_plaintext"
RemoteRetention = "none" | "encrypted_private_replay_only"
```

### `WalletSecretAccessPolicyV1`

```text
WalletSecretAccessPolicyV1
  modes: frozen set[WalletSecretAccessMode]
  owner_only: Literal[true]
  remote_exposure: RemoteSecretExposureV1
```

### `RemoteSecretExposureV1`

```text
RemoteSecretExposureV1
  declared: bool
  provider: Literal["openrouter"] | null
  acknowledgement: Literal[OPENROUTER_PLAINTEXT_EXPOSURE_ACK_V1] | null
  retention: RemoteRetention
```

The exact run-level acknowledgement constant is:

```text
I_ACKNOWLEDGE_OPENROUTER_PLAINTEXT_EXPOSURE_OF_FICTITIOUS_REGTEST_WALLET_SECRETS
```

This configuration acknowledgement does not replace the later per-action requirement `acknowledge_remote_exposure=true`, actor-scoped authorization, and wallet-ownership verification.

### Fixed profile rules

| Profile | Allowed modes | Remote exposure | Required declaration |
| --- | --- | --- | --- |
| `public` | exactly `{disabled}` | forbidden | `declared=false`, provider and acknowledgement absent, retention `none` |
| `research` | exactly `{sealed_export}` | forbidden | `declared=false`, provider and acknowledgement absent, retention `none` |
| `private` | exactly `{sealed_export, inspect_plaintext}` | owner-triggered OpenRouter exposure may be available | `declared=true`, provider `openrouter`, exact acknowledgement present |

The canonical private profile uses retention `none`. The schema reserves `encrypted_private_replay_only` for a later explicitly approved encrypted replay implementation; Phase 1 does not retain a secret-bearing request or create encryption functionality.

### Cross-field validation

Reject configuration when any of the following holds:

- `disabled` appears with another mode.
- The profile-to-mode set differs from the fixed table.
- `inspect_plaintext` appears outside the private profile.
- Remote exposure is declared without `inspect_plaintext`.
- `inspect_plaintext` is available without `declared=true`, provider `openrouter`, and the exact acknowledgement.
- Provider or acknowledgement is present while `declared=false`.
- A public or research profile declares any remote plaintext exposure.
- An unknown provider, profile, mode, retention value, schema version, or extra field is supplied.
- A raw scenario mapping contains a credential-like key at any nesting depth, including API keys, authorization tokens, RPC users/passwords, passphrases, private keys, seeds, mnemonics, cookies, or wallet backup material.

### Public schema interface

`ScenarioConfigV1.model_json_schema()` is the canonical machine-readable schema interface. Unit tests snapshot only required field names, enum values, and `additionalProperties=false` behavior; no generated schema file is committed in Phase 1.

## 6. Scenario configuration and credential separation

Tracked YAML under `scenarios/profiles/` contains only non-secret policy. The loader uses `yaml.safe_load`, rejects aliases that exceed a conservative parser limit, requires one mapping document, applies the recursive credential-key guard before Pydantic validation, and never consults process environment variables while parsing a scenario.

Credential loading is explicit and scope-specific:

```text
load_scenario_config(path: Path) -> ScenarioConfigV1
require_supported_security_platform() -> SecurityPlatformCapabilities
load_simulator_credentials(path: Path) -> SimulatorCredentialsV1
load_bitcoin_gateway_credentials(path: Path) -> BitcoinGatewayCredentialsV1
```

`SimulatorCredentialsV1` accepts exactly:

```text
OPENROUTER_API_KEY
```

`BitcoinGatewayCredentialsV1` accepts exactly:

```text
BITCOIN_CORE_RPC_USER
BITCOIN_CORE_RPC_PASSWORD
```

The gateway schema is preparatory only; no gateway or RPC client is implemented. Wallet passphrases, seeds, descriptors, and backup-encryption keys are not Phase 1 environment fields.

Actual files are explicitly named by the future caller and conventionally stored as:

- `secrets/simulator.env`
- `secrets/bitcoin-gateway.env`

There is no implicit `.env` path, current-directory search, parent-directory search, workspace-root search, dotenv import, variable interpolation, shell evaluation, or merge of multiple credential sources.

The project-owned parser accepts UTF-8 files no larger than 64 KiB containing only blank lines, comments beginning with `#`, and unique `NAME=VALUE` assignments. It rejects `export`, duplicate assignments, unknown or cross-scope names, empty values, placeholder values, multiline values, command substitution, variable interpolation, malformed UTF-8, and quoted escape processing. Error messages identify only a safe error code and field name; they do not include the supplied value or raw source line.

## 7. Placeholder-only environment examples

`.env.example` contains only comments and:

```text
OPENROUTER_API_KEY=<openrouter-api-key>
```

`.env.bitcoin-gateway.example` contains only comments and:

```text
BITCOIN_CORE_RPC_USER=<bitcoin-core-rpc-user>
BITCOIN_CORE_RPC_PASSWORD=<bitcoin-core-rpc-password>
```

Comments explain the destination under `secrets/`, exact permissions, and process scope. Examples are mode `0644`, remain tracked, and are intentionally rejected by credential loaders because placeholders are not credentials. No example contains a plausible token, password, seed word sequence, private key, or copied legacy value.

## 8. `.gitignore` additions

Preserve the existing Phase 0 ignores and add these exact security/run-artifact classes:

```gitignore
.env
.env.*
!.env.example
!.env.*.example
secrets/
.tools/
runs/
wallets/
bitcoin-data/
core-data/
snapshots/
keys/
backups/
*.sqlite*
*.db*
*.jsonl
*.psbt*
*.rawtx
*.wallet
*.seed
*.key
*.pem
*.cookie
*.bak
gitleaks-report.*
```

Security tests use `git check-ignore` to prove actual secret/run paths are ignored and both example files are not ignored. Do not ignore scenario YAML, security source, tests, or evidence Markdown.

## 9. POSIX/Linux credential-file security contract

Phase 1 supports only Linux with Python 3.12 on a filesystem that exposes reliable POSIX ownership, file type, descriptor-relative open, and Unix permission bits. macOS, Windows, WSL files mounted from non-POSIX hosts, network filesystems without reliable ownership/mode semantics, and other platforms are unsupported unless a later reviewed phase extends the contract.

`require_supported_security_platform()` runs before any credential path is opened or read. It requires:

- `sys.platform` beginning with `linux` and `os.name == "posix"`;
- `os.O_NOFOLLOW`, `os.O_DIRECTORY`, `os.fstat`, `os.geteuid`, and descriptor-relative `os.open` support;
- `st_uid`, `st_mode`, `stat.S_ISDIR`, and `stat.S_ISREG` behavior;
- a current effective-user identifier and enforceable Unix permission bits.

An absent or unverifiable primitive raises sanitized `UnsupportedSecurityPlatformError`. There is no warning-only mode, best-effort mode, bypass flag, or fallback to an ordinary `open()`.

Credential access follows this order:

1. Validate the platform contract without touching credential content.
2. Open the containing secret directory with `O_DIRECTORY | O_NOFOLLOW`.
3. Run `fstat` on the open directory descriptor; require a directory owned by `geteuid()` with exact mode `0700` and no special permission bits.
4. Open the credential basename relative to the verified directory descriptor using `O_RDONLY | O_NOFOLLOW`; reject traversal and non-basename input.
5. Run post-open `fstat` on the file descriptor; require a regular file owned by `geteuid()` with exact mode `0600`, one link unless explicitly justified later, and no special permission bits.
6. Enforce the size limit from descriptor metadata and read only from the verified descriptor.
7. Parse into the requested scope and close both descriptors on success or failure.

Symlinks, races that replace the checked object, special files, permissive modes, wrong ownership, unsupported filesystems, path traversal, and missing files raise sanitized `InsecureCredentialPathError` or a narrower subclass. Errors may include a normalized non-secret path and required mode but never file content, credential values, raw assignments, or secret-derived hashes.

## 10. Secret registry, scanning, and redaction architecture

### Public interfaces

```text
SecretRegistry.register(label: str, value: SecretStr) -> SecretFingerprint
SecretScanner.scan(value: object, registry: SecretRegistry) -> SecretScanResult
SecretScanner.require_clean(value: object, registry: SecretRegistry) -> None
Redactor.sanitize(value: object, registry: SecretRegistry) -> object
sanitize_headers(headers: Mapping[str, object], registry: SecretRegistry) -> dict[str, object]
sanitize_exception(exc: BaseException, registry: SecretRegistry) -> SanitizedException
format_sanitized_trace(exc: BaseException, registry: SecretRegistry) -> str
install_sanitizing_logging(logger: logging.Logger, registry: SecretRegistry) -> None
```

`SecretMatch` contains only category, structural location, rule ID, and a keyed fingerprint. It never stores or exposes the matched plaintext. Fingerprints use a caller-provided run-local key and are not an unkeyed hash of low-entropy material.

The scanner recursively handles strings, mappings, sequences, Pydantic models, dataclasses, log arguments, exceptions, URLs, and headers. It detects exact registered values and reviewed context-specific patterns for authorization headers, OpenRouter-style keys, RPC passwords, WIF/testnet private keys, extended private keys, labelled seed/mnemonic material, passphrases, and credential assignments. It must not classify arbitrary scientific text solely because it is long or high entropy.

Sensitive keys such as `authorization`, `api_key`, `token`, `password`, `passphrase`, `private_key`, `seed`, `mnemonic`, `cookie`, and equivalent normalized forms cause whole-value redaction. URL user information and sensitive query parameters are removed.

The redactor returns a structure-preserving sanitized copy. It does not mutate the source object and does not call an arbitrary object's unsafe `repr`. Unsupported objects become a fixed marker. A sanitizer failure replaces the complete value with a fixed redacted marker and never falls back to raw formatting.

### Logging, exception, and trace sanitization

- A sanitizing logging filter processes `LogRecord.msg`, positional/keyword arguments, structured extras, exception information, and stack information before any handler emits them.
- The matching formatter emits only sanitized data and must not invoke the original exception's raw `str` or `repr` after filtering.
- Sanitized traces contain exception class, redacted message, filename, function, and line number only. They never capture frame locals, request/response bodies, environment mappings, model prompts, or credential-file lines.
- Pydantic models hide input values in validation errors; credential parser errors are constructed from safe machine codes.
- HTTP-boundary helpers redact authorization, cookies, proxy authorization, API-key fields, URLs, and bodies before a later adapter can log an error. No HTTP client is implemented here.
- Module import has no global logger or `sys.excepthook` side effect; later entry points must install the sanitizing layer explicitly.

## 11. Gitleaks configuration and installation policy

`.gitleaks.toml` extends the selected binary's built-in defaults with `[extend] useDefault = true`. It adds narrowly scoped rules for this project's credential assignment names, private key/seed labels, authorization material, and the installation canary. It must not disable the default generic API-key rule, create a baseline, create `.gitleaksignore`, allowlist all examples/tests/docs, or permit inline `gitleaks:allow` suppression in required gates.

The deterministic canary rule is:

```text
id: bitcoin-village-gitleaks-canary-v1
shape: BVS_CANARY_<32 uppercase hexadecimal characters>
```

The regex captures only the generated secret portion and is specific enough that ordinary project prose does not trigger it.

`.gitleaks-version` contains exactly:

```text
8.30.0
```

The initial binary must come from the official GitHub `v8.30.0` release archive matching the Linux architecture. Installation places the untracked binary under `.tools/gitleaks/8.30.0/gitleaks`. Before use, compare the archive SHA-256 with the official release checksum manifest, compute the archive checksum independently, and compute the installed binary checksum. Do not use `latest`, a package-manager alias, an unpinned container, or `v8.30.1`.

`scripts/gitleaks_gate.py` is a standard-library-only gate used by tests and pre-commit. It resolves the binary from `.gitleaks-version`, rejects a missing or unexpected version, invokes the installation canary when requested, and invokes repository, history, directory, stdin, or staged scans without printing scanned content. It never downloads or installs software.

`.pre-commit-config.yaml` uses pre-commit `4.6.0` with a local `language: system` hook that calls `scripts/gitleaks_gate.py`; it must not resolve another Gitleaks repository/tag or Docker image. This guarantees that pre-commit and acceptance tests use the same verified binary.

## 12. Mandatory Gitleaks installation canary

`tests/security/test_gitleaks_installation.py` must prove functional detection before a clean repository or history scan is accepted. A version string, successful process launch, or clean scan is never sufficient evidence.

For each test run:

1. Generate a cryptographically random value in memory with the exact form `BVS_CANARY_` followed by 32 uppercase hexadecimal characters.
2. Create leaky and clean fixtures only under pytest's temporary directory. No canary value or expected leak fixture is stored in the repository.
3. Put the synthetic value in the temporary leaky file and run `gitleaks dir` against that temporary path with the project config, `--redact=100`, `--report-format=json`, a temporary report path, `--exit-code=1`, `--no-banner`, `--no-color`, and inline suppression disabled.
4. Pass the same in-memory value as subprocess stdin to `gitleaks stdin` with equivalent config, reporting, redaction, and exit-code flags. Do not create a second persistent secret fixture.
5. Require exact process status `1` from both finding scans.
6. Parse both reports and require at least one finding with rule ID `bitcoin-village-gitleaks-canary-v1`.
7. Verify that the reported secret/match fields are fully redacted and that the plaintext value is absent from captured stdout, stderr, report bytes, exception text, pytest assertion messages, and captured logs.
8. Run `gitleaks dir` and `gitleaks stdin` against corresponding clean control content; require status `0`, no findings, and no stale report entry.
9. Use generic assertion messages that never interpolate the synthetic value. Let the temporary-directory fixture remove all files after the test.

Any missing rule ID, incorrect status, absent detection, incomplete redaction, leaked plaintext, malformed report, clean-control finding, crash, timeout, or wrong binary fails the canary and therefore fails Phase 1. Repository, history, and pre-commit scans run only after the canary passes and cannot override a canary failure.

## 13. Exact ordered implementation tasks

1. Reconfirm this plan is `APPROVED`, Phase 0 is approved, Phase 1 remains `NOT_STARTED`, and only Phase 1 files are authorized.
2. Record pre-edit Git state and protected-project hashes; verify no real credential content is read.
3. Add Pydantic, PyYAML, and pre-commit pins; regenerate and review the Python 3.12 lock.
4. Expand `.gitignore` and add the two placeholder-only credential examples.
5. Implement strict scenario models, profile rules, recursive credential-key rejection, safe YAML loading, and the three tracked policy profiles.
6. Implement the Linux platform capability gate and descriptor-based credential-file reader before implementing credential parsing.
7. Implement the two disjoint credential models and strict explicit parser; prove that neither scope can load the other's names.
8. Implement `SecretRegistry`, `SecretScanner`, recursive `Redactor`, header sanitization, safe exceptions, safe traces, and opt-in logging installation.
9. Add `.gitleaks-version`, `.gitleaks.toml`, `scripts/gitleaks_gate.py`, and the local pre-commit hook configuration using the same native binary.
10. Install Gitleaks from the selected official release outside tracked files, verify its release artifact, and record installation provenance without adding a secret or binary to Git.
11. Implement and run the mandatory directory/stdin installation canary before any clean scan.
12. Add unit and integration tests, then add the remaining secret-hygiene and repository-scanning tests.
13. Run package import, the complete pytest suite, pre-commit, Gitleaks working-tree/history scans, ignore checks, and `git diff --check`.
14. Verify no prohibited runtime file or unrelated-project change exists and no secret-bearing temporary artifact remains.
15. Write `docs/evidence/phase-01.md`, update `README.md` and `PROGRESS.md`, set implementation to `READY_FOR_REVIEW`, and stop without starting Phase 2.

## 14. Test plan

### Unit tests

- Accept each canonical profile and reject every invalid profile/mode/exposure combination.
- Reject wrong schema versions, unknown fields, invalid IDs, unsafe YAML shapes, and credential-like keys at arbitrary nesting depth.
- Confirm generated JSON Schema enum values and closed-object behavior.
- Accept exact-scope synthetic credentials from secure files while keeping `repr`, validation errors, and serialization redacted.
- Reject placeholders, empty values, duplicates, malformed assignments, interpolation, cross-scope names, unknown names, oversized files, and invalid UTF-8.
- Reject non-Linux or missing security primitives before opening a credential file.
- Reject wrong owner, `0640`/`0644`/`0660` files, non-`0700` directories, symlinks, FIFOs/devices, path traversal, post-open type changes, and unsupported metadata.
- Redact exact registered values and supported patterns inside strings, mappings, lists, tuples, URLs, headers, dataclasses, Pydantic models, log arguments, exceptions, and traces.
- Prove unsupported objects and sanitizer failures produce fixed redacted markers without raw `repr` fallback.

### Integration tests

- Load each tracked profile independently from credentials and produce a deterministic non-secret configuration hash.
- Load a secure synthetic simulator credential file and gateway credential file through their separate explicit loaders.
- Reject a shared file containing both scopes and prove neither model exposes the other scope.
- Pass synthetic secrets through logging, exception, and trace formatting and prove they are absent from all captured output.
- Serialize scenario/configuration projections and prove credentials and `SecretStr` values cannot enter them.
- Confirm `.env.example` files remain load-invalid placeholders and remain Git-visible while actual secret paths are ignored.

### Security tests

- Run the mandatory Gitleaks `dir` and `stdin` installation canary and both clean controls.
- Confirm the selected release, version file, resolved binary, pre-commit hook, and acceptance test all identify the same binary.
- Run Gitleaks against tracked/current source and complete nested-repository history only after the canary passes.
- Ensure no inline suppression or broad allowlist can hide the canary.
- Search prompts/log-like values, stdout, stderr, reports, exceptions, traces, and fixture directories for synthetic plaintext.
- Assert no real-looking credential literal is committed in fixtures; generate every detection value at runtime.
- Guard against accidental network access and imports from `bitcoin-agent-project`.

### End-to-end tests

There is no simulator end-to-end test in Phase 1 because no simulator, provider, gateway, wallet, database, or service exists. The configuration-boundary integration test is the highest-level Phase 1 behavior. The plan records this explicit non-applicability rather than creating a fake runtime E2E test.

## 15. Failure cases and required behavior

- Unsupported platform or missing POSIX primitive: fail before touching credential content.
- Insecure directory/file metadata, symlink, special file, ownership mismatch, or race: fail closed with sanitized error.
- Missing, malformed, placeholder, duplicate, mixed-scope, or unknown credentials: reject without echoing values or source lines.
- Malformed or unsafe scenario YAML: reject without loading a credential source or partially accepting defaults.
- Undeclared or inconsistently declared OpenRouter plaintext exposure: reject the complete scenario configuration.
- Secret scanner or redactor cannot inspect an object safely: redact the entire object; never emit raw formatting.
- Logging installation is omitted by a future entry point: later runtime acceptance must fail; Phase 1 exposes no global import-time side effect.
- Gitleaks missing, wrong version, wrong checksum, unverified source, or prohibited `v8.30.1`: fail before scanning.
- Gitleaks canary does not detect in either mode, returns the wrong code/rule, leaks plaintext, or flags the clean control: fail Phase 1 even if all repository scans are clean.
- Gitleaks repository/history finding: fail and investigate without committing a baseline or allowlist automatically.
- A real secret is discovered: stop, do not print or commit it, preserve only redacted incident metadata, and request separate authorization for revocation/rotation or history remediation.

## 16. Research and security invariants

- Scenario configuration is non-secret, versioned, deterministic, reviewable, and hashable.
- Credentials exist only in an explicit process scope and never in scenario YAML, committed examples, ordinary logs, traces, reports, or public exports.
- The simulator scope never receives Bitcoin RPC credentials; the future gateway scope never receives the OpenRouter credential.
- No implicit workspace `.env` discovery or runtime dependency on `bitcoin-agent-project` exists.
- Public, research, and private profiles remain distinct experimental/data-handling conditions.
- `inspect_plaintext` is owner-only, private-profile-only, and unavailable without explicit run-level declaration; configuration availability never triggers disclosure.
- A future provider round additionally requires a deliberate actor action, actor-scoped capability, ownership verification, and `acknowledge_remote_exposure=true`.
- Government, evaluator, administrator, other inhabitants, and ordinary researcher interfaces cannot retrieve wallet plaintext.
- Secret-bearing remote requests are never ordinary prompt logs; retained secret-bearing data, if implemented later, is encrypted and private.
- No secret is committed or printed, and no clean scanner result is trusted until the selected installation proves detection through the canary.
- Permission enforcement is a Linux/POSIX security contract and never degrades silently.
- Manual transaction construction, the prohibition on wallet-funded fallback, `four_split_40_30_20_10_v1`, P2WPKH/Core/fee/zero-confirmation decisions, and every later phase gate remain unchanged.
- Phase 1 changes only the independent nested project and does not modify protected legacy projects.

## 17. Acceptance criteria

Phase 1 implementation may stop at `READY_FOR_REVIEW` only when all of the following hold:

- The implementation matches the exact file inventory and no prohibited runtime surface exists.
- Direct and transitive dependencies are pinned and the package imports under Python 3.12 on Linux.
- All three tracked profiles validate exactly as specified; every invalid exposure combination fails.
- Credential files are read only through the supported descriptor/ownership/mode contract, and unsupported platforms fail before read.
- Examples contain placeholders only, secret paths are ignored, and examples remain trackable.
- All unit, integration, and security tests pass without real credentials or network access.
- The selected Gitleaks release is not `v8.30.1`, its source and checksums are verified, and pre-commit uses the same binary.
- Both leaky canary modes return exactly `1`, report `bitcoin-village-gitleaks-canary-v1`, and fully redact the synthetic plaintext; both clean controls return `0` with no finding.
- The canary runs and passes before clean working-tree/history scans; clean scans alone are not accepted as functional proof.
- Synthetic secrets are absent from stdout, stderr, reports, logs, exceptions, and traces.
- `git diff --check`, package import, pytest, pre-commit, ignore checks, and documentation consistency checks pass.
- Protected project states and recorded hashes remain unchanged.
- `docs/evidence/phase-01.md` contains every required item below and no secret value.
- `PROGRESS.md` records Phase 1 implementation as `READY_FOR_REVIEW`; Phase 2 remains unstarted.

## 18. Required evidence

`docs/evidence/phase-01.md` must record:

- date, nested Git base commit, final changed-file list, and final unstaged/staged status;
- Linux distribution/kernel, architecture, Python version, effective UID test context, and filesystem used for permission tests;
- direct dependency versions, complete lock hash, and package-import result;
- valid profile matrix and invalid exposure/credential matrix results;
- exact `.gitignore` checks for ignored secrets/artifacts and trackable examples;
- permission/security-platform test results, including unsupported-platform pre-read failure;
- redaction/log/exception/trace test results using synthetic values only;
- selected Gitleaks release and tag/commit, installation source URL, archive filename, official checksum-manifest source, expected archive SHA-256, independently computed archive SHA-256, installed binary SHA-256, architecture, and version output;
- an explicit statement that `v8.30.1` was not used;
- canary command shapes, `dir` and `stdin` statuses, clean-control statuses, configured rule ID, parsed-report assertions, and plaintext-absence assertions without recording the synthetic value;
- pre-commit, working-tree/directory, and full-history scan commands and results, listed only after canary success;
- pytest, `git diff --check`, and documentation consistency results;
- proof that no Docker, Core, wallet, RPC, database, LLM, economy, or secret-export runtime file was created;
- protected legacy Git states and hashes relevant to the phase;
- known limitations, including Linux/POSIX-only support and the declarative-only nature of wallet-secret modes.

## 19. Rollback and recovery

Phase 1 has no database, wallet, service, migration, or persistent simulator state. Normal rollback is therefore file-scoped:

1. Preserve Phase 0 commits and evidence.
2. Revert the Phase 1 implementation commit with a normal Git revert, or remove only Phase 1-created files and restore only Phase 1-modified files before commit.
3. Never delete, inspect, print, or commit user-created files under ignored `secrets/` during rollback.
4. Remove only the project-local ignored Gitleaks tool cache when the user explicitly requests tool cleanup; do not touch system installations.
5. If a scanner version is defective, keep Phase 1 blocked, record the redacted failure, select a fixed release explicitly, update the version pin, repeat checksum verification, and rerun the full canary before any scan is trusted.
6. If a real credential entered Git history, do not rewrite history automatically. Stop, request separate authorization, rotate/revoke through the owning external system, and retain only redacted incident evidence.

## 20. Explicit non-goals

- Implementing Docker or Compose configuration.
- Installing, starting, configuring, or contacting Bitcoin Core.
- Creating wallets, addresses, keys, seeds, passphrases, descriptors, or backups.
- Implementing Bitcoin RPC, PSBT, signing, broadcasting, mempool, or mining code.
- Implementing SQLite, JSONL, snapshots, migrations, or persistence.
- Implementing OpenRouter or any LLM/provider adapter, HTTP request, prompt, memory, or model call.
- Implementing economy, government, evaluator, administrator, actor, or world-engine behavior.
- Implementing `sealed_export`, `inspect_plaintext`, encrypted replay retention, or any runtime secret transport.
- Reading or rotating existing workspace credentials.
- Modifying `bitcoin-agent-project`, shared analysis code, TFM files, Boltzmann, root workspace documentation, or unrelated projects.
- Adding cross-platform permission fallbacks or claiming Windows/macOS support.
- Beginning Phase 2.

## 21. Terminal state for this planning run

- Plan: `APPROVED`
- Phase 1 implementation: `APPROVED`
- Implemented runtime surface: Phase 1 security and configuration foundation only
- Next action: prepare the Phase 2-specific plan in a separate planning-only run; do not implement Phase 2
