# Gateway CI/CD

## Overview
Start CI/CD with the deployed gateway, as selected by the user. PRs/pushes test the declared Rust
service and production image; only passing trusted main deployments publish the tested immutable
image and update the existing Fargate stack. Other services and frontend deployment remain deferred.

## Requirements
- REQ-1: Credential-free PR checks use Rust 1.97.0, Cargo.lock and the existing Dockerfile. Verify
  read-only/non-root health 200 and fail-closed application 503, then retain only the tested image.
- REQ-2: Deployment receives that image artifact, validates source revision and publishes an immutable
  ECR tag/digest. Use short-lived GitHub OIDC, no stored AWS keys, and pinned official action commits.
- REQ-3: AWS trust matches the repository's actual immutable subject prefix, main ref and STS audience.
  PR/tag/other-repository identities cannot assume it. Only an explicit exact setup ref may be
  temporarily enabled for the initial real verification, and both AWS/GitHub allowances are removed.
- REQ-4: Reuse the current CloudFormation template and all existing parameter values except
  GatewayImageDigest. Review/refuse any change outside TaskDefinition replacement/Service update.
  Preserve gateway ingress, Cognito, RDS, S3, workshop resources and domain-service configuration.
- REQ-5: Serialize deployment; require complete successful stack/service rollout and expected image.
  Treat failure/rollback as failure. Do not publish stale queued commits or interrupt an active rollout.
- REQ-6: Add only a GitHub OIDC provider and scoped gateway deployment role. ECR auth and region-limited
  task-definition describe/deregister and VPC/subnet reads require resource wildcards. Deregister
  requires CloudFormation CalledVia; registration and all supported ECR/stack/ECS/PassRole resources
  are scoped. No networking mutations are permitted.
- REQ-7: Test account/plan/image guards offline, existing Cargo tests, the actual production image,
  and a real runner/OIDC/ECR/Fargate rollout before completion. Document rollback, costs and limits.
- REQ-8: Keep the pipeline in one `.github/workflows/ci-cd.yaml` file using maintained actions and
  concise native commands. No separate Python or Bash CI/CD helpers.

## Interface
Parent `infra/github-actions/template.json` owns the provider/role; inputs are the verified immutable
GitHub subject prefix, existing gateway stack/execution-role ARN and an optional exact setup ref.
Gateway workflow reads public repository variables for account, region, role ARN and stack name.
The optional setup ref is absent in normal operation. No application API, env or frontend contract changes.

## Plan checks
| Finding | Evidence | Resolution |
| --- | --- | --- |
| Legacy OIDC examples would reject this repository. | GitHub actions/oidc/customization/sub reports immutable subject enabled | Read actual prefix/IDs; bind exact aud/sub. Never log tokens. |
| Updating ECS directly would drift the existing infrastructure stack. | infra/fargate/template.json manages TaskDefinition/Service | Update only the image parameter through a guarded change set. |
| PR code must not acquire deployment credentials. | GitHub PR subjects differ from branch subjects | Separate jobs; exact AWS trust, no pull_request_target or PR deployment. |
| GitHub runner IP cannot use the operator-/32 health endpoint. | infra/fargate/README.md | Local production-container smoke plus ECS service/container health; preserve ingress. |
| A first workflow needs remote execution before its delivery PR. | Repo has no workflow on main | Prepare locally, then explicitly authorize the test-branch push; use a temporary exact setup allowance, revoke it before completion. |
| CloudFormation validates existing AWS-specific parameters during update. | Initial run rolled back with missing ec2:DescribeSubnets; template also has AWS::EC2::VPC::Id | Permit only DescribeSubnets/DescribeVpcs in the stack region; preserve networking mutation denial. |
| ECS describe/deregister do not support resource ARNs, unlike registration. | Cleanup denied DeregisterTaskDefinition on resource *; current AWS authorization table confirms action support | Scope registration to gateway family; allow regional describe and CloudFormation-only deregister with required wildcards. |

## Test Cases
- TC-1: Reviewed identity stack adds only provider/role; policy resources/actions and actual subject match.
- TC-2: Existing Cargo tests and exact image smoke pass without AWS; no application secrets in artifacts.
- TC-3: Wrong account/image/source/unsafe change set is refused before deployment; rollback fails verification.
- TC-4: Real GitHub run authenticates through OIDC, publishes the tested digest and completes Fargate rollout.
- TC-5: Remove setup allowances; main-only trust and credential-free PR checks remain. Other resources unchanged.
- TC-6: Each repository's complete issue/delivery is tracked separately; no parent pointer to unmerged service code.
