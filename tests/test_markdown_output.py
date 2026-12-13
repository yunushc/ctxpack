import pytest

from ctxpack.core.optimizer import (
    SelectedFile,
    SelectionResult,
    SkippedFile,
)
from ctxpack.output.markdown import render_markdown


def make_selection():
    return SelectionResult(
        selected_files=[
            SelectedFile(
                path="src/main.py",
                estimated_tokens=10,
                relevance_score=95.5,
            )
        ],
        skipped_files=[
            SkippedFile(
                path="tests/large_test.py",
                estimated_tokens=500,
                reason="Exceeds remaining token budget",
            )
        ],
        total_tokens=10,
        max_tokens=100,
        reserved_tokens=10,
    )


def test_renders_task_and_budget(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text(
        "print('Hello')",
        encoding="utf-8",
    )

    result = render_markdown("Fix login bug", make_selection(), tmp_path)

    assert "# ctxpack Context Package" in result
    assert "Fix login bug" in result
    assert "Maximum budget: 100" in result
    assert "Estimated file tokens: 10" in result


def test_renders_file_content(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text(
        "def login():\n    return True",
        encoding="utf-8",
    )

    result = render_markdown("Test task", make_selection(), tmp_path)

    assert "### `src/main.py`" in result
    assert "def login():" in result
    assert "return True" in result


def test_renders_skipped_files(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text(
        "print('Hello')",
        encoding="utf-8",
    )

    result = render_markdown("Test task", make_selection(), tmp_path)

    assert "## Skipped Files" in result
    assert "tests/large_test.py" in result
    assert "Exceeds remaining token budget" in result


def test_handles_empty_selection(tmp_path):
    selection = SelectionResult(
        selected_files=[],
        skipped_files=[],
        total_tokens=0,
        max_tokens=100,
        reserved_tokens=0,
    )

    result = render_markdown("Explore project", selection, tmp_path)

    assert "No files were selected." in result
    assert "No files were skipped." in result


def test_uses_safe_code_fence_for_backticks(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text(
        "value = ```python",
        encoding="utf-8",
    )

    result = render_markdown("Test task", make_selection(), tmp_path)

    assert "````" in result


def test_rejects_path_outside_project(tmp_path):
    selection = SelectionResult(
        selected_files=[
            SelectedFile(
                path="../outside.py",
                estimated_tokens=10,
                relevance_score=100,
            )
        ],
        skipped_files=[],
        total_tokens=10,
        max_tokens=100,
        reserved_tokens=0,
    )

    with pytest.raises(ValueError):
        render_markdown("Test task", selection, tmp_path)
