"""Pipeline integration tests (Phase 1)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

cv2 = pytest.importorskip("cv2")
np = pytest.importorskip("numpy")


def _make_video(
    path: Path, *, frames: int = 5, fps: int = 10, size: tuple[int, int] = (64, 48)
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


class _FakeDetector:
    def __init__(self, *args: object, **kwargs: object) -> None:
        pass

    def detect(self, frame: np.ndarray, *, frame_index: int, timestamp_s: float):  # noqa: ANN201
        from src.common.types import Detection

        # Return one fake person box for every frame.
        h, w = frame.shape[:2]
        return [
            Detection(
                frame_index=frame_index,
                timestamp_s=timestamp_s,
                bbox=(1.0, 2.0, float(w - 2), float(h - 2)),
                bbox_conf=0.9,
                track_id=0,
                role="resident",
            )
        ]


def test_pipeline_writes_jsonl_for_video(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import src.detect.yolo_person as yolo_person
    from src.app.pipeline import main

    monkeypatch.setattr(yolo_person, "PersonDetector", _FakeDetector)

    video = _make_video(tmp_path / "upfall_s03_a02.mp4", frames=5, fps=10)
    out = tmp_path / "frames.jsonl"

    code = main(["--detect-only", "--video", str(video), "--out", str(out)])

    assert code == 0
    lines = out.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 5

    records = [json.loads(line) for line in lines]
    assert [r["frame_index"] for r in records] == [0, 1, 2, 3, 4]
    assert [r["timestamp_s"] for r in records] == pytest.approx([0.0, 0.1, 0.2, 0.3, 0.4])
    assert all(r["fps"] == 10.0 for r in records)
    assert all(r["video_id"] == "upfall_s03_a02" for r in records)
    assert all(r["subject_id"] == "s03" for r in records)
    assert all(r["track_id"] == 0 for r in records)
    assert all(r["role"] == "resident" for r in records)
    assert all(r["pose_valid"] is False for r in records)
    assert all(r["frame_ok"] is True for r in records)
    assert all(len(r["joints"]) == 17 for r in records)
    assert all(r["bbox"] == [1.0, 2.0, 62.0, 46.0] for r in records)


def test_pipeline_corrupt_video_exits_nonzero(tmp_path: Path) -> None:
    from src.app.pipeline import main

    bad = tmp_path / "broken.mp4"
    bad.write_bytes(b"this is not a video")

    code = main(["--video", str(bad), "--out", str(tmp_path / "out.jsonl")])
    assert code == 2


def test_pipeline_missing_video_exits_nonzero(tmp_path: Path) -> None:
    from src.app.pipeline import main

    code = main(["--video", str(tmp_path / "missing.mp4"), "--out", str(tmp_path / "out.jsonl")])
    assert code == 2
