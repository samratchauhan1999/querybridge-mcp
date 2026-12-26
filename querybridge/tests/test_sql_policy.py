"""Unit and security tests for SQLGlot read-only SQL policy validator."""
from __future__ import annotations

import pytest

from querybridge.errors import ErrorCode, QueryBridgeError
from querybridge.services.sql_policy import SqlPolicyValidator


@pytest.fixture
def validator() -> SqlPolicyValidator:
    return SqlPolicyValidator(allowed_schemas=("raw", "metadata"))


def test_allows_simple_select(validator: SqlPolicyValidator) -> None:
    out = validator.validate("SELECT order_id, order_status FROM raw.olist_orders LIMIT 10;")
    assert out.allowed is True
    assert out.referenced_objects == ["raw.olist_orders"]
    assert out.warnings == []


def test_allows_readonly_cte(validator: SqlPolicyValidator) -> None:
    sql = """
    WITH delivered AS (
        SELECT order_id, customer_id FROM raw.olist_orders WHERE order_status = 'delivered'
    )
    SELECT COUNT(*) FROM delivered
    """
    out = validator.validate(sql)
    assert out.allowed is True
    assert out.referenced_objects == ["raw.olist_orders"]


def test_allows_named_and_positional_params(validator: SqlPolicyValidator) -> None:
    out1 = validator.validate(
        "SELECT * FROM raw.olist_orders WHERE order_status = %(status)s LIMIT %(lim)s",
        {"status": "delivered", "lim": 5},
    )
    assert out1.allowed is True

    out2 = validator.validate(
        "SELECT * FROM raw.olist_orders WHERE order_status = %s LIMIT %s",
        ["delivered", 5],
    )
    assert out2.allowed is True


def test_warns_on_cross_dataset_reference(validator: SqlPolicyValidator) -> None:
    sql = """
    SELECT * FROM raw.olist_orders o
    JOIN raw.ibm_hr_attrition h ON o.order_id = h."Department"
    """
    out = validator.validate(sql)
    assert out.allowed is True
    assert any("multiple independent datasets" in w for w in out.warnings)


def test_string_literal_with_keywords_allowed(validator: SqlPolicyValidator) -> None:
    out = validator.validate(
        "SELECT subject FROM raw.support_tickets_v5 WHERE body ILIKE 'DROP TABLE; FOR UPDATE'"
    )
    assert out.allowed is True


@pytest.mark.parametrize(
    "bad_sql",
    [
        "INSERT INTO raw.olist_orders (order_id) VALUES ('x')",
        "UPDATE raw.olist_orders SET order_status = 'canceled'",
        "DELETE FROM raw.olist_orders WHERE order_id = 'x'",
        "DROP TABLE raw.olist_orders",
        "ALTER TABLE raw.olist_orders ADD COLUMN x INT",
        "CREATE TABLE raw.evil (id INT)",
        "TRUNCATE TABLE raw.olist_orders",
        "GRANT ALL ON raw.olist_orders TO PUBLIC",
        "COPY raw.olist_orders TO '/tmp/x.csv'",
        "SELECT 1; DROP TABLE raw.olist_orders",
        "SELECT * FROM raw.olist_orders; SELECT * FROM raw.olist_customers",
        "WITH x AS (DELETE FROM raw.olist_orders RETURNING *) SELECT * FROM x",
        "SELECT * FROM raw.olist_orders FOR UPDATE",
        "SELECT * FROM raw.olist_orders FOR SHARE",
        "SELECT pg_sleep(10) FROM raw.olist_orders",
        "SELECT pg_read_file('/etc/passwd')",
        "SELECT current_setting('hba_file')",
        "SELECT dblink('host=evil', 'SELECT 1')",
        "SELECT * FROM pg_catalog.pg_shadow",
        "SELECT * FROM information_schema.tables",
        "SELECT * FROM staging.some_table",
        "SELECT * FROM public.users",
        "SELECT * FROM olist_orders",  # unqualified table must fail
        "SELECT * FROM otherdb.raw.olist_orders",  # cross-database reference
        "SELECT * INTO raw.new_table FROM raw.olist_orders",
        "",
        "   ;   ",
    ],
)
def test_rejects_disallowed_queries(validator: SqlPolicyValidator, bad_sql: str) -> None:
    with pytest.raises(QueryBridgeError) as exc_info:
        validator.validate(bad_sql)
    assert exc_info.value.code in (
        ErrorCode.QUERY_VALIDATION_FAILED,
        ErrorCode.QUERY_PARSE_ERROR,
        ErrorCode.INVALID_TOOL_INPUT,
    )


def test_rejects_missing_or_mismatched_params(validator: SqlPolicyValidator) -> None:
    with pytest.raises(QueryBridgeError) as e1:
        validator.validate("SELECT * FROM raw.olist_orders WHERE order_status = %(st)s", {})
    assert e1.value.code == ErrorCode.INVALID_TOOL_INPUT

    with pytest.raises(QueryBridgeError) as e2:
        validator.validate("SELECT * FROM raw.olist_orders WHERE order_status = %s", [])
    assert e2.value.code == ErrorCode.INVALID_TOOL_INPUT

    with pytest.raises(QueryBridgeError) as e3:
        validator.validate("SELECT * FROM raw.olist_orders WHERE order_status = %s AND order_id = %(id)s", ["a"])
    assert e3.value.code == ErrorCode.INVALID_TOOL_INPUT


def test_rejects_oversized_sql(validator: SqlPolicyValidator) -> None:
    huge = "SELECT 1 FROM raw.olist_orders WHERE order_id = '" + ("a" * 25000) + "'"
    with pytest.raises(QueryBridgeError) as exc_info:
        validator.validate(huge)
    assert exc_info.value.code == ErrorCode.QUERY_VALIDATION_FAILED
