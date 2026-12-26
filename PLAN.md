# PLAN.md — Master Plan

**Project:** Patient Fall Detection & Behavior Analytics for the Elderly
**Institution:** Cairo University — Faculty of Computers and Artificial Intelligence (FCAI)
**Department:** Information Technology · **Academic year:** 2026–2027
**Supervisor:** Dr. Mona M. Soliman
**Team:** 6 students · **Duration:** 2 semesters
**Status:** Phase 2 implementation — review and evidence in docs/PHASE2.md

---

## 1. Official documents

| Document | Role | Authority |
|---|---|---|
| `PFD_Proposal.pdf` | Initial proposal submitted to the college (Appendix A) | **Binding** — this is what was approved |
| `Patient Fall DetectionV2.pdf` | Detailed architecture, features and model choices | **Binding** — elaborates the proposal |
| `Patient Fall DetectionV3.pdf` | Working system design document (enhanced edition of V2 + approved proposal choices) | **Working design reference** — daily design baseline; the two approved originals win if it ever disagrees |

**Design authority.** Work from `Patient Fall DetectionV3.pdf` as the current design baseline; this
plan is the build order. V3 records V2's design plus choices already approved in
`PFD_Proposal.pdf` (PyTorch + torchvision, FastAPI / PostgreSQL-or-SQLite / WebSocket,
ONNX / TensorRT / TFLite edge export, and the frozen frame-record contract).
If V3 and either approved original disagree, **the approved original wins** and V3 is
corrected. Do not "improve" a locked decision without a written approval from the
supervisor and an entry in `docs/ASSUMPTIONS.md`.

**Change rule.** A design fact lives in V3; the build order, branches and gates live here.
When a design fact changes, update **V3 and PLAN.md in the same change** (and the
relevant phase plan if execution changes). Build status stays in `docs/PHASE2.md` etc.;
V3 is not a progress report.

## 2. What we are building

A camera-based fall detection and behaviour-analytics system that turns one fixed
camera into a layered safety net. A pose pipeline (YOLOv8 detection, ByteTrack
tracking, MediaPipe 17-joint skeletons, Kalman smoothing) feeds a temporal CNN/LSTM
that classifies two-second motion windows into fall and ADL classes. A confirmation
stage tests impact zone, descent velocity and post-impact inactivity, so a fast
sit-down is rejected instead of alerted. Confirmed falls are scored on a transparent
0–10 severity index covering impact, time to first movement, orientation, zone and
recovery attempt, adjusted by a resident fragility modifier, and every decision is
explained with Grad-CAM and per-joint attribution. Two alerts are deliberately
separated: a "fall detected" notification within 3–5 seconds, and a richer
type–tier–reason update within 60 seconds that updates the same event record (never a
new alarm). Multi-person tracking prevents a visitor from corrupting the resident's
assessment.

## 3. Locked decisions

