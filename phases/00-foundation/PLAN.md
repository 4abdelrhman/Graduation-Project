# Phase 0 — Foundation

| Field | Value |
|---|---|
| Branch | `phase/0-foundation` |
| Duration | 1 week |
| Depends on | — |
| Unblocks | Phase 1 |
| Official reference | `PFD_Proposal.pdf` §2 (Key Technologies), §3 (Block diagram); `Patient Fall DetectionV2.pdf` §3–4 |
| Workstream | All |

## Goal

Leave the repository in a state where every later phase can start without inventing
its own conventions: it installs, imports, tests, validates the frozen data contract,
and has the datasets and licences checked.

Nothing in this phase detects anything. Its whole value is that Phase 1 does not
argue about file names, config keys or JSON shapes.

## Inputs

- The two official PDFs (local only, never committed).
- Dataset access instructions from `docs/DATASETS.md`.

## Outputs

- Installable package with optional dependency groups.
- `contracts/frame.schema.json` + example records — **frozen at the end of this phase**.
- `src/common/{types,config,logging,jsonl}.py`.
- `configs/default.yaml`, `configs/joints.yaml`.
- `docs/DATASETS.md` with access status and licence notes.
- `data/README.md`.
- CI workflow that runs `ruff` and `pytest`.
- A green smoke test.

## Tasks

- [ ] Confirm the package installs: `pip install -e ".[dev]"`.
- [ ] Implement `src/common/types.py` with the dataclasses below.
- [ ] Implement `src/common/config.py`: load YAML, apply `PFD_*` env overrides, fail
      loudly on unknown keys.
- [ ] Implement `src/common/logging.py`: one `get_logger(name)` with a consistent
      format and `PFD_LOG_LEVEL`.
- [ ] Implement `src/common/jsonl.py`: `write_records(path, records)` and
      `read_records(path)`, UTF-8, one JSON object per line.
- [ ] Write `contracts/frame.schema.json` (JSON Schema 2020-12) and
      `contracts/example_frames.jsonl`.
- [ ] Write a contract test that validates every example record and asserts
      `timestamp_s == frame_index / fps` within 1e-6.
- [ ] Write `scripts/check_datasets.py`: checks each expected dataset root, prints
      present/missing with the access URL, never downloads anything.
- [ ] Download **UP-Fall** and **URFD**; record access date, licence and local path in
      `docs/DATASETS.md`.
- [ ] Request **NTU RGB+D** skeleton archive (no video); record status.
- [ ] Confirm the licence position on **Le2i** and **Multi Cameras Fall**; mark
      conditional/optional.
- [ ] Add `docs/ASSUMPTIONS.md` entries A1–A8 (see below).
- [ ] Make CI green.

## Dataclasses — `src/common/types.py`

```python
@dataclass(slots=True)
class Detection:
    frame_index: int
    timestamp_s: float
    bbox: tuple[float, float, float, float]   # x, y, w, h in original pixels
    bbox_conf: float
    track_id: int = 0
    role: str = "resident"

@dataclass(slots=True)
class Pose17:
    joints: np.ndarray      # (17, 3): x, y, confidence
    pose_valid: bool

@dataclass(slots=True)
class FrameRecord:
    video_id: str
    subject_id: str
    frame_index: int
    timestamp_s: float
    fps: float
    track_id: int
    role: str
    bbox: tuple[float, float, float, float]
    bbox_conf: float
    joints: list[list[float]]   # 17 rows
    pose_valid: bool
    frame_ok: bool

@dataclass(slots=True)
class WindowRecord:
    window_id: str
    video_id: str
    subject_id: str
    track_id: int
    t_start: float
    t_end: float
    motion_energy: float
    gated: bool

@dataclass(slots=True)
class EventRecord:
    event_id: str
    video_id: str
    subject_id: str
    track_id: int
    t_candidate: float
    t_confirmed: float | None
    outcome: str                  # confirmed | rejected
    evidence: dict
    fall_type: str | None
    severity_score: int | None
    severity_tier: str | None
    reason: str | None
    low_confidence: bool
    alert_v1: dict | None
    alert_v2: dict | None
    acknowledged_at: float | None
```

Later phases may add fields, but may not rename or reorder existing ones without a
contract version bump.

