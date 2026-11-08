# PDM search and schema integration ? #87

Scope: replace the two frontend API-mode PDM mocks with authenticated reads through the existing gateway. No material writes, synthetic catalog, LLM call, browser login implementation or new gateway route.

REQ-1: GET /v1/pdm returns the authoritative PDM loaded by cadastro-service.
REQ-2: GET /v1/pdm/classes?q=...&limite=10 uses Rag-Tools BM25, bounded to 500 characters and 20 results. Scores are raw relevance, not probabilities or confirmed classifications.
REQ-3: both endpoints require the existing internal-token/User authorization before accessing the snapshot. The gateway/proxy retain their current identity controls.
REQ-4: API mode never falls back to mock PDM on errors; mock mode remains explicit.
REQ-5: use the local Rag-Tools checkout as a package/build context, without credentials or generated data. Source snapshot provenance is the loaded cadastro table; source row 0 denotes unavailable original workbook row, never a fabricated citation. Global workbook rules are not in this read projection and return an empty list.

Analogue: cadastro.api.rotas authorization and frontend src/lib/api/adaptador-api.ts ports.

Risk review: private Git dependencies would break credential-free Docker builds: replaced by a local source and restricted Docker context. Ranking does not prove classification: show raw relevance rather than confidence percentages. A missing or expired browser session fails explicitly; browser Cognito login remains F7. Do not broaden this task into authentication or deploy it as a public unauthenticated service.

Verification: authenticated/unauthorized ASGI routes, bounded queries, empty results, mandatory attributes, no neural model loading; frontend runtime schema rejection, API error propagation and encoded query; existing backend/frontend suites and production frontend build. Real DB, Cognito browser flow and deployed gateway integration are separate checks and must not be claimed based on fixtures.
