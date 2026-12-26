import time
from pathlib import Path
from threading import Event

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
from scripts import run_video as live  # noqa: E402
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
    sizes = []
    keys = iter([-1, -1, ord("q")])
    monkeypatch.setattr(cv2, "imshow", lambda _, img: images.append(img))
    monkeypatch.setattr(cv2, "resizeWindow", lambda _, w, h: sizes.append((w, h)))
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
    assert sizes == [(640, 522)]
    assert images[0][0, 0, 1] > images[0][0, 0, 2]
    assert images[1][0, 0, 2] > images[1][0, 0, 1]
    assert not img.any()
    assert len((tmp_path / "events.jsonl").read_text().splitlines()) == 1


def test_video_folder_is_stable_and_isolated(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    first = tmp_path / "one" / "clip.mp4"
    second = tmp_path / "two" / "clip.mp4"
    first.parent.mkdir()
    second.parent.mkdir()
    first.touch()
    second.touch()

    folder = live._video_folder(first)
    assert folder == live._video_folder(first)
    assert folder.parent == Path("results") / "videos"
    assert folder.name.startswith("clip-")
    assert len(folder.name.rsplit("-", 1)[1]) == 8
    assert folder != live._video_folder(second)


def test_prepare_folder_clears_old_outputs(tmp_path):
    folder = tmp_path / "video"
    folder.mkdir()
    for name in ("frames.jsonl", "quality.json", "events.jsonl"):
        (folder / name).write_text("old\n")
    (folder / "notes.txt").write_text("keep\n")

    live._prepare_folder(folder)

    assert not (folder / "frames.jsonl").exists()
    assert not (folder / "quality.json").exists()
    assert (folder / "events.jsonl").read_text() == ""
    assert (folder / "notes.txt").read_text() == "keep\n"


class _FakePreview:
    def __init__(self, folder, show):
        self.folder = folder
        self.show = False
        self.count = 0


def _fake_records(frames, config, video_id, subject_id, folder, overlay=False, preview=None):
    if folder:
        (folder / "quality.json").write_text("{}")
    for frame in frames:
        yield {"video_id": video_id, "frame_index": frame.index}


def test_video_auto_saves_and_clears_previous_run(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"fake")
    folder = live._video_folder(video)
    folder.mkdir(parents=True)
    (folder / "events.jsonl").write_text("stale\n")

    def fake_frames(path):
        yield live.Frame(0, 0.0, 10.0, None)

    monkeypatch.setattr(live, "iter_frames", fake_frames)
    monkeypatch.setattr(live, "records", _fake_records)
    monkeypatch.setattr(live, "Preview", _FakePreview)
    monkeypatch.setattr(live, "load_config", lambda: {})

    assert live.main([str(video), "--headless"]) == 0
    assert str(folder) in capsys.readouterr().out
    assert (folder / "frames.jsonl").read_text().strip() == '{"video_id":"clip","frame_index":0}'
    assert (folder / "quality.json").read_text() == "{}"
    assert (folder / "events.jsonl").read_text() == ""


def test_camera_saves_only_with_save_json(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    class FakeCamera:
        def __init__(self, index):
            pass

        def frames(self):
            yield live.Frame(0, 0.0, 10.0, None)

    monkeypatch.setattr(live, "Camera", FakeCamera)
    monkeypatch.setattr(live, "records", _fake_records)
    monkeypatch.setattr(live, "Preview", _FakePreview)
    monkeypatch.setattr(live, "load_config", lambda: {})

    assert live.main([]) == 0
    assert not (tmp_path / "results").exists()
    assert live.main(["--save-json"]) == 0
    sessions = list((tmp_path / "results").glob("live-*"))
    assert len(sessions) == 1
    assert (sessions[0] / "frames.jsonl").exists()
    assert (sessions[0] / "quality.json").exists()
    assert (sessions[0] / "events.jsonl").exists()
