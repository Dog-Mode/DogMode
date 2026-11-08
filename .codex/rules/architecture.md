---
name: architecture
description: Cross-service rules for the microservices — split by business capability, database per service, contracts, communication, Docker Compose. Apply to every service, whatever its stack.
---

# Architecture

These rules apply to every service, whatever its stack, and a service's own `AGENTS.md` cannot override them. The service map (which service owns which capability and which data) lives in the root `AGENTS.md`. The team assigns M1 to gateway-service (Matheus), M2 to Amazon Cognito authentication and CI/CD (Iran), and M3 to materials commands/writes (Miqueias) and retrieval (Yuri). HTTP verbs do not define separate service boundaries.

Yuri owns reviewed-example retrieval, material search, read-only DB query tools, external enrichment
and read-side guardrails. Miqueias owns cadastro-service commands and approved writes. The deleted
worker-service is retired; its historical scope is recorded in docs/planos/worker-service-busca.md.
Rag-Tools supports the implemented PDM reads; the full material-search/enrichment/outbox provider
still requires agreement. Historical plans do not prove active runtime or contract implementation.

## Boundaries

- **Split by business capability (bounded context)**, never by pipeline step or by technology. A service owns one capability end to end: its rules and its data.
- **There is no "AI service".** An LLM call is an implementation detail of the context that needs it.
- Before adding a service, check whether the capability belongs to an existing one. A service that only forwards calls, or that cannot work without another service's internal model, has the wrong boundary.

## Data

- **Database per service.** A service reads and writes only its own store. Data from another context comes through that service's API, or from a local copy fed by its events. Never connect to another service's database, not even read-only.
- The `etl/` SQLite is a **seed**: each service imports only the tables it owns into its own store, and no service reads the SQLite at runtime. The table-to-service map is in `etl/AGENTS.md` and assigns the materials seed to cadastro-service; gateway-service imports none of it.

## Contracts

- **The provider owns its contract:** an OpenAPI file in the service repo, plus the schema of every event it publishes.
- **Changes are backward-compatible by default.** Adding an optional field or endpoint is fine. Removing, renaming or repurposing a field ships as a new version (`/v2`), and the old version stays until every consumer has moved. Consumers ignore fields they do not know.
- Types that cross services (the specification, the attribute state, the evidence record) are defined once, as JSON Schema in the root `contracts/`. Each service maps them to its own internal model.
- Changing a contract or a `contracts/` schema is stop-and-ask: it needs agreement from the owners on both sides.

## Communication

- **REST for queries and commands that need an answer; domain events on the broker to propagate changes** (e.g. `material.criado`). No synchronous chain deeper than two hops.
- Every outbound call has a timeout. When a dependency is down, degrade (mark the gap, return a partial answer) instead of failing the request. Retry only idempotent calls, with backoff.
- Event consumers are idempotent: the same event delivered twice changes nothing the second time.
- Propagate one correlation id (`traceparent`) on every call and in every log line.
- The frontend talks only to the gateway. The gateway authenticates, and each service still checks the forwarded identity on every non-health route.

## Running

- Each service ships its own `Dockerfile`, a dependency-free `GET /health` and an example env file. All configuration comes from env vars, including the URLs of the services it calls.
- **The root `compose.yaml` runs the whole system:** every service (built from `services/<service>/`), the broker and the gateway. `docker compose up --build` at the root is the integration check before a parent pointer bump.
- Each service also starts alone, pointed by env vars at stubs or at the compose stack.
- Each service keeps contract tests against the OpenAPI of every service it consumes.
- **Services release independently.** A parent commit that bumps several pointers records a combination tested together in compose; it never requires a lockstep deploy.
