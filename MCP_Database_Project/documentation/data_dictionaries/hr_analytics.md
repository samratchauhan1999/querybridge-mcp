# Data Dictionary — `hr_analytics`

## `raw.ibm_hr_attrition`
- Source file: [WA_Fn-UseC_-HR-Employee-Attrition.csv](../../datasets/hr_analytics/WA_Fn-UseC_-HR-Employee-Attrition.csv)
- Rows: **1,470** | Columns: **35** | Exact duplicate rows: **0**
- Note: Fictional IBM HR employee attrition snapshot (1,470 rows). Attrition/Over18/OverTime kept as TEXT to preserve raw Yes/No/Y values.

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `Age` | `BIGINT` | `INTEGER` | 0 | 0.00% | 43 | `18` | `60` | `49`, `33` |
| `Attrition` | `BOOLEAN` | `TEXT` | 0 | 0.00% | 2 | `False` | `True` | `False`, `True` |
| `BusinessTravel` | `VARCHAR` | `TEXT` | 0 | 0.00% | 3 | `Non-Travel` | `Travel_Rarely` | `Travel_Frequently`, `Travel_Rarely` |
| `DailyRate` | `BIGINT` | `INTEGER` | 0 | 0.00% | 886 | `102` | `1499` | `279`, `1373` |
| `Department` | `VARCHAR` | `TEXT` | 0 | 0.00% | 3 | `Human Resources` | `Sales` | `Sales`, `Research & Development` |
| `DistanceFromHome` | `BIGINT` | `INTEGER` | 0 | 0.00% | 29 | `1` | `29` | `1`, `23` |
| `Education` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 5 | `1` | `5` | `1`, `3` |
| `EducationField` | `VARCHAR` | `TEXT` | 0 | 0.00% | 6 | `Human Resources` | `Technical Degree` | `Life Sciences`, `Medical` |
| `EmployeeCount` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 1 | `1` | `1` | `1` |
| `EmployeeNumber` | `BIGINT` | `INTEGER` | 0 | 0.00% | 1,470 | `1` | `2068` | `1`, `10` |
| `EnvironmentSatisfaction` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 4 | `1` | `4` | `1`, `3` |
| `Gender` | `VARCHAR` | `TEXT` | 0 | 0.00% | 2 | `Female` | `Male` | `Female`, `Male` |
| `HourlyRate` | `BIGINT` | `INTEGER` | 0 | 0.00% | 71 | `30` | `100` | `94`, `61` |
| `JobInvolvement` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 4 | `1` | `4` | `1`, `3` |
| `JobLevel` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 5 | `1` | `5` | `1`, `3` |
| `JobRole` | `VARCHAR` | `TEXT` | 0 | 0.00% | 9 | `Healthcare Representative` | `Sales Representative` | `Sales Executive`, `Manager` |
| `JobSatisfaction` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 4 | `1` | `4` | `1`, `3` |
| `MaritalStatus` | `VARCHAR` | `TEXT` | 0 | 0.00% | 3 | `Divorced` | `Single` | `Single`, `Married` |
| `MonthlyIncome` | `BIGINT` | `INTEGER` | 0 | 0.00% | 1,349 | `1009` | `19999` | `5993`, `2670` |
| `MonthlyRate` | `BIGINT` | `INTEGER` | 0 | 0.00% | 1,427 | `2094` | `26999` | `16632`, `12682` |
| `NumCompaniesWorked` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 10 | `0` | `9` | `9`, `0` |
| `Over18` | `VARCHAR` | `TEXT` | 0 | 0.00% | 1 | `Y` | `Y` | `Y` |
| `OverTime` | `BOOLEAN` | `TEXT` | 0 | 0.00% | 2 | `False` | `True` | `False`, `True` |
| `PercentSalaryHike` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 15 | `11` | `25` | `11`, `20` |
| `PerformanceRating` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 2 | `3` | `4` | `3`, `4` |
| `RelationshipSatisfaction` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 4 | `1` | `4` | `3`, `4` |
| `StandardHours` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 1 | `80` | `80` | `80` |
| `StockOptionLevel` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 4 | `0` | `3` | `0`, `2` |
| `TotalWorkingYears` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 40 | `0` | `40` | `17`, `5` |
| `TrainingTimesLastYear` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 7 | `0` | `6` | `0`, `5` |
| `WorkLifeBalance` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 4 | `1` | `4` | `1`, `3` |
| `YearsAtCompany` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 37 | `0` | `40` | `0`, `9` |
| `YearsInCurrentRole` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 19 | `0` | `18` | `0`, `5` |
| `YearsSinceLastPromotion` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 16 | `0` | `15` | `0`, `5` |
| `YearsWithCurrManager` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 18 | `0` | `17` | `5`, `0` |
