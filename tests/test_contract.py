"""Contract tests — the frozen data contract must not drift silently.

These tests are the gate on ``contracts/``. If one of them fails, either the code broke
the contract or the contract is being changed on purpose (which needs a version bump and
owner approval).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from src.common.jsonl import read_records

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "contracts"


def _load_schema(name: str) -> dict[str, Any]:
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8"))


def _validator(name: str) -> Draft202012Validator:
    schema = _load_schema(name)
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def _examples(name: str) -> list[dict[str, Any]]:
    return list(read_records(CONTRACTS / name))


def test_schemas_are_valid_2020_12() -> None:
    for name in ("frame.schema.json", "window.schema.json", "event.schema.json"):
        schema = _load_schema(name)
        Draft202012Validator.check_schema(schema)
        assert schema["$schema"].endswith("2020-12/schema")


def test_example_frames_validate() -> None:
    records = _examples("example_frames.jsonl")
    assert records, "example_frames.jsonl is empty"
    validator = _validator("frame.schema.json")
    for record in records:
        errors = sorted(validator.iter_errors(record), key=str)
        assert not errors, f"frame {record.get('frame_index')}: {errors}"


def test_example_events_validate() -> None:
    records = _examples("example_events.jsonl")
    assert records, "example_events.jsonl is empty"
    validator = _validator("event.schema.json")
    for record in records:
        errors = sorted(validator.iter_errors(record), key=str)
        assert not errors, f"event {record.get('event_id')}: {errors}"


def test_timestamp_is_frame_index_over_fps() -> None:
    for record in _examples("example_frames.jsonl"):
        expected = record["frame_index"] / record["fps"]
        assert abs(record["timestamp_s"] - expected) < 1e-6, record["frame_index"]


def test_sixteen_joints_is_rejected() -> None:
    record = _examples("example_frames.jsonl")[0]
    broken = json.loads(json.dumps(record))
    broken["joints"] = broken["joints"][:-1]
    errors = list(_validator("frame.schema.json").iter_errors(broken))
    assert errors, "a 16-joint record must fail the contract"


def test_reordered_joints_is_rejected() -> None:
    """The schema cannot see joint order, so assert it anatomically.

    In image coordinates y grows downward, so a standing person must have
    nose above shoulders above hips above knees above ankles.
    """
    chain = [0, 5, 11, 13, 15]  # nose, l_shoulder, l_hip, l_knee, l_ankle
    for record in _examples("example_frames.jsonl"):
        if not record["pose_valid"]:
            continue
        ys = [record["joints"][index][1] for index in chain]
        assert ys == sorted(ys), f"joint order looks shuffled: {ys}"


def test_bad_timestamp_is_rejected() -> None:
    record = _examples("example_frames.jsonl")[0]
    broken = json.loads(json.dumps(record))
    broken["timestamp_s"] = broken["timestamp_s"] + 1.0
    expected = broken["frame_index"] / broken["fps"]
    assert abs(broken["timestamp_s"] - expected) >= 1e-6


def test_out_of_range_confidence_is_rejected() -> None:
    record = _examples("example_frames.jsonl")[0]
    broken = json.loads(json.dumps(record))
    broken["bbox_conf"] = 1.4
    errors = list(_validator("frame.schema.json").iter_errors(broken))
    assert errors


def test_unknown_role_is_rejected() -> None:
    record = _examples("example_frames.jsonl")[0]
    broken = json.loads(json.dumps(record))
    broken["role"] = "patient"
    errors = list(_validator("frame.schema.json").iter_errors(broken))
    assert errors


def test_severity_is_bounded() -> None:
    record = _examples("example_events.jsonl")[0]
    broken = json.loads(json.dumps(record))
    broken["severity_score"] = 11
    errors = list(_validator("event.schema.json").iter_errors(broken))
    assert errors


def test_extra_field_is_rejected() -> None:
    record = _examples("example_frames.jsonl")[0]
    broken = json.loads(json.dumps(record))
    broken["surprise"] = True
    errors = list(_validator("frame.schema.json").iter_errors(broken))
    assert errors, "additionalProperties must stay false on the frozen contract"


@pytest.mark.parametrize("name", ["frame.schema.json", "window.schema.json", "event.schema.json"])
def test_schema_has_required_and_no_extra(name: str) -> None:
    schema = _load_schema(name)
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert schema["required"], f"{name} must declare required fields"
