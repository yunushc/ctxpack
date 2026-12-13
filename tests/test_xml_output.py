import xml.etree.ElementTree as ET

import pytest

from ctxpack.core.optimizer import (
    SelectedFile,
    SelectionResult,
    SkippedFile,
)
from ctxpack.output.xml import render_xml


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

    result = render_xml("Fix login bug", make_selection(), tmp_path)
    root = ET.fromstring(result)

    assert root.findtext("task") == "Fix login bug"
    assert root.findtext("token_budget/maximum") == "100"
    assert root.findtext("token_budget/estimated_usage") == "10"


def test_renders_file_content(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text(
        "def login():\n    return True",
        encoding="utf-8",
    )

    result = render_xml("Test task", make_selection(), tmp_path)
    root = ET.fromstring(result)

    file_element = root.find("./selected_files/file")

    assert file_element is not None
    assert file_element.get("path") == "src/main.py"
    assert "def login():" in file_element.findtext("content")


def test_escapes_xml_special_characters(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text(
        "if a < b and x > 0:\n    value = 'A & B'",
        encoding="utf-8",
    )

    result = render_xml("Test <XML> & escaping", make_selection(), tmp_path)
    root = ET.fromstring(result)

    assert root.findtext("task") == "Test <XML> & escaping"
    content = root.findtext("./selected_files/file/content")

    assert "a < b" in content
    assert "x > 0" in content
    assert "A & B" in content


def test_renders_skipped_files(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text(
        "print('Hello')",
        encoding="utf-8",
    )

    result = render_xml("Test task", make_selection(), tmp_path)
    root = ET.fromstring(result)

    skipped = root.find("./skipped_files/file")

    assert skipped is not None
    assert skipped.get("path") == "tests/large_test.py"
    assert skipped.get("reason") == "Exceeds remaining token budget"


def test_handles_empty_selection(tmp_path):
    selection = SelectionResult(
        selected_files=[],
        skipped_files=[],
        total_tokens=0,
        max_tokens=100,
        reserved_tokens=0,
    )

    result = render_xml("Explore project", selection, tmp_path)
    root = ET.fromstring(result)

    assert len(root.findall("./selected_files/file")) == 0
    assert len(root.findall("./skipped_files/file")) == 0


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
        render_xml("Test task", selection, tmp_path)
