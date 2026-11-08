\set ON_ERROR_STOP on
\getenv app_password USER_DB_PASSWORD
\getenv bootstrap_user PGUSER

SELECT current_setting('log_statement') = 'none'
   AND current_setting('log_min_duration_statement') = '-1'
   AND current_setting('log_min_error_statement') = 'panic'
   AND EXISTS (SELECT 1 FROM pg_stat_ssl WHERE pid = pg_backend_pid() AND ssl)
   AS configuration_safe
\gset
\if :configuration_safe
\else
  \echo 'Unsafe TLS or SQL logging configuration.'
  SELECT 1 / 0;
\endif

SELECT NOT EXISTS (
  SELECT 1 FROM pg_roles WHERE rolname IN ('gateway_owner', 'gateway_app')
    AND (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls
         OR rolinherit OR rolcanlogin <> (rolname = 'gateway_app'))
) AND NOT EXISTS (
  SELECT 1 FROM pg_auth_members m JOIN pg_roles r ON r.oid = m.member
  WHERE r.rolname IN ('gateway_owner', 'gateway_app')
) AND NOT EXISTS (
  SELECT 1 FROM pg_database WHERE datname = 'dogmode_users'
    AND pg_get_userbyid(datdba) <> 'gateway_owner'
) AS ownership_safe
\gset
\if :ownership_safe
\else
  \echo 'Unexpected existing ownership or role privileges.'
  SELECT 1 / 0;
\endif

SELECT 'CREATE ROLE gateway_owner NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gateway_owner')
\gexec
SELECT 'CREATE ROLE gateway_app LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gateway_app')
\gexec
SET password_encryption = 'scram-sha-256';
ALTER ROLE gateway_app PASSWORD :'app_password';
GRANT gateway_owner TO :"bootstrap_user" WITH INHERIT FALSE, SET TRUE;
SELECT 'CREATE DATABASE dogmode_users OWNER gateway_owner'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'dogmode_users')
\gexec
SET ROLE gateway_owner;
REVOKE ALL ON DATABASE dogmode_users FROM PUBLIC;
GRANT CONNECT ON DATABASE dogmode_users TO gateway_app;
GRANT CONNECT ON DATABASE dogmode_users TO :"bootstrap_user";
RESET ROLE;

\connect dogmode_users
BEGIN;
SET ROLE gateway_owner;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
\i /opt/bootstrap/migrations/001_application_users.sql
\i /opt/bootstrap/migrations/002_user_profile.sql
REVOKE ALL ON SCHEMA gateway FROM PUBLIC;
REVOKE ALL ON gateway.application_users FROM PUBLIC;
GRANT USAGE ON SCHEMA gateway TO gateway_app;
GRANT SELECT, INSERT ON gateway.application_users TO gateway_app;
GRANT UPDATE (last_seen_at, name, email) ON gateway.application_users TO gateway_app;
RESET ROLE;

SELECT pg_get_userbyid(c.relowner) = 'gateway_owner' AS table_owner_safe
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'gateway' AND c.relname = 'application_users'
\gset
\if :table_owner_safe
\else
  \echo 'Unexpected application table ownership.'
  SELECT 1 / 0;
\endif

COMMIT;
