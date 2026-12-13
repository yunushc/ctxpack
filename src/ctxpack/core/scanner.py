from dataclasses import dataclass
from pathlib import Path

import pathspec

from ctxpack.languages import SUPPORTED_EXTENSIONS

DEFAULT_IGNORES = [
    ".git/", ".pytest_cache/", "*.egg-info/", ".ruff_cache/",
    ".venv/", "venv/", "__pycache__/", "node_modules/", "dist/",
    "build/", ".idea/", ".vscode/", ".dart_tool/", ".pub-cache/",
    ".gradle/", "target/", "bin/", "obj/", ".next/", ".nuxt/",
    "coverage/", ".pytest_cache/",
]

SECRET_NAMES = {
    ".env", ".env.local", "id_rsa", "id_ed25519", "credentials",
    "credentials.json", "secrets.json", "service-account.json",
}
SECRET_EXTENSIONS = {".pem", ".key", ".p12", ".pfx", ".keystore"}
SECRET_NAME_PARTS = ("secret", "credential", "private_key")

@dataclass
class ScannedFile:
    path: str
    size: int

def is_sensitive_file(file_path: Path) -> bool:
    name = file_path.name.lower()
    if name in SECRET_NAMES or name.startswith(".env."):
        return True
    if file_path.suffix.lower() in SECRET_EXTENSIONS:
        return True
    # Avoid excluding normal public config files such as google-services.json.
    return any(part in name for part in SECRET_NAME_PARTS)

def is_binary_file(file_path: Path) -> bool:
    try:
        with file_path.open("rb") as file:
            return b"\0" in file.read(8192)
    except OSError:
        return True

def scan_project(root: Path, max_file_size: int = 1_000_000) -> list[ScannedFile]:
    root = root.resolve()
    if not root.is_dir():
        raise ValueError("Project path must be a directory.")
    if max_file_size < 1:
        raise ValueError("Maximum file size must be positive.")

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
            if file_path.is_symlink() or not file_path.is_file():
                continue
            relative = file_path.relative_to(root)
            relative_posix = relative.as_posix()
            if spec.match_file(relative_posix) or is_sensitive_file(file_path):
                continue
            if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue
            size = file_path.stat().st_size
            if size > max_file_size or is_binary_file(file_path):
                continue
            results.append(ScannedFile(path=relative_posix, size=size))
        except (OSError, ValueError):
            continue
    return sorted(results, key=lambda item: item.path.lower())
