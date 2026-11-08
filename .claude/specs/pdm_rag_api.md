# PDM search and schema integration - #87

Scope: replace the two frontend API-mode PDM mocks with authenticated reads through the existing gateway. No material writes, synthetic catalog, LLM call, browser login implementation or new gateway route.

REQ-1: GET /v1/pdm returns the authoritative PDM loaded by cadastro-service.
REQ-2: GET /v1/pdm/classes?q=...&limite=10 uses Rag-Tools BM25, bounded to 500 characters and 20 results. Scores are raw relevance, not probabilities or confirmed classifications.
REQ-3: both endpoints require the existing internal-token/User authorization before accessing the snapshot. The gateway/proxy retain their current identity controls.
REQ-4: API mode never falls back to mock PDM on errors; mock mode remains explicit.
REQ-5: use the local Rag-Tools checkout as a package/build context, without credentials or generated data. Source snapshot provenance is the loaded cadastro table; source row 0 denotes unavailable original workbook row, never a fabricated citation. Global workbook rules are not in this read projection and return an empty list.

Analogue: cadastro.api.rotas authorization and frontend src/lib/api/adaptador-api.ts ports.

Risk review: private Git dependencies would break credential-free Docker builds: replaced by a local source and restricted Docker context. Ranking does not prove classification: show raw relevance rather than confidence percentages. A missing or expired browser session fails explicitly; browser Cognito login remains F7. Do not broaden this task into authentication or deploy it as a public unauthenticated service.

Verification: authenticated/unauthorized ASGI routes, bounded queries, empty results, mandatory attributes, no neural model loading; frontend runtime schema rejection, API error propagation and encoded query; existing backend/frontend suites and production frontend build. Real DB, Cognito browser flow and deployed gateway integration are separate checks and must not be claimed based on fixtures.

## User-requested name-only semantic policy (after checkpoint 0aab24d)

Only substantivo + qualificador are indexed in both representations. Two-letter alphabetic prefixes are allowed; single letters are insufficient and get a UI hint. Exact PDM-id lookup remains separate. No matching lexical name across the relevant query terms triggers the configured local neural model, not LSA. Embeddings load once on demand; preview can explicitly prewarm. Scores are raw, candidates are hypotheses. Failures return 503. Queries/gold/material attributes are never indexed.

Runtime fields are documented in .env.example; Docker neural extras are opt-in and require a locally cached model mounted/configured by the operator. The default image remains lexical-only. The local preview uses already installed CPU weights. Exploratory title-only diagnostics executed all three local candidates; they are not a blind benchmark and do not elect a winner. The preview uses Qwen0.6B as a configurable candidate. The proposed prompt literal \n was decoded to a real newline for this new preview; old benchmark files were preserved. Some generic queries (e.g. fixador) produced weak suggestions across candidates; manual selection remains required.

## Verified increment

Backend: 203 passed, 58 skipped (external DB/LLM not configured). Frontend: typecheck/lint and 113 unit tests passed after integrating frontend main (including batch registration); production build passed. Default lexical Docker build and Compose configuration passed. Neural-enabled Docker image was not built; real neural inference ran in the local CPU preview.

Live HTTP/browser checks: pa, para and pa se -> PDM001 via textual lookup; an accented Portuguese description of a rotating-support component -> PDM020 ROLAMENTO via real Qwen semantic inference, followed by schema loading. Unit doubles cover fallback selection/reuse/failure only. Real title-only diagnostics for BGE-M3, E5 and Qwen are preserved separately in ignored artifacts; none is a blind benchmark or production model selection.

Pending: independent Portuguese-query annotation and semantic relevance calibration, F7 browser authentication and coordinated release. The active frontend remains an isolated read-only challenge-snapshot preview; no production write or deployment is claimed. Historical gold and v1 metrics were not changed.
