# Private project files in S3

`template.json` creates one private bucket for **PDM documents, catalogs and uploads** in the
team's deployment region, `us-east-1`. It follows the reviewed CloudFormation procedure used by
the Fargate bootstrap. No deployed microservice uses this bucket yet. Integration is In Progress in issue #78;
local Cadastro persistence checks and synthetic S3 conditional-write/recovery checks pass.

## Configuration and access

- All four S3 Block Public Access settings are enabled. ACLs are disabled with
  `BucketOwnerEnforced`; access is governed by IAM and bucket policies.
- Default encryption uses Amazon S3-managed keys (`SSE-S3`, `AES256`). No customer KMS key,
  shared access keys or additional IAM role is created.
- The bucket policy denies insecure transport for non-AWS-service principals. Its service-principal
  exclusion follows AWS guidance for redacted service-to-service network context; it grants no access.
- Versioning preserves overwritten/deleted object versions. Completed documents and older versions
  have **no automatic expiry** until the team agrees a retention policy.
- Incomplete multipart uploads become eligible for abort after seven days. This lifecycle rule
  removes abandoned parts, never completed documents.
- Both bucket and policy use `Retain` for deletion/replacement. Deleting a stack does not delete
  files or silently remove the HTTPS guard. These are retention safeguards, not Object Lock.

Private means **authorized access only**. S3 is a regional service outside the VPC, and an authorized
operator can use its HTTPS API without opening a database or changing network routes. No public
website, CloudFront distribution, CORS configuration, VPC endpoint or account-wide S3 setting is added.
Existing workshop/operator permissions are unchanged; the bucket policy contains no new Allow grant.

The bucket name is `${Name}-${AWS::AccountId}-${AWS::Region}`, with default prefix `dogmode-dev-files`.
Discover the actual name/ARN/domain from stack outputs; keep account-specific deployment results
outside source. The target prefix/ownership briefing is `services/saneamento-service/AGENTS.md`. Its planned
publication and approval phases are not all implemented; per-service IAM remains part of #78.

## Deployment

1. Verify `dogmode` resolves to the correct team account and select `us-east-1`. Inspect existing
   buckets before provisioning; do not adopt or replace an existing bucket implicitly.
2. Validate `template.json`. Create a `CREATE` change set for `dogmode-dev-files`; review exactly
   two additions: `ProjectFiles` and `ProjectFilesPolicy`. No IAM capability is required.
3. Execute the reviewed change set and wait for `CREATE_COMPLETE`. Later updates must use the
   existing stack/parameters and review replacements. A bucket-name change creates a different
   bucket; retained objects are not migrated automatically.
4. On first enabling versioning, wait **15 minutes before object writes**, as AWS recommends.
   Keep real document uploads out of the setup verification.
5. Run the live check using the verified account ID. It writes only a UUID-named synthetic object,
   checks both versions/recovery and removes only that exact key's versions/delete markers.

```bash
aws sts get-caller-identity --profile dogmode
aws cloudformation validate-template --profile dogmode --region us-east-1 --template-body file://infra/s3/template.json
aws cloudformation describe-stacks --profile dogmode --region us-east-1 --stack-name dogmode-dev-files
python3 infra/s3/verify_live.py --profile dogmode --region us-east-1 --expected-account-id <verified-account> --stack-name dogmode-dev-files
```

The verifier uses only Python's standard library and the installed AWS CLI. It checks location,
public-access settings, ownership, encryption, versioning, lifecycle, policy and absent CORS/website
settings. It evaluates the live deny conditions through IAM simulation with no permission mutation;
this is a policy-condition check, not an authenticated plaintext request. Actual anonymous HTTPS
reads must return S3 HTTP 403. No credential or presigned URL is printed or sent over HTTP.

### Verified deployment — 2026-11-07

The reviewed two-resource change set reached `CREATE_COMPLETE`. After waiting for initial versioning
propagation, `verify_live.py` passed against the actual bucket: encrypted uploads/downloads, two
distinct versions, anonymous HTTPS reads returning 403, a delete marker hiding the latest object, and
retrieval of the original version. All synthetic versions/delete markers and temporary files were
removed. Live configuration/transport-policy checks and wrong-account rejection also passed.
Existing Cognito/Fargate/RDS stack configuration matched preflight; RDS remained private/available
and gateway health returned 200. No real documents, service code or application access were changed.

