from pathlib import Path

import pytest

from ctxpack.config.loader import load_config, write_default_config


def test_missing_config_uses_defaults(tmp_path: Path):
    config = load_config(tmp_path)
    assert config["build"] == {
        "max_tokens": 32000,
        "format": "markdown",
        "mode": "safe",
    }


def test_load_custom_config(tmp_path: Path):
    (tmp_path / "ctxpack.toml").write_text(
        '[build]\nmax_tokens = 12000\nformat = "xml"\nmode = "aggressive"\n',
        encoding="utf-8",
    )
    config = load_config(tmp_path)
    assert config["build"] == {
        "max_tokens": 12000,
        "format": "xml",
        "mode": "aggressive",
    }


def test_partial_config_keeps_defaults(tmp_path: Path):
    (tmp_path / "ctxpack.toml").write_text(
        "[build]\nmax_tokens = 8000\n",
        encoding="utf-8",
    )
    config = load_config(tmp_path)
    assert config["build"] == {
        "max_tokens": 8000,
        "format": "markdown",
        "mode": "safe",
    }


@pytest.mark.parametrize(
    "content",
    [
        "[build]\nmax_tokens = 0\n",
        "[build]\nmax_tokens = -1\n",
        '[build]\nmax_tokens = "large"\n',
        '[build]\nformat = "json"\n',
        '[build]\nmode = "unsafe"\n',
        "[other]\nvalue = 1\n",
        "[build]\nunknown = 1\n",
    ],
)
def test_invalid_config_is_rejected(tmp_path: Path, content: str):
    (tmp_path / "ctxpack.toml").write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        load_config(tmp_path)


def test_invalid_toml_is_rejected(tmp_path: Path):
    (tmp_path / "ctxpack.toml").write_text(
        "[build\ninvalid",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Invalid ctxpack.toml"):
        load_config(tmp_path)


def test_init_creates_config(tmp_path: Path):
    created = write_default_config(tmp_path)
    assert created.exists()
    assert load_config(tmp_path)["build"]["mode"] == "safe"


def test_init_does_not_overwrite_existing_config(tmp_path: Path):
    existing = tmp_path / "ctxpack.toml"
    existing.write_text("keep this", encoding="utf-8")

    with pytest.raises(FileExistsError):
        write_default_config(tmp_path)

    assert existing.read_text(encoding="utf-8") == "keep this"


def test_init_force_overwrites_existing_config(tmp_path: Path):
    existing = tmp_path / "ctxpack.toml"
    existing.write_text("old config", encoding="utf-8")

    write_default_config(tmp_path, force=True)

    assert "max_tokens = 32000" in existing.read_text(encoding="utf-8")
