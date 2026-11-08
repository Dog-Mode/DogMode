# S3 project file infrastructure

## Owner
Matheus, infrastructure/DevOps. Service owners retain responsibility for document access and validation.

## Responsibility
Provision and verify private project file storage. Do not wire unfinished services, import real
documents, grant application access or decide completed-document retention here.

## Stack
CloudFormation JSON, installed AWS CLI and Python 3.11 standard library. No new dependencies.

## Commands
- Validate: `aws cloudformation validate-template --profile dogmode --region us-east-1 --template-body file://infra/s3/template.json`.
- Verify: `python3 infra/s3/verify_live.py --profile dogmode --region us-east-1 --expected-account-id <verified-account> --stack-name dogmode-dev-files`.
- Deployment and recovery: follow `README.md` using reviewed CloudFormation change sets.

## Conventions
Never retrieve or print credentials or send signed requests over HTTP. Use explicit account/region
checks. Test with a unique synthetic key; cleanup removes only its exact versions and delete markers.
Retain documents and bucket policy; do not introduce automatic completed-data expiry.

## Contracts and data
Bucket outputs are infrastructure metadata, not a published service contract. File ownership,
prefix-specific task IAM and application upload rules belong to the later integration task.
