\set ON_ERROR_STOP on
SELECT current_user = 'gateway_app'
   AND EXISTS (SELECT 1 FROM pg_stat_ssl WHERE pid = pg_backend_pid() AND ssl)
   AND has_schema_privilege(current_user, 'gateway', 'USAGE')
   AND NOT has_schema_privilege(current_user, 'gateway', 'CREATE')
   AND has_table_privilege(current_user, 'gateway.application_users', 'SELECT')
   AND has_table_privilege(current_user, 'gateway.application_users', 'INSERT')
   AND has_column_privilege(current_user, 'gateway.application_users', 'last_seen_at', 'UPDATE')
   AND has_column_privilege(current_user, 'gateway.application_users', 'name', 'UPDATE')
   AND has_column_privilege(current_user, 'gateway.application_users', 'email', 'UPDATE')
   AND NOT has_column_privilege(current_user, 'gateway.application_users', 'cognito_subject', 'UPDATE')
   AND NOT has_table_privilege(current_user, 'gateway.application_users', 'DELETE')
   AND NOT has_database_privilege(current_user, current_database(), 'CREATE')
   AS runtime_safe
\gset
\if :runtime_safe
  \echo 'Verified scoped application role and encrypted connection.'
\else
  \echo 'Unexpected application privileges or unencrypted connection.'
  SELECT 1 / 0;
\endif
SELECT count(*) AS existing_application_users FROM gateway.application_users;
