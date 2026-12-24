"""Guard against accidental dependency version drift in local environments."""

import importlib.metadata
import re
import tomllib
from pathlib import Path

import pytest


def test_installed_pinned_dependencies_match_pyproject():
    root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf8"))["project"]
    groups = [project["dependencies"], *project["optional-dependencies"].values()]
    pins = {}
    for group in groups:
        for requirement in group:
            match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([^;]+)", requirement)
            if match:
                pins[match.group(1).lower()] = match.group(2)

    checked = []
    mismatches = []
    for name, expected in sorted(pins.items()):
        try:
            installed = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            continue
        checked.append(name)
        if installed.split("+", 1)[0] != expected:
            mismatches.append(f"{name}: expected {expected}, found {installed}")
    if not checked:
        pytest.skip("no pinned project dependencies installed")
    assert not mismatches, "Dependency version drift: " + "; ".join(mismatches)
