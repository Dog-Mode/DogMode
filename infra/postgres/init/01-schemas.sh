#!/bin/sh
# One schema and one login role per service in the shared PostgreSQL instance (plan D1).
# Each role owns only its schema and has no privilege on the other one, which keeps
# "database per service" (rules/architecture.md): cadastro-service never reads busca and vice versa.
set -eu
: "${CADASTRO_DB_PASSWORD:?Configure CADASTRO_DB_PASSWORD (veja .env.example)}"
: "${BUSCA_DB_PASSWORD:?Configure BUSCA_DB_PASSWORD (veja .env.example)}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -v cadastro_pw="$CADASTRO_DB_PASSWORD" -v busca_pw="$BUSCA_DB_PASSWORD" <<'SQL'
REVOKE ALL ON SCHEMA public FROM PUBLIC;
CREATE ROLE cadastro_app LOGIN PASSWORD :'cadastro_pw';
CREATE ROLE busca_app LOGIN PASSWORD :'busca_pw';
CREATE SCHEMA cadastro AUTHORIZATION cadastro_app;
CREATE SCHEMA busca AUTHORIZATION busca_app;
ALTER ROLE cadastro_app SET search_path = cadastro;
ALTER ROLE busca_app SET search_path = busca;
-- pgvector for the busca-service index (Yuri), installed in its own schema.
CREATE EXTENSION IF NOT EXISTS vector SCHEMA busca;
SQL
