# Domain service CI/CD

Each domain repository has one YAML workflow. Pull requests build the locked production image and run
its meaningful tests; main publishes that exact image and updates only its digest parameter in the
existing integrated backend stack. The deployment preserves every other parameter, waits for other
stack operations, checks the complete change set, and retries concurrent stack changes with a fresh
parameter snapshot. Runtime health remains managed by ECS.

The identity template creates exactly three IAM roles, reusing the existing GitHub OIDC provider:
Cadastro and Saneamento deployment roles trust only their immutable repository identities on main.
The Cadastro build reader trusts that repository's main and pull-request contexts and can only pull
from the private Cadastro ECR repository. It cannot publish, deploy, read runtime secrets or access S3.
The deploy roles can publish only their own service image, update the existing backend task/service,
and pass only its existing execution and application task roles. No application permissions change.

Cadastro receives an immutable scratch Docker build-context image containing only Rag-Tools
`pyproject.toml` and `src/`, produced from the reviewed dependency revision. No datasets, local env
files, credentials or generated artifacts belong in that image. Its digest is pinned in
`RAG_TOOLS_BUILD_CONTEXT`; dependency updates require an explicit artifact/version update. This
avoids a cross-repository GitHub token and does not expose private source publicly.

Required repository variables:

| Variable | Repositories | Meaning |
|---|---|---|
| AWS_REGION | Both | Verified deployment region |
| AWS_ACCOUNT_ID | Both | Account checked by the OIDC action |
| AWS_ROLE_ARN | Both | Main-only service deploy role |
| BACKEND_STACK_NAME | Both | Existing integrated runtime stack |
| AWS_READ_ROLE_ARN | Cadastro | Read-only dependency build role |
| RAG_TOOLS_BUILD_CONTEXT | Cadastro | Private ECR URI with exact sha256 digest |
| PDM_SEMANTIC_MODEL_ID | Cadastro | Approved model repository build argument |
| PDM_SEMANTIC_MODEL_REVISION | Cadastro | Exact reviewed model commit |

Cadastro CI always builds the approved CPU semantic extra and verifies the packaged local model;
it cannot silently replace the model-enabled runtime with the ordinary lexical-only image. Model
files remain inside the production image. User and provider secrets remain native ECS injections.

Validate the identity change set before executing: only three IAM-role additions are expected. Verify
main-only deployment trusts, the read-only PR role, both actual GitHub runs and successful image-only
rollouts before marking the tasks Done. Creating YAML or roles alone is not a completed pipeline.

Build the dependency context from the exact reviewed Rag-Tools checkout with
`docker build -f infra/domain-actions/rag-context.Dockerfile services/Rag-Tools` from the parent root.
Publish it with an immutable revision/image tag and record the resulting ECR digest before changing
`RAG_TOOLS_BUILD_CONTEXT`. The context contains no runtime image or model weights.
