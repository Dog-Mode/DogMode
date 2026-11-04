# Attack question bank — LLM applications

Pick the sections matching the change. Each question is meant to be answered with a `file:line` or an experiment, **not with reassurance**. Where a question names a concept the repo implements differently, find the local equivalent first — the question still applies.

## Agent graph / orchestration

- Does this step run on **every turn**? What does it add to p95 latency and to inference spend per turn?
- Can a reply reach the user **without passing the output-filter step**? Trace the edges and prove it cannot.
- Does user text reach a **prompt template string** without being sanitized and delimited? Which path is it on — template interpolation, or the structured messages array?
- If the project appends a canary or marker to the system prompt to detect extraction, is it still appended on **every** path, including the fast/cheap one?
- Does this break **model tiering**? Does a tool-call loop still force the capable model? What happens when the cheap tier errors — does the fallback actually fire, or does the turn fail?
- Does the step return a **partial state**, or does it mutate the state object in place?
- Is the new state field **routed on**, or is it dead weight persisted in every checkpoint?
- Do the tuned constants — retrieval threshold, dedupe similarity cut-off, summarization trigger, history window — still hold for the new shape of data? What happens just either side of each threshold?
- Does the **tool-call loop terminate** in every case? What bounds the number of iterations?
- Does context grow **without bound** before summarization fires? What is the worst-case prompt size?
- What happens on the **first turn**, with no summary, no memories, and no retrieved context?

## API and streaming

- Is there any path to this route **without the auth dependency**?
- Does the **ownership/tenancy check run before** the first store read or write, or after?
- If ownership is cached in an expiring store, what happens **after that TTL lapses** — does a durable fallback close the hijack window, or does the next caller win?
- Does the stream still emit the **terminal sentinel on the error path**, or does the client hang forever?
- Does a **cache hit** still produce a well-formed event sequence, even when no tokens were generated?
- If the client disconnects mid-stream, does the turn still get persisted? Should it?
- Does a persistence failure now fail a **delivered reply**? It must not.
- Does an exception message or stack reach the client through the HTTP error body?
- Did the **health endpoint** gain a dependency?

## Persistence

- Is this written to the **expiring store only**? Then it is gone when the TTL lapses. Intended, or silent data loss?
- Does the **atomic id/sequence reservation** still hold under two concurrent turns on the same conversation? What overwrites what?
- What about **records already written in the old shape** — is there a read path for both, or does old history break?
- Does the rehydrate-on-miss path still reconstruct an expired conversation correctly with this change?
- Does the new store method **no-op when its integration env var is unset**? Does local dev with no cloud access still boot?
- Is a **sync SDK call now running inside a coroutine** without a thread offload?
- What does a **throttle from the durable store** do here — retry, fail the reply, or silently drop a message?
- Does a secondary index still exclude what it was designed to exclude? Adding an attribute to the wrong item type can start returning rows the query never expected.

## Model provider and cost

- How many **extra model calls per turn** does this add? At which tier?
- Does it **defeat a cache** — the semantic/prompt cache, the tool-response cache, the embedding cache? Check the similarity threshold and the cache key.
- On a throttling or timeout error, does anything **retry in a loop**? Bounded how? Does it back off?
- What is the **token growth per turn**, and where does it stop growing?
- Is a model id, region, endpoint, or inference profile **hardcoded** instead of read from settings?
- Does the embedding path **re-encode text** an existing cache layer already holds?

## Infrastructure and deploy

- Would a plan **force replacement**? Of what?
- Does every **stateful resource survive** — the volume behind the cache, the durable table, the database? Losing one of those is losing production data.
- Is the resource named with the repo's existing prefix/naming convention? Do new variables have `description` and `type`?
- Is the permission change **scoped to the resource**, or is it a wildcard?
- Does the **container actually receive** the new env var, or does it only exist in the example env file? Trace it through the deploy workflow's env injection.
- Is internal service discovery / networking still resolvable after this change?
- Do the autoscaling alarms and policies still make sense at the new resource profile?

## Frontend and contract

- Does the API contract doc still describe reality?
- Does **every client** — including any fallback or reference UI — still parse every event type the server emits?
- Are CORS origins widened to `*` anywhere outside local dev?
- Is an auth token still **cleared from the URL** immediately after being read?
- Is a persisted session `JSON.parse`d **without a guard**? What happens on a stale or corrupt value at boot?
- Is an API base URL or model id hardcoded in the client instead of read from build-time config?

## Process

- Was this **verified**, and with which command? If nothing runs on `pull_request`, empty PR checks are not a pass.
- Is the claim "tests pass" true? **Which directories actually contain tests**, and which suite ran?
- Which rows of the docs touch list were skipped?
- Is there a **simpler version** with half the surface area?
- What single piece of evidence would show this whole objection list is wrong?
