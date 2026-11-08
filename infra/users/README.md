# Gateway application users on the retained RDS instance

The user registry is separate from material/PDM files in S3. Cognito remains the authentication and
User-group authority. This stack adds a generated application secret, retained seven-day logs,
scoped bootstrap execution role and a conditional one-off task definition. It creates no RDS instance,
subnet, security group or persistent ECS service. Existing bootstrap ECR storage is reused.

The PostgreSQL17 image connects using `verify-full` and the public AWS RDS CA bundle. Master credentials
are injected only into this bootstrap task. It creates `dogmode_users`, non-login `gateway_owner` and
login `gateway_app`, verifies existing ownership/privileges and unsafe SQL logging, then applies the
ordered canonical SQL files from `gateway-service/migrations/` under the owner role.

Runtime gets CONNECT, schema USAGE, table SELECT/INSERT and UPDATE(last_seen_at, name, email) only. No DELETE,
identity UPDATE, DDL or role management. No material/PDM database is recreated. The schema/grants run
transactionally. Do not change an existing role/database owner to make a failed bootstrap pass.

## Deployment

1. Verify the team account and us-east-1. Read actual endpoint, master-secret ARN, client group,
   bootstrap repository and subnets from the existing data/backend stacks; do not guess identifiers.
2. Build and test this exact image locally over TLS, including second-run idempotence and unexpected
   ownership rejection. Use a disposable database and generated test CA, never a live password.
3. Validate the template and create an initial change set with empty BootstrapImageDigest. Inspect
   only ApplicationSecret/Logs/ExecutionRole additions; execute the reviewed change set.
4. Publish the tested image to the existing immutable ECR bootstrap repository using owner-only
   temporary Docker authentication. Update the stack with that exact digest and inspect the task
   addition. No RDS or security-group update belongs in this change set.
5. Run one task in the existing cluster/subnets with the existing RDS client group and no ingress.
   Public IP permits HTTPS image/secret/log access in the default VPC; PostgreSQL traffic stays private.
   Wait for task exit0 and inspect only non-secret verification output. Never rerun the old task family.
6. Securely add a percent-encoded PostgreSQL `url` field to the generated application's current secret
   version, preserving username/password/host/dbname/port. Runtime native ECS injection reads only this
   field; never store the URL in a task-definition plaintext environment or repository file.
7. Configure the gateway's scoped-secret ARN and existing client group. Verify actual User requests,
   idempotent rows, forbidden users, fail-closed database behavior and TLS before completing #78.

A future password/endpoint rotation must coordinate the application secret, bootstrap credential update
and task restart. CloudFormation changes to generated-secret properties can generate a new password;
never assume that automatically rotates PostgreSQL. Keep database backups and retained secret versions.

## Local verification

The non-root, read-only bootstrap image passed first initialization and a repeat run against disposable
PostgreSQL17 with verified TLS. Only dogmode_users was created. Changing its owner caused bootstrap to
fail before password changes; the original runtime password remained usable. Scoped-role/TLS checks
passed. These checks do not prove live RDS access. Cloud validation and actual task evidence are tracked
on #78; no source PR/merge is implied by deploying an image.


## Verified live bootstrap — 2026-11-08

The reviewed prerequisites change set added exactly ApplicationSecret, ExecutionRole and Logs.
A second reviewed update added only BootstrapTask. Both reached their complete states. The tested
immutable image ran once in the existing cluster/subnets/client group; task exit0 and its log
confirmed scoped application permissions and encrypted access to the retained RDS instance.
The registry initially contains zero users; the real Cognito/gateway insertion remains to verify
after the gateway deployment. Runtime URL was added to the application secret without changing
the generated password. Secret values and account-specific task/version outputs stay outside source.

RDS remains private. No existing RDS, subnet or security group resource was modified or replaced.
The bootstrap task has stopped; the secret/logs/task definition and execution role are retained
for explicit future migrations. A new role is not an application-wide permission grant.
