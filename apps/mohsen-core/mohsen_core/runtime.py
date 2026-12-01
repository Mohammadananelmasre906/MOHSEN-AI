from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from . import store
from .config import settings

logger = logging.getLogger("mohsen_core.runtime")


class ReminderRuntime:
    def __init__(self) -> None:
        self._stop: asyncio.Event | None = None
        self._task: asyncio.Task[None] | None = None
        self.last_tick_at: str | None = None
        self.last_error: str | None = None
        self.reminders_queued = 0

    @property
    def active(self) -> bool:
        return self._task is not None and not self._task.done()

    async def start(self) -> None:
        if self.active:
            return
        store.initialize()
        self._stop = asyncio.Event()
        self._task = asyncio.create_task(
            self._run(self._stop), name="mohsen-reminder-scheduler"
        )
        logger.info("reminder scheduler started")

    async def stop(self) -> None:
        task, stop_event = self._task, self._stop
        if task is None:
            return
        if stop_event is not None:
            stop_event.set()
        try:
            await asyncio.wait_for(task, timeout=5)
        except asyncio.TimeoutError:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        finally:
            self._task = None
            self._stop = None
        logger.info("reminder scheduler stopped")

    async def _run(self, stop_event: asyncio.Event) -> None:
        interval = max(0.25, min(float(settings.reminder_poll_seconds), 60.0))
        while not stop_event.is_set():
            try:
                queued = store.claim_due_tasks()
                self.last_tick_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
                self.last_error = None
                if queued:
                    self.reminders_queued += len(queued)
                    logger.info("due reminders queued: %s", len(queued))
            except Exception as exc:
                self.last_error = type(exc).__name__
                logger.exception("reminder scheduler iteration failed")
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=interval)
            except asyncio.TimeoutError:
                continue

    def status(self) -> dict[str, Any]:
        return {
            "active": self.active,
            "last_tick_at": self.last_tick_at,
            "reminders_queued": self.reminders_queued,
            "last_error": self.last_error,
        }


runtime = ReminderRuntime()
