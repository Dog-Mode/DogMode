# Cognito bootstrap

## Overview
Create the DogMode development Cognito pool in the account selected during the corrected CLI login.
Use CloudFormation through the installed AWS CLI; no Terraform installation or existing IaC is present.
The frontend has no callback/logout URLs yet, so initially create only the pool.

## Requirements
- REQ-1: Deploy in the user's selected `us-east-1` region; verify account identity before deployment.
- REQ-2: Email sign-in, case-insensitive usernames, verified-email recovery, invite-only accounts,
  12-character mixed passwords and optional authenticator-app MFA; no SMS or test users.
- REQ-3: Retain and protect the user pool; inspect replacement/deletion risks before future updates.
- REQ-4: Empty frontend URLs omit the browser client and login domain. Reject a single supplied URL.
- REQ-5: With both real URLs, create a secretless OAuth authorization-code client and Lite/classic
  hosted UI. The frontend must implement PKCE, state and nonce; the pool configuration does not enforce
  their correct use by the application. Access/ID tokens last 15 minutes; refresh tokens last one day.
- REQ-6: Output pool ID, issuer and JWKS URL. Do not commit account-specific deployment outputs,
  credentials, users or secrets, or modify the gateway/other services in this bootstrap.

## Interface
`infra/cognito/template.json`: `Name` (default `dogmode-dev`), `CallbackUrl` and `LogoutUrl` (both empty).
The AWS profile/region are CLI inputs, not hardcoded deployment credentials.
No identity-header mapping, group policy or application API contract is established here.

## Behaviour and plan checks
- Wrong account: inspect STS identity and existing pools first. Never adopt another team's resources.
- No frontend URLs: provision only the pool; login is not ready until the real URLs and client exist.
- Privilege escalation: no public sign-up, no user-editable roles, no IAM roles/identity pool.
- Data loss: retain and protect pool; changing immutable sign-in/schema settings can replace it.
- Cost: Lite tier/classic hosted UI; no SMS, advanced threat tier, Lambda trigger or paid add-on.
- Local development: no service code/config changes; existing Compose and `/health` remain independent.

## Test cases
- TC-1: CloudFormation validates the template; initial change set adds only a user pool.
- TC-2: A mismatched URL parameter pair fails CloudFormation rule validation.
- TC-3: A complete URL pair plans a secretless code-flow client and classic login domain.
- TC-4: After deployment, describe the pool and compare security settings with REQ-2/3.
- TC-5: Verify issuer discovery/JWKS availability. Browser sign-in is explicitly untested until a
  frontend, app client and approved test user exist.
