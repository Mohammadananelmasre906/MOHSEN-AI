import json

import pytest

from mohsen_core.training.data import TextRecord, load_dataset, load_jsonl, load_text, split_records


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



def test_record_split_is_reproducible_and_preserves_provenance():
    records = [
        TextRecord(f"sample number {index}", source="owner", license="approved")
        for index in range(10)
    ]
    training, validation = split_records(records, validation_fraction=0.2, seed=41)
    training_again, validation_again = split_records(
        records, validation_fraction=0.2, seed=41
    )
    assert training == training_again
    assert validation == validation_again
    assert len(training) == 8
    assert len(validation) == 2
    assert not set(training).intersection(validation)
    assert all(record.source == "owner" for record in training + validation)
    assert all(record.license == "approved" for record in training + validation)


def test_single_text_record_is_split_into_distinct_train_and_validation_parts():
    original = TextRecord(
        " ".join(f"sentence {index} contains useful local text" for index in range(30)),
        source="owner file",
        license="approved",
    )
    training, validation = split_records([original], validation_fraction=0.2, seed=9)
    assert len(training) == len(validation) == 1
    assert training[0].text
    assert validation[0].text
    assert training[0].text != validation[0].text
    assert training[0].source == validation[0].source == "owner file"
    assert training[0].license == validation[0].license == "approved"
    assert training[0].text not in validation[0].text
    assert validation[0].text not in training[0].text


def test_record_split_rejects_invalid_fraction_and_empty_data():
    with pytest.raises(ValueError, match="validation_fraction"):
        split_records(["some text"], validation_fraction=1.0)
    with pytest.raises(ValueError, match="empty dataset"):
        split_records([])



def test_duplicate_text_is_never_split_across_train_and_validation():
    records = [
        "duplicate sentence shared by multiple sources",
        "duplicate sentence shared by multiple sources",
        "another unique record for training",
        "third unique record for validation",
    ]
    training, validation = split_records(records, validation_fraction=0.34, seed=12)
    training_texts = {record for record in training}
    validation_texts = {record for record in validation}
    assert not training_texts.intersection(validation_texts)
    assert training.count(records[0]) + validation.count(records[0]) == 2



def test_split_rejects_dataset_with_only_duplicate_records():
    with pytest.raises(ValueError, match="unique records"):
        split_records(["same text", "same text"], validation_fraction=0.5)
