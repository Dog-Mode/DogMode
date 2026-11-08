# Runtime Cognito e S3

## Overview
User authorized implementing the missing runtime sources after the deploy audit. Existing cloud
resources are preserved; no live deployment/IAM/Cognito mutation. Preserve the fixed PDM and all
existing HTTP/domain contracts. Implement in the current feat/integracao_deploy branches.

## Requirements
- REQ-1 Runtime public Cognito config; authorization code with PKCE S256, single-use expiring state
  and nonce, signed ID/access validation, shared access-token provider, bounded refresh and logout.
- REQ-2 Login works for all existing API ports. Tokens are scoped to the browser tab; no secrets in
  frontend env/source/logs. Gateway remains the authoritative authentication boundary.
- REQ-3 Durable private CSV-table archive on S3 with in-memory SQL projection, no persisted SQLite
  database or material RDS. Preserve approvals, requests, evidence, outbox and leading zeros.
- REQ-4 Atomic conditional snapshot publication; failed/stale publication rolls back and returns
  503/409. Refresh before each transaction, bounded archive decoding and restart recovery.
- REQ-5 Local/credential-free protocol, persistence and full domain/browser tests; production images
  and reproducible seed/runtime docs. Existing PostgreSQL compatibility remains for isolated tests.
- REQ-6 Prepare deployment configuration without changing live resources. Actual account permissions,
  routing, issuer/client, secrets, current state and rollout approval must be verified before apply.

## Plan review
Single-process locks do not protect multiple tasks: S3 ETag CAS is mandatory. Never publish SQLite
files, pickle, partial tables or provider tokens. A snapshot must commit material+evidence+outbox
together. Parse/signature-check tokens instead of trusting decoded claims; refresh failure clears
the session. Browser tokens in sessionStorage are accessible to same-origin script, so no analytics
or third-party script is introduced; no claim of XSS protection. Cloud checks remain unverified
without credentials. Deploy blocked until those checks can run, not local implementation.
