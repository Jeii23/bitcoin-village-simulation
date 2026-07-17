# Phase 1 Evidence — Security and Configuration Foundation

- Date: 2026-07-17
- Evidence status: `APPROVED`
- Phase 0 implementation: `APPROVED`
- Phase 1 plan: `APPROVED`
- Phase 1 implementation: `APPROVED`
- Phase 2 implementation: `NOT_STARTED`
- Phase 2 plan: not prepared

## Scope and Git baseline

This evidence covers only the approved Phase 1 security and configuration foundation. The nested repository began clean on branch `main` at `9dc242cf938b29ccf6929b23312f82079857bdf3`, one commit ahead of `origin/main` (`75fd82c`). No Phase 1 implementation file existed before this run. The workspace root is not a Git repository.

Phase 1 creates or modifies exactly these paths:

```text
.env.bitcoin-gateway.example
.env.example
.gitleaks-version
.gitleaks.toml
.gitignore
.pre-commit-config.yaml
IMPLEMENTATION_PHASES.md
PROGRESS.md
README.md
docs/evidence/phase-01.md
pyproject.toml
requirements.in
requirements.lock
scenarios/profiles/private_v1.yaml
scenarios/profiles/public_v1.yaml
scenarios/profiles/research_v1.yaml
scripts/gitleaks_gate.py
src/bitcoin_village/config.py
src/bitcoin_village/security/__init__.py
src/bitcoin_village/security/credentials.py
src/bitcoin_village/security/redaction.py
src/bitcoin_village/security/secret_scan.py
tests/integration/test_configuration_boundary.py
tests/security/test_gitleaks_installation.py
tests/security/test_secret_hygiene.py
tests/unit/test_config.py
tests/unit/test_credentials.py
tests/unit/test_redaction.py
```

`IMPLEMENTATION_PHASES.md` is included because the implementation request explicitly requires the canonical status surface to move Phase 1 to `READY_FOR_REVIEW` while leaving Phase 2 `NOT_STARTED` with no plan prepared. The approved Phase 1 plan itself remains unchanged.

### Review-hardening refinement

The Phase 1 correction run began from a clean `main` at `630f7cbbe37c20fe4f907fb85491a39c589bde2a`, with Phase 1 still `READY_FOR_REVIEW` and Phase 2 `NOT_STARTED`. It modifies exactly these 11 Phase 1 paths:

```text
IMPLEMENTATION_PHASES.md
PROGRESS.md
README.md
docs/evidence/phase-01.md
src/bitcoin_village/config.py
src/bitcoin_village/security/credentials.py
src/bitcoin_village/security/redaction.py
src/bitcoin_village/security/secret_scan.py
tests/unit/test_config.py
tests/unit/test_credentials.py
tests/unit/test_redaction.py
```

No dependency input or lock, scenario profile, Gitleaks configuration or version, policy value, runtime module, Phase 2 plan, or unrelated-project path changed. The approved Phase 1 architecture and non-goals remain intact.

### Encoded-URL canonicalization correction

The encoded-URL correction began from a clean `main` at `97b2620419da885dafc921a494f72392fd1357f4`, three commits ahead of `origin/main`, with Phase 1 still `READY_FOR_REVIEW` and Phase 2 `NOT_STARTED`. It modifies exactly these five Phase 1 paths:

```text
PROGRESS.md
docs/evidence/phase-01.md
src/bitcoin_village/security/redaction.py
src/bitcoin_village/security/secret_scan.py
tests/unit/test_url_security.py
```

No approved plan, dependency input or lock, scenario profile, credential loader, Gitleaks configuration or version, policy value, Phase 2 plan, or unrelated-project path changed. The approved Phase 1 architecture and non-goals remain intact.

### Embedded encoded-URL correction

The embedded encoded-URL correction began from a clean `main` at `1fa409a34c43a584f40daba3a951f9387d21e3f6`, four commits ahead of `origin/main`, with Phase 1 still `READY_FOR_REVIEW` and Phase 2 `NOT_STARTED`. It modifies exactly these five Phase 1 paths:

```text
PROGRESS.md
docs/evidence/phase-01.md
src/bitcoin_village/security/redaction.py
src/bitcoin_village/security/secret_scan.py
tests/unit/test_embedded_url_security.py
```

