# MOHSEN AI — QA & Release Report

**Report date:** 2026-12-01  
**Release target:** 2026-12-04  
**QA branch:** `automation/qa-release`  
**Base:** `develop` at `5eb519ffe2d54de6f454905b8d8d9de63cf229c4`  
**Stable branch:** `main` at `986736ce4b92f7a050cbcdd6ae84237056eb2e9c` (not modified)

## Repository and branch inspection

The repository currently contains these branches:

- `main`: `986736ce4b92f7a050cbcdd6ae84237056eb2e9c`
- `develop`: `5eb519ffe2d54de6f454905b8d8d9de63cf229c4`
- `automation/core-runtime`: `2502aca010bb4e8b3381b574c0dac0dd29f05a90`
- `automation/model-lab`: `1ab5bf657ad2907a0f0fb862eddfd8240d6955d1`

Open pull requests were inspected before QA work:

| PR | Head SHA | Existing CI | QA status |
|---|---|---|---|
| [#1 Core runtime](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/1) | `2502aca010bb4e8b3381b574c0dac0dd29f05a90` | Run `46591535392`: 17 passed, 1 warning | Restore/database concurrency finding posted in PR conversation; do not merge until addressed and retested |
| [#2 Model lab](https://github.com/Mohammadananelmasre906/MOHSEN-AI/pull/2) | `1ab5bf657ad2907a0f0fb862eddfd8240d6955d1` | Run `46663357099`: 26 passed, 1 warning | CI passed; prototype remains experimental and is not connected to Core chat |

Both PRs target the same `develop` base SHA above. Their branches were not modified or merged. The combined status endpoint returned no status entries for the `develop` head itself, and no workflow run was associated with that exact commit.

## Checks already verified

- PR #1: dependency installation and the existing pytest workflow passed on Python 3.12; 17 tests passed.
- PR #2: dependency installation, CPU-only PyTorch installation, and the existing pytest workflow passed on Python 3.12; 26 tests passed, including model/tokenizer/training tests.
- Both existing test runs emitted a Starlette/httpx TestClient deprecation warning. This is non-fatal but should be resolved before a stable release.
- The existing workflow runs pytest only. It does not run Ruff, measure coverage, build/install a wheel or sdist, audit dependency vulnerabilities, or launch both services as real processes.
- The existing setup guide uses PowerShell commands and requires the owner to create a real `.env`; it correctly instructs users to keep that file private and bind both services to `127.0.0.1`.

## New QA gates on this branch

The dedicated QA workflow adds:

1. Python 3.11 and 3.12 on Ubuntu and Windows CI.
2. Ruff static analysis.
3. Full pytest with a coverage report (informational; no threshold is claimed yet).
4. Tracked-file audit for real `.env` files, common credential patterns, personal contact details, datasets, model checkpoints, and the owner-managed privacy file.
5. Real Uvicorn process startup and Core/Admin HTTP integration smoke checks.
6. Source distribution and wheel build, clean virtual-environment installation, import checks, and `pip check`.
7. A `pip-audit` dependency vulnerability scan.

The first QA workflow run is pending. No result is claimed here until GitHub Actions completes.

## Security and privacy boundaries

- `سياسة الخصوصية.txt` is empty at the inspected `develop` baseline (zero bytes) and remains owner-managed. This work does not populate it.
- `.env.example` contains a placeholder, not a real credential. `.gitignore` excludes `.env`, other `.env.*` files except `.env.example`, database files, datasets, checkpoints, and weights.
- The repository-content audit is heuristic. It cannot prove that Git history, commit metadata, GitHub settings, or every possible secret format is clean.
- Admin browser routes currently have no login/session gate. Keep Admin and Core bound to loopback only; do not expose them to a LAN or public network.
- Backups in PR #1 are documented as local and unencrypted, with no retention control. Restore concurrency is a release blocker until safely coordinated with the live scheduler/database.
- No pretrained weights or owner dataset are required for this beta. The model-lab code is randomly initialized research code, not a trained conversational assistant.

## Release gate and remaining work

No release/tag was created. `main` was not changed. The beta is not declared release-ready.

Before a release candidate can be considered:

- Resolve and test the PR #1 restore concurrency issue.
- Review and integrate PR #1 and PR #2 only through their PRs, after compatibility and CI checks pass.
- Wait for this branch's new QA workflow and record exact run IDs, commit SHA, coverage results, and any failures below.
- Perform a final combined-branch regression run after both PRs are integrated.
- Complete a manual startup/use test on the owner's Windows PC; hosted Windows CI is not a substitute for the actual low-memory device.
- Keep both services on `127.0.0.1`; Admin authentication remains unfinished.
- Owner to write the detailed privacy policy separately; this report does not invent policy language.
- Review whether the repository's current public visibility is still intended. Earlier project setup specified a private repository; visibility has not been changed in this QA run.

## QA run record

Pending first execution of `qa-release` on `automation/qa-release`. Append the final QA commit SHA, workflow run IDs, passed/failed checks, measured coverage, and remaining gaps here after the workflow completes.

## Deferred shared-document synchronization

PR #1 currently changes both `docs/PROGRESS_LOG.md` and `docs/ROADMAP.md`. To avoid racing or creating a predictable merge conflict with that in-flight work, this report is kept as a separate QA artifact. Synchronize the canonical progress log and roadmap after PR #1 is resolved and its final commit is known.
