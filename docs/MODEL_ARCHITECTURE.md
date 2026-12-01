# MOHSEN Model Lab — architecture and capability boundary

## Status

This is an experimental, randomly initialized research prototype. It is not a pretrained model, not a generally capable assistant, and not connected to the Core chat endpoint. Passing the synthetic smoke test proves only that the implementation can execute a forward/backward pass and overfit a tiny repeated string.

## Tokenization

ByteTokenizer maps UTF-8 bytes directly to IDs 0..255; PAD=256, BOS=257, and EOS=258 are reserved. The vocabulary size is 259. No learned vocabulary, external tokenizer package, Unicode normalization, or language-specific pre-tokenization is used. This preserves Arabic and English text reversibly, including punctuation and emoji, but byte sequences are longer than subword-tokenized sequences and are inefficient for real language modeling.

## Model

TinyDecoderLM is a causal decoder-only Transformer built from PyTorch modules:

- token and learned positional embeddings;
- pre-normalized causal multi-head self-attention blocks;
- GELU feed-forward layers and residual connections;
- tied token-embedding/output-projection weights;
- next-token cross-entropy objective.

All weights are initialized by PyTorch from a reproducible seed. There are no pretrained parameters or external model calls. ModelConfig validates dimensions and sequence limits.

## Suggested low-memory profile

For a machine with roughly 4 GB system RAM and an older dual-core/four-thread CPU, begin with d_model=32, n_heads=2, n_layers=1, sequence length 32–64, and batch size 1. The runtime capability probe reports available memory and a conservative profile without importing PyTorch. Actual memory use also depends on the operating system and other running programs.

This profile is for correctness checks and tiny experiments. It is not a path to training a useful general-purpose model on that machine. Meaningful multilingual pretraining requires a carefully curated, sufficiently large owner-provided corpus and substantial compute, normally a GPU or an explicitly approved remote worker.

## Separation from Core

The model/training modules are separate from Core runtime imports. Core/Admin installation does not install PyTorch. Training is an optional dependency extra and the model is not silently activated in assistant responses. A future Core integration must be proposed separately, with explicit model-readiness and resource checks.

## Checkpoints

Checkpoints contain model configuration, model tensors, optional optimizer state, step, seed, and tokenizer format metadata. They are written atomically. Loading uses PyTorch weights_only=True and validates the configuration. Only load checkpoints produced by this project and stored in a location you trust. Checkpoints and datasets are runtime artifacts and must never be committed or uploaded automatically.
