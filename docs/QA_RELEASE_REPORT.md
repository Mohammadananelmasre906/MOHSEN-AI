# MOHSEN AI — QA & Release Report

**Report date:** 2026-12-14  
**Current development baseline:** `develop` after Admin session hardening merge `9e60b971d70ba222c48bd74fa8accb9bda0c01d4`  
**Stable branch:** `main` at `986736ce4b92f7a050cbcdd6ae84237056eb2e9c` (unchanged)  
**QA source branch:** `automation/qa-release` at `8701710bdeb5d0a9bcc0014115b879719f8c2237`  
**Integrated QA baseline:** PR #6 merged after fresh cross-platform matrix success

## Repository state

The repository is currently public. Git commit metadata in the existing history contains the owner's author email. This is not a password or API credential, but it is personal contact information visible to anyone who can read the public Git history. The tracked-file scanner does not inspect commit metadata. The owner has asked development to continue; visibility has not been changed and no history rewrite has been attempted.

The owner should enable GitHub's private/noreply commit email for future command-line commits if they prefer not to publish their personal email. This does not rewrite existing commits. No account settings or branch-protection settings were changed by this work.

## Pull requests and integration

| PR | State | Result |
|---|---|---|
| [#1 Core runtime](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/1) | Merged on 2026-12-14 | Added the reminder scheduler, task/note lifecycle, audit events, resource endpoint, backup/restore, and shutdown handling. Before merge, restore was changed to use a shared in-process SQLite lock and SQLite's backup API against the existing database file; a concurrency serialization regression test was added. |
| [#2 Model Lab](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/2) | Merged | Adds the optional byte-tokenizer/Transformer/local training prototype. It is randomly initialized and not connected to Core free-form chat. |
| [#3 QA gates](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/3) | Superseded by current QA sync | The original branch is stale and is not being merged. |
| [#5 Model Lab evaluation](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/5) | Merged on 2026-12-14 | Adds reproducible held-out partitions, bounded validation loss, and format-2 checkpoint RNG persistence; includes a CPU deterministic-resume regression test. Merge commit: `923d9d5105ad6d48f22ae2e888ff47b5838745b3`. |
| [#6 QA gates](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/6) | Merged on 2026-12-14 | Fresh QA gates on the Core + Model Lab baseline. Matrix run 49388952195 passed 52 tests in each Windows/Ubuntu × Python 3.11/3.12 environment, plus dependency audit, package verification, and runtime smoke. |
| [#7 Admin sessions](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/7) | Merged on 2026-12-14 | Adds owner login, signed eight-hour sessions, CSRF protection, login rate limiting, fail-closed configuration, and authenticated real-process smoke tests. Matrix run 49391182918 passed 58 tests in each of four OS/Python combinations. Merge commit: `9e60b971d70ba222c48bd74fa8accb9bda0c01d4`. |

## Validation evidence

### Current Core Runtime PR validation

- [Pull-request workflow run 49385419244](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49385419244): passed; pytest reported **34 passed**, with one non-fatal Starlette/httpx deprecation warning.
- [Push workflow run 49385402575](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49385402575): passed; this branch-only run reported 18 passed. The pull-request run above tested the change against the then-current develop base.

### Model Lab evaluation PR validation

- [Push workflow 49387852305](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49387852305) and [pull-request workflow 49387862401](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49387862401) both passed with **44 tests passed** after installing CPU-only PyTorch.
- The tests include held-out split determinism, duplicate-text grouping, legacy checkpoint compatibility, and exact CPU dropout continuation after saving and resuming a checkpoint.

### Previous full QA matrix (pre-Model-Lab-evaluation baseline)

On QA branch head `8701710bdeb5d0a9bcc0014115b879719f8c2237`:

- [Matrix run 46709669827](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46709669827): successful Ubuntu/Windows × Python 3.11/3.12 matrix.
- [Full test run 46709669867](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46709669867): 36 passed.

The PR #6 matrix included Ruff, pytest/coverage, dependency consistency, repository and Git-history audits, real-process Core/Admin smoke tests, source/wheel build and clean installation, and dependency advisory scanning. Its results were superseded by the post-Admin-hardening matrix for PR #7.

### Admin session validation

- [PR #7 QA matrix run 49391182918](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49391182918): all four Windows/Ubuntu × Python 3.11/3.12 jobs passed with **58 tests per environment**. The dependency vulnerability audit also passed.
- The real-process smoke test verified unauthenticated dashboard redirection, unauthenticated API rejection, owner login with a temporary CI password and signing key, rejection of state-changing requests without CSRF, then task/note/command integration through the authenticated Admin proxy.
- The wheel and source distribution built successfully, and a clean virtual environment installed the package and imported Core/Admin.
- PR #7 tests workflow passed **58 tests** on Python 3.12.

### Known CI warning

The passing test jobs report a non-fatal Starlette/httpx TestClient deprecation warning. GitHub Actions also reports Node 20 deprecation warnings for some action versions. These warnings did not fail the cited runs.

## Functional and safety boundary

- Core supports explicit Arabic/English commands, task and note operations, due-reminder queuing, audit inspection, resource status, and local backup/restore.
- Reminders are queued for Admin/API polling. Native Windows/macOS/Linux desktop notifications are not implemented.
- Backups are local, currently unencrypted, and have no retention policy.
- Core API routes require the configured bearer token. Keep Core and Admin on `127.0.0.1`.
- Admin requires a unique `MOHSEN_ADMIN_PASSWORD` (at least 16 characters) and a separate `MOHSEN_ADMIN_SESSION_SECRET` (at least 32 characters). It issues signed eight-hour HttpOnly/SameSite=Strict sessions, validates CSRF tokens for writes, rejects cross-origin login attempts, and rate-limits failed logins. Missing/short secrets fail closed with HTTP 503.
- Keep Core and Admin bound to `127.0.0.1`. Session protection does not make this single-owner beta safe for LAN/public exposure or multi-user access.
- The `سياسة الخصوصية.txt` file remains empty and unchanged for the owner to write.

## Model status and evaluation gaps

- The model prototype starts from random weights and is not connected to Core free-form chat; chat returns `503 model_not_ready`.
- The training CLI reads only explicitly selected local UTF-8 files. It does not crawl, download, or upload datasets.
- The CLI now makes deterministic held-out training/validation partitions; exact duplicate records are kept in the same partition, and a single text file is divided at a whitespace boundary.
- Validation loss is sampled from up to 16 deterministic windows across the held-out partition. It remains next-byte loss, not a human-rated Arabic/English capability benchmark or full-corpus perplexity report.
- Checkpoint format 2 persists Python, Torch CPU, available CUDA, and batch-generator RNG states. A CPU/dropout regression test confirms identical weights after an interrupted/resumed run. Legacy format-1 checkpoints remain loadable but cannot guarantee exact replay; MPS-specific RNG state is not stored.
- Existing synthetic tests remain smoke/overfit checks, not evidence of useful conversation ability.
- No approved real dataset, trained useful checkpoint, measured convergence, language-quality result, or 4 GB device performance result exists.

## Remaining release gates

1. Perform manual installation/startup/use and 4 GB RAM performance tests on the owner's Windows HP 250 G6; hosted CI cannot replace this check.
2. Decide and implement backup encryption/retention and native desktop reminder delivery if required.
3. Supply a rights-reviewed Arabic/English dataset, then perform real training and human language-quality evaluation. The model is still randomly initialized; no useful trained model or generation path exists yet.
4. Build and verify a user-facing Windows installer; CI has verified wheel/source packaging only.
5. Complete security review and required branch-protection setup. Admin remains loopback-only.
6. The owner writes the contents of `سياسة الخصوصية.txt`; development must leave it unchanged.

No release tag was created. No GitHub Release was published. This report does not declare MOHSEN release-ready.
