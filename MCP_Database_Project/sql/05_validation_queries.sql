-- =============================================================================
-- QueryBridge - Post-Load Validation Queries
-- =============================================================================
-- Compare PostgreSQL raw schema counts and key/referential integrity against
-- profiling/profile_summary.json after ingestion.
-- =============================================================================

-- 1. Expected vs actual row counts
SELECT table_name, actual_rows, expected_rows, (actual_rows - expected_rows) AS diff
FROM (
    SELECT 'support_tickets_v5' AS table_name, (SELECT COUNT(*) FROM raw.support_tickets_v5) AS actual_rows, 28587::bigint AS expected_rows UNION ALL
    SELECT 'support_tickets_de_norm' AS table_name, (SELECT COUNT(*) FROM raw.support_tickets_de_norm) AS actual_rows, 2125::bigint AS expected_rows UNION ALL
    SELECT 'support_tickets_de_norm_50_5_2' AS table_name, (SELECT COUNT(*) FROM raw.support_tickets_de_norm_50_5_2) AS actual_rows, 13178::bigint AS expected_rows UNION ALL
    SELECT 'support_tickets_v4' AS table_name, (SELECT COUNT(*) FROM raw.support_tickets_v4) AS actual_rows, 20000::bigint AS expected_rows UNION ALL
    SELECT 'support_tickets_v3' AS table_name, (SELECT COUNT(*) FROM raw.support_tickets_v3) AS actual_rows, 4000::bigint AS expected_rows UNION ALL
    SELECT 'olist_customers' AS table_name, (SELECT COUNT(*) FROM raw.olist_customers) AS actual_rows, 99441::bigint AS expected_rows UNION ALL
    SELECT 'olist_geolocation' AS table_name, (SELECT COUNT(*) FROM raw.olist_geolocation) AS actual_rows, 1000163::bigint AS expected_rows UNION ALL
    SELECT 'olist_order_items' AS table_name, (SELECT COUNT(*) FROM raw.olist_order_items) AS actual_rows, 112650::bigint AS expected_rows UNION ALL
    SELECT 'olist_order_payments' AS table_name, (SELECT COUNT(*) FROM raw.olist_order_payments) AS actual_rows, 103886::bigint AS expected_rows UNION ALL
    SELECT 'olist_order_reviews' AS table_name, (SELECT COUNT(*) FROM raw.olist_order_reviews) AS actual_rows, 99224::bigint AS expected_rows UNION ALL
    SELECT 'olist_orders' AS table_name, (SELECT COUNT(*) FROM raw.olist_orders) AS actual_rows, 99441::bigint AS expected_rows UNION ALL
    SELECT 'olist_products' AS table_name, (SELECT COUNT(*) FROM raw.olist_products) AS actual_rows, 32951::bigint AS expected_rows UNION ALL
    SELECT 'olist_sellers' AS table_name, (SELECT COUNT(*) FROM raw.olist_sellers) AS actual_rows, 3095::bigint AS expected_rows UNION ALL
    SELECT 'olist_product_category_translation' AS table_name, (SELECT COUNT(*) FROM raw.olist_product_category_translation) AS actual_rows, 71::bigint AS expected_rows UNION ALL
    SELECT 'paysim_transactions' AS table_name, (SELECT COUNT(*) FROM raw.paysim_transactions) AS actual_rows, 6362620::bigint AS expected_rows UNION ALL
    SELECT 'ibm_hr_attrition' AS table_name, (SELECT COUNT(*) FROM raw.ibm_hr_attrition) AS actual_rows, 1470::bigint AS expected_rows UNION ALL
    SELECT 'nyc_taxi_zones' AS table_name, (SELECT COUNT(*) FROM raw.nyc_taxi_zones) AS actual_rows, 265::bigint AS expected_rows UNION ALL
    SELECT 'nyc_taxi_trips' AS table_name, (SELECT COUNT(*) FROM raw.nyc_taxi_trips) AS actual_rows, 3475226::bigint AS expected_rows
) t
ORDER BY table_name;

