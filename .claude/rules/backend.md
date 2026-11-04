---
name: backend
description: Backend conventions for an LLM application — agent graph, API routes, hot vs durable stores, evals. Read before editing application source or tests.
paths: ["backend/**", "src/**", "app/**", "api/**", "agent*/**", "tests/**", "services/*/backend/**", "services/*/src/**", "services/*/app/**", "services/*/api/**", "services/*/agent*/**", "services/*/tests/**"]
---

# Backend

Read the graph/pipeline definition, the route module, and the store module before editing any of them. The rules below are the invariants an LLM application breaks most often.

## Agent graph / orchestration

- **Steps return partial state; they never mutate the state object in place.** Match the existing node signature exactly (sync vs async, method vs function, what it returns).
- **Adding a step is a three-part change in one commit**: the state type, the wiring (nodes *and* edges — including the conditional routing), and the architecture description in the docs. A node nobody routes to, or a state field nothing reads, is a half-wired layer.
- **Know which path user text is on.** Text interpolated into a *prompt template string* must be sanitized and delimited before interpolation. Text travelling through the framework's structured messages array is not the same risk. Find which path you are editing before deciding whether a sanitizer applies.
- **Find the output-filter step and never bypass it.** Every final reply routes through it. If the project appends a canary or marker to its system prompt to detect prompt extraction, keep it appended and keep the check that looks for it.
- **Model tiering**: know how many model handles exist, which are cached, and which tier each call site uses. Tool-call loops need the more capable model. **Never hardcode a model id, region, or endpoint** — read it from the settings module. State the fallback when a cheaper tier errors.
- **Retrieval thresholds, dedupe similarity cut-offs, summarization triggers, and history-window sizes are tuned constants.** Changing one is a behaviour change requiring justification and a doc update — not a refactor.
- **The empty state must work**: the first turn of a new conversation has no summary, no memories, and no retrieved context. Every prompt assembly path has to tolerate that.

## API routes

- **Every non-health route carries the auth dependency.** Routes scoped to a resource also verify ownership/tenancy **before** any store read or write — not after, and not inside the handler's happy path only.
- **The health endpoint stays dependency-free.** No cache, no database, no model provider. It exists to answer "is the process up".
- No business logic in handlers. Delegate to the agent or to a module-private helper.
- **The streaming event contract is frozen.** Adding or renaming an event type updates the API contract doc **and every client parser** in the same change — including any reference or fallback UI in this repo.
- **A persistence failure must never fail a delivered reply.** Log it and return the reply.
- New response shapes go in the schema module as validated models, wired to the route via the framework's response-model mechanism.

## Stores

- **Distinguish the hot store from the durable store.** A hot store (checkpoints, caches, session indexes) has a TTL: anything written *only* there silently disappears when the TTL lapses. Before adding a write, decide which store is the system of record — and if a durable record exists, seed the hot store from it on a miss rather than starting fresh.
- **Respect the existing key/item layout** — partition and sort key formats, index names, and zero-padding. A new query pattern that needs a new index is an infrastructure change: stop and ask.
- **Never bypass an atomic counter or sequence reservation with a raw write.** If the store reserves ids by incrementing a counter, every writer goes through that path or the sequence corrupts under concurrency.
- **Sync SDK calls live behind a thread offload.** Keep whatever sync-helper + async-wrapper pairing the file already uses; if the file deliberately avoids an async SDK variant, there is a reason — look for the comment before "modernizing" it.
- **An optional integration no-ops when its env var is empty**, so local development without cloud access keeps working. Every new store method must preserve that path.

## Evals and tests

- **Find which suite actually runs** before claiming anything about tests. Directories often exist empty.
- Table-driven: parametrize over a module-level cases list with explicit ids, so a failure names the case.
- **Mark any test that calls a real model provider** so it can be deselected, and keep a free/fast subset that runs without credentials or spend.
- Respect the configured async mode and any import-order shims the suite already relies on.
- Do not import the settings module at test module scope if that forces env loading — import it inside fixtures.
- If you add the first test of a new kind, also add the runner target for it and say so.
