# Contributing to ctxpack

Thank you for considering a contribution.

## Before you start

- Check existing issues and pull requests before starting duplicate work.
- For substantial changes, open an issue first to discuss the approach.
- Keep changes focused and explain the problem they solve.
- Do not introduce network uploads or external API requirements without prior discussion.

## Development setup

```bash
git clone https://github.com/yunushc/ctxpack.git
cd ctxpack
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Install development dependencies:

```bash
python -m pip install -e ".[dev]"
```

## Quality checks

Run both checks before submitting:

```bash
python -m ruff check src tests
python -m pytest -q
```

Add or update tests when changing behavior.

## Pull requests

Please include:

1. A clear description of the problem and solution.
2. Relevant tests.
3. Any documentation or configuration updates.
4. Known limitations or compatibility considerations.

Keep pull requests focused and avoid unrelated formatting changes.

## Code principles

- Keep source analysis static; do not execute scanned project code.
- Preserve local-first behavior.
- Never modify user source files during context generation.
- Treat secrets and sensitive files conservatively.
- Keep token estimates clearly documented as estimates.
- Prefer clear, typed, testable Python code.
