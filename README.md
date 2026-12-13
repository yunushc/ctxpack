# ctxpack

**Local-first codebase context packaging and token-budget selection for AI-assisted software development.**

ctxpack scans a project, analyzes supported source-language dependencies, ranks files for a coding task, and builds a portable Markdown or XML context package. It runs locally and does not upload project source to a remote service.

## What's new in 2.0.0

- Central language registry shared by scanning and relevance scoring.
- Source scanning and source-file ranking for Python, Dart, JavaScript, TypeScript, Java, and C#.
- Best-effort local dependency edges for Python, Dart, JavaScript/TypeScript, Java, and C#.
- Expanded generated/build directory exclusions for Flutter, .NET, Java, and web projects.
- Improved task-term matching and file-type scoring.
- Retains Markdown/XML output, token budgeting, safe/aggressive modes, Git metadata, TOML configuration, and benchmark reports.

## Installation

```bash
python -m pip install git+https://github.com/yunushc/ctxpack.git
```

Or install from source:

```bash
git clone https://github.com/yunushc/ctxpack.git
cd ctxpack
python -m pip install -e ".[dev]"
```

Python 3.11 or newer is required. Git is optional and is used only for local history metadata.

## Quick start

```bash
ctxpack init
ctxpack scan .
ctxpack graph .
ctxpack score . --task "Improve vehicle diagnosis"
ctxpack build . --task "Improve vehicle diagnosis" --format markdown --mode safe --output context.md
ctxpack benchmark . --task "Improve vehicle diagnosis"
```

`ctxpack graph` performs static, best-effort dependency analysis. It does not execute project code or invoke language compilers. Some framework aliases, generated code, conditional imports, and complex module-resolution rules cannot be resolved perfectly.

## Supported languages

| Language | Scanning | Local dependency analysis |
|---|---:|---:|
| Python | Yes | AST-based |
| Dart / Flutter | Yes | import/export/part paths |
| JavaScript | Yes | relative import/require paths |
| TypeScript | Yes | relative import/require paths |
| Java | Yes | import/package path heuristic |
| C# | Yes | using/namespace path heuristic |

HTML, CSS, SQL, shell scripts, common project configuration, and documentation files can also be included in context packages. Their imports are not treated as language dependency edges.

## Configuration

`ctxpack init` creates `ctxpack.toml`:

```toml
[build]
max_tokens = 32000
format = "markdown"
mode = "safe"
```

CLI options override configuration values.

## Selection and token estimates

Safe mode selects files in relevance order within the configured token budget. Aggressive mode applies an additional relevance threshold. Neither mode modifies project files.

Token counts are approximate character-based estimates, not exact counts from a model-specific tokenizer.

## Security

- Source remains on the local machine; ctxpack has no remote upload step.
- Environment files, common private-key/certificate formats, credential files, binary files, symlinks, oversized files, and ignored build/dependency directories are excluded.
- Public project configuration is not categorically excluded. Review generated packages before sharing, especially Firebase, cloud, and deployment configuration.
- Static dependency analysis does not execute source code.

See [SECURITY.md](SECURITY.md).

## Development

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
python -m ruff check src tests
```

## License

MIT. See [LICENSE](LICENSE).
