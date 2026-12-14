# ruff: noqa: E402  # optional PyTorch must be checked before importing model modules

import json
import sys
from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

from mohsen_core.modeling import ModelConfig
from mohsen_core.training import TrainingConfig
from mohsen_core.training import cli


def test_optional_packages_expose_lazy_model_and_training_exports():
    assert ModelConfig.__name__ == "ModelConfig"
    assert TrainingConfig.__name__ == "TrainingConfig"


def test_training_cli_wires_dataset_model_training_and_checkpoint(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
    capsys: pytest.CaptureFixture[str],
):
    dataset = tmp_path / "sample.txt"
    dataset.write_text("A small local text corpus for CLI integration testing. " * 3, encoding="utf-8")
    checkpoint = tmp_path / "checkpoint.pt"
    resume = tmp_path / "resume.pt"
    capabilities = {
        "recommended_model": {
            "d_model": 8,
            "n_heads": 2,
            "n_layers": 1,
            "sequence_length": 8,
            "batch_size": 1,
        }
    }
    summary = SimpleNamespace(records=1, characters=150, source="sample.txt")
    captured = {}

    monkeypatch.setattr(cli, "inspect_compute", lambda: capabilities)
    monkeypatch.setattr(cli, "load_dataset", lambda path: ([{"text": "local text"}], summary))
    model = torch.nn.Linear(2, 2)
    monkeypatch.setattr(cli, "build_model", lambda config, seed: model)

    def fake_train_model(model, records, config, optimizer, resume_from):
        captured["config"] = config
        captured["resume_from"] = resume_from
        return SimpleNamespace(global_step=3, loss=0.125)

    def fake_save_checkpoint(path, model, optimizer=None, step=0, seed=0):
        captured["checkpoint"] = path
        captured["step"] = step
        captured["seed"] = seed

    monkeypatch.setattr(cli, "train_model", fake_train_model)
    monkeypatch.setattr(cli, "save_checkpoint", fake_save_checkpoint)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "mohsen-train",
            str(dataset),
            "--checkpoint",
            str(checkpoint),
            "--resume",
            str(resume),
            "--steps",
            "3",
            "--seed",
            "42",
            "--device",
            "cpu",
        ],
    )

    assert cli.main() == 0
    output = json.loads(capsys.readouterr().out)

    assert captured["config"].steps == 3
    assert captured["config"].seed == 42
    assert captured["config"].device == "cpu"
    assert captured["resume_from"] == resume
    assert captured["checkpoint"] == checkpoint
    assert captured["step"] == 3
    assert captured["seed"] == 42
    assert output["training"]["global_step"] == 3
    assert output["dataset"]["source"] == "sample.txt"
