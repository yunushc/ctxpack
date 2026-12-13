import pytest

from ctxpack.tokenizers.estimator import (
    estimate_file_tokens,
    estimate_tokens,
)


def test_empty_text_returns_zero():
    assert estimate_tokens("") == 0


def test_short_text_returns_positive_estimate():
    assert estimate_tokens("Hello world") == 3


def test_longer_text_has_higher_estimate():
    short = estimate_tokens("Hello")
    long = estimate_tokens("Hello world, this is a longer text.")

    assert long > short


def test_unicode_text_does_not_raise_error():
    result = estimate_tokens("Merhaba d?nya! T?rk?e karakterler: ?, ?, ?.")

    assert result > 0


def test_code_text_can_be_estimated():
    code = "def login():\n    return True"

    assert estimate_tokens(code) > 0


def test_custom_character_ratio():
    assert estimate_tokens("12345678", chars_per_token=2) == 4


def test_invalid_character_ratio_raises_error():
    with pytest.raises(ValueError):
        estimate_tokens("Hello", chars_per_token=0)


def test_file_token_estimation(tmp_path):
    file_path = tmp_path / "example.py"
    file_path.write_text("print('Hello world')", encoding="utf-8")

    assert estimate_file_tokens(file_path) > 0
