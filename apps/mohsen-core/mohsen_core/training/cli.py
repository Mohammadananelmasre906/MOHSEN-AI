"""Command-line entry point for local owner-supplied text experiments."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch

from ..modeling.transformer import ModelConfig, build_model
from .capabilities import inspect_compute
from .data import load_dataset, split_records
from .trainer import TrainingConfig, save_checkpoint, train_model


def main() -> int:
    parser = argparse.ArgumentParser(description="Train the experimental MOHSEN byte-level model")
    parser.add_argument("dataset", type=Path, help="local .jsonl, .txt, or .text file")
    parser.add_argument("--checkpoint", type=Path, default=Path("checkpoints/mohsen-small.pt"))
    parser.add_argument("--resume", type=Path, help="resume from a trusted MOHSEN checkpoint")
    parser.add_argument("--steps", type=int, default=100)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument(
        "--validation-fraction", type=float, default=0.1,
        help="fraction held out from training for validation (default: 0.1)",
    )
    parser.add_argument("--device", choices=("cpu", "cuda", "mps"), default="cpu")
    args = parser.parse_args()

    capabilities = inspect_compute()
    records, summary = load_dataset(args.dataset)
    training_records, validation_records = split_records(
        records, validation_fraction=args.validation_fraction, seed=args.seed
    )
    profile = capabilities["recommended_model"]
    config = ModelConfig(
        d_model=profile["d_model"], n_heads=profile["n_heads"],
        n_layers=profile["n_layers"], max_seq_len=max(64, profile["sequence_length"]),
    )
    model = build_model(config, seed=args.seed)
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4)
    batch_generator = torch.Generator(device="cpu").manual_seed(args.seed)
    result = train_model(
        model, training_records,
        TrainingConfig(
            steps=args.steps, batch_size=profile["batch_size"],
            sequence_length=profile["sequence_length"], seed=args.seed, device=args.device,
        ),
        optimizer=optimizer,
        resume_from=args.resume,
        validation_records=validation_records,
        generator=batch_generator,
    )
    save_checkpoint(
        args.checkpoint, model, optimizer=optimizer, step=result.global_step,
        seed=args.seed, generator=batch_generator,
    )
    print(json.dumps(
        {
            "hardware": capabilities,
            "dataset": summary.__dict__,
            "split": {
                "training_records": len(training_records),
                "validation_records": len(validation_records),
                "validation_fraction": args.validation_fraction,
            },
            "training": result.__dict__,
            "checkpoint": str(args.checkpoint),
        },
        ensure_ascii=False, indent=2,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