No approved plan, dependency input or lock, scenario profile, credential loader, Gitleaks configuration or version, wallet-secret policy, Phase 2 plan, or unrelated-project path changed. The approved Phase 1 architecture and non-goals remain intact.

## Validation platform

| Property | Verified value |
| --- | --- |
| Operating environment | Linux `6.6.87.2-microsoft-standard-WSL2` |
| Architecture | `x86_64` |
| Python | CPython `3.12.3` |
| Effective UID | `1000` |
| Project filesystem | WSL2 Linux `ext4` (`stat -f`: `ext2/ext3`) |
| POSIX test context | Current-user-owned temporary directories/files with actual `0700`/`0600` modes; synthetic metadata used only for wrong-owner and post-open type-change negatives |

The project is on the Linux filesystem, not a Windows-mounted path. Unsupported platforms and absent POSIX primitives are tested to fail before any credential path is opened.

## Dependencies and lock

Direct pins:

| Scope | Dependency | Version |
| --- | --- | ---: |
| Runtime | Pydantic | `2.11.7` |
| Runtime | PyYAML | `6.0.2` |
| Development | pytest | `8.4.1` |
| Development | pre-commit | `4.6.0` |
| Build backend | setuptools | `80.9.0` |

The Python 3.12 lock contains exact pins for `annotated-types 0.7.0`, `cfgv 3.5.0`, `distlib 0.4.3`, `filelock 3.30.2`, `identify 2.6.19`, `iniconfig 2.3.0`, `nodeenv 1.10.0`, `packaging 26.2`, `platformdirs 4.10.0`, `pluggy 1.6.0`, `pre-commit 4.6.0`, `pydantic 2.11.7`, `pydantic-core 2.33.2`, `Pygments 2.20.0`, `pytest 8.4.1`, `python-discovery 1.4.4`, `PyYAML 6.0.2`, `setuptools 80.9.0`, `typing-inspection 0.4.2`, `typing-extensions 4.16.0`, and `virtualenv 21.6.1`.

- `requirements.lock` SHA-256: `9fdb78078948439c7dbbd83479b3a6a6cacfbcdcba7e1c2af04ff8b6e30923ab`
- `pip check`: PASS, no broken requirements.
- Package import: PASS; `PYTHONPATH=src .venv/bin/python -c "import bitcoin_village; print(bitcoin_village.__version__)"` returned `0.0.0`.
- Prohibited dependencies absent: `python-dotenv`, `pydantic-settings`, provider/HTTP SDKs, Bitcoin libraries, SQLAlchemy, and Docker dependencies.

## Configuration profile matrix

| Tracked profile | Data profile | Allowed wallet-secret modes | Remote declaration | Retention | Deterministic SHA-256 |
| --- | --- | --- | --- | --- | --- |
| `public_v1.yaml` | `public` | exactly `disabled` | false; provider and acknowledgement absent | `none` | `2f442eeeeeb1ac34b606a005586386090779f96685fa61d666c9c309de4c00fa` |
| `research_v1.yaml` | `research` | exactly `sealed_export` | false; provider and acknowledgement absent | `none` | `1beef88c9f95ac244b7fdc3df5f97cfa02cc509761fc434ec8f1959d17493f5f` |
| `private_v1.yaml` | `private` | exactly `sealed_export`, `inspect_plaintext` | true; OpenRouter and exact run-level acknowledgement required | `none` | `0cc6edbb4fdadada433232486fd731d1f155f2b978855d39824ee325073ecd7a` |

The 58-test configuration unit matrix passed. It accepts the three canonical profiles and rejects wrong profile/mode combinations, undeclared or inconsistent remote exposure, wrong acknowledgement/provider/retention values, invalid identifiers/schema versions, extra keys, duplicate mapping keys at every level, all aliases before construction, recursive mapping/sequence aliases, alias expansion, multiple documents, malformed tags, unsafe YAML shapes, excessive node counts, and credential-like keys at arbitrary nesting depth. Parser, constructor, recursion, and schema failures surface only as sanitized `ScenarioConfigError` codes. Scenario loading does not consult process environment values or any `.env` path.

## Credential and POSIX boundary results

The 50-test credential unit matrix passed with generated synthetic values only:

