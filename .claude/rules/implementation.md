---
name: implementation
description: How to build a new feature — spec format, sequencing, docs to update, definition of done.
---

# Implementation

## Spec before code

Required when the change touches the agent graph, the API contract, storage, or infra. Write `.claude/specs/<feature>.md`:

```
# <Feature>

## Overview
## Requirements      (numbered REQ-1, REQ-2, …)
## Interface
## Behaviour
## Test Cases
```

Do not wait for approval — implement right away, citing a `REQ-N` for each decision; the spec is reviewed at PR time. **Skip the spec** for single-file bug fixes, doc edits, dependency bumps, and copy changes — and say that you skipped it.

## Sequencing

- **Branch first:** every change (not only features) is made on a feature branch in the current checkout (Pipeline Track B, stage 2). Keep the spec, code, and verification there so the user can see the work. Use a worktree only when explicitly requested.
- Vertical slices: settings → store/util → graph node or route → schema → UI → docs. One at a time, repo runnable after each.
- **No half-wired layers**: never leave a setting nobody reads or a node nobody routes to.
- Feature-flag by settings default. New behaviour that needs infrastructure (a table, a cache module, a new API key) must degrade to a no-op when its env var is empty — **find an existing optional integration and copy its pattern**. **Local development without cloud access must keep working.**
- Smallest diff that fully solves it. Do not reformat lines you are not changing. Reuse first — state what you searched for and what you found before writing new code.
- When the local file idiom conflicts with a global rule, follow the local idiom.

## Docs touch list

Docs go stale fast. Update the rows the change affects, without asking for confirmation — locate each artifact in this repo first, and say so if one does not exist:

| Artifact | Update when |
|---|---|
| the agent-instructions file (`CLAUDE.md`, `AGENTS.md`) | layout, architecture, or the settings table changes |
| the architecture doc | any structural change |
| the API contract doc | endpoints, streaming events, error shapes, CORS, or the auth flow move |
| the example env file | a new env var |
| the settings module | a new env var (with a default) |
| the task runner (`Makefile`, `justfile`, `package.json` scripts) | a new entry point |
| the deploy workflow's env injection | the running container needs a new env var |
| the root `compose.yaml` | a new service, port, volume, or env var a container needs |
| `contracts/` in the root | a type that crosses services changes |
| the infrastructure directory | a new cloud resource or permission |
| the roadmap / gap doc | you closed a roadmap item — strike it through with `~~…~~ ✓ DONE` |
| tracked-issue files or the issue tracker | you fixed a tracked item — tick, close, or delete it |

## Definition of done

Code + **a manual verification you actually ran**, named explicitly (spec and affected docs rows are updated along the way, not a separate gate):

- start the service, then exercise the endpoint you changed
- start the UI, then perform a real end-to-end turn
- run the test/eval subset that needs no credentials, if you touched the agent

Use **one** TODO form, matching whatever the repo already uses (`# TODO(pre-prod):` or similar); if there is none, pick one and stay consistent. Strip debug scaffolding before handing off. Report actual command output — **never "should work"**. Check whether any workflow runs on `pull_request` and whether a real test suite exists; if neither, **you are the only gate** — say so, and never hand off with "CI will catch it".

## Stop and ask instead of guessing

When the change needs a new cloud resource or permission; when it alters the API or streaming-event contract; when it would add a linter, formatter, or test framework; when an infrastructure change would force resource replacement; or when two existing docs disagree.
