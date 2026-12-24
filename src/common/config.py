"""Configuration loading.

The single source of tunables is ``configs/default.yaml``. Modules never hard-code a
threshold; they read it from the config.

Two escape hatches exist for local runs and CI:

* ``PFD_CONFIG`` — path to a different config file.
* ``PFD_OVERRIDE`` — comma-separated dotted overrides, e.g.
  ``PFD_OVERRIDE="window.length_s=2.5,confirm.min_tests=3"``.

Unknown keys fail loudly. A typo in a YAML key is a silent behaviour change otherwise,
and silent behaviour changes are how a threshold quietly stops being applied.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

#: Default config location, relative to the repository root.
DEFAULT_CONFIG_PATH = Path("configs") / "default.yaml"

#: Canonical key tree. A set means "leaf keys"; a dict means "nested section".
KNOWN_KEYS: dict[str, Any] = {
    "capture": {"fps_fallback", "max_frames"},
    "detect": {"model", "conf", "iou", "classes"},
    "track": {"mode", "tracker", "max_age", "low_conf"},
    "pose": {
        "model",
        "min_detection_confidence",
        "min_tracking_confidence",
        "visibility_threshold",
        "joints",
        "kalman",
    },
    "window": {"length_s", "overlap", "min_fill", "motion_gate"},
    "model": {
        "name",
        "input",
        "checkpoint",
        "seed",
        "batch_size",
        "epochs",
        "learning_rate",
    },
    "confirm": {
        "candidate_thr",
        "p_thr",
        "min_tests",
        "inactivity_s",
        "descent_v_thr",
        "cooldown_s",
    },
    "assess": {"low_conf_thr", "provisional"},
    "alerts": {"v1_target_s", "v2_target_s", "channels"},
    "storage": {"event_store", "sqlite_path", "postgres_url"},
    "privacy": {"store_raw_video", "redact_display"},
}

#: Nested sections whose leaf keys are also checked.
NESTED_KEYS: dict[str, set[str]] = {
    "pose.kalman": {"enabled", "process_noise", "measurement_noise"},
    "window.motion_gate": {"enabled", "energy_thr"},
}


class ConfigError(ValueError):
    """Raised when the configuration is missing, malformed, or contains unknown keys."""


def _check_section(section: str, tree: dict[str, Any]) -> None:
    allowed = NESTED_KEYS.get(section) or KNOWN_KEYS.get(section)
    if allowed is None:
        raise ConfigError(f"unknown config section: {section!r}")
    for key, value in tree.items():
        if isinstance(value, dict):
            _check_section(f"{section}.{key}", value)
            continue
        if key not in allowed:
            raise ConfigError(f"unknown config key: {section}.{key!r}")


def _check_keys(config: dict[str, Any]) -> None:
    for section, value in config.items():
        if not isinstance(value, dict):
            raise ConfigError(f"top-level key {section!r} must be a section (mapping)")
        _check_section(section, value)


def _set_dotted(tree: dict[str, Any], dotted: str, value: Any) -> None:
    parts = dotted.split(".")
    node = tree
    for part in parts[:-1]:
        child = node.get(part)
        if not isinstance(child, dict):
            raise ConfigError(f"cannot override {dotted!r}: {part!r} is not a section")
        node = child
    node[parts[-1]] = value


def _apply_env_overrides(config: dict[str, Any], override: str | None = None) -> None:
    raw = override if override is not None else os.environ.get("PFD_OVERRIDE", "")
    if not raw.strip():
        return
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        if "=" not in item:
            raise ConfigError(f"PFD_OVERRIDE entry {item!r} is not key=value")
        key, _, value = item.partition("=")
        try:
            parsed = yaml.safe_load(value)
        except yaml.YAMLError as exc:  # pragma: no cover - defensive
            raise ConfigError(f"PFD_OVERRIDE value for {key!r} is not valid YAML") from exc
        _set_dotted(config, key.strip(), parsed)


def load_config(
    path: str | Path | None = None,
    *,
    overrides: str | None = None,
    validate: bool = True,
) -> dict[str, Any]:
    """Load the YAML config, apply ``PFD_OVERRIDE``, and validate the key tree.

    Args:
        path: config file to load. Defaults to ``PFD_CONFIG`` or ``configs/default.yaml``.
        overrides: dotted ``key=value`` list. Defaults to the ``PFD_OVERRIDE`` env var.
        validate: set to ``False`` only in tests that deliberately load a bad tree.

    Raises:
        ConfigError: the file is missing, empty, not a mapping, or has unknown keys.
    """
    resolved = Path(path or os.environ.get("PFD_CONFIG") or DEFAULT_CONFIG_PATH)
    if not resolved.is_file():
        raise ConfigError(f"config file not found: {resolved}")
    try:
        loaded = yaml.safe_load(resolved.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"config file is not valid YAML: {resolved}") from exc
    if not isinstance(loaded, dict) or not loaded:
        raise ConfigError(f"config file is empty or not a mapping: {resolved}")

    config: dict[str, Any] = loaded
    _apply_env_overrides(config, overrides)
    if validate:
        _check_keys(config)
    return config


__all__ = [
    "DEFAULT_CONFIG_PATH",
    "KNOWN_KEYS",
    "NESTED_KEYS",
    "ConfigError",
    "load_config",
]
