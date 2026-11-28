# Patient Fall Detection & Behavior Analytics for the Elderly

Camera-based fall detection, severity assessment and explainable alerting for care
homes and hospital wards — no wearable, no depth sensor, no cooperation from the
resident required.

> **Research prototype.** This system is not a medical device. It does not diagnose
> injuries, estimate impact force, or replace clinical judgement. Every output is a
> non-clinical signal intended to help a caregiver look sooner.

**Cairo University — Faculty of Computers and Artificial Intelligence (FCAI)**
Department of Information Technology · Academic year 2026–2027
Supervisor: **Dr. Mona M. Soliman**

## What it does

A fixed RGB camera is replayed at true frame rate (or read live) and processed in six
phases:

1. **Capture + person detection** — YOLOv8 finds each person, frame timestamps are
   derived from `frame_index / fps`, never wall clock.
2. **Tracking + pose** — ByteTrack keeps identities, MediaPipe Pose yields 33
   landmarks, harmonised to a canonical 17-joint skeleton and smoothed with a Kalman
   filter.
3. **Motion analysis + classification** — 2-second windows with 50 % overlap pass
   through a motion gate and STFT, then a 1D-CNN / CNN+LSTM sequence model produces
   class probabilities.
4. **Confirmation** — classifier probability plus three context tests (impact zone,
   descent velocity, post-impact inactivity) decide confirmed vs rejected.
5. **Assessment + XAI** — fall type, a transparent 0–10 severity index with a resident
   fragility modifier, a written reason string, temporal Grad-CAM and per-joint
   occlusion attribution.
6. **Alerts + logging** — a fast "fall detected" alert (target 3–5 s), an enriched
   type/tier/reason update (target ≤ 60 s), and an auditable event record.

Multi-person tracking keeps a visitor from corrupting the resident's assessment.

## Stack

| Layer | Choice |
|---|---|
| Language | Python 3.11 |
| Detection / tracking | Ultralytics YOLOv8 + ByteTrack |
| Pose | MediaPipe Pose (33 → 17 joints) |
| Filtering | Kalman filter (FilterPy) |
| Deep learning | **PyTorch + torchvision** — 1D-CNN, CNN+LSTM, multi-head CNN + attention |
| Signal processing | STFT windowing with a motion gate |
| Explainability | Temporal Grad-CAM, per-joint occlusion |
| Service | FastAPI, PostgreSQL or SQLite event store, WebSocket |
| Edge | ONNX / TensorRT / TFLite, 8-bit quantisation |
| Demo UI | Streamlit (optional caregiver dashboard) |

## Quick start

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate

pip install -e ".[dev]"          # core + test tooling (no heavy CV deps)
pip install -e ".[dev,vision,ml,service,app]"   # full stack, when you need it

pytest -q
python -m src.app.pipeline --help
```

## Repository layout

The repo grows one phase at a time: a file exists only once a phase needs it. Nothing is
pre-created for a future phase.

```
PLAN.md              master plan: decisions, build rule, phase map
phases/              one PLAN.md per phase — the executable spec
configs/             default.yaml now; more when their phase starts
contracts/           frozen data contract (JSON schema + example records)
src/common/          shared types, config, logging, JSONL
src/app/             pipeline entry point
tests/               pytest suite
docs/                architecture, datasets, assumptions, github setup
data/                dataset mount points — contents are never committed
```

## Phase status

| Phase | Branch | Status |
|---|---|---|
| 0 — Foundation | `phase/0-foundation` | code done, datasets pending |
| 1 — Capture & Detection | `phase/1-capture-detection` | next |
| 2 — Tracking & Pose | `phase/2-tracking-pose` | pending |
| 3 — Motion & Classification | `phase/3-motion-classification` | pending |
| 4 — Confirmation | `phase/4-confirmation` | pending |
| 5 — Assessment & XAI | `phase/5-assessment-xai` | pending |
| 6 — Alerts & Logging | `phase/6-alerts-logging` | pending |
| 7 — Evaluation & Demo | `phase/7-evaluation-demo` | pending |
| 8 — Multi-person (optional) | `phase/8-multi-person` | pending |

## Team

| # | Name |
|---|---|
| 1 | Abdelrahman Ahmed Mohamed |
| 2 | Ammar Osama Farouk |
| 3 | Alaa Yasser Helmy |
| 4 | Samia Mostafa |
| 5 | Hamed Nader |
| 6 | Abdullah Gamal Rabie |

## Documentation

- [`PLAN.md`](PLAN.md) — master plan and phase index
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — nodes, data flow, event lifecycle
- [`docs/DATASETS.md`](docs/DATASETS.md) — datasets, roles, licences
- [`docs/ASSUMPTIONS.md`](docs/ASSUMPTIONS.md) — running list of assumptions
- [`docs/GITHUB_SETUP.md`](docs/GITHUB_SETUP.md) — repository, branch protection, "only I merge"
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — branch model, commits, review rules

## Data and privacy

No raw video, dataset clip, extracted frame or trained checkpoint is committed. The
system stores silhouettes, keypoints and event metadata only; frames live in memory.
Dataset licences are listed in [`docs/DATASETS.md`](docs/DATASETS.md) and are the
responsibility of whoever downloads them.

## Licence

AGPL-3.0-or-later. This project uses Ultralytics YOLOv8, which is licensed under
AGPL-3.0; a network-deployed derivative must therefore also be AGPL-3.0. If a
permissive licence is required, replace YOLOv8 with an Apache-2.0 detector (e.g.
YOLOX) or obtain a commercial Ultralytics licence.
