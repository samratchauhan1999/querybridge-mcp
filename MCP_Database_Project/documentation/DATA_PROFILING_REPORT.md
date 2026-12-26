# Data Profiling Report

Generated read-only via [profile_datasets.py](../profiling/profile_datasets.py) at `2026-12-25T18:39:19.730911+00:00`.
Machine-readable output: [profile_summary.json](../profiling/profile_summary.json).

## 1. File-level Summary

| Dataset | Filename | Rows | Cols | Exact Duplicate Rows | Notes |
|---|---|---:|---:|---:|---|
| `adventureworks` | `AdventureWorks2022.bak` | N/A | N/A | N/A | Binary SQL Server backup (`TAPE`); restore first |
| `customer_support` | `aa_dataset-tickets-multi-lang-5-2-50-version.csv` | 28,587 | 16 | 0 |  |
| `customer_support` | `dataset-tickets-german_normalized.csv` | 2,125 | 5 | 0 |  |
| `customer_support` | `dataset-tickets-german_normalized_50_5_2.csv` | 13,178 | 5 | 0 |  |
| `customer_support` | `dataset-tickets-multi-lang-4-20k.csv` | 20,000 | 15 | 0 |  |
| `customer_support` | `dataset-tickets-multi-lang3-4k.csv` | 4,000 | 17 | 0 |  |
| `ecommerce_olist` | `olist_customers_dataset.csv` | 99,441 | 5 | 0 |  |
| `ecommerce_olist` | `olist_geolocation_dataset.csv` | 1,000,163 | 5 | 261,831 | Repeated geo points preserved in `raw` |
| `ecommerce_olist` | `olist_order_items_dataset.csv` | 112,650 | 7 | 0 |  |
| `ecommerce_olist` | `olist_order_payments_dataset.csv` | 103,886 | 5 | 0 |  |
| `ecommerce_olist` | `olist_order_reviews_dataset.csv` | 99,224 | 7 | 0 |  |
| `ecommerce_olist` | `olist_orders_dataset.csv` | 99,441 | 8 | 0 |  |
| `ecommerce_olist` | `olist_products_dataset.csv` | 32,951 | 9 | 0 |  |
| `ecommerce_olist` | `olist_sellers_dataset.csv` | 3,095 | 4 | 0 |  |
| `ecommerce_olist` | `product_category_name_translation.csv` | 71 | 2 | 0 |  |
| `financial_transactions` | `PS_20174392719_1491204439457_log.csv` | 6,362,620 | 11 | 0 | Synthetic mobile-money log (471 MiB) |
| `hr_analytics` | `WA_Fn-UseC_-HR-Employee-Attrition.csv` | 1,470 | 35 | 0 | UTF-8 BOM header & CRLF; `Yes`/`No`/`Y` strings |
| `nyc_taxi` | `taxi_zone_lookup.csv` | 265 | 4 | 0 |  |
| `nyc_taxi` | `yellow_tripdata_2025-01.parquet` | 3,475,226 | 20 | 0 | Contains rows outside Jan 2025 |

## 2. Candidate Primary Key Validation

| Table / Source | Candidate Key | Total Rows | Distinct | Null Keys | Duplicate Rows | Valid PK? |
|---|---|---:|---:|---:|---:|---|
| `olist_orders_dataset` | `order_id` | 99,441 | 99,441 | 0 | 0 | YES |
| `olist_customers_dataset` | `customer_id` | 99,441 | 99,441 | 0 | 0 | YES |
| `olist_customers_dataset` | `customer_unique_id` | 99,441 | 96,096 | 0 | 3,345 | NO |
| `olist_products_dataset` | `product_id` | 32,951 | 32,951 | 0 | 0 | YES |
| `olist_sellers_dataset` | `seller_id` | 3,095 | 3,095 | 0 | 0 | YES |
| `olist_order_items_dataset` | `order_id`, `order_item_id` | 112,650 | 112,650 | 0 | 0 | YES |
| `olist_order_payments_dataset` | `order_id`, `payment_sequential` | 103,886 | 103,886 | 0 | 0 | YES |
| `olist_order_reviews_dataset` | `review_id` | 99,224 | 98,410 | 0 | 814 | NO |
| `olist_order_reviews_dataset` | `review_id`, `order_id` | 99,224 | 99,224 | 0 | 0 | YES |
| `product_category_name_translation` | `product_category_name` | 71 | 71 | 0 | 0 | YES |
| `olist_geolocation_dataset` | `geolocation_zip_code_prefix` | 1,000,163 | 19,015 | 0 | 981,148 | NO |
| `wa_fn_usec__hr_employee_attrition` | `EmployeeNumber` | 1,470 | 1,470 | 0 | 0 | YES |
| `taxi_zone_lookup` | `LocationID` | 265 | 265 | 0 | 0 | YES |

