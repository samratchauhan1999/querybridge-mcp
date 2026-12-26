# Dataset sources and intended locations

| Dataset | Source | Local folder | Access / format | Purpose |
|---|---|---|---|---|
| Brazilian E-Commerce (Olist) | https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce | `datasets/ecommerce_olist/` | Kaggle CLI; ZIP containing CSVs | Relational joins, orders, products, sellers, payments, reviews, geography |
| IBM HR Analytics Attrition | https://www.kaggle.com/datasets/pavansubhasht/ibm-hr-analytics-attrition-dataset | `datasets/hr_analytics/` | Kaggle CLI; CSV | HR filtering, grouping and descriptive analytics |
| PaySim | https://www.kaggle.com/datasets/ealaxi/paysim1 | `datasets/financial_transactions/` | Kaggle CLI; large CSV archive | High-volume transactions, aggregations and performance tests |
| Multilingual Customer Support Tickets | https://www.kaggle.com/datasets/tobiasbueck/multilingual-customer-support-tickets | `datasets/customer_support/` | Kaggle CLI; dataset files | Text columns, ticket categories, priorities and search |
| AdventureWorks 2022 OLTP | https://github.com/microsoft/sql-server-samples/releases/tag/adventureworks | `datasets/adventureworks/` | Official `.bak` SQL Server backup | Enterprise relational schema and multi-domain joins |
| NYC Yellow Taxi, January 2025 | https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page | `datasets/nyc_taxi/` | Official Parquet + CSV lookup | Time-series queries, location joins and larger data volumes |

## Direct public download URLs used by the script

- AdventureWorks 2022: https://github.com/Microsoft/sql-server-samples/releases/download/adventureworks/AdventureWorks2022.bak
- NYC Yellow Taxi January 2025: https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet
- NYC Taxi Zone Lookup: https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv

Kaggle downloads may require login/API authentication and acceptance of the dataset page's terms. Check each page's current license before reuse or redistribution. The archive is intended for local learning and development, not redistribution of third-party raw data.
