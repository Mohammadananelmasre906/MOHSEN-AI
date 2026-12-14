"""Deterministic next-byte training, evaluation, and checkpoint utilities."""

from __future__ import annotations

import os
import random
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import torch
from torch import nn

from ..modeling.tokenizer import ByteTokenizer
from ..modeling.transformer import ModelConfig, TinyDecoderLM
from .data import TextRecord


@dataclass(frozen=True)
class TrainingConfig:
    steps: int = 100
    batch_size: int = 2
    sequence_length: int = 64
    learning_rate: float = 3e-4
    seed: int = 1337
    device: str = "cpu"
    gradient_clip_norm: float = 1.0

    def __post_init__(self) -> None:
        if self.steps <= 0 or self.batch_size <= 0 or self.sequence_length <= 1:
            raise ValueError("steps, batch_size, and sequence_length must be positive")
        if self.learning_rate <= 0 or self.gradient_clip_norm <= 0:
            raise ValueError("learning_rate and gradient_clip_norm must be positive")
        if self.seed < 0:
            raise ValueError("seed must be non-negative")


@dataclass(frozen=True)
class TrainingResult:
    initial_loss: float
    final_loss: float
    steps_completed: int
    global_step: int
    device: str
    validation_initial_loss: float | None = None
    validation_final_loss: float | None = None
    rng_state_restored: bool | None = None


def _device(name: str) -> torch.device:
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is not available")
    if device.type not in {"cpu", "cuda", "mps"}:
        raise ValueError("supported devices are cpu, cuda, and mps")
    if device.type == "mps" and not torch.backends.mps.is_available():
        raise RuntimeError("MPS was requested but is not available")
    return device


def _token_stream(records: Sequence[str | TextRecord], tokenizer: ByteTokenizer) -> torch.Tensor:
    token_ids: list[int] = []
    for record in records:
        text = record.text if isinstance(record, TextRecord) else record
        if not isinstance(text, str) or not text.strip():
            raise ValueError("training records must be non-empty strings")
        token_ids.extend(tokenizer.encode(text, add_eos=True))
    if len(token_ids) < 3:
        raise ValueError("training corpus is too short")
    return torch.tensor(token_ids, dtype=torch.long)


def _fixed_batch(
    tokens: torch.Tensor, batch_size: int, sequence_length: int
) -> tuple[torch.Tensor, torch.Tensor]:
    max_start = tokens.numel() - sequence_length - 1
    if max_start < 0:
        raise ValueError("tokenized corpus must exceed sequence_length by at least one")
    starts = torch.linspace(0, max_start, steps=batch_size).round().long()
    inputs = torch.stack([
        tokens[int(start):int(start) + sequence_length] for start in starts
    ])
    targets = torch.stack([
        tokens[int(start) + 1:int(start) + sequence_length + 1] for start in starts
    ])
    return inputs, targets


def evaluate_loss(
    model: TinyDecoderLM,
    records: Sequence[str | TextRecord],
    *,
    tokenizer: ByteTokenizer | None = None,
    sequence_length: int = 64,
    batch_size: int = 2,
    device: str | torch.device = "cpu",
) -> float:
    tokenizer = tokenizer or ByteTokenizer()
    tokens = _token_stream(records, tokenizer)
    max_start = tokens.numel() - sequence_length - 1
    if max_start < 0:
        raise ValueError("tokenized corpus must exceed sequence_length by at least one")
    # Sample deterministic windows across the whole record stream instead of
    # evaluating only the first one or two minibatches.
    window_count = min(16, max(batch_size, batch_size * 4), max_start + 1)
    starts = torch.linspace(0, max_start, steps=window_count).round().long().unique()
    selected_device = torch.device(device)
    weighted_loss = 0.0
    evaluated_tokens = 0
    model.eval()
    with torch.no_grad():
        for batch_starts in starts.split(batch_size):
            inputs = torch.stack([
                tokens[int(start):int(start) + sequence_length] for start in batch_starts
            ]).to(selected_device)
            targets = torch.stack([
                tokens[int(start) + 1:int(start) + sequence_length + 1]
                for start in batch_starts
            ]).to(selected_device)
            _, loss = model(inputs, targets)
            if loss is None:
                raise RuntimeError("model did not return a loss")
            token_count = inputs.numel()
            weighted_loss += float(loss.item()) * token_count
            evaluated_tokens += token_count
    if not evaluated_tokens:
        raise RuntimeError("evaluation did not select any tokens")
    return weighted_loss / evaluated_tokens


