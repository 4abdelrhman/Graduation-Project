"""Record-type tests: dataclasses survive a JSONL round-trip and reject bad joints."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.common.jsonl import read_records, write_records
from src.common.types import (
    JOINT_COUNT,
    Detection,
    EventRecord,
    FrameRecord,
    Pose17,
    WindowRecord,
    empty_joints,
    validate_joints,
)

ROOT = Path(__file__).resolve().parents[1]


def _frame() -> FrameRecord:
    return FrameRecord(
        video_id="upfall_s03_a02",
        subject_id="s03",
        frame_index=42,
        timestamp_s=1.4,
        fps=30.0,
        track_id=7,
        role="resident",
        bbox=(312.0, 88.0, 210.0, 470.0),
        bbox_conf=0.91,
        joints=empty_joints(),
        pose_valid=False,
        frame_ok=True,
    )


def test_empty_joints_shape() -> None:
    joints = empty_joints()
    assert len(joints) == JOINT_COUNT
    assert all(row == [0.0, 0.0, 0.0] for row in joints)


def test_validate_joints_accepts_seventeen_rows() -> None:
    assert len(validate_joints(empty_joints())) == 17


def test_validate_joints_rejects_sixteen_rows() -> None:
    with pytest.raises(ValueError, match="17"):
        validate_joints(empty_joints()[:-1])


def test_validate_joints_rejects_two_column_row() -> None:
    bad = empty_joints()
    bad[3] = [1.0, 2.0]
    with pytest.raises(ValueError, match=r"joints\[3\]"):
        validate_joints(bad)


def test_frame_round_trips_through_jsonl(tmp_path: Path) -> None:
    record = _frame()
    path = tmp_path / "frames.jsonl"
    assert write_records(path, [record]) == 1

    restored = [FrameRecord.from_dict(item) for item in read_records(path)]
    assert len(restored) == 1
    assert restored[0].to_dict() == record.to_dict()


def test_window_round_trips() -> None:
    window = WindowRecord(
        window_id="upfall_s03_a02_t13.0",
        video_id="upfall_s03_a02",
        subject_id="s03",
        track_id=7,
        t_start=13.0,
        t_end=15.0,
        motion_energy=0.42,
        gated=False,
    )
    assert WindowRecord.from_dict(window.to_dict()) == window


def test_event_round_trips() -> None:
    event = EventRecord(
        event_id="evt_0001",
        video_id="upfall_s03_a02",
        subject_id="s03",
        track_id=7,
        t_candidate=13.9,
        t_confirmed=None,
        outcome="rejected",
        evidence={"zone": None},
        fall_type=None,
        severity_score=None,
        severity_tier=None,
        reason=None,
        low_confidence=False,
        alert_v1=None,
        alert_v2=None,
        acknowledged_at=None,
    )
    assert EventRecord.from_dict(event.to_dict()) == event


def test_detection_defaults() -> None:
    detection = Detection(
        frame_index=0, timestamp_s=0.0, bbox=(0.0, 0.0, 10.0, 20.0), bbox_conf=0.5
    )
    assert detection.track_id == 0
    assert detection.role == "resident"


def test_from_dict_rejects_missing_field() -> None:
    data = _frame().to_dict()
    del data["fps"]
    with pytest.raises(ValueError, match="missing required fields"):
        FrameRecord.from_dict(data)


def test_pose_from_dict_validates_joints() -> None:
    with pytest.raises(ValueError, match="17"):
        Pose17.from_dict({"joints": [[0.0, 0.0, 0.0]], "pose_valid": False})


def test_example_frames_parse_as_frame_records() -> None:
    path = ROOT / "contracts" / "example_frames.jsonl"
    records = [FrameRecord.from_dict(item) for item in read_records(path)]
    assert records
    assert all(len(record.joints) == JOINT_COUNT for record in records)
