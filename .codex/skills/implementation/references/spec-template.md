# Spec template

Write to `.claude/specs/<feature>.md`. Keep it short — a spec nobody reads is worse than no spec. Requirements are numbered `REQ-N` so the implementation can cite them.

```markdown
# <Feature>

## Overview
Two or three sentences: the problem, and what will exist when this is done.

## Requirements
- REQ-1: …
- REQ-2: …
- REQ-3: (non-goal) …

## Interface
Endpoints, function signatures, event types, env vars, storage key shapes.

## Behaviour
Happy path, then each failure path. What happens when the dependency is
unavailable, throttled, or the feature's env var is unset.

## Test Cases
- TC-1 (REQ-1): given … when … then …
```

---

## Worked example

```markdown
# Conversation export

## Overview
Users cannot get their history out of the app. Add a read-only endpoint that
returns one conversation's full durable history as JSON, sourced from the durable
store rather than the expiring checkpoint.

## Requirements
- REQ-1: `GET /conversations/{id}/export` returns the full message list, oldest first.
- REQ-2: Only the owner may export; anyone else gets 403 via the existing ownership check.
- REQ-3: Reads the durable store only — never the hot checkpoint, so a conversation
  whose checkpoint has expired still exports completely.
- REQ-4: Returns 404 when no conversation metadata record exists for the id.
- REQ-5: (non-goal) No CSV, no PDF, no pagination. JSON only.
- REQ-6: (non-goal) No new cloud resource and no new permission — the read
  operation the query needs is already granted.

## Interface
`GET /conversations/{conversation_id}/export` — auth: the standard auth dependency.
Response model (validated, in the schema module):
`{conversation_id: str, title: str, created_at: str,
  messages: [{role: "human" | "ai", content: str, created_at: str}]}`
New store method: `async def export_conversation(conversation_id: str) -> dict | None`
in the store module, following the file's existing sync-helper + async-wrapper pair.

## Behaviour
- Happy path: ownership check → query the conversation's message records → sort by
  the stored sequence number → serialise.
- Not owner → 403 **before** any store read.
- No metadata record → 404.
- Durable-store env var unset → 503 with detail `"Durable history is disabled"`. The
  store no-ops, so there is nothing to export; local dev must not crash.
- Store throttled → log the specifics, then raise a 500 with a generic detail.
  No exception text reaches the client.

## Test Cases
- TC-1 (REQ-1): 12-message conversation → 12 items, sequence ascending.
- TC-2 (REQ-2): user B requests user A's id → 403, and no store query is issued.
- TC-3 (REQ-3): hot store flushed, durable metadata present → export still returns all messages.
- TC-4 (REQ-4): unknown id → 404.
- TC-5 (REQ-6): integration env var empty → 503, app still boots and the chat route still works.
```

Note what the example does well: the non-goals are numbered requirements too, the
behaviour section names the **env-var-unset path** and the **throttled path**, and
every test case cites the `REQ-N` it proves.
