-- =============================================================================
-- QueryBridge - Roles, Least-Privilege Grants, and Runtime Guardrails
-- =============================================================================
-- SECURITY: Never hardcode passwords in source control.
-- Create login passwords interactively after running this script, e.g.:
--   psql -d querybridge_dev -c "\password querybridge_ingest"
--   psql -d querybridge_dev -c "\password querybridge_mcp_ro"
-- =============================================================================

-- 1. Ingestion role (read/write to raw, staging, curated, metadata; NO superuser)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'querybridge_ingest') THEN
        CREATE ROLE querybridge_ingest NOLOGIN;
    END IF;
END
$$;

-- 2. MCP runtime role (strictly read-only, bounded statement timeout & idle timeout)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'querybridge_mcp_ro') THEN
        CREATE ROLE querybridge_mcp_ro NOLOGIN;
    END IF;
END
$$;

-- Revoke broad public defaults on querybridge_dev schemas
REVOKE ALL ON SCHEMA raw, staging, curated, metadata FROM PUBLIC;

-- Database connect access (adjust DB name if changed from querybridge_dev)
GRANT CONNECT ON DATABASE querybridge_dev TO querybridge_ingest, querybridge_mcp_ro;

-- Ingestion role permissions
GRANT USAGE, CREATE ON SCHEMA raw, staging, curated, metadata TO querybridge_ingest;
GRANT SELECT, INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA raw, staging, curated, metadata TO querybridge_ingest;
GRANT USAGE, SELECT, UPDATE ON ALL SEQUENCES IN SCHEMA raw, staging, curated, metadata TO querybridge_ingest;

ALTER DEFAULT PRIVILEGES FOR ROLE querybridge_ingest IN SCHEMA raw, staging, curated, metadata
    GRANT SELECT, INSERT, UPDATE, DELETE, TRUNCATE ON TABLES TO querybridge_ingest;
ALTER DEFAULT PRIVILEGES FOR ROLE querybridge_ingest IN SCHEMA raw, staging, curated, metadata
    GRANT USAGE, SELECT, UPDATE ON SEQUENCES TO querybridge_ingest;

-- MCP read-only role permissions
-- Note: Grants SELECT on raw, curated, and metadata (not staging unless explicitly approved).
GRANT USAGE ON SCHEMA raw, curated, metadata TO querybridge_mcp_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA raw, curated, metadata TO querybridge_mcp_ro;

-- Ensure future tables created by querybridge_ingest are readable by MCP runtime
ALTER DEFAULT PRIVILEGES FOR ROLE querybridge_ingest IN SCHEMA raw, curated, metadata
    GRANT SELECT ON TABLES TO querybridge_mcp_ro;

-- Guardrails for MCP runtime sessions (enforced when logging in as querybridge_mcp_ro)
ALTER ROLE querybridge_mcp_ro SET default_transaction_read_only = on;
ALTER ROLE querybridge_mcp_ro SET statement_timeout = '15s';
ALTER ROLE querybridge_mcp_ro SET idle_in_transaction_session_timeout = '30s';
ALTER ROLE querybridge_mcp_ro SET lock_timeout = '5s';
ALTER ROLE querybridge_mcp_ro SET search_path = 'curated, raw, metadata';

-- To enable logins locally without committing secrets:
--   ALTER ROLE querybridge_ingest WITH LOGIN;
--   \password querybridge_ingest
--   ALTER ROLE querybridge_mcp_ro WITH LOGIN;
--   \password querybridge_mcp_ro
