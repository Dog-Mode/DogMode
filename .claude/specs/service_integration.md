# Service integration and subsequent browser authentication

## Overview
Task #78 integrates the delivered services; #71 follows with Cognito browser authentication.
Matheus explicitly requested this sequence after fetching the team's latest work. Continue using
the implementation workflow, with the existing gateway proxy and Cognito template as analogues.
Existing frontend delivery and retired-service cleanup checkpoints remain preserved in Git.

## Requirements
- REQ-1: Fetch every accessible repository and preserve owner-delivered code. Adopt only merged
  service revisions in parent gitlinks. Never discard an inaccessible repository's local history.
- REQ-2: Route both Cadastro and Saneamento through the authenticated gateway. Keep current
  service payloads and same-origin frontend routes; never expose internal service credentials.
- REQ-3: Require internal authentication at Saneamento itself, following the existing identity
  boundary. Keep health independent. Agree the service owner and trusted identity contract.
- REQ-4: Preserve Cadastro's small request limits while supporting bounded 50 MiB spreadsheet
  uploads and bounded result downloads for Saneamento. Test traversal, spoofed headers and limits.
- REQ-5: Resolve the actual PostgreSQL implementation versus the agreed S3 materials persistence
  before selecting runtime storage, migrating data or granting AWS permissions. Preserve originals,
  proposal approval, evidence, idempotency and concurrent-update protection.
- REQ-6: Containerize and verify the ready services locally before cloud rollout. Reuse the existing
  cluster and reviewed CloudFormation procedure. Secrets stay server-side; IAM is service-scoped.
- REQ-7: After integration, #71 implements real callback/logout routes, code+PKCE, state/nonce
  validation, expiry/refresh/logout and administrator-assigned User access. Use the actual deployed
  frontend origin and verify real browser login. Do not configure nonexistent callback routes.
- REQ-8: Keep both tasks open until their full acceptance checks pass. No partial PR or claim of
  complete integration from fetching, adding a submodule or checking health alone.

## Current interface and readiness
- Parent main: d29ae49. Gateway main: 11a1772. Cadastro main: 8d4874b. Rag-Tools: a4238d4.
- Frontend main dd41309 adds the cleansing UI and direct server proxy. Adopted without dropping CI.
- Saneamento main b339418 exposes /api/arquivos, /api/saneamentos and /api/saude; added as submodule.
- ML-service was retired at the user's explicit request in favor of saneamento-service. Its clean
  checkout and registration were removed without force; local Git history remains available.
