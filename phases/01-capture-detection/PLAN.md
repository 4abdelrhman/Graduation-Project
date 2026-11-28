# Phase 1 — Video Capture and Person Detection

| Field | Value |
|---|---|
| Branch | `phase/1-capture-detection` |
| Duration | 2 weeks |
| Depends on | Phase 0 (contract, config, types) |
| Unblocks | Phase 2 |
| Official reference | `Patient Fall DetectionV2.pdf` — Phase 1 |
| Workstream | Perception (WS-A) |

## Goal

Turn a video file into a stream of frames with correct timestamps and one bounding box
per detected person, written as contract-compliant JSONL. No tracking, no pose, no
classification yet.

Two rules from the official document are load-bearing here:

- Frames are held **in memory only** — never persisted as raw video.
- Timestamps are `frame_index / fps`, computed once at capture, never wall clock.

## Inputs

- A video file (`.mp4`, `.avi`, `.mov`) from a dataset root.
- `configs/default.yaml` (`capture`, `detect` sections).

## Outputs

- `results/frames.jsonl` — one `FrameRecord` per frame per detected person.
- A frame-level summary printed to the log: frames read, frames with a person,
  mean bbox confidence, effective fps.

## Tasks

- [ ] `src/capture/playback.py`
  - `iter_frames(path, max_frames=None) -> Iterator[Frame]`
  - `Frame(index, timestamp_s, image)`
  - fps read once via `cv2.CAP_PROP_FPS`; fall back to `capture.fps_fallback`.
  - release the capture handle in a `finally` block.
  - raise a clear error on an unreadable file, not a silent empty stream.
- [ ] `src/capture/live.py` — optional stub with the same interface, marked
  `NotImplementedError` until the demo phase. Live input is never a dependency.
- [ ] `src/detect/yolo_person.py`
  - `PersonDetector(model_name, conf, iou)` wrapping Ultralytics YOLOv8.
  - Restrict to the person class (`classes=[0]`).
  - Return `list[Detection]` in original-frame pixel coordinates.
  - Import `ultralytics` lazily so the package still imports without it.
- [ ] `src/app/pipeline.py`
  - CLI: `--video`, `--config`, `--out`, `--max-frames`.
  - Wire capture → detect → `write_records`.
  - Emit `frame_ok: false` when a frame fails to decode but the stream continues.
- [ ] `src/common/jsonl.py` — ensure streaming writes, not an in-memory list.
- [ ] `scripts/inspect_frames.py` — prints the first N records and a per-frame
  detection count, for eyeballing.

## Files

```
src/capture/{__init__,playback,live}.py
src/detect/{__init__,yolo_person}.py
src/app/pipeline.py
scripts/inspect_frames.py
tests/test_playback.py
tests/test_detect.py
tests/test_pipeline.py
```

## Data written

```json
{
  "video_id": "upfall_s03_a02",
  "subject_id": "s03",
  "frame_index": 0,
  "timestamp_s": 0.0,
  "fps": 30.0,
  "track_id": 0,
  "role": "resident",
  "bbox": [312, 88, 210, 470],
  "bbox_conf": 0.91,
  "joints": [[0,0,0], "... 17 rows ..."],
  "pose_valid": false,
  "frame_ok": true
}
```

Until Phase 2, `track_id = 0`, `role = "resident"`, `joints` are 17 zero rows and
`pose_valid = false`. That is deliberate: the shape is frozen from day one.

`bbox` is `[x, y, w, h]` in **original** pixels. If a resize is ever added, scale the
box back before writing.

## Acceptance criteria

- [ ] On three UP-Fall clips, the number of records equals the decoded frame count
      (±1 for a trailing partial frame).
- [ ] For every record, `abs(timestamp_s - frame_index / fps) < 1e-6`.
- [ ] `fps` is constant within a file.
- [ ] On clips with a visible person, a detection exists in ≥ 90 % of frames.
- [ ] Every bbox is inside the frame bounds and has `w > 0`, `h > 0`.
- [ ] No `.mp4`, `.avi`, frame dump or image is written anywhere.
- [ ] A missing/corrupt video produces a clear error and a non-zero exit code.

## Tests

| Test | Asserts |
|---|---|
| `test_playback.py` | synthetic 10-frame / 10 fps video → 10 frames, timestamps 0.0…0.9 |
| `test_playback.py` | `max_frames` stops early; capture handle is released |
| `test_detect.py` | detector returns boxes in bounds; empty frame returns `[]` |
| `test_pipeline.py` | end-to-end on a synthetic clip writes N valid JSONL lines |
| `test_pipeline.py` | corrupt file exits non-zero with a readable message |

Vision tests use `pytest.importorskip("cv2")` so the Phase 0 CI stays fast. Add a
`vision` CI job once the dependency is installed on the runner.

## Demo / evidence

```bash
python -m src.app.pipeline \
  --video data/raw/upfall/.../video.mp4 \
  --out results/frames.jsonl

python scripts/inspect_frames.py results/frames.jsonl --limit 20
```

Evidence to attach to the PR: frame count, detection rate, mean confidence, and the
first 20 JSONL lines.

## Risks

| Risk | Mitigation |
|---|---|
| YOLOv8 misses a person lying on the floor | Record detection rate per clip; Phase 4 confirmation must not rely on detection alone |
| Dataset fps metadata is wrong | Log the reported fps and the decoded frame count; flag disagreement > 2 % |
| Large clips exhaust memory if buffered | Stream frames; never `list(iter_frames(...))` in production code |

## Definition of done

Three clips produce contract-valid JSONL, the acceptance table is green, and the
phase branch is merged and tagged `phase-1`.

## Handoff to Phase 2

Phase 2 consumes `iter_frames()` and `PersonDetector`, and extends the same JSONL
writer with `track_id`, `joints` and `pose_valid`. It must not change the record
shape.