| # | Decision | Source |
|---|---|---|
| L1 | **PyTorch + torchvision** for all learned models | PFD_Proposal §2, V3 §4 |
| L2 | **Two alerts**: v1 "fall detected" in 3–5 s, v2 enriched in ≤60 s; v2 updates **the same event record**, never a new alarm | PFD_Proposal §2, V2 Phase 6, V3 §2.3/§5.2 |
| L3 | **0–10 severity index** over five signals + fragility modifier + reason string; published as a **provisional** tier, tier agreement reported within ±1; never called impact force | PFD_Proposal §2, V2 Feature 3, V3 §5.2/§9 |
| L4 | Confirmation = classifier probability **and** three context tests: impact zone, descent velocity, post-impact inactivity | V2 Feature 1, V3 Phase 4 |
| L5 | **STFT** windowing with a motion gate: 2 s window, 50 % overlap | PFD_Proposal §2, V2 Phase 3 |
| L6 | **Multi-person tracking** with resident/visitor roles; resident track is locked at confirmation. Committed design scope (Feature 7), built last; dropping it requires a supervisor decision | V2 Feature 7, V3 §9 |
| L7 | Six-phase pipeline: capture/detect → track/pose → motion/classify → confirm → assess/XAI → alert/log | PFD_Proposal Figure 1 |
| L8 | YOLOv8 + ByteTrack + MediaPipe Pose + Kalman | PFD_Proposal §2 |
| L9 | Temporal Grad-CAM + per-joint occlusion for explanation | PFD_Proposal §2, V2 Feature 6 |
| L10 | FastAPI backend; PostgreSQL **or** SQLite event store; WebSocket; optional dashboard | PFD_Proposal §2, V3 §4 |
| L11 | 8-bit quantised edge export (ONNX / TensorRT / TFLite); Wi-Fi-only alerting | PFD_Proposal §2, V3 §4 |
| L12 | Subject-independent evaluation on UP-Fall; cross-dataset on URFD | PFD_Proposal §2, V2 §5 |
| L13 | **FrameRecord JSONL**: one line per frame per tracked person; 17 COCO-order joints; `pose_valid` / `frame_ok`; `role` ∈ resident / visitor / unknown | Frozen Phase 0 contract, V3 §6.2 |

## 4. Phase map

One branch per phase. One `PLAN.md` per phase under `phases/`. Each phase file is
self-contained: an agent can be handed that file alone and execute it.

| Phase | Plan file | Branch | Weeks | Output | Gate |
|---|---|---|---|---|---|
| 0 — Foundation (done) | — | — | 1 | repo, env, data contract, datasets, CI | `pytest` green, contract frozen |
| 1 — Capture & Detection | [`phases/01-capture-detection/PLAN.md`](phases/01-capture-detection/PLAN.md) | `phase/1-capture-detection` | 2 | frames + person boxes as JSONL | fps-correct, detections on 3 clips |
| 2 — Tracking & Pose | [`phases/02-tracking-pose/PLAN.md`](phases/02-tracking-pose/PLAN.md) | `phase/2-tracking-pose` | 3 | `track_id` + 17 joints + `pose_valid` | skeleton overlay + walking-skeleton demo |
| 3 — Motion & Classification | [`phases/03-motion-classification/PLAN.md`](phases/03-motion-classification/PLAN.md) | `phase/3-motion-classification` | 5 | 2 s windows + class probabilities | model beats baseline ladder |
| 4 — Confirmation | [`phases/04-confirmation/PLAN.md`](phases/04-confirmation/PLAN.md) | `phase/4-confirmation` | 2 | confirmed/rejected + evidence | false alarms/hour fall, recall held |
| 5 — Assessment & XAI | [`phases/05-assessment-xai/PLAN.md`](phases/05-assessment-xai/PLAN.md) | `phase/5-assessment-xai` | 3 | type + 0–10 + reason + attributions | monotonicity + deletion test |
| 6 — Alerts & Logging | [`phases/06-alerts-logging/PLAN.md`](phases/06-alerts-logging/PLAN.md) | `phase/6-alerts-logging` | 3 | v1/v2 alerts + event store | v1 independent, latency measured |
| 7 — Evaluation & Demo | [`phases/07-evaluation-demo/PLAN.md`](phases/07-evaluation-demo/PLAN.md) | `phase/7-evaluation-demo` | 4 | tables, cross-dataset, edge, demo | `python -m src.eval.run_all` reproduces every number |
| 8 — Multi-person (committed, built last) | [`phases/08-multi-person/PLAN.md`](phases/08-multi-person/PLAN.md) | `phase/8-multi-person` | 3 | roles, resident lock, assistance | visitor cannot corrupt severity |

**Semester split.** Semester 1: Phases 0–3. Semester 2: Phases 4–7, then 8. Phase 8 is
part of the committed design (V2 Feature 7, in scope in V3) and is built last; dropping
it requires a supervisor decision, not a schedule default.

## 5. How we work

### Branches

