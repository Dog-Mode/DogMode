# Fargate backend bootstrap

Deploy the existing gateway image as one development task in the **existing default VPC** in
`us-east-1`. This is the backend deployment foundation: health works, while application routes remain
closed until actual Cognito client, upstream and database configuration exists.

## Resources and scope

`template.json` manages a private immutable-tag ECR repository, ECS cluster, execution IAM role,
gateway security group, seven-day CloudWatch log group and conditional task definition/service.
The task uses Linux x86_64, 0.25 vCPU, 512 MiB, UID 10001 and a read-only root filesystem.
Its HTTP health check uses bash already present in the gateway image.

Only the verified operator IPv4 **/32** may reach TCP 8080. Outbound traffic is limited to HTTPS;
the task uses a public IP and the existing internet-gateway route to pull images and send logs.
The execution role may pull this repository's images and write this log group's streams. ECR
authorization requires a wildcard resource; no application task role is granted.

No VPC, subnet, route, NAT gateway, load balancer, RDS instance, domain-service container or frontend
is created here. Existing workshop networking and machines are untouched. RDS is retained for future user data; the two unused material/PDM databases were removed.
Cadastro persistence and domain-service rollout remain in #78.

## Parameters

| Parameter | Meaning |
| --- | --- |
| `Name` | Resource prefix; defaults to `dogmode-dev-backend`. |
| `VpcId` | Verified existing default VPC. |
| `SubnetIds` | Existing public subnets in that VPC; select two different availability zones. |
| `HealthAccessCidr` | Verified public operator IPv4 address with `/32`; no broad CIDR is accepted. |
| `GatewayImageDigest` | Empty for prerequisites; set to a published `sha256:` digest to create the task/service. |
| `CognitoIssuer`, `CognitoClientId` | Supply both from Cognito stack outputs, or leave both empty to fail closed. No secret. |

Do not commit deployment outputs, account-specific identifiers, IP addresses or credentials. Keep
the deployment parameter JSON outside this repository. Obtain its real values from the selected
account; never replace missing values with examples or another team's resources.

The optional Cognito parameters are injected as `COGNITO_ISSUER` and `COGNITO_APP_CLIENT_ID`.
Image-only CI preserves them with `UsePreviousValue`. These parameters are deployed and the gateway task reports healthy in ECS. Authentication alone does not configure private upstreams;
that network/runtime work remains #78. See [browser authentication evidence](../cognito/README.md).

## Deployment

Use the installed AWS CLI and the local `dogmode` profile, following the existing Cognito change-set
procedure. Verify the team account and region before every mutation:

```bash
aws sts get-caller-identity --profile dogmode
aws configure get region --profile dogmode
aws ec2 describe-vpcs --profile dogmode --region us-east-1 --filters Name=is-default,Values=true
aws cloudformation validate-template --profile dogmode --region us-east-1 --template-body file://infra/fargate/template.json
```

1. Inspect the selected subnets, their effective route tables, internet-gateway route and DNS settings.
   Save the three required network parameters in an operator-owned JSON file outside the repository,
   using CloudFormation's `ParameterKey`/`ParameterValue` array format. Leave the digest empty.
2. Create a `CREATE` change set for stack `dogmode-dev-backend` with this template, that parameter file
   and `CAPABILITY_IAM`. Inspect it: only **GatewayRepository, Cluster, LogGroup,
   GatewaySecurityGroup and ExecutionRole** should be added. Execute and wait for `CREATE_COMPLETE`.
3. Build from the clean, merged `services/gateway-service` checkout using `docker build --platform
   linux/amd64`. Tag with the source revision and image ID. Publish to the repository URI returned
   by the stack, using a temporary owner-only Docker auth directory; pass the ECR login password
   through stdin and delete the temporary auth directory after pushing. Never print the password.
4. Read the pushed image's digest with `aws ecr describe-images`. Add `GatewayImageDigest` to the
   parameter file and create an `UPDATE` change set. Inspect it: only **TaskDefinition and Service**
   should be added on the initial activation. Execute and wait for service stability and task health.
