"""Smoke tests: the package imports, has a version, and the CLI answers."""

from __future__ import annotations

import pytest

import src
from src.app.pipeline import build_parser, main


def test_version_exists() -> None:
    assert isinstance(src.__version__, str)
    assert src.__version__.count(".") >= 1


@pytest.mark.parametrize(
    "module",
    [
        "src.common.types",
        "src.common.config",
        "src.common.logging",
        "src.common.jsonl",
        "src.app.pipeline",
    ],
)
def test_core_modules_import(module: str) -> None:
    __import__(module)


def test_parser_builds() -> None:
    parser = build_parser()
    assert parser.prog == "pfd"


def test_cli_version_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert "0.1.0" in capsys.readouterr().out


def test_cli_without_arguments_prints_help(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 0
    out = capsys.readouterr().out
    assert "usage:" in out.lower()


def test_cli_video_is_not_implemented_yet() -> None:
    # Phase 1 replaces this; until then the CLI must fail loudly rather than silently.
    assert main(["--video", "does-not-exist.mp4"]) == 2
