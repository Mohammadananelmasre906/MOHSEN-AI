# MOHSEN AI — QA & Release Report

**Report date:** 2026-12-01  
**Release target:** 2026-12-04  
**Validated code commit:** `87fd2dd8d9cfb245567eb53f520ae8880b103c01`  
**QA branch:** `automation/qa-release`  
**Develop base included in QA branch:** `190109c9aae94df33283abd769dd1aef07b26c66`  
**Stable branch:** `main` at `986736ce4b92f7a050cbcdd6ae84237056eb2e9c` (not modified)

## Repository and branch inspection

The repository is public. The inspected branch heads were:

- `main`: `986736ce4b92f7a050cbcdd6ae84237056eb2e9c`
- `develop`: `190109c9aae94df33283abd769dd1aef07b26c66`
- `automation/core-runtime`: `2502aca010bb4e8b3381b574c0dac0dd29f05a90`
- `automation/model-lab`: `1ab5bf657ad2907a0f0fb862eddfd8240d6955d1` (merged PR branch)
- `automation/qa-release`: `87fd2dd8d9cfb245567eb53f520ae8880b103c01`

Branch-protection status was false for every listed branch, including `main`. `main` and `develop` have diverged: develop is 23 commits ahead of main, while main has 2 commits not in develop. No main history was changed.

### Pull-request review and integration

| PR | Head / merge SHA | Result |
|---|---|---|
| [#1 Core runtime](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/1) | Head `2502aca010bb4e8b3381b574c0dac0dd29f05a90` | Still open. Existing CI run `46591535392`: 17 passed, 1 warning. QA finding posted: backup restore races the live SQLite/reminder runtime; do not merge until coordinated restore and concurrency/Windows regression tests are added |
| [#2 Model lab](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/2) | Merge commit `190109c9aae94df33283abd769dd1aef07b26c66` | Reviewed and merged into develop. Existing CI run `46663357099`: 26 passed, 1 warning |
| [#3 QA gates](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/3) | Validated code head `87fd2dd8d9cfb245567eb53f520ae8880b103c01` | QA matrix passed; PR is ready for review and remains unmerged |

PR #2 adds an optional local training/model-lab CLI. It is not wired into Core free-form chat, starts from random weights, and does not make MOHSEN a trained conversational assistant.

## QA validation results

The dedicated `qa-release` workflow passed on the PR merge ref and branch push:

- [QA push run `46706012444`](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46706012444): success.
- [QA pull-request run `46706023980`](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46706023980): success.
- [Full tests push run `46706012440`](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46706012440): success, 31 passed.
- [Full tests pull-request run `46706024002`](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46706024002): success, 31 passed.

All four validation combinations passed: Ubuntu and Windows, Python 3.11 and 3.12. Each ran the 31-test suite with CPU-only PyTorch, Ruff, dependency consistency, repository audit, real-process Core/Admin smoke, and wheel/sdist packaging checks.

| Check | Result |
|---|---|
| Ruff correctness/static checks | Passed |
| Pytest | 31 passed on each matrix combination; one non-fatal Starlette/httpx deprecation warning |
| `pip check` | Passed |
| `pip-audit` | No known vulnerabilities found in declared Core/Admin runtime dependencies |
| CPU-only PyTorch install | Installed and exercised by model tests on Ubuntu and Windows |
| Repository privacy/artifact audit | Passed: 48 tracked files inspected |
| Real Uvicorn startup | Core and Admin both started successfully on loopback |
| API integration | Auth rejection, task/note create/list/search, supported command proxy, and honest `503 model_not_ready` response passed |
| Packaging | sdist and wheel built; wheel installed in a clean venv with Core/Admin imports passing |

The CPU-only PyTorch wheel carries a local version suffix that the PyPI-based `pip-audit` service cannot resolve. It was therefore excluded from the vulnerability scan, but it was installed and exercised by the test matrix. Do not interpret the audit as a vulnerability assessment of that custom PyTorch build.

### Coverage and remaining test gaps

Coverage is informational; no minimum threshold is enforced. On the Linux Python 3.12 run, 619 statements were measured with 89 missed (86%). Windows runs reported 85% (619 statements, 94 missed).

Notable module coverage:

- Admin entrypoint: 75%; upstream request/error handling and a couple of edge paths remain uncovered.
- Core API entrypoint: 74%; several assistant/API error and edge paths remain uncovered.
- SQLite store: 88%; database error/edge paths remain uncovered.
- Model transformer: 86%; several validation/error branches remain uncovered.
- Training data loader: 82%; malformed/limit/error paths remain partly uncovered.
- Training engine: 88%.
- Training CLI: 97% after adding CLI wiring coverage.
- Compute capability detection varies by OS; the Windows-specific detection paths still need deeper hardware-mocked tests.

The suite does not yet establish language quality, real training convergence on the owner's device, or performance under the owner's 4 GB RAM constraint.

## Security, privacy, and Windows boundaries

- `سياسة الخصوصية.txt` remains empty. It was not populated; the detailed policy remains owner-written.
- `.env.example` contains placeholders only. The repository audit found no known secret patterns, personal contact details, real `.env` files, private datasets, model checkpoints, pretrained weights, or non-empty privacy-policy content among the 48 tracked files.
- The repository scan is heuristic; it cannot prove the entire Git history, GitHub metadata/settings, or every possible secret format is clean.
- `.gitignore` excludes real environment files, database files, datasets, checkpoints, and weights.
- Admin browser routes do not yet have a login/session gate. Keep Core and Admin bound to `127.0.0.1`; do not expose them to a LAN or public network.
- PR #1's backups are local and unencrypted, with no retention control. Restore concurrency is a release blocker until safely coordinated with the live scheduler/database.
- The Windows CI setup and smoke checks passed, but hosted runners do not replace a manual run on the owner's HP 250 G6 / 4 GB RAM machine.
- The repository is currently public. Earlier project setup specified private visibility; this run did not change repository visibility. The owner should confirm that public visibility is still intentional.
- No external services were purchased, no credentials were invented, and no account settings or branch-protection settings were changed.

## Release gate and owner actions

No release/tag was created. `main` remains unchanged. The beta is **not yet declared release-ready**.

Before a release candidate:

1. Resolve PR #1's restore/database concurrency finding and rerun the full combined matrix before merging it.
2. Perform a manual install/start/use check on the owner's Windows device, watching memory and startup behavior.
3. Keep Admin local-only until an authentication/session boundary is implemented and tested.
4. Owner to write the detailed privacy policy; this work must not fill it.
5. Confirm repository visibility and enable branch protection/required PR checks for `main`; all branches are currently unprotected.
6. Keep the model-lab CLI labelled experimental; it is not a Core chat model and has no pretrained weights.
7. Synchronize `docs/PROGRESS_LOG.md` and `docs/ROADMAP.md` after PR #1 is resolved. PR #1 currently changes both files, so QA deliberately avoided racing those edits.

## Non-fatal warnings

- Starlette reports that its current TestClient/httpx integration is deprecated; update the test-client dependency path before a stable release.
- GitHub Actions reports Node 20 deprecation for the current checkout/setup-python action versions; update action versions when compatible replacements are available.
- A Python packaging editable-install build warning and Node `punycode` deprecation appeared in CI; neither failed validation.

## Next QA checkpoint

The current QA code head `87fd2dd8d9cfb245567eb53f520ae8880b103c01` passed the full QA and test workflows. The next integration checkpoint is the fix to PR #1, followed by another full combined run and the owner's local Windows smoke test.
