# CADASTRO pipeline

## Overview

The solution has three fronts: **CADASTRO**, **SANEAMENTO** and **ENRIQUECIMENTO**. They are not
independent: ENRIQUECIMENTO is a stage that runs inside CADASTRO and inside SANEAMENTO. This spec covers
**CADASTRO** only.

A requester (*solicitante*) sends a material request through the portal, by e-mail or in a spreadsheet.
A fixed, code-triggered pipeline classifies it, applies the family's PDM schema, extracts a structured
JSON, normalizes it, enriches missing data from external sources, retrieves similar materials from the
base index and decides between five outputs: **FALTA INFORMAÇÃO**, **JÁ EXISTE**, **POSSÍVEL DUPLICATA**,
**ITEM NOVO** and **FORA DO PDM**. A request that is a service (**SERVICO**) is returned to the requester. Approved items are written to the DB and the vector index, which feeds the next
searches.

Source of truth: the team diagram `docs/diagramas/cadastro_pipeline.png`. Where the diagram and the
challenge briefing (root `AGENTS.md`) diverge, the diagram wins. The domain rules in `AGENTS.md`
(identity, safe normalization, attribute states, evidence records) still apply to every stage.

## Requirements

Intake

- REQ-1 Requests enter through three channels: **portal**, **e-mail** and **spreadsheet**. All three
  feed the same pipeline; the channel and the original text are recorded with the request.
- REQ-2 The pipeline is triggered by code and runs a fixed stage sequence (REQ-3 to REQ-10). It is not
  an agent that chooses its own steps.

Stages

- REQ-3 **CLASSIFICA** (AI): proposes the PDM class from the free text, or returns **SERVICO** or
  **FORA_DO_PDM** (REQ-22 to REQ-27). The class selects the PDM schema.
- REQ-4 **SCHEMA PDM** (code): loads the family's attribute schema from the PDM, including which
  attributes are mandatory and which are decisive for identity.
- REQ-5 **BUSCA EXEMPLOS** (index search, RAG): retrieves records of the same family from the base
  index and places them in the extraction prompt as examples. Records reserved for the final
  evaluation set are never used as examples.
- REQ-6 **EXTRAI JSON** (AI): turns the request into a JSON constrained by the PDM schema. Each
  attribute carries its state (`confirmado`, `não informado`, `não encontrado`, `não se aplica`,
  `conflitante`, `proposto, aguardando validação`) and the original text it came from. Quantity and
  application context (e.g. `10`, `pra peneira`) are kept outside the identity attributes.
- REQ-7 **NORMALIZA** (code): applies the safe-normalization rules from `AGENTS.md`. The original value
  is always kept, each transformation is logged with the rule that justified it, and the normalized
  form is used only to search and compare.
- REQ-8 **ENRIQUECE** (AI + external sources): runs **only when a mandatory attribute is missing and
  the request has manufacturer + code (or a standardized reference)**; sources, order and acceptance
  are in REQ-28 to REQ-33. It returns each
  value together with its source as a full evidence record. An enriched value is `proposto, aguardando
  validação`, never `confirmado`, and is resolved only at VALIDAÇÃO (REQ-17). A source describing a
  neighbouring variant is not used.
- REQ-9 **BUSCA SIMILARES** (exact reference match + keywords + semantic search on the base index,
  owned by the worker-service): retrieves candidate materials from the index. Similarity finds
  candidates; it never proves identity. For FORA_DO_PDM it also searches the open requests (REQ-25).
- REQ-10 **DECIDE** (code): compares the request with each candidate attribute by attribute, using the
  decisive attributes of the PDM, and picks exactly one output (REQ-11 to REQ-14, REQ-24).

Outputs

- REQ-11 **FALTA INFORMAÇÃO**: a decisive attribute is missing from the request, or there is ambiguity
  or conflict. The pipeline writes an objective question and returns it to the requester (ITERA loop).
- REQ-12 **JÁ EXISTE**: exactly one candidate matches every decisive attribute, with evidence that
  comes from the request or the base. No decisive attribute used in the match may be `proposto,
  aguardando validação`. The existing code returns to the requester (ITERA loop), with no human step.
