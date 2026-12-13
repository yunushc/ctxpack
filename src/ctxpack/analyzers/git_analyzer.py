import subprocess
from pathlib import Path

from ctxpack.core.scanner import ScannedFile


def analyze_git_history(
    root: Path,
    files: list[ScannedFile],
    days: int = 90,
) -> dict[str, float]:
    """Score scanned files using commit frequency in recent Git history.

    Only commit metadata and changed file paths are read.
    File contents and historical file contents are never accessed.
    """

    root = root.resolve()
    scores = {file.path: 0.0 for file in files}

    try:
        repository_result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return scores

    if repository_result.returncode != 0:
        return scores

    repository_root = Path(repository_result.stdout.strip()).resolve()

    tracked_paths: dict[str, str] = {}

    for file in files:
        absolute_path = (root / file.path).resolve()

        try:
            repository_relative = absolute_path.relative_to(repository_root).as_posix()
        except ValueError:
            continue

        tracked_paths[repository_relative.casefold()] = file.path

    if not tracked_paths:
        return scores

    try:
        history_result = subprocess.run(
            [
                "git",
                "-C",
                str(repository_root),
                "-c",
                "core.quotepath=false",
                "log",
                f"--since={days}.days.ago",
                "--format=",
                "--name-only",
                "--no-renames",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return scores

    if history_result.returncode != 0:
        return scores

    change_counts = {path: 0 for path in scores}

    for line in history_result.stdout.splitlines():
        repository_path = line.strip().replace("\\", "/")

        if not repository_path:
            continue

        scanned_path = tracked_paths.get(repository_path.casefold())

        if scanned_path is not None:
            change_counts[scanned_path] += 1

    max_changes = max(change_counts.values(), default=0)

    if max_changes == 0:
        return scores

    return {path: round(count / max_changes * 100.0, 2) for path, count in change_counts.items()}