## Uploads and recovery

Use an authorized AWS CLI/console session over HTTPS. Record the S3 **key and VersionId** with each
document's evidence when application integration is implemented; replacing the key alone does not
identify the source version used for a decision. Do not discard the original file or its provenance.

For an accidental overwrite/deletion, list versions of the exact key and retrieve the intended
VersionId with `s3api get-object --version-id`. A normal delete adds a delete marker; earlier versions
remain available to authorized version readers. Restoring a historical version as the current one is
a deliberate reviewed write, not an automatic consequence of downloading it.

Permanently deleting an explicit VersionId is irreversible through S3 versioning. Do not bulk-delete
or expire versions without a retention decision. Stack retention/versioning do not prevent an
authorized administrator from deleting data or changing policy, and are not independent backups.

## Deferred service integration

Issue #78 owns later service access after implementation is ready: agree document/prefix ownership,
grant least-privilege **task-role** object/list permissions for each service, and configure SDK access
without embedding keys. Execution roles used for image pulls/secrets/logs are not application roles.
Do not grant every service read/write to the entire bucket.

Application authorization, upload limits/type checks, untrusted-file handling and evidence/version
recording must be implemented by the owning service. Browser access/CORS and any presigned uploads
need their own confirmed flow. This setup adds no application variables or local Compose dependency.

## Costs and limits

Stored bytes for every retained version, requests and applicable data transfer incur S3 charges.
There is no storage cap/budget alarm or automatic expiry of completed data here. The seven-day rule
only limits abandoned multipart parts. Retained buckets/data keep incurring charges after stack
deletion; deliberate cleanup must preserve evidence and the agreed retention policy.

No Object Lock, cross-region replication, document scanning, server-access-log bucket or custom
CloudTrail data-event trail is configured. Version recovery is checked with synthetic data; this is
not a disaster-recovery or application-integration test.

```mermaid
flowchart LR
    O[Authorized operator / existing IAM] -->|HTTPS| S[Private versioned S3 bucket]
    S --- F[PDM documents / catalogs / uploads]
    A[Future approved microservice task roles] -.->|Deferred: issue 78| S
```

See the [editable diagram](../../docs/diagramas/s3-project-files.drawio) and [tooling rules](AGENTS.md).
XML/references are validated; no rendered diagram export is provided.

References: [CloudFormation bucket](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-s3-bucket.html),
[retained bucket policy](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-s3-bucketpolicy.html),
[transport policy conditions](https://docs.aws.amazon.com/AmazonS3/latest/userguide/amazon-s3-policy-keys.html),
[versioning propagation](https://docs.aws.amazon.com/AmazonS3/latest/userguide/manage-versioning-examples.html),
[incomplete multipart cleanup](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpu-abort-incomplete-mpu-lifecycle-config.html),
and [S3 pricing](https://aws.amazon.com/s3/pricing/).

## Integration checkpoint — 2026-11-08

The existing bucket is empty of source datasets. Synthetic Cadastro snapshot checks verified SSE-S3,
first-create rejection, conditional replacement, stale-ETag rejection and exact-version recovery.
Only versions under that check's unique `integration-tests/cadastro/<uuid>/state.zip` key were removed.
No permanent dataset, service IAM permission or bucket configuration was changed.


## Real input preparation — 2026-11-08

The three supplied challenge workbooks are uploaded under
`arquivos_originais/base_materiais/2026-11-08/`,
`arquivos_originais/pedidos_cadastro/2026-11-08/` and `arquivos_originais/pdm/v1/`.
The initial Cadastro snapshot is `arquivos_sanitizados/cadastro/state.zip`. Uploads used
`If-None-Match: *`, SSE-S3 and verified SHA-256 checksums; exact version metadata stays in operator
evidence outside source. Original files were never renamed or overwritten.

Real production-container checks passed: Cadastro authenticated PDM/class-search reads from S3;
Saneamento original-file reads, proposal-output writes, manifest hashes and decision-log validation.
The unique verification run remains a review proposal under `arquivos_sanitizados/execucoes/`,
not an approved current base. No `vigente.json` pointer was published. Application task-role
verification and the ECS rollout remain part of #78.
