# Dataset Inventory

Generated: `2026-12-25T18:39:19.730911+00:00`  
Total files: **19** | Total size: **950,206,876 bytes (906.19 MiB)**

All source files under `datasets/` remain unmodified with original filenames and columns preserved.

| Dataset | File | Format | Size (MiB) | Rows | Cols | Target `raw` table | Refresh Strategy | SHA-256 (first 16 hex) |
|---|---|---|---:|---:|---:|---|---|---|
| `adventureworks` | [AdventureWorks2022.bak](../datasets/adventureworks/AdventureWorks2022.bak) | `bak` | 200.12 | N/A | N/A | *(SQL Server restore first)* | `versioned_backup_migration` | `d17567adb1521f97…` |
| `customer_support` | [aa_dataset-tickets-multi-lang-5-2-50-version.csv](../datasets/customer_support/aa_dataset-tickets-multi-lang-5-2-50-version.csv) | `csv` | 24.79 | 28,587 | 16 | `raw.support_tickets_v5` | `separate_versioned_snapshots` | `f187c090e59581c2…` |
| `customer_support` | [dataset-tickets-german_normalized.csv](../datasets/customer_support/dataset-tickets-german_normalized.csv) | `csv` | 1.19 | 2,125 | 5 | `raw.support_tickets_de_norm` | `separate_versioned_snapshots` | `80b63df950c0b831…` |
| `customer_support` | [dataset-tickets-german_normalized_50_5_2.csv](../datasets/customer_support/dataset-tickets-german_normalized_50_5_2.csv) | `csv` | 7.94 | 13,178 | 5 | `raw.support_tickets_de_norm_50_5_2` | `separate_versioned_snapshots` | `22580337aed864d8…` |
| `customer_support` | [dataset-tickets-multi-lang-4-20k.csv](../datasets/customer_support/dataset-tickets-multi-lang-4-20k.csv) | `csv` | 17.93 | 20,000 | 15 | `raw.support_tickets_v4` | `separate_versioned_snapshots` | `9be3bf810584fe01…` |
| `customer_support` | [dataset-tickets-multi-lang3-4k.csv](../datasets/customer_support/dataset-tickets-multi-lang3-4k.csv) | `csv` | 6.56 | 4,000 | 17 | `raw.support_tickets_v3` | `separate_versioned_snapshots` | `9aae7120cf459fc2…` |
| `ecommerce_olist` | [olist_customers_dataset.csv](../datasets/ecommerce_olist/olist_customers_dataset.csv) | `csv` | 8.62 | 99,441 | 5 | `raw.olist_customers` | `versioned_snapshot` | `983a422239e1712d…` |
| `ecommerce_olist` | [olist_geolocation_dataset.csv](../datasets/ecommerce_olist/olist_geolocation_dataset.csv) | `csv` | 58.44 | 1,000,163 | 5 | `raw.olist_geolocation` | `versioned_snapshot` | `b514f6fc991b9566…` |
| `ecommerce_olist` | [olist_order_items_dataset.csv](../datasets/ecommerce_olist/olist_order_items_dataset.csv) | `csv` | 14.72 | 112,650 | 7 | `raw.olist_order_items` | `versioned_snapshot` | `0bc4d068c4fe38cb…` |
| `ecommerce_olist` | [olist_order_payments_dataset.csv](../datasets/ecommerce_olist/olist_order_payments_dataset.csv) | `csv` | 5.51 | 103,886 | 5 | `raw.olist_order_payments` | `versioned_snapshot` | `4f713964f2815dbb…` |
| `ecommerce_olist` | [olist_order_reviews_dataset.csv](../datasets/ecommerce_olist/olist_order_reviews_dataset.csv) | `csv` | 13.78 | 99,224 | 7 | `raw.olist_order_reviews` | `versioned_snapshot` | `012b61c7593e34f5…` |
| `ecommerce_olist` | [olist_orders_dataset.csv](../datasets/ecommerce_olist/olist_orders_dataset.csv) | `csv` | 16.84 | 99,441 | 8 | `raw.olist_orders` | `versioned_snapshot` | `8df58ef3d2d7e994…` |
| `ecommerce_olist` | [olist_products_dataset.csv](../datasets/ecommerce_olist/olist_products_dataset.csv) | `csv` | 2.27 | 32,951 | 9 | `raw.olist_products` | `versioned_snapshot` | `3e6569628a17fbc7…` |
| `ecommerce_olist` | [olist_sellers_dataset.csv](../datasets/ecommerce_olist/olist_sellers_dataset.csv) | `csv` | 0.17 | 3,095 | 4 | `raw.olist_sellers` | `versioned_snapshot` | `1f643d2b950373b8…` |
| `ecommerce_olist` | [product_category_name_translation.csv](../datasets/ecommerce_olist/product_category_name_translation.csv) | `csv` | 0.00 | 71 | 2 | `raw.olist_product_category_translation` | `versioned_snapshot` | `a81f0d1f27b27e72…` |
| `financial_transactions` | [PS_20174392719_1491204439457_log.csv](../datasets/financial_transactions/PS_20174392719_1491204439457_log.csv) | `csv` | 470.67 | 6,362,620 | 11 | `raw.paysim_transactions` | `versioned_snapshot` | `16910f90577b0d98…` |
| `hr_analytics` | [WA_Fn-UseC_-HR-Employee-Attrition.csv](../datasets/hr_analytics/WA_Fn-UseC_-HR-Employee-Attrition.csv) | `csv` | 0.22 | 1,470 | 35 | `raw.ibm_hr_attrition` | `versioned_snapshot` | `a5c31e38bd7fafc9…` |
| `nyc_taxi` | [taxi_zone_lookup.csv](../datasets/nyc_taxi/taxi_zone_lookup.csv) | `csv` | 0.01 | 265 | 4 | `raw.nyc_taxi_zones` | `monthly_file` | `1a99e105092230f8…` |
| `nyc_taxi` | [yellow_tripdata_2025-01.parquet](../datasets/nyc_taxi/yellow_tripdata_2025-01.parquet) | `parquet` | 56.42 | 3,475,226 | 20 | `raw.nyc_taxi_trips` | `monthly_file` | `9af277e4c0d3f9de…` |

