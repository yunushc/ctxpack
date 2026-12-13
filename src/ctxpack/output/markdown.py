from pathlib import Path

from ctxpack.core.optimizer import SelectionResult


def _code_fence(content: str) -> str:
    """Return a Markdown fence long enough to contain the file content."""
    longest = 0
    current = 0

    for character in content:
        if character == "`":
            current += 1
            longest = max(longest, current)
        else:
            current = 0

    return "`" * max(3, longest + 1)


def render_markdown(
    task: str,
    selection: SelectionResult,
    root: str | Path,
) -> str:
    """Render selected project files as a Markdown context package."""
    project_root = Path(root).resolve()

    lines = [
        "# ctxpack Context Package",
        "",
        "## Task",
        "",
        task,
        "",
        "## Token Budget",
        "",
        f"- Maximum budget: {selection.max_tokens:,}",
        f"- Reserved tokens: {selection.reserved_tokens:,}",
        f"- Estimated file tokens: {selection.total_tokens:,}",
        f"- Remaining tokens: {selection.remaining_tokens:,}",
        "- Estimation method: character-based approximation",
        "",
        "## Selected Files",
        "",
    ]

    if not selection.selected_files:
        lines.append("No files were selected.")
        lines.append("")

    for item in selection.selected_files:
        relative_path = Path(item.path)

        if relative_path.is_absolute():
            raise ValueError(f"Absolute file paths are not allowed: {item.path}")

        file_path = (project_root / relative_path).resolve()

        if not file_path.is_relative_to(project_root):
            raise ValueError(f"File path escapes project root: {item.path}")

        if not file_path.is_file():
            raise ValueError(f"Selected file is no longer available: {item.path}")

        content = file_path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        fence = _code_fence(content)
        lines.extend(
            [
                f"### `{item.path}`",
                "",
                f"- Estimated tokens: {item.estimated_tokens:,}",
                f"- Relevance score: {item.relevance_score:.2f}",
                "",
                f"{fence}",
                content.rstrip("\n"),
                f"{fence}",
                "",
            ]
        )

    lines.extend(
        [
            "## Skipped Files",
            "",
        ]
    )

    if not selection.skipped_files:
        lines.append("No files were skipped.")
        lines.append("")
    else:
        for item in selection.skipped_files:
            lines.append(
                f"- `{item.path}` ? {item.reason} (estimated tokens: {item.estimated_tokens:,})"
            )
        lines.append("")

    return "\n".join(lines)
