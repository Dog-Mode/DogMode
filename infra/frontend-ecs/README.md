# Next.js frontend runtime

This stack hosts the existing Next.js 16 standalone container on ECS Express Mode in `us-east-1`.
It reuses the current ECS cluster/default public subnets and GitHub OIDC provider. It adds a separate
frontend service, execution/infrastructure roles, immutable ECR repository, seven-day logs and scoped
GitHub deployment role. Express Mode provisions its managed HTTPS ALB, certificate, security groups,
scaling and monitoring resources. The existing gateway service is independent.

Tasks: [parent #88](https://github.com/Dog-Mode/DogMode/issues/88) and
[frontend #12](https://github.com/Dog-Mode/frontend/issues/12). Miqueias owns the application stack;
Matheus owns this DevOps delivery, with Iran coordinating CI/CD. The application is now registered at `services/frontend`; its prepared authentication/CI history
is preserved in the feature checkout.

## Scope and configuration

The initial app runs `FRONTEND_DATA_MODE=mock`, without a gateway URL or application task permissions.
It serves the actual registration UI with its existing simulated-data label. F7 remains responsible
for browser/Cognito login and #78 for ready-service integration. Private datasets/RDS and gateway
network/auth configuration are unchanged.

`template.json` inputs are verified cluster/subnet IDs, existing GitHub provider ARN, actual immutable
frontend subject prefix and image digest. Read outputs for repository URI, role ARNs, service ARN and
HTTPS endpoint; do not commit account variable files. Normal trust permits only the exact frontend
repository/main subject and `sts.amazonaws.com` audience. Never print OIDC or ECR login tokens.

The task uses 0.25 CPU/1 GiB and min/max scaling of one. Local production-container checks used those
limits and measured about 49 MiB idle memory; this is a development sizing check, not a load test.
Express-managed rolling deployment may briefly overlap task revisions. Node's writable cache remains
ephemeral; no database, shared cache or application persistence is introduced.

## Browser authentication runtime parameters

F7 adds `CognitoIssuer`, `CognitoClientId`, `CognitoLoginUrl` and `FrontendPublicUrl` (all empty by
default). Supply all four together, using Cognito stack outputs and this frontend's actual HTTPS
origin, without a trailing slash. The template injects only public identifiers; no password,
refresh token or internal credential is a CloudFormation parameter. Existing image-only CI preserves
all parameters with `UsePreviousValue`; its deployment permissions remain main-only.

Review an UPDATE change set before applying the environment configuration. It must not replace
existing resources or change IAM/network scope. Publish the implemented `/auth/callback` and
`/auth/logout` pages, then update the Cognito callback/logout parameters to that exact public origin.
The Cognito client now uses the public ECS origin for both routes. Authentication runtime
parameters are applied; frontend data mode remains mock and domain-service integration remains #78.
Local auth evidence and invitation procedure: [Cognito](../cognito/README.md).

## Bootstrap and review gates

1. Verify the corrected AWS account/profile and region, current cluster, default VPC/public subnet
   routes/capacity and existing Express/ALB resources. Refuse adoption or alteration of unrelated
   resources. Capture stack and existing security-group settings for later comparison.
2. Validate `template.json`, leaving `FrontendImageDigest` empty and `BootstrapRef` empty. Review a
   CREATE change set for `dogmode-dev-frontend-runtime` with CAPABILITY_IAM. It must add exactly
   Repository, Logs, ExecutionRole, InfrastructureRole and DeployRole. No app compute starts yet.
3. Build/check the existing frontend Dockerfile from an identified source revision: non-root user,
   health 200, mock config, registration page and unconfigured gateway 503. Run declared verification
   commands. Permission for local dependency downloads must be obtained under the global install rule.
4. Push that checked image to this repository with an immutable source tag and record its ECR digest.
   Use a private temporary Docker login configuration; pipe the password to login, never argv/logs,
   then remove only that generated credential directory.
5. Prepare an UPDATE using the current template and previous values for every parameter except
   `FrontendImageDigest`. Review exactly one addition: FrontendService. Wait for success, verify
   managed resources and public HTTPS, then compare unrelated resources against preflight.
6. Configure frontend public GitHub variables AWS_REGION, AWS_ACCOUNT_ID, AWS_ROLE_ARN and
   FRONTEND_STACK_NAME from verified metadata/outputs. The workflow remains one YAML in that repo.
   AWS credentials are short-lived OIDC sessions, not stored access-key secrets.
7. After permission for the test-branch push, temporarily enable exact
   `refs/heads/feat/frontend_ci_cd` in stack BootstrapRef and GitHub FRONTEND_BOOTSTRAP_REF. Review a
   DeployRole-only update. Verify the real runner/OIDC/image-only deployment, then remove BOTH
   allowances and re-read actual main-only trust before completing either task.

The provider is reused, not duplicated or owned by this stack. The AWS-managed Express infrastructure
policy permits required managed-resource operations using AmazonECSManaged tags; initial preflight
found no load balancers or other Express services. Its role is trusted only by ECS and is separate
from the GitHub deployer. Repository/logs are retained on stack deletion/replacement.

## Releases and rollback

Frontend CI preserves the existing npm/type/lint/unit/Playwright jobs and production Dockerfile.
Deployment requires both verification jobs, the exact tested image artifact and current trusted
source revision. It publishes an immutable ECR tag/digest, uses the current CloudFormation template,
preserves every parameter except FrontendImageDigest and refuses any resource change beyond a
FrontendService modification without replacement. Releases are serialized and active rollouts finish.

The deployment role is scoped to this stack/change-set prefix, frontend repository, service,
deployment/revision resources, task family and exact execution/infrastructure PassRole. Regional
task-definition/subnet/VPC reads use required wildcard resources. It has no direct database, dataset,
Cognito, ALB or security-group mutation permissions. CloudFormation's live resource schema defines
the ECS actions needed to update/read Express services; do not guess from only the public API name.

Rollback uses the last verified ECR digest through the same image-only change-set review, preserving
all other parameters. Inspect stack/service failures and require a stable expected image afterward;
an update rollback or wrong digest fails CI. Never update the managed ECS service out of CloudFormation.

## Verification status and limits

Template validation and local resource/policy invariants passed. The unchanged app built on Node 24 /
Next.js 16.4.5; after adopting the merged batch screen, typecheck, lint and 106 unit tests passed
in Docker. Production npm audit had zero
findings; installation reported eight moderate development-dependency findings. No versions changed.
Non-root health/mock/registration/fail-closed checks passed. Browser checks passed in GitHub CI;
no local browser was installed. The reviewed five-resource prerequisites CREATE and FrontendService-only
UPDATE completed. Public HTTPS verified health, mock configuration, the registration page and gateway
503. GitHub [run 42474859680](https://github.com/Dog-Mode/frontend/actions/runs/42474859680)
passed verification, browser tests, the image job and actual OIDC/ECR/CloudFormation deployment.
The deployed source is `52454e35468f32b599d15580644c1aa43f760d14`. Initial attempts rolled back
safely before adding scoped reads for CloudFormation's role and repository attributes; the final
attempt verified one healthy task, the expected digest and public HTTPS behavior.
The temporary setup branch trust and GitHub variable were removed afterward; exact repository/main
trust is verified. Gateway and frontend each have one running task and no pending tasks.

Charges include Fargate/public addresses, managed ALB, logs/metrics, data transfer, retained ECR and
GitHub artifacts. Express Mode itself has no extra service fee. No fixed monthly price, free-tier
coverage, budget alarm, authentication, live-backend integration or production availability is claimed.

Flow: checks → tested container → ECR → image-only CloudFormation update → ECS Express → HTTPS.
See the [editable diagram](../../docs/diagramas/frontend-ci-cd.drawio).

References: [Express Mode](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/express-service-overview.html),
[managed resources/defaults](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/express-service-work.html),
[CloudFormation resource](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-ecs-expressgatewayservice.html),
[infrastructure role policy](https://docs.aws.amazon.com/aws-managed-policy/latest/reference/AmazonECSInfrastructureRoleforExpressGatewayServices.html).

## Authentication release — 2026-11-08

User-authorized CLI deployment published the checked production image from frontend revision
`bc3bd4642589761ead627551953e08c95b7b352b`, digest
`sha256:8620037282f65ae075024acc95ff585cad27067b6e5c2720acba212973324cce`. The reviewed change set
modified only FrontendService without replacement. Stack UPDATE_COMPLETE; exact digest and one
healthy ALB target verified, no pending tasks. ECS container health is not configured for this
Express task; ALB target health is the relevant check. Main-only GitHub trust remains unchanged.

The exact production image passed health/config/callback/logout checks and three Chromium tests
at 0.25 CPU/1 GiB before publication. After deployment, a temporary Cognito identity verified public
login, reload, refresh, logout/revocation and invalid callback rejection; identity and test credentials
were removed. No source push, PR or merge was performed by this deployment. Backend domain calls
remain explicitly unavailable (503) until #78; this release enables public authentication.


## Connected API runtime

The optional `GatewayUrl` takes the backend's private gateway DNS output and switches
FRONTEND_DATA_MODE to api. Empty keeps explicit mock bootstrap. Complete Cognito browser settings
are required in connected mode. Normal image workflows preserve this parameter and verify the
selected mode, frontend health and anonymous401 from the gateway. Application task role still
receives no S3/RDS access: only the gateway handles backend identity and domain routing.
