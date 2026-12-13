from math import ceil
from pathlib import Path

DEFAULT_CHARS_PER_TOKEN = 4.0


def estimate_tokens(
    text: str,
    chars_per_token: float = DEFAULT_CHARS_PER_TOKEN,
) -> int:
    """Estimate token count using a simple character-based heuristic.

    This is an approximation, not an exact model tokenizer.
    """
    if chars_per_token <= 0:
        raise ValueError("chars_per_token must be greater than zero")

    if not text:
        return 0

    return ceil(len(text) / chars_per_token)


def estimate_file_tokens(
    path: str | Path,
    chars_per_token: float = DEFAULT_CHARS_PER_TOKEN,
) -> int:
    """Estimate the token count of a UTF-8 text file."""
    file_path = Path(path)
    text = file_path.read_text(encoding="utf-8", errors="replace")

    return estimate_tokens(text, chars_per_token)
