# Getting started

## Requirements
- Python 3.11 or newer.
- Git.
- Windows, Linux, or macOS.

## Install

From the repository root, create the virtual environment:

    python -m venv .venv

### Windows (PowerShell)

    .\.venv\Scripts\Activate.ps1
    python -m pip install -e ".[core,admin,dev]"
    Copy-Item .env.example .env

### Linux / macOS (Bash or Zsh)

    source .venv/bin/activate
    python -m pip install -e ".[core,admin,dev]"
    cp .env.example .env

Generate a strong random value for MOHSEN_API_TOKEN in .env. Set MOHSEN_ADMIN_PASSWORD to a unique owner password of at least 16 characters; do not reuse the Core API token. Generate MOHSEN_ADMIN_SESSION_SECRET with:

    python -c "import secrets; print(secrets.token_urlsafe(48))"

Copy the generated value into .env. Both Admin secrets are required; without them the dashboard fails closed and will not serve its protected routes. Keep .env private and never commit it. The Core stores personal data in the local SQLite file configured by MOHSEN_DATABASE_PATH; by default it uses the current user's home directory under .mohsen/data.

## Run Core

    uvicorn mohsen_core.main:app --app-dir apps/mohsen-core --host 127.0.0.1 --port 8765

## Run Admin

    uvicorn mohsen_admin.main:app --app-dir apps/mohsen-admin --host 127.0.0.1 --port 8766

Open http://127.0.0.1:8766 and sign in with MOHSEN_ADMIN_PASSWORD. Admin sessions expire after eight hours, use HttpOnly/SameSite=Strict cookies, and require a CSRF token for data-changing requests. The service also limits repeated failed logins. Keep both services bound to 127.0.0.1; this beta is a local owner tool, not a LAN or public-facing service.

## Available beta features
- Create, list, complete, cancel, and delete tasks through the Core API.
- Set an optional due_at value using ISO-8601 with an explicit timezone offset, for example 2026-12-04T08:00:00+02:00.
- The background scheduler marks due tasks once and records a task.reminder_due audit event.
- Retrieve queued reminders from the authenticated GET /api/v1/reminders endpoint. This is an API queue for Admin polling, not an operating-system notification.
- Save, search, update, and delete notes.
- Inspect runtime/resource state at GET /api/v1/system/resources.
- Create, list, and restore local SQLite backups through the authenticated /api/v1/system/backups endpoints.
- Inspect recent audit events at GET /api/v1/audit.
- Send supported Arabic/English commands to /api/v1/assistant/message.

Examples:
- أضف مهمة: مراجعة المحاضرة
- أضف مهمة: مراجعة المحاضرة | 2026-12-04T08:00:00+02:00
- اعرض مهامي
- ألغِ مهمة: TASK_ID
- احفظ ملاحظة: فكرة المشروع | مساعد شخصي ثنائي اللغة
- ابحث في الملاحظات: المشروع
- add task: review lecture
- list tasks
- cancel task: TASK_ID
- save note: title | content
- search notes: keyword

## Run tests

    python -m pytest

## Honest capability boundary
This beta is a functional local personal organizer, not yet a trained conversational language model. It does not include pretrained weights. Supported commands are handled by explicit application logic; free-form generation returns 503 model_not_ready rather than inventing an AI answer. The scheduler queues due reminders for Admin/API polling but does not send native desktop notifications. Internet research, desktop packaging, mobile access, and model training are not included yet.