-- 2. Candidate PK uniqueness checks (should return 0 duplicate_rows for valid PKs)
SELECT 'olist_orders(order_id)' AS check_name, COUNT(*) - COUNT(DISTINCT order_id) AS dup_keys FROM raw.olist_orders
UNION ALL SELECT 'olist_customers(customer_id)', COUNT(*) - COUNT(DISTINCT customer_id) FROM raw.olist_customers
UNION ALL SELECT 'olist_products(product_id)', COUNT(*) - COUNT(DISTINCT product_id) FROM raw.olist_products
UNION ALL SELECT 'olist_sellers(seller_id)', COUNT(*) - COUNT(DISTINCT seller_id) FROM raw.olist_sellers
UNION ALL SELECT 'olist_order_items(order_id,order_item_id)', COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT order_id, order_item_id FROM raw.olist_order_items) x) FROM raw.olist_order_items
UNION ALL SELECT 'olist_order_payments(order_id,payment_sequential)', COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT order_id, payment_sequential FROM raw.olist_order_payments) x) FROM raw.olist_order_payments
UNION ALL SELECT 'olist_order_reviews(review_id,order_id)', COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT review_id, order_id FROM raw.olist_order_reviews) x) FROM raw.olist_order_reviews
UNION ALL SELECT 'olist_product_category_translation(product_category_name)', COUNT(*) - COUNT(DISTINCT product_category_name) FROM raw.olist_product_category_translation
UNION ALL SELECT 'ibm_hr_attrition(EmployeeNumber)', COUNT(*) - COUNT(DISTINCT "EmployeeNumber") FROM raw.ibm_hr_attrition
UNION ALL SELECT 'nyc_taxi_zones(LocationID)', COUNT(*) - COUNT(DISTINCT "LocationID") FROM raw.nyc_taxi_zones;

-- 3. Validated FK orphan checks (expected 0 orphans)
SELECT 'orders.customer_id -> customers' AS fk, COUNT(*) AS orphans FROM raw.olist_orders o WHERE NOT EXISTS (SELECT 1 FROM raw.olist_customers c WHERE c.customer_id = o.customer_id)
UNION ALL SELECT 'order_items.order_id -> orders', COUNT(*) FROM raw.olist_order_items i WHERE NOT EXISTS (SELECT 1 FROM raw.olist_orders o WHERE o.order_id = i.order_id)
UNION ALL SELECT 'order_items.product_id -> products', COUNT(*) FROM raw.olist_order_items i WHERE NOT EXISTS (SELECT 1 FROM raw.olist_products p WHERE p.product_id = i.product_id)
UNION ALL SELECT 'order_items.seller_id -> sellers', COUNT(*) FROM raw.olist_order_items i WHERE NOT EXISTS (SELECT 1 FROM raw.olist_sellers s WHERE s.seller_id = i.seller_id)
UNION ALL SELECT 'order_payments.order_id -> orders', COUNT(*) FROM raw.olist_order_payments p WHERE NOT EXISTS (SELECT 1 FROM raw.olist_orders o WHERE o.order_id = p.order_id)
UNION ALL SELECT 'order_reviews.order_id -> orders', COUNT(*) FROM raw.olist_order_reviews r WHERE NOT EXISTS (SELECT 1 FROM raw.olist_orders o WHERE o.order_id = r.order_id)
UNION ALL SELECT 'nyc_taxi_trips.PULocationID -> zones', COUNT(*) FROM raw.nyc_taxi_trips t WHERE NOT EXISTS (SELECT 1 FROM raw.nyc_taxi_zones z WHERE z."LocationID" = t."PULocationID")
UNION ALL SELECT 'nyc_taxi_trips.DOLocationID -> zones', COUNT(*) FROM raw.nyc_taxi_trips t WHERE NOT EXISTS (SELECT 1 FROM raw.nyc_taxi_zones z WHERE z."LocationID" = t."DOLocationID");

-- 4. Known non-zero orphan/boundary checks (verify counts match profiling baseline)
SELECT 'products_missing_category' AS check_name, COUNT(*) AS cnt FROM raw.olist_products WHERE product_category_name IS NULL
UNION ALL SELECT 'nyc_pickup_outside_jan_2025', COUNT(*) FROM raw.nyc_taxi_trips WHERE tpep_pickup_datetime < '2025-01-01' OR tpep_pickup_datetime >= '2025-02-01'
UNION ALL SELECT 'nyc_dropoff_outside_jan_2025', COUNT(*) FROM raw.nyc_taxi_trips WHERE tpep_dropoff_datetime < '2025-01-01' OR tpep_dropoff_datetime >= '2025-02-01'
UNION ALL SELECT 'nyc_negative_fare_amount', COUNT(*) FROM raw.nyc_taxi_trips WHERE fare_amount < 0
UNION ALL SELECT 'paysim_isFraud_1', COUNT(*) FROM raw.paysim_transactions WHERE "isFraud" = 1;
