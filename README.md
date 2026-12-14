# MOHSEN AI

MOHSEN is an independent Arabic/English personal-assistant and AI research project with a dedicated local administration app.

> **Current development baseline:** Core Runtime Beta 0.3 on `develop` after the Core Runtime and Model Lab evaluation integrations (2026-12-14). This is a local personal-assistant foundation with an experimental model lab, not yet a general conversational AI.

## Repository layout

- `apps/mohsen-core` — the original runtime, authenticated API, and authoritative local SQLite store.
- `apps/mohsen-admin` — a separate local administration app that controls the original Core through its API.
- `apps/mohsen-core/mohsen_core/modeling` and `training` — an experimental, optional model-research and training prototype.
- `docs` — architecture, setup, model notes, QA report, and roadmap.
- `tests` — automated tests.

## Available Core capabilities

- Create, list, complete, cancel, and delete tasks.
- Add timezone-aware due dates; the background scheduler queues each due reminder once.
- Retrieve queued reminders through the authenticated API. These are not native desktop notifications.
- Create, list, search, update, and delete notes.
- Use a small, explicit set of Arabic and English personal-assistant commands.
- Review structured audit events and basic resource status.
- Create, list, integrity-check, and restore local SQLite backups.
- Keep application data on the local machine by default.

The Core runtime is protected by a bearer-token API boundary. The Admin browser interface now requires a separate owner password and a random session-signing secret, uses signed eight-hour HttpOnly/SameSite=Strict sessions, checks CSRF tokens on write requests, and rate-limits failed login attempts. Keep Core and Admin bound to `127.0.0.1`; this interface is a local owner tool, not a LAN/public-facing service.

## Experimental Model Lab

The optional model lab contains a UTF-8 byte tokenizer, a small randomly initialized decoder-only Transformer, local dataset readers, CPU/GPU capability detection, and a training CLI.

The model-research prototype includes an explicit opt-in `mohsen-generate` sampling command for local checkpoints, but it is **not connected to free-form Core chat**. It has no pretrained weights and has not demonstrated useful Arabic/English conversational quality. The CLI now separates held-out validation from training data, and format-2 checkpoints save Python/Torch CPU, available CUDA, and batch-generator RNG state. Exact CPU/CUDA continuation is tested; MPS-specific RNG replay is not claimed. Free-form chat deliberately returns `503 model_not_ready` instead of pretending a trained model exists.

## Installation

Follow [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md) from the repository root. Python 3.11 or newer is required. Hosted QA checks include Python 3.11 and 3.12 on Ubuntu and Windows.

## Current limitations

- Native desktop notifications are not implemented; due reminders are queued for Admin/API polling.
- Backups are local and currently lack encryption and retention controls.
- The Admin browser interface is protected by an owner session, but still must remain loopback-only; no LAN/public exposure is supported.
- No approved real Arabic/English corpus, useful trained checkpoint, or human-rated language-quality evaluation exists.
- The model has not been trained on an approved real Arabic/English corpus or evaluated for language quality.
- No installer or manual Windows/4 GB RAM acceptance test on the owner's HP 250 G6 has been completed.
- Internet research, remote compute, and mobile access are not included.

## Project principles

1. Core and Admin remain separate; Admin manages the single original Core instance.
2. Arabic and English are first-class targets.
3. Retrieval, web research, and model-weight updates remain distinct capabilities.
4. Training data must have provenance and rights review before it can affect model weights.
5. Never commit credentials, real environment files, personal data, private datasets, or model checkpoints.
6. Keep technical safeguards for credentials, private data, input validation, and untrusted input. Do not execute user-supplied code or instructions as application code.

## Privacy policy

The file `سياسة الخصوصية.txt` is intentionally empty for the project owner to write. This repository does not fill or invent that policy.
