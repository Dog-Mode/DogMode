---
name: github-cli
description: Drive the gh CLI for PRs, issues, workflow runs, and repo secrets. Use when the user says "open a PR", "why did the deploy fail", "check CI", "list runs", "set a secret", or names a GitHub workflow.
argument-hint: "<what you want, in plain words>"
---

# GitHub CLI

Establish the context before the first real command — do not assume the repo, the default branch, or the token's scopes:

```bash
gh auth status
gh repo view --json nameWithOwner,defaultBranchRef
```

See `references/cookbook.md` for the command recipes.

## Read first, act second

Start with a read-only command, show its output, then propose the mutating step.

```bash
gh pr list --limit 10
gh pr view <n> --json title,state,headRefName,mergeable,reviewDecision
gh run list --limit 10
gh run view <id> --log-failed        # the fast path for "why did it fail"
```

## Know what a workflow does before dispatching it

**Never dispatch a workflow you have not read.** List them, then read the trigger block and the inputs:

```bash
gh workflow list
grep -l 'pull_request' .github/workflows/*          # what, if anything, gates PRs
```

Treat a workflow as **requiring explicit approval** when it applies infrastructure, deploys, publishes, or destroys — including anything that plans *and* applies in one run. And when a workflow guards itself with a typed confirmation input (a literal `destroy`, `yes`, or the environment name), **never supply that input on the user's behalf**: print the command and let the user run it.

## Mutating commands need a go-ahead

**State the exact command and wait for approval** before running any of: `gh pr merge`, `gh pr close`, `gh workflow run`, `gh run rerun`, `gh secret set`, `gh variable set`, `gh release create`, `gh repo edit`, `gh api -X POST|PATCH|PUT|DELETE`.

## Secrets

Never echo, log, or paste a secret value — not into a command, not into the transcript. **If the repo has its own secret-setting script, prefer it** over ad-hoc `gh secret set`, which puts the value in shell history and in this transcript. To check what exists, list names only:

```bash
gh secret list
gh variable list
gh variable list --env <environment>
```

## Opening a PR

Delegate branch and commit hygiene to the `managing-git` skill first, then:

```bash
gh pr create --base <default-branch> --head <branch> --title "<subject in the repo's style>" --body-file -
```

Show the title and body text before creating. Body: what changed, why, how it was verified, and anything deliberately left out. **If no workflow runs on `pull_request`, name a real manual check** instead of implying CI covers it. End the body with the generated-with line.
