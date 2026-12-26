"""Unit tests for metadata catalog, audit logger redaction, config, and response formatting."""
from __future__ import annotations

import io
import json
from pathlib import Path

import pytest
from pydantic import SecretStr

from querybridge.config import Settings
from querybridge.errors import ErrorCode, QueryBridgeError
from querybridge.logging_audit import AuditLogger, query_fingerprint
from querybridge.services.formatter import format_error, format_success
from querybridge.services.metadata import MetadataCatalogService

CATALOG_PATH = Path(__file__).resolve().parent.parent / "catalog" / "catalog.yaml"


def test_catalog_loads_all_five_domains() -> None:
    svc = MetadataCatalogService(CATALOG_PATH)
    desc = svc.get_table_description("raw", "olist_products")
    assert desc["status"] == "verified"
    assert any("product_name_lenght" in c for c in desc["caveats"])

    hits = svc.search_catalog("fraud")
    assert any(d["term"] == "paysim_fraud_rate" for d in hits["business_definitions"])

    defs = svc.get_business_definitions(["revenue", "nonexistent_term_xyz"])
    assert any(d["term"] == "olist_item_value" for d in defs["definitions"])
    assert defs["unmatched_terms"] == ["nonexistent_term_xyz"]

    with pytest.raises(QueryBridgeError) as exc_info:
        svc.get_table_description("raw", "adventureworks_sales")
    assert exc_info.value.code == ErrorCode.METADATA_NOT_AVAILABLE


def test_audit_logger_redacts_secrets_and_fingerprints_sql() -> None:
    buf = io.StringIO()
    logger = AuditLogger(level="INFO", stream=buf)
    rec = logger.emit(
        "test_event",
        tool="execute_readonly_query",
        outcome="success",
        sql="SELECT * FROM raw.olist_orders WHERE order_id = 'secret_val'",
        extra={
            "db_password": "super-secret-password",
            "note": "Bearer abc123token and xai-secret999",
            "safe_key": "ok",
        },
    )
    assert rec["db_password"] == "[REDACTED]"
    assert "abc123token" not in rec["note"]
    assert "xai-secret999" not in rec["note"]
    assert rec["sql_fingerprint"] == query_fingerprint("SELECT * FROM raw.olist_orders WHERE order_id = 'secret_val'")
    assert "secret_val" not in json.dumps(rec)


def test_settings_never_exposes_password_in_safe_summary() -> None:
    cfg = Settings(db_password=SecretStr("top-secret-pw"))
    summary = cfg.safe_summary()
    assert "top-secret-pw" not in json.dumps(summary)
    assert "top-secret-pw" not in repr(cfg)


def test_settings_rejects_system_schemas() -> None:
    with pytest.raises(Exception):
        Settings(db_password=SecretStr("pw"), allowed_schemas="raw,pg_catalog")


def test_formatters_preserve_envelopes() -> None:
    ok = format_success(columns=["a"], rows=[[1]], truncated=True, truncation_reason="max_rows")
    assert ok["status"] == "success"
    assert ok["metadata"]["truncated"] is True
    assert ok["metadata"]["truncation_reason"] == "max_rows"

    err = format_error(RuntimeError("sensitive connection string leak"))
    assert err["status"] == "error"
    assert err["error"]["code"] == ErrorCode.INTERNAL_ERROR.value
    assert "sensitive" not in err["error"]["message"]
