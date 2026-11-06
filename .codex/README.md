# AI-engineering harness

A portable Claude Code harness for LLM-application work: rules that stay in context and skills
invoked on demand. Nothing here names a specific project — every
repo-specific fact is written as a **discovery instruction** ("read the lockfile to find the
package manager", "check which workflows trigger on `pull_request`") rather than an assertion,
so the harness is correct in a repo it has never seen.

It is opinionated about LLM applications specifically: agent state discipline, prompt-injection
surface, model tiering and token cost, hot-vs-durable conversation memory, evals, and streaming
contracts.

## Install

1. Copy `.claude/` into the target repo root.
2. Paste the **Working agreements** block below into the repo's `CLAUDE.md` (or `AGENTS.md`),
   right after the project overview.
3. Add `.claude/settings.local.json` to `.gitignore`, and keep `.claude/settings.json` committed
   — the first is per-machine (model pins, provider env vars), the second is shared. Here the shared
   one is empty: no allow or deny list, so permissions come from each person's own mode and settings.
4. Optional: add `.mcp.json` for the Miro server — see
   `skills/miro-diagram/references/mcp-setup.md`.

```markdown
## Working agreements

The five rules below are always in context:

@.claude/rules/general.md
@.claude/rules/architecture.md
@.claude/rules/pipeline.md
@.claude/rules/coding-standards.md
@.claude/rules/managing-git.md

These are **not** auto-loaded — read the file when the row's trigger applies:

| Rule | Read it when |
|---|---|
| `.claude/rules/backend.md` | touching application source or tests |
| `.claude/rules/frontend.md` | touching UI code or the API contract doc |
| `.claude/rules/implementation.md` | building a new feature (Pipeline Track B) |
| `.claude/rules/pr-review.md` | reviewing a diff or a PR |

`.claude/rules/pipeline.md` is the entry point for every non-trivial task: pick a track
(bug fix / new feature / open-ended problem) and follow its stages.
```

## Rules

| Rule | Loaded | What it governs |
|---|---|---|
| `general.md` | always | Toolchain and package-manager discovery, dependency hygiene, env vars, secrets, which docs to distrust |
| `architecture.md` | always | Split by business capability, database per service, contracts, communication, Docker Compose |
| `pipeline.md` | always | The three tracks (bug / feature / open problem), their gates, and the cross-track invariants |
| `coding-standards.md` | always | Per-service conventions win (each service has its own owner and stack); Python defaults otherwise |
| `managing-git.md` | always | Branching, commit messages **matched to the repo's own history**, never-commit categories, one submodule per microservice |
| `backend.md` | on demand | Agent-graph invariants, route auth and ownership, hot vs durable stores, evals |
| `frontend.md` | on demand | TypeScript strictness, services layer, session handling, the streaming-client contract |
| `implementation.md` | on demand | Spec format, vertical slices, the docs touch list, definition of done |
| `pr-review.md` | on demand | Hard-fail findings, contract sync, cost and infra findings, the severity ladder |

## Skills

| Skill | Use it for |
|---|---|
| `implementation` | Building a feature end to end on a branch in the current checkout — the executable form of Pipeline Track B |
| `grilling` | Adversarially attacking a plan, spec, or diff before committing to it |
| `pr-review` | Orchestrating a review: delegate correctness to the built-ins, then apply the repo layer |
| `managing-git` | Branch, stage, commit, recover safely, and add, change, bump or remove service submodules |
| `github-cli` | PRs, issues, workflow runs, and secrets via `gh` — read first, mutate only on approval |
| `coding-standards` | Auditing a diff against the written conventions (the substitute when no linter exists) |
| `drawio-diagram` | Hand-authoring an editable `.drawio` as uncompressed mxGraph XML |
| `miro-diagram` | Building a shared Miro board through an MCP server |

## Tuning it to your repo

The harness is designed to work unmodified, but three things are worth a pass on arrival:

- **`settings.json`** — empty in this repo, so nothing is pre-allowed or blocked. The written rules
  (`general.md`, `managing-git.md`) still forbid destructive commands and reading secret files; only
  the tool-level enforcement is gone.
- **`coding-standards.md`** — it sets which conventions win per microservice, plus Python
  defaults for a service that defines none. Do not rewrite it to one house style: each service's
  style belongs in that service's own `AGENTS.md` "Conventions" section, set by its owner.
- **Branches** — every change (any track, trivial or not) stays in the current checkout on a feature
  branch from `origin/<default>`, so the user can see the edits. Preserve existing work when switching.
  Use a worktree only when the user explicitly requests one: create a sibling checkout at the workspace
  root (e.g. `../dogmode-<slug>`), never inside the repo or a `worktrees/` folder. Remove it when the task
  is finished and its changes are merged, after checking for local files and unpushed work.
  Match the repo's branch convention.
- **Anything that turns out to be a stable fact in your repo** (the package manager, whether CI
  gates PRs, the commit convention) is better stated in your `CLAUDE.md` than rediscovered every
  session. The discovery instructions are the safe default, not the optimum.
