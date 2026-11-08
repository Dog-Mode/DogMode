# AWS frontend hosting

This stack prepares **Amplify Hosting** in `us-east-1` before the frontend application is ready.
It creates a static `WEB` app and a `main` branch in the `DEVELOPMENT` stage, then publishes the small
public page in `hosting-check/index.html` to verify the real managed HTTPS endpoint.

The application repository is [Dog-Mode/frontend](https://github.com/Dog-Mode/frontend). At setup it
contains only its README, with no framework/build configuration. This infrastructure does not
choose an application stack, create UI features or add the frontend as a microservice submodule.

The application now exists on Next.js 16 with server routes. Its container runtime is managed by
the separate [ECS Express deployment](../frontend-ecs/README.md), preserving the chosen framework.
This Amplify stack and its static check remain unchanged; do not use the setup publisher to release
the actual application.

## Configuration and boundaries

- Amplify manages HTTPS and its default domain. No custom domain, DNS, certificate request, ALB or
  additional ECS task is provisioned. Actual AppId/BranchName/FrontendUrl are stack outputs.
- The branch has automatic builds, pull-request previews and performance mode disabled. No Git
  repository connection/token, application environment variable, compute role or backend is added.
- Responses set `X-Content-Type-Options: nosniff` and `Referrer-Policy: no-referrer`.
- The setup page is public, contains no credentials/data and makes no API calls. The private dataset
  S3 bucket is separate; frontend hosting grants no access to it or the retained RDS user-data instance.
- Both app and branch are retained on stack deletion/replacement, preserving the hosting address and
  content. Retained resources need deliberate cleanup and can continue to incur charges.

This is static hosting. Manual deployments do not support SSR; a future server-rendered framework
needs an explicit platform/build configuration decision. There is no browser login or protected
application flow yet. F7 owns Cognito/browser integration, and issue #78 owns ready-service adoption.

## Deployment and verification

Follow the existing reviewed CloudFormation change-set procedure:

1. Verify the `dogmode` AWS account and region. Inspect existing Amplify apps and workshop CloudFront
   distributions; do not adopt or change unrelated resources.
2. Validate `template.json`. Create/review a `CREATE` change set for `dogmode-dev-frontend`, expecting
   only `App` and `MainBranch` additions. No IAM capability is required. Execute and wait for completion.
3. Run `publish_check.py` with the verified expected account. It refuses any existing branch deployment
   history, preventing a setup-page rerun from replacing a real frontend.
4. The publisher creates an in-memory ZIP containing exactly `index.html`, obtains a temporary signed
   upload URL, uploads over HTTPS and starts the manual deployment. Never print/save the raw
   CreateDeployment response or pass its signed URL through a command-line argument.
5. Require job success, then verify the HTTPS certificate and exact page/MIME/security headers plus
   the HTTP-to-HTTPS redirect. Check unrelated infrastructure against the preflight snapshot.

```bash
aws sts get-caller-identity --profile dogmode
aws cloudformation validate-template --profile dogmode --region us-east-1 --template-body file://infra/frontend/template.json
aws cloudformation describe-stacks --profile dogmode --region us-east-1 --stack-name dogmode-dev-frontend
python3 infra/frontend/publish_check.py --profile dogmode --region us-east-1 --expected-account-id <verified-account> --stack-name dogmode-dev-frontend
```

The script uses only installed AWS CLI/Python standard-library tools. Its setup ZIP and signed URL
stay in memory. Upload failures suppress URL-bearing exception details. Do not run it against a
branch that has application releases; its explicit refusal is expected after the first deployment.
There is no parent PR CI workflow; named manual/API checks are the current verification gate.

### Verified deployment — 2026-11-08 UTC

Template validation and the reviewed two-resource CREATE change set passed; the stack reached
`CREATE_COMPLETE`. The actual manual job succeeded. Verified HTTPS served the exact UTF-8 setup page
with the expected MIME/security headers, and HTTP redirected to the same HTTPS host. Wrong-account
and repeat-publisher guards rejected before deployment; the second run created no additional job.
Existing Cognito/Fargate/RDS/S3 stack configuration and both workshop CloudFront distributions matched
preflight. No signed upload URL or deployment ZIP was written to disk. AppId/URL remain AWS outputs.

## Future frontend releases and rollback

Frontend owners must first define their framework, package manager, build command and output directory
in the frontend repository. Only built static artifacts belong in a deployment ZIP: `index.html` at
its root plus required assets, without source secrets, `.env`, dependencies or an outer build folder.
Client configuration is public; database/internal credentials must never become frontend variables.

Connect the existing repository and configure CI/CD only when its owners agree the release flow.
Iran coordinates CI/CD. Until then, an authorized operator can use the same manual deployment API
sequence as the setup publisher with a reviewed application artifact; signed URLs must remain in
process memory. `publish_check.py` intentionally is not a general application release command.

For a failed hosting job, inspect only job/step statuses and sanitized diagnostics. Amplify job
responses can contain signed log/artifact URLs; do not paste raw responses into issues or logs.
Wait for active jobs to finish/cancel before retrying; do not bypass the setup overwrite guard.

Before a real release, retain its approved source revision, lockfile, artifact digest and deployment
job ID in the release process. Rollback means deploying the last known good artifact to the same
branch, then verifying HTTPS/content again. No previous application artifact exists at bootstrap;
this task did not test application rollback or implement an artifact-retention/release pipeline.

## Browser integration remains separate

The hosting URL supplies a real browser origin, but callback/sign-out paths still need implementation
and agreement in F7. Do not populate Cognito with guessed paths or call the setup page a login flow.
Preserve the existing pool/users when adding the public PKCE client/domain later.

The gateway currently exposes restricted operator HTTP health verification. A browser on HTTPS
needs a usable stable HTTPS API address; do not point it at the current task IP or widen CORS to `*`.
Exact gateway origins, auth configuration and full browser/service verification remain later work.
This stack changes neither Cognito nor the gateway/network rules.

## Costs and limits

Amplify storage/served traffic and applicable builds or compute incur AWS charges. No fixed cost,
free-tier availability, budget alarm or traffic cap is assumed. Retaining app/branch resources keeps
their content and any associated ongoing charges after CloudFormation stack deletion.

The bootstrap provides one development hosting branch. It does not implement production release
promotion, application authentication, custom-domain operations, SSR, API health or application
availability monitoring. The setup artifact proves hosting behavior only.

```mermaid
flowchart LR
    B[Browser] -->|HTTPS| H[Amplify WEB hosting / main]
    H --> A[Static setup artifact]
    B -.->|Future F7| C[Cognito browser login]
    B -.->|Future integration| G[Gateway HTTPS API]
```

See the [editable diagram](../../docs/diagrams/frontend-hosting.drawio) and [tooling rules](AGENTS.md).
The diagram XML/references are validated; no rendered export is provided.

References: [manual Amplify deployment](https://docs.aws.amazon.com/amplify/latest/userguide/manual-deploys.html),
[app CloudFormation reference](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-amplify-app.html),
[branch reference](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-amplify-branch.html),
[response headers](https://docs.aws.amazon.com/amplify/latest/userguide/custom-headers.html),
and [Amplify pricing](https://aws.amazon.com/amplify/pricing/).
