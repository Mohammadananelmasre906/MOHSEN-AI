# ruff: noqa: E402  # pytest.importorskip must run before torch-dependent imports
import pytest

torch = pytest.importorskip("torch")

from mohsen_core.modeling.transformer import ModelConfig, build_model
from mohsen_core.training.capabilities import inspect_compute
from mohsen_core.training.trainer import (
    TrainingConfig, load_checkpoint, run_synthetic_smoke_test,
    save_checkpoint, train_model,
)


def test_model_forward_has_expected_shape_and_loss():
    model = build_model(ModelConfig(d_model=16, n_heads=2, n_layers=1, max_seq_len=16), seed=4)
    tokens = torch.randint(0, 259, (2, 8), dtype=torch.long)
    logits, loss = model(tokens, tokens)
    assert logits.shape == (2, 8, 259)
    assert loss is not None and torch.isfinite(loss)


def test_model_initialization_is_reproducible():
    config = ModelConfig(d_model=16, n_heads=2, n_layers=1, max_seq_len=16)
    left = build_model(config, seed=99)
    right = build_model(config, seed=99)
    assert all(torch.equal(left.state_dict()[key], right.state_dict()[key]) for key in left.state_dict())


def test_causal_attention_does_not_read_future_tokens():
    model = build_model(ModelConfig(d_model=16, n_heads=2, n_layers=1, max_seq_len=16), seed=5)
    model.eval()
    prefix = torch.tensor([[10, 11, 12, 13]], dtype=torch.long)
    changed_future = torch.tensor([[10, 11, 12, 99]], dtype=torch.long)
    with torch.no_grad():
        first_logits, _ = model(prefix)
        second_logits, _ = model(changed_future)
    assert torch.allclose(first_logits[:, :3], second_logits[:, :3], atol=1e-6)


def test_synthetic_smoke_training_reduces_loss():
    result = run_synthetic_smoke_test(seed=12, steps=35)
    assert result.steps_completed == 35
    assert result.final_loss < result.initial_loss


def test_checkpoint_round_trip_restores_weights_and_metadata(tmp_path):
    config = ModelConfig(d_model=16, n_heads=2, n_layers=1, max_seq_len=16)
    model = build_model(config, seed=8)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    path = save_checkpoint(tmp_path / "tiny.pt", model, optimizer=optimizer, step=23, seed=8)
    restored = build_model(config, seed=100)
    restored_optimizer = torch.optim.AdamW(restored.parameters(), lr=1e-3)
    metadata = load_checkpoint(path, restored, optimizer=restored_optimizer)
    assert metadata == {"step": 23, "seed": 8}
    assert all(torch.equal(model.state_dict()[key], restored.state_dict()[key]) for key in model.state_dict())


def test_training_rejects_too_short_corpus():
    model = build_model(ModelConfig(d_model=16, n_heads=2, n_layers=1, max_seq_len=16))
    with pytest.raises(ValueError, match="too short"):
        train_model(model, ["tiny"], TrainingConfig(steps=1, sequence_length=8))


def test_compute_inspection_has_low_resource_guidance():
    result = inspect_compute()
    assert result["cpu_count"] >= 1
    assert result["recommended_model"]["d_model"] in {32, 64}


def test_training_can_resume_model_and_optimizer_state(tmp_path):
    config = ModelConfig(d_model=16, n_heads=2, n_layers=1, max_seq_len=16)
    text = "resume this tiny sequence مرحبا " * 30
    first_model = build_model(config, seed=22)
    first_optimizer = torch.optim.AdamW(first_model.parameters(), lr=1e-3)
    first_result = train_model(
        first_model, [text],
        TrainingConfig(steps=2, sequence_length=12, batch_size=2, seed=3),
        optimizer=first_optimizer,
    )
    checkpoint = save_checkpoint(
        tmp_path / "resume.pt", first_model, optimizer=first_optimizer,
        step=first_result.global_step, seed=22,
    )
    resumed_model = build_model(config, seed=999)
    resumed_optimizer = torch.optim.AdamW(resumed_model.parameters(), lr=1e-3)
    resumed_result = train_model(
        resumed_model, [text],
        TrainingConfig(steps=2, sequence_length=12, batch_size=2, seed=3),
        optimizer=resumed_optimizer, resume_from=checkpoint,
    )
    assert resumed_result.global_step == 4
