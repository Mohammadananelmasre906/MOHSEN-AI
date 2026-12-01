import json

import pytest

from mohsen_core.training.data import load_dataset, load_jsonl, load_text


def test_jsonl_import_validates_records_and_keeps_provenance(tmp_path):
    path = tmp_path / "owner-data.jsonl"
    path.write_text(
        json.dumps(
            {"text": "مرحبا", "source": "owner notes", "license": "owner-provided"},
            ensure_ascii=False,
        ) + "\n" + json.dumps({"text": "hello"}) + "\n",
        encoding="utf-8",
    )
    records, summary = load_jsonl(path)
    assert [record.text for record in records] == ["مرحبا", "hello"]
    assert records[0].source == "owner notes"
    assert summary.records == 2
    assert summary.format == "jsonl"


def test_jsonl_rejects_invalid_shape_and_empty_text(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text('{"prompt": "not the accepted schema"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="only text/source/license"):
        load_jsonl(path)
    path.write_text('{"text": "   "}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="non-empty text"):
        load_jsonl(path)


def test_text_import_and_extension_dispatch(tmp_path):
    path = tmp_path / "corpus.txt"
    path.write_text("hello\nمرحبا", encoding="utf-8")
    records, summary = load_dataset(path)
    assert len(records) == 1
    assert "مرحبا" in records[0].text
    assert summary.format == "text"
    with pytest.raises(ValueError, match="supported dataset formats"):
        load_dataset(tmp_path / "archive.zip")


def test_dataset_size_limit_is_enforced(tmp_path):
    path = tmp_path / "large.txt"
    path.write_text("123456789", encoding="utf-8")
    with pytest.raises(ValueError, match="byte import limit"):
        load_text(path, max_bytes=4)
