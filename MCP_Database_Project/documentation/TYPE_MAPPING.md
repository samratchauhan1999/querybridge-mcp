# Source-to-PostgreSQL Data Type Mapping

Generated from observed schemas in [profile_summary.json](../profiling/profile_summary.json) and implemented in [02_raw_tables.sql](../sql/02_raw_tables.sql).

## Core mapping principles
1. **Financial & exact decimal fields** use `NUMERIC(p, s)` — never `FLOAT` / `REAL`.
2. **Code/identifier strings with leading zeros** (e.g., Brazilian zip code prefixes) use `TEXT`.
3. **Mixed/flag text fields** in CSVs (`Yes`/`No`/`Y` in IBM HR) stay `TEXT` in `raw` to avoid silent coercion.
4. **Numeric 0/1 flags** (`isFraud`, `isFlaggedFraud`) stay `SMALLINT` in `raw`.
5. **Timestamps** use `TIMESTAMP` without assuming a timezone when source provides naive local times.
6. **Text columns** use unbounded `TEXT` in PostgreSQL to prevent truncation on future snapshots.

## `raw.support_tickets_v5` (`aa_dataset-tickets-multi-lang-5-2-50-version.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `subject` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `body` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `answer` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `type` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `queue` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `priority` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `language` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `version` | `BIGINT` | `BIGINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `tag_1` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_2` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_3` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_4` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_5` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_6` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_7` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_8` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |

## `raw.support_tickets_de_norm` (`dataset-tickets-german_normalized.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `subject` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `body` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `queue` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `priority` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `language` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |

## `raw.support_tickets_de_norm_50_5_2` (`dataset-tickets-german_normalized_50_5_2.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `subject` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `body` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `queue` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `priority` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `language` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |

## `raw.support_tickets_v4` (`dataset-tickets-multi-lang-4-20k.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `subject` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `body` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `answer` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `type` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `queue` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `priority` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `language` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_1` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_2` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_3` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_4` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_5` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_6` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_7` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_8` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |

## `raw.support_tickets_v3` (`dataset-tickets-multi-lang3-4k.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `subject` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `body` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `answer` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `type` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `queue` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `priority` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `language` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `business_type` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_1` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_2` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_3` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_4` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_5` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_6` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_7` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_8` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `tag_9` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |

## `raw.olist_customers` (`olist_customers_dataset.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `customer_id` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `customer_unique_id` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `customer_zip_code_prefix` | `VARCHAR` | `TEXT` | Preserves leading zeros (e.g. `09790`); Brazilian CEP prefixes are identifiers, not quantities. |
| `customer_city` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `customer_state` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |

## `raw.olist_geolocation` (`olist_geolocation_dataset.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `geolocation_zip_code_prefix` | `VARCHAR` | `TEXT` | Preserves leading zeros (e.g. `09790`); Brazilian CEP prefixes are identifiers, not quantities. |
| `geolocation_lat` | `DOUBLE` | `DOUBLE PRECISION` | High-precision coordinate representation preserving full source precision. |
| `geolocation_lng` | `DOUBLE` | `DOUBLE PRECISION` | High-precision coordinate representation preserving full source precision. |
| `geolocation_city` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `geolocation_state` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |

## `raw.olist_order_items` (`olist_order_items_dataset.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `order_id` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `order_item_id` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `product_id` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `seller_id` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `shipping_limit_date` | `TIMESTAMP` | `TIMESTAMP` | Preserves source local timestamps exactly as recorded (no timezone assumed). |
| `price` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `freight_value` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |

## `raw.olist_order_payments` (`olist_order_payments_dataset.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `order_id` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `payment_sequential` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `payment_type` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `payment_installments` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `payment_value` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |

## `raw.olist_order_reviews` (`olist_order_reviews_dataset.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `review_id` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `order_id` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `review_score` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `review_comment_title` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `review_comment_message` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `review_creation_date` | `TIMESTAMP` | `TIMESTAMP` | Preserves source local timestamps exactly as recorded (no timezone assumed). |
| `review_answer_timestamp` | `TIMESTAMP` | `TIMESTAMP` | Preserves source local timestamps exactly as recorded (no timezone assumed). |

## `raw.olist_orders` (`olist_orders_dataset.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `order_id` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `customer_id` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `order_status` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `order_purchase_timestamp` | `TIMESTAMP` | `TIMESTAMP` | Preserves source local timestamps exactly as recorded (no timezone assumed). |
| `order_approved_at` | `TIMESTAMP` | `TIMESTAMP` | Preserves source local timestamps exactly as recorded (no timezone assumed). |
| `order_delivered_carrier_date` | `TIMESTAMP` | `TIMESTAMP` | Preserves source local timestamps exactly as recorded (no timezone assumed). |
| `order_delivered_customer_date` | `TIMESTAMP` | `TIMESTAMP` | Preserves source local timestamps exactly as recorded (no timezone assumed). |
| `order_estimated_delivery_date` | `TIMESTAMP` | `TIMESTAMP` | Preserves source local timestamps exactly as recorded (no timezone assumed). |

