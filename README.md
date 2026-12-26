# Patient Fall Detection & Behavior Analytics for the Elderly

[![CI](https://github.com/4abdelrhman/Graduation-Project/actions/workflows/ci.yml/badge.svg)](https://github.com/4abdelrhman/Graduation-Project/actions/workflows/ci.yml)

A camera-based system that detects falls in care homes and hospital wards, estimates how
serious the fall is, and alerts a caregiver with an explanation of *why* it fired — using
a single ordinary RGB camera. No wearable, no depth sensor, and no cooperation from the
resident required.

> **Current milestone: Phase 2 — tracking and pose estimation.**
> The pipeline can read a video or webcam, detect people with YOLOv8, track them with
> ByteTrack, estimate a 17-joint pose with MediaPipe and smooth it with a Kalman filter,
> then draw the boxes, track IDs and skeleton in a preview window.
>
> Phases 3–6 (motion windows, trained fall classifier, confirmation, severity/XAI and
> real alerts) are **not implemented yet**. The red `POSSIBLE FALL` banner in the preview
> comes from a temporary heuristic and is for the local demo only.

> **Research prototype.** This system is not a medical device. It does not diagnose
> injuries, estimate impact force, or replace clinical judgement. Every output is a
> non-clinical signal intended to help a caregiver look sooner.

**Cairo University — Faculty of Computers and Artificial Intelligence (FCAI)**
Department of Information Technology · Academic year 2026–2027
Supervisor: **Dr. Mona M. Soliman**

---

## Project status

| Phase | Status | What it does |
|---|---|---|
| 0 — Foundation | Done | Repository, data contracts, configuration, CI |
| 1 — Capture & detection | Done | Read video frames, detect people with YOLOv8, write JSONL |
| 2 — Tracking & pose | **Current** | ByteTrack IDs, MediaPipe 17-joint skeleton, Kalman smoothing, preview |
| 3 — Motion & classification | Planned | 2-second windows, STFT, PyTorch fall/ADL classifier |
| 4 — Confirmation | Planned | Evidence checks to reject fast sit-downs |
| 5 — Assessment & XAI | Planned | 0–10 severity score, explanations |
| 6 — Alerts & logging | Planned | Fast alert, detailed update, event store |
| 7 — Evaluation & demo | Planned | Final evaluation and demo |
| 8 - Multi-person | Committed, built last | Resident/visitor roles and locking |

## The problem

Falls are one of the most common and most dangerous events in elderly care. A resident
who is found hours after a fall has a far worse outcome than one who is found in minutes.

The usual solutions all ask something of the resident: a wearable that must be worn and
charged, a pressure mat that must be installed, a pendant that must be pressed. The
person most likely to fall is often the least likely to wear, charge or press anything.

This project asks a different question: **what can a camera that is already in the room
tell us, without asking the resident for anything?**

## Getting started (Phase 2)

### 1. Requirements

- Windows, Linux or macOS
- 64-bit Python **3.11** or **3.12**
- A webcam (optional, for live preview)
- Internet access on the first run to download `yolov8n.pt` (about 6 MB), or an existing
  trusted `yolov8n.pt` file in the project root

### 2. Clone and create a virtual environment

PowerShell (Windows):

```powershell
git clone https://github.com/4abdelrhman/Graduation-Project.git
cd Graduation-Project

python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux / macOS:

```bash
git clone https://github.com/4abdelrhman/Graduation-Project.git
cd Graduation-Project

python -m venv .venv
source .venv/bin/activate
```

### 3. Install the pinned Phase 2 stack

```powershell
python -m pip install --upgrade pip
python -m pip install -c constraints.txt torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -c constraints.txt -e ".[dev,vision]"
python -m pip check
```

The tested vision stack is pinned in [`constraints.txt`](constraints.txt) and
`pyproject.toml`: MediaPipe 0.10.21, NumPy 1.26.4, OpenCV 4.11.0.86, Ultralytics
8.3.203, PyTorch 2.6.0 and torchvision 0.21.0. **Always install with
`-c constraints.txt`.** Do not install or upgrade those packages individually:
MediaPipe 1.x removed the Solutions Pose API, and newer NumPy/OpenCV versions break
this stack. A mismatch stops with a clear error instead of a confusing API failure.

If you already have a compatible GPU PyTorch installation, use it only if the versions
match the pins. Otherwise create a fresh virtual environment and run the commands above.
See [`docs/PHASE2.md`](docs/PHASE2.md) for the PyCharm setup steps.

### 4. Verify the installation

```powershell
python -m pytest -q
python -m src.app.pipeline --help
```

## How to run it

### Put a video in `data/raw/`

Videos and datasets are **not** committed to this repository. Copy a local clip into
`data/raw/` (for example `data/raw/fall-01-cam0.mp4`), or pass any path directly to the
scripts. Raw video, extracted frames, results folders and model weights are git-ignored.

### Preview detection, tracking and skeleton on a video

```powershell
python scripts/run_video.py fall-01-cam0.mp4
```

- A bare file name is looked up in `data/raw/`; you can also pass a full path:
  `python scripts/run_video.py data/raw/fall-01-cam0.mp4`.
- Supported extensions: `.mp4`, `.avi`, `.mov`, `.mkv`.
- Press **Q** or **Esc** to stop, or close the preview window.
- The window opens at the video’s actual frame size and remains resizable.
- Metadata is saved automatically to a stable per-video folder (see below).

What appears in the preview:

- **Boxes and labels** around detected people: `ID 1 | pose OK` when the skeleton is
  valid, or `ID 1 | pose unavailable` when pose estimation failed.
- **17-joint skeleton** drawn over each tracked person. Joints below the visibility
  threshold are not drawn; the skeleton is smoothed with the Kalman filter.
- **Top status banner**: `Monitoring | ID 1` when shoulders and hips are visible,
  `Show shoulders and hips` when they are not, or a red
  `POSSIBLE FALL | ID 1 | DEMO` for 3 seconds if the temporary hip-drop heuristic fires.
- **Processing FPS** in the top-right corner.

The preview is a local research demo. Track IDs are temporary tracker numbers, not
identity recognition. The temporary candidate banner is **not** a trained fall detector
and sends no remote alerts. Pose can drop on the floor, during occlusion or fast motion
while the person box remains visible.

### Live webcam preview

Close other applications using the camera first. With no video argument the default
camera is used:

```powershell
python scripts/run_video.py
python scripts/run_video.py --camera 0
python scripts/run_video.py --camera 1
```

Press **Q** or **Esc** to release the camera. The webcam preview keeps only the latest
frame to limit lag. See [`docs/LIVE_PHASE2.md`](docs/LIVE_PHASE2.md) for details.

### Saved metadata

Recorded videos save metadata automatically to a stable per-video folder:

```text
results/videos/fall-01-cam0-<8-char-path-hash>/
├── frames.jsonl
├── quality.json
└── events.jsonl
```

- The hash comes from the video's absolute path. Re-running the same video reuses the
  same folder and overwrites its 3 files, so repeated tests do not create duplicates.
- A different video with the same filename in another folder gets a different hash and
  its own folder, so it cannot overwrite someone else's results.
- Each run clears the previous `frames.jsonl`, `quality.json` and `events.jsonl` in that
  video folder before writing fresh results.
- `--save-json` is accepted on videos for compatibility but is not required. Headless
  video runs save automatically too.

Webcam sessions save **nothing by default**. Add `--save-json` to opt in; each opted-in
session creates a new timestamped folder `results/live-YYYYMMDD-HHMMSS-*`:

```powershell
python scripts/run_video.py --camera 0 --save-json
```

Each metadata folder contains:

- `frames.jsonl` — one record per frame/person with `track_id`, bbox, 17 joints,
  visibility and `pose_valid`
- `quality.json` — pose failure rate, track coverage, jitter before/after smoothing,
  mean visibility and processing FPS
- `events.jsonl` — temporary demo candidate events (empty if none fired)

No images or video are recorded by the preview. Because skeleton metadata can still be
sensitive, keep the results folder local and out of version control.

Process a video without opening a window:

```powershell
python scripts/run_video.py data/raw/fall-01-cam0.mp4 --headless
```

### Save the complete pipeline outputs

To write the full Phase 2 outputs (JSONL, quality report and annotated video), run the
pipeline module:

```powershell
python -m src.app.pipeline --video data/raw/fall-01-cam0.mp4 --out results/demo/frames.jsonl
```

Files written next to the output JSONL:

| File | What to inspect |
|---|---|
| `frames.jsonl` | Frame indices, track IDs, boxes, pixel joint coordinates and visibility |
| `quality.json` | Pose failure rate, ID changes, coverage, mean visibility, jitter reduction and throughput |
| `skeleton_overlay.mp4` | Boxes, IDs and skeleton drawn over the source clip |
| `events.jsonl` | Only created if you run the temporary demo checker below |

Useful options:

```powershell
python -m src.app.pipeline --video data/raw/fall-01-cam0.mp4 --out results/demo/frames.jsonl --max-frames 60
python -m src.app.pipeline --video data/raw/fall-01-cam0.mp4 --out results/demo/frames.jsonl --no-overlay
python -m src.app.pipeline --video data/raw/fall-01-cam0.mp4 --out results/demo/frames.jsonl --detect-only
```

- `--max-frames 60` — quick check on the first 60 frames.
- `--no-overlay` — skip `skeleton_overlay.mp4` to avoid saving identifiable imagery.
- `--detect-only` — run the Phase 1 detector only (no tracking or pose).
- Give every clip its own output folder; a re-run overwrites files in that folder.

### Optional temporary candidate check

Phase 2 includes a small temporary rule script for the walking-skeleton demo. It is
replaced by real confirmation rules in Phase 4 and must not be imported into production
code.

```powershell
python scripts/walking_skeleton.py results/demo/frames.jsonl
```

It reads the saved records, prints notifications when the hip-drop heuristic fires and
appends `demo_candidate` events to `results/demo/events.jsonl`. This is an engineering
demo, not a fall classifier or an accuracy measurement.

## Configuration

Tunable settings live in [`configs/default.yaml`](configs/default.yaml):

- `detect.model`, `detect.conf`, `detect.iou` — YOLOv8 person detector
- `track.mode` — `single` (default) or `multi`
- `track.max_age` — how long a lost track is kept
- `pose.visibility_threshold` — minimum joint visibility before drawing
- `pose.kalman` — smoothing filter settings
- `capture.max_frames`, `capture.fps_fallback`

Pass a different config with `python -m src.app.pipeline --config path/to/config.yaml ...`.

## Tests and code checks

```powershell
python -m pytest -q
ruff check .
ruff format --check .
```

The vision dependency test checks that the installed packages match the pins in
`pyproject.toml`. Automated tests use synthetic data and do not need real videos.

## How the full system is designed

The final system is a pipeline of six stages. Each stage has a single job and passes a
well-defined record to the next one. **Only the first three stages below are implemented
in Phase 2.**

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

1. **Detect** — YOLOv8 finds each person in the frame. *(implemented)*
2. **Track** — ByteTrack keeps a stable identity, so a visitor crossing the room cannot
   be mistaken for the resident. *(implemented)*
3. **Pose** — MediaPipe extracts a 33-landmark skeleton, reduced to a canonical 17-joint
   body model and smoothed with a Kalman filter. *(implemented)*
4. **Window** — motion is cut into 2-second windows with 50 % overlap and converted to a
   time-frequency representation (STFT). *(planned, Phase 3)*
5. **Classify** — a PyTorch sequence model scores each window as fall or activity of
   daily living, and predicts the fall direction. *(planned, Phase 3)*
6. **Confirm** — a high probability alone is not enough. The system also requires
   evidence: the person ended up in the floor zone, the descent was fast, and they stayed
   still afterwards. *(planned, Phase 4)*

## What makes it different

**Two alerts, on purpose.** A caregiver gets a short "fall detected" alert within
3–5 seconds, then a richer update within a minute with the fall type, severity and a
one-line reason. The fast alert never waits for the analysis. *(planned, Phase 6)*

**A severity score you can audit.** Falls are scored 0–10 from five transparent signals
— impact, time to first movement, orientation, location and whether the resident tried to
get up — adjusted for frailty. It is a documented rule index, not a black box, and it is
always labelled provisional. *(planned, Phase 5)*

**Explanations, not just numbers.** Temporal Grad-CAM shows which part of the motion drove
the decision, and per-joint attribution ranks which body parts mattered most. A caregiver
can see the reasoning instead of trusting a probability. *(planned, Phase 5)*

**Privacy by design.** Frames are processed in memory and never stored by default. What
is kept is skeletons, bounding boxes, timestamps and event text — enough to audit a
decision, not enough to identify a face. The optional local overlay does contain source
imagery; use `--no-overlay` if you do not want that file.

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

## Repository layout

```
configs/       tunable settings (thresholds, window sizes, joint maps)
contracts/     the data contract: JSON schemas and example records
src/           implementation, one package per pipeline stage
scripts/       run_video.py (main preview) and walking_skeleton.py (temporary demo)
tests/         pytest suite
docs/          architecture, datasets, assumptions and Phase 2 notes
data/          dataset mount points — contents are never committed
phases/        the specification for each phase of work
```

## Documentation

- [`docs/PHASE2.md`](docs/PHASE2.md) — Phase 2 setup, implementation notes and validation
- [`docs/LIVE_PHASE2.md`](docs/LIVE_PHASE2.md) — webcam/video preview behaviour
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — stages, data flow, event lifecycle
- [`docs/DATASETS.md`](docs/DATASETS.md) — datasets, roles and licences
- [`docs/ASSUMPTIONS.md`](docs/ASSUMPTIONS.md) — assumptions and their limits
- [`PLAN.md`](PLAN.md) — design decisions, risks, phase map
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — how to contribute

Datasets are not included. [`docs/DATASETS.md`](docs/DATASETS.md) lists what is used,
where to request it, and the licence terms.

## Data and privacy

No raw video, dataset clip, extracted frame or trained model is committed to this
repository. The system keeps skeletons, bounding boxes, timestamps and event metadata;
video frames live in memory unless you ask the pipeline to write `skeleton_overlay.mp4`.
Use `--no-overlay` to suppress that file.

The datasets used are research-only and are the responsibility of whoever downloads them.
They are never redistributed here.

## Licence

[AGPL-3.0-or-later](LICENSE).

This project uses Ultralytics YOLOv8, which is licensed under AGPL-3.0. A network-deployed
derivative must therefore also be AGPL-3.0. If a permissive licence is required, YOLOv8
can be replaced with an Apache-2.0 detector such as YOLOX, or a commercial Ultralytics
licence obtained.
