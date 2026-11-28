# Assumptions

A running list of things the implementation assumes but has not verified. Every entry
says what would falsify it. If an assumption turns out to be wrong, do not quietly
delete the entry — mark it **falsified**, say what changed, and update the code.

Add a new entry whenever you write code that depends on an unverified fact.

| ID | Assumption | Falsified by | Status |
|---|---|---|---|
| A1 | UP-Fall RGB is 30 fps. If a clip differs, resample to the configured rate and log it. | Reading `CAP_PROP_FPS` and frame count on every clip and finding a disagreement > 2 %. | open |
| A2 | MediaPipe 33 → 17 uses indices 0, 2, 5, 7, 8, 11–16, 23–28. | A visual overlay where a mapped joint lands on the wrong body part. | open |
| A3 | NTU 25 → 17 is lossy: head (4) becomes nose; eyes and ears are `c = 0`. | Discovering an NTU joint that maps more accurately to an eye or ear. | open |
| A4 | The canonical joint order is COCO 17 and is frozen forever. | Never — this is a decision, not an assumption. Changes require a contract version bump. | **locked** |
| A5 | Severity tiers (`0–3 low`, `4–6 moderate`, `7–10 high`) are provisional until Phase 5 calibration. | Supervisor or clinical feedback that places the cut-offs elsewhere. | open |
| A6 | No raw video is persisted; only JSONL and event metadata. | A module writing frames, crops or video outside `results/` during a debug run. | open |
| A7 | Multi-person role inference is a heuristic, not biometric identification. | Never — this is a stated limitation. Treat any claim of identity as a bug. | **locked** |
| A8 | All committed datasets use actors under 30; no claim of elderly performance is permitted. | A dataset with verified elderly subjects being added. | open |
| A9 | The V2 phrase "12 of the 17 joints" is implemented as nose, ears, shoulders, hips, knees, ankles (11 joints) plus a derived neck midpoint. The V2 list names only 10 joints, so the 12th is a judgement call. | Supervisor clarifying the intended 12. Then change `configs/joints.yaml` and record it. | open |
| A10 | Two-second windows at 30 fps give ~60 samples, which is coarse for STFT but adequate for a CNN over the time axis. | Held-out results showing the frequency representation adds nothing over raw time-domain input. | open |
| A11 | `min_tests = 2` of 3 confirmation tests preserves recall better than requiring all three. | Calibration showing the sensitivity cost is unacceptable even at 2 of 3. | open |
| A12 | A track ID is stable enough within a 2-second window to compute inactivity. | Measured ID switches inside windows on the evaluation set. | open |
| A13 | The event store can be SQLite in development and PostgreSQL in deployment behind one interface. | A query that only works on one backend. Then split the interface explicitly. | open |
| A14 | The v1 alert has no dependency on assessment, so a slow assessor cannot delay it. | A test showing v1 blocked while assessment runs. | open |
| A15 | Fixtures under `tests/fixtures/` are synthetic and contain no personal data. | Any real clip or frame found in the test tree. | open |
| A16 | `frame_index / fps` is an adequate timestamp for a replayed file. | Evidence that variable-frame-rate video is in use. Then use presentation timestamps. | open |

## How to add an entry

1. Give it the next free ID.
2. State the assumption as a single sentence.
3. State what observation would prove it wrong.
4. Leave it `open` until verified; then mark `verified (date, evidence)`.

Assumptions that turn out to be design decisions (A4, A7) are marked **locked** — they
cannot be "falsified", only deliberately changed with owner approval.