## Files

```
src/__init__.py
src/common/{__init__,types,config,logging,jsonl}.py
src/app/{__init__,pipeline}.py
contracts/frame.schema.json
contracts/example_frames.jsonl
configs/default.yaml
configs/joints.yaml
docs/{ARCHITECTURE,DATASETS,ASSUMPTIONS}.md
data/README.md
scripts/check_datasets.py
tests/{test_smoke,test_config,test_contract,test_types}.py
.github/workflows/ci.yml
```

## Config — `configs/default.yaml`

Every tunable lives here. Modules read the config; they never hard-code a threshold.

```yaml
capture:  {fps_fallback: 30, max_frames: null}
detect:   {model: yolov8n.pt, conf: 0.40, iou: 0.50, classes: [0]}
track:    {mode: single, tracker: bytetrack.yaml, max_age: 30}
pose:     {min_detection_confidence: 0.5, min_tracking_confidence: 0.5, joints: 17}
window:   {length_s: 2.0, overlap: 0.5, motion_gate: {enabled: true, energy_thr: null}}
model:    {name: cnn_lstm, input: stft, checkpoint: null}
confirm:  {p_thr: null, min_tests: 2, inactivity_s: null, descent_v_thr: null}
assess:   {low_conf_thr: null}
alerts:   {v1_target_s: [3, 5], v2_target_s: 60}
storage:  {event_store: sqlite, sqlite_path: results/events.db}
privacy:  {store_raw_video: false, redact_display: true}
```

`null` means "not calibrated yet" — a later phase fills it in and commits the value
with the calibration script output.

## Acceptance criteria

- [ ] `pip install -e ".[dev]"` succeeds on a clean checkout.
- [ ] `pytest -q` passes.
- [ ] `ruff check .` and `ruff format --check .` pass.
- [ ] `python -m src.app.pipeline --help` exits 0 and prints usage.
- [ ] Every line in `contracts/example_frames.jsonl` validates against the schema.
- [ ] The contract test rejects a record with 16 joints, a reordered joint list, or
      `timestamp_s != frame_index / fps`.
- [ ] `python scripts/check_datasets.py` reports the status of all five datasets.
- [ ] `docs/DATASETS.md` records access date, licence and local path for UP-Fall and
      URFD.
- [ ] `docs/ASSUMPTIONS.md` contains A1–A8.

## Tests

| Test | Asserts |
|---|---|
| `test_smoke.py` | package imports, `__version__` exists, CLI runs |
| `test_config.py` | YAML loads, env override wins, unknown key raises |
| `test_contract.py` | schema validates examples; bad joint count fails; timestamp rule holds |
| `test_types.py` | dataclasses round-trip through `jsonl` unchanged |

## Assumptions to record

- **A1** — UP-Fall RGB is 30 fps; if a clip differs, resample to the configured rate
  and log it.
- **A2** — MediaPipe 33 → 17 uses indices 0, 2, 5, 7, 8, 11–16, 23–28.
- **A3** — NTU 25 → 17 is lossy: head (4) becomes nose, eyes/ears are `c = 0`.
- **A4** — Canonical joint order is COCO 17, fixed forever.
- **A5** — Severity tiers are provisional until Phase 5 calibration.
- **A6** — No raw video is persisted; only JSONL and event metadata.
- **A7** — Multi-person role inference is heuristic, not biometric identification.
- **A8** — All committed datasets use actors under 30; no claim of elderly performance
  is permitted.

## Risks

| Risk | Mitigation |
|---|---|
| Dataset access delayed | Start Phase 1 on any local clip; record the blocker in `docs/DATASETS.md` |
| UP-Fall label files disagree with the paper | Freeze the mapping in Phase 3; document every merge |
| Contract churn | Freeze at end of phase; changes need a version bump and a team vote |

## Definition of done

All acceptance criteria pass on a clean checkout, the contract is committed, and
`main` contains the Phase 0 merge tagged `phase-0`.

## Handoff to Phase 1

Phase 1 may rely on:

- `src.common.types.Detection` and `FrameRecord`
- `src.common.config.load_config()`
- `src.common.jsonl.write_records()`
- `contracts/frame.schema.json`
- A working `python -m src.app.pipeline` entry point
