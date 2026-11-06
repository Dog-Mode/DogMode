# CADASTRO pipeline

## Overview

The solution has three fronts: **CADASTRO**, **SANEAMENTO** and **ENRIQUECIMENTO**. They are not
independent: ENRIQUECIMENTO is a stage that runs inside CADASTRO and inside SANEAMENTO. This spec covers
**CADASTRO** only.

A requester (*solicitante*) sends a material request through the portal, by e-mail or in a spreadsheet.
A fixed, code-triggered pipeline classifies it, applies the family's PDM schema, extracts a structured
JSON, normalizes it, enriches missing data from external sources, retrieves similar materials from the
base index and decides between four outputs: **FALTA INFORMAÇÃO**, **JÁ EXISTE**, **POSSÍVEL DUPLICATA**
and **ITEM NOVO**. Approved items are written to the DB and the vector index, which feeds the next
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

- REQ-3 **CLASSIFICA** (AI): proposes the item family from the free text. The family selects the PDM.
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
- REQ-8 **ENRIQUECE** (AI + external sources): runs **only when data is missing**. It returns each
  value together with its source as a full evidence record. An enriched value is `proposto, aguardando
  validação`, never `confirmado`, and is resolved only at VALIDAÇÃO (REQ-17). A source describing a
  neighbouring variant is not used.
- REQ-9 **BUSCA SIMILARES** (semantic search on the base index): retrieves candidate materials from
  the vector index. Similarity finds candidates; it never proves identity.
- REQ-10 **DECIDE** (code): compares the request with each candidate attribute by attribute, using the
  decisive attributes of the PDM, and picks exactly one output (REQ-11 to REQ-14).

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

## Interface

Not defined yet. The owning service, the HTTP contract with the gateway (M1 ↔ M3), the stack and the
storage layout are pending team agreement; changing a contract is stop-and-ask. Logical data that moves
between stages:

| Stage | Input | Output |
|---|---|---|
| CLASSIFICA | request text + channel | proposed family |
| SCHEMA PDM | family | attribute schema (mandatory, decisive) |
| BUSCA EXEMPLOS | family, request text | example records |
| EXTRAI JSON | request text, schema, examples | attribute JSON with state and original text |
| NORMALIZA | attribute JSON | normalized values + transformation log |
| ENRIQUECE | attributes still missing | value + evidence record per attribute |
| BUSCA SIMILARES | normalized specification | candidate list |
| DECIDE | specification, candidates, schema | output + per-attribute comparison + question (when FALTA INFORMAÇÃO) |

## Behaviour

Happy path: intake → CLASSIFICA → SCHEMA PDM → BUSCA EXEMPLOS → EXTRAI JSON → NORMALIZA → ENRIQUECE
(if data is missing) → BUSCA SIMILARES → DECIDE → one of the four outputs → record (REQ-18).

- FALTA INFORMAÇÃO and JÁ EXISTE return to the requester (ITERA).
- POSSÍVEL DUPLICATA → cadastrista → VALIDAÇÃO → DB + vector index.
- ITEM NOVO → VALIDAÇÃO → DB + vector index.
- External source unavailable in ENRIQUECE: the attribute stays `não encontrado` and DECIDE runs with
  what it has.
- Index unavailable: the pipeline degrades and records the gap; it never outputs ITEM NOVO without a
  completed search (REQ-14).

- VALIDAÇÃO: code rules first, then cadastrista approval (REQ-17). Rejected proposed values return to
  `não encontrado`, with the rejection recorded.

Open points (from the diagram, not decided yet): where a request goes when the family is not
identified or has no PDM; which external sources ENRIQUECE reads.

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
