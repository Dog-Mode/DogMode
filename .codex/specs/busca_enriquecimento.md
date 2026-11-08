# Fixed-PDM retrieval and enrichment

## Overview
User-approved scope: reuse the current PDM and Cadastro pipeline. Busca owns retrieval, Enriquecimento owns the bounded Claude investigation, Cadastro retains deterministic decisions and approved writes. Implement separate internal modules in cadastro-service; do not recreate the deleted worker or create a technology-only service. Rag-Tools remains a library. Parent C5/O4/O5; delivery cadastro-service#19.

## Requirements
- REQ-1 Replace native search/enrichment stubs without changing public API or v1 payloads. Preserve the configured HTTP adapter for compatibility.
- REQ-2 Search the owning PostgreSQL snapshot and, when configured, an approved S3 snapshot plus published approved additions. Exclude absorbed codes. No S3 writes, bucket creation, PDM uploads or PDM activation.
- REQ-3 Exact manufacturer/full reference, BM25 and explicitly selected semantic retrieval. Default semantic baseline is declared LSA, never advertised as neural; optional pinned cached neural weights. Failed modes mean incomplete search; incomplete search cannot confirm uniqueness or novelty. Scores order candidates, never identity.
- REQ-4 Examples are active same-family records with confirmed structured attributes and recorded evidence; honor exclusions. Rebuild derived indexes from content hashes and perform expensive work off the event loop.
- REQ-5 Enrich missing applicable mandatory attributes only with manufacturer/reference or standardized reference. Resolve attachment, fixed PDM defaults, confirmed same-reference base values, then configured allowlisted external documents in order. Conflicting sources do not pick an arbitrary winner.
- REQ-6 Claude selects a bounded sequence of configured source IDs and emits structured proposed attributes quoting exact attribute/value passages. Code validates source identity, exact part-number boundaries, allowed values and quotations. External catalog lookup requires verified real-product provenance, never caller/model assertion alone. Standards may fill only explicitly authorized attributes. No fiscal choice, equivalence merging, free SQL, arbitrary URL or inferred resistance class.
- REQ-7 Bound model calls, sources, bytes and wall time. External HTTPS only, exact configured hosts, no redirects/private IPs/proxy environment. Source content is untrusted; no instructions or tools from documents. Missing model/source policy makes enrichment explicitly unavailable/not found without guessing.
- REQ-8 Integrate accepted evidence as proposed and preserve original source location/date. Decisive proposed evidence routes to possible duplicate. Preserve clarification and existing authorization.
- REQ-9 Test retrieval suffix/manufacturer conflicts, incomplete bridge, no results, dependency failure, examples leakage, external eligibility, wrong variant, prompt injection, fabricated evidence, invalid values and deterministic fixed flow; run real DB/HTTP checks with doubles and report live external/Claude checks separately.

## Interface
Existing Portas/modelos.py and contracts/*.v1.json remain unchanged. Local repository methods are internal only. Source policy is operator configuration, not request input. S3 authoritative material writes and outbox publication stay a separate delivery; this change provides bounded read support. Existing SQL remains the primary current source.

## Behaviour and adversarial plan review
| Finding | Evidence | Resolution |
|---|---|---|
| Stub says complete without semantics | cadastro/portas/stub.py:76 | REQ-3: execute all configured modes and fail closed on mode failure |
| Unbounded new index per request could block HTTP | Rag-Tools retrieval constructor fits corpus | REQ-4: content-addressed cache, lock and asyncio.to_thread |
| Request can claim real product | enrichment payload registro_real | REQ-6: repository independently matches a marked real record by full manufacturer/reference |
| Pipeline loses annex/reference eligibility | cadastro/orquestrador/pipeline.py:_enriquecer | REQ-5/8: load attachment and verify identity in owning repository |
| S3 records lack approved attribute evidence | supplied 15-column layout | Return unknown attributes; never manufacture confirmed states from descriptions |
| Concurrent S3 promotion could mix files | supplied S3 proposal | Read pointer-addressed immutable objects with hashes, refuse unstable/inconsistent inputs |
| Model invents a URL or quotation | ASSUMPTION: exercise malicious double | Model chooses only configured document IDs; code extracts source text and validates structured quotations |
| Official source unavailable or no Claude configuration | optional settings | No proposed value; preserve gap and log sanitized failure |

## Test Cases and verification
See service tests/test_busca_local.py, test_enriquecimento_local.py, test_fontes_s3.py and database pipeline integration. Credential-free fake models verify orchestration, not model quality. Keep fixture/evaluation labels out of indexes. No paid live calls or deployment implied.

Editable architecture: [diagram](../../docs/diagrams/busca-enriquecimento.drawio).

## Follow-up: saneamento-compatible agent logs (2026-11-08)

User supplied a Claude key and requested the same audit as saneamento. Continue cadastro-service#19
on the existing branch. REQ-10: every investigation creates a unique session with eventos.jsonl and
sessao.json (local or existing S3 audit prefix), UTC timestamps, state snapshots, sequential SHA256
chain identical to saneamento's canonical algorithm and a final summary/verifier. Record the request,
model calls/responses, provider usage (unknown must stay unknown), source calls/results/justifications,
deterministic validation, blocks, errors and finish. Never persist hidden reasoning or credentials.
Persist before every paid/network/tool action; unavailable audit prevents action and routes the request
to technical failure. Task-local context prevents concurrent sessions/usage from mixing. The ordinary
pipeline audit stores the session reference without changing public/v1 payloads.

Plan attack/resolution: a log outage after a proposal must prevent returning it (fail closed); model
usage on a shared client must be ContextVar-scoped; canceled/timed-out sessions must finish as
interrupted when storage works; summaries must verify against the final event/state; no cross-service
code import (saneamento's hash algorithm is a format contract, its pipeline is not a dependency).
Compose uses a dedicated persistent audit volume owned by the non-root application user. S3 writes
are limited to audit objects, never material/master prefixes; IAM deployment is outside this change.

Verify with tampering/truncation/missing summary, credentials in payload, concurrent sessions, initial
and mid-run audit failures, source errors, timeout/step budgets, real SDK transport usage, DB linkage
and a bounded paid Claude smoke using the explicitly loaded local environment. The live smoke uses
an illustrative attachment, proposes values only, and neither calls real catalogs nor writes materials.


## Reintegracao e auditoria de deploy (2026-11-08)

Retomar a partir de origin/main 56c9ebc em feat/integracao_deploy, preservando os commits anteriores.
Nenhum contrato HTTP novo nem deploy AWS nesta etapa. A verificacao inclui imagens/Compose isolados,
PostgreSQL descartavel e fluxo browser. O relatorio docs/deploy/integracao-busca-enriquecimento.md
registra os bloqueios e as evidencias. Artefatos de teste/logs ficam fora do contexto Docker.

Ataque ao plano: os cards #71/#79/#88/#78 e cadastro-service#20 registram fontes locais ainda nao
publicadas, incluindo login e store CSV/S3. Os commits citados nao existem neste clone. Nao tratar
o checkout como fonte do ambiente implantado nem criar RDS de materiais para contornar a ausencia.
Aceite desta etapa e reintegracao local verificada e diagnostico concreto; deploy permanece bloqueado
ate receber essas fontes e validar juntos login, persistencia, busca, aprovacao e auditoria duravel.
