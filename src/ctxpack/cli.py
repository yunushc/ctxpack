from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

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
def version():
    """Show ctxpack version."""
    console.print("ctxpack 0.1.0")


if __name__ == "__main__":
    app()
