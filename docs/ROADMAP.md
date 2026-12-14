# Roadmap

## Beta 0.3 — Personal assistant runtime

- [x] Separate Core and Admin applications
- [x] Authenticated Core API boundary
- [x] Local SQLite persistence for tasks and notes
- [x] Task create/list/complete/cancel/delete API
- [x] Note create/list/search/update/delete API
- [x] Explicit Arabic/English command handling
- [x] Additive SQLite schema migration for reminder and audit fields
- [x] Background due-task scheduler with one-time reminder queue events
- [x] Structured JSON application logs and persistent audit events
- [x] Basic resource status endpoint
- [x] Local SQLite backup, integrity check, listing, and restore API
- [x] SQLite restore serialization and concurrency regression test
- [x] Separate Windows and Linux/macOS setup instructions
- [ ] Owner-machine installation and smoke test on Windows
- [ ] Native desktop notification adapter
- [ ] Backup encryption and retention controls

## Milestone 1 — Runtime and Admin hardening

- [x] Admin owner login/session protection for local use; loopback-only boundary retained
- [ ] Token provisioning and rotation workflow
- [ ] Resource monitor history and visible activity indicator in Admin
- [ ] Backup retention policy and restore confirmation in Admin
- [ ] Windows installer and startup/shutdown verification

## Milestone 2 — Model research prototype

- [x] UTF-8 byte tokenizer
- [x] Small randomly initialized decoder-only Transformer
- [x] CPU/GPU capability detection
- [x] Reproducible synthetic-corpus overfit smoke test
- [x] Checkpoint save/load with optimizer state
- [x] Bounded held-out validation loss sampled across the validation partition
- [x] CPU save/resume determinism regression test with dropout enabled
- [x] Restore Python, Torch CPU, available CUDA, and batch-generator RNG states for reproducible CPU/CUDA resume
- [x] Held-out validation split separate from training records, including duplicate-text grouping and single-file partitioning
- [x] Local experimental generation/sampling CLI with explicit warning and opt-in acknowledgement
- [ ] Evaluate memory, speed, and batch limits on the owner's 4 GB device
- [ ] Add MPS-specific RNG-state checkpoint support before claiming exact MPS resume

## Milestone 3 — Data and learning pipeline

- [x] Local owner-supplied .txt/.text/.jsonl dataset reader
- [x] Record source/license metadata fields
- [ ] Record-level deduplication and quality checks
- [ ] Human review/approval queue
- [ ] Balanced Arabic/English evaluation set
- [ ] Training job orchestration, checkpoint rollback, and reproducibility report
- [ ] Real training on an approved owner-provided dataset

## Milestone 4 — Memory and web research

- [ ] Local knowledge retrieval
- [ ] Source citations and freshness
- [ ] Sandboxed fetcher with SSRF protections
- [ ] Clear separation of retrieval and weight updates

## Milestone 5 — Admin applications

- [ ] Desktop shell
- [ ] Responsive web interface
- [ ] Model/training/memory/system dashboards
- [ ] Authenticated control of the original Core

## Milestone 6 — Hybrid compute

- [ ] Remote worker protocol
- [ ] Explicit job and dataset transfer approval
- [ ] Encrypted transport and signed artifacts
- [ ] Checkpoint synchronization

## Milestone 7 — Release hardening

- [ ] Security review
- [ ] Performance benchmarks
- [ ] Windows and Linux install/use verification
- [ ] Reproducible release packaging
- [ ] Required CI checks and branch protection
