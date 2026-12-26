# Data Dictionary — `nyc_taxi`

## `raw.nyc_taxi_zones`
- Source file: [taxi_zone_lookup.csv](../../datasets/nyc_taxi/taxi_zone_lookup.csv)
- Rows: **265** | Columns: **4** | Exact duplicate rows: **0**
- Note: NYC TLC Taxi Zone lookup table (265 zones).

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `LocationID` | `BIGINT` | `INTEGER` | 0 | 0.00% | 265 | `1` | `265` | `3`, `11` |
| `Borough` | `VARCHAR` | `TEXT` | 0 | 0.00% | 8 | `Bronx` | `Unknown` | `Bronx`, `Manhattan` |
| `Zone` | `VARCHAR` | `TEXT` | 0 | 0.00% | 262 | — | — | `Astoria`, `Auburndale` |
| `service_zone` | `VARCHAR` | `TEXT` | 0 | 0.00% | 5 | `Airports` | `Yellow Zone` | `Boro Zone`, `EWR` |

## `raw.nyc_taxi_trips`
- Source file: [yellow_tripdata_2025-01.parquet](../../datasets/nyc_taxi/yellow_tripdata_2025-01.parquet)
- Rows: **3,475,226** | Columns: **20** | Exact duplicate rows: **0**
- Note: NYC Yellow Taxi trip records (Jan 2025 file; includes 22 pickups & 1,811 dropoffs outside Jan 2025, preserved verbatim).

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `VendorID` | `INTEGER` | `INTEGER` | 0 | 0.00% | 4 | `1` | `7` | `1`, `2` |
| `tpep_pickup_datetime` | `TIMESTAMP` | `TIMESTAMP` | 0 | 0.00% | 1,672,077 | `2024-12-31 20:47:55` | `2025-02-01 00:00:44` | `2025-01-01 00:44:04`, `2025-01-01 00:48:24` |
| `tpep_dropoff_datetime` | `TIMESTAMP` | `TIMESTAMP` | 0 | 0.00% | 1,671,993 | `2024-12-18 07:52:40` | `2025-02-01 23:44:11` | `2025-01-01 00:26:59`, `2025-01-01 00:25:06` |
| `passenger_count` | `BIGINT` | `INTEGER` | 540,149 | 15.54% | 10 | `0` | `9` | `0`, `2` |
| `trip_distance` | `DOUBLE` | `NUMERIC(12,2)` | 0 | 0.00% | 4,545 | `0.0` | `276423.57` | `0.52`, `2.5` |
| `RatecodeID` | `BIGINT` | `INTEGER` | 540,149 | 15.54% | 7 | `1` | `99` | `1` |
| `store_and_fwd_flag` | `VARCHAR` | `TEXT` | 540,149 | 15.54% | 2 | `N` | `Y` | `N` |
| `PULocationID` | `INTEGER` | `INTEGER` | 0 | 0.00% | 261 | `1` | `265` | `236`, `239` |
| `DOLocationID` | `INTEGER` | `INTEGER` | 0 | 0.00% | 260 | `1` | `265` | `237`, `116` |
| `payment_type` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 6 | `0` | `5` | `1`, `2` |
| `fare_amount` | `DOUBLE` | `NUMERIC(12,2)` | 0 | 0.00% | 11,538 | `-900.0` | `863372.12` | `5.1`, `11.4` |
| `extra` | `DOUBLE` | `NUMERIC(12,2)` | 0 | 0.00% | 77 | `-7.5` | `15.0` | `-1.0`, `3.5` |
| `mta_tax` | `DOUBLE` | `NUMERIC(12,2)` | 0 | 0.00% | 9 | `-0.5` | `10.5` | `-0.5`, `0.5` |
| `tip_amount` | `DOUBLE` | `NUMERIC(12,2)` | 0 | 0.00% | 4,197 | `-86.0` | `400.0` | `4.25`, `10.0` |
| `tolls_amount` | `DOUBLE` | `NUMERIC(12,2)` | 0 | 0.00% | 1,234 | `-126.94` | `170.94` | `0.0` |
| `improvement_surcharge` | `DOUBLE` | `NUMERIC(12,2)` | 0 | 0.00% | 4 | `-1.0` | `1.0` | `-1.0`, `1.0` |
| `total_amount` | `DOUBLE` | `NUMERIC(12,2)` | 0 | 0.00% | 21,995 | `-901.0` | `863380.37` | `24.1`, `19.2` |
| `congestion_surcharge` | `DOUBLE` | `NUMERIC(12,2)` | 540,149 | 15.54% | 3 | `-2.5` | `2.5` | `2.5`, `0.0` |
| `Airport_fee` | `DOUBLE` | `NUMERIC(12,2)` | 540,149 | 15.54% | 7 | `-1.75` | `6.75` | `0.0` |
| `cbd_congestion_fee` | `DOUBLE` | `NUMERIC(12,2)` | 0 | 0.00% | 3 | `-0.75` | `0.75` | `0.0` |
