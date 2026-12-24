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


def test_three_clip_cli(tmp_path, monkeypatch):
    import sys

    from scripts import check_phase2
    from src.common.jsonl import write_records

    def simulate(args):
        out = Path(args[-1])
        fall = out.parent.name == "fall"
        report = dict(
            frames=8,
            records=8,
            mode="single",
            decode_errors=0,
            coverage_pass=True,
            jitter_pass=True,
            pose_failure_rate=0.0,
        )
        rows = []
        for i in range(8):
            pts = [[10, 20 + i * (6 if fall else 0), 1] for _ in range(17)]
            rows.append(
                dict(
                    video_id=out.parent.name,
                    track_id=1,
                    subject_id="s",
                    frame_ok=True,
                    pose_valid=True,
                    joints=pts,
                    bbox=[0, 0, 50, 100],
                    timestamp_s=i / 10,
                )
            )
        write_records(out, rows)
        out.with_name("quality.json").write_text(json.dumps(report))
        return 0

    monkeypatch.setattr(check_phase2, "pipeline", simulate)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PYTHONPATH", str(Path(__file__).resolve().parents[1]))
    args = ["check_phase2"]
    for name in ("fall", "adl", "held-out"):
        p = tmp_path / (name + ".avi")
        p.touch()
        args.extend(["--" + name, str(p)])
    monkeypatch.setattr(sys, "argv", args)
    assert check_phase2.main() == 0
    result = json.loads(next(tmp_path.rglob("summary.json")).read_text())
    assert result["clips"]["fall"]["candidates"] == 1
    assert result["clips"]["adl"]["candidates"] == 0