5. Verify the running digest, HTTP behavior, security group, logs and unchanged existing networking.
   Later image deployments must preserve prior parameters and inspect replacement risks. Replacing
   a task definition is normal; changing retained image/log resources requires explicit review.

```bash
aws cloudformation describe-stacks --profile dogmode --region us-east-1 --stack-name dogmode-dev-backend
aws ecs list-tasks --profile dogmode --region us-east-1 --cluster dogmode-dev-backend --service-name dogmode-dev-backend
aws ecs describe-services --profile dogmode --region us-east-1 --cluster dogmode-dev-backend --services dogmode-dev-backend
```

The stack returns repository URI, cluster name, task security-group ID and, after activation,
service name/task-definition ARN. Discover the current task ENI through `ecs describe-tasks` and
its public IP through `ec2 describe-network-interfaces`; test `http://<current-task-ip>:8080/health`
from the allowed operator connection. The address changes when a task is replaced. Update the
operator /32 through a reviewed stack update if the operator's public IP changes.

## Verification and limits

The initial deployment was verified with both reviewed change sets, the local read-only container
smoke and the actual ECS/HTTP checks. The service reached `UPDATE_COMPLETE` with one healthy task;
health returned 200, non-health returned 503, and the running image matched the published ECR digest.
Scoped IAM, /32 ingress, HTTPS egress, log retention and absence of token/query leakage were checked.
Existing VPC routes/subnets/groups and workshop machine configurations matched the preflight.
The deployed source is the gateway's merged revision `8cf5b176163d`; live resource IDs and addresses
remain outside source and must be rediscovered through AWS rather than copied from these results.

- `GET /health` must return `200` with `{"status":"ok"}`; a non-health request must return `503` when
  auth configuration is absent. Check the exact task health command inside the local read-only image.
- ECS must report one running task and a healthy gateway. Confirm the pinned ECR digest, resource
  sizing, non-root/read-only settings, security-group rules and seven-day log retention.
- Inspect CloudWatch startup/access logs; tokens and query-string sentinels must not appear. Compare
  existing VPC routes, subnets, default/workshop groups and instance configurations with the preflight.
- One task provides no high availability. Rolling deployments can temporarily run two tasks; the
  circuit breaker cannot restore a previous stable deployment when none exists on the first launch.
- This restricted HTTP endpoint is for health verification. Stable routing, HTTPS, browser access,
  application credentials, RDS and domain-service activation remain separate integration work.
- Fargate compute, public IPv4, ECR storage, logs and transfer incur AWS charges. No ALB or NAT is
  provisioned. ECR images and the log group are retained on stack deletion; retained resources still
  require deliberate cleanup and can continue to incur storage charges.

```mermaid
flowchart LR
    O[Operator IPv4 /32] -->|TCP 8080| G[Gateway on Fargate / default VPC]
    E[Private ECR / pinned digest] --> G
    G -->|HTTPS| L[CloudWatch Logs / 7 days]
```

The pending RDS/domain-service integration is shown in the
[editable diagram](../../docs/diagramas/fargate-bootstrap.drawio). The XML is validated; no rendered
export is included. The implementation spec is mirrored under `.codex/specs/` and `.claude/specs/`.