- simulator scope accepts only the OpenRouter field;
- Bitcoin gateway scope accepts only the two Bitcoin Core RPC fields;
- mixed, cross-scope, duplicate, unknown, missing, empty, placeholder, interpolated, command-substituted, quoted, multiline, malformed-UTF-8, and oversized inputs fail closed;
- the platform gate requires Linux/Python 3.12, descriptor-relative opening, `O_PATH`, `O_NOFOLLOW`, and descriptor type metadata before credential content can be read;
- the loader walks every directory component with descriptor-relative `O_PATH | O_NOFOLLOW`, classifies the opened descriptor with `fstat`, explicitly rejects symlinks and non-directories, reuses only the verified descriptor as the next `dir_fd`, validates the final directory as owner-only `0700`, and validates the single opened credential descriptor as a current-user-owned regular `0600` file with one link before reading it;
- actual `0640`, `0644`, `0660`, special-bit, non-`0700` directory, file-symlink, final-directory symlink, intermediate/nested directory symlink, FIFO, hard-link, traversal, wrong-owner, and post-open non-regular metadata cases are rejected;
- a deterministic filesystem simulation proves that following a directory symlink under the old `O_DIRECTORY | O_NOFOLLOW` combination does not bypass the new `O_PATH` descriptor classification;
- missing `O_PATH`, final-file symlinks, and directory-component symlinks fail before `os.read`; and
- every error contains only a safe machine code, a fixed known credential-scope label, a fixed known field when applicable, and required mode; arbitrary filenames, supplied values, and raw lines are absent.

The placeholder examples are tracked mode-`0644` documentation inputs and remain invalid if copied unchanged into otherwise secure files.

## Secret scanning, redaction, logging, exceptions, and traces

The 31-test existing redaction/scanner unit matrix, 15-test encoded-URL unit matrix, 17-test embedded-URL unit matrix, and 20-test integration boundary matrix passed. Verified behavior includes:

- HMAC-SHA-256 fingerprints keyed by a caller-provided run-local key;
- finding objects expose category, secret-free structural location, rule ID, and keyed fingerprint only;
- exact registered-value and context-specific authorization, provider-key, RPC assignment, WIF/extended-private-key, labelled seed/mnemonic, passphrase, URL-user-information, and sensitive-query detection;
- no generic long/high-entropy scientific-text classification;
- recursive handling of mappings, mapping keys, lists, tuples, dataclasses and dynamic field names, Pydantic models, exceptions, header names, URLs, and log arguments;
- structure-preserving copies, whole-value redaction for sensitive keys, cycle handling, no source mutation, and fixed markers for unsupported objects or sanitizer failure;
- no arbitrary-object raw `repr` fallback;
- sanitized exceptions without raw `str`/`repr` invocation;
- sanitized trace metadata containing only exception class/message and filename/function/line, with no frame locals or source lines;
- deterministic placeholders for registered or recognizable secret material in mapping keys, nested keys, field-like labels, header names, query names, and scanner locations;
- shared, strict UTF-8 URL-component canonicalization across authority text, user information, path components, query names and values, fragments, and nested URLs, with at most four percent-decoding rounds and three nested-URL levels;
- inspection of every decoded representation for registered values and recognizable credential patterns, including non-sensitive query values, while clean output reuses only the original raw encoded component;
- fail-closed whole-component findings and placeholders for malformed percent triplets, decoded non-UTF-8 bytes, excessive component size, continued canonicalization after the decoding bound, and nested URLs beyond the nesting bound;
- case-insensitive extraction of embedded `http://` and `https://` candidates from arbitrary text, with fixed indexed finding locations, hard textual delimiters, balanced closing-bracket handling, and preservation of surrounding punctuation and non-sensitive text;
- a maximum of 64 embedded candidates and 64 KiB per candidate; ambiguous or oversized candidates are redacted completely, and candidate-count overflow redacts the remaining uninspected region rather than emitting it;
- byte-for-byte preservation of clean embedded URLs and mandatory post-sanitization rescanning of unsafe candidates before any reconstructed URL is emitted;
- explicit, idempotent logging installation that sanitizes logger name, pathname, filename, module, function, thread/process/task names, messages, arguments, structured extras, exception information, and stack information before emission, followed by redaction of the complete formatted string;
- undecodable byte sequences produce an `opaque_binary` finding whose only material-derived metadata is a keyed HMAC fingerprint; redaction and `require_clean` fail closed;
- scenario serialization cannot accept or contain credential objects or `SecretStr` values.