## Full SHA-256 Checksums

Full checksums are also stored in [profile_summary.json](../profiling/profile_summary.json) for automated integrity checks.

| Relative Path | SHA-256 |
|---|---|
| `datasets/adventureworks/AdventureWorks2022.bak` | `d17567adb1521f972e1dc183a7216cea869c4580b5d75632425bcadbaf82ce5e` |
| `datasets/customer_support/aa_dataset-tickets-multi-lang-5-2-50-version.csv` | `f187c090e59581c2bbf3aa1377c8db4dd647464ecf2ae51bf8966e42e0ed6bc0` |
| `datasets/customer_support/dataset-tickets-german_normalized.csv` | `80b63df950c0b831971381b9c6ee064633f49095654c0fd8cb8818390cbc2ee8` |
| `datasets/customer_support/dataset-tickets-german_normalized_50_5_2.csv` | `22580337aed864d8c0485f16a7fe683d48d8adfc3af0cd1a6fe1e240f728735f` |
| `datasets/customer_support/dataset-tickets-multi-lang-4-20k.csv` | `9be3bf810584fe01e8e83383e83dfd33f4c3910938ecad03ef151da79d8f0635` |
| `datasets/customer_support/dataset-tickets-multi-lang3-4k.csv` | `9aae7120cf459fc27561febe29c7757c6d222bfebff50e8baa868991e57b87d1` |
| `datasets/ecommerce_olist/olist_customers_dataset.csv` | `983a422239e1712ded753b3bf9ecf47dc73f144d306029dcfa99e70a226883d2` |
| `datasets/ecommerce_olist/olist_geolocation_dataset.csv` | `b514f6fc991b9566aeba02aa5d67e2c3630f034b60a0e05aa0d082a3b66d88d6` |
| `datasets/ecommerce_olist/olist_order_items_dataset.csv` | `0bc4d068c4fe38cbb01bd90e8746e3c613fe7b4baef75fab7b0e329701c3e279` |
| `datasets/ecommerce_olist/olist_order_payments_dataset.csv` | `4f713964f2815dbbaa40b9488268c55aac3627bfce5aa96cf58d1f3616de3cc0` |
| `datasets/ecommerce_olist/olist_order_reviews_dataset.csv` | `012b61c7593e34f51fa614efdf802b9c7056ce6aae5307ddb93236e7cfc797d7` |
| `datasets/ecommerce_olist/olist_orders_dataset.csv` | `8df58ef3d2d7e9944010f7beecd9b75367f5588ec6e3c91cec19ae3345ef9ecf` |
| `datasets/ecommerce_olist/olist_products_dataset.csv` | `3e6569628a17fbc75fd206ee357b59e20364b9afa90f5b6cd5b4d624c58aa9cc` |
| `datasets/ecommerce_olist/olist_sellers_dataset.csv` | `1f643d2b950373b85735e7794b20986f528d7a000432e7c6f9bcbb44d0846a0e` |
| `datasets/ecommerce_olist/product_category_name_translation.csv` | `a81f0d1f27b27e7293f761bc79e3ce8f348ee39c4b3ed3e49bde38f478586278` |
| `datasets/financial_transactions/PS_20174392719_1491204439457_log.csv` | `16910f90577b0d981bf8ff289714510bb89bc71bff7d3f220f024e287e4eea6b` |
| `datasets/hr_analytics/WA_Fn-UseC_-HR-Employee-Attrition.csv` | `a5c31e38bd7fafc9bc333884eb181b06b41b8e5e488e8f7ccb27199fb3be7659` |
| `datasets/nyc_taxi/taxi_zone_lookup.csv` | `1a99e105092230f8620f301edcca7f80d3080642ff404d28ed957d3fa222c8ed` |
| `datasets/nyc_taxi/yellow_tripdata_2025-01.parquet` | `9af277e4c0d3f9deb30644da822981e1e7df6af58313170fd3aa8a474485488a` |
