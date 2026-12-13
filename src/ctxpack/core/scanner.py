from dataclasses import dataclass
from pathlib import Path

import pathspec

DEFAULT_IGNORES = [
    ".git/",
    ".pytest_cache/",
    "*.egg-info/",
    ".ruff_cache/",
    ".venv/",
    "venv/",
    "__pycache__/",
    "node_modules/",
    "dist/",
    "build/",
    ".idea/",
    ".vscode/",
]

SUPPORTED_EXTENSIONS = {
    ".py",
    ".js",
    ".ts",
    ".jsx",
    ".tsx",
    ".java",
    ".cs",
    ".html",
    ".css",
    ".sql",
    ".json",
    ".toml",
    ".yaml",
    ".yml",
    ".xml",
    ".md",
    ".txt",
    ".sh",
    ".ps1",
    ".bat",
    ".ini",
    ".cfg",
    ".rst",
}

SECRET_NAMES = {
    ".env",
    ".env.local",
    "id_rsa",
    "id_ed25519",
    "credentials",
    "secrets.json",
}

SECRET_EXTENSIONS = {
    ".pem",
    ".key",
    ".p12",
    ".pfx",
}


@dataclass
class ScannedFile:
    path: str
    size: int


def is_sensitive_file(file_path: Path) -> bool:
    name = file_path.name.lower()

    return (
        name in SECRET_NAMES
        or name.startswith(".env.")
        or file_path.suffix.lower() in SECRET_EXTENSIONS
    )


def is_binary_file(file_path: Path) -> bool:
    try:
        with file_path.open("rb") as file:
            return b"\0" in file.read(8192)
    except OSError:
        return True


def scan_project(
    root: Path,
    max_file_size: int = 1_000_000,
) -> list[ScannedFile]:

    root = root.resolve()

    if not root.is_dir():
        raise ValueError("Project path must be a directory.")

    patterns = list(DEFAULT_IGNORES)
    gitignore = root / ".gitignore"

    if gitignore.is_file():
        try:
            patterns.extend(gitignore.read_text(encoding="utf-8").splitlines())
        except (OSError, UnicodeError):
            pass

    spec = pathspec.GitIgnoreSpec.from_lines(patterns)
    results = []

    for file_path in root.rglob("*"):
        try:
            if not file_path.is_file() or file_path.is_symlink():
                continue

            relative = file_path.relative_to(root)
            relative_posix = relative.as_posix()

            if spec.match_file(relative_posix):
                continue

            if is_sensitive_file(file_path):
                continue

            if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue

            size = file_path.stat().st_size

            if size > max_file_size or is_binary_file(file_path):
                continue

            results.append(
                ScannedFile(
                    path=relative_posix,
                    size=size,
                )
            )

        except (OSError, ValueError):
            continue

    return sorted(results, key=lambda item: item.path.lower())
