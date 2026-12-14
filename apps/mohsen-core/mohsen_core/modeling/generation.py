"""Explicitly experimental next-byte sampling for the tiny MOHSEN model."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

try:
    import torch
except ImportError as exc:  # pragma: no cover - optional training dependency
    raise ImportError(
        "MOHSEN generation requires the optional training extra. "
        "Install PyTorch with the instructions in docs/MODEL_TRAINING.md."
    ) from exc

from .tokenizer import ByteTokenizer
from .transformer import ModelConfig, TinyDecoderLM


EXPERIMENTAL_GENERATION_WARNING = (
    "Experimental model output only. This randomly initialized or locally trained "
    "small model is not a verified general-purpose assistant and may produce gibberish."
)


def _validate_sampling_options(temperature: float, top_k: int | None) -> None:
    if (
        not isinstance(temperature, (int, float))
        or isinstance(temperature, bool)
        or not math.isfinite(temperature)
        or temperature < 0
    ):
        raise ValueError("temperature must be a finite, non-negative number")
    if top_k is not None and (
        not isinstance(top_k, int) or isinstance(top_k, bool) or not 1 <= top_k <= 257
    ):
        raise ValueError("top_k must be between 1 and 257, or None")


def load_generation_checkpoint(
    path: str | Path,
    *,
    device: str | torch.device = "cpu",
) -> tuple[TinyDecoderLM, dict[str, Any]]:
    """Load model weights from a trusted checkpoint without restoring global RNG state."""
    checkpoint_path = Path(path).expanduser()
    if not checkpoint_path.is_file():
        raise FileNotFoundError(f"MOHSEN checkpoint does not exist: {checkpoint_path}")

    # CPU map-location avoids allocating optimizer/RNG payloads on the inference device.
    payload = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    if not isinstance(payload, dict) or payload.get("format_version") not in {1, 2}:
        raise ValueError("unsupported MOHSEN checkpoint format")
    if payload.get("tokenizer") != {
        "kind": "utf8-byte",
        "vocab_size": ByteTokenizer().vocab_size,
    }:
        raise ValueError("checkpoint tokenizer configuration is incompatible")

    config_data = payload.get("model_config")
    if not isinstance(config_data, dict):
        raise ValueError("checkpoint model configuration is missing")
    try:
        config = ModelConfig(**config_data)
    except (TypeError, ValueError) as exc:
        raise ValueError("checkpoint model configuration is invalid") from exc
    if config.vocab_size != ByteTokenizer().vocab_size:
        raise ValueError("generation requires the 259-token UTF-8 byte tokenizer")

    state = payload.get("model_state")
    if not isinstance(state, dict):
        raise ValueError("checkpoint model weights are missing")
    step = payload.get("step")
    if not isinstance(step, int) or isinstance(step, bool) or step < 0:
        raise ValueError("checkpoint training step is invalid")

    selected_device = torch.device(device)
    if selected_device.type not in {"cpu", "cuda", "mps"}:
        raise ValueError("supported inference devices are cpu, cuda, and mps")
    if selected_device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is not available")
    if selected_device.type == "mps" and not torch.backends.mps.is_available():
        raise RuntimeError("MPS was requested but is not available")

    # Constructing modules initializes random parameters. Preserve the caller's
    # CPU RNG stream; the checkpoint weights replace this temporary initialization.
    with torch.random.fork_rng(devices=[]):
        model = TinyDecoderLM(config)
    try:
        model.load_state_dict(state, strict=True)
        model.to(selected_device)
    except (RuntimeError, TypeError, ValueError) as exc:
        raise ValueError("checkpoint weights could not be loaded on the requested device") from exc

    model.eval()
    return model, {
        "format_version": int(payload["format_version"]),
        "step": step,
        "device": str(selected_device),
    }


def sample_next_token(
    logits: torch.Tensor,
    *,
    temperature: float = 0.8,
    top_k: int | None = 40,
    generator: torch.Generator | None = None,
) -> int:
    """Choose a byte or EOS token; PAD and BOS are never valid generated output."""
    if logits.ndim != 1 or logits.numel() != ByteTokenizer().vocab_size:
        raise ValueError("logits must be a one-dimensional vector of 259 token scores")
    _validate_sampling_options(temperature, top_k)

    tokenizer = ByteTokenizer()
    allowed_ids = torch.tensor(
        [*range(256), tokenizer.eos_token_id],
        dtype=torch.long,
        device=logits.device,
    )
    scores = logits.float().index_select(0, allowed_ids)
    if not torch.isfinite(scores).any():
        raise ValueError("model logits contain no finite byte or EOS scores")

    # Zero temperature is deterministic greedy decoding.
    if temperature == 0:
        return int(allowed_ids[torch.argmax(scores)].item())

    scores = scores / float(temperature)
    if top_k is not None and top_k < scores.numel():
        top_indices = torch.topk(scores, k=top_k).indices
        filtered = torch.full_like(scores, -torch.inf)
        filtered.scatter_(0, top_indices, scores.index_select(0, top_indices))
        scores = filtered

    probabilities = torch.softmax(scores, dim=-1)
    if not torch.isfinite(probabilities).all() or probabilities.sum().item() <= 0:
        raise ValueError("model logits do not produce a valid sampling distribution")
    selected_index = torch.multinomial(
        probabilities,
        num_samples=1,
        generator=generator,
    ).item()
    return int(allowed_ids[selected_index].item())


@torch.inference_mode()
def generate_text(
    model: TinyDecoderLM,
    prompt: str,
    *,
    max_new_tokens: int = 80,
    temperature: float = 0.8,
    top_k: int | None = 40,
    tokenizer: ByteTokenizer | None = None,
    generator: torch.Generator | None = None,
) -> str:
    """Generate only the continuation of a non-empty UTF-8 prompt.

    The model is trained on byte streams without BOS prefixes, so generation also
    starts from the prompt bytes directly. The context is cropped to max_seq_len
    before every forward pass and the model's original train/eval mode is restored.
    """
    if not isinstance(prompt, str):
        raise TypeError("prompt must be a string")
    if not prompt:
        raise ValueError("prompt must not be empty")
    if (
        not isinstance(max_new_tokens, int)
        or isinstance(max_new_tokens, bool)
        or not 0 <= max_new_tokens <= 4096
    ):
        raise ValueError("max_new_tokens must be an integer between 0 and 4096")
    _validate_sampling_options(temperature, top_k)

    tokenizer = tokenizer or ByteTokenizer()
    if model.config.vocab_size != tokenizer.vocab_size:
        raise ValueError("model and tokenizer vocabularies do not match")
    try:
        model_device = next(model.parameters()).device
    except StopIteration as exc:
        raise ValueError("model has no parameters") from exc

    context_tokens = tokenizer.encode(prompt)
    generated: list[int] = []
    was_training = model.training
    model.eval()
    try:
        for _ in range(max_new_tokens):
            context = context_tokens[-model.config.max_seq_len :]
            input_ids = torch.tensor([context], dtype=torch.long, device=model_device)
            logits, _ = model(input_ids)
            next_token = sample_next_token(
                logits[0, -1],
                temperature=temperature,
                top_k=top_k,
                generator=generator,
            )
            if next_token == tokenizer.eos_token_id:
                break
            generated.append(next_token)
            context_tokens.append(next_token)
    finally:
        model.train(was_training)

    return tokenizer.decode(generated)
