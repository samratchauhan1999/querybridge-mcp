-- =============================================================================
-- QueryBridge - PostgreSQL Raw Layer Table Definitions
-- =============================================================================
-- Generated from profiling/profile_summary.json.
-- Preserves EVERY source column name verbatim (including known typos like
-- Olist's product_name_lenght / product_description_lenght).
--
-- Raw landing tables intentionally do NOT enforce PK/FK constraints so that
-- future snapshots with unexpected duplicates/orphans never silently abort
-- raw ingestion. Validated candidate PK/FKs are checked by 05_validation_queries.sql.
-- =============================================================================

-- SKIPPED (non-CSV/Parquet): datasets/adventureworks/AdventureWorks2022.bak
--   AdventureWorks2022.bak MUST be restored in SQL Server first.
--   See documentation/ADVENTUREWORKS_MIGRATION.md.

-- Source: datasets/customer_support/aa_dataset-tickets-multi-lang-5-2-50-version.csv (28,587 rows, 16 cols)
CREATE TABLE IF NOT EXISTS raw.support_tickets_v5 (
    subject                            TEXT,
    body                               TEXT,
    answer                             TEXT,
    type                               TEXT,
    queue                              TEXT,
    priority                           TEXT,
    language                           TEXT,
    version                            BIGINT,
    tag_1                              TEXT,
    tag_2                              TEXT,
    tag_3                              TEXT,
    tag_4                              TEXT,
    tag_5                              TEXT,
    tag_6                              TEXT,
    tag_7                              TEXT,
    tag_8                              TEXT
);
COMMENT ON TABLE raw.support_tickets_v5 IS 'Multilingual customer support tickets snapshot 5-2-50 (en/de, 28,587 rows). Kept separate from other versions.';

-- Source: datasets/customer_support/dataset-tickets-german_normalized.csv (2,125 rows, 5 cols)
CREATE TABLE IF NOT EXISTS raw.support_tickets_de_norm (
    subject                            TEXT,
    body                               TEXT,
    queue                              TEXT,
    priority                           TEXT,
    language                           TEXT
);
COMMENT ON TABLE raw.support_tickets_de_norm IS 'German normalized support tickets (2,125 rows; 3 priority levels). Kept separate from other versions.';

-- Source: datasets/customer_support/dataset-tickets-german_normalized_50_5_2.csv (13,178 rows, 5 cols)
CREATE TABLE IF NOT EXISTS raw.support_tickets_de_norm_50_5_2 (
    subject                            TEXT,
    body                               TEXT,
    queue                              TEXT,
    priority                           TEXT,
    language                           TEXT
);
COMMENT ON TABLE raw.support_tickets_de_norm_50_5_2 IS 'German normalized support tickets (50-5-2, 13,178 rows; 5 priority levels). Kept separate from other versions.';

-- Source: datasets/customer_support/dataset-tickets-multi-lang-4-20k.csv (20,000 rows, 15 cols)
CREATE TABLE IF NOT EXISTS raw.support_tickets_v4 (
    subject                            TEXT,
    body                               TEXT,
    answer                             TEXT,
    type                               TEXT,
    queue                              TEXT,
    priority                           TEXT,
    language                           TEXT,
    tag_1                              TEXT,
    tag_2                              TEXT,
    tag_3                              TEXT,
    tag_4                              TEXT,
    tag_5                              TEXT,
    tag_6                              TEXT,
    tag_7                              TEXT,
    tag_8                              TEXT
);
COMMENT ON TABLE raw.support_tickets_v4 IS 'Multilingual customer support tickets snapshot 4-20k (en/de, 20,000 rows). Kept separate from other versions.';

-- Source: datasets/customer_support/dataset-tickets-multi-lang3-4k.csv (4,000 rows, 17 cols)
CREATE TABLE IF NOT EXISTS raw.support_tickets_v3 (
    subject                            TEXT,
    body                               TEXT,
    answer                             TEXT,
    type                               TEXT,
    queue                              TEXT,
    priority                           TEXT,
    language                           TEXT,
    business_type                      TEXT,
    tag_1                              TEXT,
    tag_2                              TEXT,
    tag_3                              TEXT,
    tag_4                              TEXT,
    tag_5                              TEXT,
    tag_6                              TEXT,
    tag_7                              TEXT,
    tag_8                              TEXT,
    tag_9                              TEXT
);
COMMENT ON TABLE raw.support_tickets_v3 IS 'Multilingual customer support tickets snapshot 3-4k (en/de/es/fr/pt, 4,000 rows). Includes business_type and tag_9.';

-- Source: datasets/ecommerce_olist/olist_customers_dataset.csv (99,441 rows, 5 cols)
CREATE TABLE IF NOT EXISTS raw.olist_customers (
    customer_id                        TEXT,
    customer_unique_id                 TEXT,
    customer_zip_code_prefix           TEXT,
    customer_city                      TEXT,
    customer_state                     TEXT
);
COMMENT ON TABLE raw.olist_customers IS 'Olist customers. customer_zip_code_prefix kept as TEXT to preserve leading zeros.';

-- Source: datasets/ecommerce_olist/olist_geolocation_dataset.csv (1,000,163 rows, 5 cols)
CREATE TABLE IF NOT EXISTS raw.olist_geolocation (
    geolocation_zip_code_prefix        TEXT,
    geolocation_lat                    DOUBLE PRECISION,
    geolocation_lng                    DOUBLE PRECISION,
    geolocation_city                   TEXT,
    geolocation_state                  TEXT
);
COMMENT ON TABLE raw.olist_geolocation IS 'Olist geolocation points (1,000,163 rows; contains 261,831 exact duplicates preserved in raw).';

-- Source: datasets/ecommerce_olist/olist_order_items_dataset.csv (112,650 rows, 7 cols)
CREATE TABLE IF NOT EXISTS raw.olist_order_items (
    order_id                           TEXT,
    order_item_id                      INTEGER,
    product_id                         TEXT,
    seller_id                          TEXT,
    shipping_limit_date                TIMESTAMP,
    price                              NUMERIC(12,2),
    freight_value                      NUMERIC(12,2)
);
COMMENT ON TABLE raw.olist_order_items IS 'Olist order line items.';

-- Source: datasets/ecommerce_olist/olist_order_payments_dataset.csv (103,886 rows, 5 cols)
CREATE TABLE IF NOT EXISTS raw.olist_order_payments (
    order_id                           TEXT,
    payment_sequential                 INTEGER,
    payment_type                       TEXT,
    payment_installments               INTEGER,
    payment_value                      NUMERIC(12,2)
);
COMMENT ON TABLE raw.olist_order_payments IS 'Olist order payments (multiple payment rows per order supported).';

-- Source: datasets/ecommerce_olist/olist_order_reviews_dataset.csv (99,224 rows, 7 cols)
CREATE TABLE IF NOT EXISTS raw.olist_order_reviews (
    review_id                          TEXT,
    order_id                           TEXT,
    review_score                       SMALLINT,
    review_comment_title               TEXT,
    review_comment_message             TEXT,
    review_creation_date               TIMESTAMP,
    review_answer_timestamp            TIMESTAMP
);
COMMENT ON TABLE raw.olist_order_reviews IS 'Olist order reviews. Note: composite (review_id, order_id) is unique; review_id alone repeats.';

-- Source: datasets/ecommerce_olist/olist_orders_dataset.csv (99,441 rows, 8 cols)
CREATE TABLE IF NOT EXISTS raw.olist_orders (
    order_id                           TEXT,
    customer_id                        TEXT,
    order_status                       TEXT,
    order_purchase_timestamp           TIMESTAMP,
    order_approved_at                  TIMESTAMP,
    order_delivered_carrier_date       TIMESTAMP,
    order_delivered_customer_date      TIMESTAMP,
    order_estimated_delivery_date      TIMESTAMP
);
COMMENT ON TABLE raw.olist_orders IS 'Olist orders snapshot (Sep 2016 - Oct 2018). Raw source columns preserved verbatim.';

-- Source: datasets/ecommerce_olist/olist_products_dataset.csv (32,951 rows, 9 cols)
CREATE TABLE IF NOT EXISTS raw.olist_products (
    product_id                         TEXT,
    product_category_name              TEXT,
    product_name_lenght                INTEGER,
    product_description_lenght         INTEGER,
    product_photos_qty                 INTEGER,
    product_weight_g                   INTEGER,
    product_length_cm                  INTEGER,
    product_height_cm                  INTEGER,
    product_width_cm                   INTEGER
);
COMMENT ON TABLE raw.olist_products IS 'Olist products. Preserves source misspelled columns (product_name_lenght, product_description_lenght).';

-- Source: datasets/ecommerce_olist/olist_sellers_dataset.csv (3,095 rows, 4 cols)
CREATE TABLE IF NOT EXISTS raw.olist_sellers (
    seller_id                          TEXT,
    seller_zip_code_prefix             TEXT,
    seller_city                        TEXT,
    seller_state                       TEXT
);
COMMENT ON TABLE raw.olist_sellers IS 'Olist sellers. seller_zip_code_prefix kept as TEXT to preserve leading zeros.';

-- Source: datasets/ecommerce_olist/product_category_name_translation.csv (71 rows, 2 cols)
CREATE TABLE IF NOT EXISTS raw.olist_product_category_translation (
    product_category_name              TEXT,
    product_category_name_english      TEXT
);
COMMENT ON TABLE raw.olist_product_category_translation IS 'Portuguese-to-English product category mapping (71 rows).';

-- Source: datasets/financial_transactions/PS_20174392719_1491204439457_log.csv (6,362,620 rows, 11 cols)
CREATE TABLE IF NOT EXISTS raw.paysim_transactions (
    step                               INTEGER,
    type                               TEXT,
    amount                             NUMERIC(18,2),
    "nameOrig"                         TEXT,
    "oldbalanceOrg"                    NUMERIC(18,2),
    "newbalanceOrig"                   NUMERIC(18,2),
    "nameDest"                         TEXT,
    "oldbalanceDest"                   NUMERIC(18,2),
    "newbalanceDest"                   NUMERIC(18,2),
    "isFraud"                          SMALLINT,
    "isFlaggedFraud"                   SMALLINT
);
COMMENT ON TABLE raw.paysim_transactions IS 'PaySim synthetic mobile-money transactions (6,362,620 rows). NUMERIC(18,2) preserves exact decimal accuracy.';

-- Source: datasets/hr_analytics/WA_Fn-UseC_-HR-Employee-Attrition.csv (1,470 rows, 35 cols)
CREATE TABLE IF NOT EXISTS raw.ibm_hr_attrition (
    "Age"                              INTEGER,
    "Attrition"                        TEXT,
    "BusinessTravel"                   TEXT,
    "DailyRate"                        INTEGER,
    "Department"                       TEXT,
    "DistanceFromHome"                 INTEGER,
    "Education"                        SMALLINT,
    "EducationField"                   TEXT,
    "EmployeeCount"                    SMALLINT,
    "EmployeeNumber"                   INTEGER,
    "EnvironmentSatisfaction"          SMALLINT,
    "Gender"                           TEXT,
    "HourlyRate"                       INTEGER,
    "JobInvolvement"                   SMALLINT,
    "JobLevel"                         SMALLINT,
    "JobRole"                          TEXT,
    "JobSatisfaction"                  SMALLINT,
    "MaritalStatus"                    TEXT,
    "MonthlyIncome"                    INTEGER,
    "MonthlyRate"                      INTEGER,
    "NumCompaniesWorked"               SMALLINT,
    "Over18"                           TEXT,
    "OverTime"                         TEXT,
    "PercentSalaryHike"                SMALLINT,
    "PerformanceRating"                SMALLINT,
    "RelationshipSatisfaction"         SMALLINT,
    "StandardHours"                    SMALLINT,
    "StockOptionLevel"                 SMALLINT,
    "TotalWorkingYears"                SMALLINT,
    "TrainingTimesLastYear"            SMALLINT,
    "WorkLifeBalance"                  SMALLINT,
    "YearsAtCompany"                   SMALLINT,
    "YearsInCurrentRole"               SMALLINT,
    "YearsSinceLastPromotion"          SMALLINT,
    "YearsWithCurrManager"             SMALLINT
);
COMMENT ON TABLE raw.ibm_hr_attrition IS 'Fictional IBM HR employee attrition snapshot (1,470 rows). Attrition/Over18/OverTime kept as TEXT to preserve raw Yes/No/Y values.';

-- Source: datasets/nyc_taxi/taxi_zone_lookup.csv (265 rows, 4 cols)
CREATE TABLE IF NOT EXISTS raw.nyc_taxi_zones (
    "LocationID"                       INTEGER,
    "Borough"                          TEXT,
    "Zone"                             TEXT,
    service_zone                       TEXT
);
COMMENT ON TABLE raw.nyc_taxi_zones IS 'NYC TLC Taxi Zone lookup table (265 zones).';

-- Source: datasets/nyc_taxi/yellow_tripdata_2025-01.parquet (3,475,226 rows, 20 cols)
CREATE TABLE IF NOT EXISTS raw.nyc_taxi_trips (
    "VendorID"                         INTEGER,
    tpep_pickup_datetime               TIMESTAMP,
    tpep_dropoff_datetime              TIMESTAMP,
    passenger_count                    INTEGER,
    trip_distance                      NUMERIC(12,2),
    "RatecodeID"                       INTEGER,
    store_and_fwd_flag                 TEXT,
    "PULocationID"                     INTEGER,
    "DOLocationID"                     INTEGER,
    payment_type                       SMALLINT,
    fare_amount                        NUMERIC(12,2),
    extra                              NUMERIC(12,2),
    mta_tax                            NUMERIC(12,2),
    tip_amount                         NUMERIC(12,2),
    tolls_amount                       NUMERIC(12,2),
    improvement_surcharge              NUMERIC(12,2),
    total_amount                       NUMERIC(12,2),
    congestion_surcharge               NUMERIC(12,2),
    "Airport_fee"                      NUMERIC(12,2),
    cbd_congestion_fee                 NUMERIC(12,2)
);
COMMENT ON TABLE raw.nyc_taxi_trips IS 'NYC Yellow Taxi trip records (Jan 2025 file; includes 22 pickups & 1,811 dropoffs outside Jan 2025, preserved verbatim).';
