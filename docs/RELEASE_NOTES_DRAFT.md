# MOHSEN AI — Beta Candidate Release Notes

**Status:** UNRELEASED DRAFT — not a published release  
**Target date:** 2026-12-04 (planning target only)  
**Candidate baseline:** develop at 190109c9aae94df33283abd769dd1aef07b26c66  
**QA branch under review:** automation/qa-release  
**Stable branch:** main at 986736ce4b92f7a050cbcdd6ae84237056eb2e9c (unchanged)

This document describes the currently integrated beta baseline. It is not a release declaration. No tag or release has been created.

## Included in the current develop baseline

- Separate MOHSEN Core and local Admin applications; Admin communicates with the original Core through its API.
- Bearer-token protection on Core API routes.
- Local SQLite persistence for tasks and notes.
- Task creation, listing, completion, and deletion.
- Note creation, listing, and search.
- Explicit Arabic/English command handling for supported personal-assistant operations.
- An optional model-research prototype containing a byte-level tokenizer, a small randomly initialized Transformer, data utilities, and a local training CLI.

## Experimental model boundary

The model prototype is not connected to Core free-form chat. It has no pretrained weights and has not been validated for useful Arabic/English conversational quality, stable training convergence, or performance on the owner's 4 GB RAM device. Free-form chat honestly returns 503 model_not_ready.

## Not included or not yet release-verified

- The reminder scheduler, backup/restore endpoints, audit runtime, and related lifecycle work are proposed in PR #1 but are **not integrated into develop**. PR #1 remains open because its restore path can race active SQLite connections and the reminder scheduler.
- Native desktop notifications.
- Admin browser login/session protection. Until this is implemented and tested, bind both services to 127.0.0.1 only.
- Internet research, desktop/mobile packaging, remote compute, or a trained independent conversational model.
- Owner-machine installation, startup, and low-memory performance verification on the target Windows laptop.

## Verification evidence for the QA branch

The QA branch head 5ab898e12bb998ffdb0ee5a86cd2926fc717ec39 passed the following GitHub Actions runs:

- QA matrix push: [46706701741](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46706701741) — success.
- QA matrix pull request: [46706714176](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46706714176) — success.
- Full test push: [46706701880](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46706701880) — 31 passed.
- Full test pull request: [46706714258](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46706714258) — success.

The matrix covers Ubuntu and Windows with Python 3.11 and 3.12. It includes Ruff, pytest with coverage, dependency consistency, a heuristic repository privacy/artifact audit, real-process Core/Admin smoke tests, dependency advisory scanning for declared Core/Admin runtime packages, and sdist/wheel installation in a clean virtual environment. See [QA & Release Report](QA_RELEASE_REPORT.md) for coverage gaps and audit limitations.

These hosted checks do not substitute for an owner-machine test. The custom CPU-only PyTorch build uses a local version suffix that the PyPI advisory service cannot resolve and was excluded from pip-audit; it was installed and exercised by CI.

## Release gates still open

1. Fix and independently validate PR #1's live SQLite restore coordination and Windows concurrency behavior before merging it.
2. Complete a manual install/start/use check on the owner's Windows device and monitor memory use.
3. Keep Admin local-only until an authentication/session boundary is implemented and tested.
4. Owner to confirm repository visibility; the repository is currently public although the earlier project setup specified private visibility.
5. Enable branch protection and required checks for main; current branches are unprotected.
6. Owner writes the detailed privacy policy. The repository policy file remains empty and unchanged.

Until these gates are closed, this beta candidate must not be labelled release-ready.
