# ruff: noqa: E402  # optional PyTorch is checked before model imports

import sys

import pytest

torch = pytest.importorskip("torch")

from mohsen_core.modeling.generation import (
    generate_text,
    load_generation_checkpoint,
    sample_next_token,
)
from mohsen_core.modeling.transformer import ModelConfig, build_model
from mohsen_core.training.generate_cli import main as generation_cli_main
from mohsen_core.training.trainer import save_checkpoint


def tiny_model():
    return build_model(
        ModelConfig(d_model=16, n_heads=2, n_layers=1, max_seq_len=8),
        seed=13,
    )


def test_sampler_never_emits_pad_or_bos():
    logits = torch.full((259,), -100.0)
    logits[256] = 1000.0
    logits[257] = 999.0
    logits[65] = 5.0
    logits[258] = 4.0

    assert sample_next_token(logits, temperature=0.0) == 65


def test_top_k_sampling_is_reproducible_and_respects_exact_candidate_count():
    logits = torch.linspace(-2.0, 2.0, 259)
    allowed = torch.cat((logits[:256], logits[258:259]))
    top_ids = torch.topk(allowed, k=5).indices
    allowed_token_ids = list(range(256)) + [258]
    expected = {allowed_token_ids[int(index)] for index in top_ids}

    first_generator = torch.Generator(device="cpu").manual_seed(77)
    second_generator = torch.Generator(device="cpu").manual_seed(77)
    first = sample_next_token(logits, temperature=0.7, top_k=5, generator=first_generator)
    second = sample_next_token(logits, temperature=0.7, top_k=5, generator=second_generator)

    assert first == second
    assert first in expected


def test_generation_uses_byte_prompt_and_restores_training_mode(monkeypatch):
    model = tiny_model()
    model.train()
    seen_contexts = []

    def fixed_forward(input_ids, targets=None):
        seen_contexts.append(input_ids[0].tolist())
        logits = torch.full(
            (1, input_ids.shape[1], 259),
            -100.0,
            device=input_ids.device,
        )
        logits[..., 65] = 10.0
        return logits, None

    monkeypatch.setattr(model, "forward", fixed_forward)
    generated = generate_text(
        model,
        "A",
        max_new_tokens=2,
        temperature=0.0,
        top_k=None,
    )

    assert generated == "AA"
    assert seen_contexts == [[65], [65, 65]]
    assert model.training is True


def test_generation_stops_on_eos():
    model = tiny_model()

    def eos_forward(input_ids, targets=None):
        logits = torch.full(
            (1, input_ids.shape[1], 259),
            -100.0,
            device=input_ids.device,
        )
        logits[..., 258] = 100.0
        return logits, None

    model.forward = eos_forward
    assert generate_text(model, "مرحبا", max_new_tokens=10, temperature=0.0) == ""


def test_generation_clips_long_prompt_to_model_context_window():
    model = tiny_model()
    generated = generate_text(
        model,
        "This prompt is deliberately longer than the model context window.",
        max_new_tokens=3,
        temperature=0.0,
        top_k=None,
    )

    assert isinstance(generated, str)


def test_generation_rejects_empty_prompt_and_invalid_sampling_options():
    model = tiny_model()
    with pytest.raises(ValueError, match="prompt must not be empty"):
        generate_text(model, "")
    with pytest.raises(ValueError, match="max_new_tokens"):
        generate_text(model, "hello", max_new_tokens=4097)
    with pytest.raises(ValueError, match="temperature"):
        generate_text(model, "hello", temperature=float("nan"))
    with pytest.raises(ValueError, match="top_k"):
        generate_text(model, "hello", top_k=258)


def test_generation_checkpoint_loads_weights_without_changing_rng_or_weights(tmp_path):
    original = tiny_model()
    checkpoint_path = save_checkpoint(
        tmp_path / "generation.pt",
        original,
        step=12,
        seed=13,
    )
    torch.manual_seed(1234)
    expected_rng_state = torch.get_rng_state().clone()

    restored, metadata = load_generation_checkpoint(checkpoint_path, device="cpu")

    assert torch.equal(torch.get_rng_state(), expected_rng_state)
    assert metadata == {"format_version": 2, "step": 12, "device": "cpu"}
    assert all(
        torch.equal(original.state_dict()[key], restored.state_dict()[key])
        for key in original.state_dict()
    )


def test_generation_checkpoint_rejects_missing_files(tmp_path):
    with pytest.raises(FileNotFoundError, match="checkpoint does not exist"):
        load_generation_checkpoint(tmp_path / "missing.pt")


def test_cli_requires_explicit_experimental_acknowledgement(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        ["mohsen-generate", "does-not-need-to-exist.pt", "--prompt", "مرحبا"],
    )
    with pytest.raises(SystemExit) as exc:
        generation_cli_main()

    assert exc.value.code == 2



def test_long_prompt_is_bounded_and_keeps_bos():
    model = AlwaysEOSModel()
    generated = generate_text(model, "x" * 200, max_new_tokens=2, top_k=1)
    assert generated == ""
    assert model.last_context_length == model.config.max_seq_len
    assert model.first_context_token == 257
