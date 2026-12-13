import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ctxpack.analyzers.dependency_graph import build_dependency_graph
from ctxpack.benchmark.runner import render_benchmark_markdown, run_benchmark
from ctxpack.config.loader import load_config, write_default_config
from ctxpack.core.optimizer import select_files
from ctxpack.core.relevance import score_files
from ctxpack.core.scanner import scan_project
from ctxpack.output import copy_to_clipboard, render_markdown, render_xml

app = typer.Typer(
    name="ctxpack",
    help="A local-first codebase context packager for AI coding workflows.",
    no_args_is_help=True,
)

console = Console()

SCAN_PATH_ARGUMENT = typer.Argument(
    Path("."),
    exists=True,
    file_okay=False,
    dir_okay=True,
    readable=True,
    help="Project directory to scan.",
)

GRAPH_PATH_ARGUMENT = typer.Argument(
    Path("."),
    exists=True,
    file_okay=False,
    dir_okay=True,
    readable=True,
    help="Project directory to analyze.",
)

SCORE_PATH_ARGUMENT = typer.Argument(
    Path("."),
    exists=True,
    file_okay=False,
    dir_okay=True,
    readable=True,
    help="Project directory to score.",
)

BUILD_PATH_ARGUMENT = typer.Argument(
    Path("."),
    exists=True,
    file_okay=False,
    dir_okay=True,
    readable=True,
    help="Project directory to package.",
)

OUTPUT_OPTION = typer.Option(
    None,
    "--output",
    "-o",
    help="Optional output file path.",
)
MODE_OPTION = typer.Option(
    None,
    "--mode",
    help="Optimization mode: safe or aggressive.",
)

CLIPBOARD_OPTION = typer.Option(
    False,
    "--clipboard",
    help="Copy the generated package to the system clipboard.",
)

TASK_OPTION = typer.Option(
    ...,
    "--task",
    "-t",
    help="Describe the coding task.",
)


INIT_PATH_ARGUMENT = typer.Argument(
    Path("."),
    exists=True,
    file_okay=False,
    dir_okay=True,
    readable=True,
    help="Project directory where ctxpack.toml will be created.",
)

INIT_FORCE_OPTION = typer.Option(
    False,
    "--force",
    help="Overwrite an existing ctxpack.toml file.",
)


def format_import(item) -> str:
    """Format an import record for terminal output."""
    module = item.imported_module or "(relative import)"

    if item.imported_names:
        names = ", ".join(item.imported_names)
        return f"{module} -> {names}"

    return module


def display_import_table(title: str, imports: list, color: str) -> None:
    """Display categorized imports in a Rich table."""
    if not imports:
        return

    table = Table(title=title)
    table.add_column("Source File", style="cyan")
    table.add_column("Import", style=color)

    for item in imports:
        table.add_row(item.source_file, format_import(item))

    console.print(table)


@app.command()
def scan(path: Path = SCAN_PATH_ARGUMENT):
    """Scan a project directory and show its source files."""
    try:
        files = scan_project(path)
    except (ValueError, OSError) as error:
        console.print(f"[red]Scan failed: {error}[/red]")
        raise typer.Exit(code=1) from error

    table = Table(title="ctxpack - Project Scan")
    table.add_column("File", style="cyan")
    table.add_column("Size (bytes)", justify="right")

    for file in files:
        table.add_row(file.path, str(file.size))

    console.print(table)
    console.print(f"\n[green]Found {len(files)} source files.[/green]")


@app.command()
def graph(path: Path = GRAPH_PATH_ARGUMENT):
    """Analyze local dependencies across supported source languages."""
    try:
        result = build_dependency_graph(path)
    except (ValueError, OSError) as error:
        console.print(f"[red]Graph analysis failed: {error}[/red]")
        raise typer.Exit(code=1) from error

    console.print("\n[bold]ctxpack - Dependency Graph[/bold]\n")

    dependency_table = Table(title="Local Dependencies")
    dependency_table.add_column("Source File", style="cyan")
    dependency_table.add_column("Depends On", style="green")

    for source, target in result.edges:
        dependency_table.add_row(source, target)

    if result.edges:
        console.print(dependency_table)
    else:
        console.print("[yellow]No local dependencies found.[/yellow]")

    display_import_table(
        "Python Standard Library",
        result.standard_library_imports,
        "blue",
    )
    display_import_table(
        "External Packages",
        result.external_imports,
        "magenta",
    )
    display_import_table(
        "Unresolved Imports",
        result.unresolved_imports,
        "yellow",
    )

    console.print("\n[bold]Analysis Summary[/bold]")
    console.print(f"Source files: {len(result.files)}")
    console.print(f"Local dependencies: {len(result.edges)}")
    console.print(f"Standard library imports: {len(result.standard_library_imports)}")
    console.print(f"External package imports: {len(result.external_imports)}")
    console.print(f"Unresolved imports: {len(result.unresolved_imports)}")


