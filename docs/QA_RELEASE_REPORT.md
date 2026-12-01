# MOHSEN AI — QA & Release Report

**Report date:** 2026-12-01  
**Release target:** 2026-12-04 (target only; no release declaration)  
**Validated QA branch head:** cc57637cccd1f0c24af0813f07a7bb765eed53a6  
**Application/test code commit:** 87fd2dd8d9cfb245567eb53f520ae8880b103c01 (no application-code changes after this commit in the current QA PR)  
**QA branch:** automation/qa-release  
**Develop base:** 190109c9aae94df33283abd769dd1aef07b26c66  
**Stable main:** 986736ce4b92f7a050cbcdd6ae84237056eb2e9c (unchanged)

## Repository and branch inspection

The repository is public. Earlier project setup specified private visibility; this mismatch remains an owner-level security/account action. No visibility or account setting was changed in this run.

Inspected branch heads:

- main: 986736ce4b92f7a050cbcdd6ae84237056eb2e9c
- develop: 190109c9aae94df33283abd769dd1aef07b26c66
- automation/core-runtime: 2502aca010bb4e8b3381b574c0dac0dd29f05a90
- automation/model-lab: 1ab5bf657ad2907a0f0fb862eddfd8240d6955d1 (merged PR branch)
- automation/qa-release: cc57637cccd1f0c24af0813f07a7bb765eed53a6

All five branches report unprotected. main and develop are diverged: develop is 23 commits ahead of main and main has 2 commits not in develop. Those two main-only commits are setup/documentation changes. No blind merge or main modification was made.

### Pull requests