```
main  ●──●──────────────────────●──────────────●──   protected, tagged phase-N
       \                       /              /
        phase/1-capture-detection ●──●──●    /
                 \  /  \  /                /
              phase/1/<name>-<task>   phase/2-tracking-pose
```

- `main` is protected: PR required, 1 approval, CI green, linear history, no force
  push, no deletion.
- One long-lived `phase/N-slug` branch per phase, cut from `main` at the start.
- Task branches are cut from the phase branch and PR **into** the phase branch.
- The owner merges `phase/N-slug` → `main` at the gate and tags it `phase-N`.
- Merge `main` into the active phase branch weekly.

### Commits and PRs

Conventional Commits. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the PR checklist.

### Definition of done

A task is done when all of these are true:

1. It honours the data contract in `contracts/`.
2. It has a test that fails when the behaviour is wrong.
3. It degrades safely on `pose_valid == false` / `frame_ok == false`.
4. Its output is visible somewhere a human can inspect (log, JSONL, demo).
5. It is measured if it affects a reported number.
6. It is described in one paragraph of the thesis draft.

### Build order

The repo is built **one phase at a time**, in order. That is a hard rule, not a
preference — a half-created scaffold is harder to work in than an empty one.

1. Only work on the current phase branch.
2. Create only the files that phase's `PLAN.md` lists.
3. Need something not listed? Add it to that phase's plan first, then create it.
4. Never create an empty package, placeholder module or config for a future phase.
5. A phase ends green: `pytest`, `ruff`, and one artefact a human can look at.
6. The next phase starts by reusing what the previous one built — it does not rewrite it.

## 6. Data contract — freeze in Phase 0

Recorded in V3 §6.2. One JSON object per line, one line per frame per tracked person.

```json
{
  "video_id":    "upfall_s03_a02",
  "subject_id":  "s03",
  "frame_index": 412,
  "timestamp_s": 13.7333,
  "fps":         30,
  "track_id":    7,
  "role":        "resident",
  "bbox":        [312, 88, 210, 470],
  "bbox_conf":   0.91,
  "joints":      [[x, y, c], "... 17 rows ..."],
  "pose_valid":  true,
  "frame_ok":    true
}
```

**Invariants**

1. `timestamp_s == frame_index / fps`, computed once at capture. Never wall clock.
2. `joints` is always 17 rows in **COCO order**: nose, L/R eye, L/R ear, L/R
   shoulder, L/R elbow, L/R wrist, L/R hip, L/R knee, L/R ankle.
3. Missing joints are present with `c = 0`. Never drop rows, never reorder.
4. Coordinates are pixels in the **original** frame, not the resized frame.
5. `pose_valid == false` means no usable skeleton; downstream must handle it.
6. `role` ∈ `resident` / `visitor` / `unknown`; `track_id = 0` is the placeholder when
   no person is tracked. A track ID or role tag is never proof of identity.
7. Every window record carries `video_id`, `subject_id`, `t_start`, `t_end`.
8. Every event record carries the alert timestamps and delivery status. Alert v1 and
   Alert v2 entries belong to one record keyed by the same `event_id`; Alert v2 updates
   that record and is never a separate new alarm.

Window record:

```json
{
  "window_id": "upfall_s03_a02_t13.0",
  "video_id": "upfall_s03_a02",
  "subject_id": "s03",
  "track_id": 7,
  "t_start": 13.0,
  "t_end": 15.0,
  "motion_energy": 0.42,
  "gated": false
}
```

Event record:

```json
{
  "event_id": "evt_0001",
  "video_id": "upfall_s03_a02",
  "subject_id": "s03",
  "track_id": 7,
  "t_candidate": 13.9,
  "t_confirmed": 14.1,
  "outcome": "confirmed",
  "evidence": {"zone": "floor", "descent_v": 2.31, "inactivity_s": 6.4},
  "fall_type": "backward",
  "severity_score": 7,
  "severity_tier": "high",
  "reason": "Rapid downward hip movement followed by 6 s without movement in the floor zone.",
  "low_confidence": false,
  "alert_v1": {"issued_at": 17.4, "status": "delivered"},
  "alert_v2": {"issued_at": 41.2, "status": "delivered"},
  "acknowledged_at": null
}
```

