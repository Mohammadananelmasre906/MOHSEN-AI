from __future__ import annotations

import json
import logging
import sys
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse

from . import store
from .config import settings
from .runtime import runtime
from .schemas import (
    AssistantMessage,
    ChatRequest,
    HealthResponse,
    NoteCreate,
    NoteUpdate,
    TaskCreate,
)
from .security import require_admin_token


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps(
            {
                "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
            },
            ensure_ascii=False,
        )


def _configure_logging() -> None:
    logger = logging.getLogger("mohsen_core")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonLogFormatter())
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


@asynccontextmanager
async def lifespan(_: FastAPI):
    _configure_logging()
    store.initialize()
    await runtime.start()
    try:
        yield
    finally:
        await runtime.stop()


app = FastAPI(title=settings.app_name, version=settings.version, lifespan=lifespan)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(
        name=settings.app_name,
        version=settings.version,
        status="online",
        model_ready=False,
    )


@app.get("/api/v1/status", dependencies=[Depends(require_admin_token)])
async def status() -> dict[str, Any]:
    return {
        "core": "online",
        "assistant": "personal_assistant_beta",
        "model": "not_initialized",
        "training": "idle",
        "memory": "local_sqlite",
        "internet_research": "not_configured",
        "scheduler": runtime.status(),
        "capabilities": [
            "tasks",
            "notes",
            "local_search",
            "due_reminder_queue",
            "audit_log",
            "backup_restore",
        ],
    }


@app.get("/api/v1/tasks", dependencies=[Depends(require_admin_token)])
async def get_tasks(
    status_filter: str | None = Query(
        default=None, alias="status", pattern="^(open|completed|cancelled)$"
    ),
):
    items = store.list_tasks(status_filter)
    return {"items": items, "count": len(items)}


@app.post("/api/v1/tasks", status_code=201, dependencies=[Depends(require_admin_token)])
async def add_task(payload: TaskCreate):
    try:
        return store.create_task(payload.title, payload.due_at)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/v1/tasks/{task_id}/complete", dependencies=[Depends(require_admin_token)])
async def finish_task(task_id: str):
    task = store.complete_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Open task not found")
    return task


@app.post("/api/v1/tasks/{task_id}/cancel", dependencies=[Depends(require_admin_token)])
async def stop_task_reminder(task_id: str):
    task = store.cancel_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Open task not found")
    return task


@app.delete("/api/v1/tasks/{task_id}", dependencies=[Depends(require_admin_token)])
async def remove_task(task_id: str):
    if not store.delete_task(task_id):
        raise HTTPException(status_code=404, detail="Task not found")
    return {"deleted": True, "id": task_id}


@app.get("/api/v1/notes", dependencies=[Depends(require_admin_token)])
async def get_notes(q: str | None = Query(default=None, max_length=200)):
    items = store.list_notes(q)
    return {"items": items, "count": len(items)}


@app.post("/api/v1/notes", status_code=201, dependencies=[Depends(require_admin_token)])
async def add_note(payload: NoteCreate):
    return store.create_note(payload.title, payload.content)


@app.put("/api/v1/notes/{note_id}", dependencies=[Depends(require_admin_token)])
async def edit_note(note_id: str, payload: NoteUpdate):
    note = store.update_note(note_id, payload.title, payload.content)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@app.delete("/api/v1/notes/{note_id}", dependencies=[Depends(require_admin_token)])
async def remove_note(note_id: str):
    if not store.delete_note(note_id):
        raise HTTPException(status_code=404, detail="Note not found")
    return {"deleted": True, "id": note_id}


@app.get("/api/v1/audit", dependencies=[Depends(require_admin_token)])
async def get_audit(
    limit: int = Query(default=100, ge=1, le=500),
):
    items = store.list_audit_events(limit)
    return {"items": items, "count": len(items)}


@app.get("/api/v1/reminders", dependencies=[Depends(require_admin_token)])
async def get_reminders(
    limit: int = Query(default=100, ge=1, le=500),
):
    items = store.list_audit_events(limit, event_type="task.reminder_due")
    return {"items": items, "count": len(items)}


@app.get("/api/v1/system/resources", dependencies=[Depends(require_admin_token)])
async def get_resources():
    return store.resource_status(runtime.active)


@app.get("/api/v1/system/backups", dependencies=[Depends(require_admin_token)])
async def get_backups():
    items = store.list_backups()
    return {"items": items, "count": len(items)}


@app.post(
    "/api/v1/system/backups",
    status_code=201,
    dependencies=[Depends(require_admin_token)],
)
async def make_backup():
    return store.create_backup()


