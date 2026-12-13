from pathlib import Path
from time import perf_counter

from ctxpack.analyzers.dependency_graph import build_dependency_graph
from ctxpack.core.optimizer import select_files
from ctxpack.core.relevance import score_files
from ctxpack.core.scanner import scan_project
from ctxpack.tokenizers.estimator import estimate_file_tokens


def _percentage(part: float, whole: float) -> float:
    if whole <= 0:
        return 0.0
    return round(part / whole * 100, 2)


def run_benchmark(
    root: str | Path,
    task: str,
    max_tokens: int = 32000,
) -> dict:
    """Compare safe and aggressive context selection."""
    if not task.strip():
        raise ValueError("Task description cannot be empty.")

    if max_tokens <= 0:
        raise ValueError("max_tokens must be greater than zero.")

    project_root = Path(root).resolve()
    total_start = perf_counter()

    started = perf_counter()
    files = scan_project(project_root)
    scan_seconds = perf_counter() - started

    if not files:
        raise ValueError("No supported project files found.")

    started = perf_counter()
    graph = build_dependency_graph(project_root)
    dependency_seconds = perf_counter() - started

    started = perf_counter()
    scored_files = score_files(project_root, files, task, graph)
    scoring_seconds = perf_counter() - started

    started = perf_counter()
    file_tokens = {
        item.path: estimate_file_tokens(project_root / item.path)
        for item in files
    }
    total_estimated_tokens = sum(file_tokens.values())
    token_estimation_seconds = perf_counter() - started

    modes = {}
    optimization_seconds = 0.0

    for mode, threshold in (("safe", 0.0), ("aggressive", 20.0)):
        started = perf_counter()
        selection = select_files(
            root=project_root,
            scored_files=scored_files,
            max_tokens=max_tokens,
            min_relevance_score=threshold,
        )
        elapsed = perf_counter() - started
        optimization_seconds += elapsed

        selected_count = len(selection.selected_files)
        skipped_count = len(selection.skipped_files)
        selected_tokens = selection.total_tokens
        project_savings = max(0, total_estimated_tokens - selected_tokens)

        modes[mode] = {
            "selected_files": selected_count,
            "skipped_files": skipped_count,
            "selected_tokens": selected_tokens,
            "remaining_tokens": selection.remaining_tokens,
            "token_savings": project_savings,
            "token_savings_percent": _percentage(
                project_savings, total_estimated_tokens
            ),
            "file_reduction_percent": _percentage(
                skipped_count, len(files)
            ),
            "optimization_seconds": round(elapsed, 6),
            "selected_paths": [
                item.path for item in selection.selected_files
            ],
            "skipped_files_details": [
                {"path": item.path, "reason": item.reason}
                for item in selection.skipped_files
            ],
        }

    safe_tokens = modes["safe"]["selected_tokens"]
    aggressive_tokens = modes["aggressive"]["selected_tokens"]
    incremental_savings = max(0, safe_tokens - aggressive_tokens)

    modes["safe"]["incremental_token_savings_vs_safe"] = 0
    modes["safe"]["incremental_savings_percent_vs_safe"] = 0.0

    modes["aggressive"]["incremental_token_savings_vs_safe"] = (
        incremental_savings
    )
    modes["aggressive"]["incremental_savings_percent_vs_safe"] = (
        _percentage(incremental_savings, safe_tokens)
    )

    total_seconds = perf_counter() - total_start

    stage_timings = {
        "scan": scan_seconds,
        "dependency_analysis": dependency_seconds,
        "scoring": scoring_seconds,
        "token_estimation": token_estimation_seconds,
        "optimization": optimization_seconds,
    }

    timings_seconds = {
        name: round(seconds, 6)
        for name, seconds in stage_timings.items()
    }
    timings_seconds["total"] = round(total_seconds, 6)

    timings_percent = {
        name: _percentage(seconds, total_seconds)
        for name, seconds in stage_timings.items()
    }
    timings_percent["total"] = 100.0 if total_seconds > 0 else 0.0

    return {
        "project": str(project_root),
        "task": task,
        "max_tokens": max_tokens,
        "scanned_files": len(files),
        "total_estimated_tokens": total_estimated_tokens,
        "average_tokens_per_file": round(
            total_estimated_tokens / len(files), 2
        ),
        "timings_seconds": timings_seconds,
        "timings_percent": timings_percent,
        "modes": modes,
        "token_estimation_note": (
            "Approximate character-based estimate; "
            "not an exact model tokenizer."
        ),
    }


def render_benchmark_markdown(result: dict) -> str:
    """Render benchmark results as a Markdown report."""
    lines = [
        "# ctxpack Benchmark Report",
        "",
        f"- Project: `{result['project']}`",
        f"- Task: {result['task']}",
        f"- Token budget: {result['max_tokens']:,}",
        f"- Scanned files: {result['scanned_files']}",
        f"- Estimated project tokens: {result['total_estimated_tokens']:,}",
        f"- Average tokens per file: {result['average_tokens_per_file']:,}",
        "",
        "## Stage timings",
        "",
        "| Stage | Seconds | Total time (%) |",
        "|---|---:|---:|",
    ]

    for stage, seconds in result["timings_seconds"].items():
        percent = result["timings_percent"][stage]
        lines.append(f"| {stage.replace('_', ' ').title()} | {seconds:.6f} | {percent:.2f}% |")

    lines.extend([
        "",
        "## Safe vs Aggressive",
        "",
        "| Metric | Safe | Aggressive |",
        "|---|---:|---:|",
    ])

    labels = [
        ("selected_files", "Selected files"),
        ("skipped_files", "Skipped files"),
        ("selected_tokens", "Selected tokens"),
        ("token_savings", "Project-wide token reduction"),
        ("token_savings_percent", "Project-wide reduction (%)"),
        ("incremental_token_savings_vs_safe", "Additional tokens saved vs Safe"),
        ("incremental_savings_percent_vs_safe", "Additional reduction vs Safe (%)"),
        ("file_reduction_percent", "File reduction (%)"),
        ("optimization_seconds", "Optimization seconds"),
    ]

    for key, label in labels:
        safe_value = result["modes"]["safe"][key]
        aggressive_value = result["modes"]["aggressive"][key]
        lines.append(f"| {label} | {safe_value} | {aggressive_value} |")

    lines.extend([
        "",
        "## Notes",
        "",
        result["token_estimation_note"],
        "",
    ])

    return "\n".join(lines)