## Ignore and placeholder checks

`git check-ignore --no-index` tests passed for ignored `.env`, `.env.*`, `secrets/`, `.tools/`, run, wallet, Core, snapshot, key, backup, database, JSONL, PSBT, raw-transaction, wallet, seed, key, PEM, cookie, backup, and Gitleaks-report paths. Both example files, scenario YAML, security source, tests, and evidence Markdown remain visible to Git. Example parsing found only comments, blank lines, and the exact approved placeholders.

## Gitleaks installation and functional proof

| Property | Verified value |
| --- | --- |
| Selected release | `v8.30.0` |
| Release commit shown upstream | `6eaad03` |
| Prohibited release | `v8.30.1` was not used |
| Architecture/archive | `linux_x64`, `gitleaks_8.30.0_linux_x64.tar.gz` |
| Official archive source | `https://github.com/gitleaks/gitleaks/releases/download/v8.30.0/gitleaks_8.30.0_linux_x64.tar.gz` |
| Official checksum manifest | `https://github.com/gitleaks/gitleaks/releases/download/v8.30.0/gitleaks_8.30.0_checksums.txt` |
| Expected archive SHA-256 from manifest | `79a3ab579b53f71efd634f3aaf7e04a0fa0cf206b7ed434638d1547a2470a66e` |
| Independently computed archive SHA-256 | `79a3ab579b53f71efd634f3aaf7e04a0fa0cf206b7ed434638d1547a2470a66e` |
| Downloaded manifest SHA-256 | `78e53de2429bde6500a6f22793546babe6ae75634a0c250c37e3a07703856a90` |
| Installed binary SHA-256 | `8b6fd684fcd5b4ebe39b68abb072ce59e1063ce7ed4abd556157697845f1f088` |
| Binary version output | `8.30.0` |
| Local binary | ignored `.tools/gitleaks/8.30.0/gitleaks` |

The ignored installation record binds the selected tag, official sources, expected/computed archive hashes, and installed binary hash. The standard-library gate verifies that record, recomputes the binary hash, rejects an altered version pin, and never downloads software.

The mandatory installation canary runs these command shapes with the project config, `--redact=100`, JSON reports in a temporary directory, finding exit code `1`, banners/colors disabled, and inline suppression ignored:

```text
gitleaks dir <temporary-leaky-directory> <required flags>
gitleaks stdin <synthetic value supplied only through subprocess stdin> <required flags>
```

Results:

| Canary/control | Required status | Actual status | Result |
| --- | ---: | ---: | --- |
| Temporary-directory finding | `1` | `1` | configured rule `bitcoin-village-gitleaks-canary-v1` found |
| Stdin finding | `1` | `1` | configured rule `bitcoin-village-gitleaks-canary-v1` found |
| Temporary-directory clean control | `0` | `0` | no finding; stale report entry cleared |
| Stdin clean control | `0` | `0` | no finding; stale report entry cleared |

Both reports were parsed, their secret fields were fully redacted, and the complete synthetic value and captured 32-hex secret portion were absent from stdout, stderr, report bytes, exception text, assertion messages, and captured logs. The value existed only in memory, subprocess stdin, and the pytest/gate temporary directory, which was removed automatically. A separate generated WIF test proves the custom private-key rule detects the intended full-token shape while a generated 64-hex checksum negative control remains clean.

Only after canary success:

- `.venv/bin/python scripts/gitleaks_gate.py repository`: PASS, current tracked/untracked non-ignored repository snapshot clean;
- `.venv/bin/python scripts/gitleaks_gate.py history`: PASS, complete nested-repository history clean;
- `.venv/bin/python scripts/gitleaks_gate.py staged`: PASS after exact-path staging;
- `PRE_COMMIT_HOME=.tools/pre-commit .venv/bin/pre-commit run --all-files`: PASS using the same local gate and native binary.

No baseline, `.gitleaksignore`, inline suppression, broad example/test/document allowlist, Docker image, package-manager alias, or `latest` selector exists.

