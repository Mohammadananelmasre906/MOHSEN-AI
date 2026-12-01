from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20_000)
    language: str | None = Field(default=None, pattern="^(ar|en)$")


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    due_at: str | None = Field(default=None, max_length=80)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Task title is required")
        return value

    @field_validator("due_at")
    @classmethod
    def normalize_due_at(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("due_at must be a valid ISO-8601 datetime") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("due_at must include a timezone offset")
        return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1, max_length=20_000)

    @field_validator("title", "content")
    @classmethod
    def clean_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Text cannot be blank")
        return value


class NoteUpdate(NoteCreate):
    pass


class AssistantMessage(BaseModel):
    message: str = Field(min_length=1, max_length=2_000)

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be blank")
        return value


class HealthResponse(BaseModel):
    name: str
    version: str
    status: str
    model_ready: bool
