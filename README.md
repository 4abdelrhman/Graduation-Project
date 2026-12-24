# Patient Fall Detection & Behavior Analytics for the Elderly


**Phase 2** · [PyCharm setup, test results and GitHub workflow](docs/PHASE2.md). The default video pipeline now runs YOLOv8, ByteTrack, MediaPipe and Kalman filtering. The console demo is experimental.

[![CI](https://github.com/4abdelrhman/Graduation-Project/actions/workflows/ci.yml/badge.svg)](https://github.com/4abdelrhman/Graduation-Project/actions/workflows/ci.yml)

A camera-based system that detects falls in care homes and hospital wards, estimates how
serious the fall is, and alerts a caregiver with an explanation of *why* it fired — using
a single ordinary RGB camera. No wearable, no depth sensor, and no cooperation from the
resident required.

> **Research prototype.** This system is not a medical device. It does not diagnose
> injuries, estimate impact force, or replace clinical judgement. Every output is a
> non-clinical signal intended to help a caregiver look sooner.

**Cairo University — Faculty of Computers and Artificial Intelligence (FCAI)**
Department of Information Technology · Academic year 2026–2027
Supervisor: **Dr. Mona M. Soliman**

---

## The problem

Falls are one of the most common and most dangerous events in elderly care. A resident
who is found hours after a fall has a far worse outcome than one who is found in minutes.

The usual solutions all ask something of the resident: a wearable that must be worn and
charged, a pressure mat that must be installed, a pendant that must be pressed. The
person most likely to fall is often the least likely to wear, charge or press anything.

This project asks a different question: **what can a camera that is already in the room
tell us, without asking the resident for anything?**

## How it works

A fixed camera is processed as a pipeline of six stages. Each stage has a single job and
hands a well-defined record to the next one.

```
 camera ──▶ detect ──▶ track ──▶ pose ──▶ window ──▶ classify
            YOLOv8    ByteTrack  MediaPipe  2 s STFT   CNN + LSTM
                                                          │
                                        ┌─────────────────┘
                                        ▼
                                   confirmation
                          probability + 3 context tests
                                        │
                     rejected ──────────┴────────── confirmed
                        │                              │
                     logged                    severity + explanation
                                                       │
                                          alert v1 (3–5 s) ──▶ alert v2 (≤ 60 s)
```

1. **Detect** — YOLOv8 finds each person in the frame.
2. **Track** — ByteTrack keeps a stable identity, so a visitor crossing the room cannot
   be mistaken for the resident.
3. **Pose** — MediaPipe extracts a 33-landmark skeleton, reduced to a canonical 17-joint
   body model and smoothed with a Kalman filter.
4. **Window** — motion is cut into 2-second windows with 50 % overlap and converted to a
   time–frequency representation (STFT).
5. **Classify** — a PyTorch sequence model scores each window as fall or activity of
   daily living, and predicts the fall direction.
6. **Confirm** — a high probability alone is not enough. The system also requires
   evidence: the person ended up in the floor zone, the descent was fast, and they stayed
   still afterwards. This is what separates a fall from a fast sit-down.

## What makes it different

**Two alerts, on purpose.** A caregiver gets a short "fall detected" alert within
3–5 seconds, then a richer update within a minute with the fall type, severity and a
one-line reason. The fast alert never waits for the analysis.

**A severity score you can audit.** Falls are scored 0–10 from five transparent signals
— impact, time to first movement, orientation, location and whether the resident tried to
get up — adjusted for frailty. It is a documented rule index, not a black box, and it is
always labelled provisional.

**Explanations, not just numbers.** Temporal Grad-CAM shows which part of the motion drove
the decision, and per-joint attribution ranks which body parts mattered most. A caregiver
can see the reasoning instead of trusting a probability.

**Privacy by design.** Frames are processed in memory and never stored. What is kept is
skeletons, bounding boxes, timestamps and event text — enough to audit a decision, not
enough to identify a face.

## Technology

| Layer | Choice |
|---|---|
| Language | Python 3.11 |
| Person detection | Ultralytics YOLOv8 |
| Multi-person tracking | ByteTrack |
| Pose estimation | MediaPipe Pose (33 → 17 joints) |
| Smoothing | Kalman filter (FilterPy) |
| Deep learning | **PyTorch + torchvision** — 1D-CNN, CNN+LSTM, multi-head CNN with attention |
| Signal processing | STFT with a motion gate |
| Explainability | Temporal Grad-CAM, per-joint occlusion |
| Service | FastAPI, PostgreSQL or SQLite, WebSocket |
| Edge deployment | ONNX / TensorRT / TFLite, 8-bit quantisation |

## Getting started

```bash
git clone https://github.com/4abdelrhman/Graduation-Project.git
cd Graduation-Project

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -c constraints.txt -e ".[dev]"                          # core + tests
pip install -c constraints.txt -e ".[dev,vision,ml,service,app]"    # full stack

pytest -q
python -m src.app.pipeline --help
```

The Phase 2 vision stack is pinned in `constraints.txt` (MediaPipe 0.10.21,
NumPy 1.26.4, OpenCV 4.11.0.86, Ultralytics 8.3.203, PyTorch 2.6.0). Always
install with `-c constraints.txt` and do not upgrade or install those packages
individually; see [`docs/PHASE2.md`](docs/PHASE2.md) for the tested PyTorch CPU
setup. A mismatch fails early with a clear message instead of an API error.

Datasets are not included. [`docs/DATASETS.md`](docs/DATASETS.md) lists what is used,
where to request it, and the licence terms. `python scripts/check_datasets.py` reports
what is already present locally.

## Phase 1 — capture and person detection (use `--detect-only`)

Phase 1 implements the first real pipeline slice: read a video, detect people with
YOLOv8, and write contract-compliant `FrameRecord` JSONL.

What is implemented:
- `src/capture/playback.py` — video playback (`iter_frames`) with `timestamp_s = frame_index / fps` (fps read once; fallback from config). Frames are kept in memory only.
- `src/capture/live.py` — live-camera stub (same interface, `NotImplementedError` for now).
- `src/detect/yolo_person.py` — YOLOv8 person detector (`PersonDetector`) returning pixel `[x, y, w, h]` boxes.
- `src/app/pipeline.py` — CLI wiring: capture -> detect -> JSONL (`write_records`).
- Scripts for running/inspecting results (see below).

Output notes (Phase 1): one record per detected person, `track_id=0`, `role="resident"`,
17 zero joints, `pose_valid=false` (Phase 2 fills these fields). Decode failures
emit a `frame_ok=false` record.

### Scripts

Install vision deps first (one time): `pip install -e ".[dev,vision]"`

Run on a video (saves JSONL + annotated video, and shows a preview while processing):
```bash
python scripts/run_video.py fall-01-cam0.mp4
```
- Looks up the name in `data/raw/` (or pass a full path).
- JSON: `results/json/<video_name>.jsonl`
- Annotated video: `results/videos/<video_name>.mp4`
- Press `q` to stop early (partial outputs are saved). Use `--no-show` to disable preview.

`scripts/visualize_detections.py` is the same command (kept for convenience).

Live laptop camera preview (detection only):
```bash
python scripts/live_camera.py
python scripts/live_camera.py --save-json   # opt-in: save JSONL metadata only
```
- `--save-json` writes metadata (no images/video) to `results/json/webcam_1.jsonl`,
  `webcam_2.jsonl`, ... (auto-numbered, no overwrite). Press `q` to quit.

Inspect JSONL:
```bash
python scripts/inspect_frames.py results/json/fall-01-cam0.jsonl --limit 20
```

Notes:
- Raw video/frames are never committed; `results/`, dataset files, and model weights (`*.pt`) are git-ignored.
- The first real YOLO run may download `yolov8n.pt` (~6 MB).

## Repository layout

```
configs/       tunable settings (thresholds, window sizes, joint maps)
contracts/     the data contract: JSON schemas and example records
src/           implementation, one package per pipeline stage
tests/         pytest suite
docs/          architecture, datasets, assumptions
data/          dataset mount points — contents are never committed
phases/        the specification for each phase of work
```

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — stages, data flow, event lifecycle
- [`docs/DATASETS.md`](docs/DATASETS.md) — datasets, roles and licences
- [`docs/ASSUMPTIONS.md`](docs/ASSUMPTIONS.md) — assumptions and their limits
- [`PLAN.md`](PLAN.md) — design decisions, risks, phase map
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — how to contribute

## Data and privacy

No raw video, dataset clip, extracted frame or trained model is committed to this
repository. The system keeps skeletons, bounding boxes, timestamps and event metadata;
the optional local overlay includes source imagery. Use `--no-overlay` to suppress it.

The datasets used are research-only and are the responsibility of whoever downloads them.
They are never redistributed here.

## Licence

[AGPL-3.0-or-later](LICENSE).

This project uses Ultralytics YOLOv8, which is licensed under AGPL-3.0. A network-deployed
derivative must therefore also be AGPL-3.0. If a permissive licence is required, YOLOv8
can be replaced with an Apache-2.0 detector such as YOLOX, or a commercial Ultralytics
licence obtained.