## `raw.olist_products` (`olist_products_dataset.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `product_id` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `product_category_name` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `product_name_lenght` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `product_description_lenght` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `product_photos_qty` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `product_weight_g` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `product_length_cm` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `product_height_cm` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `product_width_cm` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |

## `raw.olist_sellers` (`olist_sellers_dataset.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `seller_id` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `seller_zip_code_prefix` | `VARCHAR` | `TEXT` | Preserves leading zeros (e.g. `09790`); Brazilian CEP prefixes are identifiers, not quantities. |
| `seller_city` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `seller_state` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |

## `raw.olist_product_category_translation` (`product_category_name_translation.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `product_category_name` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `product_category_name_english` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |

## `raw.paysim_transactions` (`PS_20174392719_1491204439457_log.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `step` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `type` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `amount` | `DOUBLE` | `NUMERIC(18,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `nameOrig` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `oldbalanceOrg` | `DOUBLE` | `NUMERIC(18,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `newbalanceOrig` | `DOUBLE` | `NUMERIC(18,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `nameDest` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `oldbalanceDest` | `DOUBLE` | `NUMERIC(18,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `newbalanceDest` | `DOUBLE` | `NUMERIC(18,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `isFraud` | `BIGINT` | `SMALLINT` | Preserves raw `0`/`1` numeric flags; cast to `BOOLEAN` in `curated` if desired. |
| `isFlaggedFraud` | `BIGINT` | `SMALLINT` | Preserves raw `0`/`1` numeric flags; cast to `BOOLEAN` in `curated` if desired. |

## `raw.ibm_hr_attrition` (`WA_Fn-UseC_-HR-Employee-Attrition.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `Age` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `Attrition` | `BOOLEAN` | `TEXT` | Preserves exact CSV strings (`Yes`/`No`/`Y`) in `raw` instead of silently coercing to boolean. |
| `BusinessTravel` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `DailyRate` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `Department` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `DistanceFromHome` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `Education` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `EducationField` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `EmployeeCount` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `EmployeeNumber` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `EnvironmentSatisfaction` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `Gender` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `HourlyRate` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `JobInvolvement` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `JobLevel` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `JobRole` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `JobSatisfaction` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `MaritalStatus` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `MonthlyIncome` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `MonthlyRate` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `NumCompaniesWorked` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `Over18` | `VARCHAR` | `TEXT` | Preserves exact CSV strings (`Yes`/`No`/`Y`) in `raw` instead of silently coercing to boolean. |
| `OverTime` | `BOOLEAN` | `TEXT` | Preserves exact CSV strings (`Yes`/`No`/`Y`) in `raw` instead of silently coercing to boolean. |
| `PercentSalaryHike` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `PerformanceRating` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `RelationshipSatisfaction` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `StandardHours` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `StockOptionLevel` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `TotalWorkingYears` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `TrainingTimesLastYear` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `WorkLifeBalance` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `YearsAtCompany` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `YearsInCurrentRole` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `YearsSinceLastPromotion` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `YearsWithCurrManager` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |

## `raw.nyc_taxi_zones` (`taxi_zone_lookup.csv`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `LocationID` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `Borough` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `Zone` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `service_zone` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |

## `raw.nyc_taxi_trips` (`yellow_tripdata_2025-01.parquet`)

| Source Column | Inferred Source Type | PostgreSQL Type | Rationale |
|---|---|---|---|
| `VendorID` | `INTEGER` | `INTEGER` | Direct mapping from inferred `INTEGER` sized to observed min/max range. |
| `tpep_pickup_datetime` | `TIMESTAMP` | `TIMESTAMP` | Preserves source local timestamps exactly as recorded (no timezone assumed). |
| `tpep_dropoff_datetime` | `TIMESTAMP` | `TIMESTAMP` | Preserves source local timestamps exactly as recorded (no timezone assumed). |
| `passenger_count` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `trip_distance` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `RatecodeID` | `BIGINT` | `INTEGER` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `store_and_fwd_flag` | `VARCHAR` | `TEXT` | Unbounded text avoids silent truncation errors on future snapshots. |
| `PULocationID` | `INTEGER` | `INTEGER` | Direct mapping from inferred `INTEGER` sized to observed min/max range. |
| `DOLocationID` | `INTEGER` | `INTEGER` | Direct mapping from inferred `INTEGER` sized to observed min/max range. |
| `payment_type` | `BIGINT` | `SMALLINT` | Direct mapping from inferred `BIGINT` sized to observed min/max range. |
| `fare_amount` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `extra` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `mta_tax` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `tip_amount` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `tolls_amount` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `improvement_surcharge` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `total_amount` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `congestion_surcharge` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `Airport_fee` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
| `cbd_congestion_fee` | `DOUBLE` | `NUMERIC(12,2)` | Exact fixed-point decimal for financial/distance values; avoids binary floating-point rounding drift. |
