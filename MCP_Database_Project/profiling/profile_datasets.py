#!/usr/bin/env python3
"""Read-only dataset inventory, SHA-256 checksum, and DuckDB/PyArrow profiler.

Never modifies any file under datasets/. Writes JSON results to profiling/profile_summary.json.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
DATASETS_DIR = ROOT / "datasets"
OUT_JSON = Path(__file__).resolve().parent / "profile_summary.json"

DATASET_META = {
    "ecommerce_olist": {
        "source_name": "Kaggle (olistbr/brazilian-ecommerce)",
        "source_version": "snapshot",
        "refresh_strategy": "versioned_snapshot",
    },
    "hr_analytics": {
        "source_name": "Kaggle (pavansubhasht/ibm-hr-analytics-attrition-dataset)",
        "source_version": "snapshot",
        "refresh_strategy": "versioned_snapshot",
    },
    "financial_transactions": {
        "source_name": "Kaggle (ealaxi/paysim1)",
        "source_version": "snapshot",
        "refresh_strategy": "versioned_snapshot",
    },
    "customer_support": {
        "source_name": "Kaggle (tobiasbueck/multilingual-customer-support-tickets)",
        "source_version": "multi_snapshot",
        "refresh_strategy": "separate_versioned_snapshots",
    },
    "nyc_taxi": {
        "source_name": "NYC TLC Trip Record Data (CloudFront)",
        "source_version": "2025-01",
        "refresh_strategy": "monthly_file",
    },
    "adventureworks": {
        "source_name": "Microsoft sql-server-samples (AdventureWorks2022)",
        "source_version": "2022",
        "refresh_strategy": "versioned_backup_migration",
    },
}

SUPPORT_VERSION_MAP = {
    "aa_dataset-tickets-multi-lang-5-2-50-version.csv": "v5_5_2_50",
    "dataset-tickets-multi-lang-4-20k.csv": "v4_20k",
    "dataset-tickets-multi-lang3-4k.csv": "v3_4k",
    "dataset-tickets-german_normalized_50_5_2.csv": "german_norm_50_5_2",
    "dataset-tickets-german_normalized.csv": "german_norm",
}


def qident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_str(val: Any) -> str | None:
    if val is None:
        return None
    s = str(val)
    if len(s) > 120:
        return s[:117] + "..."
    return s


def profile_relation(con: duckdb.DuckDBPyConnection, view_name: str, is_csv_all_varchar: bool = False) -> dict[str, Any]:
    desc = con.execute(f"DESCRIBE {view_name}").fetchall()
    total_rows = con.execute(f"SELECT COUNT(*) FROM {view_name}").fetchone()[0]
    cols_quoted = ", ".join(qident(r[0]) for r in desc)

    # Exact duplicate row count (rows beyond the first occurrence of identical full-row tuple)
    dup_rows = con.execute(
        f"SELECT {total_rows} - COUNT(*) FROM (SELECT DISTINCT {cols_quoted} FROM {view_name})"
    ).fetchone()[0]

    # Single-pass aggregation across all columns
    exprs: list[str] = []
    col_meta: list[tuple[str, str, bool]] = []
    for idx, (col_name, col_type, *_) in enumerate(desc):
        qc = qident(col_name)
        is_text = col_type.upper() in ("VARCHAR", "TEXT", "STRING")
        col_meta.append((col_name, col_type, is_text))
        exprs.append(f"COUNT(*) - COUNT({qc}) AS nulls_{idx}")
        exprs.append(f"COUNT(DISTINCT {qc}) AS dist_{idx}")
        if is_text:
            exprs.append(f"SUM(CASE WHEN {qc} = '' THEN 1 ELSE 0 END) AS emp_{idx}")
            exprs.append(f"MIN(LENGTH({qc})) AS minl_{idx}")
            exprs.append(f"MAX(LENGTH({qc})) AS maxl_{idx}")
            exprs.append(f"MIN(CASE WHEN LENGTH({qc}) <= 40 THEN {qc} END) AS minv_{idx}")
            exprs.append(f"MAX(CASE WHEN LENGTH({qc}) <= 40 THEN {qc} END) AS maxv_{idx}")
        else:
            exprs.append(f"0 AS emp_{idx}")
            exprs.append(f"NULL AS minl_{idx}")
            exprs.append(f"NULL AS maxl_{idx}")
            exprs.append(f"MIN({qc}) AS minv_{idx}")
            exprs.append(f"MAX({qc}) AS maxv_{idx}")

    row = con.execute(f"SELECT {', '.join(exprs)} FROM {view_name}").fetchone()
    stride = 7

    columns: list[dict[str, Any]] = []
    for idx, (col_name, col_type, is_text) in enumerate(col_meta):
        qc = qident(col_name)
        base = idx * stride
        nulls, distinct_cnt, empties, min_len, max_len, min_val, max_val = row[base:base + stride]
        if is_text and (max_len is not None and max_len > 40):
            min_val, max_val = None, None

        samples_rows = con.execute(
            f"SELECT DISTINCT {qc} FROM (SELECT {qc} FROM {view_name} WHERE {qc} IS NOT NULL LIMIT 50) LIMIT 3"
        ).fetchall()
        samples = [safe_str(r[0]) for r in samples_rows]

        columns.append({
            "name": col_name,
            "inferred_type": col_type,
            "null_count": int(nulls or 0),
            "null_pct": round((int(nulls or 0) / total_rows * 100), 4) if total_rows else 0.0,
            "empty_string_count": int(empties or 0),
            "distinct_count": int(distinct_cnt or 0),
            "min": safe_str(min_val),
            "max": safe_str(max_val),
            "min_length": int(min_len) if min_len is not None else None,
            "max_length": int(max_len) if max_len is not None else None,
            "sample_values": samples,
        })

    return {
        "row_count": int(total_rows),
        "column_count": len(desc),
        "exact_duplicate_rows": int(dup_rows),
        "columns": columns,
    }


def check_pk(con: duckdb.DuckDBPyConnection, view: str, cols: list[str]) -> dict[str, Any]:
    total = con.execute(f"SELECT COUNT(*) FROM {view}").fetchone()[0]
    qc = ", ".join(qident(c) for c in cols)
    null_cond = " OR ".join(f"{qident(c)} IS NULL" for c in cols)
    null_rows = con.execute(f"SELECT COUNT(*) FROM {view} WHERE {null_cond}").fetchone()[0]
    distinct_cnt = con.execute(f"SELECT COUNT(*) FROM (SELECT DISTINCT {qc} FROM {view})").fetchone()[0]
    return {
        "table": view,
        "columns": cols,
        "total_rows": int(total),
        "distinct_key_count": int(distinct_cnt),
        "null_key_rows": int(null_rows),
        "duplicate_key_rows": int(total - distinct_cnt),
        "is_valid_pk": (null_rows == 0 and distinct_cnt == total),
    }


def check_fk(
    con: duckdb.DuckDBPyConnection,
    child_view: str,
    child_col: str,
    parent_view: str,
    parent_col: str,
) -> dict[str, Any]:
    qc = qident(child_col)
    qp = qident(parent_col)
    non_null_child = con.execute(f"SELECT COUNT(*) FROM {child_view} WHERE {qc} IS NOT NULL").fetchone()[0]
    null_child = con.execute(f"SELECT COUNT(*) FROM {child_view} WHERE {qc} IS NULL").fetchone()[0]
    orphans = con.execute(
        f"SELECT COUNT(*) FROM {child_view} c "
        f"WHERE c.{qc} IS NOT NULL AND NOT EXISTS ("
        f"  SELECT 1 FROM {parent_view} p WHERE p.{qp} = c.{qc}"
        f")"
    ).fetchone()[0]
    return {
        "child": f"{child_view}.{child_col}",
        "parent": f"{parent_view}.{parent_col}",
        "child_non_null_rows": int(non_null_child),
        "child_null_rows": int(null_child),
        "orphan_rows": int(orphans),
        "is_valid_fk": orphans == 0,
    }


def main() -> None:
    con = duckdb.connect()
    con.execute("PRAGMA threads=4")

    summary: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "datasets_root": str(DATASETS_DIR),
        "files": [],
        "primary_key_checks": [],
        "foreign_key_checks": [],
        "domain_checks": {},
        "support_schema_comparison": {},
    }

    registered_views: dict[str, str] = {}

    for folder in sorted(p for p in DATASETS_DIR.iterdir() if p.is_dir()):
        ds_name = folder.name
        meta = DATASET_META.get(ds_name, {})
        for path in sorted(folder.iterdir()):
            if path.name in (".gitkeep", ".DS_Store") or not path.is_file():
                continue

            print(f"Profiling {ds_name}/{path.name} ...", flush=True)
            stat = path.stat()
            entry: dict[str, Any] = {
                "dataset_name": ds_name,
                "filename": path.name,
                "relative_path": str(path.relative_to(ROOT)),
                "file_format": path.suffix.lstrip(".").lower(),
                "size_bytes": stat.st_size,
                "size_mib": round(stat.st_size / (1024 * 1024), 4),
                "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                "sha256": sha256_file(path),
                "source_name": meta.get("source_name"),
                "source_version": SUPPORT_VERSION_MAP.get(path.name, meta.get("source_version")),
                "refresh_strategy": meta.get("refresh_strategy"),
            }

            if path.suffix.lower() == ".csv":
                vname = f"v_{ds_name}_{path.stem}".replace("-", "_").replace(".", "_").lower()
                # Force standard CSV read with auto typing (and generous sample size)
                sql_path = str(path).replace("'", "''")
                con.execute(
                    f"CREATE OR REPLACE TEMP TABLE {qident(vname)} AS "
                    f"SELECT * FROM read_csv_auto('{sql_path}', sample_size=200000, null_padding=false)"
                )
                registered_views[f"{ds_name}/{path.name}"] = vname
                entry.update(profile_relation(con, qident(vname)))

            elif path.suffix.lower() == ".parquet":
                vname = f"v_{ds_name}_{path.stem}".replace("-", "_").replace(".", "_").lower()
                sql_path = str(path).replace("'", "''")
                con.execute(f"CREATE OR REPLACE TEMP TABLE {qident(vname)} AS SELECT * FROM read_parquet('{sql_path}')")
                registered_views[f"{ds_name}/{path.name}"] = vname
                pf = pq.ParquetFile(path)
                entry["parquet_num_row_groups"] = pf.metadata.num_row_groups
                entry["parquet_schema"] = [
                    {"name": f.name, "arrow_type": str(f.type), "nullable": f.nullable}
                    for f in pf.schema_arrow
                ]
                entry.update(profile_relation(con, qident(vname)))

            elif path.suffix.lower() == ".bak":
                with path.open("rb") as fh:
                    magic = fh.read(4)
                entry["row_count"] = None
                entry["column_count"] = None
                entry["exact_duplicate_rows"] = None
                entry["columns"] = []
                entry["notes"] = (
                    f"SQL Server binary backup (header={magic!r}). "
                    "Must be restored in Microsoft SQL Server before schema/row profiling."
                )

            summary["files"].append(entry)

    # Candidate PK checks
    pk_candidates = [
        ("v_ecommerce_olist_olist_orders_dataset", ["order_id"]),
        ("v_ecommerce_olist_olist_customers_dataset", ["customer_id"]),
        ("v_ecommerce_olist_olist_customers_dataset", ["customer_unique_id"]),
        ("v_ecommerce_olist_olist_products_dataset", ["product_id"]),
        ("v_ecommerce_olist_olist_sellers_dataset", ["seller_id"]),
        ("v_ecommerce_olist_olist_order_items_dataset", ["order_id", "order_item_id"]),
        ("v_ecommerce_olist_olist_order_payments_dataset", ["order_id", "payment_sequential"]),
        ("v_ecommerce_olist_olist_order_reviews_dataset", ["review_id"]),
        ("v_ecommerce_olist_olist_order_reviews_dataset", ["review_id", "order_id"]),
        ("v_ecommerce_olist_product_category_name_translation", ["product_category_name"]),
        ("v_ecommerce_olist_olist_geolocation_dataset", ["geolocation_zip_code_prefix"]),
        ("v_hr_analytics_wa_fn_usec__hr_employee_attrition", ["EmployeeNumber"]),
        ("v_nyc_taxi_taxi_zone_lookup", ["LocationID"]),
    ]
    for view, cols in pk_candidates:
        try:
            summary["primary_key_checks"].append(check_pk(con, view, cols))
        except Exception as exc:
            summary["primary_key_checks"].append({"table": view, "columns": cols, "error": str(exc)})

    # Candidate FK checks
    fk_candidates = [
        ("v_ecommerce_olist_olist_orders_dataset", "customer_id", "v_ecommerce_olist_olist_customers_dataset", "customer_id"),
        ("v_ecommerce_olist_olist_order_items_dataset", "order_id", "v_ecommerce_olist_olist_orders_dataset", "order_id"),
        ("v_ecommerce_olist_olist_order_items_dataset", "product_id", "v_ecommerce_olist_olist_products_dataset", "product_id"),
        ("v_ecommerce_olist_olist_order_items_dataset", "seller_id", "v_ecommerce_olist_olist_sellers_dataset", "seller_id"),
        ("v_ecommerce_olist_olist_order_payments_dataset", "order_id", "v_ecommerce_olist_olist_orders_dataset", "order_id"),
        ("v_ecommerce_olist_olist_order_reviews_dataset", "order_id", "v_ecommerce_olist_olist_orders_dataset", "order_id"),
        ("v_ecommerce_olist_olist_products_dataset", "product_category_name", "v_ecommerce_olist_product_category_name_translation", "product_category_name"),
        ("v_ecommerce_olist_olist_customers_dataset", "customer_zip_code_prefix", "v_ecommerce_olist_olist_geolocation_dataset", "geolocation_zip_code_prefix"),
        ("v_ecommerce_olist_olist_sellers_dataset", "seller_zip_code_prefix", "v_ecommerce_olist_olist_geolocation_dataset", "geolocation_zip_code_prefix"),
        ("v_nyc_taxi_yellow_tripdata_2025_01", "PULocationID", "v_nyc_taxi_taxi_zone_lookup", "LocationID"),
        ("v_nyc_taxi_yellow_tripdata_2025_01", "DOLocationID", "v_nyc_taxi_taxi_zone_lookup", "LocationID"),
    ]
    for cv, cc, pv, pc in fk_candidates:
        try:
            summary["foreign_key_checks"].append(check_fk(con, cv, cc, pv, pc))
        except Exception as exc:
            summary["foreign_key_checks"].append({"child": f"{cv}.{cc}", "parent": f"{pv}.{pc}", "error": str(exc)})

    # Domain-specific quality & anomaly observations (read-only)
    domain_checks: dict[str, Any] = {}

    # Olist checks
    domain_checks["olist"] = {
        "order_status_distribution": dict(
            con.execute("SELECT order_status, COUNT(*) FROM v_ecommerce_olist_olist_orders_dataset GROUP BY 1 ORDER BY 2 DESC").fetchall()
        ),
        "orders_delivered_before_purchase": int(
            con.execute("SELECT COUNT(*) FROM v_ecommerce_olist_olist_orders_dataset WHERE order_delivered_customer_date < order_purchase_timestamp").fetchone()[0]
        ),
        "zero_or_negative_item_price": int(
            con.execute("SELECT COUNT(*) FROM v_ecommerce_olist_olist_order_items_dataset WHERE price <= 0").fetchone()[0]
        ),
        "zero_or_negative_freight": int(
            con.execute("SELECT COUNT(*) FROM v_ecommerce_olist_olist_order_items_dataset WHERE freight_value < 0").fetchone()[0]
        ),
        "zero_payment_value": int(
            con.execute("SELECT COUNT(*) FROM v_ecommerce_olist_olist_order_payments_dataset WHERE payment_value <= 0").fetchone()[0]
        ),
        "payment_types": dict(
            con.execute("SELECT payment_type, COUNT(*) FROM v_ecommerce_olist_olist_order_payments_dataset GROUP BY 1 ORDER BY 2 DESC").fetchall()
        ),
        "review_score_distribution": dict(
            con.execute("SELECT CAST(review_score AS VARCHAR), COUNT(*) FROM v_ecommerce_olist_olist_order_reviews_dataset GROUP BY 1 ORDER BY 1").fetchall()
        ),
        "products_missing_category": int(
            con.execute("SELECT COUNT(*) FROM v_ecommerce_olist_olist_products_dataset WHERE product_category_name IS NULL").fetchone()[0]
        ),
        "untranslated_categories": [
            r[0] for r in con.execute(
                "SELECT DISTINCT p.product_category_name "
                "FROM v_ecommerce_olist_olist_products_dataset p "
                "LEFT JOIN v_ecommerce_olist_product_category_name_translation t "
                "  ON p.product_category_name = t.product_category_name "
                "WHERE p.product_category_name IS NOT NULL AND t.product_category_name IS NULL "
                "ORDER BY 1"
            ).fetchall()
        ],
        "zip_prefix_leading_zero_max_digits": {
            "customers": con.execute("SELECT MIN(LENGTH(CAST(customer_zip_code_prefix AS VARCHAR))), MAX(LENGTH(CAST(customer_zip_code_prefix AS VARCHAR))) FROM v_ecommerce_olist_olist_customers_dataset").fetchone(),
            "geolocation": con.execute("SELECT MIN(LENGTH(CAST(geolocation_zip_code_prefix AS VARCHAR))), MAX(LENGTH(CAST(geolocation_zip_code_prefix AS VARCHAR))) FROM v_ecommerce_olist_olist_geolocation_dataset").fetchone(),
        },
        "order_date_range": [
            str(x) for x in con.execute("SELECT MIN(order_purchase_timestamp), MAX(order_purchase_timestamp) FROM v_ecommerce_olist_olist_orders_dataset").fetchone()
        ],
    }

    # HR checks
    domain_checks["hr_analytics"] = {
        "attrition_distribution": dict(
            con.execute("SELECT Attrition, COUNT(*) FROM v_hr_analytics_wa_fn_usec__hr_employee_attrition GROUP BY 1").fetchall()
        ),
        "constant_columns": [
            c["name"] for c in next(f for f in summary["files"] if f["dataset_name"] == "hr_analytics")["columns"]
            if c["distinct_count"] == 1
        ],
        "department_distribution": dict(
            con.execute("SELECT Department, COUNT(*) FROM v_hr_analytics_wa_fn_usec__hr_employee_attrition GROUP BY 1 ORDER BY 2 DESC").fetchall()
        ),
    }

    # PaySim checks
    domain_checks["paysim"] = {
        "step_range": [int(x) for x in con.execute("SELECT MIN(step), MAX(step) FROM v_financial_transactions_ps_20174392719_1491204439457_log").fetchone()],
        "type_distribution": [
            {"type": r[0], "count": int(r[1]), "is_fraud": int(r[2]), "is_flagged_fraud": int(r[3])}
            for r in con.execute(
                "SELECT type, COUNT(*), SUM(isFraud), SUM(isFlaggedFraud) "
                "FROM v_financial_transactions_ps_20174392719_1491204439457_log "
                "GROUP BY 1 ORDER BY 2 DESC"
            ).fetchall()
        ],
        "zero_amount_rows": int(con.execute("SELECT COUNT(*) FROM v_financial_transactions_ps_20174392719_1491204439457_log WHERE amount = 0").fetchone()[0]),
        "negative_amount_rows": int(con.execute("SELECT COUNT(*) FROM v_financial_transactions_ps_20174392719_1491204439457_log WHERE amount < 0").fetchone()[0]),
        "orig_balance_mismatch_rows": int(con.execute("SELECT COUNT(*) FROM v_financial_transactions_ps_20174392719_1491204439457_log WHERE ABS((oldbalanceOrg - amount) - newbalanceOrig) > 0.01").fetchone()[0]),
        "dest_balance_mismatch_rows": int(con.execute("SELECT COUNT(*) FROM v_financial_transactions_ps_20174392719_1491204439457_log WHERE ABS((oldbalanceDest + amount) - newbalanceDest) > 0.01").fetchone()[0]),
        "amount_max_decimal_places": int(con.execute(
            "SELECT MAX(LENGTH(SPLIT_PART(CAST(amount AS VARCHAR), '.', 2))) "
            "FROM v_financial_transactions_ps_20174392719_1491204439457_log WHERE CONTAINS(CAST(amount AS VARCHAR), '.')"
        ).fetchone()[0] or 0),
        "unique_nameOrig": int(con.execute("SELECT COUNT(DISTINCT nameOrig) FROM v_financial_transactions_ps_20174392719_1491204439457_log").fetchone()[0]),
        "unique_nameDest": int(con.execute("SELECT COUNT(DISTINCT nameDest) FROM v_financial_transactions_ps_20174392719_1491204439457_log").fetchone()[0]),
    }

    # NYC Taxi checks
    domain_checks["nyc_taxi"] = {
        "pickup_outside_jan_2025": int(con.execute(
            "SELECT COUNT(*) FROM v_nyc_taxi_yellow_tripdata_2025_01 "
            "WHERE tpep_pickup_datetime < TIMESTAMP '2025-01-01' OR tpep_pickup_datetime >= TIMESTAMP '2025-02-01'"
        ).fetchone()[0]),
        "dropoff_outside_jan_2025": int(con.execute(
            "SELECT COUNT(*) FROM v_nyc_taxi_yellow_tripdata_2025_01 "
            "WHERE tpep_dropoff_datetime < TIMESTAMP '2025-01-01' OR tpep_dropoff_datetime >= TIMESTAMP '2025-02-01'"
        ).fetchone()[0]),
        "pickup_before_dropoff_violations": int(con.execute(
            "SELECT COUNT(*) FROM v_nyc_taxi_yellow_tripdata_2025_01 "
            "WHERE tpep_dropoff_datetime < tpep_pickup_datetime"
        ).fetchone()[0]),
        "negative_fare_amount": int(con.execute("SELECT COUNT(*) FROM v_nyc_taxi_yellow_tripdata_2025_01 WHERE fare_amount < 0").fetchone()[0]),
        "negative_total_amount": int(con.execute("SELECT COUNT(*) FROM v_nyc_taxi_yellow_tripdata_2025_01 WHERE total_amount < 0").fetchone()[0]),
        "zero_trip_distance": int(con.execute("SELECT COUNT(*) FROM v_nyc_taxi_yellow_tripdata_2025_01 WHERE trip_distance = 0").fetchone()[0]),
        "negative_trip_distance": int(con.execute("SELECT COUNT(*) FROM v_nyc_taxi_yellow_tripdata_2025_01 WHERE trip_distance < 0").fetchone()[0]),
        "zero_passenger_count": int(con.execute("SELECT COUNT(*) FROM v_nyc_taxi_yellow_tripdata_2025_01 WHERE passenger_count = 0").fetchone()[0]),
        "payment_type_distribution": {
            str(r[0]): int(r[1])
            for r in con.execute("SELECT payment_type, COUNT(*) FROM v_nyc_taxi_yellow_tripdata_2025_01 GROUP BY 1 ORDER BY 2 DESC").fetchall()
        },
        "pickup_date_range": [
            str(x) for x in con.execute("SELECT MIN(tpep_pickup_datetime), MAX(tpep_pickup_datetime) FROM v_nyc_taxi_yellow_tripdata_2025_01").fetchone()
        ],
        "dropoff_date_range": [
            str(x) for x in con.execute("SELECT MIN(tpep_dropoff_datetime), MAX(tpep_dropoff_datetime) FROM v_nyc_taxi_yellow_tripdata_2025_01").fetchone()
        ],
    }

    # Customer Support schema comparison & language/priority breakdowns
    support_files = [f for f in summary["files"] if f["dataset_name"] == "customer_support"]
    all_cols = sorted({c["name"] for f in support_files for c in f["columns"]})
    common_cols = sorted(set.intersection(*({c["name"] for c in f["columns"]} for f in support_files)))
    per_file_cols = {}
    per_file_lang = {}
    per_file_priority = {}
    for f in support_files:
        vname = registered_views[f"customer_support/{f['filename']}"]
        cols = [c["name"] for c in f["columns"]]
        per_file_cols[f["filename"]] = {
            "version_label": f["source_version"],
            "columns": cols,
            "unique_to_this_or_subset": sorted(set(cols) - set(common_cols)),
        }
        per_file_lang[f["filename"]] = dict(
            con.execute(f"SELECT COALESCE(language, '<NULL>'), COUNT(*) FROM {qident(vname)} GROUP BY 1 ORDER BY 2 DESC").fetchall()
        )
        per_file_priority[f["filename"]] = dict(
            con.execute(f"SELECT COALESCE(priority, '<NULL>'), COUNT(*) FROM {qident(vname)} GROUP BY 1 ORDER BY 2 DESC").fetchall()
        )

    summary["support_schema_comparison"] = {
        "common_columns_all_versions": common_cols,
        "union_of_all_columns": all_cols,
        "per_file_columns": per_file_cols,
        "language_distributions": per_file_lang,
        "priority_distributions": per_file_priority,
    }
    summary["domain_checks"] = domain_checks

    OUT_JSON.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(f"\nWrote profiling summary to {OUT_JSON} ({OUT_JSON.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
