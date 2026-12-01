"""A reversible UTF-8 byte tokenizer with three reserved special tokens."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ByteTokenizer:
    """Encode Unicode text as UTF-8 bytes without a learned vocabulary."""

    pad_token_id: int = 256
    bos_token_id: int = 257
    eos_token_id: int = 258
    vocab_size: int = 259

    def encode(self, text: str, *, add_bos: bool = False, add_eos: bool = False) -> list[int]:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        tokens = list(text.encode("utf-8"))
        if add_bos:
            tokens.insert(0, self.bos_token_id)
        if add_eos:
            tokens.append(self.eos_token_id)
        return tokens

    def decode(self, token_ids: list[int] | tuple[int, ...], *, skip_special_tokens: bool = True) -> str:
        raw = bytearray()
        special = {
            self.pad_token_id: "<pad>",
            self.bos_token_id: "<bos>",
            self.eos_token_id: "<eos>",
        }
        for token in token_ids:
            if not isinstance(token, int) or isinstance(token, bool):
                raise TypeError("token IDs must be integers")
            if 0 <= token <= 255:
                raw.append(token)
            elif token in special:
                if not skip_special_tokens:
                    raw.extend(special[token].encode("ascii"))
            else:
                raise ValueError(f"token ID out of range: {token}")
        return raw.decode("utf-8", errors="replace")