## 7. Repository layout

**Build rule: a file exists only once a phase needs it.** The repo grows one phase at a
time. Nothing is pre-created for a later phase — no empty packages, no placeholder
modules. If a path is named in a phase plan but missing from disk, that phase has not
started yet.

Exists today (end of Phase 0):

```
PLAN.md              this file
phases/              one PLAN.md per phase — the executable spec
configs/             default.yaml (joints/severity/zones arrive with their phase)
contracts/           frame contract + examples (window/event arrive with theirs)
src/common/          types, config, logging, jsonl
src/app/             pipeline entry point
tests/               pytest suite
docs/                architecture, datasets, assumptions, github setup
data/                dataset mount points (contents never committed)
```

Created by later phases, **when that phase starts**:

| Phase | Creates |
|---|---|
| 1 | `src/capture/`, `src/detect/`, `scripts/inspect_frames.py` |
| 2 | `src/track/`, `src/pose/`, `configs/joints.yaml`, `scripts/walking_skeleton.py` |
| 3 | `src/window/`, `src/models/`, `src/train/`, `src/eval/metrics.py` |
| 4 | `src/confirm/`, `configs/zones.yaml` |
| 5 | `src/assess/`, `src/explain/`, `configs/severity.yaml` |
| 6 | `src/alert/`, `src/log/`, `src/service/` |
| 7 | `src/eval/` (full), `src/edge/`, `src/privacy/`, `src/app/demo_ui.py` |
| 8 | `src/track/roles.py`, `src/track/resident_lock.py`, `src/alert/assistance.py` |

## 8. Known risks — recorded, not silently changed

These are real weaknesses of the approved design. They are tracked here so the thesis
can discuss them honestly. They do **not** change the locked decisions. The same
limitations and mitigations are recorded in V3 §9.

| # | Risk | Mitigation |
|---|---|---|
| R1 | Two alerts can cause notification fatigue and the second may race the first | Measure v1→v2 gap; Alert v2 is an update to the same event record, never a new alarm |
| R2 | A 0–10 severity index implies precision the pixel signal cannot support | Publish it as a provisional rule-based tier + reason; report tier agreement ±1; never call it impact force |
| R3 | 2 s @ 30 fps ≈ 60 samples is coarse for STFT | Validate on held-out subjects; report frequency-resolution limits |
| R4 | Resident/visitor role inference from track age and entry behaviour is weak | Lock the resident track at confirmation; document failure modes; Phase 8 tests the mechanism |
| R5 | UP-Fall has only 17 subjects, all under 30 | Subject-independent splits; no claim of elderly performance |
| R6 | Cross-dataset UP-Fall → URFD is expected to degrade or collapse | Pre-write the honest paragraph; report as-is |
| R7 | No dataset carries severity ground truth | Treat severity as a rule index, not a learned label; publish provisional tier ±1; state it |
| R8 | Pose fails when a person is on the floor | Log failure rate; Kalman prediction through short gaps; rules do not rely on pose alone |

## 9. Phase index

- [Phase 1 — Capture & Detection](phases/01-capture-detection/PLAN.md)
- [Phase 2 — Tracking & Pose](phases/02-tracking-pose/PLAN.md)
- [Phase 3 — Motion & Classification](phases/03-motion-classification/PLAN.md)
- [Phase 4 — Confirmation](phases/04-confirmation/PLAN.md)
- [Phase 5 — Assessment & XAI](phases/05-assessment-xai/PLAN.md)
- [Phase 6 — Alerts & Logging](phases/06-alerts-logging/PLAN.md)
- [Phase 7 — Evaluation & Demo](phases/07-evaluation-demo/PLAN.md)
- [Phase 8 — Multi-person](phases/08-multi-person/PLAN.md)
