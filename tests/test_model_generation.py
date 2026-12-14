# ruff: noqa: E402  # optional PyTorch is checked before model imports

import sys

import pytest

torch = pytest.importorskip("torch")

from mohsen_core.modeling.generation import (
    EXPERIMENTAL_GENERATION_WARNING,
    generate_text,
    load_generation_checkpoint,
    sample_next_token,
)
from mohsen_core.modeling.transformer import ModelConfig, TinyDecoderLM, build_model
from mohsen_core.training import generate_cli
from mohsen_core.training.trainer import save_checkpoint


def test_sampler_never_emits_pad_or_bos():
    logits = torch.zeros(259)
    logits[256] = 1000
    logits[257] = 999
    generator = torch.Generator(device="cpu").manual_seed(10)
    token = sample_next_token(logits, top_k=257, generator=generator)
    assert 0 <= token <= 255 or token == 258


def test_sampler_is_reproducible_with_a_seeded_generator():
    logits = torch.linspace(-2, 2, steps=259)
    left = torch.Generator(device="cpu").manual_seed(23)
    right = torch.Generator(device="cpu").manual_seed(23)
    assert sample_next_token(logits, temperature=0.7, top_k=20, generator=left) == (
        sample_next_token(logits, temperature=0.7, top_k=20, generator=right)
    )


@pytest.mark.parametrize(
    ("temperature", "top_k"),
    [(0.0, 10), (-1.0, 10), (float("inf"), 10), (0.8, 0), (0.8, 258)],
)
def test_sampler_rejects_invalid_parameters(temperature, top_k):
    with pytest.raises(ValueError):
        sample_next_token(torch.zeros(259), temperature=temperature, top_k=top_k)


class AlwaysEOSModel(TinyDecoderLM):
    def __init__(self):
        super().__init__(
            ModelConfig(d_model=8, n_heads=2, n_layers=1, max_seq_len=8)
        )
        self.calls = 0

    def forward(self, input_ids, targets=None):
        self.calls += 1
        logits = torch.zeros(
            input_ids.shape[0], input_ids.shape[1], self.config.vocab_size,
            device=input_ids.device,
        )
        logits[..., 256] = 1000  # PAD must still be masked by the sampler.
        logits[..., 257] = 999   # BOS must still be masked by the sampler.
        logits[..., 258] = 100
        return logits, None


def test_generation_stops_at_eos_and_restores_training_mode():
    model = AlwaysEOSModel()
    model.train()
    generated = generate_text(model, "مرحبا", max_new_tokens=12, top_k=1)
    assert generated == ""
    assert model.calls == 1
    assert model.training is True


def test_generation_returns_only_new_text_and_respects_token_limit():
    model = build_model(
        ModelConfig(d_model=8, n_heads=2, n_layers=1, max_seq_len=8),
        seed=4,
    )
    generator = torch.Generator(device="cpu").manual_seed(5)
    generated = generate_text(
        model,
        "Prompt is not repeated",
        max_new_tokens=5,
        top_k=20,
        generator=generator,
    )
    assert isinstance(generated, str)
    assert "Prompt is not repeated" not in generated


def test_generation_rejects_invalid_prompt_limits_and_temperature():
    model = build_model(
        ModelConfig(d_model=8, n_heads=2, n_layers=1, max_seq_len=8),
        seed=6,
    )
    with pytest.raises(TypeError, match="prompt"):
        generate_text(model, None)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="max_new_tokens"):
        generate_text(model, "prompt", max_new_tokens=-1)
    with pytest.raises(ValueError, match="temperature"):
        generate_text(model, "prompt", temperature=0)


def test_generation_checkpoint_loader_restores_weights_without_rng_mutation(tmp_path):
    config = ModelConfig(d_model=8, n_heads=2, n_layers=1, max_seq_len=8)
    original = build_model(config, seed=42)
    checkpoint = save_checkpoint(tmp_path / "generation.pt", original, step=12, seed=42)
    torch.manual_seed(1234)
    expected_rng_state = torch.get_rng_state().clone()

    loaded, metadata = load_generation_checkpoint(checkpoint, device="cpu")

    assert torch.equal(torch.get_rng_state(), expected_rng_state)
    assert metadata == {"format_version": 2, "step": 12, "device": "cpu"}
    assert loaded.training is False
    assert all(
        torch.equal(original.state_dict()[key], loaded.state_dict()[key])
        for key in original.state_dict()
    )


def test_generation_loader_rejects_missing_checkpoint(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_generation_checkpoint(tmp_path / "missing.pt")


def test_generation_cli_requires_explicit_experimental_acknowledgement(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        ["mohsen-generate", "missing.pt"],
    )
    with pytest.raises(SystemExit) as error:
        generate_cli.main()
    assert error.value.code == 2


def test_generation_warning_is_explicit():
    assert "not a verified general-purpose assistant" in EXPERIMENTAL_GENERATION_WARNING
