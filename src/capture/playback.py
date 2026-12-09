"""Video file playback.

Frames are yielded in memory only. Timestamps are derived from frame index and fps,
never wall-clock time.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np


@dataclass(slots=True)
class Frame:
    """One decoded video frame held in memory.

    ``image`` is ``None`` when the frame could not be decoded but the stream continued.
    """

    index: int
    timestamp_s: float
    fps: float
    image: np.ndarray | None


def _import_cv2() -> Any:
    try:
        import cv2  # type: ignore[import-not-found]
    except ImportError as exc:  # pragma: no cover - exercised in vision envs
        raise ImportError(
            "opencv-python is required for video playback. Install it with: "
            'pip install -e ".[vision]"'
        ) from exc
    return cv2


def _resolve_fps(reported_fps: float, fallback_fps: float) -> float:
    if reported_fps > 0 and np.isfinite(reported_fps):
        return float(reported_fps)
    if fallback_fps <= 0:
        raise ValueError(f"capture.fps_fallback must be > 0, got {fallback_fps!r}")
    return float(fallback_fps)


def iter_frames(
    path: str | Path,
    *,
    max_frames: int | None = None,
    fps_fallback: float = 30.0,
) -> Iterator[Frame]:
    """Yield decoded frames from a video file.

    Args:
        path: Video file path.
        max_frames: Stop after this many frame positions (decoded or failed).
        fps_fallback: Used when container fps metadata is missing or invalid.

    Yields:
        :class:`Frame` objects with ``timestamp_s = index / fps``.

    Raises:
        FileNotFoundError: The path does not exist.
        ValueError: The file cannot be opened/read as video, or arguments are invalid.
    """
    if max_frames is not None and max_frames < 0:
        raise ValueError(f"max_frames must be >= 0, got {max_frames!r}")

    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"video file not found: {source}")

    cv2 = _import_cv2()
    capture = cv2.VideoCapture(str(source))
    if not capture.isOpened():
        capture.release()
        raise ValueError(f"could not open video file: {source}")

    fps = _resolve_fps(float(capture.get(cv2.CAP_PROP_FPS)), float(fps_fallback))
    frame_index = 0
    consecutive_failures = 0

    try:
        while True:
            if max_frames is not None and frame_index >= max_frames:
                break

            ok, image = capture.read()
            if not ok:
                # Distinguish end-of-stream from a decode glitch: if the capture still
                # reports frames ahead, treat this as a transient decode failure.
                pos = float(capture.get(cv2.CAP_PROP_POS_FRAMES))
                total = float(capture.get(cv2.CAP_PROP_FRAME_COUNT))
                if total > 0 and pos < total and consecutive_failures < 3:
                    consecutive_failures += 1
                    capture.set(cv2.CAP_PROP_POS_FRAMES, pos + 1)
                    timestamp_s = frame_index / fps
                    frame_index += 1
                    yield Frame(index=frame_index - 1, timestamp_s=timestamp_s, fps=fps, image=None)
                    continue
                break

            consecutive_failures = 0
            timestamp_s = frame_index / fps
            yield Frame(index=frame_index, timestamp_s=timestamp_s, fps=fps, image=image)
            frame_index += 1
    finally:
        capture.release()


__all__ = ["Frame", "iter_frames"]
