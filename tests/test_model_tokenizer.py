import pytest

from mohsen_core.modeling.tokenizer import ByteTokenizer


def test_byte_tokenizer_round_trips_arabic_english_and_emoji():
    tokenizer = ByteTokenizer()
    text = "MOHSEN AI — محسن يتعلم العربية والإنجليزية 🌍"
    assert tokenizer.decode(tokenizer.encode(text)) == text


def test_special_tokens_are_separate_from_utf8_bytes():
    tokenizer = ByteTokenizer()
    ids = tokenizer.encode("Hi", add_bos=True, add_eos=True)
    assert ids == [tokenizer.bos_token_id, 72, 105, tokenizer.eos_token_id]
    assert tokenizer.decode(ids) == "Hi"
    assert tokenizer.decode(ids, skip_special_tokens=False) == "<bos>Hi<eos>"


def test_invalid_token_id_is_rejected():
    with pytest.raises(ValueError):
        ByteTokenizer().decode([259])
