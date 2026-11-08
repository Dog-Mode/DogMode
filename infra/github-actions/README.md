# Gateway deployment identity

This stack grants GitHub Actions short-lived access to deploy the existing gateway in `us-east-1`.
The pipeline lives entirely in gateway-service's `.github/workflows/ci-cd.yaml`; this directory only
defines its AWS identity. Tasks: [parent #83](https://github.com/Dog-Mode/DogMode/issues/83) and
[gateway #6](https://github.com/Dog-Mode/gateway-service/issues/6).

Flow: tested image → scoped GitHub OIDC credentials → ECR → guarded CloudFormation update → Fargate.
PR checks have no AWS access. See the [editable diagram](../../docs/diagramas/gateway-ci-cd.drawio).

## Identity and permissions

`template.json` creates a GitHub OIDC provider and a deployment role. Trust requires the exact
`sts.amazonaws.com` audience and immutable repository subject plus `refs/heads/main`. Obtain the
actual prefix from `gh api repos/Dog-Mode/gateway-service/actions/oidc/customization/sub`; legacy
name-only subject examples do not match this repository. Never retrieve or print an OIDC token.

The role can push only to the existing gateway ECR repository and operate only the existing gateway
stack, its `gateway-ci-*` change sets, task-definition family and ECS service. PassRole is limited to
the existing ECS execution role and `ecs-tasks.amazonaws.com`. Task-definition registration is limited
to the gateway family. ECR authorization and task-definition describe/deregister require resource
wildcards. Describe/deregister are region-restricted; deregister additionally requires a forwarded
CloudFormation request (`aws:CalledVia`), so the runner cannot call it directly. Read-only
`DescribeVpcs`/`DescribeSubnets` also require
wildcards and are restricted to the stack region; CloudFormation needs them to validate existing
AWS-specific parameters. Registration does not grant permission to run other services. There is no
data, Secrets Manager, Cognito, networking mutation or frontend access.

These constraints follow the [ECS authorization reference](https://docs.aws.amazon.com/service-authorization/latest/reference/list_ecs.html)
and [IAM forwarded-request conditions](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-keys.html#condition-keys-calledvia).

The OIDC provider is retained on deletion/replacement because other repositories may later share it.
The role is managed by this stack. It does not create an ECS CloudFormation service role or AWS keys.

## Setup and updates

1. Verify the AWS profile/account and region against the team's corrected account before any mutation.
   Describe the existing gateway stack and its current task definition to obtain the execution-role
   ARN. Check for an existing GitHub provider; import/reuse it rather than creating a duplicate.
2. Validate `template.json` with CloudFormation. Supply `GitHubSubjectPrefix` and
   `GatewayExecutionRoleArn` as verified metadata, retaining the existing gateway stack name.
   Review a `CAPABILITY_IAM` change set before execution. Initial CREATE must contain only
   `GitHubProvider` and `GatewayDeployRole`; an ordinary trust update must only modify the role.
3. Read outputs `GitHubProviderArn` and `GatewayDeployRoleArn`. Configure public gateway repository
   variables `AWS_REGION`, `AWS_ACCOUNT_ID`, `AWS_ROLE_ARN` and `GATEWAY_STACK_NAME` using the verified
   account, region, role output and existing stack. These are identifiers, not credentials.
4. The first workflow must execute remotely before its delivery PR. After authorization for the
   test-branch push, temporarily set stack parameter `BootstrapRef` and repository variable
   `GATEWAY_BOOTSTRAP_REF` to exactly `refs/heads/feat/gateway_ci_cd`. Review/execute the role-only
   change set, then run the workflow on that branch. No other setup ref is permitted.
5. Verify the actual OIDC/ECR/CloudFormation/Fargate run, including expected digest and ECS health.
   Restore `BootstrapRef` to empty and delete `GATEWAY_BOOTSTRAP_REF`. Re-read live trust to confirm
   only main remains. A setup allowance must not remain enabled when either task is completed.

Never put account variable files, credentials or live token values in the repository. No new CLI,
formatter or helper script is required. The service README documents workflow behavior and variables.

## Deployment and rollback boundaries

The workflow uses the current gateway template and preserves every parameter except
`GatewayImageDigest`. It refuses a change set unless it modifies exactly `TaskDefinition`
(replacement) and `Service` (no replacement). The existing ECS circuit breaker remains enabled.
Failed updates/rollback fail the job; stable service status and the expected task/image are required.
It does not open the operator-/32 ingress to GitHub runner addresses.

For manual rollback, use the [gateway change-set procedure](../fargate/README.md) with a previously
verified image digest, preserving all other template/parameter values. Do not update ECS directly.
Removing the GitHub role prevents future deployments and does not stop the running gateway.

## Verification status

The identity and gateway stacks are UPDATE_COMPLETE. The real
[GitHub workflow run](https://github.com/Dog-Mode/gateway-service/actions/runs/42434417423) passed:
16 Cargo tests, production-image smoke, OIDC authentication, immutable ECR publication, image-only
CloudFormation update and stable ECS/digest verification. One task is HEALTHY, and the old revision
is INACTIVE after successful cleanup. The initial missing-parameter-read permission caused a
verified rollback; the failed deployment job was retried after correcting IAM permissions.

Live trust is main-only again, BootstrapRef is empty and GATEWAY_BOOTSTRAP_REF is absent. IAM checks
allowed gateway registration/updates and forwarded cleanup, while denying unrelated resources,
direct deregistration, other-region access and data/secrets access. Other gateway parameters/outputs
and all unrelated stack configuration matched the preflight snapshot.

CloudFormation validation, YAML/inline syntax, unsafe-change-set fixtures, parameter preservation,
image guards, mirrored specs and whitespace checks passed. The diagram is XML/reference validated,
without a rendered preview. The gateway workflow was delivered through
[gateway-service PR #7](https://github.com/Dog-Mode/gateway-service/pull/7); the parent gitlink adopts
that merged main revision. Delivery PRs are linked natively under their issues' Development sections.
Running Fargate and retained ECR/artifact storage continue consuming compute/storage; this pipeline
does not add application monitoring, stable HTTPS ingress or production availability guarantees.

The integrated task also requires `GatewayTaskRoleArn`, read from the existing application task. Both `iam:GetRole` and `iam:PassRole` are limited to the exact execution/task roles; PassRole is restricted to ECS tasks. Empty task-role configuration preserves the gateway-only bootstrap. This grants no Secrets Manager access to GitHub.

CloudFormation resolves all three backend repository URIs when registering the shared task. The deploy role therefore gets read-only `ecr:DescribeRepositories` on those three exact repositories. Image pushes remain restricted to the gateway repository.
