# Contributing

## First-time setup

```bash
git clone git@github.com:4abdelrhman/Graduation-Project.git
cd Graduation-Project

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -e ".[dev]"          # core + test tooling, no heavy CV dependencies
pytest -q                        # should be green before you start
```

Then read [`PLAN.md`](PLAN.md) for the design decisions and the build rule, and open the
plan for the phase you are working on under `phases/` — that is your task list.

The repository is built **one phase at a time**: a folder or file exists only once its
phase needs it. There are no placeholders for future phases; please don't create them.

## Branch model

`main` is protected and always green. Nobody pushes to it directly.

```
main
 └── phase/N-slug            one long-lived branch per phase
      └── phase/N/<name>-<task>   short-lived task branches
```

1. **Start a phase** (owner only):
   ```bash
   git switch main && git pull
   git switch -c phase/2-tracking-pose
   git push -u origin phase/2-tracking-pose
   ```
2. **Start a task** (everyone):
   ```bash
   git switch -c phase/2/ahmed-kalman origin/phase/2-tracking-pose
   ```
3. **Open a PR into the phase branch**, not into `main`. CI must pass and the owner
   must approve.
4. **Close a phase** (owner only): PR `phase/N-slug` → `main`, tag `phase-N`, delete
   the branch.

Rebase or merge `main` into the active phase branch at least once a week so it does
not drift.

## Commits

[Conventional Commits](https://www.conventionalcommits.org/):

```
feat(pose): map mediapipe 33 landmarks to 17 coco joints
fix(window): keep the last partial window instead of dropping it
docs(plan): clarify phase 4 confirmation tests
test(confirm): cover inactivity boundary
chore(deps): pin ultralytics
```

Allowed types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`,
`chore`, `exp` (experiments).

## Pull requests

Every PR must:

- [ ] Target the correct `phase/N-slug` branch
- [ ] Pass `ruff check`, `ruff format --check` and `pytest`
- [ ] Honour the data contract in `contracts/`
- [ ] Include a test that fails when the behaviour is wrong
- [ ] Degrade safely on `pose_valid == false` / `frame_ok == false`
- [ ] Show its output somewhere a human can inspect (log, JSONL, demo)
- [ ] Add an entry to `docs/ASSUMPTIONS.md` if it assumes something unverified
- [ ] Contain **no** dataset files, video, checkpoints, `.env`, or personal data

Keep PRs small. A PR that cannot be reviewed in 20 minutes is too large.

## Code style

- Python 3.11, type hints on public functions, `from __future__ import annotations`.
- `ruff` for lint and format (line length 100).
- One module per responsibility; no god scripts.
- Configuration lives in `configs/*.yaml`, never hard-coded in modules.
- Paths come from `PFD_*` environment variables with sane defaults.

## Data policy

- Never commit anything under `data/`, `results/`, `models/`, or `runs/`.
- Never commit the official proposal PDFs — they contain names, student IDs and
  emails. They are excluded in `.gitignore`; keep them out of the public repo.
- If you need a fixture for a test, keep it tiny and synthetic, and place it under
  `tests/fixtures/`.

## Review

The repository owner is the only approver. Review turnaround target: one working day.
If a PR is blocked, say what is missing in a comment rather than merging and fixing
later.
