# Reference material

Historical documents. **Nothing here is authoritative.** The binding sources are
`PFD_Proposal.pdf` and `Patient Fall DetectionV2.pdf` (kept locally, never committed),
summarised in the root `PLAN.md`.

| Path | What it is | Status |
|---|---|---|
| `PROJECT-PLAN-2026-11-07.md` | The earlier project plan (V1). Predates the submitted proposal; assumes TensorFlow, one alert, a React dashboard. | **Superseded** — read for context only |
| `figures/fig1-system-architecture.svg` | Early block diagram from the same draft | Superseded |
| `figures/fig2-detection-cascade.svg` | Early detection cascade diagram | Superseded |
| `figures/fig3-longterm-analytics.svg` | Early long-term analytics diagram | Superseded |

Current figures are regenerated into `figures/` during Phase 7 and are the ones used in
the thesis.

## Why keep them

The draft contains reasoning that did not survive into the proposal — sensor fusion
options, dashboard sketches, an alternative phase split. When a design question comes
back ("why did we drop wearables?"), the answer is often here.

## Why they are quarantined

They contradict the binding documents in ways that are easy to copy by accident:

| Draft says | Official documents say |
|---|---|
| TensorFlow | **PyTorch** |
| One alert | **Two alerts**: v1 in 3–5 s, v2 in ≤ 60 s |
| Three severity tiers only | **0–10 index** mapped to tiers |
| Multi-person out of scope | **Multi-person tracking required** |
| React/Next.js dashboard | FastAPI + PostgreSQL/SQLite; dashboard optional |

If you find yourself implementing something from this folder, stop and check `PLAN.md`
first.
