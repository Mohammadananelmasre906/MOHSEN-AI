# MOHSEN AI

MOHSEN is an independent Arabic/English personal-assistant and AI research project with a dedicated local administration app.

> **Current repository baseline:** Personal Assistant Beta 0.2 (develop at 190109c9aae94df33283abd769dd1aef07b26c66). This is a beta foundation, not yet a general conversational AI.

## Repository layout

- apps/mohsen-core — the original runtime, authenticated API, and authoritative local SQLite store.
- apps/mohsen-admin — a separate local administration app that controls the original Core through its API.
- apps/mohsen-core/mohsen_core/modeling and training — an experimental, optional model-research and training prototype.
- docs — architecture, setup, model notes, QA report, and roadmap.
- tests — automated tests.

## Available beta capabilities

- Create, list, complete, and delete tasks.
- Save, list, and search notes in local SQLite.
- Submit a small, explicit set of Arabic and English personal-assistant commands.
- Use the local Arabic Admin dashboard to manage tasks and notes through the Core API.
- Keep application data on the local machine by default.
- Experiment separately with a byte-level tokenizer, a small randomly initialized Transformer, and a local training CLI.

The model-research prototype is **not connected to free-form Core chat**. It starts from random weights and is not a trained conversational assistant.

## Installation

Follow [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md) from the repository root. Python 3.11 or newer is required. The QA workflow additionally validates Python 3.11 and 3.12 on hosted Ubuntu and Windows runners.

## Important limitations and safety boundaries

- Free-form chat is deliberately unavailable and returns 503 model_not_ready; supported commands use explicit application logic.
- The model prototype has no pretrained weights and has not demonstrated useful language quality or convergence on the owner's hardware.
- The current develop baseline does not include the proposed background reminder scheduler or backup/restore work; PR #1 remains open pending a SQLite restore-concurrency fix.
- Internet research, desktop/mobile packaging, remote compute, and a trained independent language model are not available.
- Admin browser routes do not yet have a login/session gate. Run both Core and Admin on 127.0.0.1 only; do not expose them to a LAN or public network.
- The owner's device-specific Windows installation and low-memory performance check remain outstanding.

## Project principles

1. Core and Admin remain separate; Admin manages the single original Core instance.
2. Arabic and English are first-class targets.
3. Retrieval, web research, and model-weight updates remain distinct capabilities.
4. New training data must have provenance and review before it can affect model weights.
5. Never commit credentials, real environment files, personal data, private datasets, or model checkpoints.
6. Keep essential technical safeguards for credentials, private data, input validation, and untrusted input. Do not execute user-supplied code or instructions as application code.

## Privacy policy

The file سياسة الخصوصية.txt is intentionally empty for the project owner to write. This repository does not fill or invent that policy.
