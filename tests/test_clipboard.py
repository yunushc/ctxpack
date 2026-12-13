import pyperclip
import pytest

from ctxpack.output.clipboard import copy_to_clipboard


def test_copy_to_clipboard(monkeypatch):
    copied = {}

    def fake_copy(content):
        copied["content"] = content

    monkeypatch.setattr(pyperclip, "copy", fake_copy)

    copy_to_clipboard("Hello ctxpack")

    assert copied["content"] == "Hello ctxpack"


def test_copy_to_clipboard_raises_clear_error(monkeypatch):
    def fake_copy(content):
        raise pyperclip.PyperclipException("Clipboard unavailable")

    monkeypatch.setattr(pyperclip, "copy", fake_copy)

    with pytest.raises(RuntimeError, match="Clipboard is unavailable"):
        copy_to_clipboard("Hello ctxpack")
