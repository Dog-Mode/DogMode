# Frontend AWS CI/CD

## Overview
Keep the existing Next.js 16/Node 24 standalone application and its CI checks. Host its tested container
through ECS Express Mode in the existing cluster/default VPC, with managed HTTPS and one frontend task.
Frontend #12 owns pipeline delivery; parent #88 owns infrastructure. Miqueias remains application owner.

## Requirements
- REQ-1: Reuse frontend npm scripts, lockfile, Dockerfile and existing unit/browser checks. Do not
  downgrade Next.js, rewrite UI or introduce Python/Bash CI helpers. Keep one YAML workflow.
- REQ-2: Use the existing cluster/default public subnets and a separate Express frontend service.
  Check for existing Express/shared ALB resources before creation. Set min/max tasks to one and
  health path /health; select task CPU/memory after testing the actual container.
- REQ-3: Give the frontend managed public HTTPS without a guessed custom domain. Keep the existing
  existing infrastructure until the real app is verified. Preserve gateway, Cognito, RDS, private files,
  other services and workshop resources. No frontend submodule or API integration is added.
- REQ-4: Use explicit mock mode and no gateway URL for this release. Verify /health, /api/config,
  /cadastro and fail-closed /api/gw behavior. This is a mock application release, not browser auth or
  live service integration. F7 and #78 retain those responsibilities.
- REQ-5: Define CloudFormation for ECR, logs, execution/infrastructure roles, Express service and a
  separate GitHub deployer reusing the existing OIDC provider. Exact immutable frontend/main trust;
  all supported resources are scoped. The app has no AWS task permissions or stored access keys.
- REQ-6: Transfer the exact CI-tested image to deployment, verify revision, publish immutable tag/digest
  and update only the image parameter through the current CloudFormation template. Refuse any plan
  beyond the Express service update; preserve every other parameter. Serialize non-interrupted releases.
- REQ-7: PR jobs have no AWS credentials. Only trusted main deploys normally. A temporary exact
  refs/heads/feat/frontend_ci_cd allowance may verify the first real runner; remove both AWS trust
  and GitHub variable before completion. Push/test publication still needs the user's go-ahead.
- REQ-8: Verify real image/runtime, policy/plan boundaries, actual GitHub/OIDC/deployment and public
  HTTPS. Document rollback, costs and limits; use small checkpoint commits. No partial PRs.
- REQ-9: Remove the obsolete static-hosting template, publisher, setup page, diagram and references.
  Keep ECS Express as the documented frontend runtime. Repository cleanup does not delete AWS resources.

## Interface
Parent infra/frontend-ecs owns AWS resources. Inputs are existing cluster/public subnet IDs, existing
OIDC provider ARN, actual frontend subject prefix and image digest. Outputs expose repository, role,
service ARN and HTTPS endpoint; actual account/resource identifiers remain outside source.
The frontend workflow reads public repository AWS/stack variables, preserving application configuration.

## Plan checks
| Finding | Evidence | Resolution |
| --- | --- | --- |
| Static hosting cannot execute this app's proxy/config routes. | Frontend AGENTS.md, standalone Next config and docs/api.md | User chose to preserve Next.js 16 and adapt hosting; use the existing container on Fargate. |
| The selected framework must retain its server routes and current version. | Frontend AGENTS.md, standalone Dockerfile and user decision | Use the existing container on ECS Express without a framework downgrade or custom SSR adapter. |
| Express Mode can share load balancers. | Official Express resources/defaults documentation | Preflight found one existing gateway service and no load balancers; refuse adoption of unrelated infrastructure. |
| Default Express scaling reaches 20 tasks. | Official Express first-run docs | Explicit min=max=1 and document underlying compute/ALB/log costs. |
| CloudFormation update requires more than Express API permission. | Live public resource schema handlers.update.permissions | Scope required ECS service/revision/deployment, register and PassRole permissions; allow regional task-definition describe where ARN scoping is unsupported. |
| Express prefixes the task family with the cluster name. | Actual first service task-definition ARN | Scope registration/tagging to ClusterName-Name, rather than guessing the service name alone. |
| A fresh local checkout has no dependencies. | Ordinary sibling checkout, Node/npm installed, no frontend Docker image | Respect the global installation permission rule before downloading dependencies; prepare infrastructure/YAML independently. |

## Test cases
- TC-1: CloudFormation adds only declared frontend resources; unrelated stacks/network settings unchanged.
- TC-2: Existing npm/unit/browser checks and production-image health/mock/fail-closed checks pass.
- TC-3: Unsafe plans, wrong account/revision/image and unrelated resource access are rejected.
- TC-4: Actual immutable OIDC runner deploys the tested image; service is stable and HTTPS serves the app.
- TC-5: Remove setup allowance; verify main-only trust and credential-free PR behavior.
- TC-6: Verified source deliveries are natively linked to assigned issues, then closed/Done after merge.
