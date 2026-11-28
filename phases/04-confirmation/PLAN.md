# Phase 4 — Fall Confirmation and Decision

| Field | Value |
|---|---|
| Branch | `phase/4-confirmation` |
| Duration | 2 weeks |
| Depends on | Phase 3 (class probabilities, windows) |
| Unblocks | Phase 5 |
| Official reference | `Patient Fall DetectionV2.pdf` — Phase 4, Feature 1, model table |
| Workstream | Modelling (WS-B) |

## Goal

Reduce false alarms without destroying recall. A classifier candidate becomes a
**confirmed fall** only when the probability clears a calibrated threshold **and** at
least `k` of three context tests pass: impact zone, descent velocity, post-impact
inactivity.

This is the central decision point of the architecture. Everything downstream —
assessment, alerts, records — only runs on confirmed events.

## Inputs

- Window-level class probabilities from Phase 3.
- Per-frame `bbox`, `joints`, `pose_valid` from Phase 2.
- `configs/zones.yaml` floor polygons per scene.

## Outputs

- `Confirmation` objects: `confirmed`, `confidence`, `evidence`
  (`zone`, `descent_v`, `inactivity_s`, `tests_passed`).
- Confirmed and rejected events written to `results/events.jsonl`.
- Calibrated thresholds committed into `configs/default.yaml`.
- A comparison table: classifier-only vs classifier + confirmation.

## Tasks

- [ ] `src/confirm/rules.py`
  - **Impact zone** — hip/bbox bottom ends inside a configured floor polygon.
  - **Descent velocity** — peak downward hip (or bbox-bottom) velocity in the window
    exceeds `descent_v_thr`.
  - **Post-impact inactivity** — motion energy below a threshold for ≥ `inactivity_s`
    after the impact frame.
  - `confirmed = fall_prob >= p_thr and tests_passed >= min_tests`.
  - Document the two-branch framing from the model table: **energy branch** (descent
    velocity + impact zone) and **orientation branch** (trunk angle / final posture).
    The three tests are the implementation; the two branches are the rationale.
- [ ] `src/confirm/evidence.py` — build the evidence dict; never invent a value; write
  `null` when a signal is unavailable.
- [ ] `src/confirm/state_machine.py`
  - `IDLE → CANDIDATE → CONFIRMED | REJECTED`.
  - A rejected candidate is logged, never alerted.
  - A confirmed candidate emits exactly one event.
  - No duplicate events for the same track inside a cooldown window.
- [ ] `src/confirm/calibrate.py`
  - Grid search over `p_thr`, `min_tests`, `inactivity_s`, `descent_v_thr`.
  - Optimise **F-beta with beta > 1** (missed falls cost more than false alarms).
  - Fit on **training subjects only**; never touch the test fold.
  - Write the chosen values back to `configs/default.yaml` with the script output
    committed.
- [ ] `configs/zones.yaml` — per-scene floor polygons in normalised coordinates.
- [ ] `scripts/calibrate.py`, `scripts/confirm.py`.

## Files

```
src/confirm/{__init__,rules,evidence,state_machine,calibrate}.py
configs/zones.yaml
scripts/{calibrate,confirm}.py
tests/{test_rules,test_state_machine,test_calibration,test_evidence}.py
```

## Decision rule

```
CANDIDATE   = fall_prob >= candidate_thr
CONFIRMED   = fall_prob >= p_thr  AND  tests_passed >= min_tests
tests       = [impact_zone, descent_velocity, post_impact_inactivity]
```

`min_tests` default is 2. `p_thr`, `inactivity_s` and `descent_v_thr` start as `null`
and are filled by calibration.

## Acceptance criteria

- [ ] On held-out subjects, confirmation **reduces false alarms per monitored hour**
  versus classifier-only.
- [ ] The sensitivity cost is measured and reported; a large drop is a failure, not a
  footnote.
- [ ] Thresholds are fitted on training subjects only; a test asserts the test fold is
  never read during calibration.
- [ ] Every rejected candidate is logged with its evidence.
- [ ] The state machine emits exactly one event per confirmed track per cooldown.
- [ ] Missing signals (`pose_valid = false`, no zone configured) degrade to
  `null` evidence, never to a silent pass.
- [ ] The comparison table is reproducible from a committed script.

## Tests

| Test | Asserts |
|---|---|
| `test_rules.py` | zone inside/outside; velocity above/below; inactivity boundary |
| `test_rules.py` | 1 of 3 tests passes → rejected; 2 of 3 → confirmed |
| `test_state_machine.py` | legal transitions; no duplicate confirmed events |
| `test_calibration.py` | test subjects never appear in the calibration grid |
| `test_evidence.py` | unavailable signal is `null`, not zero |

## Demo / evidence

```bash
python scripts/calibrate.py --folds 5
python scripts/confirm.py --split test
```

Attach to the PR: the classifier-only vs confirmation table (FA/hour, sensitivity,
precision) and the calibrated config diff.

## Risks

| Risk | Mitigation |
|---|---|
| AND-logic crushes recall | `min_tests = 2`, not 3; calibrate on F-beta; report the sensitivity cost |
| Zone polygons do not transfer between rooms | Per-scene config; `null` zone falls back to the other two tests |
| Inactivity measured on a visitor's track | Phase 8 locks the resident track; until then, single-person only |
| Threshold overfitting | Fit on training subjects only; report variance across folds |

## Definition of done

Confirmation demonstrably lowers false alarms on held-out subjects with an acceptable
sensitivity cost, thresholds are committed, and the phase is tagged `phase-4`.

## Handoff to Phase 5

Phase 5 receives confirmed events with evidence and the window that produced them. It
must not re-run confirmation.
