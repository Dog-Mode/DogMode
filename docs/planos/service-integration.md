# Local frontend and service integration

Task #78 connects the delivered service APIs. Cognito login from #71 is deployed and Matheus verified
it publicly. Matheus confirmed S3 persistence; Cadastro#20 removes its PostgreSQL runtime dependency.
The Saneamento S3 briefing is canonical in `services/saneamento-service/AGENTS.md`; `CLAUDE.md` points there.

The `services/frontend` submodule contains the prepared Next.js app. Compose runs frontend, gateway,
Cadastro and Saneamento, with only loopback frontend/gateway ports. Seed the Cadastro snapshot explicitly
before starting the service, as described in the root AGENTS.md. Named volumes preserve local Cadastro
snapshots and Saneamento runs. Old PostgreSQL volumes are left intact; no database service is started.

Cadastro's private state uses a ZIP of typed CSV tables, committed with S3 ETag conditions (local CAS
for development). SQLite is only an in-memory query projection. This archive is not the shared approved
material CSV: immutable new-registration JSON publication, current-base synchronization, human approval
and consolidation remain pending under the Saneamento briefing. No cloud backend rollout is claimed.

Frontend `GATEWAY_URL` handles both backends. `/api/gw/v1/*` forwards to the gateway's `/v1/*` and
Cadastro. `/api/saneamento/*` forwards to `/saneamento/api/*`, then Saneamento's `/api/*`. The same
access-token provider handles calls and file downloads. Gateway checks Cognito User and replaces
untrusted identity headers; each domain service checks the internal token and role. Saneamento's
only unauthenticated route is `/health`. Without browser login, protected browser calls fail closed.

Saneamento uploads are limited to 50 MiB per file (51 MiB with multipart overhead through proxies),
responses to 64 MiB, and HTTP forwarding to 120 seconds. Jobs run asynchronously; requests poll status
and events. Cadastro retains 1 MiB requests, 2 MiB responses and its 30-second upstream timeout.
Only the documented Saneamento routes and four output filenames pass the gateway and frontend.

The direct cleansing mode needs no LLM credentials. Agent mode uses the configured provider key.
Source files remain intact and outputs are proposals requiring human approval. The analyst workspace
is shared among User accounts; cross-company isolation is not implemented.

Verification: previous gateway/frontend/Saneamento authentication and routing checks remain preserved.
Cadastro's complete suite passed (273 tests / 2 real-provider skips), including cancellation and user-scoped idempotency. The production image builds and is exercised with a synthetic
ETL seed. Real S3 CLI checks passed: SSE-S3, first-create conflict, conditional replacement, stale ETag
rejection and exact VersionId recovery. Only uniquely named synthetic test versions were deleted.
These checks do not prove application-task IAM or the end-to-end cloud integration. The supplied workbooks are gitignored in Saneamento `data/`. All three originals and the private
Cadastro seed snapshot are now uploaded with first-create preconditions, SHA-256 verification and
recorded S3 VersionIds. Runtime credentials are held in Secrets Manager, never in source.

Real-data checks: ETL 25/25 cases; Cadastro authenticated HTTP reads from S3 returned all 44 PDM
classes and rejected anonymous/retired-role access. Both SDKs completed real Sonnet 5.5 calls.
Saneamento read the original workbooks directly from S3 and generated verified review proposals:
23,554 input materials, 21,129 proposed output materials, 1,803 proposed groups. No current master
manifest was created. The run took 109 seconds and peaked at about 1.6 GiB on the development machine.

The Fargate template now prepares an optional integrated 1 vCPU/4 GiB task with loopback domain ports
8001/8002 and gateway8080. Domain images, seed bucket and secret must be supplied together. The
existing gateway-only mode remains the default. This template has not been applied; stable private
frontend networking, durable Saneamento jobs and shared approved publication remain open gates.

Service checkpoint commits must land in their repositories before publishing parent gitlink updates.
The local Compose changes currently depend on those prepared service checkouts. Keep #78 open until
persistence, actual cloud deployment and complete flow verification satisfy its remaining criteria.

[Editable integration diagram](../diagramas/service-integration.drawio) — XML and references checked;
no rendered export. Cognito callback/logout, PKCE/session lifecycle and real browser checks passed under #71; domain integration remains #78.


Saneamento durable HTTP execution state is checkpointed in its service repository. Initial state is
reserved atomically before202, active jobs renew a30s heartbeat, and stale120s leases report
interruption without replay. Completed direct and agent jobs remain in history after restarts.
State corruption/access failure returns503; unavailable terminal writes do not report success.
Credential-free suite210passed; actual S3 reservation conflict/encryption/recovery passed with
synthetic objects removed. No deployment task-role access was inferred from operator checks.


## Authenticated application users
The active integration goal now explicitly includes the retained RDS instance for application
users. Gateway owns only `gateway.application_users`: verified Cognito issuer/subject and
created/last-seen timestamps. Recording occurs after JWT/User-group verification and before
protected forwarding. Cognito remains the identity authority; materials/PDM remain in S3.
Schema migration runs under a separate owner, never runtime. App privileges are SELECT/INSERT
and UPDATE(last_seen_at), with verified TLS and bounded waits. Repeated requests converge to
one row. Unavailable configured storage returns503; health stays independent.

Docker checks passed:19ordinary tests,2real PostgreSQL/TLS tests and production image build/health.
WrongCA/hostname, denied-role/no-insert, concurrent upserts, forbidden SQL and database failure
are covered. Actual RDS bootstrap/credentials/task networking and real Cognito-to-RDS flow remain
open. The goal remains active until every supported frontend/service integration is verified.