def train_model(
    model: TinyDecoderLM,
    records: Sequence[str | TextRecord],
    config: TrainingConfig | None = None,
    *,
    tokenizer: ByteTokenizer | None = None,
    optimizer: torch.optim.Optimizer | None = None,
    resume_from: str | Path | None = None,
    validation_records: Sequence[str | TextRecord] | None = None,
    generator: torch.Generator | None = None,
) -> TrainingResult:
    config = config or TrainingConfig()
    tokenizer = tokenizer or ByteTokenizer()
    device = _device(config.device)
    if config.sequence_length > model.config.max_seq_len:
        raise ValueError("sequence_length exceeds model max_seq_len")
    tokens = _token_stream(records, tokenizer)
    if tokens.numel() <= config.sequence_length + 1:
        raise ValueError("training corpus is too short for the selected sequence length")
    random.seed(config.seed)
    torch.manual_seed(config.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(config.seed)
    batch_generator = generator or torch.Generator(device="cpu")
    batch_generator.manual_seed(config.seed)
    model.to(device)
    optimizer = optimizer or torch.optim.AdamW(model.parameters(), lr=config.learning_rate)
    start_step = 0
    rng_state_restored: bool | None = None
    if resume_from is not None:
        metadata = load_checkpoint(
            resume_from, model, optimizer=optimizer, map_location=device,
            generator=batch_generator,
        )
        start_step = metadata["step"]
        rng_state_restored = metadata["rng_state_restored"]
    if validation_records is not None:
        if _token_stream(validation_records, tokenizer).numel() <= config.sequence_length + 1:
            raise ValueError("validation corpus is too short for the selected sequence length")
    initial_loss = evaluate_loss(
        model, records, tokenizer=tokenizer, sequence_length=config.sequence_length,
        batch_size=config.batch_size, device=device,
    )
    validation_initial_loss = (
        evaluate_loss(
            model, validation_records, tokenizer=tokenizer,
            sequence_length=config.sequence_length, batch_size=config.batch_size, device=device,
        )
        if validation_records is not None
        else None
    )
    model.train()
    max_start = tokens.numel() - config.sequence_length - 1
    for _ in range(config.steps):
        starts = torch.randint(
            0, max_start + 1, (config.batch_size,), generator=batch_generator
        )
        inputs = torch.stack([
            tokens[int(start):int(start) + config.sequence_length] for start in starts
        ]).to(device)
        targets = torch.stack([
            tokens[int(start) + 1:int(start) + config.sequence_length + 1] for start in starts
        ]).to(device)
        optimizer.zero_grad(set_to_none=True)
        _, loss = model(inputs, targets)
        if loss is None:
            raise RuntimeError("model did not return a training loss")
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), config.gradient_clip_norm)
        optimizer.step()
    final_loss = evaluate_loss(
        model, records, tokenizer=tokenizer, sequence_length=config.sequence_length,
        batch_size=config.batch_size, device=device,
    )
    validation_final_loss = (
        evaluate_loss(
            model, validation_records, tokenizer=tokenizer,
            sequence_length=config.sequence_length, batch_size=config.batch_size, device=device,
        )
        if validation_records is not None
        else None
    )
    return TrainingResult(
        initial_loss=initial_loss,
        final_loss=final_loss,
        steps_completed=config.steps,
        global_step=start_step + config.steps,
        device=str(device),
        validation_initial_loss=validation_initial_loss,
        validation_final_loss=validation_final_loss,
        rng_state_restored=rng_state_restored,
    )


