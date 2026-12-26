"""Live integration & security tests against PostgreSQL querybridge_dev (read-only role).

Reads credentials from ../MCP_Database_Project/scripts/.env (never printed).
"""
from __future__ import annotations

import asyncio
import os
from pathlib import Path

import pytest
from pydantic import SecretStr

from querybridge.config import Settings
from querybridge.errors import ErrorCode, QueryBridgeError
from querybridge.server import build_container, create_server

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DB_ENV_FILE = REPO_ROOT / "MCP_Database_Project" / "scripts" / ".env"


def _read_ro_settings() -> Settings | None:
    pw = os.environ.get("QUERYBRIDGE_DB_PASSWORD")
    if not pw and DB_ENV_FILE.is_file():
        for line in DB_ENV_FILE.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s.startswith("MCP_PGPASSWORD="):
                pw = s.split("=", 1)[1].strip()
                break
    if not pw:
        return None
    return Settings(
        db_host="127.0.0.1",
        db_port=5432,
        db_name="querybridge_dev",
        db_user="querybridge_mcp_ro",
        db_password=SecretStr(pw),
        allowed_schemas=("raw", "metadata"),
        query_timeout_seconds=15,
        max_rows=5000,
        max_result_bytes=2 * 1024 * 1024,
    )


@pytest.fixture(scope="module")
def container():
    cfg = _read_ro_settings()
    if cfg is None:
        pytest.skip("No read-only PostgreSQL password available.")
    c = build_container(cfg)
    yield c
    c.adapter.close()


@pytest.mark.integration
def test_discovery_and_overview(container) -> None:
    schemas = container.discovery.list_schemas()
    names = [s["schema_name"] for s in schemas["schemas"]]
    assert names == ["metadata", "raw"]

    raw_tables = container.discovery.list_tables("raw")
    assert len(raw_tables["objects"]) == 18

    ov = container.discovery.get_database_overview()
    assert ov["database_name"] == "querybridge_dev"
    assert ov["read_only_mode"] == "on"
    assert len(ov["dataset_freshness"]) == 18

    # pg_catalog constraint inspection works even as non-owner read-only role
    meta_pks = container.discovery.get_primary_foreign_keys("metadata", "dataset_registry")
    assert any(c["constraint_type"] == "PRIMARY KEY" for c in meta_pks["declared_constraints"])

    raw_rels = container.discovery.get_table_relationships("raw", "olist_order_items")
    assert len(raw_rels["documented_relationships"]) >= 3


@pytest.mark.integration
def test_representative_questions_all_five_datasets(container) -> None:
    # 1. Olist top 5 product categories by item value
    cats = container.business.get_top_product_categories(limit=5)
    assert cats["status"] == "success"
    assert cats["metadata"]["row_count"] == 5

    # 2. Olist sales summary filtered by month
    sales = container.business.get_sales_summary(start_date="2018-01-01", end_date="2018-02-01", order_status="delivered")
    assert sales["status"] == "success"
    assert sales["metadata"]["row_count"] == 1

    # 3. IBM HR employee count by department
    hc = container.business.get_employee_count("Department")
    assert hc["status"] == "success"
    total_emp = sum(row[1] for row in hc["data"]["rows"])
    assert total_emp == 1470

    # 4. IBM HR attrition summary
    attr = container.business.get_attrition_summary("Department")
    assert attr["status"] == "success"
    assert attr["metadata"]["row_count"] == 3

    # 5. PaySim fraud summary across 6.36M rows
    fraud = container.business.get_fraud_transaction_summary()
    assert fraud["status"] == "success"
    assert sum(row[2] for row in fraud["data"]["rows"]) == 8213

    # 6. Customer support parameterized search
    tix = container.business.search_customer_tickets(snapshot_table="support_tickets_v5", priority="high", language="en", limit=5)
    assert tix["status"] == "success"
    assert tix["metadata"]["row_count"] == 5

    # 7. NYC Taxi demand by pickup zone + time window
    zones = container.business.get_taxi_demand_by_location(
        location_role="pickup",
        start_time="2025-01-01T00:00:00",
        end_time="2025-01-02T00:00:00",
        limit=5,
    )
    assert zones["status"] == "success"
    assert zones["metadata"]["row_count"] == 5

    daily = container.business.get_taxi_demand_by_time(
        grain="day",
        start_time="2025-01-01T00:00:00",
        end_time="2025-01-08T00:00:00",
    )
    assert daily["status"] == "success"
    assert daily["metadata"]["row_count"] == 7


@pytest.mark.integration
def test_truncation_explain_and_security_enforcement(container) -> None:
    res = container.executor.execute_readonly("SELECT order_id FROM raw.olist_orders", max_rows=5)
    assert res["metadata"]["row_count"] == 5
    assert res["metadata"]["truncated"] is True
    assert res["metadata"]["truncation_reason"] == "max_rows"

    plan = container.executor.explain_query("SELECT * FROM raw.olist_orders WHERE order_status = %(st)s", {"st": "delivered"})
    assert "ANALYZE disabled" in plan["mode"]
    assert isinstance(plan["plan"], list)

    # Disallowed write/DDL/schema must be rejected before hitting PostgreSQL
    with pytest.raises(QueryBridgeError) as e1:
        container.executor.execute_readonly("DELETE FROM raw.olist_orders")
    assert e1.value.code == ErrorCode.QUERY_VALIDATION_FAILED

    with pytest.raises(QueryBridgeError) as e2:
        container.executor.execute_readonly("SELECT * FROM staging.anything")
    assert e2.value.code == ErrorCode.QUERY_VALIDATION_FAILED

    # Parameterized SQL injection string must be treated strictly as data
    inj = container.business.search_customer_tickets(text_query="' OR '1'='1; DROP TABLE raw.olist_orders; --", limit=5)
    assert inj["status"] == "success"
    assert inj["metadata"]["row_count"] == 0


@pytest.mark.integration
def test_mcp_tool_registration(container) -> None:
    server = create_server(container)
    tools = asyncio.run(server.list_tools())
    names = {t.name for t in tools}
    expected = {
        "list_schemas", "list_tables", "get_database_overview",
        "describe_table", "get_primary_foreign_keys", "get_table_relationships", "get_table_statistics",
        "search_metadata_catalog", "get_table_description", "get_business_definitions",
        "validate_sql_query", "execute_readonly_query", "explain_query",
        "get_sales_summary", "get_top_product_categories", "get_employee_count",
        "get_attrition_summary", "get_fraud_transaction_summary", "search_customer_tickets",
        "get_taxi_demand_by_location", "get_taxi_demand_by_time",
    }
    assert expected.issubset(names)
    for t in tools:
        assert t.annotations is not None
        assert t.annotations.readOnlyHint is True
