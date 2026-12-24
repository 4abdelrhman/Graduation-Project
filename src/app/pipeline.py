"""Pipeline entry point.

Phase 2 adds tracking and pose. Use --detect-only to reproduce Phase 1.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

from src import __version__
from src.common.config import ConfigError, load_config
from src.common.jsonl import write_records
from src.common.logging import get_logger
from src.common.types import FrameRecord, empty_joints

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
    parser.add_argument("--detect-only", action="store_true", help="Run the Phase 1 detector only")
    parser.add_argument("--no-overlay", action="store_true", help="Skip the annotated MP4")
    return parser


def _infer_ids(video_path: str | Path) -> tuple[str, str]:
    path = Path(video_path)
    video_id = path.stem
    match = re.search(r"(?<![a-z0-9])(s\d+)(?![a-z0-9])", video_id.lower())
    subject_id = match.group(1) if match else "unknown"
    return video_id, subject_id


def _iter_frame_records(
    *,
    video_path: str | Path,
    config: dict[str, Any],
    max_frames: int | None,
) -> Iterator[FrameRecord]:
    # Lazy imports keep config-only runs lightweight and make dependency errors clear.
    from src.capture.playback import iter_frames
    from src.detect.yolo_person import PersonDetector

    capture_cfg = config.get("capture", {})
    detect_cfg = config.get("detect", {})

    fps_fallback = float(capture_cfg.get("fps_fallback", 30.0))
    cfg_max_frames = capture_cfg.get("max_frames")
    effective_max = max_frames if max_frames is not None else cfg_max_frames

    video_id, subject_id = _infer_ids(video_path)
    detector = PersonDetector(
        model_name=detect_cfg.get("model", "yolov8n.pt"),
        conf=float(detect_cfg.get("conf", 0.40)),
        iou=float(detect_cfg.get("iou", 0.50)),
        classes=detect_cfg.get("classes", [0]),
    )

    frames_read = 0
    frames_with_person = 0
    detections_total = 0
    conf_sum = 0.0
    effective_fps = fps_fallback

    for frame in iter_frames(video_path, max_frames=effective_max, fps_fallback=fps_fallback):
        frames_read += 1
        effective_fps = float(frame.fps)

        if frame.image is None:
            LOGGER.warning("frame decode failed at index=%d; emitting frame_ok=false", frame.index)
            yield FrameRecord(
                video_id=video_id,
                subject_id=subject_id,
                frame_index=frame.index,
                timestamp_s=frame.timestamp_s,
                fps=effective_fps,
                track_id=0,
                role="resident",
                bbox=(0.0, 0.0, 0.0, 0.0),
                bbox_conf=0.0,
                joints=empty_joints(),
                pose_valid=False,
                frame_ok=False,
            )
            continue

        detections = detector.detect(
            frame.image,
            frame_index=frame.index,
            timestamp_s=frame.timestamp_s,
        )
        if detections:
            frames_with_person += 1
        detections_total += len(detections)

        for detection in detections:
            conf_sum += detection.bbox_conf
            yield FrameRecord(
                video_id=video_id,
                subject_id=subject_id,
                frame_index=detection.frame_index,
                timestamp_s=detection.timestamp_s,
                fps=effective_fps,
                track_id=detection.track_id,
                role=detection.role,
                bbox=tuple(float(v) for v in detection.bbox),
                bbox_conf=float(detection.bbox_conf),
                joints=empty_joints(),
                pose_valid=False,
                frame_ok=True,
            )

    mean_conf = (conf_sum / detections_total) if detections_total else 0.0
    LOGGER.info(
        "frames_read=%d frames_with_person=%d detections=%d mean_bbox_conf=%.3f fps=%.3f",
        frames_read,
        frames_with_person,
        detections_total,
        mean_conf,
        effective_fps,
    )


def run(args: argparse.Namespace) -> int:
    """Execute the pipeline for the given arguments."""
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        LOGGER.error("configuration error: %s", exc)
        return 2

    LOGGER.info("configuration loaded: %d sections", len(config))

    if args.video is None:
        LOGGER.info("no --video given; nothing to process")
        return 0

    try:
        destination = Path(args.out)
        if (
            destination.suffix.lower() != ".jsonl"
            or destination.resolve() == Path(args.video).resolve()
        ):
            raise ValueError("Choose a separate .jsonl output file")
        if not Path(args.video).is_file():
            raise FileNotFoundError(args.video)
        if args.detect_only:
            stream = _iter_frame_records(
                video_path=args.video, config=config, max_frames=args.max_frames
            )
        else:
            from src.app.phase2 import records
            from src.capture.playback import iter_frames

            capture = config["capture"]
            limit = args.max_frames if args.max_frames is not None else capture["max_frames"]
            frames = iter_frames(args.video, max_frames=limit, fps_fallback=capture["fps_fallback"])
            if (
                not args.no_overlay
                and (destination.parent / "skeleton_overlay.mp4").resolve()
                == Path(args.video).resolve()
            ):
                raise ValueError("Use a different folder for the overlay")
            stream = records(
                frames, config, *_infer_ids(args.video), destination.parent, not args.no_overlay
            )
        count = write_records(destination, stream)
    except FileNotFoundError as exc:
        LOGGER.error("%s", exc)
        return 2
    except (ImportError, ValueError, OSError) as exc:
        LOGGER.error("pipeline failed: %s", exc)
        return 2

    LOGGER.info("wrote %d frame records to %s", count, args.out)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.video is None and args.config is None and not argv:
        parser.print_help()
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