## Test and validation commands

Commands were run from the nested project unless stated otherwise:

```text
PYTHONPATH=src .venv/bin/python -c "import bitcoin_village; print(bitcoin_village.__version__)"
.venv/bin/pip check
.venv/bin/python -m pytest -q tests/unit/test_config.py
.venv/bin/python -m pytest -q tests/unit/test_credentials.py
.venv/bin/python -m pytest -q tests/unit/test_redaction.py
.venv/bin/python -m pytest -q tests/unit/test_url_security.py
.venv/bin/python -m pytest -q tests/unit/test_embedded_url_security.py
.venv/bin/python -m pytest -q tests/integration/test_configuration_boundary.py
.venv/bin/python -m pytest -q tests/security
.venv/bin/python -m pytest -q
.venv/bin/python scripts/gitleaks_gate.py canary
.venv/bin/python scripts/gitleaks_gate.py repository
.venv/bin/python scripts/gitleaks_gate.py history
.venv/bin/python scripts/gitleaks_gate.py staged
PRE_COMMIT_HOME=.tools/pre-commit .venv/bin/pre-commit run --all-files
git diff --check
git diff --cached --check
git status --short
git diff --cached --name-only
```

Results:

- Configuration units: PASS, `58 passed`.
- Credential/POSIX units: PASS, `50 passed`.
- Redaction/log/trace units: PASS, `31 passed`.
- Encoded-URL scanner/redactor units: PASS, `15 passed`.
- Embedded-URL scanner/redactor units: PASS, `17 passed`.
- Configuration-boundary integration: PASS, `20 passed`.
- Security/Gitleaks suite: PASS, `22 passed`.
- Existing package-import test: PASS, `1 passed` as part of the full suite.
- Complete Phase 1 pytest suite: PASS, `214 passed`.
- Gitleaks canary, repository, history, staged, and pre-commit gates: PASS in the required order.
- `git diff --check` and `git diff --cached --check`: PASS.
- Documentation status consistency and exact changed-path inspection: PASS.

## Protected-project non-regression

| Protected surface | Post-implementation result |
| --- | --- |
| `bitcoin-agent-project/` | Clean at `6bae34ebb68e8f2ea15c56e3bc39aad37e7ae5a4` |
| `bitcoin-agent-project/src/bitcoin_ai_agent.py` | SHA-256 `11069136ddc7df6be6830fdcbf2328e6eec7d77725602664042f7a365d1a3433` |
| `bitcoin-agent-project/src/psbt_creator.py` | SHA-256 `6dd2a41aaf576226269dd80bf4234e32ac0c0a36ed4c9016babba708ba4459d3` |
| `bitcoin-agent-project/experiments/experiment_runner.py` | SHA-256 `41adcff6787b4acbc4c7b5f1febf82cb941e7b6c189066042676a1213d64742e` |
| `bitcoin-agent-project/experiments/wallet_baseline_runner.py` | SHA-256 `ffbb961b2e638e956869f34a7b42fe474641555fe7b4dd352a47aeeae68298dd` |
| `analysis/scoring/privacy_scorer_v2.py` | SHA-256 `9b473c2e73e3b536a0b4e467ca244474f13015b521996f10c77dde0432c7bb5b` |
| `TFM/fund_seed_utxo_set.py` | SHA-256 `db0558427ed405074384c505c97307d670453f203ebae47218a8847d9307a971` |
| `tools/boltzmann/boltzmann/linker/txos_linker.py` | SHA-256 `72c7c713c8b8558deb444c9b266a6baceca2f6468c9e60fa455543a68d3b9072` |
| `tools/boltzmann/boltzmann/utils/bitcoind_rpc_wrapper.py` | SHA-256 `31c0feb98ed83f5ca6f8bca0e026420798621f9d0b2fba2b3263e7caa15c314f` |

All hashes match Phase 0 evidence. The current workspace copy of `tools/boltzmann/` does not expose nested Git metadata, so its previously recorded commit cannot be re-read here; the two protected file hashes are the available byte-level non-regression proof. No root workspace document or unrelated project path changed.

## Non-goal and prohibited-surface proof

