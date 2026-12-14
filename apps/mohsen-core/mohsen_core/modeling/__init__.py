"""Randomly initialized, experimental MOHSEN language-model components."""

from .tokenizer import ByteTokenizer

__all__ = [
    "ByteTokenizer",
    "ModelConfig",
    "TinyDecoderLM",
    "build_model",
    "generate_text",
    "load_generation_checkpoint",
    "sample_next_token",
]


def __getattr__(name: str):
    if name in {"ModelConfig", "TinyDecoderLM", "build_model"}:
        from . import transformer
        return getattr(transformer, name)
    if name in {"generate_text", "load_generation_checkpoint", "sample_next_token"}:
        from . import generation
        return getattr(generation, name)
    raise AttributeError(name)
