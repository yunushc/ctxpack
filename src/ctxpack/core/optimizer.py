from dataclasses import dataclass
from pathlib import Path

from ctxpack.core.relevance import ScoredFile
from ctxpack.tokenizers.estimator import (
    DEFAULT_CHARS_PER_TOKEN,
    estimate_file_tokens,
)


@dataclass
class SelectedFile:
    path: str
    estimated_tokens: int
    relevance_score: float
    reason: str = "Selected by relevance score"


@dataclass
class SkippedFile:
    path: str
    estimated_tokens: int
    reason: str


@dataclass
class SelectionResult:
    selected_files: list[SelectedFile]
    skipped_files: list[SkippedFile]
    total_tokens: int
    max_tokens: int
    reserved_tokens: int

    @property
    def remaining_tokens(self) -> int:
        return self.max_tokens - self.reserved_tokens - self.total_tokens


def _selection_reason(scored_file: ScoredFile) -> str:
    """Explain why a file received its relevance score."""
    reasons = []

    if scored_file.task_score > 0:
        reasons.append("Task relevance")

    if scored_file.dependency_score > 0 and scored_file.task_score == 0:
        reasons.append("Connected to task-relevant code")

    if scored_file.git_score > 0:
        reasons.append("Recent Git activity")

    if scored_file.file_type_score >= 80:
        reasons.append("Source or configuration file")

    if scored_file.centrality_score > 0:
        reasons.append("Dependency graph centrality")

    if not reasons:
        reasons.append("Overall relevance score")

    return "; ".join(reasons)


def select_files(
    root: str | Path,
    scored_files: list[ScoredFile],
    max_tokens: int,
    reserved_tokens: int = 0,
    chars_per_token: float = DEFAULT_CHARS_PER_TOKEN,
    min_relevance_score: float = 0.0,
) -> SelectionResult:
    """Select the most relevant files that fit within the token budget."""

    if max_tokens <= 0:
        raise ValueError("max_tokens must be greater than zero")

    if reserved_tokens < 0 or reserved_tokens >= max_tokens:
        raise ValueError("reserved_tokens must be non-negative and smaller than max_tokens")

    if chars_per_token <= 0:
        raise ValueError("chars_per_token must be greater than zero")
    if not 0 <= min_relevance_score <= 100:
        raise ValueError("min_relevance_score must be between 0 and 100")

    project_root = Path(root).resolve()
    available_tokens = max_tokens - reserved_tokens

    selected: list[SelectedFile] = []
    skipped: list[SkippedFile] = []
    total_tokens = 0

    ordered_files = sorted(
        scored_files,
        key=lambda item: item.total_score,
        reverse=True,
    )

    for scored_file in ordered_files:
        relative_path = Path(scored_file.path)

        if relative_path.is_absolute():
            raise ValueError(f"Absolute file paths are not allowed: {scored_file.path}")

        file_path = (project_root / relative_path).resolve()

        if not file_path.is_relative_to(project_root):
            raise ValueError(f"File path escapes project root: {scored_file.path}")

        if not file_path.is_file():
            skipped.append(
                SkippedFile(
                    path=scored_file.path,
                    estimated_tokens=0,
                    reason="File does not exist or is not a regular file",
                )
            )
            continue

        try:
            estimated_tokens = estimate_file_tokens(
                file_path,
                chars_per_token=chars_per_token,
            )
        except OSError:
            skipped.append(
                SkippedFile(
                    path=scored_file.path,
                    estimated_tokens=0,
                    reason="File could not be read",
                )
            )
            continue

        if scored_file.total_score < min_relevance_score:
            skipped.append(
                SkippedFile(
                    path=scored_file.path,
                    estimated_tokens=estimated_tokens,
                    reason=(
                        f"Below minimum relevance threshold "
                        f"({scored_file.total_score:.2f} < "
                        f"{min_relevance_score:.2f})"
                    ),
                )
            )
            continue

        remaining = available_tokens - total_tokens

        if estimated_tokens > remaining:
            skipped.append(
                SkippedFile(
                    path=scored_file.path,
                    estimated_tokens=estimated_tokens,
                    reason="Exceeds remaining token budget",
                )
            )
            continue

        selected.append(
            SelectedFile(
                path=scored_file.path,
                estimated_tokens=estimated_tokens,
                relevance_score=scored_file.total_score,
                reason=_selection_reason(scored_file),
            )
        )
        total_tokens += estimated_tokens

    return SelectionResult(
        selected_files=selected,
        skipped_files=skipped,
        total_tokens=total_tokens,
        max_tokens=max_tokens,
        reserved_tokens=reserved_tokens,
    )
