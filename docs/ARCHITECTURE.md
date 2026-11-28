# Architecture

Source of truth: `PFD_Proposal.pdf` (Figure 1 block diagram, §2 Key Technologies) and
`Patient Fall DetectionV2.pdf` (six implementation phases, features 1–7). If this file
and either PDF disagree, the PDF wins.

## 1. One-line summary

One fixed RGB camera → per-frame person boxes → per-track 17-joint skeletons →
2-second STFT windows → fall/ADL classification → rule-based confirmation →
severity + explanation → two separated alerts + an auditable record.

## 2. Stage graph

```
                     ┌──────────────────────────────────────────────────┐
   video file ──────▶│ S1  capture        frame_index / fps timestamps  │
   (or live stub)    └───────────────────────┬──────────────────────────┘
                                             ▼
                     ┌──────────────────────────────────────────────────┐
                     │ S2  detect         YOLOv8, class=person          │
                     └───────────────────────┬──────────────────────────┘
                                             ▼
                     ┌──────────────────────────────────────────────────┐
                     │ S3  track          ByteTrack, stable track_id    │
                     │     roles          resident | visitor | unknown  │
                     └───────────────────────┬──────────────────────────┘
                                             ▼
                     ┌──────────────────────────────────────────────────┐
                     │ S4  pose           MediaPipe 33 → COCO 17        │
                     │     kalman         per-joint constant velocity   │
                     └───────────────────────┬──────────────────────────┘
                                             ▼
                     ┌──────────────────────────────────────────────────┐
                     │ S5  window         2.0 s, 50 % overlap, per track│
                     │     motion gate    drop static footage           │
                     │     stft           4 channels → time–frequency   │
                     └───────────────────────┬──────────────────────────┘
                                             ▼
                     ┌──────────────────────────────────────────────────┐
                     │ S6  model          PyTorch 1D-CNN / CNN+LSTM            │
                     │                    → P(fall), P(type), P(ADL)     │
                     └───────────────────────┬──────────────────────────┘
                                             ▼
                     ┌──────────────────────────────────────────────────┐
                     │ S7  confirm        p ≥ p_thr AND ≥ k of 3 tests  │
                     │                    zone · descent v · inactivity │
                     └───────┬──────────────────────────────┬───────────┘
                        rejected│                       confirmed
                             ▼                              ▼
                    event log (outcome)     ┌──────────────────────────────┐
                                            │ S8  assess  type, 0–10, tier │
                                            │     reason  deterministic    │
                                            │ S9  explain Grad-CAM, joints │
                                            └───────────────┬──────────────┘
                                                            ▼
                                            ┌──────────────────────────────┐
                                            │ S10 alert v1  (3–5 s)        │
                                            │     alert v2  (≤ 60 s)       │
                                            │ S12 event store + audit      │
                                            └───────────────┬──────────────┘
                                                            ▼
                                              FastAPI REST + WebSocket
                                              dashboard / caregiver view
```

**S10 v1 does not sit below S8.** The v1 alert is emitted the moment S7 confirms; S8/S9
run on an independent async worker and update the same record. The arrow above is the
logical data flow, not the timing.

## 3. Frame record — the spine of the system

Everything from S2 onward communicates through one JSONL record per frame per tracked
person (`contracts/frame.schema.json`). That is deliberate: each phase can be developed,
tested and replayed independently, and a bug can be reproduced from a file.

Key invariants:

- `timestamp_s == frame_index / fps`, computed once at capture. Never wall clock.
- `joints` is always 17 rows in COCO order, `[x, y, c]`; missing joints are `c = 0`.
- Coordinates are pixels in the original frame, not a resized copy.
- `pose_valid = false` and `frame_ok = false` are first-class states, not errors.
- Windows and events carry `video_id`, `subject_id`, `track_id` so a result can always
  be traced back to a subject and a time.

## 4. Why each stage exists

