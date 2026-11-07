---
name: pipeline
description: The mandatory approach for any non-trivial task — pick a track (bug / feature / open problem), then follow its stages.
---

# Pipeline

Every non-trivial request enters one of three tracks. **Announce the track and the stage you are in.** Trivial work — a typo, a one-line doc edit, a dependency bump — skips the tracks, never the branch: say "trivial, skipping pipeline" and work on a branch in the current checkout (see the invariants below). Never write code before the track's first gate.

## Kanban lifecycle and PR gate

- Task cards must be repository-backed GitHub issues, never project drafts. Use `Dog-Mode/DogMode` for shared project planning and the owning service repo for service-specific tasks. Assign the confirmed responsible person and link delivery PRs through GitHub's native Development relationship (`addCloseIssueReferences` via GraphQL), rather than comments or URL lists. When verified delivery is Done, close the issue as completed as well.
- Before starting a new actionable task, find its card in [DogMode Kanban](https://github.com/orgs/Dog-Mode/projects/2), or create one with the agreed scope, acceptance criteria, dependencies and verification. Set it to **In Progress** before implementation, configuration or infrastructure changes, including trivial work.
- Follow-ups on the same work stay on the existing card. An informational question alone does not start an implementation task. Do not duplicate cards for each message.
- Open a PR only when **all agreed acceptance criteria are complete and verified**. Record actual verification and link the card. A partial implementation or merged bootstrap does not complete a broader task.
- **Only exception authorized by the user: F5, Cognito authentication.** This task may have multiple PRs, each covering a complete, verified scope. Keep F5 In Progress until its full acceptance criteria are satisfied. This exception does not apply to other tasks or authorize commits, pushes or merges on its own.
- If a prerequisite is missing, keep the card In Progress and record what is blocked. Do not open a partial or draft PR, silently drop acceptance criteria, or retrospectively narrow/split the task to justify a PR; a scope change needs the user's agreement.
- When delivery includes a PR, move the card to **Done** after the completed change is merged and verified. Otherwise move it to Done after the agreed deliverable is complete and verified. Commit, push, PR creation and merge remain subject to the user's authorization.

## Track A — fix a bug

1. **Reproduce or localize.** Get the exact symptom, error text, endpoint, or log line. Check the repo's tracked-issue files and issue tracker first — it may already be a known, deliberate item. *Gate: if you cannot state the failing path in one sentence with `file:line`, keep reading. Do not patch.*
2. **Root-cause, do not symptom-patch.** Trace callers and callees. Distinguish "wrong code" from "wrong assumption about a cache TTL, a stored item's shape, or a model provider's response shape". *Gate: write one sentence — "the cause is X at `file:line`; the symptom appears at `file:line` because Y."*
3. **Blast radius.** Who else calls this? Does it change the streaming/event contract, a stored item shape, a TTL, or a permission need? Is there a migration concern for records already written?
4. **Grill the fix** — `grilling` skill, diff mode. **Mandatory** when the fix touches auth, guardrails, tenancy/ownership checks, persistence, or a model call path. *Gate: every finding answered or explicitly accepted.*
5. **Fix minimally, on a branch in the current checkout** (Track B, stage 2 — create it before the first edit). The smallest change that removes the cause. No drive-by refactors, no opportunistic typing migration, no reformatting.
6. **Verify for real.** Name the command you ran. If you could not verify — needs cloud credentials, needs a real token — **say so in those words**. *Gate: no fabricated verification, ever.*
7. **Record.** Tick or remove the tracked item if it was tracked; update docs if behaviour changed; then `managing-git`.

## Track B — implement something new

1. **Restate + scope.** One paragraph: what will exist when done, what explicitly will not. Check the repo's roadmap or gap docs — it may already be scoped there. *Gate: ambiguity in the contract (endpoint shape, event names, storage layout) ⇒ ask now, not after coding.*
2. **Branch in the current checkout.** Inspect `git status --short`, then `git fetch origin main` and `git switch -c feat/<slug> origin/main --no-track`. Preserve existing work; never discard changes to switch branches. Continue an existing task on its current feature branch. Setup: `implementation` skill step 2 and `managing-git.md`. *Gate for a new branch: `git branch --show-current` prints `feat/<slug>` and `git merge-base HEAD origin/main` equals `git rev-parse origin/main`. Keep edits and verification in the user's current checkout. Use a worktree only when the user explicitly requests one.*
3. **Explore before designing.** Read the nearest in-repo analogue — new persistence layer → the existing store module; new tool → an existing tool module; new agent step → the graph/pipeline definition; new infra resource → the matching infrastructure file. Load `backend.md` or `frontend.md`, and `implementation.md`. *Gate: name the analogue you are copying.*
4. **Spec** — `implementation` skill. Required when the agent graph, the API contract, storage, or infra changes; otherwise state that you skipped it and why. *No approval gate: write the spec and continue; it is reviewed at PR time.*
5. **Grill the plan** — `grilling` skill, plan mode. Always. Assumptions, failure modes (the hot store is down, the durable store is throttled, the model provider is throttled or timing out), cost per turn, security surface, migration of existing data, and behaviour with the new env var unset. *Gate: amend the spec.*
6. **Diagram if structural** — `drawio-diagram` or `miro-diagram`. A new agent step, a new infrastructure resource, or a new cross-service flow earns one.
7. **Implement in vertical slices**: settings → store/util → node or route → schema → UI → docs. One slice at a time, each leaving the repo runnable. New behaviour needing infra degrades to a no-op when its env var is empty — find an existing optional integration and copy its pattern. *Gate: no half-wired layers — no setting nobody reads, no node nobody routes to.*
8. **Verify, and update the docs rows the change affects** (`implementation.md` touch list), without asking for confirmation.
9. **Hand off and suggest a review.** Once the implementation is entirely finished and verified, report what was done and *suggest* `/code-review` on the diff, then `pr-review`, then `managing-git` + `github-cli` — as a suggestion only. **Do not run `/code-review` or `pr-review` yourself**; the user decides whether and when. Commit, push and PR remain on request.

## Track C — solve an open-ended problem

For "make this faster / cheaper", "why is memory weird", "should we use queues". No predetermined change.

1. **Frame.** Turn the vague ask into a measurable question and a success criterion — p95 turn latency, model spend per turn, duplicate-memory rate. *Gate: no measurable criterion ⇒ propose 2–3 and ask which.*
2. **Gather evidence from the code.** Read the actual path and cite `file:line`. Where the evidence needs runtime data (the metrics backend, the tracing backend, the cache keyspace), say what you would measure and how. **Never invent numbers.** *Gate: every claim cited or labelled "unverified assumption".*
3. **Enumerate 2–4 options**, each with mechanism, code touched, cost (inference and infrastructure), risk, reversibility, and the cheapest experiment that would falsify it. Include "do nothing" when it is genuinely viable.
4. **Grill every option** — especially your favourite. Attack them symmetrically.
5. **Recommend one**, with explicit trade-offs and explicit uncertainties, **then stop.** Track C ends in a decision, never in a merged implementation. Once the user picks, re-enter Track A or B.

## Cross-track invariants

- Announce your track and stage. If you skip a stage, name it and say why.
- **Read before write.** Never propose an edit to a file you have not read in this session.
- Grill when the change touches auth, guardrails, persistence, or money; when the diff exceeds ~150 lines; or **when you feel confident and fast — that is the tell.**
- Write a spec when the graph, API contract, storage layout, or infra changes. Otherwise skip it explicitly.
- **Work in the current checkout on a feature branch.** Every change — feature, bug fix, doc or rule edit, dependency bump, trivial or not — stays visible in the user's working directory. Create a `feat/` branch from `origin/main` before the first edit (Track B, stage 2), or continue the branch for the same task. Create a worktree only when the user explicitly requests one.
- **Never run `/code-review` (or the `pr-review` skill, which calls it) on your own initiative** — not mid-implementation, not before handing off. Offer it as a suggestion after the whole implementation is finished; run it only when the user asks.
- **Stop and ask** when: a new cloud resource or permission is needed; the API or streaming-event contract changes; a linter, formatter, or test framework would be added; an infrastructure change forces resource replacement; a destructive git or cloud operation is implied; two docs contradict each other; or the request is ambiguous about the contract (not merely about style).
- **Never claim verification you did not perform.** Before invoking CI as a safety net, check which workflows actually trigger on `pull_request` and whether a real test suite exists. If neither does, **you are the only gate — say so**, and never write "CI will catch it".
