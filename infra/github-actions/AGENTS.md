# GitHub Actions deployment identity

## Owner
Matheus, gateway/infrastructure. Iran coordinates CI/CD across repositories.

## Responsibility
Manage GitHub OIDC trust and scoped deployment permissions for the existing gateway only.

## Stack
CloudFormation JSON and installed AWS/GitHub CLI. No local tools/dependencies are added.

## Commands
- Validate: `aws cloudformation validate-template --profile dogmode --region us-east-1 --template-body file://infra/github-actions/template.json`.
- Deployment, verification and setup-ref removal: follow `README.md`.

## Conventions
Use actual immutable OIDC subject metadata, exact audience/ref and scoped resources. No tokens/keys
in source/logs/files. Normal trust is main only; an exact setup allowance must be explicitly removed.

## Contracts and data
No application contract/data access. The linked gateway workflow owns release behavior; parent
gitlinks may reference it only after its service delivery is merged on origin/main.
