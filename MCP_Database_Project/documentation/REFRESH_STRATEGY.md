# Dataset Refresh, Versioning, and Ingestion Strategy

## 1. Two distinct refresh operations

| Operation | What changed | Example | Action |
|---|---|---|---|
| **Source dataset refresh** | Provider released a new file or snapshot | NYC Taxi `2025-02.parquet` arrives, or a new Olist release | Download into `datasets/` keeping old version untouched; compute SHA-256; run profiler; check schema drift |
| **Database refresh** | Reloading/updating PostgreSQL from local source files | Rebuilding `querybridge_dev` or adding a newly downloaded monthly file | Run `scripts/ingest_to_postgres.py` (checks checksum + schema version + transactional swap) |

## 2. Dataset-specific refresh strategy

| Dataset | Strategy | Target table pattern | Notes |
|---|---|---|---|
| **Olist** | Versioned snapshot | `raw.olist_*` | Static public snapshot; replace atomically inside a transaction on reload |
| **IBM HR** | Versioned snapshot | `raw.ibm_hr_attrition` | Small snapshot; safe atomic reload |
| **PaySim** | Versioned snapshot | `raw.paysim_transactions` | 6.36M rows; use `COPY` only, validate checksum before truncating/reloading |
| **Customer Support** | Separate versioned snapshots | `raw.support_tickets_v5`, `v4`, `v3`, `german_norm*` | **Never merge** versions in `raw`; track each file independently |
| **NYC Yellow Taxi** | Monthly file-based | `raw.nyc_taxi_trips` + `raw.nyc_taxi_zones` | Append new month only if checksum not already ingested; track `source_file` / `source_version` (`YYYY-MM`) |
| **AdventureWorks 2022** | Versioned backup & migration | `raw.aw_*` (or separate schema) | Restore `.bak` in SQL Server first, then export & load versioned snapshot |

## 3. Metadata tracking tables

All tracking lives in the `metadata` schema (created by [01_init_schemas.sql](../sql/01_init_schemas.sql)):
- `metadata.dataset_registry`: latest status, checksum (`sha256`), source version, record count, schema version.
- `metadata.ingestion_history`: append-only audit log of every `initial_load`, `reload_replace`, `append_partition`, or `dry_run`.
- `metadata.schema_versions`: SHA-256 hash of ordered `(column_name, data_type)` definitions to catch schema drift before loading.

## 4. Safety & idempotency guarantees

1. **Pre-load validation**: Verify file exists, is non-empty, matches expected format, and compute SHA-256 checksum before touching PostgreSQL.
2. **No duplicate imports**: If `(target_schema, target_table, checksum)` already has `ingestion_status = 'success'`, the loader skips the file (`skipped_unchanged`) unless `--force-reload` is explicitly passed.
3. **Schema-drift detection**: Before loading, the loader hashes the source column list and types and compares against `metadata.schema_versions`. Unexpected column additions/removals/renames are flagged and logged.
4. **Atomic failure protection**: Loads run inside a database transaction (or stage into a temporary/swap table inside the same transaction). If `COPY` or validation fails, the transaction rolls back so the previously valid dataset remains intact.
5. **No invented incremental logic**: Static snapshot datasets are replaced as full snapshots — never guessed upsert keys.

## 5. Standard refresh runbook

```bash
# 1. Re-run read-only profiler after adding or updating files in datasets/
python3 profiling/profile_datasets.py

# 2. Preview what would load (dry run, no DB writes)
python3 scripts/ingest_to_postgres.py --dry-run

# 3. Load only new / changed datasets into PostgreSQL raw schema
python3 scripts/ingest_to_postgres.py

# 4. Validate PostgreSQL row counts and data integrity against profile_summary.json
python3 scripts/validate_postgres.py
```

## 6. Retaining previous versions
When a provider publishes a new snapshot of a static dataset and you need historical comparison:
- Store the new file alongside the old one (or in a versioned subfolder such as `datasets/<name>/<version>/`).
- Do **not** overwrite the original downloaded file.
- Register the new snapshot with a distinct `source_version` in `metadata.dataset_registry`.
