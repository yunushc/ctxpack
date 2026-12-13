from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ctxpack.analyzers.dependency_graph import build_dependency_graph
from ctxpack.core.relevance import score_files
from ctxpack.core.scanner import scan_project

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

TASK_OPTION = typer.Option(
    ...,
    "--task",
    "-t",
    help="Describe the coding task.",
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
    """Analyze Python imports and show categorized dependencies."""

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
    console.print(f"Python files: {len(result.files)}")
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
        "[dim]Git score uses commit frequency from the last 90 days. Non-Git or unchanged files receive 0.[/dim]"
    )


@app.command()
def version():
    """Show ctxpack version."""
    console.print("ctxpack 0.1.0")


if __name__ == "__main__":
    app()
