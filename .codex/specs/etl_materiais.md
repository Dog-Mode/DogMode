# ETL de materiais

## Overview

The `etl-materiais` service (`services/etl-materiais/`) extracts the three challenge spreadsheets
(`base_materiais.xlsx`, `padrao_cadastro.xlsx`, `pedidos_cadastro.xlsx`), applies safe normalization,
classifies each material into a PDM class, raises defect flags, and loads everything into one SQLite
file that the future matching engine reads. Originals are never overwritten: every transformed value
keeps its original and a logged rule.

Delivered in two slices:

- **Slice 1 (this change):** extract, raw load, PDM load, text/NCM/unit normalization, PDM class
  proposal, defect flags, request attachments parsed into key/value pairs, run metadata.
- **Slice 2 (next):** attribute extraction (state + evidence per attribute) for fasteners
  (PDM001–003), ball valves (PDM040), deep-groove ball bearings (PDM020) and filters (PDM100).

Out of scope: matching / the CADASTRO decision (see `cadastro_pipeline.md`), UI, lookup against the official
NCM table (not provided; NCM validity is checked only for format and class compatibility), any write
back to the source spreadsheets.

## Requirements

- REQ-1 Input files are read from a directory passed on the command line (`--input-dir`); the data
  is never committed to git.
- REQ-2 Every raw row is loaded verbatim (all columns as text) with its source location: file,
  sheet, Excel row number.
- REQ-3 Each run records start/end time and the SHA-256 of every input file, so any output can be
  traced to the exact inputs.
- REQ-4 Normalization never overwrites the original. Each change that alters a value is logged as
  `(entity, key, field, original, normalized, rule)`.
- REQ-5 Text normalization: uppercase, strip accents and cedilla, collapse whitespace. Punctuation
  (hyphens, slashes, commas, dots) is preserved, since `1,25`, `1/2` and `6206-2RSH` are significant.
- REQ-6 Manufacturer references are only trimmed and uppercased; no character is removed.
- REQ-7 NCM is canonicalized to `0000.00.00` only when the source holds exactly 8 digits; anything
  else is kept and flagged as invalid.
- REQ-8 Unit normalization maps only pure spellings of the same unit (`PCA`, `PÇ`, `UN` → `PC`;
  `PAR` → `PR`; `MT`, `MTS` → `M`; `LT` → `L`). Packaging units (`CX`, `CT`, `JG`, `RL`, `BR`, `GL`,
  `BD`) are never converted: there is no registered factor, so they are flagged.
- REQ-9 A PDM class is **proposed** (never confirmed) from the normalized long description by
  expanding known abbreviations and matching the class noun and qualifier. The rule that matched is
  recorded. No match leaves the class null with a flag.
- REQ-10 Defect flags per material: NCM missing, NCM not 8 digits, NCM non-standard format, NCM
  incompatible with the proposed class, unit not in PDM, packaging unit without factor, unit
  different from the class standard unit, commodity group different from the class group, class not
  identified, short description truncated at 40 chars.
- REQ-11 NCM checks never propose a final NCM; the flag lists the class's expected NCM candidates for
  the tax team.
- REQ-12 Request attachments are parsed into ordered key/value pairs (`FICHA TECNICA`: `Key: value`
  lines; `CATALOGO FORNECEDOR`: pipe-separated fields), keeping the original text.
- REQ-13 The load replaces the output file atomically (write to a temp file, then rename), so a failed
  run never leaves a half-written database.
- REQ-14 (found in the data) Descriptions prefixed `NAO UTILIZAR - USAR COD <code> -` are legacy
  consolidations: the prefix is ignored for classification, the substitute is stored in
  `substituto_indicado`, and flags are raised when the marked item is still ATIVO or the substitute
  is missing or inactive.
- REQ-15 Abbreviations that are ambiguous mid-text (`PCA` = peca as a unit, PORCA as a leading noun;
  `T`, `RET`, `COR`, `CURVA`, `JOELHO`, `CONDUTOR`) expand only in noun position.
- REQ-16 When only a bare noun matched and a sibling class with the same noun belongs to the record's
  commodity group (bare `LUVA` in EPI01: pipe fitting vs safety glove), no class is proposed and the
  flag lists both candidates.

## Interface

CLI:

```
uv run etl-materiais --input-dir <dir with the 3 xlsx> [--output data/processed/materiais.sqlite]
```

SQLite tables:

| Table | Content |
|---|---|
| `etl_execucao` | run id, timestamps, input file hashes |
| `raw_material`, `raw_pedido` | source rows verbatim + `fonte_arquivo`, `fonte_aba`, `fonte_linha` |
| `pdm_classe`, `pdm_atributo`, `pdm_ncm`, `pdm_unidade`, `pdm_grupo`, `pdm_substantivo`, `pdm_regra` | PDM sheets, normalized for joins |
| `material` | one row per code: normalized fields + proposed class + rule |
| `pedido` | one row per request: normalized text |
| `pedido_anexo_campo` | parsed attachment fields |
| `transformacao` | normalization log (REQ-4) |
| `flag` | defect flags: entity, key, type, severity, detail |

## Behaviour

Extract → load raw + PDM → normalize materials and requests → classify → flag → write all tables in
one SQLite transaction to a temp file → rename over the output.

## Test Cases

Verified by running the pipeline on the real files plus `scripts/verify_spec.py` (24 cases; no test
framework exists in the repo yet; adding one needs the team's approval):

- `73181500`, `7318.1500` → `7318.15.00`, logged; `7318.15.00` → no log entry.
- `PÇ` → `PC` logged; `CX` stays `CX` with the packaging flag.
- `6206-2RSH` reference unchanged.
- `PARAF. SEXT ...` → PDM001; `PARAFUSO SEXTAVADO INTERNO ...` → PDM002; `ROLETE ...` is not PDM020.
- Nut with NCM `7318.15.00` → incompatible-NCM flag listing `7318.16.00`.
- Row counts: 23,554 materials, 520 requests.

## Risks (grilled)

- Class proposal by keyword can misclassify; it is stored as *proposed* with its rule and never feeds
  identity on its own (slice 2 and matching require attributes).
- `UN` → `PC` assumes "unit" means "piece"; logged as a rule so it can be reverted per item.
- Input files are not trusted to keep headers: missing expected columns abort the run with a clear log.
- Full run must stay interactive (< 1 min) on ~24k rows; pandas + SQLite is enough.
