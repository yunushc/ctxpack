import pyperclip


def copy_to_clipboard(content: str) -> None:
    """Copy generated context package text to the system clipboard."""
    try:
        pyperclip.copy(content)
    except pyperclip.PyperclipException as error:
        raise RuntimeError(
            "Clipboard is unavailable. Check your operating system clipboard support."
        ) from error
