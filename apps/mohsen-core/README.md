# MOHSEN CORE

The original MOHSEN runtime and authoritative local data store.

Current beta capabilities:
- Authenticated versioned API.
- Local SQLite task and note storage with additive schema migration.
- Task create/list/complete/cancel/delete lifecycle.
- Timezone-aware due dates and a cancellable background scheduler that queues each due reminder once.
- Note create/list/search/update/delete.
- Explicit Arabic/English personal-assistant command handling.
- Structured JSON application logs and persistent audit events.
- Local database backup, integrity verification, listing, and restore.
- Resource status reporting and graceful scheduler shutdown.

Reminder events are available through the authenticated reminders API for Admin polling. Native desktop notifications are not implemented yet.

No pretrained model weights are bundled. Free-form language generation remains unavailable until the independent model is implemented, trained, and evaluated. Keep Core bound to localhost in this beta.
