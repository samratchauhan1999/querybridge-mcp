-- =============================================================================
-- QueryBridge - PostgreSQL Schema Initialization & Metadata Registry
-- =============================================================================
-- Target database: querybridge_dev (create manually if it does not exist:
--   createdb querybridge_dev
-- )
-- Safe to rerun (idempotent). Does NOT modify or drop existing data.
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS curated;
CREATE SCHEMA IF NOT EXISTS metadata;

COMMENT ON SCHEMA raw IS
    'Layer 1: Unmodified source datasets preserving original filenames, versions, and column names.';
COMMENT ON SCHEMA staging IS
    'Layer 2: Validation, type-checking, and reconciliation area. Must not silently alter raw data.';
COMMENT ON SCHEMA curated IS
    'Layer 3: Business-ready, approved transformations, standardized names, and unified views/tables.';
COMMENT ON SCHEMA metadata IS
    'Operational registry tracking dataset provenance, checksums, schema versions, and ingestion runs.';

-- -----------------------------------------------------------------------------
-- metadata.dataset_registry
-- Tracks the canonical state of every registered source file / version.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS metadata.dataset_registry (
    registry_id          BIGSERIAL PRIMARY KEY,
    dataset_name         TEXT        NOT NULL,
    source_name          TEXT        NOT NULL,
    source_file          TEXT        NOT NULL,
    source_version       TEXT        NOT NULL,
    target_schema        TEXT        NOT NULL DEFAULT 'raw',
    target_table         TEXT        NOT NULL,
    file_format          TEXT        NOT NULL,
    file_size_bytes      BIGINT,
    downloaded_at        TIMESTAMPTZ,
    checksum             TEXT        NOT NULL,
    checksum_algorithm   TEXT        NOT NULL DEFAULT 'sha256',
    record_count         BIGINT,
    schema_version       TEXT        NOT NULL,
    refresh_strategy     TEXT        NOT NULL,
    ingestion_status     TEXT        NOT NULL CHECK (
        ingestion_status IN ('pending', 'in_progress', 'success', 'failed', 'skipped_unchanged')
    ),
    ingestion_timestamp  TIMESTAMPTZ,
    notes                TEXT,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (target_schema, target_table, checksum)
);

CREATE INDEX IF NOT EXISTS idx_dataset_registry_lookup
    ON metadata.dataset_registry (dataset_name, source_version, target_table);

COMMENT ON TABLE metadata.dataset_registry IS
    'Canonical registry of source dataset files, checksums, schema versions, and latest ingestion status.';

-- -----------------------------------------------------------------------------
-- metadata.ingestion_history
-- Append-only audit log of every ingestion or refresh attempt.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS metadata.ingestion_history (
    run_id               BIGSERIAL PRIMARY KEY,
    dataset_name         TEXT        NOT NULL,
    source_file          TEXT        NOT NULL,
    source_version       TEXT        NOT NULL,
    target_schema        TEXT        NOT NULL DEFAULT 'raw',
    target_table         TEXT        NOT NULL,
    checksum             TEXT        NOT NULL,
    schema_version       TEXT,
    ingestion_mode       TEXT        NOT NULL CHECK (
        ingestion_mode IN ('initial_load', 'reload_replace', 'append_partition', 'dry_run')
    ),
    status               TEXT        NOT NULL CHECK (
        status IN ('started', 'success', 'failed', 'skipped_unchanged')
    ),
    source_row_count     BIGINT,
    loaded_row_count     BIGINT,
    started_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at          TIMESTAMPTZ,
    duration_seconds     NUMERIC(12, 3),
    error_message        TEXT,
    executed_by          TEXT        NOT NULL DEFAULT CURRENT_USER
);

CREATE INDEX IF NOT EXISTS idx_ingestion_history_table_time
    ON metadata.ingestion_history (target_schema, target_table, started_at DESC);

COMMENT ON TABLE metadata.ingestion_history IS
    'Append-only history of every dataset load, skip, or failure for auditability and rollback review.';

-- -----------------------------------------------------------------------------
-- metadata.schema_versions
-- Detects schema drift across snapshots by hashing ordered (column, type) specs.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS metadata.schema_versions (
    schema_version_id    BIGSERIAL PRIMARY KEY,
    target_schema        TEXT        NOT NULL,
    target_table         TEXT        NOT NULL,
    schema_version       TEXT        NOT NULL,
    schema_hash          TEXT        NOT NULL,
    column_count         INTEGER     NOT NULL,
    columns_json         JSONB       NOT NULL,
    detected_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    notes                TEXT,
    UNIQUE (target_schema, target_table, schema_hash)
);

COMMENT ON TABLE metadata.schema_versions IS
    'Observed source/target column definitions over time, used to detect schema changes prior to ingestion.';