@app.command()
def score(
    task: str = TASK_OPTION,
    path: Path = SCORE_PATH_ARGUMENT,
):
    """Rank project files by relevance to a coding task."""
    if not task.strip():
        console.print("[red]Task description cannot be empty.[/red]")
        raise typer.Exit(code=1)

    try:
        files = scan_project(path)
        graph_result = build_dependency_graph(path)
        results = score_files(path, files, task, graph_result)
    except (ValueError, OSError) as error:
        console.print(f"[red]Scoring failed: {error}[/red]")
        raise typer.Exit(code=1) from error

    console.print("\n[bold]ctxpack - Relevance Scoring[/bold]")
    console.print(f"[cyan]Task:[/cyan] {task}\n")

    if not results:
        console.print("[yellow]No supported project files found.[/yellow]")
        raise typer.Exit(code=0)

    table = Table(title="Ranked Project Files")
    table.add_column("#", justify="right")
    table.add_column("File", style="cyan")
    table.add_column("Total", justify="right", style="bold green")
    table.add_column("Task", justify="right")
    table.add_column("Dependency", justify="right")
    table.add_column("Git", justify="right")
    table.add_column("Type", justify="right")
    table.add_column("Centrality", justify="right")

    for index, item in enumerate(results, start=1):
        table.add_row(
            str(index),
            item.path,
            f"{item.total_score:.2f}",
            f"{item.task_score:.2f}",
            f"{item.dependency_score:.2f}",
            f"{item.git_score:.2f}",
            f"{item.file_type_score:.2f}",
            f"{item.centrality_score:.2f}",
        )

    console.print(table)
    console.print(f"\n[green]Scored {len(results)} project files.[/green]")
    console.print(
        "[dim]Git score uses commit frequency from the last 90 days. "
        "Non-Git or unchanged files receive 0.[/dim]"
    )


@app.command()
def build(
    task: str = TASK_OPTION,
    max_tokens: int | None = typer.Option(
        None,
        "--max-tokens",
        min=1,
        help="Maximum estimated token budget.",
    ),
    output_format: str | None = typer.Option(
        None,
        "--format",
        help="Output format: markdown or xml.",
    ),
    mode: str = MODE_OPTION,
    clipboard: bool = CLIPBOARD_OPTION,
    path: Path = BUILD_PATH_ARGUMENT,
    output: Path | None = OUTPUT_OPTION,
):
    """Build an AI context package from a project."""
    try:
        settings = load_config(path)
    except ValueError as error:
        console.print(f"[red]Configuration error: {error}[/red]")
        raise typer.Exit(code=1) from error

    build_settings = settings["build"]
    max_tokens = max_tokens if max_tokens is not None else build_settings["max_tokens"]
    output_format = output_format if output_format is not None else build_settings["format"]
    mode = mode if mode is not None else build_settings["mode"]

    if not task.strip():
        console.print("[red]Task description cannot be empty.[/red]")
        raise typer.Exit(code=1)

    if output_format not in {"markdown", "xml"}:
        console.print("[red]Format must be 'markdown' or 'xml'.[/red]")
        raise typer.Exit(code=1)

    if mode not in {"safe", "aggressive"}:
        console.print("[red]Mode must be 'safe' or 'aggressive'.[/red]")
        raise typer.Exit(code=1)

    try:
        console.print("[cyan]Scanning project...[/cyan]")
        files = scan_project(path)

        if not files:
            console.print("[yellow]No supported project files found.[/yellow]")
            raise typer.Exit(code=0)

        console.print("[cyan]Analyzing dependencies...[/cyan]")
        graph_result = build_dependency_graph(path)

        console.print("[cyan]Scoring project files...[/cyan]")
        scored_files = score_files(path, files, task, graph_result)

        min_relevance_score = 20.0 if mode == "aggressive" else 0.0

        console.print(f"[cyan]Optimization mode: {mode}[/cyan]")
        console.print("[cyan]Selecting files within token budget...[/cyan]")

        selection = select_files(
            root=path,
            scored_files=scored_files,
            max_tokens=max_tokens,
            min_relevance_score=min_relevance_score,
        )

        console.print("[cyan]Generating context package...[/cyan]")

        if output_format == "markdown":
            result = render_markdown(task, selection, path)
        else:
            result = render_xml(task, selection, path)

        if output is not None:
            output_path = output.expanduser()
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(result, encoding="utf-8")
            console.print(f"\n[green]Package saved to: {output_path}[/green]")
        else:
            console.print("\n")
            console.print(result, markup=False, highlight=False)

        if clipboard:
            copy_to_clipboard(result)
            console.print("[green]Package copied to clipboard.[/green]")

        summary = Table(title="ctxpack Build Summary")
        summary.add_column("Metric", style="cyan")
        summary.add_column("Value", justify="right")

        summary.add_row("Scanned files", str(len(files)))
        summary.add_row("Selected files", str(len(selection.selected_files)))
        summary.add_row("Skipped files", str(len(selection.skipped_files)))
        summary.add_row("Estimated tokens", f"{selection.total_tokens:,}")
        summary.add_row("Maximum tokens", f"{selection.max_tokens:,}")
        summary.add_row("Remaining tokens", f"{selection.remaining_tokens:,}")
        summary.add_row("Output format", output_format)
        summary.add_row("Optimization mode", mode)
        summary.add_row("Clipboard", "Yes" if clipboard else "No")

        console.print(summary)

        explanation_table = Table(title="File Selection Explanation")
        explanation_table.add_column("Status")
        explanation_table.add_column("File", style="cyan")
        explanation_table.add_column("Score", justify="right")
        explanation_table.add_column("Reason")

        for item in selection.selected_files:
            explanation_table.add_row(
                "Selected",
                item.path,
                f"{item.relevance_score:.2f}",
                item.reason,
            )

        for item in selection.skipped_files:
            explanation_table.add_row(
                "Skipped",
                item.path,
                "-",
                item.reason,
            )

        console.print(explanation_table)

        console.print(
            "\n[yellow]Token counts are approximate estimates, "
            "not exact model tokenizer results.[/yellow]"
        )

    except (ValueError, OSError, RuntimeError) as error:
        console.print(f"[red]Build failed: {error}[/red]")
        raise typer.Exit(code=1) from error


