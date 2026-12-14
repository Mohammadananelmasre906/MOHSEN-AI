# MOHSEN AI — Progress Log

This file is the durable handoff point for development runs.

## Core Runtime Beta 0.3 integration — 2026-12-14

- Integrated PR #1 into `develop` with merge commit `d07bf1001db2dc04295a41ac9e808a0c2eafca11`.
- PR #2 Model Lab remains integrated. PR #5 added held-out validation and reproducible checkpoint resume; merged to `develop` on 2026-12-14 as `923d9d5105ad6d48f22ae2e888ff47b5838745b3`.
- Core now includes task lifecycle, timezone-aware due dates, a background reminder queue, note CRUD/search, audit events, structured JSON logs, resource status, backup creation/listing/integrity verification, and restore.
- Reminder events are queued for authenticated Admin/API polling; native desktop notifications are not included.
- Backup restore was hardened before merge: Core serializes in-process SQLite operations with a re-entrant lock and restores via SQLite's backup API into the existing database file rather than replacing the file underneath live connections.
- Added a regression test that holds the Core database lock and verifies that a restore waits until the active operation releases it; the test then checks database integrity and restored data.
- Updated `docs/GETTING_STARTED.md` with separate Windows PowerShell and Linux/macOS shell instructions.
- The privacy-policy file remains empty and unchanged.
- Model Lab now creates deterministic train/validation splits, groups identical text into the same partition, supports single-file splits, reports separate validation losses across up to 16 evenly spaced windows, and saves format-2 checkpoints with Python/Torch CPU/available CUDA/batch-generator RNG state.
- Legacy format-1 checkpoints remain loadable but cannot claim exact RNG replay; MPS-specific RNG state is not included, so exact MPS replay is not claimed.
- Added a CPU dropout regression test proving that a save/resume run produces identical model weights to uninterrupted training under the same configuration.

### Verification

- PR #1 pull-request workflow run [49385419244](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49385419244): success; pytest reported 34 passed and one non-fatal Starlette/httpx warning. This run tested the PR against the then-current `develop` base.
- PR #1 push workflow run [49385402575](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49385402575): success; its branch-only run reported 18 passed. The PR run above is the relevant combined-base result.
- The last full QA matrix on the earlier QA head [8701710](https://github.com/Mohammadananelmasre906/MOHSEN-AI/commit/8701710bdeb5d0a9bcc0014115b879719f8c2237) passed Ubuntu/Windows × Python 3.11/3.12 and reported 36 passed. It predates the Core Runtime merge and must be rerun against the current baseline.
- PR #5 push workflow [49387852305](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49387852305) and pull-request workflow [49387862401](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49387862401) both passed with **44 tests passed** after PyTorch CPU installation.
- The cross-platform QA matrix run [49386509978](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49386509978) passed all four Windows/Ubuntu × Python 3.11/3.12 jobs with **44 tests per job**, plus dependency audit, Ruff, repository/history audits, Core/Admin smoke, and clean wheel installation. This matrix was run before PR #5 was merged, so it is historical for the pre-Model-Lab-evaluation baseline; the new QA branch must rerun it after the model merge.
- Hosted CI is not a substitute for manual installation/startup/performance verification on the owner's Windows 4 GB RAM device.

## Current gaps

1. Admin browser routes do not yet have a login/session gate. Keep Core and Admin bound to `127.0.0.1`.
2. Backups are not encrypted and no retention policy exists.
3. Model evaluation is a bounded next-byte validation-loss measurement, not a human-rated language benchmark; MPS RNG replay is not included.
4. The model has random initialization; no approved real corpus, trained checkpoint, language-quality benchmark, or useful free-form response exists.
5. No manual owner-device Windows startup/use test or 4 GB memory benchmark has been completed.
6. No desktop/mobile installer or native desktop reminder adapter is included.
7. Main/develop branch protection and required checks still need review; do not assume branches are protected.

## Owner actions

- Perform a manual Core/Admin install, startup, and task/reminder/backup smoke test on the target Windows device.
- Write the contents of `سياسة الخصوصية.txt` personally; development work must leave the file empty.
- Supply and approve the rights/provenance of any dataset before real training.
- Explicit approval is required before any remote GPU, remote dataset transfer, or paid service is added.
