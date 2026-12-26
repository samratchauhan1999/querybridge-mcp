# Data Dictionary — `financial_transactions`

## `raw.paysim_transactions`
- Source file: [PS_20174392719_1491204439457_log.csv](../../datasets/financial_transactions/PS_20174392719_1491204439457_log.csv)
- Rows: **6,362,620** | Columns: **11** | Exact duplicate rows: **0**
- Note: PaySim synthetic mobile-money transactions (6,362,620 rows). NUMERIC(18,2) preserves exact decimal accuracy.

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `step` | `BIGINT` | `INTEGER` | 0 | 0.00% | 743 | `1` | `743` | `1` |
| `type` | `VARCHAR` | `TEXT` | 0 | 0.00% | 5 | `CASH_IN` | `TRANSFER` | `CASH_OUT`, `DEBIT` |
| `amount` | `DOUBLE` | `NUMERIC(18,2)` | 0 | 0.00% | 5,316,900 | `0.0` | `92445516.64` | `9839.64`, `181.0` |
| `nameOrig` | `VARCHAR` | `TEXT` | 0 | 0.00% | 6,353,307 | `C1000000639` | `C999999784` | `C1716932897`, `C905080434` |
| `oldbalanceOrg` | `DOUBLE` | `NUMERIC(18,2)` | 0 | 0.00% | 1,845,844 | `0.0` | `59585040.37` | `21249.0`, `181.0` |
| `newbalanceOrig` | `DOUBLE` | `NUMERIC(18,2)` | 0 | 0.00% | 2,682,586 | `0.0` | `49585040.37` | `160296.36`, `0.0` |
| `nameDest` | `VARCHAR` | `TEXT` | 0 | 0.00% | 2,722,362 | `C1000004082` | `M999999784` | `M2044282225`, `M1230701703` |
| `oldbalanceDest` | `DOUBLE` | `NUMERIC(18,2)` | 0 | 0.00% | 3,614,697 | `0.0` | `356015889.35` | `0.0`, `10845.0` |
| `newbalanceDest` | `DOUBLE` | `NUMERIC(18,2)` | 0 | 0.00% | 3,555,499 | `0.0` | `356179278.92` | `0.0`, `51513.44` |
| `isFraud` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 2 | `0` | `1` | `0`, `1` |
| `isFlaggedFraud` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 2 | `0` | `1` | `0` |