- REQ-13 **POSSÍVEL DUPLICATA**: there is a close candidate, but the evidence does not support saying
  it is the same or a different material (e.g. a candidate whose decisive attribute is absent, more
  than one matching candidate, or a match that depends on a decisive attribute in state `proposto`).
  The case goes to the **cadastrista**, who decides and forwards it to VALIDAÇÃO. An enriched
  non-decisive attribute never blocks a decision.
- REQ-14 **ITEM NOVO**: the specification is sufficient, the search was done, and no candidate shares
  the decisive attributes. The case goes to VALIDAÇÃO.
- REQ-15 An absent attribute neither confirms nor denies identity. An incomplete record never bridges
  two others: request M12×50 8.8 against a base record M12×50 without class is POSSÍVEL DUPLICATA,
  never JÁ EXISTE.

Closing the loop

- REQ-16 **ITERA**: the requester's answer re-enters the pipeline as a complement to the original
  request, with its context preserved. The requester may answer "não sei".
- REQ-17 **VALIDAÇÃO** precedes every write. Only after it is the material written to the **DB +
  vector index**; that index is the base index read by REQ-5 and REQ-9. It has two layers, in order:
  1. **Code rules:** mandatory attributes of the family, description format, family × NCM
     consistency, unit conversion only with a registered factor. A rule failure is shown to the
     cadastrista with its reason; she fixes it with a source or returns it to the requester.
  2. **Cadastrista approval:** she confirms or rejects every `proposto, aguardando validação` value
     (enriched values in particular) and approves the write. The approval fills approver and date in
     each attribute's evidence record; only then does the value become `confirmado`.
- REQ-18 Every output, including a question, is recorded with the decision, the evidence per attribute
  and who is responsible.

Non-goals

- REQ-19 (non-goal) SANEAMENTO (proposals over the existing base) and any consolidation of codes.
- REQ-20 (non-goal) Deciding an NCM; the pipeline only flags it for the tax team.
- REQ-21 (non-goal) Approving substitution between different materials.

Classification outside the PDM

- REQ-22 Before concluding that a request has no PDM class, CLASSIFICA considers the umbrella classes
  **PDM110** (spare parts, sheet `SUBSTANTIVOS_SOBRESSALENTES`) and **PDM050** (fittings, sheet
  `SUBSTANTIVOS_CONEXOES`). Both noun lists go into the prompt together with the 44 classes.
- REQ-23 **SERVICO** (e.g. a 12-month CAD software licence): not a material request. The pipeline stops
  right after CLASSIFICA, without running the other stages,
  and returns it to the requester through the same return path as the other outputs, with a record.
- REQ-24 **FORA_DO_PDM** (e.g. chair, polo shirt, laptop, toner, coffee, water jug, water cooler,
  desk): skips the schema-bound stages (SCHEMA PDM, BUSCA EXEMPLOS, EXTRAI JSON, ENRIQUECE), normalizes
  the text, runs BUSCA SIMILARES and ends in output **FORA DO PDM**, which places it in the cadastrista's
  "sem PDM" queue with the similar items found. Neither SERVICO nor FORA_DO_PDM creates an item
  automatically.
- REQ-25 For FORA_DO_PDM, BUSCA SIMILARES searches the base **and the open requests**, since requests
  repeat (laptop 4×, chair 4×).
- REQ-26 When in doubt between a class and FORA_DO_PDM, CLASSIFICA picks FORA_DO_PDM. It never forces
  a class by proximity.
- REQ-27 From the "sem PDM" queue the cadastrista either registers the item with the **minimum
  standard** (normalized description, unit, NCM), marked **PDM PENDENTE**, which goes through VALIDAÇÃO
  with code rules limited to that standard, or returns the request. A counter per FORA_DO_PDM family
  suggests creating a new PDM class when it reaches N requests (N is configurable; value pending).

Enrichment sources and acceptance

- REQ-28 ENRIQUECE queries sources in this order and stops as soon as the attribute is filled:
  1. the request attachment (technical sheet, supplier catalogue);
  2. the PDM (class NCM and unit);
  3. the base itself (another record of the same reference with the attribute filled);
  4. external sources per class: bearings → SKF, Schaeffler (FAG), NSK, NTN catalogues (suffix →
     sealing/clearance; dimensions) and ISO 15 (dimensions from the reference); filters → Fleetguard,
     Donaldson, Baldwin, Caterpillar, MANN, Parker/Hydac catalogues (manufacturer, type, dimensions,
     equivalences); fasteners → DIN 933/931, ISO 4017/4014 (geometric dimensions); PPE → the Ministry
     of Labour public CA lookup; spare parts → equipment-maker catalogues are rarely public, so in
     practice the result is FALTA INFORMAÇÃO;
  5. the official NCM table (Siscomex), only to check that a code exists and is in force. It never
     picks an NCM.
