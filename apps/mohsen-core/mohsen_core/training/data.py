"""Strict local-only text dataset readers; no network or archive extraction."""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class TextRecord:
    text: str
    source: str | None = None
    license: str | None = None


@dataclass(frozen=True)
class DatasetSummary:
    path: str
    records: int
    characters: int
    utf8_bytes: int
    format: str


def _read_utf8(path: str | Path, max_bytes: int) -> tuple[Path, str]:
    file_path = Path(path).expanduser()
    if not file_path.exists() or not file_path.is_file():
        raise FileNotFoundError(f"dataset file does not exist: {file_path}")
    if file_path.stat().st_size > max_bytes:
        raise ValueError(f"dataset exceeds the {max_bytes}-byte import limit")
    try:
        return file_path, file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("dataset must be valid UTF-8 text") from exc


def load_jsonl(
    path: str | Path,
    *,
    max_bytes: int = 50 * 1024 * 1024,
    max_records: int = 100_000,
    max_chars_per_record: int = 1_000_000,
) -> tuple[list[TextRecord], DatasetSummary]:
    """Read JSONL rows containing text and optional source/license strings."""
    file_path, content = _read_utf8(path, max_bytes)
    records: list[TextRecord] = []
    for line_number, line in enumerate(content.splitlines(), start=1):
        if not line.strip():
            continue
        if len(records) >= max_records:
            raise ValueError(f"dataset exceeds the {max_records}-record import limit")
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSON on line {line_number}") from exc
        if not isinstance(row, dict) or set(row) - {"text", "source", "license"}:
            raise ValueError(f"line {line_number} must contain only text/source/license fields")
        text = row.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"line {line_number} has no non-empty text field")
        if len(text) > max_chars_per_record:
            raise ValueError(f"line {line_number} exceeds the per-record character limit")
        metadata: dict[str, str | None] = {}
        for field in ("source", "license"):
            value = row.get(field)
            if value is not None and not isinstance(value, str):
                raise ValueError(f"line {line_number} field {field!r} must be a string")
            metadata[field] = value.strip() if isinstance(value, str) and value.strip() else None
        records.append(TextRecord(text=text, **metadata))
    if not records:
        raise ValueError("dataset contains no non-empty text records")
    summary = DatasetSummary(
        path=file_path.name,
        records=len(records),
        characters=sum(len(record.text) for record in records),
        utf8_bytes=len(content.encode("utf-8")),
        format="jsonl",
    )
    return records, summary


def load_text(
    path: str | Path,
    *,
    max_bytes: int = 50 * 1024 * 1024,
    max_chars: int = 5_000_000,
) -> tuple[list[TextRecord], DatasetSummary]:
    """Read one UTF-8 plain-text file as one training record."""
    file_path, content = _read_utf8(path, max_bytes)
    if not content.strip():
        raise ValueError("text dataset is empty")
    if len(content) > max_chars:
        raise ValueError(f"text dataset exceeds the {max_chars}-character import limit")
    records = [TextRecord(text=content)]
    summary = DatasetSummary(
        path=file_path.name, records=1, characters=len(content),
        utf8_bytes=len(content.encode("utf-8")), format="text",
    )
    return records, summary


def load_dataset(path: str | Path, **limits: int) -> tuple[list[TextRecord], DatasetSummary]:
    """Load only explicitly selected local .jsonl, .txt, or .text files."""
    suffix = Path(path).suffix.lower()
    if suffix == ".jsonl":
        return load_jsonl(path, **limits)
    if suffix in {".txt", ".text"}:
        return load_text(path, **limits)
    raise ValueError("supported dataset formats are .jsonl, .txt, and .text")



def split_records(
    records: Sequence[TextRecord | str],
    *,
    validation_fraction: float = 0.1,
    seed: int = 1337,
) -> tuple[list[TextRecord | str], list[TextRecord | str]]:
    """Create a reproducible train/validation split without sharing source records.

    Multiple records are assigned as whole records. A single .txt record is
    divided at a nearby whitespace boundary so text files can still be used
    for held-out evaluation. Provenance metadata is retained on both halves.
    """
    if not math.isfinite(validation_fraction) or not 0.0 < validation_fraction < 1.0:
        raise ValueError("validation_fraction must be between 0 and 1")
    if seed < 0:
        raise ValueError("seed must be non-negative")
    if not records:
        raise ValueError("cannot split an empty dataset")

    if len(records) == 1:
        record = records[0]
        text = record.text if isinstance(record, TextRecord) else record
        if not isinstance(text, str) or len(text.strip()) < 4:
            raise ValueError("a single-record dataset must contain at least four characters")
        target = int(round(len(text) * (1.0 - validation_fraction)))
        target = max(1, min(len(text) - 1, target))
        window = max(8, min(256, len(text) // 10))
        lower = max(1, target - window)
        upper = min(len(text) - 1, target + window)
        boundaries = [index for index in range(lower, upper + 1) if text[index].isspace()]
        split_at = min(boundaries, key=lambda index: abs(index - target)) if boundaries else target
        training_text = text[:split_at].strip()
        validation_text = text[split_at:].strip()
        if not training_text or not validation_text:
            raise ValueError("single-record dataset could not be divided into non-empty splits")
        if isinstance(record, TextRecord):
            training_record: TextRecord | str = TextRecord(
                text=training_text, source=record.source, license=record.license
            )
            validation_record: TextRecord | str = TextRecord(
                text=validation_text, source=record.source, license=record.license
            )
        else:
            training_record = training_text
            validation_record = validation_text
        return [training_record], [validation_record]

    indices_by_text: dict[str, list[int]] = {}
    for index, record in enumerate(records):
        text = record.text if isinstance(record, TextRecord) else record
        if not isinstance(text, str) or not text.strip():
            raise ValueError("dataset records must contain non-empty text")
        indices_by_text.setdefault(text, []).append(index)
    unique_texts = list(indices_by_text)
    if len(unique_texts) < 2:
        raise ValueError("dataset needs at least two unique records to avoid validation leakage")

    random.Random(seed).shuffle(unique_texts)
    validation_count = max(
        1,
        min(
            len(unique_texts) - 1,
            int(round(len(unique_texts) * validation_fraction)),
        ),
    )
    validation_texts = set(unique_texts[:validation_count])
    training_records = [
        record
        for index, record in enumerate(records)
        if (record.text if isinstance(record, TextRecord) else record) not in validation_texts
    ]
    validation_records = [
        record
        for index, record in enumerate(records)
        if (record.text if isinstance(record, TextRecord) else record) in validation_texts
    ]
    return training_records, validation_records
