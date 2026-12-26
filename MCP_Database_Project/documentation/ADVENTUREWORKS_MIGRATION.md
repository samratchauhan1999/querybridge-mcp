# AdventureWorks 2022 — SQL Server to PostgreSQL Migration Guide

> **Rule:** Never attempt to import or restore `AdventureWorks2022.bak` directly into PostgreSQL. A `.bak` file is a proprietary Microsoft SQL Server binary backup (`TAPE` format) and **must** be restored into SQL Server first.

## Current status in this workspace
- File: [AdventureWorks2022.bak](../datasets/adventureworks/AdventureWorks2022.bak)
- Format: SQL Server 2022 OLTP binary backup (`header=b'TAPE'`), 200.12 MiB
- Environment note: Neither SQL Server (`sqlcmd`) nor Docker is currently installed in this local macOS environment.

## Step 1 — Restore in Microsoft SQL Server
On macOS (especially Apple Silicon), run SQL Server 2022 via Docker (`linux/amd64` emulation) or use a remote/cloud SQL Server instance:

```bash
docker run -d --name sqlserver-aw \
  --platform linux/amd64 \
  -e "ACCEPT_EULA=Y" \
  -e "MSSQL_SA_PASSWORD=<STRONG_LOCAL_PASSWORD>" \
  -p 1433:1433 \
  -v "$(pwd)/datasets/adventureworks:/var/opt/mssql/backup:ro" \
  mcr.microsoft.com/mssql/server:2022-latest
```

Inspect logical file names inside the backup first:

```sql
RESTORE FILELISTONLY
FROM DISK = '/var/opt/mssql/backup/AdventureWorks2022.bak';
```

Then restore (adjust logical names if `FILELISTONLY` reports different ones):

```sql
RESTORE DATABASE AdventureWorks2022
FROM DISK = '/var/opt/mssql/backup/AdventureWorks2022.bak'
WITH
  MOVE 'AdventureWorks2022' TO '/var/opt/mssql/data/AdventureWorks2022.mdf',
  MOVE 'AdventureWorks2022_log' TO '/var/opt/mssql/data/AdventureWorks2022_log.ldf',
  REPLACE;
```

## Step 2 — Extract schema & inventory before migration
Capture all schemas (`Sales`, `Person`, `Production`, `Purchasing`, `HumanResources`), tables, columns, SQL Server data types, primary keys, foreign keys, views, and exact row counts into a metadata report before migrating to PostgreSQL.

## Step 3 — Choose PostgreSQL migration method
Recommended approaches (keep raw SQL Server schema boundaries as `raw.aw_<schema>_<table>` or dedicated `aw_raw_*` schemas — agree naming before running):

1. **Automated bulk export + `COPY` (recommended for transparency & repeatability)**
   - Export each table from SQL Server to UTF-8 CSV (e.g., via Python `pyodbc`/`pymssql` or `bcp`), preserving exact source column names and types.
   - Generate PostgreSQL DDL with explicit type mapping (see below).
   - Load via `COPY ... FROM STDIN WITH (FORMAT csv, HEADER true)`.
   - Reconcile row counts between SQL Server and PostgreSQL.
2. **pgloader / ora2pg / AWS SCT**
   - Optional if you want automated FK/index translation; always verify generated types (`MONEY`, `UNIQUEIDENTIFIER`, `HIERARCHYID`, `XML`, `DATETIMEOFFSET`, `VARBINARY(MAX)`).
3. **Direct SQL Server adapter for QueryBridge MCP**
   - Because QueryBridge is designed to support multiple engines via adapters, you can also keep AdventureWorks in SQL Server directly to validate QueryBridge's SQL Server adapter alongside PostgreSQL.

## Key SQL Server → PostgreSQL type mapping cautions

| SQL Server type | Recommended PostgreSQL type | Caution |
|---|---|---|
| `MONEY` / `SMALLMONEY` | `NUMERIC(19,4)` / `NUMERIC(10,4)` | Avoid PostgreSQL `money` (locale-sensitive) |
| `UNIQUEIDENTIFIER` | `UUID` | Case formatting differs; compare normalized |
| `NVARCHAR(MAX)` / `VARCHAR(MAX)` | `TEXT` | Verify no embedded NUL (`\x00`) bytes |
| `BIT` | `BOOLEAN` | Export as `true`/`false` or `1`/`0` consistently |
| `DATETIME` / `DATETIME2` | `TIMESTAMP` | Preserve fractional seconds |
| `DATETIMEOFFSET` | `TIMESTAMPTZ` | Preserve offset |
| `XML` | `XML` or `TEXT` | `TEXT` is safer for initial `raw` load |
| `HIERARCHYID` | `TEXT` (raw) | Store `.ToString()` representation in `raw` |
| `GEOGRAPHY` / `GEOMETRY` | `TEXT` (WKT) or PostGIS `GEOGRAPHY` | Use WKT text if PostGIS is not installed |
| `VARBINARY(MAX)` | `BYTEA` | Encode carefully (e.g., hex) during CSV export |
| `TINYINT` | `SMALLINT` | PostgreSQL has no unsigned 1-byte integer |

## Step 4 — Validation after migration
- Compare per-table row counts (`SELECT COUNT(*)`) between SQL Server and PostgreSQL.
- Checksum or spot-check numeric totals (`Sales.SalesOrderHeader.TotalDue`, `Purchasing.PurchaseOrderHeader.TotalDue`).
- Register each migrated table in `metadata.dataset_registry` and `metadata.schema_versions`.
