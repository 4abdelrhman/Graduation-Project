"""Live laptop/webcam person detection preview (Phase 1).

Opens a camera, runs YOLO person detection on each frame, and draws bounding
boxes. Press 'q' to quit.

Optionally saves JSONL FrameRecord metadata (no images/video) to results/.

Usage:
    python scripts/live_camera.py
    python scripts/live_camera.py --camera 1
    python scripts/live_camera.py --save-json
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Any

import cv2

from src.common.jsonl import write_records
from src.common.types import FrameRecord, empty_joints
from src.detect.yolo_person import PersonDetector


def _next_json_path(json_dir: Path, base_name: str = "webcam") -> Path:
    """Return the next non-existing path like webcam_1.jsonl, webcam_2.jsonl, ..."""
    json_dir.mkdir(parents=True, exist_ok=True)
    n = 1
    while True:
        candidate = json_dir / f"{base_name}_{n}.jsonl"
        if not candidate.exists():
            return candidate
        n += 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Live camera person detection preview.")
    parser.add_argument(
        "--camera",
        type=int,
        default=0,
        help="Camera index (default: 0 = built-in laptop camera; try 1 for external)",
    )
    parser.add_argument("--model", default="yolov8n.pt", help="YOLO model name/path")
    parser.add_argument("--conf", type=float, default=0.40, help="Detection confidence threshold")
    parser.add_argument("--iou", type=float, default=0.50, help="NMS IoU threshold")
    parser.add_argument(
        "--max-frames",
        type=int,
        default=None,
        help="Optional limit; otherwise runs until 'q' is pressed",
    )
    parser.add_argument(
        "--save-json",
        action="store_true",
        help="Save JSONL detection records (no images) to --json-dir",
    )
    parser.add_argument(
        "--json-dir",
        default="results/json",
        help="Directory for JSONL output when --save-json is set (default: results/json)",
    )
    parser.add_argument(
        "--json-name",
        default="webcam",
        help="Base name for auto-numbered JSON files (default: webcam -> webcam_1.jsonl)",
    )
    parser.add_argument(
        "--json-out",
        default=None,
        help="Explicit JSONL output path (overrides --save-json auto-naming)",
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

    detector = PersonDetector(args.model, conf=args.conf, iou=args.iou, classes=[0])
    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise SystemExit(f"could not open camera index {args.camera} (try --camera 1)")

    reported_fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    fps = reported_fps if reported_fps > 0 else 30.0

    save_json = bool(args.save_json or args.json_out)
    json_out: Path | None = None
    if save_json:
        json_out = (
            Path(args.json_out)
            if args.json_out
            else _next_json_path(Path(args.json_dir), args.json_name)
        )
        json_out.parent.mkdir(parents=True, exist_ok=True)

    video_id = json_out.stem if json_out is not None else "webcam"
    subject_id = "unknown"

    window = f"PFD live camera ({args.camera}) - press q to quit"
    started = time.time()
    frame_index = 0
    detections_total = 0
    conf_sum = 0.0
    records: list[dict[str, Any]] = []

    try:
        while True:
            if args.max_frames is not None and frame_index >= args.max_frames:
                break

            ok, frame = cap.read()
            if not ok:
                print("camera read failed; stopping")
                break

            timestamp_s = time.time() - started
            detections = detector.detect(frame, frame_index=frame_index, timestamp_s=timestamp_s)
            detections_total += len(detections)

            if save_json:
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
                    records.append(
                        _frame_record(
                            video_id=video_id,
                            subject_id=subject_id,
                            frame_index=frame_index,
                            timestamp_s=timestamp_s,
                            fps=fps,
                            frame_ok=True,
                        ).to_dict()
                    )

            for det in detections:
                x, y, w, h = (int(round(v)) for v in det.bbox)
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                label = f"person {det.bbox_conf:.2f}"
                cv2.putText(
                    frame,
                    label,
                    (x, max(20, y - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2,
                    cv2.LINE_AA,
                )

            cv2.putText(
                frame,
                f"frame={frame_index} t={timestamp_s:.1f}s dets={len(detections)} (q to quit)",
                (10, 24),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )

            cv2.imshow(window, frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break

            frame_index += 1
    finally:
        cap.release()
        cv2.destroyAllWindows()

    elapsed = max(time.time() - started, 1e-6)
    approx_fps = frame_index / elapsed
    mean_conf = (conf_sum / detections_total) if detections_total else 0.0

    if json_out is not None:
        count = write_records(json_out, records)
        print(f"saved json: {json_out} ({count} records)")

    print(
        f"stopped: frames={frame_index} detections={detections_total} "
        f"mean_conf={mean_conf:.3f} elapsed={elapsed:.1f}s approx_fps={approx_fps:.2f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
