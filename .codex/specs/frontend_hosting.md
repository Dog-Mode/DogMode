# AWS frontend hosting foundation

## Overview
Prepare AWS hosting before frontend implementation, as selected by the user. Provision an Amplify
WEB app/main development branch and verify its actual HTTPS address with a small static setup page.
Reuse the reviewed CloudFormation pattern in `infra/fargate/template.json`. The existing
Dog-Mode/frontend repository currently contains only a README; no framework is selected here.

## Requirements
- REQ-1: Verify the corrected team account/us-east-1 and existing resources. Add only an Amplify
  app and branch; preserve workshop CloudFront distributions and Cognito/Fargate/RDS/S3 configuration.
- REQ-2: Manual static WEB hosting with no Git repository/token, application IAM role/backend,
  automatic builds, previews or performance mode. Retain both resources on deletion/replacement.
- REQ-3: Deploy only the checked-in static hosting-verification page. Keep signed upload URLs in
  memory; never print/store them or send credentials over HTTP. Reject the wrong account and
  pre-existing branch deployments before publishing to avoid overwriting a real frontend.
- REQ-4: Require actual deployment success and verified HTTPS with exact page content, an HTTP
  redirect to HTTPS, and configured nosniff/referrer response headers. No application/API calls.
- REQ-5: Document artifact publication/rollback, output discovery, access/cost/retention limits and
  an editable diagram. Browser authentication remains F7; service integration remains issue #78.
- REQ-6: No app scaffold/framework, GitHub changes/CI integration, custom domain/DNS, Cognito
  callbacks/client/domain, CORS/API changes, application secrets, SSR compute or dataset access.

## Interface
CloudFormation `Name` identifies the app; branch `main` matches the existing frontend repository.
Outputs expose AppId, BranchName and FrontendUrl, without hardcoded deployment identifiers in source.
The setup publisher takes explicit AWS profile/region/expected account/stack arguments, creates an
in-memory ZIP containing only `hosting-check/index.html`, uploads with the manual deployment API
and verifies the public setup artifact. It installs no tools or dependencies.

## Behaviour and plan checks
| Finding | Evidence | Resolution |
| --- | --- | --- |
| An empty frontend repository cannot produce an application build yet. | Dog-Mode/frontend main contains only README.md | Verify hosting independently with an explicit static setup page; keep application/CI integration deferred. |
| Manual Amplify deploys do not support SSR. | AWS manual-deploys documentation | Use WEB static hosting; any future SSR platform/build choice needs explicit agreement. |
| Publishing the setup page later could replace a real frontend. | Amplify deployments replace branch content | Refuse when the branch has existing deployment jobs. Use the frontend release flow later. |
| Deployment responses contain temporary signed capability URLs. | Amplify CreateDeployment API | Capture only in memory; suppress URL-bearing upload exceptions and persist only non-secret job metadata. |
| HTTPS frontend cannot call the current restricted HTTP gateway as a browser API. | infra/fargate/README.md, Verification and limits | Setup page makes no API calls; stable API HTTPS and Cognito callbacks remain later integration work. |
| Removing a branch while retaining its app would still break the site URL. | AWS::Amplify::Branch lifecycle | Retain both resources; document retained hosting/storage charges and deliberate cleanup. |

## Test Cases
- TC-1: Template validation/change set contains exactly App and MainBranch additions; no IAM or
  existing-resource change/replacement. Wrong-account publisher guard fails before deployment.
- TC-2: Live app is WEB without repository/credentials/backend roles; branch has auto-build/preview/
  performance disabled. Exact static ZIP is published; no secret/signed URL is logged or saved.
- TC-3: Actual job succeeds; HTTPS serves the exact UTF-8 page with required headers and HTTP
  redirects to the same HTTPS host. A second publisher run refuses to overwrite branch content.
- TC-4: Existing stacks/workshop distributions unchanged; docs links, diagram XML/references,
  mirrored specs and whitespace validated. Source checkpoints remain local until requested delivery.

## Verified result — 2026-11-08 UTC
TC-1 through TC-4 passed: validated template/reviewed two-resource change set, CREATE_COMPLETE, one
successful manual deployment, exact HTTPS page/MIME/security headers and HTTP redirect. Wrong-account
and existing-deployment-history guards rejected before publication; the second run created no job.
Existing stacks and both workshop distributions matched preflight. The single-file in-memory ZIP,
HTML without network calls, Python/JSON syntax, docs links, diagram XML/references, mirrored specs
and whitespace checks passed. This verifies static hosting; app/browser/SSR/CI integration is pending.
