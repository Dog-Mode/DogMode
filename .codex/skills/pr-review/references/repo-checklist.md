# Review checklist

Run these against the diff. A hit is a finding only after you read it in context. Where a row names a concept the repo implements under a different name, find the local equivalent — the check still applies.

## Hard-fail greps

The `logger` f-string, `print(`, legacy typing and frontend-style rows are the harness defaults. For a diff under `services/<service>/`, drop any row that service's `AGENTS.md` "Conventions" allows, and report what remains at the severity `rules/pr-review.md` gives it.

```bash
grep -n 'logger\.\w*(f"'                 # f-string in a logging call (default convention)
grep -n 'detail=str(e)\|detail=f"'       # exception text leaked to the client
grep -n -A1 'except' | grep 'pass'       # silent swallow
grep -n '\.client(\|\.resource(\|requests\.\|time\.sleep'   # sync/blocking call — must be offloaded
grep -n 'print('                          # never in application source
grep -n 'Dict\[\|List\[\|Optional\['      # legacy typing in new code
grep -n 'claude-\|gpt-\|http://\|https://\|arn:\|-east-1\|-west-2'  # hardcoded model id / URL / region / resource id
grep -n 'AKIA\|SECRET\|PRIVATE KEY\|BEGIN RSA'   # credential material
grep -n 'console\.\(log\|debug\)\|: any\|as any' # frontend debug + widened types
```

Plus, by reading:

- A new route with no auth dependency.
- A resource-scoped route whose ownership/tenancy check happens **after** a store read or write.
- The health endpoint gaining a dependency on a cache, a database, or the model provider.
- A real account id, subnet id, or hostname in an infrastructure file or a doc.
- Blocking I/O inside a coroutine.

## Contract sync table

Each row: if the left column changed, **every** artifact on the right must change in the same PR.

| Changed | Must also change |
|---|---|
| a streaming event type | the API contract doc **and** every client parser in the repo, including any fallback/reference UI |
| an agent state field | the step that writes it **and** the routing that reads it |
| an agent step | the node + edge wiring, the architecture doc, the agent-instructions file |
| an env var | the settings module, the example env file, the settings table in the docs, the deploy workflow's env injection |
| a stored item shape | every reader of that store **and** a stated story for records already written in the old shape |
| a new cloud resource | the permissions file, the env injection into the running service, the architecture doc |
| a response shape | the validated model in the schema module + the route's response-model wiring |
| an endpoint | the API contract doc |

## Persistence questions

- Is this written to the **expiring store only**? Then it disappears when the TTL lapses — intended, or should it be durable?
- Does a write go through the path that **reserves the sequence/id atomically**? A raw write breaks the reservation and can overwrite a record under concurrency.
- Does the change still work with the integration's env var unset (the local-dev no-op path)?
- Does rehydrate-on-miss still reconstruct an expired conversation correctly?

## Cost and latency

- Does this add a model call per turn? **Which tier, and is it cached?** What does it cost at volume?
- Does it defeat the semantic/prompt cache, the tool-response cache, or the embedding cache?
- Does a retry path storm when the model provider throttles? Is it bounded and backed off?
- Does it add a synchronous network call to the request path?

## Infrastructure

- New resources following the repo's naming/prefix convention?
- New variables have `description` **and** `type`?
- Would a plan **force replacement** — especially of a stateful resource (a volume, a table, a database)? That is data loss.
- Is anyone proposing an infrastructure `apply`/`destroy` locally instead of through the workflow?
- Does the deploy workflow's task/container definition assembly still produce a valid definition after the change, and does the container actually receive any new env var?

## Verification

- Which command did the author run? Quote it.
- **If no workflow triggers on `pull_request`, empty PR checks are expected — not a pass.**
- Does the PR body say what was **not** verified?
