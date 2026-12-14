# ruff: noqa: E402  # optional PyTorch is checked before model imports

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
    assert metadata == {
        "step": 23,
        "seed": 8,
        "format_version": 2,
        "rng_state_restored": False,
    }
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
    assert resumed_result.rng_state_restored is False



def test_training_reports_separate_held_out_validation_loss():
    config = ModelConfig(d_model=16, n_heads=2, n_layers=1, max_seq_len=16)
    model = build_model(config, seed=15)
    training_records = ["training sample alpha " * 8, "training sample beta " * 8]
    validation_records = ["held out validation phrase " * 8]
    result = train_model(
        model,
        training_records,
        TrainingConfig(steps=2, sequence_length=12, batch_size=1, seed=19),
        validation_records=validation_records,
    )
    assert result.validation_initial_loss is not None
    assert result.validation_final_loss is not None
    assert result.validation_initial_loss >= 0
    assert result.validation_final_loss >= 0
    assert result.rng_state_restored is None


def test_checkpoint_resume_restores_rng_for_exact_cpu_continuation(tmp_path):
    config = ModelConfig(
        d_model=16, n_heads=2, n_layers=1, max_seq_len=16, dropout=0.2
    )
    training_config = TrainingConfig(
        steps=4, sequence_length=12, batch_size=2, seed=31, learning_rate=1e-3
    )
    corpus = ["deterministic resume corpus مرحبا " * 20]

    full_model = build_model(config, seed=22)
    full_optimizer = torch.optim.AdamW(full_model.parameters(), lr=1e-3)
    full_generator = torch.Generator(device="cpu").manual_seed(31)
    train_model(
        full_model, corpus, training_config,
        optimizer=full_optimizer, generator=full_generator,
    )

    partial_model = build_model(config, seed=22)
    partial_optimizer = torch.optim.AdamW(partial_model.parameters(), lr=1e-3)
    partial_generator = torch.Generator(device="cpu").manual_seed(31)
    train_model(
        partial_model,
        corpus,
        TrainingConfig(steps=2, sequence_length=12, batch_size=2, seed=31, learning_rate=1e-3),
        optimizer=partial_optimizer,
        generator=partial_generator,
    )
    checkpoint = save_checkpoint(
        tmp_path / "deterministic.pt",
        partial_model,
        optimizer=partial_optimizer,
        step=2,
        seed=31,
        generator=partial_generator,
    )

    resumed_model = build_model(config, seed=22)
    resumed_optimizer = torch.optim.AdamW(resumed_model.parameters(), lr=1e-3)
    resumed_generator = torch.Generator(device="cpu").manual_seed(999)
    resumed_result = train_model(
        resumed_model,
        corpus,
        TrainingConfig(steps=2, sequence_length=12, batch_size=2, seed=31, learning_rate=1e-3),
        optimizer=resumed_optimizer,
        resume_from=checkpoint,
        generator=resumed_generator,
    )
    assert resumed_result.global_step == 4
    assert resumed_result.rng_state_restored is True
    assert all(
        torch.equal(full_model.state_dict()[key], resumed_model.state_dict()[key])
        for key in full_model.state_dict()
    )



def test_legacy_checkpoint_remains_loadable_without_rng_replay(tmp_path):
    from mohsen_core.modeling.tokenizer import ByteTokenizer

    config = ModelConfig(d_model=16, n_heads=2, n_layers=1, max_seq_len=16)
    original = build_model(config, seed=52)
    checkpoint = tmp_path / "legacy-v1.pt"
    torch.save(
        {
            "format_version": 1,
            "model_config": config.to_dict(),
            "model_state": original.state_dict(),
            "optimizer_state": None,
            "step": 7,
            "seed": 52,
            "tokenizer": {
                "kind": "utf8-byte",
                "vocab_size": ByteTokenizer().vocab_size,
            },
        },
        checkpoint,
    )
    restored = build_model(config, seed=100)
    metadata = load_checkpoint(checkpoint, restored)
    assert metadata == {
        "step": 7,
        "seed": 52,
        "format_version": 1,
        "rng_state_restored": False,
    }
    assert all(
        torch.equal(original.state_dict()[key], restored.state_dict()[key])
        for key in original.state_dict()
    )
