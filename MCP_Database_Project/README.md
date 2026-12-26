# MCP Database Project — Dataset Pack & PostgreSQL Readiness

This folder is the local dataset workspace and PostgreSQL preparation layer for **QueryBridge MCP**.

## Current Status

- **Raw datasets:** All 6 datasets (**19 files, 906.19 MiB**) are downloaded and verified under [datasets/](datasets/). See [DOWNLOAD_REPORT.txt](DOWNLOAD_REPORT.txt) and [DOWNLOAD_STATUS.txt](DOWNLOAD_STATUS.txt).
- **Profiling & documentation:** Completed read-only via DuckDB, PyArrow, and SHA-256 checksums.
- **PostgreSQL 19:** Installed locally at `/Library/PostgreSQL/19/` (and `pgAdmin 4.app`), ready to initialize and load via the scripts below.
- **AdventureWorks 2022:** `.bak` preserved untouched; requires Microsoft SQL Server to restore before migration (see [ADVENTUREWORKS_MIGRATION.md](documentation/ADVENTUREWORKS_MIGRATION.md)).

## Folder Layout

```text
MCP_Database_Project/
├── datasets/                          # Layer 1 (Raw files — DO NOT MODIFY)
│   ├── ecommerce_olist/               # 9 CSVs (1.55M rows total)
│   ├── hr_analytics/                  # 1 CSV (1,470 rows, UTF-8 BOM)
│   ├── financial_transactions/        # 1 CSV (6.36M rows, 471 MiB)
│   ├── customer_support/              # 5 versioned CSV snapshots (keep separate)
│   ├── adventureworks/                # AdventureWorks2022.bak (SQL Server backup)
│   └── nyc_taxi/                      # Jan 2025 Parquet (3.48M rows) + lookup CSV
├── profiling/
│   ├── profile_datasets.py            # Read-only profiler & SHA-256 generator
│   └── profile_summary.json           # Machine-readable baseline metrics
├── sql/
│   ├── 01_init_schemas.sql            # raw, staging, curated, metadata schemas & tables
│   ├── 02_raw_tables.sql              # Exact raw DDL (source column names preserved)
│   ├── 03_roles_and_security.sql      # querybridge_ingest (RW) & querybridge_mcp_ro (RO)
│   ├── 04_metadata_views.sql          # Read-only schema discovery views for MCP
│   └── 05_validation_queries.sql      # Post-load counts & PK/FK integrity checks
├── scripts/
│   ├── .env.example                   # Environment template (never commit .env)
│   ├── ingest_to_postgres.py          # Repeatable bulk COPY loader (CSV + Parquet)
│   └── validate_postgres.py           # Runs post-load SQL validation checks
├── documentation/
│   ├── DATA_INVENTORY.md
│   ├── DATA_PROFILING_REPORT.md
│   ├── DATA_QUALITY_RECOMMENDATIONS.md
│   ├── ER_DIAGRAM.md
│   ├── TYPE_MAPPING.md
│   ├── REFRESH_STRATEGY.md
│   ├── ADVENTUREWORKS_MIGRATION.md
│   ├── QUERYBRIDGE_MCP_PREP.md
│   └── data_dictionaries/
│       ├── olist.md
│       ├── hr_analytics.md
│       ├── financial_transactions.md
│       ├── customer_support.md
│       └── nyc_taxi.md
├── download_datasets.py
├── DATASET_SOURCES.md
├── DOWNLOAD_REPORT.txt
├── DOWNLOAD_STATUS.txt
└── README.md
```

## Quick Start — PostgreSQL Setup & Ingestion

### 1. Re-run profiling (read-only, optional)
```bash
python3 profiling/profile_datasets.py
```

### 2. Configure PostgreSQL database & roles
Make sure PostgreSQL 19 is running, then create the database (once):
```bash
/Library/PostgreSQL/19/bin/createdb querybridge_dev
```
Copy `scripts/.env.example` to `scripts/.env` and set your local connection values (do **not** commit `.env`).

Preview what will be loaded without touching PostgreSQL:
```bash
python3 scripts/ingest_to_postgres.py --dry-run
```

Initialize schemas, raw tables, roles, and metadata views, then bulk-load all CSV/Parquet datasets:
```bash
python3 scripts/ingest_to_postgres.py --init-db
```

Set passwords interactively for the two roles created by `03_roles_and_security.sql` (never hardcode passwords):
```bash
/Library/PostgreSQL/19/bin/psql -d querybridge_dev -c "ALTER ROLE querybridge_ingest WITH LOGIN;" -c "\password querybridge_ingest"
/Library/PostgreSQL/19/bin/psql -d querybridge_dev -c "ALTER ROLE querybridge_mcp_ro WITH LOGIN;" -c "\password querybridge_mcp_ro"
```

### 3. Validate loaded data
```bash
python3 scripts/validate_postgres.py
```

### 4. Incremental / selective runs
```bash
# Load a single dataset
python3 scripts/ingest_to_postgres.py --dataset ecommerce_olist

# Force reload even if SHA-256 checksum matches metadata.dataset_registry
python3 scripts/ingest_to_postgres.py --dataset hr_analytics --force-reload
```

## Downloading Datasets Again (Fresh Machine)

```bash
python3 download_datasets.py
python3 download_datasets.py --skip-large   # skips PaySim & AdventureWorks
```
Kaggle datasets require the `kaggle` CLI configured locally (`https://www.kaggle.com/docs/api`) or using Kaggle's public dataset download endpoint.

## Troubleshooting

- **`psql not found`:** Add `/Library/PostgreSQL/19/bin` to your `PATH` or set `PSQL_BIN=/Library/PostgreSQL/19/bin/psql` in `scripts/.env`.
- **`connection refused` / `no response`:** Start the PostgreSQL 19 service (via pgAdmin, System Settings / `launchctl`, or `pg_ctl`).
- **IBM HR first column fails on manual `COPY`:** `WA_Fn-UseC_-HR-Employee-Attrition.csv` has a UTF-8 BOM (`\xef\xbb\xbfAge`). `scripts/ingest_to_postgres.py` strips the BOM in-stream automatically without modifying the source file.
- **AdventureWorks `.bak`:** Do not pass it to `psql` or PostgreSQL. Restore it in SQL Server first using [ADVENTUREWORKS_MIGRATION.md](documentation/ADVENTUREWORKS_MIGRATION.md).
- **Secrets safety:** `.gitignore` ignores `datasets/*`, `kaggle.json`, and `.env*` (except `.env.example`).
