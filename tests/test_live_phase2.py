import time
from threading import Event

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
from scripts import live_phase2 as live  # noqa: E402
from src.common.types import FrameRecord  # noqa: E402


def test_camera_lifecycle(monkeypatch):
    released = Event()

    class Fake:
        def isOpened(self):
            return True

        def get(self, key):
            return 0

        def read(self):
            time.sleep(0.005)
            return True, np.zeros((48, 64, 3), dtype=np.uint8)

        def release(self):
            released.set()

    monkeypatch.setattr(cv2, "VideoCapture", lambda i: Fake())
    frames = live.Camera(0).frames()
    a, b = next(frames), next(frames)
    frames.close()
    assert released.is_set() and b.timestamp_s > a.timestamp_s
    assert a.fps == 30 and b.index == 1


def test_unavailable_camera(monkeypatch):
    class Blocked:
        def isOpened(self):
            return False

        def release(self):
            pass

    monkeypatch.setattr(cv2, "VideoCapture", lambda i: Blocked())
    with pytest.raises(OSError, match="Cannot open"):
        next(live.Camera(0).frames())


def test_preview_and_exit(monkeypatch, tmp_path):
    images = []
    keys = iter([-1, -1, ord("q")])
    monkeypatch.setattr(cv2, "imshow", lambda _, img: images.append(img))
    monkeypatch.setattr(cv2, "waitKey", lambda _: next(keys))
    monkeypatch.setattr(cv2, "getWindowProperty", lambda *args: 1)
    view = live.Preview(tmp_path)
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    for i, y in enumerate([100, 135, 136]):
        points = [[100, y, 1] for _ in range(17)]
        row = FrameRecord(
            "cam",
            "unknown",
            i,
            i / 10,
            10,
            1,
            "resident",
            (50, 60, 100, 100),
            0.9,
            points,
            True,
            True,
        )
        keep = view(live.Frame(i, i / 10, 10, img), [row])
        assert keep == (i < 2)
    assert view.count == 1
    assert images[0][0, 0, 1] > images[0][0, 0, 2]
    assert images[1][0, 0, 2] > images[1][0, 0, 1]
    assert not img.any()
    assert len((tmp_path / "events.jsonl").read_text().splitlines()) == 1
