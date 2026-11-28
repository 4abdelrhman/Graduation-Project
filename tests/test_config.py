"""Configuration tests: YAML loads, overrides win, typos fail loudly."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.common.config import ConfigError, load_config

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "configs" / "default.yaml"


def test_default_config_loads() -> None:
    config = load_config(DEFAULT, overrides="")
    assert config["window"]["length_s"] == 2.0
    assert config["window"]["overlap"] == 0.5
    assert config["pose"]["joints"] == 17
    assert config["confirm"]["min_tests"] == 2


def test_uncalibrated_values_are_null() -> None:
    config = load_config(DEFAULT, overrides="")
    assert config["confirm"]["p_thr"] is None
    assert config["window"]["motion_gate"]["energy_thr"] is None


def test_override_wins_over_file() -> None:
    config = load_config(DEFAULT, overrides="window.length_s=2.5,confirm.min_tests=3")
    assert config["window"]["length_s"] == 2.5
    assert config["confirm"]["min_tests"] == 3
    # untouched keys keep their file value
    assert config["window"]["overlap"] == 0.5


def test_override_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PFD_OVERRIDE", "track.max_age=7")
    config = load_config(DEFAULT)
    assert config["track"]["max_age"] == 7


def test_missing_file_raises() -> None:
    with pytest.raises(ConfigError, match="not found"):
        load_config(ROOT / "configs" / "nope.yaml", overrides="")


def test_unknown_key_raises(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("capture:\n  fps_fallbak: 30\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="unknown config key"):
        load_config(bad, overrides="")


def test_unknown_section_raises(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("captur:\n  fps_fallback: 30\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="unknown config"):
        load_config(bad, overrides="")


def test_empty_file_raises(tmp_path: Path) -> None:
    empty = tmp_path / "empty.yaml"
    empty.write_text("", encoding="utf-8")
    with pytest.raises(ConfigError, match="empty"):
        load_config(empty, overrides="")
