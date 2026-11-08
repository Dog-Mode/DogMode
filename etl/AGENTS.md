# etl-materiais

Shared data-preparation tool for Hackathon VX · Desafio 01, not a microservice. Domain rules and the
problem briefing live in the root `AGENTS.md`; this file covers only `etl/`.

## Ownership

Shared: anyone on the team can change it through a PR. The SQLite is a seed, not a shared database
(`rules/architecture.md`): each service imports only the tables it owns into its own store, and none reads
the file at runtime. A schema change needs agreement from the owners of the services that import the
affected tables.

The materials domain is split by the approved plan (`docs/planos/pipeline-cadastro.md`, D1):
`cadastro-service` (Miqueias) owns materials, requests, PDM and decisions, and imports the seed tables
below into its own schema; `worker-service` (Yuri) builds its index from the cadastro-service outbox
events, not from this file. Gateway and Auth import none. The canonical normalization and class
heuristic live in `cadastro-service` (D9, D18): `normalize.py` re-exports `cadastro.normaliza.texto`
and `pdm.py` delegates the class proposal to `cadastro.normaliza.classe`, so the seed and the service
never diverge. Change them in the service, not here.
The vector index is derived, not a source of confirmed attributes. No service reads the ETL SQLite at runtime.

## Responsibility

Read the three challenge spreadsheets, normalize them safely (original always preserved, every
change logged with its rule), propose a PDM class per material, raise defect flags, and load it all
into one SQLite file. It never decides identity, never picks a final NCM, and never converts packaging
units. Spec: `.claude/specs/etl_materiais.md`.

## Stack

Python ≥ 3.11 · uv · pandas + openpyxl · SQLite (stdlib) · `cadastro-service` as an editable path
dependency (`../services/cadastro-service`, needs the submodule checked out).

## Layout

| Path | Role |
|---|---|
| `src/etl_materiais/extract.py` | Reads the workbooks as text, adds `fonte_arquivo/aba/linha`, hashes inputs |
| `src/etl_materiais/normalize.py` | Re-exports the canonical normalizers of the cadastro-service |
| `src/etl_materiais/pdm.py` | Tidy PDM tables; class proposal and search text from the cadastro-service |
| `src/etl_materiais/transform.py` | Materials and requests: normalized rows, transformation log, flags |
| `src/etl_materiais/load.py` | Atomic SQLite write (temp file + rename) |
| `src/etl_materiais/cli.py` | `etl-materiais` entry point |
| `scripts/verify_spec.py` | Spec cases (pure functions + output DB checks) |

## Commands

```bash
git submodule update --init services/cadastro-service   # from the repo root, once
uv sync
uv run etl-materiais --input-dir <dir with the 3 xlsx>   # writes data/processed/materiais.sqlite
uv run python scripts/verify_spec.py                       # 25 spec cases, exit 1 on failure
```

Input accepts the original challenge filenames `01_base_materiais.xlsx`, `02_pedidos_cadastro.xlsx`
and `03_padrao_cadastro_PDM.xlsx`, or the legacy names `base_materiais.xlsx`,
`pedidos_cadastro.xlsx` and `padrao_cadastro.xlsx`. Providing both names for one workbook fails as
ambiguous. Source filenames and hashes retain the actual input names; originals need no renaming.

Input spreadsheets and outputs are gitignored (`data/`, `*.sqlite`). There is no test framework,
linter or CI yet; `verify_spec.py` is the only automated check.

## Contract exposed (SQLite)

| Table | Content | Imported by |
|---|---|---|
| `etl_execucao` | run id, timestamps, SHA-256 per input file | `cadastro-service` |
| `raw_material` | material source rows verbatim + source location | `cadastro-service` |
| `raw_pedido` | request source rows verbatim + source location | `cadastro-service` |
| `pdm_classe`, `pdm_atributo`, `pdm_ncm`, `pdm_unidade`, `pdm_grupo`, `pdm_substantivo`, `pdm_regra` | PDM, join-friendly | `cadastro-service` |
| `material` | normalized fields, `texto_busca`, `id_pdm_proposto` + `classe_regra` + `classe_estado`, `substituto_indicado` | `cadastro-service` |
| `pedido`, `pedido_anexo_campo` | normalized request text; attachment key/value pairs (original kept) | `cadastro-service` |
| `transformacao` | every normalization: `entidade`, `chave`, original, normalized, rule | `cadastro-service` |
| `flag` | defects: `entidade`, `chave`, `tipo`, `severidade` (ALTA/MEDIA/INFO), `detalhe` | `cadastro-service` |

The target workflow is documented in ../services/worker-service/docs/target-pipeline.md. ETL remains
preparation: batch cleansing produces reviewable proposals, not automatic consolidation. Preserve source
identity for real-record enrichment eligibility; never infer it from row order after transformation.

Yuri builds the RAG index in the `worker-service` from cadastro-service events and applicable source
documents. This ownership assignment changes no SQLite schema or import implementation. Preserve entity discriminators and
source provenance when importing transformations and defect flags.

Flag types: `NCM_AUSENTE`, `NCM_FORMATO_INVALIDO`, `NCM_FORMATO_NAO_PADRAO`, `NCM_INCOMPATIVEL_CLASSE`,
`UNIDADE_AUSENTE`, `UNIDADE_EMBALAGEM_SEM_FATOR`, `UNIDADE_FORA_PDM`, `UNIDADE_DIVERGENTE_CLASSE`,
`CLASSE_NAO_IDENTIFICADA`, `GRUPO_DIVERGENTE_CLASSE`, `DESCRICAO_CURTA_TRUNCADA`,
`MARCADO_NAO_UTILIZAR`, `SUBSTITUTO_INEXISTENTE`, `SUBSTITUTO_INATIVO`, `ANEXO_NAO_INTERPRETADO`.

The class is always *proposed*: keyword heuristics find candidates, they do not prove identity.
