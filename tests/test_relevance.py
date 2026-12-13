from ctxpack.analyzers.dependency_graph import DependencyGraph
from ctxpack.core.relevance import score_files
from ctxpack.core.scanner import ScannedFile


def test_task_relevant_file_gets_higher_score(tmp_path):
    (tmp_path / "auth.py").write_text(
        "def authenticate_user():\n    pass\n",
        encoding="utf-8",
    )
    (tmp_path / "notes.md").write_text(
        "General project notes.",
        encoding="utf-8",
    )

    files = [
        ScannedFile("auth.py", 50),
        ScannedFile("notes.md", 30),
    ]
    graph = DependencyGraph([], [], [], [], [])

    results = score_files(
        tmp_path,
        files,
        "authentication user",
        graph,
    )

    assert results[0].path == "auth.py"
    assert results[0].task_score > results[1].task_score


def test_related_dependency_gets_dependency_score(tmp_path):
    (tmp_path / "auth.py").write_text(
        "def authentication(): pass",
        encoding="utf-8",
    )
    (tmp_path / "database.py").write_text(
        "def connect(): pass",
        encoding="utf-8",
    )

    files = [
        ScannedFile("auth.py", 40),
        ScannedFile("database.py", 40),
    ]
    graph = DependencyGraph(
        files=["auth.py", "database.py"],
        edges=[("auth.py", "database.py")],
        unresolved_imports=[],
        standard_library_imports=[],
        external_imports=[],
    )

    results = score_files(
        tmp_path,
        files,
        "authentication",
        graph,
    )

    database_result = next(item for item in results if item.path == "database.py")
    assert database_result.dependency_score == 100.0


def test_results_are_sorted_by_total_score(tmp_path):
    (tmp_path / "auth.py").write_text(
        "authentication login user",
        encoding="utf-8",
    )
    (tmp_path / "readme.md").write_text(
        "General documentation",
        encoding="utf-8",
    )

    files = [
        ScannedFile("readme.md", 30),
        ScannedFile("auth.py", 40),
    ]
    graph = DependencyGraph([], [], [], [], [])

    results = score_files(tmp_path, files, "authentication login", graph)

    assert results[0].total_score >= results[1].total_score


def test_empty_task_does_not_crash(tmp_path):
    (tmp_path / "main.py").write_text("print('hello')", encoding="utf-8")

    files = [ScannedFile("main.py", 20)]
    graph = DependencyGraph([], [], [], [], [])

    results = score_files(tmp_path, files, "", graph)

    assert len(results) == 1
    assert results[0].task_score == 0.0