- REQ-29 External data is accepted only when code checks pass: the domain is on the allowlist
  (manufacturer, standard body, official distributor; marketplaces and forums are rejected), the part
  number appears exactly on the page, and the value is within the PDM `VALORES_PERMITIDOS`.
- REQ-30 Each accepted value is traced per attribute: code, attribute, value, source, method, status.
- REQ-31 A standard never replaces the requester: what the standard does not define (e.g. strength
  class 8.8/10.9) returns as FALTA INFORMAÇÃO.
- REQ-32 Catalogue data is valid only for the **last 15 records** of the base (real products). In the
  others, manufacturer and code are fictitious and coincidences are not accepted. Deduction from a
  standard via a standardized reference is valid for any record.
- REQ-33 Equivalence between brands is recorded as a link; the codes are never merged (PDM rule 13).

## Interface

Implemented by the `cadastro-service` (`services/cadastro-service/`, plan
`docs/planos/pipeline-cadastro.md`). The HTTP contract is versioned in
`services/cadastro-service/openapi.json`; every non-health route requires `X-Internal-Token` and the
forwarded identity (`X-User-Id`, `X-User-Role`: solicitante | cadastrista; `servico` +
`X-Service-Name: worker-service` only for the outbox). There is no `DELETE` route.

| Route | Role | REQ |
|---|---|---|
| `POST /v1/pedidos` (202, `Idempotency-Key`) | solicitante | REQ-1, REQ-2 |
| `GET /v1/pedidos/{id}` | solicitante (own), cadastrista | REQ-18 |
| `POST /v1/pedidos/{id}/respostas` (answer or "não sei") | solicitante (own) | REQ-16 |
| `POST /v1/pedidos/{id}/cancelar` | solicitante (own), cadastrista | — |
| `POST /v1/pedidos/{id}/resolucoes` | cadastrista | REQ-13, REQ-27 |
| `GET /v1/filas/{fila}` | cadastrista | REQ-13, REQ-14, REQ-24 |
| `POST /v1/materiais` | cadastrista | REQ-17, REQ-27 |
| `PUT /v1/materiais/{codigo}` (approved proposal) | cadastrista | REQ-17 |
| `GET /v1/materiais/{codigo}` | solicitante, cadastrista | REQ-18 |
| `POST /v1/equivalencias`, `/{id}/desativar` | cadastrista | REQ-33 |
| `GET /v1/propostas`, `POST /{id}/aprovar`, `/{id}/rejeitar` | cadastrista | REQ-19 |
| `POST /v1/saneamento/lotes`, `GET /v1/saneamento/lotes/{id}` | cadastrista | REQ-19 |
| `GET /v1/eventos?status=pendente`, `POST /v1/eventos/{id}/ack` | servico | REQ-17 (index) |

Calls to the worker-service follow the proposed schemas in `contracts/` (DogMode#23, pending Yuri's
review). Logical data that moves between stages:

| Stage | Input | Output |
|---|---|---|
| CLASSIFICA | request text + channel, 44 classes, PDM110/PDM050 noun lists | proposed class, SERVICO or FORA_DO_PDM |
| SCHEMA PDM | family | attribute schema (mandatory, decisive) |
| BUSCA EXEMPLOS | family, request text | example records |
| EXTRAI JSON | request text, schema, examples | attribute JSON with state and original text |
| NORMALIZA | attribute JSON | normalized values + transformation log |
| ENRIQUECE | missing mandatory attributes, manufacturer + code or standardized reference | value + trace per attribute (code, attribute, value, source, method, status) |
| BUSCA SIMILARES | normalized specification | candidate list |
| DECIDE | specification, candidates, schema | output + per-attribute comparison + question (when FALTA INFORMAÇÃO) |

## Behaviour

