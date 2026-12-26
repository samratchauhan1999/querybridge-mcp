-- =============================================================================
-- QueryBridge - MCP Schema & Metadata Discovery Views
-- =============================================================================
-- Provides a stable, read-only introspection surface for the future MCP server.
-- =============================================================================

CREATE OR REPLACE VIEW metadata.v_tables AS
SELECT
    n.nspname AS schema_name,
    c.relname AS table_name,
    CASE c.relkind
        WHEN 'r' THEN 'table'
        WHEN 'p' THEN 'partitioned_table'
        WHEN 'v' THEN 'view'
        WHEN 'm' THEN 'materialized_view'
        ELSE c.relkind::text
    END AS object_type,
    GREATEST(c.reltuples::bigint, 0) AS estimated_row_count,
    pg_total_relation_size(c.oid) AS total_size_bytes,
    obj_description(c.oid, 'pg_class') AS description
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname IN ('raw', 'staging', 'curated', 'metadata')
  AND c.relkind IN ('r', 'p', 'v', 'm')
ORDER BY n.nspname, c.relname;

CREATE OR REPLACE VIEW metadata.v_columns AS
SELECT
    c.table_schema AS schema_name,
    c.table_name,
    c.ordinal_position,
    c.column_name,
    c.data_type,
    c.udt_name,
    c.numeric_precision,
    c.numeric_scale,
    c.is_nullable,
    col_description(
        (quote_ident(c.table_schema) || '.' || quote_ident(c.table_name))::regclass,
        c.ordinal_position
    ) AS description
FROM information_schema.columns c
WHERE c.table_schema IN ('raw', 'staging', 'curated', 'metadata')
ORDER BY c.table_schema, c.table_name, c.ordinal_position;

CREATE OR REPLACE VIEW metadata.v_foreign_keys AS
SELECT
    tc.table_schema AS child_schema,
    tc.table_name AS child_table,
    kcu.column_name AS child_column,
    ccu.table_schema AS parent_schema,
    ccu.table_name AS parent_table,
    ccu.column_name AS parent_column,
    tc.constraint_name
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
  ON tc.constraint_name = kcu.constraint_name
 AND tc.table_schema = kcu.table_schema
JOIN information_schema.constraint_column_usage ccu
  ON ccu.constraint_name = tc.constraint_name
 AND ccu.table_schema = tc.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY'
  AND tc.table_schema IN ('raw', 'staging', 'curated')
ORDER BY child_schema, child_table, child_column;

CREATE OR REPLACE VIEW metadata.v_dataset_status AS
SELECT DISTINCT ON (target_schema, target_table)
    dataset_name,
    source_name,
    source_file,
    source_version,
    target_schema,
    target_table,
    file_format,
    file_size_bytes,
    checksum,
    record_count,
    schema_version,
    refresh_strategy,
    ingestion_status,
    ingestion_timestamp
FROM metadata.dataset_registry
ORDER BY target_schema, target_table, COALESCE(ingestion_timestamp, updated_at) DESC;

GRANT SELECT ON metadata.v_tables, metadata.v_columns, metadata.v_foreign_keys, metadata.v_dataset_status
    TO querybridge_mcp_ro;
