"""Logging setup.

One format, one level knob (``PFD_LOG_LEVEL``), no per-module handler soup.
"""

from __future__ import annotations

import logging
import os

LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%dT%H:%M:%S"

DEFAULT_LEVEL = "INFO"

_CONFIGURED = False


def _level_from_env() -> int:
    raw = os.environ.get("PFD_LOG_LEVEL", DEFAULT_LEVEL).upper()
    level = logging.getLevelName(raw)
    return level if isinstance(level, int) else logging.INFO


def configure_logging(level: str | int | None = None) -> None:
    """Configure the root handler once. Safe to call repeatedly."""
    global _CONFIGURED
    if _CONFIGURED:
        return
    resolved = level if level is not None else _level_from_env()
    logging.basicConfig(level=resolved, format=LOG_FORMAT, datefmt=DATE_FORMAT)
    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced logger with the project format applied."""
    configure_logging()
    return logging.getLogger(name)


__all__ = ["DATE_FORMAT", "DEFAULT_LEVEL", "LOG_FORMAT", "configure_logging", "get_logger"]
