"""Randomly initialized, experimental MOHSEN language-model components."""

from .tokenizer import ByteTokenizer

__all__ = ["ByteTokenizer", "ModelConfig", "TinyDecoderLM", "build_model"]


def __getattr__(name: str):
    if name in {"ModelConfig", "TinyDecoderLM", "build_model"}:
        from . import transformer
        return getattr(transformer, name)
    raise AttributeError(name)
