# MOHSEN AI — Progress Log

This file is the durable handoff point for development runs.

## Admin session hardening — 2026-12-14

- Merged PR #7 as `9e60b971d70ba222c48bd74fa8accb9bda0c01d4`.
- Added a required owner password and independent signing secret. Both `.env.example` values are intentionally blank; the Admin fails closed until the owner configures them. No default credentials are shipped.
- Added signed eight-hour HttpOnly/SameSite=Strict cookies, CSRF enforcement for all state-changing routes, same-origin login checks when an Origin header is present, failed-login rate limiting, logout cookie deletion, and no-store/security response headers.
- Added six tests covering missing secrets, login/API gate, wrong and cross-origin login, CSRF, session tampering/expiry, and rate limiting. Updated the existing proxy tests to log in before testing protected endpoints.
- Updated the real-process QA smoke test to create temporary credentials, log in, verify the unauthenticated redirect/API denial and CSRF rejection, then exercise task/note/command proxy operations. No secrets are committed.
- PR #7 QA matrix [49391182918](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49391182918) passed all four Windows/Ubuntu × Python 3.11/3.12 jobs with **58 tests per environment**, plus dependency audit, repository/history audit, real-process smoke, and clean package installation.
- The Admin remains a single-owner loopback service. It is not approved for LAN/public access or multi-user use. The owner must configure `MOHSEN_ADMIN_PASSWORD` and `MOHSEN_ADMIN_SESSION_SECRET` in their private `.env` before starting Admin.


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
- The current QA integration PR #6 matrix [49388952195](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49388952195) passed 52 tests in each Windows/Ubuntu × Python 3.11/3.12 environment on the Core + Model Lab baseline.
- PR #5 push workflow [49387852305](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49387852305) and pull-request workflow [49387862401](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49387862401) both passed with **44 tests passed** after PyTorch CPU installation.
- The post-Admin-hardening QA matrix run [49391182918](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49391182918) passed all four Windows/Ubuntu × Python 3.11/3.12 jobs with **58 tests per job**; the real-process smoke test covered login/session and CSRF.
- Hosted CI is not a substitute for manual installation/startup/performance verification on the owner's Windows 4 GB RAM device.

## Experimental generation path — 2026-12-14

- Added `mohsen_core.modeling.generation` with UTF-8 byte sampling, temperature/top-k controls, PAD/BOS filtering, EOS stopping, context-window truncation, and checkpoint loading without restoring training RNG state.
- Added `mohsen-generate` and `python -m mohsen_core.training.generate_cli`. The CLI refuses to run unless the operator passes `--allow-experimental-output`, and its JSON output carries a clear warning that the model is not a verified general-purpose assistant.
- Added `mohsen-train` as an installed console command alongside the training module.
- Added tests for sampling validity/reproducibility, EOS, prompt handling, parameter validation, checkpoint loading/RNG preservation, and mandatory explicit acknowledgement.
- The latest branch test run [49392910250](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49392910250) passed **72 tests**. This is the unit-test workflow only; the cross-platform QA matrix must still run against the PR before merge.
- This sampler does not connect to Core chat. No approved real corpus, useful trained checkpoint, human language-quality benchmark, or trustworthy assistant response is established.

## Current gaps

1. Admin login/session protection is implemented for local owner use. Keep Core and Admin bound to `127.0.0.1`; LAN/public and multi-user access are not supported.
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
