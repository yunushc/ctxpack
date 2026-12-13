from ctxpack.core.scanner import scan_project


def test_scanner_finds_python_files(tmp_path):
    (tmp_path / "main.py").write_text("print('hello')", encoding="utf-8")

    files = scan_project(tmp_path)

    assert len(files) == 1
    assert files[0].path == "main.py"


def test_scanner_ignores_venv(tmp_path):
    venv = tmp_path / ".venv"
    venv.mkdir()
    (venv / "hidden.py").write_text("secret", encoding="utf-8")

    files = scan_project(tmp_path)

    assert len(files) == 0


def test_scanner_ignores_env_files(tmp_path):
    (tmp_path / ".env").write_text("API_KEY=123", encoding="utf-8")
    (tmp_path / "main.py").write_text("print('hello')", encoding="utf-8")

    files = scan_project(tmp_path)

    assert len(files) == 1
    assert files[0].path == "main.py"


def test_scanner_respects_gitignore(tmp_path):
    (tmp_path / ".gitignore").write_text("ignored.py\n", encoding="utf-8")
    (tmp_path / "ignored.py").write_text("ignored", encoding="utf-8")
    (tmp_path / "main.py").write_text("visible", encoding="utf-8")

    files = scan_project(tmp_path)

    assert len(files) == 1
    assert files[0].path == "main.py"


def test_scanner_ignores_large_files(tmp_path):
    (tmp_path / "large.py").write_text("x" * 100, encoding="utf-8")

    files = scan_project(tmp_path, max_file_size=50)

    assert len(files) == 0
