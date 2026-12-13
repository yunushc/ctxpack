import pytest

from ctxpack.core.optimizer import select_files
from ctxpack.core.relevance import ScoredFile


def make_scored_file(path: str, score: float) -> ScoredFile:
    return ScoredFile(
        path=path,
        size=0,
        task_score=score,
        dependency_score=0,
        git_score=0,
        file_type_score=0,
        centrality_score=0,
        total_score=score,
    )


def test_selects_files_within_budget(tmp_path):
    (tmp_path / "first.py").write_text("a" * 20, encoding="utf-8")
    (tmp_path / "second.py").write_text("b" * 20, encoding="utf-8")

    files = [
        make_scored_file("first.py", 100),
        make_scored_file("second.py", 80),
    ]

    result = select_files(tmp_path, files, max_tokens=10)

    assert len(result.selected_files) == 2
    assert result.total_tokens == 10
    assert result.remaining_tokens == 0


def test_skips_large_file_and_continues(tmp_path):
    (tmp_path / "large.py").write_text("a" * 80, encoding="utf-8")
    (tmp_path / "small.py").write_text("b" * 20, encoding="utf-8")

    files = [
        make_scored_file("large.py", 100),
        make_scored_file("small.py", 80),
    ]

    result = select_files(tmp_path, files, max_tokens=10)

    assert [item.path for item in result.selected_files] == ["small.py"]
    assert result.skipped_files[0].path == "large.py"


def test_selects_by_relevance_score(tmp_path):
    (tmp_path / "low.py").write_text("a" * 20, encoding="utf-8")
    (tmp_path / "high.py").write_text("b" * 20, encoding="utf-8")

    files = [
        make_scored_file("low.py", 20),
        make_scored_file("high.py", 90),
    ]

    result = select_files(tmp_path, files, max_tokens=5)

    assert result.selected_files[0].path == "high.py"


def test_reserves_tokens(tmp_path):
    (tmp_path / "example.py").write_text("a" * 20, encoding="utf-8")

    files = [make_scored_file("example.py", 100)]

    result = select_files(
        tmp_path,
        files,
        max_tokens=10,
        reserved_tokens=5,
    )

    assert result.total_tokens == 5
    assert result.remaining_tokens == 0


def test_rejects_invalid_token_budget(tmp_path):
    with pytest.raises(ValueError):
        select_files(tmp_path, [], max_tokens=0)


def test_rejects_negative_reserved_tokens(tmp_path):
    with pytest.raises(ValueError):
        select_files(
            tmp_path,
            [],
            max_tokens=100,
            reserved_tokens=-1,
        )


def test_rejects_path_outside_project(tmp_path):
    files = [make_scored_file("../outside.py", 100)]

    with pytest.raises(ValueError):
        select_files(tmp_path, files, max_tokens=100)


def test_missing_file_is_skipped(tmp_path):
    files = [make_scored_file("missing.py", 100)]

    result = select_files(tmp_path, files, max_tokens=100)

    assert len(result.selected_files) == 0
    assert len(result.skipped_files) == 1


def test_selected_file_has_explanation(tmp_path):
    (tmp_path / "auth.py").write_text(
        "def authenticate(): pass",
        encoding="utf-8",
    )

    result = select_files(
        tmp_path,
        [make_scored_file("auth.py", 90)],
        max_tokens=100,
    )

    selected = result.selected_files[0]

    assert selected.reason
    assert "Task relevance" in selected.reason


def test_skips_file_below_minimum_relevance(tmp_path):
    (tmp_path / "unrelated.py").write_text(
        "print('hello')",
        encoding="utf-8",
    )

    result = select_files(
        tmp_path,
        [make_scored_file("unrelated.py", 10)],
        max_tokens=100,
        min_relevance_score=20,
    )

    assert len(result.selected_files) == 0
    assert len(result.skipped_files) == 1
    assert "Below minimum relevance threshold" in result.skipped_files[0].reason
