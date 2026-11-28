# Phase 5 — Fall Assessment and XAI

| Field | Value |
|---|---|
| Branch | `phase/5-assessment-xai` |
| Duration | 3 weeks |
| Depends on | Phase 4 (confirmed events) |
| Unblocks | Phase 6 |
| Official reference | `Patient Fall DetectionV2.pdf` — Phase 5, Features 3/6; `PFD_Proposal.pdf` §2 |
| Workstream | Modelling (WS-B) compute · Dashboard (WS-D) display |

## Goal

For each confirmed fall, produce:

1. a **fall type** (forward / backward / lateral / chair / unknown),
2. a **0–10 severity score** from five transparent signals, mapped to a tier,
3. a resident **fragility modifier**,
4. a **written reason string** a caregiver can read,
5. **explanations** — temporal Grad-CAM and per-joint occlusion attribution.

No LLM is allowed anywhere in this path. The reason string is a deterministic
template.

## Inputs

- Confirmed event + evidence from Phase 4.
- The window tensor and model from Phase 3.
- Enrolment baseline (X2) when available.
- `configs/severity.yaml`.

## Outputs

- `Assessment`: `fall_type`, `severity_score`, `severity_tier`, `reason`,
  `low_confidence`, `fragility`.
- `Explanation`: Grad-CAM time–frequency map, ranked joint attributions.
- An assessment card (JSON + rendered panel) for the dashboard.

## Tasks

### Assessment

- [ ] `src/assess/fall_type.py`
  - Take the type head's argmax, then refine with trunk orientation and final resting
    posture.
  - If the evidence does not support a direction, return `unknown` rather than guess.
- [ ] `src/assess/severity.py` — the 0–10 index:

| Signal | Points | Source |
|---|---|---|
| Impact (hip velocity; fall strategy if uncalibrated) | 0–3 | Phase 4 evidence |
| Time to first movement after impact | 0–3 | track motion after impact |
| Impact orientation (backward/head-side worse) | 0–2 | trunk angle |
| Zone (hazardous areas) | 0–1 | `zones.yaml` |
| Recovery attempt (none = +1, attempted = 0) | 0–1 | standing-up event |

  - Tiers: `0–3 low`, `4–6 moderate`, `7–10 high`.
  - **Fail upward:** if confidence < `assess.low_conf_thr`, raise the tier by one and
    set `low_confidence = true`.
  - The score is labelled **provisional** in every output. Never call it impact force.
- [ ] `src/assess/fragility.py`
  - X2 enrolment: 3 m walk, 30 s TUG, 30 s standing → `robust | moderate | frail`.
  - `frail` raises the tier by one. It never lowers it.
  - Datasets have no enrolment: use the uncalibrated path and say so in the log.
- [ ] `src/assess/reason.py`
  - Deterministic template, e.g.
    `"Rapid downward hip movement (v=2.31) followed by 6 s without movement in zone: floor; resident fragility: frail."`
  - No randomness, no LLM, no free-form generation.
- [ ] `configs/severity.yaml` — signal table, tier cut-offs, fragility modifier.

### Explainability

- [ ] `src/explain/gradcam.py`
  - Temporal Grad-CAM over the STFT representation: which time–frequency region drove
    the fall probability.
  - Render a heatmap aligned to the window.
- [ ] `src/explain/joint_occlusion.py`
  - Occlude one joint's trajectory at a time (zero or mean impute).
  - Record the drop in fall confidence; return a ranked joint list.
  - This ranking is what a clinician reads.
- [ ] `src/explain/render.py` — per-joint bar chart + saliency panel.

## Files

```
src/assess/{__init__,fall_type,severity,fragility,reason}.py
src/explain/{__init__,gradcam,joint_occlusion,render}.py
configs/severity.yaml
scripts/{assess,explain}.py
tests/{test_severity,test_fragility,test_reason,test_fall_type,test_xai}.py
```

## Acceptance criteria

- [ ] **Monotonicity:** worsening any signal never lowers the score (property test over
  synthetic cases).
- [ ] **Fail-upward:** low confidence raises the tier by one and sets the label.
- [ ] **Fragility:** `frail` raises the tier by one; `robust` never lowers it.
- [ ] The tier never decreases through the fragility or low-confidence paths.
- [ ] Every tier has a reason string; the string is identical for identical inputs.
- [ ] **Deletion test:** occluding the top-attributed joints reduces fall confidence
  more than occluding random joints (report the gap).
- [ ] **Randomisation sanity check:** Grad-CAM changes when the model is re-initialised.
- [ ] The assessment card validates against its JSON schema.
- [ ] No LLM call exists anywhere in `src/assess/` or `src/explain/`.

## Tests

| Test | Asserts |
|---|---|
| `test_severity.py` | monotonicity; tier cut-offs; score bounded 0–10 |
| `test_severity.py` | low confidence bumps exactly one tier |
| `test_fragility.py` | frail +1, robust +0, never negative |
| `test_reason.py` | deterministic output; all placeholders filled |
| `test_fall_type.py` | unknown when evidence is insufficient |
| `test_xai.py` | deletion gap > 0; randomisation changes the map |

## Demo / evidence

```bash
python scripts/assess.py --event results/events.jsonl --event-id evt_0001
python scripts/explain.py --event results/events.jsonl --event-id evt_0001
```

Attach to the PR: an assessment card, a reason string, a joint-attribution bar chart,
and the deletion-test numbers.

## Risks

| Risk | Mitigation |
|---|---|
| 0–10 overclaims precision | Label provisional; report tier accuracy ±1; never call it injury severity |
| No severity ground truth in any dataset | Treat as a rule index; state it in the limitations chapter |
| Grad-CAM on 60 samples is coarse | Show it as supporting evidence; per-joint attribution is the primary explanation |
| Fragility has no dataset labels | Uncalibrated path; document the assumption |

## Definition of done

Every confirmed event yields a type, a provisional score, a tier, a reason and an
attribution, all passing the monotonicity and sanity tests, and the phase is tagged
`phase-5`.

## Handoff to Phase 6

Phase 6 receives the assessment asynchronously. Alert v1 must not wait for it.
