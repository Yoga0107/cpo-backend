-- DB ownership: one role per domain, access limited to its own schema (Hard Rule 2).
-- Run once as a superuser. Passwords below are placeholders; use a secrets manager.
DO $$
DECLARE d text;
BEGIN
  FOREACH d IN ARRAY ARRAY['audit','identity','auth','rbac','module_registry'] LOOP
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'cpo_' || d) THEN
      EXECUTE format('CREATE ROLE %I LOGIN PASSWORD %L', 'cpo_' || d, 'change-me-' || d);
    END IF;
    EXECUTE format('CREATE SCHEMA IF NOT EXISTS %I AUTHORIZATION %I', d, 'cpo_' || d);
    EXECUTE format('REVOKE ALL ON SCHEMA %I FROM PUBLIC', d);
    EXECUTE format('GRANT USAGE, CREATE ON SCHEMA %I TO %I', d, 'cpo_' || d);
  END LOOP;
END $$;
-- TODO(decision): per-domain Alembic version tables so each extracted service migrates only its
-- own schema with its own role. Today migrations are one linear chain run by an owner role.