| PR | Head / merge SHA | Result |
|---|---|---|
| [#1 Core runtime](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/1) | 2502aca010bb4e8b3381b574c0dac0dd29f05a90 | Open and not integrated. CI passed previously (17 tests, 1 warning). QA identified a live SQLite restore race and a PowerShell-only setup block despite listing Linux/macOS; both findings are commented on the PR. Restore concurrency is a release blocker. The current restore test is only a single-threaded round trip; no concurrent scheduler/request test exists. |
| [#2 Model lab](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/2) | Merge commit 190109c9aae94df33283abd769dd1aef07b26c66 | Reviewed and merged into develop. Adds an optional local tokenizer/Transformer/training prototype; it is not connected to Core free-form chat and starts from random weights. |
| [#3 QA gates](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/3) | Validated head cc57637cccd1f0c24af0813f07a7bb765eed53a6 | Open, unmerged, based on develop. Adds QA gates, regression tests, an updated README, and unreleased candidate notes. Ready for review, not a release. |

PR #1 is still actively editing docs/PROGRESS_LOG.md and docs/ROADMAP.md. QA has deliberately not edited those same files while that branch remains open, to avoid racing or overwriting the worker's changes. Synchronize both documents after PR #1 is resolved.

## Latest QA validation

All current checks completed successfully on QA branch head cc57637cccd1f0c24af0813f07a7bb765eed53a6:

- [QA matrix push run 46707699549](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46707699549): success.
- [QA matrix pull-request run 46707706587](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46707706587): success.
- [Full test push run 46707699373](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46707699373): success, 31 passed.
- [Full test pull-request run 46707706658](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46707706658): success, 31 passed.

The QA matrix passed on Ubuntu and Windows with Python 3.11 and 3.12. Every matrix job completed dependency installation, pip check, Ruff, the 31-test suite with coverage, repository audit, real-process Core/Admin smoke, and source-distribution/wheel build plus clean-venv installation/import checks.

| Check | Result |
|---|---|
| Ruff static correctness checks | Passed on all four matrix combinations |
| pytest | 31 passed on each combination; one non-fatal Starlette/httpx deprecation warning |
| pip check | Passed |
| pip-audit | No known vulnerabilities found in declared Core/Admin runtime dependencies |
| CPU-only PyTorch | Installed and exercised by model tests on Ubuntu and Windows |
| Repository privacy/artifact audit | Passed: 49 tracked files inspected |
| Real Uvicorn startup | Core and Admin started on loopback in real subprocesses |
| API integration | Core auth rejection, Admin proxy, task/note create/list/search, supported command proxy, and honest 503 model_not_ready response passed |
| Packaging | sdist and wheel built; wheel installed in clean virtual environments; Core/Admin and optional model imports passed |

The QA smoke test validates the current develop baseline. It does not validate PR #1's scheduler or backup/restore endpoints because PR #1 is not merged into develop. It also does not provide a security review of the unauthenticated Admin browser routes.

The CPU-only PyTorch wheel has a local version suffix that the PyPI-based pip-audit service cannot resolve. It was excluded from the advisory scan but was installed and exercised by CI. Do not interpret the audit as a vulnerability assessment of that custom build.

### Coverage and test gaps

Coverage is informational; no minimum threshold is enforced. The current Linux runs measured 619 statements, 89 missed (86%). Windows runs measured 619 statements, 94 missed (85%).

- Admin entrypoint: 75%; upstream request/error paths remain partly uncovered.
- Core API entrypoint: 74%; assistant/API error and edge paths remain partly uncovered.
- SQLite store: 88%; database error/edge paths remain uncovered.
- Model transformer: 86%; validation/error branches remain partly uncovered.
- Training data loader: 82%; malformed/limit/error paths remain partly uncovered.
- Training engine: 88%.
- Training CLI: 97%.
- Windows hardware capability detection needs deeper mocked tests.
- No load/stress test, language-quality benchmark, held-out model evaluation, real training-convergence result, or 4 GB owner-device performance result exists.
- No concurrent backup-restore test exists for PR #1.

## Documentation changes in this QA PR

- README update commit: 9d42eeb206c5d63af296bbb3d2f161df72ef0c21. It now states the actual develop feature boundary, experimental model status, local-only Admin restriction, and pending PR #1 integration.
- Unreleased release-notes draft commit: cc57637cccd1f0c24af0813f07a7bb765eed53a6. It does not declare a release and lists included capabilities, limitations, validation evidence, and open gates.
- docs/PROGRESS_LOG.md and docs/ROADMAP.md remain untouched pending resolution of PR #1, which is actively editing both.
- The setup guide on develop remains PowerShell-oriented while listing multiple operating systems. QA has asked PR #1 to add equivalent POSIX instructions or narrow the support claim.

## Security, privacy, and Windows boundaries

- سياسة الخصوصية.txt remains empty and unchanged for the owner to write.
- .env.example contains placeholders only. The 49-file tracked-content audit found no known secret patterns, personal contact details, real .env files, private datasets, model checkpoints, pretrained weights, or non-empty privacy-policy content.
- The repository audit is heuristic and examines tracked working-tree files. It cannot prove that all historical commits, GitHub metadata, external copies, or unknown secret formats are clean.
- .gitignore excludes real environment files, database files, datasets, checkpoints, and weights.
- Admin browser routes have no login/session gate. Keep Core and Admin bound to 127.0.0.1; do not expose them to a LAN or public network.
- PR #1 proposes local unencrypted backups with no retention controls. Restore concurrency is not validated and blocks merging that PR.
- Hosted Windows CI passed, but it does not replace a manual install/start/use check on the owner's HP 250 G6 with 4 GB RAM.
- No credentials were invented, no paid services were purchased, and no account visibility, repository, or branch-protection settings were changed.

## Release gate and owner actions

No release or tag was created. main remains unchanged. The beta is not declared release-ready.

1. Owner: resolve the public/private visibility mismatch. The repository is currently public although earlier project setup specified private.
2. Owner: enable branch protection and required checks for main (and review protection for develop); all inspected branches are currently unprotected.
3. PR #1 owner: coordinate restore with live SQLite connections and the reminder scheduler; add concurrent request/scheduler restore tests and Windows regression coverage before merging.
4. PR #1 owner: fix the platform mismatch in setup instructions.
5. Owner: perform a manual Windows installation/start/use check and monitor memory on the target 4 GB device.
6. Keep Admin local-only until an authentication/session boundary is implemented and tested.
7. Owner writes the detailed privacy policy; this work must not fill it.
8. Keep the model-lab CLI labelled experimental; it is not a Core chat model and contains no pretrained weights.
9. After PR #1 is resolved, synchronize docs/PROGRESS_LOG.md and docs/ROADMAP.md with exact commits, checks, gaps, limitations, and owner actions.

## Non-fatal warnings

- Starlette warns that the current TestClient/httpx integration is deprecated.
- GitHub Actions reports Node 20 deprecation for actions/checkout@v4 and actions/setup-python@v5; update action versions after confirming compatible replacements.
- Node punycode deprecation and a packaging editable-install warning appeared in CI; neither failed validation.

## Next checkpoint

Recheck PR #1 for a safe restore fix, then integrate it only through review and rerun the combined QA matrix. After that, perform the owner's local Windows smoke/performance check and synchronize the two handoff documents. Do not merge a release or tag until all required gates are satisfied.
