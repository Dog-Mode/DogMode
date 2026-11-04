---
name: managing-git
description: Branch, stage, commit, and recover safely. Use when the user says "commit this", "make a branch", "undo my last commit", "unstage", "what changed", or asks to clean up history.
argument-hint: "[branch | commit | undo | stash | status]"
allowed-tools: Bash, Read, Grep, Glob
---

# Managing git

Conventions live in `.claude/rules/managing-git.md` — read it, do not restate it. This skill is the **procedure**.

This skill does not write files. If a change to a file is needed, hand back.

## Always start here

```bash
git status --short
git branch --show-current
git diff --stat
git log --oneline -30          # read the repo's own commit + branch style
```

Show that output to the user before doing anything else, and **match the style you just read** — casing, prefixes, whether Conventional Commits are in use. Never import a convention the history does not have.

## Branching

**If you are on the default branch, branch before staging.** Never commit to it.

```bash
git switch -c <prefix>/<slug>     # prefix and separator copied from existing branches
```

Derive the slug from the actual change, not from the user's phrasing.

### Worktrees (every change)

No change is made in the primary checkout — every change, bug fixes and doc edits included, gets a worktree at `worktrees/<slug>`, cut from the remote's main. The procedure and gate live in the `implementation` skill, step 2. A plain `git switch -c` is only for re-branching inside a worktree.

```bash
git fetch origin main
git worktree add -b feat/<slug> worktrees/<slug> origin/main --no-track
git worktree list                 # what exists
make worktree-prune               # dry-run: which merged worktrees could go
make worktree-prune ARGS=--yes    # remove them (clean + merged only)
```

- First push from a worktree: `git push -u origin feat/<slug>` (only when asked).
- Never `git worktree remove --force`, and never remove a worktree with uncommitted or unpushed work. The prune script enforces this; manual removal must too.
- The prune script leaves remote branches alone. If the user wants them gone, print `git push origin --delete <branch>` and let them run it.

## Staging

- Stage **explicit paths**. Never `git add -A`, never `git add .`.
- Show `git status --short` after staging so the user sees exactly what is in.
- **Refuse and flag** if the change set contains any of these categories: an env file, an infrastructure variable file (except a committed example), a cloud or service credential file, a local editor/agent settings override, anything under a log or generated-data directory, or a file containing what looks like a key or token. Say which file and stop — do not commit around it.
- Review the staged diff before writing the message: `git diff --cached`.

## Committing

- One logical change per commit. Never mix a refactor with a behaviour change — split it.
- Subject in the repo's established style, and it must say *what changed*.
- **Reject a bare `fix`, `update`, `changes`, or `wip`.** If that is what the user asked for, propose a real subject and confirm.
- Body only when the *why* is not obvious from the diff.
- End the message with a `Co-Authored-By:` trailer naming the model running the session, not a fixed one.
- **Commit only when asked. Push only when asked.** Never both on an implied request.

## Recovery cookbook — safe forms only

| Goal | Command |
|---|---|
| discard unstaged changes to a file | `git restore <path>` |
| unstage, keep the edits | `git restore --staged <path>` |
| undo the last commit, keep the work staged | `git reset --soft HEAD~1` |
| reword the last **unpushed** commit | `git commit --amend` |
| undo a **pushed** commit | `git revert <sha>` |
| park work | `git stash push -m "<label>"` / `git stash pop` |
| find a lost commit | `git reflog` |
| see what a branch would bring | `git diff <default-branch>...<branch> --stat` |

## Destructive commands

`git reset --hard`, `git clean -fd`, `git commit --no-verify`, and amending a pushed commit are off-limits. If the user asks for one: explain the consequence, **print the exact command, and let them run it.** Do not run it for them.

Match the existing history shape. If it is a chain of PR merge or squash commits, do not rewrite it.
