# Application user database bootstrap

Parent-owned infrastructure for #78. Cognito authenticates; the gateway owns the user registry.
This is an operations task, not a microservice. Never run the retired two-database bootstrap.

Use the existing private RDS instance, its exact endpoint/master secret metadata and client security
 group. The bootstrap image uses PostgreSQL17 psql and the public RDS CA bundle. Its named `gateway`
build context supplies the canonical migration; schema SQL is not duplicated here.

Build: `docker build --build-context gateway=./services/gateway-service -t dogmode-users-bootstrap infra/users`.
Validate: `aws cloudformation validate-template --template-body file://infra/users/template.json`.
Review CloudFormation change sets before executing, preserving the existing RDS/network resources.
Never print secrets or pass master credentials to the application. Bootstrap runs once under a scoped
execution role; repeat runs use the same generated app credential and verify existing ownership.
Use small verified checkpoint commits. Full procedure and verified limits: README.md.
