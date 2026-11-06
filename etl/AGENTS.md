# etl-materiais

Shared data-preparation tool for Hackathon VX · Desafio 01, not a microservice. Domain rules and the
problem briefing live in the root `AGENTS.md`; this file covers only `etl/`.

## Ownership

Shared: anyone on the team can change it through a PR. The SQLite is a seed, not a shared database
(`rules/architecture.md`): each service imports only the tables it owns into its own store, and none reads
the file at runtime. A schema change needs agreement from the owners of the services that import the
affected tables.

The agreed team responsibilities live in the root `AGENTS.md`. Miqueias and Yuri (M3) coordinate
database and agent work. The service importing each table and the placement of shared normalization
are still undecided; `normalize.py` remains the ETL's normalization implementation.

## Responsibility

Read the three challenge spreadsheets, normalize them safely (original always preserved, every
change logged with its rule), propose a PDM class per material, raise defect flags, and load it all
into one SQLite file. It never decides identity, never picks a final NCM, and never converts packaging
units. Spec: `.claude/specs/etl_materiais.md`.

## Stack

Python ≥ 3.11 · uv · pandas + openpyxl · SQLite (stdlib).

## Layout

| Path | Role |
|---|---|
| `src/etl_materiais/extract.py` | Reads the workbooks as text, adds `fonte_arquivo/aba/linha`, hashes inputs |
| `src/etl_materiais/normalize.py` | Pure normalizers (text, reference, NCM, unit) returning `(value, rule)` |
| `src/etl_materiais/pdm.py` | Tidy PDM tables, search text with abbreviation expansion, class proposal |
| `src/etl_materiais/transform.py` | Materials and requests: normalized rows, transformation log, flags |
| `src/etl_materiais/load.py` | Atomic SQLite write (temp file + rename) |
| `src/etl_materiais/cli.py` | `etl-materiais` entry point |
| `scripts/verify_spec.py` | Spec cases (pure functions + output DB checks) |

## Commands

```bash
uv sync
uv run etl-materiais --input-dir <dir with the 3 xlsx>   # writes data/processed/materiais.sqlite
uv run python scripts/verify_spec.py                       # 24 spec cases, exit 1 on failure
```

Input spreadsheets and outputs are gitignored (`data/`, `*.sqlite`). There is no test framework,
linter or CI yet; `verify_spec.py` is the only automated check.

## Contract exposed (SQLite)

| Table | Content |
|---|---|
| `etl_execucao` | run id, timestamps, SHA-256 per input file |
| `raw_material` | material source rows verbatim + source location |
| `raw_pedido` | request source rows verbatim + source location |
| `pdm_classe`, `pdm_atributo`, `pdm_ncm`, `pdm_unidade`, `pdm_grupo`, `pdm_substantivo`, `pdm_regra` | PDM, join-friendly |
| `material` | normalized fields, `texto_busca`, `id_pdm_proposto` + `classe_regra` + `classe_estado`, `substituto_indicado` |
| `pedido`, `pedido_anexo_campo` | normalized request text; attachment key/value pairs (original kept) |
| `transformacao` | every normalization: `entidade`, `chave`, original, normalized, rule |
| `flag` | defects: `entidade`, `chave`, `tipo`, `severidade` (ALTA/MEDIA/INFO), `detalhe` |

Import ownership is TBD for every table. Define it with M3 and the affected service owners before
implementing loaders, preserving provenance and the `MATERIAL`/`PEDIDO` distinction in transformation
and defect records. This does not change the SQLite schema or authorize runtime access to the seed.

Flag types: `NCM_AUSENTE`, `NCM_FORMATO_INVALIDO`, `NCM_FORMATO_NAO_PADRAO`, `NCM_INCOMPATIVEL_CLASSE`,
`UNIDADE_AUSENTE`, `UNIDADE_EMBALAGEM_SEM_FATOR`, `UNIDADE_FORA_PDM`, `UNIDADE_DIVERGENTE_CLASSE`,
`CLASSE_NAO_IDENTIFICADA`, `GRUPO_DIVERGENTE_CLASSE`, `DESCRICAO_CURTA_TRUNCADA`,
`MARCADO_NAO_UTILIZAR`, `SUBSTITUTO_INEXISTENTE`, `SUBSTITUTO_INATIVO`, `ANEXO_NAO_INTERPRETADO`.

The class is always *proposed*: keyword heuristics find candidates, they do not prove identity.
