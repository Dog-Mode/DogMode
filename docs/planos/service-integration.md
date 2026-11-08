# Local frontend and service integration

Task #78 connects the delivered service APIs; browser Cognito login follows in #71. The current
implementation uses the existing APIs and local stores. It does not decide Cadastro's AWS
PostgreSQL-versus-S3 persistence or claim a deployed backend.

The sibling `../frontend` checkout builds the Next.js service in Compose. Set the required variables
from `.env.example`, including the existing Cognito issuer/client and shared internal token. No real
credentials belong in source. `docker compose up --build` starts frontend, gateway, Cadastro,
Saneamento and PostgreSQL. The frontend is on loopback port 3000, gateway on 8080; domain services
publish no host ports. Existing PostgreSQL data and Saneamento runs use separate named volumes.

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

Verification: gateway authentication suite and routing tests; frontend typecheck/lint and 123 tests;
Saneamento container build plus 11 targeted authentication/API tests and Ruff. Container HTTP checks
exercise public health, rejected unauthenticated calls and trusted internal access. These are local
checks, not a real-browser Cognito login or an AWS/S3 deployment. Real provider/data tests were not run.

Service checkpoint commits must land in their repositories before publishing parent gitlink updates.
The local Compose changes currently depend on those prepared service checkouts. Keep #78 open until
persistence, actual cloud deployment and complete flow verification satisfy its remaining criteria.

[Editable integration diagram](../diagrams/service-integration.drawio) — XML and references checked;
no rendered export. Cognito callback/logout, PKCE/session lifecycle and real browser checks remain #71.
