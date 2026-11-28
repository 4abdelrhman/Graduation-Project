# Datasets

Nothing in this file is downloaded automatically. `scripts/check_datasets.py` only
reports what is present on disk and prints the access URL for what is missing.

**Never commit a dataset, a clip, an extracted frame, or a skeleton archive.** All
dataset paths are ignored by `.gitignore`. Each dataset's licence binds *you*, not this
repository.

## Roles

| Dataset | Role | Phase | Required? |
|---|---|---|---|
| **UP-Fall** | Primary training + subject-independent evaluation | 3, 7 | **Required** |
| **URFD** | Cross-dataset generalisation test | 7 | **Required** |
| **NTU RGB+D** (skeleton only) | Optional 60-class pretraining | 3 | Stretch, 10-day box |
| **Le2i** | Robustness / additional scenes | 7 | Conditional on licence |
| **Multi Cameras Fall** | Multi-view robustness | 7, 8 | Optional |

## UP-Fall Detection

- **Content:** 17 subjects, 5 activities of daily living and 6 fall types, RGB + depth +
  wearable + ambient sensors, multiple camera views.
- **Why it is primary:** it is the only fall dataset with enough labelled subjects for a
  subject-independent split, and the proposal names it.
- **Access:** request from the Universidad de Jaén (SIGPRO group) dataset page; access is
  granted for research use.
- **Licence note:** research-only. Do not redistribute; do not commit derived clips.
- **Expected local path:** `data/raw/upfall/`
- **Record here after download:** date, licence acknowledgement, local path, camera
  views used.

| Field | Value |
|---|---|
| Access date | _not yet downloaded_ |
| Licence acknowledged | _pending_ |
| Local path | `data/raw/upfall/` |
| Views used | _pending_ |
| Notes | _pending_ |

## URFD — University of Rzeszów Fall Detection

- **Content:** 70 sequences (30 falls, 40 ADLs), 2 camera views, single room.
- **Why:** cross-dataset test. Train on UP-Fall, test on URFD without tuning. The
  expected result is a large drop; that drop is a finding to report, not a bug to hide.
- **Access:** public download from the University of Rzeszów.
- **Licence note:** research use; cite the dataset paper.
- **Expected local path:** `data/raw/urfd/`

| Field | Value |
|---|---|
| Access date | _not yet downloaded_ |
| Licence acknowledged | _pending_ |
| Local path | `data/raw/urfd/` |
| Notes | _pending_ |

## NTU RGB+D (skeleton archive only)

- **Content:** 56,880 action samples, 60 classes, 25-joint 3D skeletons.
- **Why:** optional pretraining so the sequence model does not start from noise on a
  small fall dataset. NTU has no eyes or ears; the 25 → 17 map is lossy (see
  `configs/joints.yaml`, ASSUMPTIONS A3).
- **Access:** request the skeleton-only archive; do **not** download the RGB videos.
- **Licence note:** research-only, signed request.
- **Expected local path:** `data/raw/ntu_skeleton/`
- **Time box:** 10 days. If pretraining does not beat from-scratch in that window, drop
  it and report the ablation.

| Field | Value |
|---|---|
| Request sent | _pending_ |
| Status | _pending_ |
| Local path | `data/raw/ntu_skeleton/` |
| Notes | _pending_ |

## Le2i Fall Detection

- **Content:** four scenes (home, coffee room, office, lecture room), young actors.
- **Why:** extra scenes for the robustness section, if the licence allows.
- **Access:** varies by mirror; verify the licence before use.
- **Status:** **conditional / optional.** If the licence is unclear, do not use it and
  say so.
- **Expected local path:** `data/raw/le2i/`

| Field | Value |
|---|---|
| Licence checked | _pending_ |
| Decision | _pending_ |
| Local path | `data/raw/le2i/` |

## Multi Cameras Fall

- **Content:** multi-view fall sequences, several camera angles per event.
- **Why:** useful for Phase 8 multi-person / multi-view robustness.
- **Status:** **optional.** Only if time remains after Phase 7.
- **Expected local path:** `data/raw/multicam_fall/`

| Field | Value |
|---|---|
| Licence checked | _pending_ |
| Decision | _pending_ |
| Local path | `data/raw/multicam_fall/` |

## Directory convention

```
data/
  raw/            untouched downloads (ignored)
  interim/        converted skeletons / labels (ignored)
  processed/      cached window tensors (ignored)
  README.md       committed
```

Every path under `data/` except `README.md` is ignored. If a small fixture is needed for
a test, put a synthetic one under `tests/fixtures/` instead — never a real clip.

## Label mapping policy

- Freeze the UP-Fall activity → label map in `src/train/labels.py` during Phase 3.
- Document every merge (for example: "forward with hands" and "forward with knees" both
  become `forward`).
- If the dataset label files disagree with the dataset paper, record the conflict in
  `docs/ASSUMPTIONS.md` and choose one source explicitly. Never average them.

## Honest limitations to carry into the report

1. Every public fall dataset uses actors under 30. No claim of elderly performance.
2. No dataset carries a severity ground truth. The 0–10 index is a rule, not a label.
3. URFD has one room; cross-dataset results will not transfer cleanly.
4. Class imbalance is severe — falls are rare. Report false alarms per monitored hour,
   not just accuracy.
