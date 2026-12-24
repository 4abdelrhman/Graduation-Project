import pytest

from scripts.walking_skeleton import candidates
from src.pose.quality import jitter, mean_visibility, pose_failure_rate


def row(i, y, tid=1):
    pts = [[0, y, 1] for _ in range(17)]
    pts[5] = pts[6] = [0, y - 10, 1]
    return dict(
        frame_index=i,
        video_id="v",
        subject_id="s",
        track_id=tid,
        joints=pts,
        pose_valid=True,
        timestamp_s=i / 10,
        frame_ok=True,
        bbox=[0, 0, 50, 100],
    )


def test_metrics():
    rows = [row(i, 10) for i in range(4)]
    assert jitter(rows) == 0
    assert mean_visibility(rows) == 1
    rows[2] = row(2, 12)
    assert jitter(rows) == pytest.approx(1.5)
    rows[2]["pose_valid"] = False
    assert pose_failure_rate(rows) == 0.25
    assert jitter(rows) is None
    assert jitter([row(0, 10), row(1, 30, 2), row(2, 11)]) is None


def test_demo():
    assert len(list(candidates([row(i, i * 6) for i in range(10)]))) == 1
    assert not list(candidates([row(i, i % 3) for i in range(30)]))
    assert not list(candidates([row(0, 0), row(1, 40, 2)]))
    assert not list(candidates([row(0, 0), row(6, 50)]))
    assert not list(candidates([row(0, 0), dict(row(1, 50), pose_valid=False)]))


def test_upright_reference_and_slow_bending():
    slow = [row(i, i * 2) for i in range(20)]
    assert not list(candidates(slow))
    (event,) = candidates([row(0, 10), row(1, 40)])
    assert event["torso_angle_deg"] == 0
    assert event["hip_drop_ratio"] == pytest.approx(0.3)
