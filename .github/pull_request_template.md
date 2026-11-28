<!--
  Pull request template. Fill in every section. A PR that cannot be reviewed in
  20 minutes is too large — split it.
-->

## What this PR does

<!-- One paragraph. What behaviour changes, and why. -->

## Phase / task

- Phase: `phase/N-slug`
- Task branch: `phase/N/<name>-<task>`
- Related plan: `phases/NN-slug/PLAN.md`
- Related issue: #

## Data contract

- [ ] Does **not** change the record shape in `contracts/`
- [ ] Changes the record shape — version bumped and owner approved (explain below)

<!-- If the contract changes, describe the bump and the migration. -->

## How it was verified

<!-- Paste the command(s) you ran and the output summary. -->

```bash
pytest -q
ruff check .
ruff format --check .
```

## Evidence

<!-- Link or paste the artefact a human can inspect: JSONL lines, a table, a
     screenshot, a latency number, a confusion matrix. -->

## Checklist

- [ ] Targets the correct `phase/N-slug` branch, not `main`
- [ ] `ruff check` and `ruff format --check` pass
- [ ] `pytest` passes, and a new test fails when the behaviour is wrong
- [ ] Degrades safely on `pose_valid == false` / `frame_ok == false`
- [ ] No dataset files, video, checkpoints, `.env`, or personal data
- [ ] `docs/ASSUMPTIONS.md` updated if something unverified was assumed
- [ ] Config values live in `configs/*.yaml`, not hard-coded
- [ ] Numbers reported here come from a committed script
