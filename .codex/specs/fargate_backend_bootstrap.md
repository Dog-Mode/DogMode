# ECS Fargate backend bootstrap

## Overview
Deploy the gateway entry point as one small Fargate service in the existing default VPC. Reuse
`infra/cognito/template.json` and its reviewed CloudFormation change-set workflow. Cadastro requires
RDS and secrets that do not exist yet; this bootstrap leaves application routes closed and preserves
the confirmed plan of one RDS instance with separate PDM and registration databases.

## Requirements
- REQ-1: Verify the corrected team account and us-east-1 before mutation. Reuse existing default-VPC
  public subnets; leave existing routes, subnets, default groups and workshop instances unchanged.
- REQ-2: Define the private ECR repository, ECS cluster, scoped execution role, task security group,
  seven-day CloudWatch logs and digest-pinned gateway task/service in CloudFormation.
- REQ-3: Run one Linux x86_64 task with 0.25 vCPU/512 MiB and non-root/read-only container filesystem.
  Verify HTTP health inside the container and use deployment circuit-breaker rollback.
- REQ-4: Allow TCP 8080 ingress only from a required operator IPv4 /32 and outbound HTTPS for ECR,
  AWS APIs and logs. No public application credentials or secret environment values are configured.
- REQ-5: Public health returns 200; every non-health request fails closed with 503 while Cognito client
  and Cadastro settings are absent. Do not claim complete application/browser authentication deployed.
- REQ-6: Bootstrap repository/cluster/logs/IAM/group first, then publish the merged gateway image and
  add task/service using its digest. Review both change sets and stop on unexpected replacements.
- REQ-7: No new VPC, NAT gateway, load balancer, RDS instance, frontend, new local tools or service-code
  changes. No automatic source push/PR/merge beyond the user's publishing authorization.
- REQ-8: Verify live ECS running/healthy state, endpoint behavior, logs, image/runtime configuration,
  scoped permissions and unchanged existing network resources; document costs and missing capabilities.

## Interface
`infra/fargate/template.json`: Name, VpcId, SubnetIds, HealthAccessCidr (IPv4 /32), and optional
GatewayImageDigest. Empty digest creates only the prerequisite resources; a sha256 digest enables
TaskDefinition and Service. Outputs identify the repository, cluster, task group and conditional service.
No real account IDs, IPs, credentials or deployment outputs are committed.

## Behaviour
- The operator connection's public IPv4 is verified before choosing the temporary health /32.
- The task receives a public IP for outbound access in the existing public subnet. Its health-test
  address can change on replacement; a stable HTTPS entry point is outside this bootstrap.
- Health uses the existing image's bash TCP support; no curl package or app code is added.
- ECR pull permissions target this repository; log permissions target this log group. ECR auth needs
  Resource *; no application task IAM role or broad managed policy is added.
- Missing RDS/auth configuration leaves routes closed; no fake DB, user, secret or URL is deployed.
- One task has no high availability. Rolling updates may temporarily run two tasks. ECR images and
  logs are retained on stack deletion; logs expire after seven days. Running tasks, public IPv4,
  image storage, logs and transfer incur AWS charges; no ALB/NAT cost is introduced.
- Permission/quota/image failure stops rollout and is recorded with the actual CloudFormation/ECS
  events. No permissions are broadened to work around workshop restrictions.

## Plan review
| Finding | Evidence | Resolution |
| --- | --- | --- |
| Cadastro startup requires a DB and real configuration. | services/cadastro-service/src/cadastro/app.py:47 and settings.py:28 | Deploy gateway first; RDS/domain activation is explicitly pending. |
| Co-locating current domain images would bind port 8000 twice. | compose.yaml:48 and compose.yaml:61 | Do not guess task grouping or change service code in this bootstrap. |
| A task public IP is unstable and HTTP is unsuitable for application tokens. | AWS Fargate task networking; gateway config defaults | Restrict /32 ingress, configure no auth/upstream secrets, and leave non-health routes closed. |
| Unknown IAM limits can prevent execution-role creation. | ASSUMPTION: IAM simulation/reviewed actual CloudFormation events | Use scoped role and stop on denials instead of broadening permissions. |
| A private subnet without NAT/endpoints cannot pull ECR images. | AWS Fargate networking; observed default route to IGW | Reuse public subnets/public IP and an HTTPS-only egress rule. |
| A fresh deployment has no previous stable revision to roll back to. | ECS circuit-breaker semantics | Inspect actual events and report failure; never claim health from stack planning alone. |

## Test Cases
- TC-1 (REQ-1/2): CloudFormation validates; bootstrap change set adds only the expected five resources.
- TC-2 (REQ-3/5): Local image runs as UID 10001 with read-only root; exact ECS health command succeeds;
  health is 200 and a non-health request is 503 without authentication/upstream configuration.
- TC-3 (REQ-4): Template rejects non-/32 or invalid IPv4 input; live group has only the required ingress
  and HTTPS egress. Selected subnets belong to the same default VPC and have IGW routes.
- TC-4 (REQ-6): Published ECR digest matches the pinned image; second change set adds only task/service.
- TC-5 (REQ-8): ECS reports one running/healthy task, the real health smoke passes, logs exist and
  no tokens/query sentinel appear. Existing workshop network/instance configurations remain unchanged.

## Verification recorded
CloudFormation validation passed. Both change sets matched the expected additions and completed.
The Linux x86_64 image passed the local read-only/non-root/health/fail-closed smoke, was pushed with
temporary credentials, and its digest matched the healthy running ECS task. Actual HTTP returned
health 200 and non-health 503. Live IAM, security-group rules, seven-day logs and absence of secret
sentinels passed checks. Existing routes, subnets, groups and workshop instances were unchanged.
Diagram XML, unique IDs/references, documentation links, mirrored specs and whitespace were checked.
No application source changed; no application test suite was repeated. The diagram was not rendered.
