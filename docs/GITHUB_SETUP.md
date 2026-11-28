# GitHub setup

Goal: a **public** repository where contributors can open pull requests, and **only the
repository owner can merge into `main`**.

Read the two options, pick one, then follow the runbook.

## Which option

| | Personal account | Organization (recommended) |
|---|---|---|
| Hard "only I can merge" | ✗ CODEOWNERS can *request* review but cannot block a merge | ✓ branch protection restricts pushes to a `maintainers` team |
| Cost | free | free |
| Effort | none | ~5 minutes, one extra layer |
| Repo URL | `github.com/4abdelrhman/patient-fall-detection` | `github.com/<org>/patient-fall-detection` |

A personal repository cannot enforce "only the owner merges": any collaborator with
`write` can merge a pull request once the approval requirement is satisfied. If the
requirement is literal, use an Organization.

## Option A — Organization (recommended)

1. Create the organization: <https://github.com/organizations/plan> → **Free**.
   Name it something durable, e.g. `pfd-cairo`.
2. Create the repository inside it:
   - Name: `patient-fall-detection`
   - Visibility: **Public**
   - Do **not** initialise with a README, `.gitignore` or licence — the local repo
     already has them.
3. Create a team `maintainers` (<https://github.com/orgs/pfd-cairo/teams>) and add
   **only yourself** with the `Maintainer` role.
4. Create a team `contributors` and add the other five members with `Write` on the
   repository. They can push branches and open PRs; they cannot merge to `main`.
5. Update `.github/CODEOWNERS`: replace `@4abdelrhman` with `@pfd-cairo/maintainers`.
6. Apply the branch protection in [§3](#3-protect-main).

## Option B — Personal account

1. Create the repository at <https://github.com/new>:
   - Name: `patient-fall-detection`
   - Visibility: **Public**
   - Do not initialise with any file.
2. Add collaborators under **Settings → Collaborators** with the `Write` role.
3. Keep `.github/CODEOWNERS` pointing at `@4abdelrhman`.
4. Apply the branch protection in [§3](#3-protect-main). It will require your approval
   on every PR, but it cannot stop a collaborator from pressing merge after that
   approval. Say so plainly to the team rather than implying otherwise.

## 3. Protect `main`

**Settings → Branches → Add branch protection rule** (or *Rulesets*).

Branch name pattern: `main`

| Setting | Value | Why |
|---|---|---|
| Require a pull request before merging | ✓ | no direct pushes |
| Required approvals | **1** | the owner approves |
| Dismiss stale approvals on new commits | ✓ | an approval must match the code |
| Require review from Code Owners | ✓ | `CODEOWNERS` covers every path |
| Require status checks to pass | ✓ | CI is the objective gate |
| Required checks | `lint (ruff)`, `test (py3.11)`, `test (py3.12)`, `contract (frozen schemas)` | names come from `.github/workflows/ci.yml` |
| Require branches to be up to date | ✓ | no merging a stale branch |
| Require linear history | ✓ | readable `git log` |
| Require conversation resolution | ✓ | no silently ignored review comments |
| Allow force pushes | ✗ | history is not rewritten on `main` |
| Allow deletions | ✗ | `main` cannot vanish |

Organization only, additional setting:

| Setting | Value |
|---|---|
| Restrict who can push to matching branches | team `maintainers` |

That last row is the one that makes "only I can merge" literal.

## 4. First push

```bash
cd "A:/Patient Fall Detection"

git init -b main
git add .
git status                      # confirm no PDF, no data, no .env
git commit -m "chore: scaffold repository, phase plans, contract and configs"

git remote add origin git@github.com:<owner>/patient-fall-detection.git
git push -u origin main
```

Use the SSH remote — the machine already authenticates as `4abdelrhman` with
`~/.ssh/id_ed25519`. HTTPS works too but will ask for a token.

Before pushing, verify that these are **not** staged:

```bash
git status --porcelain | Select-String -Pattern "\.pdf|data/|\.env$|\.idea|\.agents"
```

It must print nothing. The PDFs contain student names, IDs and emails and the repository
is public.

## 5. Create the phase branches

One long-lived branch per phase, cut from `main`:

| Phase | Branch |
|---|---|
| 0 | `phase/0-foundation` |
| 1 | `phase/1-capture-detection` |
| 2 | `phase/2-tracking-pose` |
| 3 | `phase/3-motion-classification` |
| 4 | `phase/4-confirmation` |
| 5 | `phase/5-assessment-xai` |
| 6 | `phase/6-alerts-logging` |
| 7 | `phase/7-evaluation-demo` |
| 8 | `phase/8-multi-person` |

```bash
git switch main
git switch -c phase/0-foundation
git push -u origin phase/0-foundation
git switch main
```

Repeat per phase. Protect each `phase/*` branch the same way, with the required
approvals set to 1 and the same status checks — but allow force pushes there, because a
phase branch is a working branch and a rebase is normal.

## 6. Add the CI badge (optional)

After the first successful run, add to the top of `README.md`:

```markdown
[![CI](https://github.com/<owner>/patient-fall-detection/actions/workflows/ci.yml/badge.svg)](https://github.com/<owner>/patient-fall-detection/actions/workflows/ci.yml)
```

## 7. Definition of "done" for the setup

- [ ] `main` exists and the first commit is pushed
- [ ] the repository is public and contains no PDF, dataset or `.env`
- [ ] branch protection on `main` requires a PR, 1 approval, and the four CI checks
- [ ] force pushes and deletions are disabled on `main`
- [ ] the five contributors can push branches but cannot merge to `main`
- [ ] nine `phase/*` branches exist
- [ ] `CODEOWNERS` resolves (GitHub shows no "unknown owner" warning on the file)

## 8. Things that must never be pushed

| Path | Why |
|---|---|
| `PFD_Proposal.pdf`, `Patient Fall DetectionV2.pdf` | names, student IDs, emails — public repo |
| `data/`, `results/`, `models/` | dataset licences are research-only |
| `.env` | credentials |
| `.idea/`, `.agents/` | local tooling, noise |

All of them are in `.gitignore`. Verify with `git status --porcelain` before the first
push, not after.
