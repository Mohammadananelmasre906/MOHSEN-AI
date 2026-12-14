# MOHSEN AI — Beta Candidate Release Notes

**Status:** UNRELEASED DRAFT — not a published release  
**Development baseline:** `develop` after Admin session hardening merge `9e60b971d70ba222c48bd74fa8accb9bda0c01d4`  
**Stable branch:** `main` at `986736ce4b92f7a050cbcdd6ae84237056eb2e9c` (unchanged)

This document records the current development state only. It is not a release declaration. No tag or GitHub Release has been created.

## Included in the current develop baseline

- Separate MOHSEN Core and local Admin applications; Admin communicates with the original Core through its API.
- Bearer-token protection on Core API routes.
- Owner login for the local Admin dashboard using a separate password and session-signing secret; eight-hour signed HttpOnly/SameSite=Strict sessions, CSRF-checked state changes, cross-origin login rejection, and failed-login rate limiting.
- Local SQLite task and note storage, including create/list/complete/cancel/delete task operations and create/list/search/update/delete note operations.
- Timezone-aware due dates and a background scheduler that queues due reminders once for Admin/API polling.
- Structured JSON logs, persistent audit events, and basic resource status.
- Local SQLite backup creation/listing, integrity verification, and restore.
- Restore serialization inside the Core process and an automated regression test for an active database operation.
- An optional Model Lab containing a byte-level tokenizer, a small randomly initialized Transformer, local data readers, compute capability detection, and a training CLI with deterministic held-out validation splits.
- Format-2 training checkpoints that preserve Python/Torch CPU/available CUDA/batch-generator RNG state; a CPU/dropout test verifies deterministic continuation after resume.
- An opt-in `mohsen-generate` CLI for experimental local checkpoint sampling. It prints a warning and does not enable Core free-form chat.

## Model and assistant boundary

The Model Lab is experimental and not connected to Core free-form chat. It contains no pretrained weights and has not been trained on an approved real Arabic/English corpus. Synthetic overfit tests and held-out next-byte validation are pipeline checks only; they do not demonstrate useful language understanding or generation. MPS-specific RNG replay is not claimed. Free-form chat returns `503 model_not_ready`.

## Verification evidence

- Core Runtime PR pull-request workflow [49385419244](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49385419244): success, 34 passed.
- Previous full QA matrix [46709669827](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46709669827): success across Ubuntu/Windows × Python 3.11/3.12 on an older QA baseline.
- Previous full test run [46709669867](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46709669867): 36 passed on that older QA baseline.

The current Core + Model Lab baseline passed the full cross-platform QA matrix in run [49388952195](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49388952195), with 52 tests per Windows/Ubuntu × Python 3.11/3.12 environment. After Admin session hardening, run [49391182918](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49391182918) passed the same four environments with 58 tests per environment, including authenticated Admin smoke checks, repository/history audits, package build, and clean installation. Hosted CI does not replace a manual acceptance test on the owner's computer.

## Not included or not release-verified

- Native desktop notifications and backup encryption/retention.
- A trained independent conversational model, human-rated language evaluation, and MPS-specific deterministic checkpoint resume.
- Internet research, desktop/mobile installation packages, and remote compute.
- Manual installation/startup/performance verification on the target Windows 4 GB RAM machine.

## Release gates still open

1. Perform manual installation/startup/use and 4 GB RAM performance tests on the target Windows device.
2. Keep both services on `127.0.0.1`; Admin sessions do not authorize LAN/public exposure.
3. Supply an approved real Arabic/English corpus; train and human-evaluate the model before connecting free-form chat.
4. Build a user-facing installer; current CI verifies wheel/source packaging only.
5. Finish backup encryption/retention decisions and the remaining security review.
6. Owner writes the privacy policy. The file `سياسة الخصوصية.txt` remains empty and unchanged.

Until these gates are closed, this beta candidate must not be labelled release-ready.
