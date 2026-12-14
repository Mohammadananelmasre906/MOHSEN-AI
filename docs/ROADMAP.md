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
- [x] Structured JSON application logs
- [x] Audit events for task, note, reminder, backup, and restore operations
- [x] Resource status endpoint (CPU count, disk space, database size, scheduler state)
- [x] Local SQLite backup, integrity check, listing, and restore API
- [x] Cancellable scheduler lifecycle and graceful application shutdown
- [x] Tests for migration, reminders, cancellation, audit, resources, backup/restore, and bilingual commands
- [ ] Owner-machine installation and smoke test on Windows
- [ ] Desktop notification adapter (the current scheduler queues reminder events for Admin/API polling)

## Milestone 1 — Runtime and Admin hardening
- [ ] Admin owner authentication/session protection before any non-loopback use
- [ ] Token provisioning and rotation workflow
- [ ] Resource monitor history and visible activity indicator in Admin
- [ ] Backup retention policy and restore confirmation in Admin
- [ ] Windows packaging and startup/shutdown verification

## Milestone 2 — Model research prototype
- [ ] Tokenizer/data format decisions
- [ ] Small randomly initialized decoder-only Transformer
- [ ] CPU/GPU capability detection
- [ ] Reproducible tiny-corpus overfit test
- [ ] Checkpoint save/resume and evaluation

## Milestone 3 — Data and learning pipeline
- [ ] User-provided dataset import
- [ ] Source provenance, licensing, quality, and deduplication checks
- [ ] Human approval queue
- [ ] Arabic/English balanced data evaluation
- [ ] Training job orchestration and rollback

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
- [ ] Backup/restore tests on supported Windows and Linux versions
- [ ] Reproducible release packaging