The exact changed-path inspection and security tests prove that Phase 1 did not create Docker/Compose files, Bitcoin Core configuration, RPC or gateway runtime code, wallets, addresses, keys, seeds, passphrases, descriptors, PSBT/signing/broadcast code, databases, migrations, JSONL persistence, snapshots, OpenRouter/HTTP clients, prompts, memories, model calls, economy/government/evaluator/administrator modules, secret export, plaintext transport, or encrypted replay. No real provider call, RPC call, Docker command, wallet operation, or network operation occurred during tests. The only network operation was acquisition of the exact Gitleaks release archive and checksum manifest for installation-time verification.

## Exact staged Git status

For the review-hardening final gate, all 11 paths listed in the refinement scope are staged and there are no unstaged changes. Porcelain status consists only of `M` entries for those paths, and the exact staged path list is identical to the refinement list. Post-commit cleanliness and the final commit object ID are verified after this evidence is committed and reported in the handoff.

For the encoded-URL correction final gate, all five paths listed in the correction scope are staged and there are no unstaged changes. Porcelain status consists only of four `M` entries and one `A` entry for those paths, and the exact staged path list is identical to the correction list. Post-commit cleanliness and the final commit object ID are verified after this evidence is committed and reported in the handoff.

For the embedded encoded-URL correction final gate, all five paths listed in that correction scope are staged and there are no unstaged changes. Porcelain status consists only of four `M` entries and one `A` entry for those paths, and the exact staged path list is identical to the correction list. Post-commit cleanliness and the final commit object ID are verified after this evidence is committed and reported in the handoff.

## Known limitations

- Credential loading is intentionally Linux/Python-3.12/POSIX-only. Windows, macOS, Windows-mounted WSL paths, and filesystems without enforceable ownership/mode semantics are unsupported and fail closed.
- `sealed_export`, `inspect_plaintext`, OpenRouter exposure acknowledgement, and encrypted private replay retention are policy values only. No wallet-secret access, encryption, provider transport, retention, or runtime acknowledgement action exists in Phase 1.
- Pattern scanning complements exact run-registered values but cannot prove that every future secret format is detectable. Later adapters must register actual in-process secrets and preserve default-deny preflight behavior.
- The native Gitleaks binary and its installation record are ignored local tools. A clean checkout must reacquire `v8.30.0` from the recorded official URLs, verify the recorded archive checksum, compute the installed binary checksum, and rerun both canaries before accepting a scan.
- Phase 1 creates no simulator end-to-end test because no simulator runtime exists; the configuration-boundary integration suite is the highest applicable behavior test.

## Recovery procedure

1. Preserve Phase 0 commits and evidence.
2. Revert the Phase 1 embedded encoded-URL correction, encoded-URL canonicalization correction, review-hardening, and original implementation commits in reverse order with normal Git reverts; do not rewrite history automatically.
3. Never inspect, print, stage, delete, or overwrite any user-created ignored file under `secrets/` during recovery.
4. Recreate the Python environment from `requirements.lock` if dependency recovery is needed.
5. Reacquire only Gitleaks `v8.30.0` from the recorded official source, verify the official manifest checksum and installed binary checksum, then rerun the complete directory/stdin canary before trusting any clean scan.
6. Remove the ignored project-local Gitleaks cache only on an explicit cleanup request.
7. If a real credential is ever found, stop without printing it or rewriting history, preserve only permitted redacted metadata, and request separate authorization for revocation/rotation and any history remediation.

## Review gate

Phase 1 implementation stops at `READY_FOR_REVIEW`. Phase 2 implementation is `NOT_STARTED`; its phase-specific plan has not been prepared. This run neither begins nor plans Phase 2.

## 2026-07-17 explicit user-approval record

Jaume explicitly approved the complete Phase 1 implementation, including the original security and configuration foundation and every recorded review-hardening correction through commit `63b134d` (`security: sanitize embedded encoded URLs`). The Phase 1 evidence and implementation are now `APPROVED`.

All earlier `READY_FOR_REVIEW` statements above are retained as dated implementation and correction chronology. This approval record does not alter or remove any implementation, validation, security, Git, limitation, or recovery evidence. At the approval boundary, Phase 2 implementation remains `NOT_STARTED` and its phase-specific plan has not yet been prepared.