| Stage | Why it cannot be skipped |
|---|---|
| Capture timestamps from fps | Wall-clock time drifts against replayed video and destroys every latency claim |
| Detection before pose | Pose on a whole frame with two people is ambiguous; crop per person |
| Tracking | Time-to-first-movement and inactivity are meaningless if identity changes mid-window |
| Kalman smoothing | Raw MediaPipe jitter creates fake "motion energy" that trips the gate |
| Motion gate | Static footage would otherwise dominate the training set with negatives |
| STFT | The proposal specifies frequency-domain windowing; it also separates a slow sink from an impact |
| Confirmation rules | A fast sit-down and a fall look identical to a window classifier |
| Severity as rules | No dataset carries severity ground truth, so a learned score would be fiction |
| Two alerts | The caregiver needs a fast signal, then a richer one; one alert cannot be both |
| Event store | A fall that was detected but not recorded did not happen, clinically speaking |

## 5. Module map

| Directory | Responsibility | Phase |
|---|---|---|
| `src/common/` | types, config loading, logging, JSONL IO | 0 |
| `src/capture/` | frame iteration with fps-derived timestamps | 1 |
| `src/detect/` | YOLOv8 person detection | 1 |
| `src/track/` | ByteTrack wrapper, role assignment, resident lock | 2, 8 |
| `src/pose/` | MediaPipe, 33 → 17 map, Kalman, quality metrics | 2 |
| `src/window/` | motion gate, windowing, STFT | 3 |
| `src/models/` | 1D-CNN, CNN+LSTM, multi-head attention | 3 |
| `src/train/` | subject splits, labels, augmentation, training loops | 3 |
| `src/confirm/` | rules, evidence, state machine, calibration | 4 |
| `src/assess/` | fall type, severity, fragility, reason | 5 |
| `src/explain/` | temporal Grad-CAM, joint occlusion | 5 |
| `src/alert/` | v1 / v2, dispatcher, tiers, channels | 6 |
| `src/log/` | event store, migrations | 6 |
| `src/service/` | FastAPI REST + WebSocket | 6 |
| `src/eval/` | metrics, ablations, cross-dataset, latency | 3, 7 |
| `src/edge/` | quantisation, latency benchmark | 7 |
| `src/privacy/` | display redaction | 7 |
| `src/app/` | pipeline CLI, dashboard, demo | 1, 6, 7 |

## 6. Event lifecycle

```
candidate ──▶ confirmed ──▶ assessed ──▶ explained ──▶ acknowledged
    │
    └──▶ rejected (logged, never alerted)
```

| State | Written by | Record fields |
|---|---|---|
| candidate | S7 on `fall_prob ≥ candidate_thr` | `t_candidate`, `evidence` partial |
| confirmed | S7 on `p_thr` + tests | `t_confirmed`, `outcome="confirmed"` |
| alert v1 issued | S10 | `alert_v1 = {issued_at, status}` |
| assessed | S8 | `fall_type`, `severity_score`, `severity_tier`, `reason`, `low_confidence` |
| explained | S9 | attributions stored as metadata |
| alert v2 issued | S10 | `alert_v2 = {issued_at, status}` — **updates the same row** |
| acknowledged | caregiver, via `POST /events/{id}/acknowledge` | `acknowledged_at` |

Every update appends an audit row. Rejected candidates are stored with
`outcome = "rejected"` and no alert fields, so the false-alarm rate is measurable.

## 7. Threading and latency budget

```
main loop:  capture → detect → track → pose → window → model → confirm
                                                              │
                                              ┌───────────────┴───────────────┐
                                              ▼                               ▼
                                     alert v1 worker                 assessment worker
                                     (own queue, no deps)        (assess → explain → v2)
```

- Two independent workers with separate queues. v1 never imports `src.assess`.
- A slow v2 worker must not delay v1 — a test asserts this with an artificial 30 s delay.
- Targets: confirmation → v1 within 3–5 s; confirmation → v2 within 60 s. Measured, not
  asserted; results land in `results/latency.json`.

## 8. Privacy boundary

- Frames live in memory; no raw video, no frame dump, no crop is written.
- The event store holds skeletons, boxes, timestamps and text — no images.
- `privacy.redact_display` affects the dashboard rendering only; it is not a
  security control and must not be described as one.
- The official proposal PDFs are never committed: they carry names, student IDs and
  emails, and the repository is public.

## 9. What this architecture is not

- Not a medical device and not a diagnosis.
- Not an impact-force measurement; the 0–10 score is a transparent rule index.
- Not biometric identification; a track ID is not a person's identity.
- Not validated on elderly subjects; the public datasets use actors under 30.
- Not a fall *prediction* system; it reports falls after they happen.