@app.command()
def benchmark(
    task: str = TASK_OPTION,
    max_tokens: int = typer.Option(
        32000,
        "--max-tokens",
        min=1,
        help="Maximum estimated token budget for each mode.",
    ),
    path: Path = BUILD_PATH_ARGUMENT,
    output: Path | None = OUTPUT_OPTION,
    report_format: str = typer.Option(
        "json",
        "--report-format",
        help="Report format: json or markdown.",
    ),
):
    """Benchmark safe and aggressive context selection."""
    if report_format not in {"json", "markdown"}:
        console.print("[red]Report format must be 'json' or 'markdown'.[/red]")
        raise typer.Exit(code=1)

    try:
        result = run_benchmark(
            root=path,
            task=task,
            max_tokens=max_tokens,
        )
    except (ValueError, OSError, RuntimeError) as error:
        console.print(f"[red]Benchmark failed: {error}[/red]")
        raise typer.Exit(code=1) from error

    timing_table = Table(title="Benchmark - Stage Timings")
    timing_table.add_column("Stage", style="cyan")
    timing_table.add_column("Seconds", justify="right")
    timing_table.add_column("Total time (%)", justify="right")

    for stage, seconds in result["timings_seconds"].items():
        percent = result["timings_percent"][stage]
        timing_table.add_row(
            stage.replace("_", " ").title(),
            f"{seconds:.6f}",
            f"{percent:.2f}%",
        )

    console.print(timing_table)

    comparison = Table(title="Safe vs Aggressive")
    comparison.add_column("Metric", style="cyan")
    comparison.add_column("Safe", justify="right")
    comparison.add_column("Aggressive", justify="right")

    labels = (
        ("selected_files", "Selected files"),
        ("skipped_files", "Skipped files"),
        ("selected_tokens", "Selected tokens"),
        ("token_savings", "Project-wide token reduction"),
        ("token_savings_percent", "Project-wide reduction (%)"),
        ("incremental_token_savings_vs_safe", "Additional tokens saved vs Safe"),
        ("incremental_savings_percent_vs_safe", "Additional reduction vs Safe (%)"),
        ("file_reduction_percent", "File reduction (%)"),
        ("optimization_seconds", "Optimization seconds"),
    )

    for key, label in labels:
        safe_value = result["modes"]["safe"][key]
        aggressive_value = result["modes"]["aggressive"][key]
        comparison.add_row(label, str(safe_value), str(aggressive_value))

    console.print(comparison)
    console.print(f"Scanned files: {result['scanned_files']}")
    console.print(f"Average tokens per file: {result['average_tokens_per_file']}")
    console.print(
        "[dim]Project-wide reduction compares selected tokens with all "
        "scanned project tokens. Additional reduction compares Aggressive "
        "with Safe.[/dim]"
    )

    if output is not None:
        output_path = output.expanduser()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if report_format == "json":
            report = json.dumps(result, indent=2, ensure_ascii=False)
        else:
            report = render_benchmark_markdown(result)

        output_path.write_text(report + "\n", encoding="utf-8")
        console.print(
            f"[green]{report_format.upper()} report saved: {output_path}[/green]"
        )

    console.print(
        f"[yellow]{result['token_estimation_note']}[/yellow]"
    )


@app.command()
def init(
    path: Path = INIT_PATH_ARGUMENT,
    force: bool = INIT_FORCE_OPTION,
):
    """Create a starter ctxpack.toml configuration file."""
    try:
        created = write_default_config(path, force=force)
    except FileExistsError as error:
        console.print(f"[yellow]{error}[/yellow]")
        raise typer.Exit(code=1) from error
    except OSError as error:
        console.print(f"[red]Could not create configuration: {error}[/red]")
        raise typer.Exit(code=1) from error

    console.print(f"[green]Configuration created: {created}[/green]")


@app.command()
def version():
    """Show ctxpack version."""
    from ctxpack.version import __version__
    console.print(f"ctxpack {__version__}")


if __name__ == "__main__":
    app()
