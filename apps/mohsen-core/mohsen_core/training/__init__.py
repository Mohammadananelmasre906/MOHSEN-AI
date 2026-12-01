"""Optional local-data training utilities for the MOHSEN research model."""

from .data import DatasetSummary, TextRecord, load_dataset, load_jsonl, load_text

__all__ = [
    "DatasetSummary", "TextRecord", "load_dataset", "load_jsonl", "load_text",
    "TrainingConfig", "TrainingResult", "evaluate_loss", "train_model",
]


def __getattr__(name: str):
    if name in {"TrainingConfig", "TrainingResult", "evaluate_loss", "train_model"}:
        from . import trainer
        return getattr(trainer, name)
    raise AttributeError(name)