References: [Fargate networking](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-task-networking.html),
[task execution roles](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html),
[Fargate task parameters](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definition_parameters.html),
and [AWS Fargate pricing](https://aws.amazon.com/fargate/pricing/).


## Integrated domain runtime and semantic PDM search (#78)

The optional integrated mode uses **one task: gateway + Cadastro + Saneamento**, 2 vCPU and
8 GiB memory when deploying the CPU semantic PDM model. A real S3 Saneamento run peaked near 1.6 GiB; the old 512 MiB task is insufficient.
The task binds Cadastro to loopback8001 and Saneamento to loopback8002. The gateway calls both
over localhost, supported by awsvpc networking. Domain ports are not published. Saneamento
receives an explicit command override: its image CMD otherwise fixes port8000 regardless of environment settings.

Supply both `CadastroImageDigest` and `SaneamentoImageDigest`, `FilesBucketName` and
`RuntimeSecretArn` together with the gateway digest. The existing bucket must already contain
`arquivos_sanitizados/cadastro/state.zip`; a missing state never initializes empty. The existing
Secrets Manager JSON must contain `ANTHROPIC_API_KEY` and `INTERNAL_SERVICE_TOKEN`. The execution
role injects only the internal token into the gateway, and both values into domain containers.
Never supply secret values as CloudFormation parameters. The task role cannot retrieve secrets.

Two retained ECR repositories provide domain-image prerequisites even in bootstrap mode. The task
role reads the original workbooks and reads/writes only the documented application prefixes;
original writes/deletions are explicitly denied. The three containers share a task role, so these
permissions do not isolate one container from another. No shared access keys are provisioned.

Saneamento selects existing S3 sources, writes immutable proposal runs and agent logs, and publishes a versioned current base only after explicit approval. Cadastro publishes approved registrations from its recoverable outbox; consolidation uses exact object hashes and conditional pointer writes. See `contracts/material-files.md`. All LLM stages use Sonnet5.5; the optional question stage
keeps its deterministic template. Cadastro polls every five seconds to reduce snapshot reads while idle.

This preparation **does not enable the frontend network path**: ingress remains operator /32 only.
Durable Saneamento HTTP jobs passed local restart/shutdown and real S3 record checks. Stable private
routing/security-group access and shared approved publication remain rollout gates. Do not enable
the integrated task before those runtime checks are complete.

Verification: `python3 infra/fargate/verify_template.py` checks both modes' port/secret/IAM boundaries;
CloudFormation `validate-template` passed. These checks do not prove deployed IAM or health. Existing
gateway CI preserves every non-image stack parameter, including these optional domain settings.

AWS references: [task-local networking](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-networking-awsvpc.html),
[Fargate task parameters](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definition_parameters.html).


## Required authenticated-user database for integrated rollout

`UserDatabaseSecretArn` references the existing scoped application secret's `url` field;
`UserDatabaseClientSecurityGroupId` attaches the existing private RDS client security group. Supply
both together. The integrated domain mode requires them. The secret is injected only into the
gateway as `GATEWAY_USERS_DATABASE_URL`; `GATEWAY_USERS_CA_FILE` points to its public RDS CA bundle.
The execution role receives only this exact secret grant. Domain containers do not receive the URL.

The retained instance is for application users. Bootstrap a dedicated user database/schema and
apply the gateway-owned migration with a separate owner; do not recreate material/PDM databases or
run the retired dual-database bootstrap. Never pass the master secret as the runtime user secret.
The shared task network gets the existing client group's scoped PostgreSQL egress; RDS remains
private with ingress from that group only. Actual bootstrap/least-privilege/live-flow checks are
still required before applying this prepared template.


## Private frontend route

`FrontendSecurityGroupId` enables a private Cloud Map namespace in the existing VPC and an ECS
gateway A record, TTL10s, using container health. Gateway ingress8080 permits that existing frontend
group, while domain ports stay on loopback. VPC DNS support/hostnames must already be enabled.
`PrivateGatewayUrl` is passed to the frontend GatewayUrl parameter; the browser continues to use
HTTPS on the frontend origin. Frontend managed security groups are referenced, not adopted/modified.
Private DNS/hosted-zone lookup fees apply. DNS/keep-alive during rolling updates can briefly fail a
request; clients show a retryable error, never substitute mock data. No backend ALB or new VPC.


## Packaged CPU semantic model

Build Cadastro with the approved semantic extra and an explicitly pinned model revision. Its image
contains the model at a local path; inference performs no downloads. Set `PdmSemanticModelPath` and
`PdmSemanticModelRevision` together to match that image. The task supplies CPU-only settings and two
inference threads. Cadastro warms the 44-class index before readiness; its health start period is
300 seconds. Gateway/domain loopback and user-only RDS boundaries stay in place. The package adds
image storage/transfer and the integrated task uses 2 vCPU/8 GiB; do not describe it as the small
0.25 vCPU bootstrap. Model/source and actual runtime evidence are recorded in Cadastro#22 and #78.
