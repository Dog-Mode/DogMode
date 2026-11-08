# Retire the deleted worker service

## Overview
Remove the deleted worker-service submodule and active Compose wiring on the user's explicit request.
Parent issue #91 tracks this independently from frontend CI/CD. Preserve local history and data.

## Requirements
- REQ-1: Verify remote unavailability and a clean checkout with no unpublished commits before removal.
- REQ-2: Remove the gitlink, .gitmodules entry and local registration without force. Retain the local
  Git object database for recovery; do not remove database schemas, volumes or other service data.
- REQ-3: Remove the Compose worker build/service and active links into its deleted checkout. Keep
  BUSCA_SERVICE_URL blank by default and describe its local stub without naming a replacement.
- REQ-4: Update active service/developer indexes and mark historical worker plans as retired. Do not
  silently assign the old full read/enrichment/outbox contracts to Rag-Tools.
- REQ-5: Preserve agreed v1 schema bytes and machine identity compatibility. Contract changes need
  the owners' agreement; retirement alone does not authorize an API/auth migration.
- REQ-6: Verify Compose config using an empty env file, remaining submodule registrations, historical
  links, mirrored harness files and whitespace. Save small checkpoint commits; source publication
  and PR/merge remain separate from this removal instruction.

## Interface
No application/API or AWS change. Cadastro keeps its existing optional search URL/local stub.
The current service map excludes worker-service; historical docs explicitly record the retirement.

## Plan checks
- GitHub returns404; the local checkout has no ignored/untracked changes or unpublished branch commits.
- Non-force unregister/remove preserves .git/modules/services/worker-service instead of purging history.
- Database roles/schemas and protocol identifiers may outlive the service; preserve them for owner-led migration.
- Existing team diagrams describe historical topology and remain historical; Compose/current indexes define runtime.

## Test cases
- TC-1: No worker gitlink/registration/build context remains; remaining modules are intact.
- TC-2: Compose config parses without a real .env and exposes no worker service; persistent volumes remain.
- TC-3: Versioned contract payloads are unchanged and active docs do not link to removed local files.
