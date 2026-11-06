---
name: managing-git
description: Branch, stage, commit, recover safely, and manage the one-submodule-per-microservice layout. Use when the user says "commit this", "make a branch", "undo my last commit", "unstage", "what changed", "new service", "add a submodule", "bump the service", or asks to clean up history.
argument-hint: "[branch | commit | undo | stash | status | submodule]"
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

### Work in the current checkout

Keep changes visible in the user's current checkout. Start a new task on a branch cut from the remote's main, or continue the existing feature branch for the same task. Inspect and preserve uncommitted work before switching. The procedure and gate live in the `implementation` skill, step 2.

```bash
git fetch origin main
git switch -c feat/<slug> origin/main --no-track
```

- First push: `git push -u origin feat/<slug>` (only when asked).
- Create a worktree only when the user explicitly requests one, as a sibling checkout at the workspace root beside the primary repository. Never put it inside the repository or in a `worktrees/` folder.
- Leave remote branches alone. If the user wants them gone, print `git push origin --delete <branch>` and let them run it.

### Explicitly requested worktrees

From the primary repository root, use `git worktree add -b feat/<slug> ../<repo>-<slug> origin/main --no-track`
after fetching. For a service submodule, place its worktree at the same workspace root beside the
parent repository, not under `services/`.

Cleanup is part of finishing the task. Once its changes are merged, inspect
`git -C <path> status --short --untracked-files=all --ignored` and confirm the branch is contained in
the fetched remote target branch. If clean and merged, run `git worktree remove <path>` from outside
the worktree. Never force removal or discard uncommitted or unpushed work. If local files or
unmerged work prevent cleanup, preserve them and report the obstacle.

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

## Submodules (one per microservice)

Rules: `managing-git.md`, "Submodules". Read the state first:

```bash
git submodule status       # sha per service; "-" = not initialized, "+" = checkout differs from the gitlink
git submodule summary      # commits between each gitlink and its checkout
```

### Clone or fresh worktree

```bash
git clone --recurse-submodules https://github.com/Dog-Mode/DogMode.git
git submodule update --init --recursive      # existing clone, or right after `git worktree add`
git config push.recurseSubmodules check      # per clone: refuses to push a parent pointing at unpushed service commits
```

### Add a service (only on the user's approval: it creates a remote repo)

Service first, parent second: the service's `AGENTS.md` must be on its `origin/main` before the parent commits the gitlink.

```bash
gh repo create Dog-Mode/<service> --private --add-readme   # submodule add needs at least one commit
git submodule add -b main ../<service>.git services/<service>
git -C services/<service> switch -c feat/<slug> origin/main --no-track
# write CLAUDE.md and AGENTS.md (below) in services/<service>, then commit, push and open the PR in the service repo
# after that PR is merged:
git submodule update --remote services/<service>           # checkout moves to the merged commit
git -C services/<service> log --oneline -1                 # confirm AGENTS.md is in it
git status --short                                         # expect .gitmodules, services/<service>, AGENTS.md (table row) and compose.yaml
git add .gitmodules services/<service> AGENTS.md compose.yaml   # plus the gateway config, if the route lives outside compose.yaml
```

The two files in the service repo are a one-line `CLAUDE.md` with `@AGENTS.md`, and an `AGENTS.md` with these sections, filled in by the owner:

| Section | Content |
|---|---|
| Owner | Who decides the stack and conventions |
| Responsibility | What the service does and what it does not do |
| Stack | Language and version, framework, package manager |
| Commands | Install, run, test, lint, each as the exact command |
| Conventions | Style, naming, logging, error handling, tests: whatever the owner picked |
| Contracts | APIs and events it exposes and consumes, with a link to each spec |
| Data | The stores it owns; no other service reads or writes them |

A section the owner has not decided yet says `TBD` rather than being left out. In the parent, add the service's row to the services table in the root `AGENTS.md`, in the same commit as the submodule. The service's own `AGENTS.md` is authoritative; the root row is an index, so a change to the service's Owner or Stack updates the root row in the parent commit that bumps the pointer.

Per `architecture.md`, the service repo also ships a `Dockerfile`, a dependency-free `GET /health`, its OpenAPI file and an example env file, and the same parent commit adds the service and its gateway route to the root `compose.yaml` (create the file with the first service).

### Change a service

Inside the current parent checkout, after `git submodule update --init --recursive`:

```bash
git -C services/<service> fetch origin main
git -C services/<service> switch -c feat/<slug> origin/main --no-track
# edit, commit, push and open the PR in the service repo
```

### Bump the pointer (after the service PR is merged)

```bash
git submodule update --remote services/<service>   # checkout moves to the service's origin/main
git -C services/<service> log --oneline -1         # confirm it is the merged commit
git add services/<service>
```

Several services in one change: bump all of them, then make one commit.

### Remove a service

Destructive. Print these and let the user run them:

```bash
git submodule deinit -f services/<service>
git rm services/<service>
rm -rf .git/modules/services/<service>
```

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
