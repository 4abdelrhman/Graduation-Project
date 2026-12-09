"""Process a video: detect people, save JSONL records, save annotated video, and preview.

One command does everything:
- saves JSONL records to --json-dir/<video_stem>.jsonl
- saves annotated video to --video-dir/<video_stem>.mp4
- shows a live preview window while processing (press 'q' to stop early)

Usage:
    python scripts/run_video.py fall-01-cam0.mp4
    python scripts/run_video.py data/raw/fall-02-cam0.mp4 --no-show
    python scripts/run_video.py fall-01-cam0.mp4 --max-frames 60
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

import cv2

from src.capture.playback import iter_frames
from src.common.jsonl import write_records
from src.common.types import FrameRecord, empty_joints
from src.detect.yolo_person import PersonDetector


def _resolve_video(video: str, videos_dir: Path) -> Path:
    candidate = Path(video)
    if candidate.is_file():
        return candidate

    in_dir = videos_dir / video
    if in_dir.is_file():
        return in_dir

    # Allow passing just a stem like "fall-01-cam0"
    if not candidate.suffix:
        for ext in (".mp4", ".avi", ".mov", ".mkv"):
            match = videos_dir / f"{video}{ext}"
            if match.is_file():
                return match

    raise SystemExit(f"video not found: {video!r} (checked {candidate} and {in_dir})")


def _infer_ids(video_path: str | Path) -> tuple[str, str]:
    path = Path(video_path)
    video_id = path.stem
    match = re.search(r"(?<![a-z0-9])(s\d+)(?![a-z0-9])", video_id.lower())
    subject_id = match.group(1) if match else "unknown"
    return video_id, subject_id


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run person detection on a video: save JSONL + annotated video + preview."
    )
    parser.add_argument(
        "video",
        help="Video file name (looked up in --videos-dir) or a full/relative path",
    )
    parser.add_argument(
        "--videos-dir",
        default="data/raw",
        help="Directory to search when VIDEO is a name (default: data/raw)",
    )
    parser.add_argument(
        "--json-dir",
        default="results/json",
        help="Directory to save JSONL records (default: results/json)",
    )
    parser.add_argument(
        "--video-dir",
        default="results/videos",
        help="Directory to save annotated video (default: results/videos)",
    )
    parser.add_argument(
        "--json-out",
        default=None,
        help="Explicit JSONL output path (overrides --json-dir)",
    )
    parser.add_argument(
        "--video-out",
        default=None,
        help="Explicit annotated video output path (overrides --video-dir)",
    )
    parser.add_argument("--max-frames", type=int, default=None, help="Stop after N frames")
    parser.add_argument("--model", default="yolov8n.pt", help="YOLO model name/path")
    parser.add_argument("--conf", type=float, default=0.40, help="Detection confidence threshold")
    parser.add_argument("--iou", type=float, default=0.50, help="NMS IoU threshold")
    parser.add_argument(
        "--fps-fallback",
        type=float,
        default=30.0,
        help="FPS to use when video metadata is missing/invalid",
    )
    parser.add_argument(
        "--show",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Show a preview window while saving (default: --show). Press 'q' to stop early.",
    )
    return parser


def _frame_record(
    *,
    video_id: str,
    subject_id: str,
    frame_index: int,
    timestamp_s: float,
    fps: float,
    frame_ok: bool,
    bbox: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0),
    bbox_conf: float = 0.0,
) -> FrameRecord:
    return FrameRecord(
        video_id=video_id,
        subject_id=subject_id,
        frame_index=frame_index,
        timestamp_s=timestamp_s,
        fps=fps,
        track_id=0,
        role="resident",
        bbox=bbox,
        bbox_conf=bbox_conf,
        joints=empty_joints(),
        pose_valid=False,
        frame_ok=frame_ok,
    )


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    video_path = _resolve_video(args.video, Path(args.videos_dir))

    json_out = (
        Path(args.json_out) if args.json_out else Path(args.json_dir) / f"{video_path.stem}.jsonl"
    )
    video_out = (
        Path(args.video_out) if args.video_out else Path(args.video_dir) / f"{video_path.stem}.mp4"
    )
    json_out.parent.mkdir(parents=True, exist_ok=True)
    video_out.parent.mkdir(parents=True, exist_ok=True)

    video_id, subject_id = _infer_ids(video_path)
    detector = PersonDetector(args.model, conf=args.conf, iou=args.iou, classes=[0])

    records: list[dict[str, Any]] = []
    writer: cv2.VideoWriter | None = None
    frames_written = 0
    frames_read = 0
    detections_total = 0
    conf_sum = 0.0
    window = f"PFD - {video_path.name} (q to quit)"

    try:
        for frame in iter_frames(
            video_path, max_frames=args.max_frames, fps_fallback=args.fps_fallback
        ):
            frames_read += 1
            fps = float(frame.fps)

            if frame.image is None:
                records.append(
                    _frame_record(
                        video_id=video_id,
                        subject_id=subject_id,
                        frame_index=frame.index,
                        timestamp_s=frame.timestamp_s,
                        fps=fps,
                        frame_ok=False,
                    ).to_dict()
                )
                continue

            image = frame.image.copy()
            detections = detector.detect(
                image,
                frame_index=frame.index,
                timestamp_s=frame.timestamp_s,
            )
            detections_total += len(detections)

            if detections:
                for det in detections:
                    conf_sum += det.bbox_conf
                    records.append(
                        _frame_record(
                            video_id=video_id,
                            subject_id=subject_id,
                            frame_index=det.frame_index,
                            timestamp_s=det.timestamp_s,
                            fps=fps,
                            frame_ok=True,
                            bbox=tuple(float(v) for v in det.bbox),
                            bbox_conf=float(det.bbox_conf),
                        ).to_dict()
                    )
            else:
                # Keep one frame-level record so frame count is visible.
                records.append(
                    _frame_record(
                        video_id=video_id,
                        subject_id=subject_id,
                        frame_index=frame.index,
                        timestamp_s=frame.timestamp_s,
                        fps=fps,
                        frame_ok=True,
                    ).to_dict()
                )

            # Draw annotations for the saved/preview video.
            for det in detections:
                x, y, w, h = (int(round(v)) for v in det.bbox)
                cv2.rectangle(image, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(
                    image,
                    f"person {det.bbox_conf:.2f}",
                    (x, max(20, y - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 255, 0),
                    2,
                    cv2.LINE_AA,
                )

            cv2.putText(
                image,
                f"frame={frame.index} t={frame.timestamp_s:.2f}s dets={len(detections)}",
                (10, 24),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )

            if writer is None:
                height, width = image.shape[:2]
                fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                writer = cv2.VideoWriter(str(video_out), fourcc, fps, (width, height))
                if not writer.isOpened():
                    raise SystemExit(f"could not open video writer for: {video_out}")

            writer.write(image)
            frames_written += 1

            if args.show:
                cv2.imshow(window, image)
                if (cv2.waitKey(1) & 0xFF) == ord("q"):
                    print("stopped early by user (q). partial outputs will be saved.")
                    break
    finally:
        if writer is not None:
            writer.release()
        if args.show:
            cv2.destroyAllWindows()

    json_count = write_records(json_out, records)
    mean_conf = (conf_sum / detections_total) if detections_total else 0.0
    print(f"video: {video_path}")
    print(f"saved json:  {json_out} ({json_count} records)")
    print(f"saved video: {video_out} ({frames_written} frames)")
    print(
        f"summary: frames_read={frames_read} detections={detections_total} "
        f"mean_conf={mean_conf:.3f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