## 3. Foreign Key / Referential Integrity Checks

| Child Column | Parent Column | Non-Null Child | Null Child | Orphans | Valid FK? |
|---|---|---:|---:|---:|---|
| `olist_orders_dataset.customer_id` | `olist_customers_dataset.customer_id` | 99,441 | 0 | 0 | YES |
| `olist_order_items_dataset.order_id` | `olist_orders_dataset.order_id` | 112,650 | 0 | 0 | YES |
| `olist_order_items_dataset.product_id` | `olist_products_dataset.product_id` | 112,650 | 0 | 0 | YES |
| `olist_order_items_dataset.seller_id` | `olist_sellers_dataset.seller_id` | 112,650 | 0 | 0 | YES |
| `olist_order_payments_dataset.order_id` | `olist_orders_dataset.order_id` | 103,886 | 0 | 0 | YES |
| `olist_order_reviews_dataset.order_id` | `olist_orders_dataset.order_id` | 99,224 | 0 | 0 | YES |
| `olist_products_dataset.product_category_name` | `product_category_name_translation.product_category_name` | 32,341 | 610 | 13 | NO |
| `olist_customers_dataset.customer_zip_code_prefix` | `olist_geolocation_dataset.geolocation_zip_code_prefix` | 99,441 | 0 | 278 | NO |
| `olist_sellers_dataset.seller_zip_code_prefix` | `olist_geolocation_dataset.geolocation_zip_code_prefix` | 3,095 | 0 | 7 | NO |
| `yellow_tripdata_2025_01.PULocationID` | `taxi_zone_lookup.LocationID` | 3,475,226 | 0 | 0 | YES |
| `yellow_tripdata_2025_01.DOLocationID` | `taxi_zone_lookup.LocationID` | 3,475,226 | 0 | 0 | YES |

## 4. Domain-Specific Findings & Anomalies

### Olist Brazilian E-Commerce
- Order purchase date range: `2016-09-04 21:15:19` → `2018-10-17 17:30:18`
- Order statuses: {'delivered': 96478, 'shipped': 1107, 'canceled': 625, 'unavailable': 609, 'invoiced': 314, 'processing': 301, 'created': 5, 'approved': 2}
- Payment types: {'credit_card': 76795, 'boleto': 19784, 'voucher': 5775, 'debit_card': 1529, 'not_defined': 3}
- Products missing `product_category_name`: **610**
- Categories absent from translation table (**13** products): ['pc_gamer', 'portateis_cozinha_e_preparadores_de_alimentos']
- Payments with `payment_value <= 0`: **9**
- Orders delivered before purchase: **0**
- Item `price <= 0` / `freight_value < 0`: **0** / **0**
- Misspelled source columns preserved in raw: `product_name_lenght`, `product_description_lenght`
- Geolocation coordinates extend outside Brazil (`lat`: -36.61 to 45.07, `lng`: -101.47 to 121.11).

### IBM HR Analytics
- Attrition distribution: {'false': 1233, 'true': 237}
- Departments: {'Research & Development': 961, 'Sales': 446, 'Human Resources': 63}
- Constant columns (distinct count = 1): ['EmployeeCount', 'Over18', 'StandardHours']
- File encoding: UTF-8 **with BOM** (`\xef\xbb\xbf`) and CRLF line endings. Raw `Attrition`/`OverTime` are `Yes`/`No`, `Over18` is `Y`.

### PaySim Financial Transactions
- Step range: `1` to `743` (hourly steps, ~31 days)
- Unique `nameOrig`: **6,353,307** | Unique `nameDest`: **2,722,362**
- `amount = 0` rows: **16** | `amount < 0`: **0**
- Balance formula mismatches (`|old - amt - new| > 0.01`): origin **5,077,691**, dest **4,188,647** (known artifact of PaySim simulator: `CASH_IN` sign convention, merchant `M*` destination balances pinned to 0, zero floor).

