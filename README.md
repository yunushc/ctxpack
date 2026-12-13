# ctxpack

**Local-first context packaging and token optimization for AI-assisted software development.**

ctxpack analyzes a codebase and creates a focused context package for AI coding assistants. It combines task relevance, Python dependency relationships, Git activity, and token-budget selection.

## Features

- Project scanning with ignore rules and sensitive-file exclusions.
- Python dependency analysis using the AST without executing project code.
- Git history metadata analysis.
- Task-based file relevance scoring.
- Token-budget-aware file selection.
- Safe and aggressive selection modes.
- Markdown and XML output.
- Clipboard integration.
- TOML configuration.
- Benchmark reports in JSON and Markdown.
- CLI interface.

## Requirements

- Python 3.11 or newer
- Git (recommended for Git history analysis)

## Installation

Clone the repository:

```bash
git clone https://github.com/yunushc/ctxpack.git
cd ctxpack
```

Create and activate a virtual environment.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install ctxpack:

```bash
python -m pip install -e .
```

For development:

```bash
python -m pip install -e ".[dev]"
```

## Quick start

Initialize a configuration file:

```bash
ctxpack init
```

Scan a project:

```bash
ctxpack scan
```

Analyze Python dependencies:

```bash
ctxpack graph
```

Score files for a task:

```bash
ctxpack score --task "Fix authentication bug"
```

Build a context package:

```bash
ctxpack build --task "Fix authentication bug" --max-tokens 32000 --format markdown --mode safe
```

Build XML output and copy it to the clipboard:

```bash
ctxpack build --task "Fix authentication bug" --max-tokens 32000 --format xml --mode safe --clipboard
```

Run a benchmark:

```bash
ctxpack benchmark --task "Fix authentication bug" --max-tokens 32000
```

See all available commands and options:

```bash
ctxpack --help
ctxpack build --help
ctxpack benchmark --help
```

## Configuration

Run `ctxpack init` to create `ctxpack.toml`.

Example:

```toml
[build]
max_tokens = 32000
format = "markdown"
mode = "safe"
```

Command-line options take precedence over configuration values.

## Selection modes

- **Safe:** Keeps files according to relevance and token budget without applying aggressive relevance filtering.
- **Aggressive:** Applies an additional relevance threshold to reduce the selected context.

Both modes produce context output; neither modifies your source files.

## How scoring works

The current relevance model combines:

| Signal | Weight |
|---|---:|
| Task relevance | 35% |
| Dependency relevance | 25% |
| Git activity | 20% |
| File type | 10% |
| Dependency graph centrality | 10% |

These weights are initial heuristics and may change as benchmark results and real-world usage are evaluated.

## Token estimates

The default estimator approximates tokens from character count. Actual token counts vary by model and tokenizer. Treat estimates as budgeting guidance, not exact model-tokenizer measurements.

## Security and privacy

ctxpack is designed to run locally.

- Project source files are not uploaded to a remote service.
- Python source is parsed statically; it is not executed for dependency analysis.
- Sensitive files, binary files, symlinks, and oversized files are excluded by the scanner.
- Git analysis uses history metadata rather than reading historical file contents.
- Safe mode does not modify project source files.

Review the generated context before sharing it with an external service. See [SECURITY.md](SECURITY.md).

## Development

Run tests:

```bash
python -m pytest -q
```

Run lint checks:

```bash
python -m ruff check src tests
```

## Roadmap

The initial release focuses on Python projects and a reliable local CLI workflow. Planned areas include:

- More language analyzers.
- Improved dependency and relevance analysis.
- More tokenizer integrations.
- MCP integration.
- Expanded benchmarks and documentation.

Roadmap items are plans, not promises for a particular release date.

## Contributing

Contributions, bug reports, and documentation improvements are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## License

ctxpack is licensed under the MIT License. See [LICENSE](LICENSE).
