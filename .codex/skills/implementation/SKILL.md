---
name: implementation
description: Build a new feature end to end — scope, spec, grill, vertical slices, docs, review. Use when the user says "implement", "add a feature", "build", or hands over a spec path. This is the executable form of Pipeline Track B.
argument-hint: "<feature description | path to an existing spec>"
---

# Implementation

The executable form of **Pipeline Track B**. Announce each step as you enter it.

Load `.claude/rules/implementation.md` plus the domain rule (`backend.md` and/or `frontend.md`) before starting.

## 1. Scope

One paragraph: what will exist when this is done, what explicitly will not. Check the repo's roadmap or gap doc first — the feature may already be scoped there (and if you close a roadmap item, you owe it a strike-through).

**Gate:** ambiguity in the *contract* — endpoint shape, streaming event names, storage layout, auth behaviour — is a question for the user **now**, not a guess to be discovered later.

## 2. Isolate in a worktree

Every change — feature, bug fix, doc or rule edit — gets its own worktree and branch, cut from the **remote's** main, at `worktrees/<slug>` in the project root. `<slug>` is snake_case and derived from the feature (match `feat/agent_improvements`, `feat/queues`).

```bash
git fetch origin main
git worktree add -b feat/<slug> worktrees/<slug> origin/main --no-track
```

Then enter it with `EnterWorktree` and `path: "worktrees/<slug>"` (the tool's own `name` form would put it under `.claude/worktrees/` with a different branch name — do not use it). Inside the worktree:

- `make install` — the worktree has no `.venv`.
- `.env` is gitignored, so it is absent. If the feature needs live services, `cp ../../.env .env`. Never read or print it.
- Uncommitted changes in the primary checkout are not carried over, by design.
- `make run` binds `:8000` and Redis Stack is shared; do not run two worktrees' servers at once. Run `pytest`/searches from inside one worktree — from the primary checkout they would also walk `worktrees/`.

**Gate:** `git branch --show-current` prints `feat/<slug>` **and** `git merge-base HEAD origin/main` equals `git rev-parse origin/main`. Nothing below this step — spec included, since `.claude/specs/` is written inside the worktree — happens before both hold. If `worktrees/<slug>` or the branch already exists, stop and ask rather than reusing it.

## 3. Name the analogue

Read the nearest existing thing and say which one you are copying:

| Building | Read |
|---|---|
| a store or persistence layer | the existing store/repository module |
| a tool the agent can call | an existing tool module and its registry list |
| an agent step | the graph/pipeline definition **and** the state type |
| a route | the route module and the schema module |
| a cloud resource | the matching infrastructure file, plus the permissions file |
| UI | the existing client, and any reference/fallback UI |

**Gate:** if you cannot name an analogue with a path, you have not explored enough.

## 4. Spec

Required when the agent graph, API contract, storage, or infra changes. Write `.claude/specs/<feature>.md` from `references/spec-template.md`.

`.claude/specs/` may not exist — create it. The format lives in this skill's reference; do not add a separate README for it.

**No approval gate:** write the spec and continue; it is reviewed at PR time. If the change is small enough to skip the spec, say so and say why.

## 5. Grill the spec

Run the `grilling` skill in plan mode against your own spec. Always. Amend the spec with what survives; record what you explicitly accept.

## 6. Diagram if structural

A new agent step, a new cloud resource, or a new cross-service flow earns a diagram — `drawio-diagram` for something that belongs in the repo, `miro-diagram` for a shared board.

## 7. Build in vertical slices

Announce each slice. Order: **settings → store/util → node or route → schema → UI → docs.**

- The repo stays runnable after every slice.
- Cite the `REQ-N` each decision serves.
- New behaviour needing infrastructure degrades to a no-op when its env var is empty — find an existing optional integration and copy its pattern. **Local development without cloud access keeps working.**
- **No half-wired layers:** no setting nobody reads, no node nobody routes to.

## 8. Verify and walk the docs touch list

Run a real check and print its output — start the service and hit the endpoint, start the UI and do a live turn, run the credential-free test/eval subset if you touched the agent. Use the repo's declared task-runner targets, and delegate live app verification to the built-in `/run` where it fits.

If you could not verify (needs cloud credentials, needs a real token), **say so in those words.** Then check whether anything actually gates PRs — if nothing runs on `pull_request` and there is no real suite, nothing downstream will catch it and you must say that too.

Then update the rows of the docs touch list in `implementation.md` that the change affects, without asking for confirmation.

## 9. Hand off and suggest a review

Only after the **entire** implementation is finished and verified, summarise what was done and *suggest* the next steps: `/code-review` on the diff → the `pr-review` skill → `managing-git` for the commit → `github-cli` to open the PR. The branch already exists from step 2.

**Do not run `/code-review` or `pr-review` yourself** — not between slices, not before this hand-off. They are suggestions for the user to accept; run them only when asked.

Leave the worktree in place until the PR merges. Afterwards run `make worktree-prune` (dry-run), then `make worktree-prune ARGS=--yes`; it removes only clean worktrees whose branch is merged. It does not delete the remote branch.
