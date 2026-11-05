---
name: pr-review
description: What a PR review must check, and how to deliver it.
---

# PR review

**First establish what the automation actually covers.** Check which workflows trigger on `pull_request` (`grep -l 'pull_request' .github/workflows/*`) and which test directories contain real tests. If nothing runs on PRs and there is no meaningful suite, **this review is the only gate** — say so explicitly, state what you verified and what you did not, and demand a concrete manual test plan from the author. **Never write "LGTM, CI green"** without having seen a green run for this commit.

Start from the built-in `/code-review` for correctness bugs; this rule adds the project-specific layer on top. Do not re-derive generic bug hunting.

## Order

Correctness → security → cost and latency → persistence and migration → style last.

## Review each service against its own conventions

For a diff under `services/<service>/`, read that service's `AGENTS.md` first. Its "Conventions" section decides style findings, following the precedence in `coding-standards.md`. A hit that the service's conventions allow is not a finding. Report per service.

## Hard-fail findings

Apply in every service, whatever its conventions:

- A caught error with no log (bare `except`, empty `catch`, swallowed rejection).
- Blocking I/O inside an async handler or coroutine without a thread offload or the stack's equivalent.
- An exception message or stack leaked into an HTTP error response body.
- A new route without the auth dependency, or a resource-scoped route without the ownership check **before** the store access.
- The health endpoint gaining a dependency.
- A hardcoded model id, region, endpoint URL, or cloud resource identifier.
- A new env var missing from the settings module or the example env file.
- A secret, account id, or real network/subnet identifier in the diff.

## Architecture findings

From `architecture.md`. While it is a proposal under discussion, report these as **Should fix**; once the team confirms it, they become hard-fail:

- A service reading or writing another service's store, or reading the `etl/` SQLite at runtime.
- A breaking change to a published contract (field removed, renamed or repurposed) without a new version.
- An outbound call to another service without a timeout.

## Default-convention findings

Should fix, and only where the service's conventions do not override them (see `coding-standards.md`):

- An f-string or `.format()` inside a `logger.*` call (Python defaults).
- Legacy `typing` constructs (`Dict`, `List`, `Optional`) in new Python code.

## Contract findings

- A streaming event type added without updating **both** the API contract doc and every client parser in the repo.
- An agent state field added without the corresponding routing.
- A store write that bypasses the atomic counter / sequence reservation.
- A frontend change that diverges from the API contract doc.

## Cost and infra findings

- A new model call per turn — which tier, cached or not, and what it costs at volume.
- A retry path that could storm when the model provider throttles.
- A new infrastructure resource that ignores the repo's naming convention, or a new variable without `description` + `type`.
- Infrastructure `apply`/`destroy` proposed locally instead of through the deploy workflow.
- A change that silently **forces replacement of a stateful resource** — a volume, a table, a database. That is data loss; treat it as a blocker.

## Delivery

- Review the diff, but read enough surrounding code to check the caller.
- Quote `file:line` for every finding, with a concrete failure scenario — not a category name.
- Severity ladder: **Blocker** (correctness, security, data loss) / **Should fix** / **Nit**. Cap nits at five. No style nits unless they violate `coding-standards.md`.
- If there are zero blockers, say so plainly instead of manufacturing concerns.
- Summary under ~200 words, details below. Post via `gh pr review` only after showing the text and getting a go-ahead.
- Do not merge without the author's explicit go-ahead.
