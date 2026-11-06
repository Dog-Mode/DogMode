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

## 2. Branch in the current checkout

Every change — feature, bug fix, doc or rule edit — stays in the user's current checkout on a feature branch. Start new tasks from the **remote's** main; continue the current branch for the same task. `<slug>` is snake_case and derived from the feature (match `feat/agent_improvements`, `feat/queues`).

```bash
git status --short
git fetch origin main
git switch -c feat/<slug> origin/main --no-track
```

Preserve existing uncommitted work. If switching would overwrite it, stop and resolve that conflict with the user; never discard it. Keep edits and verification in this checkout, using its existing environment and declared commands. Create a worktree only when the user explicitly requests one.

When requested, put the worktree beside the primary repository at the workspace root, never inside
the repository or in a `worktrees/` folder. Follow the `managing-git` skill's worktree procedure.

**Gate for a new branch:** `git branch --show-current` prints `feat/<slug>` **and** `git merge-base HEAD origin/main` equals `git rev-parse origin/main`. Create the branch before writing the spec or code. If the intended branch already exists, inspect whether it belongs to this task before continuing; never reset it to reuse its name.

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

If the user requested a worktree, remove it as part of finishing the task once the changes are merged.
Follow the `managing-git` cleanup checks, including untracked and ignored files. Never force removal,
discard uncommitted or unpushed work, or delete the remote branch automatically. Report any obstacle
that prevents cleanup instead of silently leaving the worktree behind.
