# Cognito browser authentication (#71)

## Overview
Complete the shared frontend token provider and login UI against the existing Cognito pool.
Continue the integration feature branch so prepared gateway/service work stays visible. The analogues
are frontend src/lib/auth/sessao.ts, /api/config, AppHeader and infra/cognito/template.json.

## Requirements
- REQ-1: Authorization code with PKCE S256, unpredictable single-use state and nonce; a maintained
  OIDC client performs the protocol. Matheus approved oidc-client-ts and Docker-only browser installation.
- REQ-2: A single session supplies access tokens to existing Cadastro, PDM and Saneamento adapters.
  Use per-tab sessionStorage, not localStorage; catch corrupt/expired sessions, serialize refreshes,
  and fail closed. Keep tokens out of URLs, logs, React-rendered markup and configuration responses.
- REQ-3: Login, callback, expiry and logout have accessible Portuguese states. Callback query values
  are cleared before asynchronous exchange. Sign-out revokes refresh tokens when possible, clears
  local tokens even on failure, and uses Cognito's logout endpoint to clear its browser session.
- REQ-4: Runtime-only public configuration contains issuer, secretless client ID, login domain and
  exact application origin. Missing configuration disables login without breaking mock development;
  partial/invalid configuration fails closed. No forwarded Host-derived redirect destinations.
- REQ-5: CloudFormation updates preserve the existing pool/users and only add intended resources.
  Deploy callbacks only after implemented routes are available. Preserve main-only CI permissions.
- REQ-6: Gateway remains the authority for signature, issuer, audience/client, token_use, expiry and
  User-group authorization. Browser profile data only controls presentation. Both same-origin API
  proxies keep internal credentials server-side and do not enable permissive CORS.
- REQ-7: Real browser login and an authenticated gateway request are required for completion.
  Domain end-to-end success depends on #78; do not claim it from an auth-only or simulated test.
- REQ-8: Admin invitations, verified email and existing optional MFA policy remain. No public signup,
  role editing, user database or additional identity provider is introduced.

## Interface
Frontend: GET /api/auth/config (non-secret, no-store), /auth/callback, /auth/logout;
existing obterToken(): Promise<string | null> stays compatible. Login controls in AppHeader reuse
Button and established tokens. Configure COGNITO_ISSUER, COGNITO_CLIENT_ID, COGNITO_LOGIN_URL,
FRONTEND_PUBLIC_URL at runtime through Compose/ECS. Exact callback is application origin plus
/auth/callback; sign-out is application origin plus /auth/logout. Deployed origin is discovered from
the existing frontend stack, not committed as an environment-specific value.

## Behaviour
Only a trusted configured origin can start/finish login. Requests without a usable session keep
failing closed at the gateway. A refresh near access-token expiry is shared between concurrent
callers; refresh failure clears session and requests login, never a mock fallback. A callback with
missing/invalid/reused state or nonce leaves no session. The UI does not retry a failed mutation.
Logout does not immediately invalidate issued JWTs at the offline-validating gateway (15-minute
access-token lifetime plus configured tolerance). Session storage is readable by same-origin JS;
preventing XSS remains essential. No passwords are handled by the frontend.

## Plan checks (grilling)
| Severity | Evidence / concrete failure | Resolution |
|---|---|---|
| Serious | sessao.ts returns null; every existing real API call is anonymous. | Replace the shared provider once, preserving all adapter callers. |
| Serious | Cognito /logout requires client_id and logout_uri, unlike generic OIDC logout. | Use the Cognito endpoint with configured exact sign-out URL; test its parameters. |
| Serious | oidc-client-ts SigninRequest only includes nonce if supplied. | Generate crypto-random nonce explicitly; test tampered nonce with the real library. |
| Serious | A callback refresh/replay can exchange the same code twice. | Consume state once and share callback execution across React effect remounts. |
| Serious | Concurrent API calls can race refresh, or an in-flight refresh can restore logout. | Serialize refresh; await/cancel its effect before clearing session and navigating away. |
| Serious | Runtime ECS configuration currently contains mock mode only. | Wire public auth parameters independently of data mode; do not silently enable unfinished domain services. |
| Blocker for completion | Real invited-user login requires an actual account and browser interaction. | Inspect readiness without outputting user data; request the necessary user interaction when routes are ready. |
| Accepted limit | Browser sessionStorage exposes tokens to same-origin scripts. | Per-tab bounded storage, no persistent localStorage, no token rendering/logging; gateway verifies every call. |

The likeliest failure is a successful hosted login followed by a rejected callback or inaccessible
gateway. A real browser round trip plus a protected gateway response is the cheapest decisive proof.
Reuse the token provider and same-origin proxy: no new auth service, user store or CORS surface.

## Test cases
- TC-1 (REQ-1): PKCE S256 and nonce present; bad/missing/replayed state and wrong nonce rejected.
- TC-2 (REQ-2): concurrent near-expiry requests share refresh; expired/corrupt/failed sessions clear.
- TC-3 (REQ-3): callback query removed, UI error visible, logout clears tokens even if revocation fails.
- TC-4 (REQ-4): absent configuration stays runnable; malformed/partial config fails; no secret fields.
- TC-5 (REQ-5): reviewed change set has no pool replacement; runtime config survives image-only deploy.
- TC-6 (REQ-6/7): real login with User gets protected gateway success; missing group gets 403;
  anonymous/expired access fails, cross-origin browser access is not enabled.
- TC-7 (REQ-8): hosted invitation/password/email/MFA flow verified with an authorized real user.

## Current status
Shared session, callback/logout UI and public configuration implemented in the frontend. 143 unit
tests, typecheck, lint, production build and three Chromium protocol tests pass. Real Cognito tests
passed required password change, callback, refresh, authenticated frontend/gateway/Saneamento 200,
missing-group 403, anonymous 401, hosted logout and refresh revocation. Disposable user removed.
A real invitation was sent to the user-authorized email and User assigned; personal login feedback
is pending. Optional TOTP enrollment/challenge has not been tested.

The reviewed Cognito UPDATE added only BrowserClient/LoginDomain, preserving pool/users. Current
callbacks use the implemented localhost:3000 routes. Frontend/gateway public runtime parameter
changes are prepared and AWS-validated, but the public app still runs its previous image. Publishing
source and the public rollout need the user's push/deployment instruction; no partial PR. #78
persistence remains independent. Parent Compose/env edits remain visible pending service delivery.
