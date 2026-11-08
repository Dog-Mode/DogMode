# Frontend container hosting

## Owner
Matheus, infrastructure/DevOps; Iran coordinates CI/CD. Miqueias owns the frontend application stack.

## Responsibility
Host the existing Next.js standalone image on ECS Express Mode and configure scoped GitHub deployment.
F7 adds optional public Cognito runtime parameters; service integration stays in #78.
Read the Cognito README for local verification versus public rollout status.

## Stack
CloudFormation JSON, installed AWS/GitHub CLI and Docker. No CI helper scripts or new local tools.

## Commands
- Validate: `aws cloudformation validate-template --profile dogmode --region us-east-1 --template-body file://infra/frontend-ecs/template.json`.
- Bootstrap, deployment, rollback and verification: follow README.md.

## Conventions
Use existing verified cluster/subnets/OIDC provider and a separate frontend identity. Review exact
change sets, cap tasks at one and never modify unrelated resources. Image updates preserve every other
parameter/template. Secret values never enter source, logs or argv; temporary setup trust is removed.

## Contracts and data
No API or dataset changes. Initial app uses explicit mock mode with no gateway URL or AWS task role.
Actual account/resource identifiers are stack inputs/outputs, not committed variable files.
