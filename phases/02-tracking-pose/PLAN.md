# Phase 2 — Person Tracking and Pose Estimation

| Field | Value |
|---|---|
| Branch | `phase/2-tracking-pose` |
| Duration | 3 weeks |
| Depends on | Phase 1 (frames + boxes) |
| Unblocks | Phase 3 |
| Official reference | `Patient Fall DetectionV2.pdf` — Phase 2, Feature 7; `PFD_Proposal.pdf` §2 |
| Workstream | Perception (WS-A) |

**Implementation evidence** — [Local validation and limitations](../../docs/PHASE2.md). Code and local checks completed. GitHub PR, remote CI, review and release tag pending.

## Goal

Give every detected person a stable track ID, a canonical 17-joint skeleton and a
`pose_valid` flag, smoothed by a Kalman filter. Then prove the whole chain works with
a **walking skeleton**: pose → crude threshold → console alert → event log.

The walking skeleton is a checkpoint, not a deliverable. It exists so the team sees an
end-to-end signal before Phase 3's model exists.

## Inputs

- `FrameRecord` stream from Phase 1.
- `configs/default.yaml` (`track`, `pose`).
- `configs/joints.yaml` (33 → 17 map).

## Outputs

- Extended JSONL: `track_id`, `role`, `joints` (17 × 3), `pose_valid`.
- `results/skeleton_overlay.mp4` (local only, never committed).
- A pose-quality report: failure rate, mean visibility, jitter before/after Kalman.
- Walking-skeleton demo: one clip → candidate → alert line → `results/events.jsonl`.

## Tasks

### Tracking

- [x] `src/track/bytetrack_wrapper.py`
  - Wrap Ultralytics tracking mode with `tracker="bytetrack.yaml"`.
  - Use `persist=True` across frames; extract `boxes.id`.
  - `mode: single` → keep the highest-confidence track; `mode: multi` → keep all.
  - A track that disappears and reappears gets a **new** ID; never interpolate across
    a gap longer than `track.max_age`.
- [x] `src/track/roles.py`
  - `assign_role(track_age, entry_frame, mode)`.
  - Phase 2: `single` mode → `"resident"` for every track. `multi` mode is a stub that
    returns `"unknown"` until Phase 8.
  - Document that a track ID is **not** an identity.

### Pose

- [x] `src/pose/mediapipe_pose.py`
  - `PoseEstimator` around `mp.solutions.pose.Pose` (static image mode off).
  - Run on the person crop, then translate landmarks back to original-frame pixels.
  - Return 33 landmarks with visibility.
- [x] `src/pose/joint_map.py`
  - `mediapipe33_to_17(landmarks, vis_thr) -> np.ndarray (17, 3)`.
  - Order is COCO: nose, L/R eye, L/R ear, L/R shoulder, L/R elbow, L/R wrist,
    L/R hip, L/R knee, L/R ankle.
  - A joint below `vis_thr` is written with `c = 0`, **not** dropped.
- [x] `src/pose/kalman.py`
  - One constant-velocity Kalman filter per joint: state `[x, y, vx, vy]`,
    measurement `[x, y]`.
  - `smooth_sequence(joints) -> joints`; reset per track.
  - Carry the last prediction through short pose gaps (≤ `max_age` frames), but set
    `pose_valid = false` while doing so.
- [x] `src/pose/quality.py`
  - `pose_failure_rate(records)`, `mean_visibility(records)`,
    `jitter(records)` = mean absolute second difference of joint positions.

### Walking skeleton (temporary)

- [x] `scripts/walking_skeleton.py`
  - Reads the JSONL, computes hip-height drop and torso angle over a 2 s window.
  - Fires a candidate when the drop exceeds a hard-coded provisional threshold.
  - Calls `src/alert/console.py` and appends to `results/events.jsonl`.
  - Marked `TEMPORARY — replaced by Phase 4 rules`. Do not import it from production
    modules.

## Files

```
src/track/{__init__,bytetrack_wrapper,roles}.py
src/pose/{__init__,mediapipe_pose,joint_map,kalman,quality}.py
src/alert/console.py
scripts/walking_skeleton.py
tests/test_joint_map.py
tests/test_kalman.py
tests/test_tracking.py
tests/test_pose_quality.py
```

## Acceptance criteria

- [x] `joints` is always exactly 17 rows; every row is `[x, y, c]`.
- [x] Joint-map unit test maps known MediaPipe indices to the correct COCO slots.
- [x] A missing joint is present with `c = 0`; the row count never changes.
- [x] Kalman reduces mean joint jitter by **≥ 30 %** on a held-out clip, measured by
  `src.pose.quality.jitter` before and after.
- [x] On a single-person clip, one dominant track ID covers **≥ 95 %** of frames.
- [x] Pose failure rate is reported per clip; no clip silently drops frames.
- [x] `pose_valid = false` propagates to the JSONL and does not crash the pipeline.
- [x] Walking skeleton produces at least one candidate on a known fall clip and zero
  on a known ADL clip.

## Tests

| Test | Asserts |
|---|---|
| `test_joint_map.py` | index mapping; shape `(17,3)`; low-visibility joint gets `c=0` |
| `test_kalman.py` | synthetic noisy line → smoothed error lower than raw; reset works |
| `test_tracking.py` | one track across frames; new ID after a long gap; single mode keeps one |
| `test_pose_quality.py` | jitter metric is 0 for a constant signal; failure rate counts correctly |

Vision tests use `pytest.importorskip("mediapipe")` / `("cv2")`.

## Demo / evidence

```bash
python -m src.app.pipeline --video data/raw/upfall/.../video.mp4 \
  --out results/frames.jsonl
python scripts/walking_skeleton.py results/frames.jsonl
```

Attach to the PR: jitter before/after, dominant-track coverage, failure rate, and the
walking-skeleton console output.

## Risks

| Risk | Mitigation |
|---|---|
| Pose fails on the floor (the most important moment) | Report failure rate; Kalman prediction through gaps; Phase 4 rules use bbox motion as well |
| ByteTrack switches IDs during occlusion | Log ID switches; Phase 8 tests constructed multi-person clips |
| MediaPipe is slow on CPU | Measure fps; process crops, not full frames; document the budget |
| 33 → 17 map silently wrong | Unit test every index; visual overlay on 3 clips |

## Definition of done

The JSONL carries stable IDs and 17-joint skeletons, the quality report exists, the
walking skeleton fires on a real fall, and the phase is tagged `phase-2`.

## Handoff to Phase 3

Phase 3 consumes `FrameRecord` with populated `joints` and `pose_valid`, plus
`track_id`. It assumes windows are built **per track**, never across tracks.
