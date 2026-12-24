from types import SimpleNamespace

import numpy as np

from src.capture.playback import Frame
from src.common.config import load_config
from src.track.bytetrack_wrapper import Tracker


def test_single_multi_and_expiry():
    cfg = load_config()
    tracker = Tracker(cfg["detect"], dict(cfg["track"], max_age=2))
    boxes = SimpleNamespace(
        id=np.array([7, 9]), xyxy=np.array([[0, 0, 8, 9], [2, 2, 7, 7]]), conf=np.array([0.6, 0.8])
    )

    def track(img, **kwargs):
        assert kwargs["persist"] and kwargs["tracker"] == "bytetrack.yaml"
        assert kwargs["conf"] == 0.10
        return [SimpleNamespace(boxes=boxes)]

    tracker._model = SimpleNamespace(track=track)

    def run(i):
        return tracker.update(Frame(i, i / 30, 30, np.zeros((10, 10, 3))))

    (a,) = run(0)
    assert a.bbox_conf == 0.8 and a.role == "resident"
    assert run(1)[0].track_id == a.track_id
    tracker.mode = "multi"
    both = run(4)
    assert len(both) == 2 and all(d.role == "unknown" for d in both)
    assert both[1].track_id == a.track_id
    assert run(8)[1].track_id != a.track_id
    boxes.id = None
    assert run(9) == []
