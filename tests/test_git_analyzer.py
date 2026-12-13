import shutil
import subprocess

import pytest

from ctxpack.analyzers.git_analyzer import analyze_git_history
from ctxpack.core.scanner import ScannedFile

pytestmark = pytest.mark.skipif(
    shutil.which("git") is None,
    reason="Git is not installed.",
)


def run_git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
    )


def create_repository(tmp_path):
    run_git(tmp_path, "init")
    run_git(tmp_path, "config", "user.name", "ctxpack test")
    run_git(tmp_path, "config", "user.email", "test@example.com")
    return tmp_path


def commit_file(root, filename, content):
    (root / filename).write_text(content, encoding="utf-8")
    run_git(root, "add", filename)
    run_git(root, "commit", "-m", f"Update {filename}")


def test_scores_files_by_commit_frequency(tmp_path):
    create_repository(tmp_path)

    commit_file(tmp_path, "auth.py", "version = 1")
    commit_file(tmp_path, "database.py", "version = 1")
    commit_file(tmp_path, "auth.py", "version = 2")

    files = [
        ScannedFile("auth.py", 20),
        ScannedFile("database.py", 20),
    ]

    scores = analyze_git_history(tmp_path, files)

    assert scores["auth.py"] == 100.0
    assert scores["database.py"] == 50.0


def test_returns_zero_scores_outside_git_repository(tmp_path):
    (tmp_path / "main.py").write_text("print('hello')", encoding="utf-8")

    files = [ScannedFile("main.py", 20)]

    scores = analyze_git_history(tmp_path, files)

    assert scores == {"main.py": 0.0}


def test_returns_zero_for_files_without_commits(tmp_path):
    create_repository(tmp_path)

    (tmp_path / "untracked.py").write_text(
        "print('hello')",
        encoding="utf-8",
    )

    files = [ScannedFile("untracked.py", 20)]

    scores = analyze_git_history(tmp_path, files)

    assert scores == {"untracked.py": 0.0}


def test_supports_project_inside_git_repository(tmp_path):
    create_repository(tmp_path)

    project = tmp_path / "project"
    project.mkdir()

    commit_file(tmp_path, "project/main.py", "version = 1")
    commit_file(tmp_path, "project/main.py", "version = 2")

    files = [ScannedFile("main.py", 20)]

    scores = analyze_git_history(project, files)

    assert scores["main.py"] == 100.0
