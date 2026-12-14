# MOHSEN AI — QA & Release Report

**Report date:** 2026-12-14  
**Current development baseline:** `develop` at `d07bf1001db2dc04295a41ac9e808a0c2eafca11`  
**Stable branch:** `main` at `986736ce4b92f7a050cbcdd6ae84237056eb2e9c` (unchanged)  
**QA source branch:** `automation/qa-release` at `8701710bdeb5d0a9bcc0014115b879719f8c2237`  
**Synced QA work branch:** `automation/qa-release-sync` (rebased onto the current develop baseline)

## Repository state

The repository is currently public. Git commit metadata in the existing history contains the owner's author email. This is not a password or API credential, but it is personal contact information visible to anyone who can read the public Git history. The tracked-file scanner does not inspect commit metadata. The owner has asked development to continue; visibility has not been changed and no history rewrite has been attempted.

The owner should enable GitHub's private/noreply commit email for future command-line commits if they prefer not to publish their personal email. This does not rewrite existing commits. No account settings or branch-protection settings were changed by this work.

## Pull requests and integration

| PR | State | Result |
|---|---|---|
| [#1 Core runtime](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/1) | Merged on 2026-12-14 | Added the reminder scheduler, task/note lifecycle, audit events, resource endpoint, backup/restore, and shutdown handling. Before merge, restore was changed to use a shared in-process SQLite lock and SQLite's backup API against the existing database file; a concurrency serialization regression test was added. |
| [#2 Model Lab](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/2) | Merged | Adds the optional byte-tokenizer/Transformer/local training prototype. It is randomly initialized and not connected to Core free-form chat. |
| [#3 QA gates](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/3) | Open, Draft, stale base | Its source branch is 29 commits ahead and 9 behind the new develop baseline, so it is not being merged as-is. The QA files have been transplanted to `automation/qa-release-sync` on top of the current develop baseline for a fresh PR and CI run. |

## Validation evidence

### Current Core Runtime PR validation

- [Pull-request workflow run 49385419244](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49385419244): passed; pytest reported **34 passed**, with one non-fatal Starlette/httpx deprecation warning.
- [Push workflow run 49385402575](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49385402575): passed; this branch-only run reported 18 passed. The pull-request run above tested the change against the then-current develop base.

### Previous full QA matrix (not current-head evidence)

On QA branch head `8701710bdeb5d0a9bcc0014115b879719f8c2237`:

- [Matrix run 46709669827](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46709669827): successful Ubuntu/Windows × Python 3.11/3.12 matrix.
- [Full test run 46709669867](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46709669867): 36 passed.

Those checks include Ruff, pytest/coverage, dependency consistency, repository audits, real-process Core/Admin smoke tests, package build/install checks, and dependency advisory scanning. They are historical evidence for the older QA head only. The matrix must run again on `automation/qa-release-sync` before its QA result is treated as current.

### Known CI warning

The passing test jobs report a non-fatal Starlette/httpx TestClient deprecation warning. GitHub Actions also reports Node 20 deprecation warnings for some action versions. These warnings did not fail the cited runs.

## Functional and safety boundary

- Core supports explicit Arabic/English commands, task and note operations, due-reminder queuing, audit inspection, resource status, and local backup/restore.
- Reminders are queued for Admin/API polling. Native Windows/macOS/Linux desktop notifications are not implemented.
- Backups are local, currently unencrypted, and have no retention policy.
- Core API routes require the configured bearer token. Keep Core and Admin on `127.0.0.1`.
- Admin browser routes still lack a login/session boundary. Do not expose Admin to a LAN or public network.
- The `سياسة الخصوصية.txt` file remains empty and unchanged for the owner to write.

## Model status and evaluation gaps

- The model prototype starts from random weights and is not connected to Core free-form chat; chat returns `503 model_not_ready`.
- The training CLI reads only explicitly selected local UTF-8 files. It does not crawl, download, or upload datasets.
- Existing synthetic tests are smoke/overfit checks, not an Arabic/English capability benchmark.
- The trainer still evaluates on training records; a genuine held-out validation split is not yet wired into the CLI.
- Checkpoint resume restores model and optimizer state but does not yet restore every Python/Torch/CUDA/batch-generator RNG state for exact replay.
- No approved real dataset, trained useful checkpoint, measured convergence, language-quality result, or 4 GB device performance result exists.

## Remaining release gates

1. Add and validate held-out model evaluation and complete checkpoint RNG restoration.
2. Implement and test the Admin login/session boundary; keep both services loopback-only until then.
3. Run manual installation/startup/use tests on the owner's Windows 4 GB RAM device.
4. Add backup encryption/retention decisions and native desktop reminder delivery if required.
5. Complete a security review, package/install verification, and required CI/branch-protection setup.
6. Run the full QA matrix on the synced QA branch and review any failures.
7. The owner writes the contents of `سياسة الخصوصية.txt`; development must leave it unchanged.

No release tag was created. No GitHub Release was published. This report does not declare MOHSEN release-ready.
