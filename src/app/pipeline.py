"""Pipeline entry point.

Phase 0 ships the CLI surface and the wiring contract only; the stages it calls are
implemented on their own phase branches. Running it with no arguments prints usage and
exits 0, which is what the Phase 0 acceptance check asserts.

Usage::

    python -m src.app.pipeline --help
    python -m src.app.pipeline --video data/raw/upfall/.../video.mp4 --out results/frames.jsonl
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from src import __version__
from src.common.config import ConfigError, load_config
from src.common.logging import get_logger

LOGGER = get_logger(__name__)

PROG = "pfd"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROG,
        description=(
            "Camera-based patient fall detection. Capture a video, detect people, track "
            "them, estimate pose, window the motion, classify, confirm, assess and alert."
        ),
        epilog="See PLAN.md and phases/ for the phase-by-phase specification.",
    )
    parser.add_argument("--version", action="version", version=f"{PROG} {__version__}")
    parser.add_argument(
        "--config",
        default=None,
        help="path to a YAML config (default: PFD_CONFIG or configs/default.yaml)",
    )
    parser.add_argument(
        "--video",
        default=None,
        help="video file to replay; omit to only validate the configuration",
    )
    parser.add_argument(
        "--out",
        default="results/frames.jsonl",
        help="destination JSONL for frame records (default: results/frames.jsonl)",
    )
    parser.add_argument(
        "--max-frames",
        type=int,
        default=None,
        help="stop after N frames; overrides capture.max_frames",
    )
    return parser


def run(args: argparse.Namespace) -> int:
    """Execute the pipeline for the given arguments.

    Returns:
        Process exit code.

    Phase 0 implements configuration loading only. Capture and detection arrive in
    Phase 1; until then a ``--video`` run exits 2 with an explicit message rather than
    pretending to succeed.
    """
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        LOGGER.error("configuration error: %s", exc)
        return 2

    LOGGER.info("configuration loaded: %d sections", len(config))

    if args.video is None:
        LOGGER.info("no --video given; nothing to process")
        return 0

    LOGGER.error(
        "video processing is not implemented on this branch yet — it lands in Phase 1 "
        "(phases/01-capture-detection/PLAN.md)"
    )
    return 2


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.video is None and args.config is None and not argv:
        parser.print_help()
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
