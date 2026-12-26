# Phase 8 - Multi-Person Tracking and Roles (committed, built last)

| Field | Value |
|---|---|
| Branch | `phase/8-multi-person` |
| Duration | 3 weeks |
| Depends on | Phases 0–7 accepted |
| Unblocks | — |
| Official reference | `Patient Fall DetectionV2.pdf` — Feature 7 |
| Workstream | Perception (WS-A) · Event & API (WS-C) |

## Goal

Keep one track per person, assign a **resident** and **visitor** role, lock the
resident's track at confirmation, and emit an **assistance event** when a visitor
reaches the resident. A second person in frame must never corrupt the resident's
assessment.

A track ID is not an identity. ByteTrack alone cannot say who the resident is; role
assignment is a heuristic and must be documented as one.

## Inputs

- Multi-person clips (constructed or from a multi-person dataset).
- `track.mode: multi` configuration.
- Enrolment association when available (the person present at enrolment/session start).

## Outputs

- One track per person with a `role` field.
- Resident track locked at confirmation; only that track feeds time-to-movement and
  inactivity.
- Assistance events with time-to-assistance.
- Tests covering ID switches and occlusion.

## Tasks

- [ ] Enable multi-person ByteTrack; `SINGLE/MULTI` config flag.
- [ ] `src/track/roles.py`
  - Infer role from track age + entry behaviour + enrolment association.
  - Document failure modes: re-entry, occlusion, two people entering together.
- [ ] `src/track/resident_lock.py`
  - At confirmation, lock the resident track.
  - Only the locked track feeds post-impact inactivity and time-to-movement.
- [ ] `src/alert/assistance.py`
  - When a visitor approaches the resident after a fall, emit an assistance event with
    `time_to_assistance`.
  - Feeds the log; optionally downgrades urgency per policy.
- [ ] `src/eval/multi_person.py` — constructed-clip evaluation.

## Files

```
src/track/{roles,resident_lock}.py
src/alert/assistance.py
src/eval/multi_person.py
tests/{test_roles,test_resident_lock,test_assistance}.py
```

## Acceptance criteria

- [ ] On constructed clips, a visitor walking past or standing near the resident does
  not change the resident's severity.
- [ ] The resident track is locked at confirmation; a test asserts no other track feeds
  inactivity.
- [ ] ID switches are detected and logged; a re-entry gets a new role decision.
- [ ] Assistance events carry a measured time-to-assistance.
- [ ] Failure modes are written in `docs/ASSUMPTIONS.md` and the limitations chapter.

## Tests

| Test | Asserts |
|---|---|
| `test_roles.py` | resident at session start; newcomer is visitor; re-entry handled |
| `test_resident_lock.py` | visitor motion does not alter resident inactivity |
| `test_assistance.py` | approach produces exactly one assistance event |

## Demo / evidence

A multi-person clip where a visitor crosses the room during a fall; show the resident's
severity unchanged and the assistance event timestamp.

## Risks

| Risk | Mitigation |
|---|---|
| Role inference is unreliable | Heuristic + enrolment association; document failure modes |
| Two people enter together | No role until one is associated with enrolment; log `unknown` |
| Time pressure eats Phase 8 | Committed Feature 7, built last; time-boxed; dropping it requires a supervisor decision and is reported as future work |

## Definition of done

Multi-person clips pass the acceptance table, and the phase is tagged `phase-8` or
dropped with a recorded supervisor decision and documented as future work.
