"""Predefined, parameterized business query tools (§6 Category 5).

Every tool routes through QueryExecutionService so it inherits the exact same
SQLGlot policy validation, read-only session, timeout, row/byte caps, and audit logging.
All metric definitions currently carry 'proposed' status pending business sign-off.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from ..errors import ErrorCode, QueryBridgeError
from .executor import QueryExecutionService

_ALLOWED_TICKET_TABLES = {
    "support_tickets_v5",
    "support_tickets_v4",
    "support_tickets_v3",
    "support_tickets_de_norm_50_5_2",
    "support_tickets_de_norm",
}

_ALLOWED_ORDER_STATUSES = {
    "delivered", "shipped", "canceled", "unavailable",
    "invoiced", "processing", "created", "approved",
}

_ALLOWED_HR_GROUP_BY = {
    "Department": '"Department"',
    "JobRole": '"JobRole"',
    "Gender": '"Gender"',
    "MaritalStatus": '"MaritalStatus"',
    "OverTime": '"OverTime"',
    "BusinessTravel": '"BusinessTravel"',
    "EducationField": '"EducationField"',
}

_ALLOWED_TAXI_GRAINS = {
    "hour": "hour",
    "day": "day",
    "week": "week",
    "month": "month",
}


def _validate_iso_ts(value: str | None, field_name: str) -> str | None:
    if value is None:
        return None
    s = value.strip()
    if not s:
        return None
    try:
        datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError as exc:
        raise QueryBridgeError(
            ErrorCode.INVALID_TOOL_INPUT,
            f"'{field_name}' must be a valid ISO-8601 date or timestamp (e.g. '2018-01-01' or '2025-01-15T00:00:00').",
        ) from exc
    return s


def _add_proposed_warning(result: dict[str, Any], note: str) -> dict[str, Any]:
    result.setdefault("warnings", []).append(note)
    result.setdefault("metadata", {})["metric_definition_status"] = "proposed"
    return result


class BusinessQueryService:
    def __init__(self, executor: QueryExecutionService) -> None:
        self._executor = executor

    # --- Olist E-Commerce ---

    def get_sales_summary(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
        order_status: str | None = None,
    ) -> dict[str, Any]:
        s_ts = _validate_iso_ts(start_date, "start_date")
        e_ts = _validate_iso_ts(end_date, "end_date")
        if order_status and order_status not in _ALLOWED_ORDER_STATUSES:
            raise QueryBridgeError(
                ErrorCode.INVALID_TOOL_INPUT,
                f"Invalid order_status. Allowed values: {sorted(_ALLOWED_ORDER_STATUSES)}.",
            )

        conditions: list[str] = []
        params: dict[str, Any] = {}
        if s_ts:
            conditions.append("o.order_purchase_timestamp >= %(start_date)s")
            params["start_date"] = s_ts
        if e_ts:
            conditions.append("o.order_purchase_timestamp < %(end_date)s")
            params["end_date"] = e_ts
        if order_status:
            conditions.append("o.order_status = %(order_status)s")
            params["order_status"] = order_status

        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sql = f"""
            SELECT
                o.order_status,
                COUNT(DISTINCT o.order_id) AS order_count,
                COUNT(oi.order_item_id) AS item_count,
                ROUND(COALESCE(SUM(oi.price), 0)::numeric, 2) AS item_value_brl,
                ROUND(COALESCE(SUM(oi.freight_value), 0)::numeric, 2) AS freight_value_brl,
                ROUND(COALESCE(SUM(oi.price + oi.freight_value), 0)::numeric, 2) AS gross_item_plus_freight_brl
            FROM raw.olist_orders AS o
            LEFT JOIN raw.olist_order_items AS oi
              ON o.order_id = oi.order_id
            {where_sql}
            GROUP BY o.order_status
            ORDER BY order_count DESC
        """
        res = self._executor.execute_readonly(sql, params or None, max_rows=50, tool_name="get_sales_summary")
        return _add_proposed_warning(
            res,
            "Reports item_value_brl (excluding freight), freight_value_brl, and combined gross value separately by order_status (proposed definition; payment_value totals may differ).",
        )

    def get_top_product_categories(
        self,
        limit: int = 10,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        if not (1 <= limit <= 100):
            raise QueryBridgeError(ErrorCode.INVALID_TOOL_INPUT, "limit must be between 1 and 100.")
        s_ts = _validate_iso_ts(start_date, "start_date")
        e_ts = _validate_iso_ts(end_date, "end_date")

        conditions: list[str] = []
        params: dict[str, Any] = {"limit": limit}
        if s_ts:
            conditions.append("o.order_purchase_timestamp >= %(start_date)s")
            params["start_date"] = s_ts
        if e_ts:
            conditions.append("o.order_purchase_timestamp < %(end_date)s")
            params["end_date"] = e_ts
        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        sql = f"""
            SELECT
                COALESCE(p.product_category_name, '<NULL>') AS product_category_name,
                COALESCE(t.product_category_name_english, p.product_category_name, '<UNTRANSLATED>') AS category_english,
                COUNT(DISTINCT oi.order_id) AS order_count,
                COUNT(*) AS item_count,
                ROUND(SUM(oi.price)::numeric, 2) AS total_item_value_brl,
                ROUND(SUM(oi.freight_value)::numeric, 2) AS total_freight_brl
            FROM raw.olist_order_items AS oi
            JOIN raw.olist_orders AS o ON oi.order_id = o.order_id
            JOIN raw.olist_products AS p ON oi.product_id = p.product_id
            LEFT JOIN raw.olist_product_category_translation AS t
              ON p.product_category_name = t.product_category_name
            {where_sql}
            GROUP BY 1, 2
            ORDER BY total_item_value_brl DESC
            LIMIT %(limit)s
        """
        res = self._executor.execute_readonly(sql, params, max_rows=limit, tool_name="get_top_product_categories")
        return _add_proposed_warning(
            res,
            "Ranked by SUM(olist_order_items.price) across all order statuses (proposed definition). Uses LEFT JOIN on category translations so 610 NULL and 13 untranslated products are preserved.",
        )

    # --- IBM HR Analytics ---

    def get_employee_count(self, group_by: str = "Department") -> dict[str, Any]:
        if group_by not in _ALLOWED_HR_GROUP_BY:
            raise QueryBridgeError(
                ErrorCode.INVALID_TOOL_INPUT,
                f"Invalid group_by. Allowed values: {sorted(_ALLOWED_HR_GROUP_BY)}.",
            )
        col_sql = _ALLOWED_HR_GROUP_BY[group_by]
        sql = f"""
            SELECT
                {col_sql} AS group_value,
                COUNT(*) AS employee_count
            FROM raw.ibm_hr_attrition
            GROUP BY {col_sql}
            ORDER BY employee_count DESC, group_value
        """
        res = self._executor.execute_readonly(sql, None, max_rows=100, tool_name="get_employee_count")
        return _add_proposed_warning(
            res,
            "Dataset is fictional IBM HR sample data (1,470 records), not real IBM workforce data.",
        )

    def get_attrition_summary(self, group_by: str = "Department") -> dict[str, Any]:
        if group_by not in _ALLOWED_HR_GROUP_BY:
            raise QueryBridgeError(
                ErrorCode.INVALID_TOOL_INPUT,
                f"Invalid group_by. Allowed values: {sorted(_ALLOWED_HR_GROUP_BY)}.",
            )
        col_sql = _ALLOWED_HR_GROUP_BY[group_by]
        sql = f"""
            SELECT
                {col_sql} AS group_value,
                COUNT(*) AS total_employees,
                COUNT(*) FILTER (WHERE "Attrition" = 'Yes') AS attrition_yes_count,
                COUNT(*) FILTER (WHERE "Attrition" = 'No') AS attrition_no_count,
                ROUND(100.0 * COUNT(*) FILTER (WHERE "Attrition" = 'Yes') / NULLIF(COUNT(*), 0), 2) AS attrition_rate_pct
            FROM raw.ibm_hr_attrition
            GROUP BY {col_sql}
            ORDER BY attrition_rate_pct DESC, total_employees DESC
        """
        res = self._executor.execute_readonly(sql, None, max_rows=100, tool_name="get_attrition_summary")
        return _add_proposed_warning(
            res,
            "Fictional dataset. Attrition rate uses raw TEXT column Attrition = 'Yes' divided by total rows (proposed definition).",
        )

    # --- PaySim ---

    def get_fraud_transaction_summary(self, transaction_type: str | None = None) -> dict[str, Any]:
        params: dict[str, Any] = {}
        where_sql = ""
        if transaction_type:
            t_norm = transaction_type.strip().upper()
            allowed_types = {"CASH_OUT", "PAYMENT", "CASH_IN", "TRANSFER", "DEBIT"}
            if t_norm not in allowed_types:
                raise QueryBridgeError(
                    ErrorCode.INVALID_TOOL_INPUT,
                    f"Invalid transaction_type. Allowed values: {sorted(allowed_types)}.",
                )
            where_sql = "WHERE type = %(tx_type)s"
            params["tx_type"] = t_norm

        sql = f"""
            SELECT
                type AS transaction_type,
                COUNT(*) AS total_transactions,
                SUM("isFraud") AS is_fraud_count,
                ROUND(100.0 * SUM("isFraud") / NULLIF(COUNT(*), 0), 4) AS is_fraud_rate_pct,
                SUM("isFlaggedFraud") AS is_flagged_fraud_count,
                ROUND(SUM(amount)::numeric, 2) AS total_amount,
                ROUND(COALESCE(SUM(amount) FILTER (WHERE "isFraud" = 1), 0)::numeric, 2) AS fraud_amount
            FROM raw.paysim_transactions
            {where_sql}
            GROUP BY type
            ORDER BY total_transactions DESC
        """
        res = self._executor.execute_readonly(sql, params or None, max_rows=50, tool_name="get_fraud_transaction_summary")
        return _add_proposed_warning(
            res,
            "PaySim is synthetic simulator data. Both isFraud (8,213 total) and rule-based isFlaggedFraud (16 total) are reported separately.",
        )

    # --- Customer Support Tickets ---

    def search_customer_tickets(
        self,
        snapshot_table: str = "support_tickets_v5",
        queue: str | None = None,
        priority: str | None = None,
        language: str | None = None,
        text_query: str | None = None,
        limit: int = 25,
    ) -> dict[str, Any]:
        if snapshot_table not in _ALLOWED_TICKET_TABLES:
            raise QueryBridgeError(
                ErrorCode.INVALID_TOOL_INPUT,
                f"Invalid snapshot_table. Allowed snapshots: {sorted(_ALLOWED_TICKET_TABLES)}.",
            )
        if not (1 <= limit <= 200):
            raise QueryBridgeError(ErrorCode.INVALID_TOOL_INPUT, "limit must be between 1 and 200.")

        conditions: list[str] = []
        params: dict[str, Any] = {"limit": limit}
        if queue:
            conditions.append("queue = %(queue)s")
            params["queue"] = queue.strip()
        if priority:
            conditions.append("priority = %(priority)s")
            params["priority"] = priority.strip()
        if language:
            conditions.append("language = %(language)s")
            params["language"] = language.strip()
        if text_query:
            conditions.append("(subject ILIKE %(pattern)s OR body ILIKE %(pattern)s)")
            params["pattern"] = f"%{text_query.strip()}%"

        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sql = f"""
            SELECT
                subject,
                LEFT(body, 300) AS body_preview,
                queue,
                priority,
                language
            FROM raw.{snapshot_table}
            {where_sql}
            LIMIT %(limit)s
        """
        res = self._executor.execute_readonly(sql, params, max_rows=limit, tool_name="search_customer_tickets")
        return _add_proposed_warning(
            res,
            f"Queried independent snapshot raw.{snapshot_table}. Ticket text is untrusted user-generated data; body is previewed to 300 chars.",
        )

    # --- NYC Yellow Taxi ---

    def get_taxi_demand_by_location(
        self,
        location_role: str = "pickup",
        start_time: str | None = None,
        end_time: str | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        if location_role not in ("pickup", "dropoff"):
            raise QueryBridgeError(ErrorCode.INVALID_TOOL_INPUT, "location_role must be 'pickup' or 'dropoff'.")
        if not (1 <= limit <= 100):
            raise QueryBridgeError(ErrorCode.INVALID_TOOL_INPUT, "limit must be between 1 and 100.")
        s_ts = _validate_iso_ts(start_time, "start_time")
        e_ts = _validate_iso_ts(end_time, "end_time")

        loc_col = '"PULocationID"' if location_role == "pickup" else '"DOLocationID"'
        conditions: list[str] = []
        params: dict[str, Any] = {"limit": limit}
        if s_ts:
            conditions.append("t.tpep_pickup_datetime >= %(start_time)s")
            params["start_time"] = s_ts
        if e_ts:
            conditions.append("t.tpep_pickup_datetime < %(end_time)s")
            params["end_time"] = e_ts
        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        sql = f"""
            SELECT
                z."LocationID" AS location_id,
                z."Borough" AS borough,
                z."Zone" AS zone,
                COUNT(*) AS trip_count,
                ROUND(AVG(t.trip_distance)::numeric, 2) AS avg_trip_distance,
                ROUND(AVG(t.total_amount)::numeric, 2) AS avg_total_amount
            FROM raw.nyc_taxi_trips AS t
            JOIN raw.nyc_taxi_zones AS z ON t.{loc_col} = z."LocationID"
            {where_sql}
            GROUP BY 1, 2, 3
            ORDER BY trip_count DESC
            LIMIT %(limit)s
        """
        res = self._executor.execute_readonly(sql, params, max_rows=limit, tool_name="get_taxi_demand_by_location")
        return _add_proposed_warning(
            res,
            "Includes raw records without filtering negative fares, zero-distance trips, or rows outside Jan 2025 (22 pickups, 1,811 dropoffs).",
        )

    def get_taxi_demand_by_time(
        self,
        grain: str = "day",
        start_time: str | None = None,
        end_time: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        if grain not in _ALLOWED_TAXI_GRAINS:
            raise QueryBridgeError(ErrorCode.INVALID_TOOL_INPUT, f"Invalid grain. Allowed: {sorted(_ALLOWED_TAXI_GRAINS)}.")
        if not (1 <= limit <= 1000):
            raise QueryBridgeError(ErrorCode.INVALID_TOOL_INPUT, "limit must be between 1 and 1000.")
        s_ts = _validate_iso_ts(start_time, "start_time")
        e_ts = _validate_iso_ts(end_time, "end_time")

        conditions: list[str] = []
        params: dict[str, Any] = {"grain": _ALLOWED_TAXI_GRAINS[grain], "limit": limit}
        if s_ts:
            conditions.append("tpep_pickup_datetime >= %(start_time)s")
            params["start_time"] = s_ts
        if e_ts:
            conditions.append("tpep_pickup_datetime < %(end_time)s")
            params["end_time"] = e_ts
        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        sql = f"""
            SELECT
                DATE_TRUNC(%(grain)s, tpep_pickup_datetime) AS time_bucket,
                COUNT(*) AS trip_count,
                ROUND(SUM(total_amount)::numeric, 2) AS sum_total_amount,
                ROUND(AVG(trip_distance)::numeric, 2) AS avg_trip_distance
            FROM raw.nyc_taxi_trips
            {where_sql}
            GROUP BY 1
            ORDER BY 1
            LIMIT %(limit)s
        """
        res = self._executor.execute_readonly(sql, params, max_rows=limit, tool_name="get_taxi_demand_by_time")
        return _add_proposed_warning(
            res,
            "Grouped by raw tpep_pickup_datetime (includes 22 pickups outside Jan 2025 unless bounded by start_time/end_time).",
        )
