# Cognito gateway authentication (F5)

## Scope
Finish backend authentication without frontend callback/logout URLs. The existing health controller
and Cadastro internal-token/identity boundary are the analogues. Reuse the existing Cognito template.
User confirmed a single human role, User (cadastrista); solicitante is no longer an authentication role.
Keep original-request authorship and evidence vocabulary; no data migration is implied.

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
- REQ-8: Add an administrator-managed User group in Cognito without creating users or enabling
  self-signup. Leave the browser client/domain absent until actual frontend URLs exist.
- REQ-9: Record remaining work as debt in F5. Do not claim browser login, Cognito-issued-token
  authentication, role assignment, revocation or frontend integration tested without actual checks.

## Plan checks
- Wrong account: verify STS identity against the corrected account before infrastructure changes.
- Confused deputy: validate client_id and token_use; ignore token-controlled key URLs; strip identity
  headers, require User, and keep machine access separate. Domain services still enforce permissions.
- Key rotation/DoS: shared cache and refresh cooldown bound unknown-key traffic; document up to
  30 seconds of rotation delay. Public health never fetches keys.
- Revocation: offline JWT verification cannot detect immediate logout/revocation; short-lived tokens
  bound the window. Frontend logout/refresh and any immediate-revocation requirement remain debt.
- Deployment: add trusted CA certificates to the runtime image; inject env settings through Compose.
- Compatibility: no service database sharing, no schema migration, no automatic material writes.

## Verification
Use ephemeral RSA keys generated in memory and an isolated HTTP JWKS server for signed positive,
tampered/expired/wrong-issuer/client/token-use/group tests, rotation, cooldown, malformed/outage/oversize
responses, header spoofing, middleware, forwarding and missing-config cases. Run native and Docker
smokes and the affected Cadastro security/API tests against a disposable database. Validate/review
the CloudFormation group-only update and inspect live group configuration. Frontend-dependent
checks remain explicitly pending.