def save_checkpoint(
    path: str | Path,
    model: TinyDecoderLM,
    *,
    optimizer: torch.optim.Optimizer | None = None,
    step: int = 0,
    seed: int = 1337,
    generator: torch.Generator | None = None,
) -> Path:
    """Atomically save model, optimizer, and reproducibility state."""
    if step < 0 or seed < 0:
        raise ValueError("step and seed must be non-negative")
    destination = Path(path).expanduser()
    destination.parent.mkdir(parents=True, exist_ok=True)
    rng_state = {
        "python": random.getstate(),
        "torch_cpu": torch.get_rng_state(),
        "torch_cuda": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [],
        "batch_generator": generator.get_state() if generator is not None else None,
    }
    payload: dict[str, Any] = {
        "format_version": 2,
        "rng_state": rng_state,
        "model_config": model.config.to_dict(),
        "model_state": model.state_dict(),
        "optimizer_state": optimizer.state_dict() if optimizer is not None else None,
        "step": step,
        "seed": seed,
        "tokenizer": {"kind": "utf8-byte", "vocab_size": ByteTokenizer().vocab_size},
    }
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=f".{destination.name}.", suffix=".tmp",
            dir=destination.parent, delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            torch.save(payload, temporary)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_path, destination)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
    return destination


def load_checkpoint(
    path: str | Path,
    model: TinyDecoderLM,
    *,
    optimizer: torch.optim.Optimizer | None = None,
    map_location: str | torch.device = "cpu",
    generator: torch.Generator | None = None,
) -> dict[str, Any]:
    """Load a trusted checkpoint; weights_only blocks arbitrary pickle globals."""
    payload = torch.load(Path(path).expanduser(), map_location=map_location, weights_only=True)
    if not isinstance(payload, dict) or payload.get("format_version") not in {1, 2}:
        raise ValueError("unsupported MOHSEN checkpoint format")
    if payload.get("model_config") != model.config.to_dict():
        raise ValueError("checkpoint model configuration does not match the target model")
    if payload.get("tokenizer") != {"kind": "utf8-byte", "vocab_size": ByteTokenizer().vocab_size}:
        raise ValueError("checkpoint tokenizer configuration is incompatible")
    model.load_state_dict(payload["model_state"])
    if optimizer is not None and payload.get("optimizer_state") is not None:
        optimizer.load_state_dict(payload["optimizer_state"])

    rng_state_restored = False
    if payload.get("format_version") == 2:
        state = payload.get("rng_state")
        if not isinstance(state, dict):
            raise ValueError("checkpoint RNG state is missing or invalid")
        try:
            random.setstate(state["python"])
            torch.set_rng_state(state["torch_cpu"].cpu())
            target_device = torch.device(map_location)
            saved_cuda_states = state.get("torch_cuda", [])
            cuda_state_available = target_device.type != "cuda"
            if saved_cuda_states and torch.cuda.is_available():
                if len(saved_cuda_states) != torch.cuda.device_count():
                    raise ValueError("checkpoint CUDA device count does not match this machine")
                torch.cuda.set_rng_state_all([item.cpu() for item in saved_cuda_states])
                cuda_state_available = True
            elif target_device.type == "cuda":
                cuda_state_available = False
            # MPS-specific RNG state is not serialized by this checkpoint format.
            mps_state_available = target_device.type != "mps"
            saved_batch_state = state.get("batch_generator")
            batch_state_available = saved_batch_state is not None and generator is not None
            if batch_state_available:
                generator.set_state(saved_batch_state.cpu())
            rng_state_restored = cuda_state_available and mps_state_available and batch_state_available
        except (KeyError, TypeError, RuntimeError) as exc:
            raise ValueError("checkpoint RNG state is incompatible") from exc

    return {
        "step": int(payload["step"]),
        "seed": int(payload["seed"]),
        "format_version": int(payload["format_version"]),
        "rng_state_restored": rng_state_restored,
    }


def run_synthetic_smoke_test(*, seed: int = 7, steps: int = 30) -> TrainingResult:
    """Overfit a generated bilingual string; this is not language evaluation."""
    from ..modeling.transformer import build_model

    config = ModelConfig(d_model=32, n_heads=2, n_layers=1, max_seq_len=32, dropout=0.0)
    model = build_model(config, seed=seed)
    synthetic_text = "MOHSEN learns bytes. محسن يتعلم البايتات. " * 48
    return train_model(
        model, [synthetic_text],
        TrainingConfig(
            steps=steps, batch_size=2, sequence_length=24,
            learning_rate=2e-3, seed=seed, device="cpu",
        ),
    )
