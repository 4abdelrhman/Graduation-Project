# Phase 6 — Alerts and Event Logging

| Field | Value |
|---|---|
| Branch | `phase/6-alerts-logging` |
| Duration | 3 weeks |
| Depends on | Phase 4 (confirmed events), Phase 5 (assessment, async) |
| Unblocks | Phase 7 |
| Official reference | `Patient Fall DetectionV2.pdf` — Phase 6, Feature 4; `PFD_Proposal.pdf` §2 |
| Workstream | Event & API (WS-C) · Dashboard (WS-D) |

## Goal

Convert a confirmed event into **two deliberately separated alerts** and an auditable
record:

- **Alert v1** — "Fall detected", zone and confidence, target **3–5 s** after
  confirmation. It must not wait for assessment.
- **Alert v2** — fall type, severity tier and reason, target **≤ 60 s**, updating the
  same event record.

Alert v1 and the assessment pipeline run as independent async workers. If assessment
takes 30 s, v1 has already fired.

## Inputs

- Confirmed event from Phase 4.
- Assessment from Phase 5 (asynchronous).
- `configs/default.yaml` (`alerts`, `storage`).

## Outputs

- Alert objects with `version`, `t_issued`, `t_confirmed`, `payload`, `route`.
- An event store row per event, updated in place when v2 arrives.
- FastAPI service with REST + WebSocket.
- `results/latency.json` — measured p50/p95 for confirmation→v1 and confirmation→v2.

## Tasks

### Alerts

- [ ] `src/alert/tiers.py`
  - `low → check-in`, `moderate → caregiver`, `high → caregiver + family`.
  - Low confidence promotes one tier and sets a `low-confidence` label.
- [ ] `src/alert/alert_v1.py`
  - Payload: event id, timestamp, zone, confidence, "fall detected".
  - No dependency on `src.assess` or `src.explain`.
- [ ] `src/alert/alert_v2.py`
  - Payload: fall type, severity tier, reason string, low-confidence flag.
  - Updates the existing record; never creates a second alarm.
- [ ] `src/alert/dispatcher.py`
  - Two independent `asyncio` workers (or threads) with separate queues.
  - v1 is enqueued at confirmation; v2 when assessment resolves.
  - A slow or failing v2 worker must not delay v1.
- [ ] `src/alert/channels.py`
  - Console channel (always on), UI channel, optional webhook / Telegram mock.
  - Wi-Fi only; no cellular dependency.
  - Delivery status recorded (`queued | delivered | failed`).

### Event store

- [ ] `src/log/event_store.py`
  - SQLite for development, PostgreSQL for deployment; same interface.
  - Fields: event id, video/subject/track, candidate/confirmed timestamps, outcome,
    evidence, fall type, severity score/tier, reason, low-confidence, alert v1/v2
    timestamps + status, acknowledged_at, metadata.
  - Records are **updatable**; every update appends an audit row.
  - A rejected candidate is stored with `outcome = "rejected"` and no alert fields.
- [ ] `src/log/migrations/` — schema versioning; no manual edits to a live database.

### Service

- [ ] `src/service/api.py` — FastAPI:
  - `POST /events` (internal, from the pipeline)
  - `GET /events`, `GET /events/{id}`
  - `POST /events/{id}/acknowledge`
  - `WS /events/stream` — pushes new and updated events.
- [ ] `src/service/schemas.py` — Pydantic models matching `EventRecord`.
- [ ] `scripts/run_service.py` — uvicorn entry point.
- [ ] Minimal alert panel (Streamlit or static page) that shows v1 → v2 in order.

## Files

```
src/alert/{__init__,tiers,alert_v1,alert_v2,dispatcher,channels}.py
src/log/{__init__,event_store}.py
src/log/migrations/
src/service/{__init__,api,schemas}.py
src/app/alert_panel.py
scripts/run_service.py
tests/{test_tiers,test_dispatcher,test_event_store,test_api}.py
```

## Acceptance criteria

- [ ] **Independence:** a test artificially delays assessment by 30 s and proves v1 is
  still emitted within its target.
- [ ] v2 updates the same record; the record count does not increase.
- [ ] Latency is measured, not asserted: `results/latency.json` contains p50 and p95
  for confirmation→v1 and confirmation→v2.
- [ ] Every event has a delivery status for both alerts.
- [ ] Rejected candidates are stored and never alerted.
- [ ] Tier routing is correct for all three tiers, including low-confidence promotion.
- [ ] `POST /events/{id}/acknowledge` writes an audit entry.
- [ ] The WebSocket pushes an update when v2 arrives, without a page refresh.
- [ ] No alert path imports `src.assess` (a test asserts it).

## Tests

| Test | Asserts |
|---|---|
| `test_tiers.py` | three tiers route correctly; promotion + label |
| `test_dispatcher.py` | v1 fires with v2 blocked; queues are independent |
| `test_event_store.py` | create → update → audit; rejected path |
| `test_api.py` | REST round-trip; acknowledge; WebSocket receives an update |

## Demo / evidence

```bash
python scripts/run_service.py
# in another terminal, replay a clip through the pipeline
```

Attach to the PR: the v1/v2 timeline, `results/latency.json`, and a screenshot of the
alert panel showing v1 then v2.

## Risks

| Risk | Mitigation |
|---|---|
| Two alerts cause fatigue | v2 is an update to the same record, not a new alarm; measure the gap |
| v2 races v1 | Independent queues; v1 never waits on assessment |
| Event store schema churn | Versioned migrations from the first commit |
| Delivery failure is silent | Status per alert; failed delivery is visible in the record |

## Definition of done

A confirmed event produces v1, then v2, both stored and visible, with measured latency,
and the phase is tagged `phase-6`.

## Handoff to Phase 7

Phase 7 measures the whole system and builds the demo UI on top of the service.
