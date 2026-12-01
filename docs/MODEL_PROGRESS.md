# MOHSEN Model Lab — implementation log

## 2026-12-01 — first research prototype

- Base branch: develop at 5eb519ffe2d54de6f454905b8d8d9de63cf229c4.
- Dedicated work branch: automation/model-lab.
- Open Core runtime PR #1 was inspected before implementation; model code is isolated from Core runtime files.
- Added a reversible UTF-8 byte tokenizer (256 byte IDs + PAD/BOS/EOS).
- Added a randomly initialized causal decoder-only Transformer with deterministic seed support.
- Added local .jsonl, .txt, and .text dataset import with schema, UTF-8, size, and record validation.
- Added a CPU/RAM capability probe and conservative low-memory configuration.
- Added deterministic next-byte training, fixed-batch loss evaluation, gradient clipping, atomic checkpoints, optimizer-state resume, and a synthetic bilingual smoke test.
- Added architecture and training guides. PyTorch remains an optional training extra; Core/Admin extras remain lightweight.
- No dataset, model weights, checkpoints, credentials, or privacy-policy text were added.

### Local verification

- Environment: Python 3.13 with PyTorch 2.10.0+cpu.
- Model tests: 16 passed.
- Synthetic loss: 21.91 before training, 7.64 after 30 CPU steps on the generated toy string.
- CLI checkpoint test: 3 steps saved; 2-step resumed run reached global step 5 and continued lowering the same toy-corpus loss.
- Editable package installation with the training extra succeeded.
- Lint tool ruff was not installed in the local execution environment; GitHub Actions will validate the pushed branch.

### Limitations / owner actions

- This is a toy research implementation, not a trained or conversationally capable assistant.
- Meaningful training needs an owner-reviewed Arabic/English corpus, a held-out evaluation set, and likely an external GPU with suitable VRAM.
- Owner must decide what dataset can legally and ethically be used and approve any future remote transfer/compute.
- Core chat integration is intentionally not included in this model-only change.
- The main progress log will be synchronized after the currently open Core runtime PR is integrated, to avoid two concurrent PRs replacing the same handoff file.
