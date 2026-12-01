"""Small decoder-only Transformer; all parameters are randomly initialized."""

from __future__ import annotations

from dataclasses import asdict, dataclass

try:
    import torch
    from torch import nn
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "MOHSEN model components require the optional training extra. "
        "Install with: pip install -e '.[training]'"
    ) from exc


@dataclass(frozen=True)
class ModelConfig:
    vocab_size: int = 259
    d_model: int = 64
    n_heads: int = 4
    n_layers: int = 2
    max_seq_len: int = 128
    dropout: float = 0.0
    ff_multiplier: int = 4

    def __post_init__(self) -> None:
        if self.vocab_size < 259:
            raise ValueError("vocab_size must include 256 byte IDs and 3 special tokens")
        if self.d_model <= 0 or self.n_heads <= 0 or self.n_layers <= 0:
            raise ValueError("model dimensions and layer counts must be positive")
        if self.d_model % self.n_heads:
            raise ValueError("d_model must be divisible by n_heads")
        if self.max_seq_len <= 1 or self.ff_multiplier <= 0:
            raise ValueError("max_seq_len must exceed 1 and ff_multiplier must be positive")
        if not 0.0 <= self.dropout < 1.0:
            raise ValueError("dropout must be in [0, 1)")

    def to_dict(self) -> dict[str, int | float]:
        return asdict(self)


class DecoderBlock(nn.Module):
    def __init__(self, config: ModelConfig) -> None:
        super().__init__()
        self.norm_attn = nn.LayerNorm(config.d_model)
        self.attention = nn.MultiheadAttention(
            config.d_model, config.n_heads, dropout=config.dropout, batch_first=True
        )
        self.norm_mlp = nn.LayerNorm(config.d_model)
        hidden = config.d_model * config.ff_multiplier
        self.mlp = nn.Sequential(
            nn.Linear(config.d_model, hidden),
            nn.GELU(),
            nn.Linear(hidden, config.d_model),
            nn.Dropout(config.dropout),
        )

    def forward(self, hidden_states: torch.Tensor) -> torch.Tensor:
        length = hidden_states.shape[1]
        causal_mask = torch.triu(
            torch.ones(length, length, dtype=torch.bool, device=hidden_states.device),
            diagonal=1,
        )
        normalized = self.norm_attn(hidden_states)
        attended, _ = self.attention(
            normalized, normalized, normalized, attn_mask=causal_mask, need_weights=False
        )
        hidden_states = hidden_states + attended
        return hidden_states + self.mlp(self.norm_mlp(hidden_states))


class TinyDecoderLM(nn.Module):
    """A compact causal language model intended for research and smoke tests."""

    def __init__(self, config: ModelConfig) -> None:
        super().__init__()
        self.config = config
        self.token_embedding = nn.Embedding(config.vocab_size, config.d_model)
        self.position_embedding = nn.Embedding(config.max_seq_len, config.d_model)
        self.blocks = nn.ModuleList(DecoderBlock(config) for _ in range(config.n_layers))
        self.final_norm = nn.LayerNorm(config.d_model)
        self.lm_head = nn.Linear(config.d_model, config.vocab_size, bias=False)
        self.lm_head.weight = self.token_embedding.weight
        self.dropout = nn.Dropout(config.dropout)

    def forward(
        self, input_ids: torch.Tensor, targets: torch.Tensor | None = None
    ) -> tuple[torch.Tensor, torch.Tensor | None]:
        if input_ids.ndim != 2:
            raise ValueError("input_ids must have shape [batch, sequence]")
        batch_size, length = input_ids.shape
        if length == 0 or length > self.config.max_seq_len:
            raise ValueError("sequence length is outside the configured range")
        if input_ids.dtype != torch.long:
            raise TypeError("input_ids must use torch.long token IDs")
        positions = torch.arange(length, device=input_ids.device).unsqueeze(0)
        hidden_states = self.dropout(
            self.token_embedding(input_ids) + self.position_embedding(positions)
        )
        for block in self.blocks:
            hidden_states = block(hidden_states)
        logits = self.lm_head(self.final_norm(hidden_states))
        loss = None
        if targets is not None:
            if targets.shape != (batch_size, length):
                raise ValueError("targets must match input_ids shape")
            loss = nn.functional.cross_entropy(
                logits.reshape(-1, logits.shape[-1]), targets.reshape(-1)
            )
        return logits, loss


def build_model(config: ModelConfig | None = None, *, seed: int = 1337) -> TinyDecoderLM:
    """Create a model with deterministic initial weights for the same seed."""
    if seed < 0:
        raise ValueError("seed must be non-negative")
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    return TinyDecoderLM(config or ModelConfig())
