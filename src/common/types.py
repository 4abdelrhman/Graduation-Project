"""Record types shared by every pipeline stage.

These dataclasses are the in-memory mirror of ``contracts/*.schema.json``. The JSON
form is the contract; the dataclass is the convenient Python view of it.

Invariants enforced here:

* ``joints`` is always 17 rows of ``[x, y, c]`` in COCO order.
* A joint that could not be estimated is present with ``c = 0`` — never dropped.
* ``timestamp_s`` is derived from ``frame_index / fps``; it is never wall-clock time.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from typing import Any

JOINT_COUNT = 17

#: Canonical joint order (COCO 17). Frozen — see ASSUMPTIONS A4.
JOINT_ORDER: tuple[str, ...] = (
    "nose",
    "l_eye",
    "r_eye",
    "l_ear",
    "r_ear",
    "l_shoulder",
    "r_shoulder",
    "l_elbow",
    "r_elbow",
    "l_wrist",
    "r_wrist",
    "l_hip",
    "r_hip",
    "l_knee",
    "r_knee",
    "l_ankle",
    "r_ankle",
)

ROLES: tuple[str, ...] = ("resident", "visitor", "unknown")


def empty_joints() -> list[list[float]]:
    """Return 17 invisible joints, used before pose estimation exists."""
    return [[0.0, 0.0, 0.0] for _ in range(JOINT_COUNT)]


def validate_joints(joints: Any) -> list[list[float]]:
    """Validate a 17 x 3 joint array and return it normalised to floats.

    Raises:
        ValueError: if the row count is not 17 or a row is not three numbers.
    """
    if not isinstance(joints, (list, tuple)):
        raise ValueError(f"joints must be a sequence, got {type(joints).__name__}")
    if len(joints) != JOINT_COUNT:
        raise ValueError(f"joints must have {JOINT_COUNT} rows, got {len(joints)}")
    normalised: list[list[float]] = []
    for index, row in enumerate(joints):
        if not isinstance(row, (list, tuple)) or len(row) != 3:
            raise ValueError(f"joints[{index}] must be [x, y, c], got {row!r}")
        try:
            normalised.append([float(row[0]), float(row[1]), float(row[2])])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"joints[{index}] contains a non-numeric value: {row!r}") from exc
    return normalised


def _from_dict(cls: type, data: dict[str, Any]) -> Any:
    """Build a record from a mapping, ignoring unknown keys but requiring all known ones."""
    known = {field.name for field in fields(cls)}
    missing = known - data.keys()
    if missing:
        raise ValueError(f"{cls.__name__} is missing required fields: {sorted(missing)}")
    payload = {key: data[key] for key in known}
    if "joints" in payload:
        payload["joints"] = validate_joints(payload["joints"])
    return cls(**payload)


@dataclass(slots=True)
class Detection:
    """One person bounding box in one frame, in original-frame pixels."""

    frame_index: int
    timestamp_s: float
    bbox: tuple[float, float, float, float]  # x, y, w, h
    bbox_conf: float
    track_id: int = 0
    role: str = "resident"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Detection:
        return _from_dict(cls, data)


@dataclass(slots=True)
class Pose17:
    """A 17-joint skeleton for one person."""

    joints: list[list[float]]  # 17 rows of [x, y, c]
    pose_valid: bool

    def to_dict(self) -> dict[str, Any]:
        return {"joints": validate_joints(self.joints), "pose_valid": self.pose_valid}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Pose17:
        return _from_dict(cls, data)


@dataclass(slots=True)
class FrameRecord:
    """One line of ``results/frames.jsonl``: one frame, one tracked person."""

    video_id: str
    subject_id: str
    frame_index: int
    timestamp_s: float
    fps: float
    track_id: int
    role: str
    bbox: tuple[float, float, float, float]
    bbox_conf: float
    joints: list[list[float]]
    pose_valid: bool
    frame_ok: bool

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["bbox"] = list(self.bbox)
        data["joints"] = validate_joints(self.joints)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FrameRecord:
        return _from_dict(cls, data)


@dataclass(slots=True)
class WindowRecord:
    """One line of the window manifest: a 2 s window, 50 % overlap, per track."""

    window_id: str
    video_id: str
    subject_id: str
    track_id: int
    t_start: float
    t_end: float
    motion_energy: float
    gated: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WindowRecord:
        return _from_dict(cls, data)


@dataclass(slots=True)
class EventRecord:
    """One line of ``results/events.jsonl``: a confirmed or rejected candidate."""

    event_id: str
    video_id: str
    subject_id: str
    track_id: int
    t_candidate: float
    t_confirmed: float | None
    outcome: str
    evidence: dict[str, Any]
    fall_type: str | None
    severity_score: int | None
    severity_tier: str | None
    reason: str | None
    low_confidence: bool
    alert_v1: dict[str, Any] | None
    alert_v2: dict[str, Any] | None
    acknowledged_at: float | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EventRecord:
        return _from_dict(cls, data)


__all__ = [
    "JOINT_COUNT",
    "JOINT_ORDER",
    "ROLES",
    "Detection",
    "EventRecord",
    "FrameRecord",
    "Pose17",
    "WindowRecord",
    "empty_joints",
    "validate_joints",
]
