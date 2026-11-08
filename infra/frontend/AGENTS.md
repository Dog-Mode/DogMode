# Frontend hosting infrastructure

## Owner
Matheus, infrastructure/DevOps. Frontend owners choose their application stack and release process.

## Responsibility
Prepare and verify static AWS Amplify hosting. Do not scaffold an application, connect GitHub,
configure browser authentication, publish datasets or change gateway/network settings here.

## Stack
CloudFormation JSON, HTML verification artifact, Python 3.11 standard library and installed AWS CLI.

## Commands
- Validate: `aws cloudformation validate-template --profile dogmode --region us-east-1 --template-body file://infra/frontend/template.json`.
- First setup deployment: `python3 infra/frontend/publish_check.py --profile dogmode --region us-east-1 --expected-account-id <verified-account> --stack-name dogmode-dev-frontend`.
- Operations and later frontend releases: follow `README.md`.

## Conventions
Capture signed deployment URLs only in memory; never print them, put them in argv or save responses
containing them. Check account and empty deployment history before publishing. Use explicit output
discovery and only the checked-in public setup page; it contains no application settings/secrets.

## Contracts and data
No browser/API contract or runtime configuration is introduced. Hosting URLs are AWS outputs.
F7 owns browser/Cognito integration; issue #78 owns later services. Dataset S3 remains separate/private.
