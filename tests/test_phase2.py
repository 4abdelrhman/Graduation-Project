import json
from pathlib import Path

import jsonschema
import numpy as np

from src.app import phase2
from src.capture.playback import Frame
from src.common.config import load_config
from src.common.types import Detection


def test_gap_and_contract(tmp_path, monkeypatch):
    class Model:
        def __init__(self, config):
            pass

        def estimate(self, img, bbox):
            return np.ones((33, 3)) if img.any() else None

        def close(self):
            pass

    def update(self, f):
        return [Detection(f.index, f.timestamp_s, (0, 0, 10, 10), 0.9, 1)] if f.index < 2 else []

    monkeypatch.setattr(phase2, "PoseEstimator", Model)
    monkeypatch.setattr(phase2.Tracker, "update", update)
    frames = [
        Frame(i, i / 30, 30, img)
        for i, img in enumerate([np.ones(1), np.zeros(1), None, np.ones(1)])
    ]
    rows = list(phase2.records(frames, load_config(), "v", "s", tmp_path, False))
    assert len(rows) == 4
    assert rows[0].pose_valid and not rows[1].pose_valid
    assert rows[1].joints[0] == [1, 1, 0]
    assert not rows[2].frame_ok and rows[3].frame_ok and rows[3].track_id == 0
    schema = json.loads(Path("contracts/frame.schema.json").read_text())
    for row in rows:
        jsonschema.validate(row.to_dict(), schema)
    report = json.loads((tmp_path / "quality.json").read_text())
    assert report["pose_failure_rate"] == 0.75 and report["dominant_track_coverage"] == 0.5
