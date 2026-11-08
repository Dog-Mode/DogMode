# Approved shared material files

Cadastro owns material identity, requests, evidence and the durable outbox. Saneamento owns reviewable
cleansing executions and the approved shared-base publication. Neither service writes original files.

The current manifest is `arquivos_sanitizados/vigente/vigente.json`. It references immutable
`versoes/<id>/base_materiais.csv` and `mapa_codigos.csv`, with SHA256 values. A single conditional
pointer write commits the version; consumers verify hashes before use. Human approval records the
trusted Cognito subject and timestamp. A stale job cannot replace a newer version.

The UTF-8 semicolon CSV preserves the original 15 columns and their order. Codes and references remain
strings. Stock and price stay with the surviving source record; totals are not inferred. Absorbed
codes remain reserved permanently and map to an active surviving code.

Each approved new Cadastro material includes a complete 15-column publication in its durable outbox.
The publisher creates `novos_cadastros/YYYY/MM/DD/<codigo>.json` conditionally, then marks delivery.
An identical retry succeeds; conflicting contents fail. Seed imports do not publish as new registrations.
Consolidation records the exact consumed object keys and hashes, including late deliveries regardless
of their timestamps. It rejects duplicate or absorbed codes and advances the same pointer with CAS.

Cadastro consumes approved versions through its own writer, preserves original descriptions and
records the approval, previous values and updated version in its event history. Material creation
synchronizes before revalidating identity. Retrieval ranks candidates; deterministic identity checks
and the human approval boundary remain mandatory.
