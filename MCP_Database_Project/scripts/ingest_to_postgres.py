#!/usr/bin/env python3
"""Repeatable, bulk-COPY PostgreSQL ingestion script for QueryBridge datasets.

Design guarantees:
- Never modifies or deletes original files under datasets/.
- Uses PostgreSQL COPY (via psql) for high-volume CSV loading.
- Converts Parquet to a temporary CSV via DuckDB (deleted automatically after load), then COPY.
- Strips a leading UTF-8 BOM in-stream only (e.g., IBM HR CSV) without touching the source file.
- Computes SHA-256 checksum & schema hash to prevent accidental duplicate imports and detect schema drift.
- Loads atomically inside a transaction so failures never destroy previously loaded valid data.
- Logs every attempt to metadata.ingestion_history and updates metadata.dataset_registry.

No hardcoded passwords: configure via environment variables or scripts/.env.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASETS_DIR = PROJECT_ROOT / "datasets"
SQL_DIR = PROJECT_ROOT / "sql"
PROFILE_JSON = PROJECT_ROOT / "profiling" / "profile_summary.json"
ENV_FILE = Path(__file__).resolve().parent / ".env"


@dataclass(frozen=True)
class LoadSpec:
    dataset_name: str
    relative_path: str
    target_table: str
    source_name: str
    source_version: str
    refresh_strategy: str
    file_format: str
    strip_utf8_bom: bool = False


LOAD_SPECS: list[LoadSpec] = [
    LoadSpec("ecommerce_olist", "datasets/ecommerce_olist/olist_orders_dataset.csv", "olist_orders", "Kaggle (olistbr/brazilian-ecommerce)", "snapshot", "versioned_snapshot", "csv"),
    LoadSpec("ecommerce_olist", "datasets/ecommerce_olist/olist_customers_dataset.csv", "olist_customers", "Kaggle (olistbr/brazilian-ecommerce)", "snapshot", "versioned_snapshot", "csv"),
    LoadSpec("ecommerce_olist", "datasets/ecommerce_olist/olist_products_dataset.csv", "olist_products", "Kaggle (olistbr/brazilian-ecommerce)", "snapshot", "versioned_snapshot", "csv"),
    LoadSpec("ecommerce_olist", "datasets/ecommerce_olist/olist_sellers_dataset.csv", "olist_sellers", "Kaggle (olistbr/brazilian-ecommerce)", "snapshot", "versioned_snapshot", "csv"),
    LoadSpec("ecommerce_olist", "datasets/ecommerce_olist/olist_order_items_dataset.csv", "olist_order_items", "Kaggle (olistbr/brazilian-ecommerce)", "snapshot", "versioned_snapshot", "csv"),
    LoadSpec("ecommerce_olist", "datasets/ecommerce_olist/olist_order_payments_dataset.csv", "olist_order_payments", "Kaggle (olistbr/brazilian-ecommerce)", "snapshot", "versioned_snapshot", "csv"),
    LoadSpec("ecommerce_olist", "datasets/ecommerce_olist/olist_order_reviews_dataset.csv", "olist_order_reviews", "Kaggle (olistbr/brazilian-ecommerce)", "snapshot", "versioned_snapshot", "csv"),
    LoadSpec("ecommerce_olist", "datasets/ecommerce_olist/olist_geolocation_dataset.csv", "olist_geolocation", "Kaggle (olistbr/brazilian-ecommerce)", "snapshot", "versioned_snapshot", "csv"),
    LoadSpec("ecommerce_olist", "datasets/ecommerce_olist/product_category_name_translation.csv", "olist_product_category_translation", "Kaggle (olistbr/brazilian-ecommerce)", "snapshot", "versioned_snapshot", "csv"),
    LoadSpec("hr_analytics", "datasets/hr_analytics/WA_Fn-UseC_-HR-Employee-Attrition.csv", "ibm_hr_attrition", "Kaggle (pavansubhasht/ibm-hr-analytics-attrition-dataset)", "snapshot", "versioned_snapshot", "csv", strip_utf8_bom=True),
    LoadSpec("financial_transactions", "datasets/financial_transactions/PS_20174392719_1491204439457_log.csv", "paysim_transactions", "Kaggle (ealaxi/paysim1)", "snapshot", "versioned_snapshot", "csv"),
    LoadSpec("customer_support", "datasets/customer_support/aa_dataset-tickets-multi-lang-5-2-50-version.csv", "support_tickets_v5", "Kaggle (tobiasbueck/multilingual-customer-support-tickets)", "v5_5_2_50", "separate_versioned_snapshots", "csv"),
    LoadSpec("customer_support", "datasets/customer_support/dataset-tickets-multi-lang-4-20k.csv", "support_tickets_v4", "Kaggle (tobiasbueck/multilingual-customer-support-tickets)", "v4_20k", "separate_versioned_snapshots", "csv"),
    LoadSpec("customer_support", "datasets/customer_support/dataset-tickets-multi-lang3-4k.csv", "support_tickets_v3", "Kaggle (tobiasbueck/multilingual-customer-support-tickets)", "v3_4k", "separate_versioned_snapshots", "csv"),
    LoadSpec("customer_support", "datasets/customer_support/dataset-tickets-german_normalized_50_5_2.csv", "support_tickets_de_norm_50_5_2", "Kaggle (tobiasbueck/multilingual-customer-support-tickets)", "german_norm_50_5_2", "separate_versioned_snapshots", "csv"),
    LoadSpec("customer_support", "datasets/customer_support/dataset-tickets-german_normalized.csv", "support_tickets_de_norm", "Kaggle (tobiasbueck/multilingual-customer-support-tickets)", "german_norm", "separate_versioned_snapshots", "csv"),
    LoadSpec("nyc_taxi", "datasets/nyc_taxi/taxi_zone_lookup.csv", "nyc_taxi_zones", "NYC TLC Trip Record Data (CloudFront)", "2025-01", "versioned_snapshot", "csv"),
    LoadSpec("nyc_taxi", "datasets/nyc_taxi/yellow_tripdata_2025-01.parquet", "nyc_taxi_trips", "NYC TLC Trip Record Data (CloudFront)", "2025-01", "monthly_file", "parquet"),
]


def load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def find_psql() -> str:
    env_bin = os.environ.get("PSQL_BIN")
    if env_bin and Path(env_bin).is_file():
        return env_bin
    on_path = shutil.which("psql")
    if on_path:
        return on_path
    for candidate in ("/Library/PostgreSQL/19/bin/psql", "/opt/homebrew/bin/psql"):
        if Path(candidate).is_file():
            return candidate
    raise FileNotFoundError("psql not found. Set PSQL_BIN in scripts/.env or add PostgreSQL bin/ to PATH.")


def sql_literal(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "'" + value.replace("'", "''") + "'"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run_psql(psql: str, sql: str | None = None, sql_file: Path | None = None, fetch: bool = False) -> str:
    cmd = [psql, "-v", "ON_ERROR_STOP=1", "-X", "-q"]
    if fetch:
        cmd.extend(["-t", "-A"])
    if sql_file is not None:
        cmd.extend(["-f", str(sql_file)])
        res = subprocess.run(cmd, text=True, capture_output=True, env=os.environ.copy())
    else:
        res = subprocess.run(cmd, input=sql, text=True, capture_output=True, env=os.environ.copy())
    if res.returncode != 0:
        raise RuntimeError(f"psql failed ({res.returncode}):\n{res.stderr.strip()}")
    return res.stdout.strip()


def load_schema_from_profile() -> dict[str, tuple[str, list[dict[str, str]]]]:
    if not PROFILE_JSON.is_file():
        return {}
    data = json.loads(PROFILE_JSON.read_text(encoding="utf-8"))
    out: dict[str, tuple[str, list[dict[str, str]]]] = {}
    for f in data["files"]:
        cols = [{"name": c["name"], "inferred_type": c["inferred_type"]} for c in f["columns"]]
        schema_hash = hashlib.sha256(json.dumps(cols, sort_keys=True).encode("utf-8")).hexdigest()
        out[f["relative_path"]] = (schema_hash, cols)
    return out


def stream_csv_to_copy(psql: str, target_table: str, csv_path: Path, strip_bom: bool, truncate_first: bool) -> int:
    """Execute transactional [TRUNCATE +] COPY FROM STDIN WITH (FORMAT csv, HEADER true)."""
    cmd = [psql, "-v", "ON_ERROR_STOP=1", "-X", "-1", "-q"]
    prefix_sql = f"TRUNCATE TABLE raw.{target_table};\n" if truncate_first else ""
    copy_sql = f"COPY raw.{target_table} FROM STDIN WITH (FORMAT csv, HEADER true);\n"

    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=os.environ.copy(),
    )
    assert proc.stdin is not None
    try:
        proc.stdin.write((prefix_sql + copy_sql).encode("utf-8"))
        with csv_path.open("rb") as fh:
            first_chunk = fh.read(1024 * 1024)
            if strip_bom and first_chunk.startswith(b"\xef\xbb\xbf"):
                first_chunk = first_chunk[3:]
            if first_chunk:
                proc.stdin.write(first_chunk)
            for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                proc.stdin.write(chunk)
        proc.stdin.close()
    except BrokenPipeError:
        try:
            proc.stdin.close()
        except Exception:
            pass
    stderr = proc.stderr.read() if proc.stderr is not None else b""
    if proc.stderr is not None:
        proc.stderr.close()
    if proc.stdout is not None:
        proc.stdout.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"COPY failed for raw.{target_table}: {stderr.decode('utf-8', errors='replace').strip()}")
    row_cnt = run_psql(psql, f"SELECT COUNT(*) FROM raw.{target_table};", fetch=True)
    return int(row_cnt)


def main() -> int:
    load_dotenv(ENV_FILE)
    parser = argparse.ArgumentParser(description="Bulk-load QueryBridge raw datasets into PostgreSQL.")
    parser.add_argument("--dry-run", action="store_true", help="Validate files and print plan without modifying PostgreSQL.")
    parser.add_argument("--init-db", action="store_true", help="Run sql/01..04 initialization scripts before loading.")
    parser.add_argument("--dataset", action="append", help="Limit to specific dataset_name(s). Repeatable.")
    parser.add_argument("--force-reload", action="store_true", help="Reload even if SHA-256 checksum was already ingested.")
    args = parser.parse_args()

    specs = LOAD_SPECS
    if args.dataset:
        wanted = set(args.dataset)
        specs = [s for s in specs if s.dataset_name in wanted]
        if not specs:
            print(f"No matching datasets for: {sorted(wanted)}", file=sys.stderr)
            return 2

    schema_map = load_schema_from_profile()

    if args.dry_run:
        print("=== DRY RUN (no database changes) ===")
        for spec in specs:
            path = PROJECT_ROOT / spec.relative_path
            if not path.is_file():
                print(f"[MISSING] {spec.relative_path}")
                continue
            digest = sha256_file(path)
            s_hash = schema_map.get(spec.relative_path, ("unknown", []))[0][:12]
            print(
                f"[PLAN] {spec.relative_path} -> raw.{spec.target_table} "
                f"| {path.stat().st_size:,} B | sha256={digest[:12]}… | schema={s_hash}… "
                f"| strategy={spec.refresh_strategy}"
            )
        return 0

    psql = find_psql()
    if args.init_db:
        for script_name in ("01_init_schemas.sql", "02_raw_tables.sql", "03_roles_and_security.sql", "04_metadata_views.sql"):
            sf = SQL_DIR / script_name
            print(f"[INIT] Running {sf.name} ...", flush=True)
            run_psql(psql, sql_file=sf)

    failures = 0
    for spec in specs:
        path = PROJECT_ROOT / spec.relative_path
        if not path.is_file() or path.stat().st_size == 0:
            print(f"[SKIP/MISSING] {spec.relative_path}", file=sys.stderr)
            failures += 1
            continue

        digest = sha256_file(path)
        size_bytes = path.stat().st_size
        downloaded_at = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat()
        schema_hash, cols_info = schema_map.get(spec.relative_path, ("unprofiled", []))
        schema_version = f"sha256:{schema_hash[:12]}" if schema_hash != "unprofiled" else "unprofiled"

        # Check idempotency: skip if identical checksum already succeeded
        already_loaded = run_psql(
            psql,
            (
                f"SELECT COUNT(*) FROM metadata.dataset_registry "
                f"WHERE target_schema='raw' AND target_table={sql_literal(spec.target_table)} "
                f"AND checksum={sql_literal(digest)} AND ingestion_status='success';"
            ),
            fetch=True,
        )
        if int(already_loaded) > 0 and not args.force_reload:
            print(f"[SKIP] raw.{spec.target_table} (unchanged sha256={digest[:12]}…)")
            run_psql(
                psql,
                f"INSERT INTO metadata.ingestion_history "
                f"(dataset_name, source_file, source_version, target_schema, target_table, checksum, schema_version, ingestion_mode, status, finished_at, duration_seconds) "
                f"VALUES ({sql_literal(spec.dataset_name)}, {sql_literal(path.name)}, {sql_literal(spec.source_version)}, 'raw', "
                f"{sql_literal(spec.target_table)}, {sql_literal(digest)}, {sql_literal(schema_version)}, 'reload_replace', 'skipped_unchanged', NOW(), 0);"
            )
            continue

        # Detect schema drift against latest recorded schema_version
        prev_hash = run_psql(
            psql,
            (
                f"SELECT schema_hash FROM metadata.schema_versions "
                f"WHERE target_schema='raw' AND target_table={sql_literal(spec.target_table)} "
                f"ORDER BY detected_at DESC LIMIT 1;"
            ),
            fetch=True,
        )
        if prev_hash and prev_hash != schema_hash:
            print(f"[WARN] Schema drift detected for raw.{spec.target_table}: {prev_hash[:12]} -> {schema_hash[:12]}", file=sys.stderr)

        mode = "append_partition" if spec.refresh_strategy == "monthly_file" and not args.force_reload and int(run_psql(psql, f"SELECT COUNT(*) FROM raw.{spec.target_table};", fetch=True)) > 0 else "reload_replace"
        truncate_first = mode == "reload_replace"
        run_id = run_psql(
            psql,
            f"INSERT INTO metadata.ingestion_history "
            f"(dataset_name, source_file, source_version, target_schema, target_table, checksum, schema_version, ingestion_mode, status) "
            f"VALUES ({sql_literal(spec.dataset_name)}, {sql_literal(path.name)}, {sql_literal(spec.source_version)}, 'raw', "
            f"{sql_literal(spec.target_table)}, {sql_literal(digest)}, {sql_literal(schema_version)}, {sql_literal(mode)}, 'started') RETURNING run_id;",
            fetch=True,
        )

        print(f"[LOAD] {spec.relative_path} -> raw.{spec.target_table} (mode={mode}) ...", flush=True)
        t0 = time.monotonic()
        try:
            if spec.file_format == "csv":
                loaded_rows = stream_csv_to_copy(psql, spec.target_table, path, spec.strip_utf8_bom, truncate_first)
            elif spec.file_format == "parquet":
                with tempfile.TemporaryDirectory(prefix="qb_parquet_") as tmpdir:
                    tmp_csv = Path(tmpdir) / f"{spec.target_table}.csv"
                    con = duckdb.connect()
                    src_escaped = str(path).replace("'", "''")
                    dst_escaped = str(tmp_csv).replace("'", "''")
                    con.execute(f"COPY (SELECT * FROM read_parquet('{src_escaped}')) TO '{dst_escaped}' (HEADER, DELIMITER ',')")
                    con.close()
                    loaded_rows = stream_csv_to_copy(psql, spec.target_table, tmp_csv, False, truncate_first)
            else:
                raise ValueError(f"Unsupported format: {spec.file_format}")

            dur = round(time.monotonic() - t0, 3)
            run_psql(
                psql,
                f"UPDATE metadata.ingestion_history SET status='success', loaded_row_count={loaded_rows}, "
                f"finished_at=NOW(), duration_seconds={dur} WHERE run_id={int(run_id)};\n"
                f"INSERT INTO metadata.dataset_registry "
                f"(dataset_name, source_name, source_file, source_version, target_schema, target_table, file_format, file_size_bytes, downloaded_at, checksum, record_count, schema_version, refresh_strategy, ingestion_status, ingestion_timestamp) "
                f"VALUES ({sql_literal(spec.dataset_name)}, {sql_literal(spec.source_name)}, {sql_literal(path.name)}, {sql_literal(spec.source_version)}, 'raw', {sql_literal(spec.target_table)}, {sql_literal(spec.file_format)}, {size_bytes}, {sql_literal(downloaded_at)}, {sql_literal(digest)}, {loaded_rows}, {sql_literal(schema_version)}, {sql_literal(spec.refresh_strategy)}, 'success', NOW()) "
                f"ON CONFLICT (target_schema, target_table, checksum) DO UPDATE SET "
                f"record_count=EXCLUDED.record_count, ingestion_status='success', ingestion_timestamp=NOW(), updated_at=NOW();\n"
                + (
                    f"INSERT INTO metadata.schema_versions (target_schema, target_table, schema_version, schema_hash, column_count, columns_json) "
                    f"VALUES ('raw', {sql_literal(spec.target_table)}, {sql_literal(schema_version)}, {sql_literal(schema_hash)}, {len(cols_info)}, {sql_literal(json.dumps(cols_info))}::jsonb) "
                    f"ON CONFLICT (target_schema, target_table, schema_hash) DO NOTHING;"
                    if cols_info else ""
                ),
            )
            print(f"[OK]   raw.{spec.target_table}: {loaded_rows:,} total rows in {dur:.2f}s", flush=True)
        except Exception as exc:
            dur = round(time.monotonic() - t0, 3)
            failures += 1
            print(f"[FAIL] raw.{spec.target_table}: {exc}", file=sys.stderr, flush=True)
            run_psql(
                psql,
                f"UPDATE metadata.ingestion_history SET status='failed', error_message={sql_literal(str(exc)[:2000])}, "
                f"finished_at=NOW(), duration_seconds={dur} WHERE run_id={int(run_id)};",
            )

    print("\nNote: AdventureWorks2022.bak is excluded (restore in SQL Server first; see documentation/ADVENTUREWORKS_MIGRATION.md).")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
