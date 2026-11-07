# Cognito gateway authentication (F5)

## Scope
Finish backend authentication without frontend callback/logout URLs. The existing health controller
and Cadastro internal-token/identity boundary are the analogues. Reuse the existing Cognito template.
User confirmed a single human role, User (cadastrista); solicitante is no longer an authentication role.
Keep original-request authorship and evidence vocabulary; no data migration is implied.
The user explicitly separated frontend integration into F7 (Todo) on 2026-11-07. F5 covers the
verified backend scope; frontend delivery is not an acceptance criterion for F5.

## Requirements
- REQ-1: Configure the issuer and app client ID through environment variables; both empty keeps
  health runnable but all non-health requests fail closed. Partial/malformed configuration fails startup.
- REQ-2: Validate only RS256 access tokens against the configured issuer's HTTPS JWKS, requiring
  issuer, expiry, issued-at, subject, token_use=access and matching client_id. Reject ID tokens,
  future issued-at/not-before, unknown critical headers and unexpected resource-bound audiences.
- REQ-3: Require signed Cognito group User. Map it to the existing internal cadastral role
  `cadastrista`; never derive roles or identity from client-supplied forwarding headers. Technical
  `servico` remains restricted to machine calls and cannot be granted through a human token.
- REQ-4: Cache keys for one hour, refresh unknown kids with a 30-second cooldown, serialize refreshes,
  cap JWKS responses at 64 KiB and HTTP duration at three seconds. Do not use expired cached keys
  during an outage. Return generic 401/403/503 errors without logging tokens or supplied URLs.
- REQ-5: Keep /health public and independent of Cognito. Wire authentication into actual gateway
  requests; preserve 404 for unknown paths after successful authentication.
- REQ-6: Forward /v1 requests to the configured Cadastro URL with bounded request/response sizes,
  timeout, trusted identity and internal token. Forward only explicit safe headers; never forward
  caller Authorization/internal credentials. Human users cannot access the outbox.
- REQ-7: Cadastro accepts only cadastral human users and the existing technical service role.
  User can submit requests and use cadastral capabilities. Original-author checks on clarification
  answers stay intact; actor IDs, approval records, data columns and evidence modes are preserved.
- REQ-8: Add an administrator-managed User group in Cognito without creating permanent users or enabling
  self-signup. Temporary identities with email suppressed may be used and removed for verification.
  Leave the browser client/domain absent until actual frontend URLs exist.
- REQ-9: Track frontend URLs, browser client/domain activation, PKCE/state/nonce, CORS, onboarding,
  refresh/logout and browser end-to-end verification separately in F7 (Todo). Do not claim browser
  login or immediate revocation has been verified by backend tests.

## Plan checks
- Wrong account: verify STS identity against the corrected account before infrastructure changes.
- Confused deputy: validate client_id and token_use; ignore token-controlled key URLs; strip identity
  headers, require User, and keep machine access separate. Domain services still enforce permissions.
- Key rotation/DoS: shared cache and refresh cooldown bound unknown-key traffic; document up to
  30 seconds of rotation delay. Public health never fetches keys.
- Revocation: offline JWT verification cannot detect immediate logout/revocation; short-lived tokens
  bound the window. Frontend logout/refresh belongs to F7; immediate revocation needs a separate
  decision/mechanism if required.
- Deployment: add trusted CA certificates to the runtime image; inject env settings through Compose.
- Compatibility: no service database sharing, no schema migration, no automatic material writes.

## Verification
Use ephemeral RSA keys generated in memory and an isolated HTTP JWKS server for signed positive,
tampered/expired/wrong-issuer/client/token-use/group tests, rotation, cooldown, malformed/outage/oversize
responses, header spoofing, middleware, forwarding and missing-config cases. Run native and Docker
smokes and the affected Cadastro security/API tests against a disposable database. Validate/review
the CloudFormation group-only update and inspect live group configuration. Frontend-dependent
checks belong to F7 and remain explicitly pending.

Completed verification: 16 gateway tests; native/release-container builds and runtime smokes;
45 targeted Cadastro tests passed (one real-LLM test skipped); real Cognito -> gateway -> Cadastro
including role assignment/removal, tampered/ID-token rejection and outbox isolation. Temporary
users/clients and test containers were removed. User-group deployment completed without replacing
the pool. CloudFormation validation and conditional URL-pair change-set planning passed.
The complete four-service Compose build/start passed: gateway, Cadastro and worker health 200,
missing-auth configuration fails closed, and only the gateway publishes a host port. Test containers,
network and database volume were removed.
Automatic traceparent generation is an existing observability limitation outside F5; supplied
traceparent is forwarded.