| Type | Count | `isFraud = 1` | `isFlaggedFraud = 1` |
|---|---:|---:|---:|
| `CASH_OUT` | 2,237,500 | 4,116 | 0 |
| `PAYMENT` | 2,151,495 | 0 | 0 |
| `CASH_IN` | 1,399,284 | 0 | 0 |
| `TRANSFER` | 532,909 | 4,097 | 16 |
| `DEBIT` | 41,432 | 0 | 0 |

### NYC Yellow Taxi (January 2025 file)
- Pickup timestamp range: `2024-12-31 20:47:55` → `2025-02-01 00:00:44`
- Dropoff timestamp range: `2024-12-18 07:52:40` → `2025-02-01 23:44:11`
- Pickups outside Jan 2025: **22**
- Dropoffs outside Jan 2025: **1,811**
- Rows with `tpep_dropoff_datetime < tpep_pickup_datetime`: **124**
- `fare_amount < 0`: **144,118** | `total_amount < 0`: **63,037**
- `trip_distance = 0`: **90,893** | `trip_distance < 0`: **0**
- `passenger_count = 0`: **24,656**
- `payment_type` distribution: {'1': 2444393, '0': 540149, '2': 390429, '4': 76481, '3': 23773, '5': 1} (note: **540,149** rows have `payment_type = 0` and NULL `passenger_count`/`RatecodeID`/`store_and_fwd_flag`/`congestion_surcharge`/`Airport_fee`).
- Extreme outliers observed: `trip_distance` max `276,423.57`, `fare_amount` max `863,372.12`, `fare_amount` min `-900.00`.

### Multilingual Customer Support Tickets — 5-Snapshot Schema Comparison
- Common columns across **all 5** files: ['body', 'language', 'priority', 'queue', 'subject']
- Union of all columns: ['answer', 'body', 'business_type', 'language', 'priority', 'queue', 'subject', 'tag_1', 'tag_2', 'tag_3', 'tag_4', 'tag_5', 'tag_6', 'tag_7', 'tag_8', 'tag_9', 'type', 'version']

| File | Version | Cols | Extra cols (beyond 5 common) | Languages | Priorities |
|---|---|---:|---|---|---|
| `aa_dataset-tickets-multi-lang-5-2-50-version.csv` | `v5_5_2_50` | 16 | `answer`, `tag_1`, `tag_2`, `tag_3`, `tag_4`, `tag_5`, `tag_6`, `tag_7`, `tag_8`, `type`, `version` | {'en': 16338, 'de': 12249} | {'medium': 11515, 'high': 11178, 'low': 5894} |
| `dataset-tickets-german_normalized.csv` | `german_norm` | 5 | *(none)* | {'de': 2125} | {'medium': 883, 'low': 667, 'high': 575} |
| `dataset-tickets-german_normalized_50_5_2.csv` | `german_norm_50_5_2` | 5 | *(none)* | {'de': 13178} | {'medium': 3719, 'high': 2946, 'low': 2816, 'critical': 1914, 'very_low': 1783} |
| `dataset-tickets-multi-lang-4-20k.csv` | `v4_20k` | 15 | `answer`, `tag_1`, `tag_2`, `tag_3`, `tag_4`, `tag_5`, `tag_6`, `tag_7`, `tag_8`, `type` | {'en': 11923, 'de': 8077} | {'medium': 8144, 'high': 7801, 'low': 4055} |
| `dataset-tickets-multi-lang3-4k.csv` | `v3_4k` | 17 | `answer`, `business_type`, `tag_1`, `tag_2`, `tag_3`, `tag_4`, `tag_5`, `tag_6`, `tag_7`, `tag_8`, `tag_9`, `type` | {'en': 1391, 'de': 848, 'es': 812, 'fr': 476, 'pt': 473} | {'high': 1649, 'medium': 1603, 'low': 748} |

### AdventureWorks 2022
- File `AdventureWorks2022.bak` is a proprietary SQL Server binary backup (`TAPE` header, 200.12 MiB).
- Table-level profiling will be run after restoring into Microsoft SQL Server (see [ADVENTUREWORKS_MIGRATION.md](ADVENTUREWORKS_MIGRATION.md)).
