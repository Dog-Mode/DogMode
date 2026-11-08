#!/bin/sh
set -eu
: "${PGHOST:?}" "${PGUSER:?}" "${PGPASSWORD:?}" "${USER_DB_PASSWORD:?}"
export PGSSLMODE=verify-full PGSSLROOTCERT=/opt/rds-ca-bundle.pem PGCONNECT_TIMEOUT=10
export PGDATABASE=postgres
psql -Xq --set=ON_ERROR_STOP=1 --file=/opt/bootstrap/bootstrap.sql
PGUSER=gateway_app PGPASSWORD="$USER_DB_PASSWORD" PGDATABASE=dogmode_users \
  psql -Xq --set=ON_ERROR_STOP=1 --file=/opt/bootstrap/verify.sql
