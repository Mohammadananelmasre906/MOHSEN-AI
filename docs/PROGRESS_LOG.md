# MOHSEN AI — Progress Log

This file is the durable handoff point for development runs.

## Core Runtime Beta 0.3 integration — 2026-12-14

- Integrated PR #1 into `develop` with merge commit `d07bf1001db2dc04295a41ac9e808a0c2eafca11`.
- PR #2 Model Lab remains integrated in `develop` at ancestor commit `190109c9aae94df33283abd769dd1aef07b26c66`.
- Core now includes task lifecycle, timezone-aware due dates, a background reminder queue, note CRUD/search, audit events, structured JSON logs, resource status, backup creation/listing/integrity verification, and restore.
- Reminder events are queued for authenticated Admin/API polling; native desktop notifications are not included.
- Backup restore was hardened before merge: Core serializes in-process SQLite operations with a re-entrant lock and restores via SQLite's backup API into the existing database file rather than replacing the file underneath live connections.
- Added a regression test that holds the Core database lock and verifies that a restore waits until the active operation releases it; the test then checks database integrity and restored data.
- Updated `docs/GETTING_STARTED.md` with separate Windows PowerShell and Linux/macOS shell instructions.
- The privacy-policy file remains empty and unchanged.

### Verification

- PR #1 pull-request workflow run [49385419244](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49385419244): success; pytest reported 34 passed and one non-fatal Starlette/httpx warning. This run tested the PR against the then-current `develop` base.
- PR #1 push workflow run [49385402575](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49385402575): success; its branch-only run reported 18 passed. The PR run above is the relevant combined-base result.
- The last full QA matrix on the earlier QA head [8701710](https://github.com/Mohammadananelmasre906/MOHSEN-AI/commit/8701710bdeb5d0a9bcc0014115b879719f8c2237) passed Ubuntu/Windows × Python 3.11/3.12 and reported 36 passed. It predates the Core Runtime merge and must be rerun against the current baseline.
- Hosted CI is not a substitute for manual installation/startup/performance verification on the owner's Windows 4 GB RAM device.

## Current gaps

1. Admin browser routes do not yet have a login/session gate. Keep Core and Admin bound to `127.0.0.1`.
2. Backups are not encrypted and no retention policy exists.
3. The current model trainer does not yet use a held-out validation set, and checkpoints do not restore every RNG state for exact continuation.
4. The model has random initialization; no approved real corpus, trained checkpoint, language-quality benchmark, or useful free-form response exists.
5. No manual owner-device Windows startup/use test or 4 GB memory benchmark has been completed.
6. No desktop/mobile installer or native desktop reminder adapter is included.
7. Main/develop branch protection and required checks still need review; do not assume branches are protected.

## Owner actions

- Perform a manual Core/Admin install, startup, and task/reminder/backup smoke test on the target Windows device.
- Write the contents of `سياسة الخصوصية.txt` personally; development work must leave the file empty.
- Supply and approve the rights/provenance of any dataset before real training.
- Explicit approval is required before any remote GPU, remote dataset transfer, or paid service is added.