@app.post(
    "/api/v1/system/backups/{backup_id}/restore",
    dependencies=[Depends(require_admin_token)],
)
async def restore_backup(backup_id: str):
    if not store.restore_backup(backup_id):
        raise HTTPException(status_code=404, detail="Valid backup not found")
    return {"restored": True, "backup_id": backup_id}


@app.post("/api/v1/assistant/message", dependencies=[Depends(require_admin_token)])
async def assistant_message(payload: AssistantMessage):
    message = payload.message.strip()
    lowered = message.casefold()
    is_arabic = any("\u0600" <= char <= "\u06ff" for char in message)

    task_prefixes = (
        "أضف مهمة:", "اضف مهمة:", "مهمة:", "add task:", "remind me to ",
    )
    for prefix in task_prefixes:
        if lowered.startswith(prefix.casefold()):
            raw = message[len(prefix):].strip()
            title, separator, due_at = raw.partition("|")
            if not title.strip():
                raise HTTPException(status_code=422, detail="Task title is required")
            try:
                task = store.create_task(
                    title.strip(), due_at.strip() if separator and due_at.strip() else None
                )
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc
            reply = f"تمت إضافة المهمة: {title.strip()}" if is_arabic else f"Task added: {title.strip()}"
            return {"mode": "command", "action": "task_created", "reply": reply, "data": task}

    if lowered in {
        "اعرض مهامي", "مهامي", "قائمة المهام", "list tasks", "show my tasks",
    }:
        tasks = store.list_tasks("open")
        reply = f"لديك {len(tasks)} مهام مفتوحة." if is_arabic else f"You have {len(tasks)} open tasks."
        return {"mode": "command", "action": "tasks_listed", "reply": reply, "data": tasks}

    cancel_prefixes = ("ألغِ مهمة:", "الغ مهمة:", "cancel task:")
    for prefix in cancel_prefixes:
        if lowered.startswith(prefix.casefold()):
            task_id = message[len(prefix):].strip()
            task = store.cancel_task(task_id)
            if task is None:
                raise HTTPException(status_code=404, detail="Open task not found")
            reply = "تم إلغاء المهمة والتذكير." if is_arabic else "Task and reminder cancelled."
            return {"mode": "command", "action": "task_cancelled", "reply": reply, "data": task}

    note_prefixes = ("احفظ ملاحظة:", "ملاحظة:", "save note:")
    for prefix in note_prefixes:
        if lowered.startswith(prefix.casefold()):
            raw = message[len(prefix):].strip()
            title, separator, body = raw.partition("|")
            if not separator or not title.strip() or not body.strip():
                raise HTTPException(status_code=422, detail="Use: save note: title | note content")
            note = store.create_note(title, body)
            reply = "تم حفظ الملاحظة." if is_arabic else "Note saved."
            return {"mode": "command", "action": "note_saved", "reply": reply, "data": note}

    search_prefixes = ("ابحث في الملاحظات:", "ابحث عن ملاحظة:", "search notes:")
    for prefix in search_prefixes:
        if lowered.startswith(prefix.casefold()):
            query = message[len(prefix):].strip()
            notes = store.list_notes(query)
            reply = f"وجدت {len(notes)} ملاحظات." if is_arabic else f"Found {len(notes)} notes."
            return {"mode": "command", "action": "notes_searched", "reply": reply, "data": notes}

    return JSONResponse(
        status_code=503,
        content={
            "mode": "model_unavailable",
            "status": "model_not_ready",
            "reply": "الوظائف الحالية محدودة بالأوامر المدعومة. النموذج اللغوي المستقل لم يُبنَ أو يُدرّب بعد.",
            "supported_commands": [
                "أضف مهمة: مراجعة الدرس",
                "أضف مهمة: مراجعة الدرس | 2026-12-04T08:00:00+02:00",
                "اعرض مهامي",
                "ألغِ مهمة: TASK_ID",
                "احفظ ملاحظة: عنوان الملاحظة | محتواها",
                "ابحث في الملاحظات: كلمة البحث",
                "add task: review lecture",
                "list tasks",
                "cancel task: TASK_ID",
                "save note: title | content",
                "search notes: keyword",
            ],
        },
    )


@app.post("/api/v1/chat", dependencies=[Depends(require_admin_token)])
async def chat(payload: ChatRequest):
    # No pretrained weights are bundled; free-form generation remains disabled.
    return JSONResponse(
        status_code=503,
        content={
            "status": "model_not_ready",
            "message": "MOHSEN has no trained language model yet.",
            "detail": "Use /api/v1/assistant/message for the supported personal-assistant commands.",
        },
    )
