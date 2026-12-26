# Entity-Relationship Diagrams

Relationships below are grounded directly in the referential-integrity validation results recorded in [DATA_PROFILING_REPORT.md](DATA_PROFILING_REPORT.md). Only relationships validated with **0 orphans** are marked as clean relational FKs.

## 1. Olist Brazilian E-Commerce (`raw.olist_*`)

```mermaid
erDiagram
    olist_customers {
        text customer_id PK "UNIQUE, 0 nulls"
        text customer_unique_id "repeats for multi-order buyers"
        text customer_zip_code_prefix "TEXT (preserves leading zeros)"
        text customer_city
        text customer_state
    }
    olist_orders {
        text order_id PK "UNIQUE, 0 nulls"
        text customer_id FK "0 orphans"
        text order_status
        timestamp order_purchase_timestamp
        timestamp order_approved_at
        timestamp order_delivered_carrier_date
        timestamp order_delivered_customer_date
        timestamp order_estimated_delivery_date
    }
    olist_order_items {
        text order_id PK,FK "0 orphans"
        integer order_item_id PK
        text product_id FK "0 orphans"
        text seller_id FK "0 orphans"
        timestamp shipping_limit_date
        numeric price
        numeric freight_value
    }
    olist_order_payments {
        text order_id PK,FK "0 orphans"
        integer payment_sequential PK
        text payment_type
        integer payment_installments
        numeric payment_value
    }
    olist_order_reviews {
        text review_id PK "NOT unique alone (814 dups)"
        text order_id PK,FK "composite PK unique; 0 orphans"
        smallint review_score
        text review_comment_title
        text review_comment_message
        timestamp review_creation_date
        timestamp review_answer_timestamp
    }
    olist_products {
        text product_id PK "UNIQUE, 0 nulls"
        text product_category_name "610 NULLs; 13 untranslated"
        integer product_name_lenght "source typo preserved"
        integer product_description_lenght "source typo preserved"
        integer product_photos_qty
        integer product_weight_g
        integer product_length_cm
        integer product_height_cm
        integer product_width_cm
    }
    olist_sellers {
        text seller_id PK "UNIQUE, 0 nulls"
        text seller_zip_code_prefix "TEXT (preserves leading zeros)"
        text seller_city
        text seller_state
    }
    olist_product_category_translation {
        text product_category_name PK "UNIQUE, 71 rows"
        text product_category_name_english
    }
    olist_geolocation {
        text geolocation_zip_code_prefix "NOT unique (19,015 distinct / 1M rows)"
        double geolocation_lat
        double geolocation_lng
        text geolocation_city
        text geolocation_state
    }

    olist_customers ||--|| olist_orders : "customer_id (0 orphans)"
    olist_orders ||--o{ olist_order_items : "order_id (0 orphans)"
    olist_orders ||--o{ olist_order_payments : "order_id (0 orphans)"
    olist_orders ||--o{ olist_order_reviews : "order_id (0 orphans)"
    olist_products ||--o{ olist_order_items : "product_id (0 orphans)"
    olist_sellers ||--o{ olist_order_items : "seller_id (0 orphans)"
    olist_product_category_translation ||..o{ olist_products : "product_category_name (13 orphans, 610 NULL)"
    olist_geolocation }o..o{ olist_customers : "zip prefix (278 orphans; N:N raw)"
    olist_geolocation }o..o{ olist_sellers : "zip prefix (7 orphans; N:N raw)"
```

> Dotted lines (`..`) mark relationships that have orphans or non-unique keys in the raw layer and should **not** be enforced as strict PostgreSQL `FOREIGN KEY` constraints without an approved curated aggregation/mapping.

## 2. NYC Yellow Taxi (`raw.nyc_taxi_*`)

```mermaid
erDiagram
    nyc_taxi_zones {
        integer LocationID PK "UNIQUE, 265 rows"
        text Borough
        text Zone
        text service_zone
    }
    nyc_taxi_trips {
        integer VendorID
        timestamp tpep_pickup_datetime
        timestamp tpep_dropoff_datetime
        integer passenger_count
        numeric trip_distance
        integer RatecodeID
        text store_and_fwd_flag
        integer PULocationID FK "0 orphans"
        integer DOLocationID FK "0 orphans"
        smallint payment_type
        numeric fare_amount
        numeric total_amount
        numeric cbd_congestion_fee
    }

    nyc_taxi_zones ||--o{ nyc_taxi_trips : "LocationID = PULocationID (0 orphans)"
    nyc_taxi_zones ||--o{ nyc_taxi_trips : "LocationID = DOLocationID (0 orphans)"
```

## 3. Standalone Tables & Logical PostgreSQL Layers

```mermaid
flowchart LR
    SRC["datasets/ (Raw untouched files)"] -->|"COPY / DuckDB"| RAW["raw schema (18 tables)"]
    RAW --> STG["staging schema (validation & reconciliation)"]
    STG --> CUR["curated schema (approved future views/tables)"]
    META["metadata schema (registry, history, schema_versions, v_*)"] -.-> RAW
    META -.-> CUR
    MCP["QueryBridge MCP (querybridge_mcp_ro)"] -->|"SELECT only"| CUR
    MCP -->|"SELECT only"| RAW
    MCP -->|"SELECT only"| META
```

- `raw.ibm_hr_attrition`: standalone table, validated PK `EmployeeNumber` (1,470 rows).
- `raw.paysim_transactions`: standalone synthetic log (6,362,620 rows; no single-column natural PK).
- `raw.support_tickets_*`: **5 independent versioned snapshot tables** — intentionally not merged or linked until a schema mapping is approved.
- `AdventureWorks2022.bak`: will produce its own enterprise ER diagram after SQL Server restoration.