- Existing gateway forwards /v1/* only; source proxy limits requests to 1 MiB/responses to 2 MiB.
- Existing frontend /api/saneamento/* calls SANEAMENTO_URL directly and omits Authorization.
- Existing Cadastro startup requires CADASTRO_DATABASE_URL and applies PostgreSQL migrations.
- Saneamento has S3 readers/writers but its S3 write uses unconditional PutObject; AWS checks were
  simulated by its owner. Durable job ownership/concurrency and real S3 behavior need verification.

## Plan checks
| Severity | Finding / evidence | Resolution |
|---|---|---|
| Blocker | Cadastro settings/store still require PostgreSQL; #78 requires S3 materials. | User clarification requested before selecting persistence or migrating. |
| Blocker | Saneamento criar_app has no auth; frontend proxy forwards no bearer token. | Add internal checks and gateway routing before enabling any public service URL. |
| Serious | Gateway MAX_REQUEST_BYTES=1 MiB; Saneamento MAX_UPLOAD=50 MiB. | Route-specific bounded uploads/downloads; keep Cadastro's limits. |
| Serious | S3 storage.write calls PutObject without a precondition. | Determine immutable output ownership and conditional publication before concurrent live writes. |
| Serious | No Saneamento Dockerfile or named responsible owner in its instructions. | Confirm ownership and build/test its runtime before deployment. |

## Test cases
- TC-1: Remaining gitlinks match reachable main commits; frontend merge preserves both UI and CI.
- TC-2: Unauthorized requests, forged identity/internal headers and disallowed paths are rejected.
- TC-3: Real multipart upload/status/download works through frontend and gateway; limits hold.
- TC-4: Original data remains unchanged; conflicts/retries do not lose writes or duplicate actions.
- TC-5: Real deployed task health and supported flows pass; no credentials reach browser/logs.
- TC-6: Cognito valid login, invalid state/nonce, expiry/refresh/logout and missing-group cases pass.

## Local implementation checkpoint
Protected gateway Saneamento routes, internal API authentication, bounded uploads/downloads and frontend bearer forwarding are implemented on service feature branches. Compose wiring uses existing local PostgreSQL and a separate Saneamento volume; this does not decide AWS persistence. Gateway/123 frontend/11 Saneamento targeted checks pass. Implementation and remaining cloud/auth boundaries: docs/planos/service-integration.md. Original readiness findings above describe the fetched baseline; storage and cloud verification remain open.


## Prepared single-task domain runtime
REQ-6 uses the existing Fargate template: optional domain-image digests, seed-bucket name and
Secrets Manager ARN enable one 1 vCPU/4 GiB task. Gateway8080 calls loopback Cadastro8001 and
Saneamento8002. Both use Sonnet5.5. Runtime secret injection is in the execution role's inline policy
so policy attachment is ordered before task creation. Shared task IAM permits scoped S3 prefixes,
explicitly denies original mutation, and does not grant application GetSecretValue.

Plan checks: the measured real Saneamento run peaked1.6GiB, so512MiB is rejected. All containers
share IAM (accepted user-requested one-task limitation); per-container isolation is not claimed.
Blank domain digests retain gateway-only bootstrap; partial domain configuration fails the CFN rule.
No new RDS database or public domain port. No frontend security-group widening in this checkpoint.

Verification: real ETL25/25, real S3 Cadastro HTTP/auth/PDM reads, both real Sonnet SDK calls, real
Saneamento S3 run with verified outputs (23554 ->21129 proposed materials,1803 groups). Template
validation and boundary self-check pass. Template not applied: private frontend routing, durable
Saneamento jobs, shared approved publication and cloud flow checks remain rollout gates.


## Durable Saneamento HTTP execution state (REQ-6)
Persist versioned job JSON under the existing audit prefix `_http/<session>.json`, using the current
local/S3 adapter. Keep the public payload and authenticated shared-User workspace unchanged. Persist
initial state before202, periodically renew active leases, persist terminal state before exposing it.
Completed direct/agent jobs remain queryable/listable/downloadable after process restart.
A worker missing for120s is reported interrupted; never replay the pipeline/LLM automatically.
A rolling deployment must not mark another process's fresh lease interrupted. Missing legacy agent
records may fall back to the existing session audit; unreadable durable records return503, not404.
Original workbooks and approval/publication rules do not change. S3/local first-create guards session
collisions. Heartbeats every30s; terminal persistence waits for any heartbeat IO before writing.

Plan checks: API memory atsrc/api.py:150 loses direct jobs onrestart (blocker: persist both modes);
raw exception atapi.py:194 can expose provider details (serious: generic HTTP job error);
rolling tasks overlap (serious:120s lease, no process-start interruption heuristic);
write failure before acceptance (blocker:503/no work started), after work (error/no false success).
No external queue/automatic retry: interrupted jobs require explicit new request, outputs are proposals.
Shared taskIAM cannot isolate containers (accepted existing one-task boundary).

Tests: direct+agent restart/list/download, queued/live/expired leases, authentication before reads,
initial/final persistence failure, collision, malformed records, local/S3 parity and no secret-bearing
exception in the job response. Run existing API/auth/storage tests inside the locked Docker test image.

Durable-job checkpoint verified:210 credential-free service tests passed, including shutdown,
expired leases and no false completion on failed final writes. Real S3 conditional reservation,
recovery and SSE-S3 passed; only synthetic test versions removed. No ECS task-role verification
or integrated cloud rollout is claimed by these checks.

## Active integration goal and RDS application users
Matheus explicitly requested a persistent goal to finish every remaining service/frontend integration
and confirmed RDS is for authenticated application users. Continue #78; existing completed cards stay
Done. Cognito remains the identity authority; S3 remains material/PDM storage.

REQ-9: Gateway owns a minimal application-user registry in a dedicated user database on the retained
RDS instance. Key: (Cognito issuer, verified sub); created_at and last_seen_at are database timestamps.
No password, bearer/refresh token or client-supplied identity is stored. Current User authorization
still comes from signed Cognito groups. Email/name are not required for the initial registry.
REQ-10: Only after full JWT/client/issuer/expiry/group validation, upsert that verified principal before
forwarding a protected request. Concurrent/refresh/repeated calls converge to one row. Database failure
returns an explicit generic503 before domain operations; health remains independent. An empty user-DB
setting preserves current standalone development. Cloud integrated mode must supply it.
REQ-11: PostgreSQL connections require hostname/CA verification and bounded pool/acquisition/query
waits. Use a scoped runtime role; bootstrap credentials never enter the gateway. A separate owner
role applies versioned schema migrations. Do not recreate retired pdm/cadastro databases or run the
old dual-database bootstrap. Runtime role can insert users and update last_seen_at, never delete or
change identities/permissions, create schema, manage roles or read another service store.
REQ-12: Verify real authenticated User -> gateway -> durable RDS row, duplicate requests, bad JWT and
missing User rejected without insertion, unavailable database fail closed, wrong CA/hostname rejected,
least privilege and process restart. Add Compose/runtime/example/docs wiring and verify end-to-end.

Analogue: gateway auth.rs verifies all protected calls; use its optional config/state pattern and
existing scoped private-RDS bootstrap for infrastructure. No new microservice or cross-service
identity-header change is needed. Local optional registry is explicitly disabled until configured.
Plan checks: access tokens lack email -> persist only verified iss/sub instead of trusting browser
profile; role changes remain Cognito-owned; auth rejection occurs before SQL; database unique key
prevents double creation; bounded driver/pool timeouts prevent indefinite request stalls; schema
owner/runtime separation prevents automatic privileged migrations on every application startup.

Completion inventory for #78: ready service revisions/Rag-Tools library wiring; user registry;
shared approved S3 state and registration publication; Saneamento source selection/approval and
consolidation where required by the agreed briefing; private frontend/gateway networking; supported
real frontend Cadastro/Saneamento flows; ECS task-role/image configuration; YAML deployment pipelines;
complete local/cloud browser/error/concurrency/restart checks. Do not claim missing domain features
(material-search/enrichment providers) implemented merely by wiring an unavailable provider.


User-registry preparation verified: gateway checkpoint7afea36 adds SQLx0.9.0 with locked
PostgreSQL/Tokio/Rustls dependencies, owner-applied SQL and optional runtime state.19ordinary
gateway tests plus2opt-in PostgreSQL/TLS tests passed inside Docker. Concurrent upserts, rejected
users without insertion, handler blocking on unavailable registry, independent health, restricted
role privileges and wrongCA/hostname rejection are covered. Production image builds and health
passes without a DB connection. No live RDS schema/role has been created yet. The prepared task
template requires scoped user-secret/client-SG configuration for integrated rollout; it is not applied.


### User-only RDS bootstrap (REQ-11)
The existing infra/rds bootstrap from history is an analogue only. A new infra/users task creates
dogmode_users, a non-login gateway_owner and scoped gateway_app, applying the gateway migration
from a named build context. No retired DB bootstrap runs. A separate users stack manages only
its generated app secret, logs, bootstrap execution role and conditional one-off task definition,
reusing the existing ECR bootstrap repository and private RDS client security group. Master secret
is injected into the bootstrap task only; the application secret's url field is supplied to gateway.
Inspect and execute CloudFormation change sets as in the established authorized CLI workflow.
Check exact additions/replacements before every update; no RDS/SG replacement is permitted.

Risks addressed: existing role/DB ownership or unsafe SQL logging causes failure; schema/grants
are transactional; credentials never enter source/argv/logs, TLS is verify-full; app cannot DELETE,
change identities, create schema or manage roles. Credential rotation must update secret and DB
together via an explicit bootstrap run, not an automatic app startup. Completed user data is retained.
Verify local TLS bootstrap and re-run idempotence, then actual private RDS task exit/logs and scoped
role/TLS checks; finally prove real signed Cognito principal persistence through gateway.


### Private browser gateway route (REQ-2/REQ-6)
Reuse the existing default VPC, verified enabled DNS, backend service and frontend task group.
Private Cloud Map namespace `${Name}.internal` registers gateway A records from ECS awsvpc tasks;
TTL10s and ECS custom health. Private gateway8080 ingress references only the existing frontend
security group. Domain containers remain loopback8001/8002. Existing operator/32 health stays.
Frontend GatewayUrl selects explicit API mode; empty retains explicit mock bootstrap. Require full
Cognito config when enabling API mode. Image workflows preserve runtime parameters.
Plan checks: public ENI addresses must not enter the browser; unhealthy/rolling tasks are discovered
by ECS-managed DNS; no new VPC/ALB or alteration of the managed frontend SG. DNS failover can
briefly fail requests; show retryable errors without substituting mock data. Config lookup failure
is an error with retry, never implicit mock mode. Verify security-group source/ports, actual private
resolution, HTTPS frontend -> gateway -> both services, anonymous/group rejection and RDS user row.
