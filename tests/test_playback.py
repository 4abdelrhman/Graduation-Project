"""Playback tests (Phase 1).

Uses synthetic videos generated with OpenCV.
"""

from __future__ import annotations

from pathlib import Path

import pytest

cv2 = pytest.importorskip("cv2")
np = pytest.importorskip("numpy")


def _make_video(
    path: Path, *, frames: int = 10, fps: int = 10, size: tuple[int, int] = (64, 48)
) -> Path:
    width, height = size
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, float(fps), (width, height))
    assert writer.isOpened(), "test VideoWriter failed to open"
    for i in range(frames):
        frame = np.full((height, width, 3), i, dtype=np.uint8)
        writer.write(frame)
    writer.release()
    return path


def test_iter_frames_yields_timestamps_from_frame_index(tmp_path: Path) -> None:
    from src.capture.playback import iter_frames

    video = _make_video(tmp_path / "clip.mp4", frames=10, fps=10)
    frames = list(iter_frames(video, fps_fallback=30.0))

    assert [f.index for f in frames] == list(range(10))
    assert [f.timestamp_s for f in frames] == pytest.approx([i / 10.0 for i in range(10)])
    assert all(abs(f.timestamp_s - (f.index / f.fps)) < 1e-6 for f in frames)
    assert all(f.image is not None and f.image.shape[:2] == (48, 64) for f in frames)


def test_iter_frames_respects_max_frames(tmp_path: Path) -> None:
    from src.capture.playback import iter_frames

    video = _make_video(tmp_path / "clip.mp4", frames=10, fps=10)
    frames = list(iter_frames(video, max_frames=4, fps_fallback=30.0))

    assert len(frames) == 4
    assert [f.index for f in frames] == [0, 1, 2, 3]


def test_iter_frames_missing_file_raises() -> None:
    from src.capture.playback import iter_frames

    with pytest.raises(FileNotFoundError):
        list(iter_frames("nope-does-not-exist.mp4"))


def test_iter_frames_releases_capture_handle(tmp_path: Path) -> None:
    from src.capture.playback import iter_frames

    video = _make_video(tmp_path / "clip.mp4", frames=3, fps=10)
    # Exhaust iterator (generator should close capture in finally).
    frames = list(iter_frames(video))
    assert len(frames) == 3

    # Windows would fail to remove an open file; this checks release happened.
    video.unlink()
    assert not video.exists()
