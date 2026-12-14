# MOHSEN AI — Beta Candidate Release Notes

**Status:** UNRELEASED DRAFT — not a published release  
**Development baseline:** `develop` at `d07bf1001db2dc04295a41ac9e808a0c2eafca11`  
**Stable branch:** `main` at `986736ce4b92f7a050cbcdd6ae84237056eb2e9c` (unchanged)

This document records the current development state only. It is not a release declaration. No tag or GitHub Release has been created.

## Included in the current develop baseline

- Separate MOHSEN Core and local Admin applications; Admin communicates with the original Core through its API.
- Bearer-token protection on Core API routes.
- Local SQLite task and note storage, including create/list/complete/cancel/delete task operations and create/list/search/update/delete note operations.
- Timezone-aware due dates and a background scheduler that queues due reminders once for Admin/API polling.
- Structured JSON logs, persistent audit events, and basic resource status.
- Local SQLite backup creation/listing, integrity verification, and restore.
- Restore serialization inside the Core process and an automated regression test for an active database operation.
- An optional Model Lab containing a byte-level tokenizer, a small randomly initialized Transformer, local data readers, compute capability detection, and a training CLI.

## Model and assistant boundary

The Model Lab is experimental and not connected to Core free-form chat. It contains no pretrained weights and has not been trained on an approved real Arabic/English corpus. Synthetic overfit tests only prove that the tiny training path executes; they do not demonstrate useful language understanding or generation. Free-form chat returns `503 model_not_ready`.

## Verification evidence

- Core Runtime PR pull-request workflow [49385419244](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/49385419244): success, 34 passed.
- Previous full QA matrix [46709669827](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46709669827): success across Ubuntu/Windows × Python 3.11/3.12 on an older QA baseline.
- Previous full test run [46709669867](https://github.com/Mohammadananelmasre906/MOHSEN-AI/actions/runs/46709669867): 36 passed on that older QA baseline.

The full QA matrix must be rerun on the current synced QA branch. Hosted CI does not replace a manual acceptance test on the owner's computer.

## Not included or not release-verified

- Admin browser login/session protection.
- Native desktop notifications and backup encryption/retention.
- A trained independent conversational model, held-out evaluation, and complete deterministic checkpoint resume.
- Internet research, desktop/mobile installation packages, and remote compute.
- Manual installation/startup/performance verification on the target Windows 4 GB RAM machine.

## Release gates still open

1. Pass the fresh QA matrix on the current develop baseline.
2. Implement and verify Admin login/session protection; keep both services on `127.0.0.1` until then.
3. Add held-out evaluation and deterministic checkpoint RNG-state restoration.
4. Test installation, startup, tasks, reminders, backup/restore, and memory use on the target Windows device.
5. Finish security review and reproducible packaging.
6. Owner writes the privacy policy. The file `سياسة الخصوصية.txt` remains empty and unchanged.

Until these gates are closed, this beta candidate must not be labelled release-ready.
