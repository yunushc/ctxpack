"""Load and create ctxpack TOML configuration files."""

import tomllib
from pathlib import Path
from typing import Any

DEFAULT_CONFIG: dict[str, Any] = {
    "build": {
        "max_tokens": 32000,
        "format": "markdown",
        "mode": "safe",
    }
}

CONFIG_TEMPLATE = """# ctxpack project configuration

[build]
max_tokens = 32000
format = "markdown" # markdown or xml
mode = "safe" # safe or aggressive
"""


def load_config(project_root: Path) -> dict[str, Any]:
    """Load project configuration and merge it with defaults."""
    config_path = Path(project_root) / "ctxpack.toml"
    result = {"build": DEFAULT_CONFIG["build"].copy()}

    if not config_path.exists():
        return result

    try:
        raw = tomllib.loads(config_path.read_text(encoding="utf-8-sig"))
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"Invalid ctxpack.toml: {error}") from error
    except OSError as error:
        raise ValueError(f"Cannot read ctxpack.toml: {error}") from error

    if not isinstance(raw, dict):
        raise ValueError("Configuration must be a TOML table.")  # noqa: TRY004

    unknown_sections = set(raw) - {"build"}
    if unknown_sections:
        raise ValueError(f"Unknown configuration section(s): {', '.join(sorted(unknown_sections))}")

    build = raw.get("build", {})
    if not isinstance(build, dict):
        raise ValueError("'build' must be a TOML table.")  # noqa: TRY004

    allowed = {"max_tokens", "format", "mode"}
    unknown_keys = set(build) - allowed
    if unknown_keys:
        raise ValueError(f"Unknown build option(s): {', '.join(sorted(unknown_keys))}")

    merged = result["build"]

    if "max_tokens" in build:
        value = build["max_tokens"]
        if type(value) is not int or value < 1:
            raise ValueError("'build.max_tokens' must be a positive integer.")
        merged["max_tokens"] = value

    if "format" in build:
        value = build["format"]
        if value not in {"markdown", "xml"}:
            raise ValueError("'build.format' must be 'markdown' or 'xml'.")
        merged["format"] = value

    if "mode" in build:
        value = build["mode"]
        if value not in {"safe", "aggressive"}:
            raise ValueError("'build.mode' must be 'safe' or 'aggressive'.")
        merged["mode"] = value

    return result


def write_default_config(project_root: Path, force: bool = False) -> Path:
    """Create a starter configuration without overwriting by default."""
    config_path = Path(project_root) / "ctxpack.toml"

    if config_path.exists() and not force:
        raise FileExistsError(f"{config_path} already exists. Use --force to overwrite it.")

    config_path.write_text(CONFIG_TEMPLATE, encoding="utf-8")
    return config_path
