from ctxpack.analyzers.dependency_graph import build_dependency_graph


def test_detects_local_import(tmp_path):
    services = tmp_path / "src" / "services"
    services.mkdir(parents=True)

    (services / "__init__.py").write_text("", encoding="utf-8")
    (services / "auth.py").write_text("def login(): pass", encoding="utf-8")
    (tmp_path / "src" / "main.py").write_text(
        "from services.auth import login",
        encoding="utf-8",
    )

    graph = build_dependency_graph(tmp_path)

    assert ("src/main.py", "src/services/auth.py") in graph.edges


def test_detects_ctxpack_src_layout_import(tmp_path):
    package = tmp_path / "src" / "ctxpack"
    package.mkdir(parents=True)

    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "cli.py").write_text("app = None", encoding="utf-8")
    (package / "__main__.py").write_text(
        "from ctxpack.cli import app",
        encoding="utf-8",
    )

    graph = build_dependency_graph(tmp_path)

    assert ("src/ctxpack/__main__.py", "src/ctxpack/cli.py") in graph.edges


def test_detects_multiple_dependencies(tmp_path):
    services = tmp_path / "services"
    database = tmp_path / "database"
    services.mkdir()
    database.mkdir()

    (services / "auth.py").write_text("def login(): pass", encoding="utf-8")
    (database / "connection.py").write_text("def connect(): pass", encoding="utf-8")
    (tmp_path / "main.py").write_text(
        "from services.auth import login\nfrom database.connection import connect\n",
        encoding="utf-8",
    )

    graph = build_dependency_graph(tmp_path)

    assert len(graph.edges) == 2


def test_classifies_standard_library_and_external_imports(tmp_path):
    (tmp_path / "main.py").write_text(
        "import os\nimport requests\n",
        encoding="utf-8",
    )

    graph = build_dependency_graph(tmp_path)

    assert len(graph.standard_library_imports) == 1
    assert graph.standard_library_imports[0].imported_module == "os"
    assert len(graph.external_imports) == 1
    assert graph.external_imports[0].imported_module == "requests"
    assert graph.unresolved_imports == []


def test_ignores_virtual_environment(tmp_path):
    venv = tmp_path / ".venv"
    venv.mkdir()

    (venv / "hidden.py").write_text("import os", encoding="utf-8")
    (tmp_path / "main.py").write_text("print('hello')", encoding="utf-8")

    graph = build_dependency_graph(tmp_path)

    assert graph.files == ["main.py"]