Happy path: intake → CLASSIFICA → SCHEMA PDM → BUSCA EXEMPLOS → EXTRAI JSON → NORMALIZA → ENRIQUECE
(if a mandatory attribute is missing and there is manufacturer + code) → BUSCA SIMILARES → DECIDE → one
of the five outputs → record (REQ-18).

- SERVICO: stops after CLASSIFICA and returns to the requester (REQ-23).
- FORA_DO_PDM: CLASSIFICA → NORMALIZA → BUSCA SIMILARES (base + open requests) → DECIDE → FORA DO PDM →
  cadastrista "sem PDM" queue → minimum standard marked PDM PENDENTE → VALIDAÇÃO, or returned (REQ-24
  to REQ-27).
- FALTA INFORMAÇÃO and JÁ EXISTE return to the requester (ITERA).
- POSSÍVEL DUPLICATA → cadastrista → VALIDAÇÃO → DB + vector index.
- ITEM NOVO → VALIDAÇÃO → DB + vector index.
- External source unavailable in ENRIQUECE, or every source fails the acceptance checks (REQ-29): the
  attribute stays `não encontrado` and DECIDE runs with what it has.
- Index unavailable: the pipeline degrades and records the gap; it never outputs ITEM NOVO without a
  completed search (REQ-14).

- VALIDAÇÃO: code rules first, then cadastrista approval (REQ-17). Rejected proposed values return to
  `não encontrado`, with the rejection recorded.

Open points (not decided yet): the value of N for the FORA_DO_PDM counter (REQ-27); the contents of
the ENRIQUECE domain allowlist (REQ-29). The team diagram does not show the FORA DO PDM output or the
SERVICO return yet.

## Test Cases

- TC-1 (REQ-12): `valv esf 2 aisi 316 npt` → JÁ EXISTE with code `10293847` (or one of its duplicates),
  returned to the requester.
- TC-2 (REQ-11): hex bolt request without strength class → FALTA INFORMAÇÃO with a question about the
  class.
- TC-3 (REQ-8): `6206-2RSH` → ENRIQUECE adds inner Ø 30 mm and outer Ø 62 mm from the SKF catalogue,
  source visible, state `proposto, aguardando validação`.
- TC-4 (REQ-15): request M12×50 8.8 with base records M12×50 (no class) and M12×50 10.9 → never JÁ
  EXISTE against either record.
- TC-5 (REQ-10): `6206-2RSH` against base `6206-2Z` → not JÁ EXISTE (suffix is a decisive variant).
- TC-6 (REQ-16): answer to TC-2 re-enters as a complement; the original text is preserved.
- TC-7 (REQ-6): `preciso de 10 parafuso sextavado m16 x 60 galvanizado 8.8 din 933 pra peneira` →
  quantity and application are outside identity; `galvanizado` is flagged as ambiguous.
- TC-8 (REQ-5): no example retrieved from the reserved evaluation set.
- TC-9 (REQ-12, REQ-13): a match that holds only because a decisive attribute was enriched →
  POSSÍVEL DUPLICATA, never JÁ EXISTE.
- TC-10 (REQ-17): ITEM NOVO with an enriched value → code rules pass → the value stays `proposto`
  until the cadastrista approves; after approval it is `confirmado` with approver and date.
- TC-11 (REQ-22): `bucha excentrico britador conico ... flsmidth 1626003064` → PDM110, NCM by the
  equipment (8474.90.00), never FORA_DO_PDM.
- TC-12 (REQ-23): `licença de software de CAD por 12 meses` → SERVICO, returned to the requester, no
  item created.
- TC-13 (REQ-24, REQ-25): a laptop request → FORA DO PDM in the "sem PDM" queue, listing the other open
  laptop requests as similar items.
- TC-14 (REQ-26): a request between a class and FORA_DO_PDM with no clear class → FORA_DO_PDM.
- TC-15 (REQ-29): a value found only on a marketplace page, or on a page where the part number does not
  appear exactly → rejected; the attribute stays `não encontrado`.
- TC-16 (REQ-31): hex bolt with `DIN 933` and no class → geometric dimensions inferred from the
  standard; strength class → FALTA INFORMAÇÃO.
- TC-17 (REQ-32): a fictitious record (not among the last 15) whose code coincides with a real catalogue
  part → catalogue data not accepted.
- TC-18 (REQ-33): equivalent filters from two brands → link recorded, codes kept separate.
