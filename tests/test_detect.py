"""Detector tests (Phase 1).

These tests mock the YOLO model so they do not require weights/network.
"""

from __future__ import annotations

import pytest

np = pytest.importorskip("numpy")


class _FakeBoxes:
    def __init__(self, xyxy: list[list[float]], conf: list[float]) -> None:
        self.xyxy = np.array(xyxy, dtype=np.float32)
        self.conf = np.array(conf, dtype=np.float32)

    def __len__(self) -> int:
        return len(self.xyxy)


class _FakeResult:
    def __init__(self, xyxy: list[list[float]], conf: list[float]) -> None:
        self.boxes = _FakeBoxes(xyxy, conf) if xyxy else _FakeBoxes([], [])


class _FakeModel:
    def __init__(self, result: _FakeResult) -> None:
        self._result = result
        self.calls: list[dict[str, object]] = []

    def predict(self, frame: np.ndarray, **kwargs: object) -> list[_FakeResult]:
        self.calls.append({"shape": frame.shape, **kwargs})
        return [self._result]


def test_person_detector_returns_detection_in_bounds() -> None:
    from src.detect.yolo_person import PersonDetector

    frame = np.zeros((100, 200, 3), dtype=np.uint8)
    detector = PersonDetector("fake.pt", conf=0.4, iou=0.5, classes=[0])
    fake = _FakeModel(_FakeResult(xyxy=[[10, 20, 60, 90]], conf=[0.91]))
    detector._model = fake  # type: ignore[attr-defined]

    detections = detector.detect(frame, frame_index=3, timestamp_s=0.1)

    assert len(detections) == 1
    det = detections[0]
    assert det.frame_index == 3
    assert det.timestamp_s == pytest.approx(0.1)
    assert det.bbox == (10.0, 20.0, 50.0, 70.0)
    assert det.bbox_conf == pytest.approx(0.91)
    assert det.track_id == 0
    assert det.role == "resident"

    assert fake.calls[0]["conf"] == 0.4
    assert fake.calls[0]["iou"] == 0.5
    assert fake.calls[0]["classes"] == [0]


def test_person_detector_empty_frame_returns_empty() -> None:
    from src.detect.yolo_person import PersonDetector

    frame = np.zeros((100, 200, 3), dtype=np.uint8)
    detector = PersonDetector("fake.pt")
    detector._model = _FakeModel(_FakeResult(xyxy=[], conf=[]))  # type: ignore[attr-defined]

    assert detector.detect(frame, frame_index=0, timestamp_s=0.0) == []


def test_person_detector_clips_boxes_to_frame() -> None:
    from src.detect.yolo_person import PersonDetector

    frame = np.zeros((50, 60, 3), dtype=np.uint8)
    detector = PersonDetector("fake.pt")
    detector._model = _FakeModel(  # type: ignore[attr-defined]
        _FakeResult(xyxy=[[-10, -5, 100, 80]], conf=[0.5])
    )

    detections = detector.detect(frame, frame_index=1, timestamp_s=0.04)
    assert len(detections) == 1
    x, y, w, h = detections[0].bbox
    assert (x, y) == (0.0, 0.0)
    assert w == 60.0
    assert h == 50.0
