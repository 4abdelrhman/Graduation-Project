# GitHub setup

This is a personal repository (`4abdelrhman/Graduation-Project`), public, with the owner as
the only reviewer. The goal is simple: **nobody pushes to `main` directly, everything
arrives as a pull request.**

## Add the team

**Settings → Collaborators → Add people** → add the other five members with the
**Write** role. Write is required so they can push their own branches.

## Protect `main`

**Settings → Branches → Add branch protection rule**

Branch name pattern: `main`

| Setting | Value |
|---|---|
| Require a pull request before merging | ✅ |
| Required approvals | 1 |
| Dismiss stale pull request approvals when new commits are pushed | ✅ |
| Require review from Code Owners | ✅ |
| Require status checks to pass before merging | ✅ |
| Required checks | `lint (ruff)`, `test (py3.11)`, `test (py3.12)`, `contract (frozen schemas)` |
| Require branches to be up to date before merging | ✅ |
| Require conversation resolution before merging | ✅ |
| Require linear history | ✅ |
| Allow force pushes | ❌ off |
| Allow deletions | ❌ off |

Do **not** protect `phase/*` branches — those are working branches and contributors need
to push to them freely.

## What this enforces

| Action | Contributor | Owner |
|---|---|---|
| Push to `main` | rejected (`GH006`) | rejected |
| Push to any other branch | allowed | allowed |
| Open a PR into `main` | allowed | allowed |
| Merge a PR | after the owner approves | allowed |

**Known limit:** on a user-owned repository GitHub cannot restrict *who merges*. Once the
owner approves a pull request, a collaborator with Write can press Merge. That is a team
agreement, not a technical control. Enforcing it literally would require an organization
with a `maintainers` team and "Restrict who can push to matching branches" — deliberately
not used here, because this is a college project.

## Verify

After the first push, open a test branch and try:

```bash
git push origin main        # must be rejected
git push origin test/x      # must succeed
```

## What must never be pushed

| Path | Why |
|---|---|
| `PFD_Proposal.pdf`, `Patient Fall DetectionV2.pdf` | names, student IDs, emails — public repo |
| `data/`, `results/`, `models/` | dataset licences are research-only |
| `.env` | credentials |

All are in `.gitignore`. Check with `git status --porcelain` before committing, not after.
