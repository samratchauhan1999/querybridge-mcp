# Data Dictionary — `customer_support`

## `raw.support_tickets_v5`
- Source file: [aa_dataset-tickets-multi-lang-5-2-50-version.csv](../../datasets/customer_support/aa_dataset-tickets-multi-lang-5-2-50-version.csv)
- Rows: **28,587** | Columns: **16** | Exact duplicate rows: **0**
- Note: Multilingual customer support tickets snapshot 5-2-50 (en/de, 28,587 rows). Kept separate from other versions.

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `subject` | `VARCHAR` | `TEXT` | 3,838 | 13.43% | 24,749 | — | — | `Account Disruption`, `Feature Query` |
| `body` | `VARCHAR` | `TEXT` | 0 | 0.00% | 28,587 | — | — | `Sehr geehrtes Support-Team,\n\`, `Dear Customer Support Team,\n\` |
| `answer` | `VARCHAR` | `TEXT` | 7 | 0.02% | 28,580 | — | — | `Thank you for your inquiry. Ou`, `Thanks for providing detailed ` |
| `type` | `VARCHAR` | `TEXT` | 0 | 0.00% | 4 | `Change` | `Request` | `Incident`, `Request` |
| `queue` | `VARCHAR` | `TEXT` | 0 | 0.00% | 10 | `Billing and Payments` | `Technical Support` | `Billing and Payments`, `Sales and Pre-Sales` |
| `priority` | `VARCHAR` | `TEXT` | 0 | 0.00% | 3 | `high` | `medium` | `high`, `medium` |
| `language` | `VARCHAR` | `TEXT` | 0 | 0.00% | 2 | `de` | `en` | `de`, `en` |
| `version` | `BIGINT` | `BIGINT` | 0 | 0.00% | 3 | `51` | `400` | `51` |
| `tag_1` | `VARCHAR` | `TEXT` | 0 | 0.00% | 116 | — | — | `Account`, `Feature` |
| `tag_2` | `VARCHAR` | `TEXT` | 13 | 0.05% | 256 | `AI` | `Workflow` | `Feature`, `Payment` |
| `tag_3` | `VARCHAR` | `TEXT` | 136 | 0.48% | 392 | `API` | `macOS` | `Account`, `Documentation` |
| `tag_4` | `VARCHAR` | `TEXT` | 3,058 | 10.70% | 554 | `AI` | `Zapier` | `IT`, `Documentation` |
| `tag_5` | `VARCHAR` | `TEXT` | 14,042 | 49.12% | 602 | `API` | `Workflow` | `IT`, `Performance` |
| `tag_6` | `VARCHAR` | `TEXT` | 22,713 | 79.45% | 575 | `API` | `Workflow` | `IT`, `Performance` |
| `tag_7` | `VARCHAR` | `TEXT` | 26,547 | 92.86% | 427 | `API` | `Zapier` | `Tech Support`, `Hardware` |
| `tag_8` | `VARCHAR` | `TEXT` | 28,022 | 98.02% | 224 | `Access Control` | `Workflow` | `IT`, `Data Synchronization` |

## `raw.support_tickets_de_norm`
- Source file: [dataset-tickets-german_normalized.csv](../../datasets/customer_support/dataset-tickets-german_normalized.csv)
- Rows: **2,125** | Columns: **5** | Exact duplicate rows: **0**
- Note: German normalized support tickets (2,125 rows; 3 priority levels). Kept separate from other versions.

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `subject` | `VARCHAR` | `TEXT` | 0 | 0.00% | 2,125 | — | — | `Gemeldetes Problem mit der Ude`, `Kritischer Fehler aufgetreten` |
| `body` | `VARCHAR` | `TEXT` | 0 | 0.00% | 2,125 | — | — | `Sehr geehrtes Support-Team, ic`, `Liebes Support-Team,\n\nich mö` |
| `queue` | `VARCHAR` | `TEXT` | 0 | 0.00% | 10 | `Account & Billing Management` | `User Experience & Design Feedback` | `User Experience & Design Feedb`, `Security Operations` |
| `priority` | `VARCHAR` | `TEXT` | 0 | 0.00% | 3 | `high` | `medium` | `high`, `medium` |
| `language` | `VARCHAR` | `TEXT` | 0 | 0.00% | 1 | `de` | `de` | `de` |

## `raw.support_tickets_de_norm_50_5_2`
- Source file: [dataset-tickets-german_normalized_50_5_2.csv](../../datasets/customer_support/dataset-tickets-german_normalized_50_5_2.csv)
- Rows: **13,178** | Columns: **5** | Exact duplicate rows: **0**
- Note: German normalized support tickets (50-5-2, 13,178 rows; 5 priority levels). Kept separate from other versions.

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `subject` | `VARCHAR` | `TEXT` | 0 | 0.00% | 13,178 | — | — | `Betreff: Artikelaustausch`, `Problem mit KI-Alarmbenachrich` |
| `body` | `VARCHAR` | `TEXT` | 0 | 0.00% | 13,178 | — | — | `Sehr geehrtes Support-Team,\n\`, `Guten Morgen, Support-Team. Un` |
| `queue` | `VARCHAR` | `TEXT` | 0 | 0.00% | 42 | `Arts & Entertainment/Movies` | `Travel & Transportation/Land Travel` | `Business & Industrial/Manufact`, `Beauty & Fitness/Cosmetics` |
| `priority` | `VARCHAR` | `TEXT` | 0 | 0.00% | 5 | `critical` | `very_low` | `medium`, `low` |
| `language` | `VARCHAR` | `TEXT` | 0 | 0.00% | 1 | `de` | `de` | `de` |

## `raw.support_tickets_v4`
- Source file: [dataset-tickets-multi-lang-4-20k.csv](../../datasets/customer_support/dataset-tickets-multi-lang-4-20k.csv)
- Rows: **20,000** | Columns: **15** | Exact duplicate rows: **0**
- Note: Multilingual customer support tickets snapshot 4-20k (en/de, 20,000 rows). Kept separate from other versions.

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `subject` | `VARCHAR` | `TEXT` | 1,461 | 7.30% | 18,539 | — | — | `Customer Support Inquiry`, `Krankenhaus-Dienstleistung-Pro` |
| `body` | `VARCHAR` | `TEXT` | 2 | 0.01% | 19,998 | — | — | `I am contacting you to request`, `The latest data analysis repor` |
| `answer` | `VARCHAR` | `TEXT` | 4 | 0.02% | 19,996 | — | — | `We offer a variety of digital `, `I will look into the problem a` |
| `type` | `VARCHAR` | `TEXT` | 0 | 0.00% | 4 | `Change` | `Request` | `Request`, `Problem` |
| `queue` | `VARCHAR` | `TEXT` | 0 | 0.00% | 10 | `Billing and Payments` | `Technical Support` | `Billing and Payments`, `IT Support` |
| `priority` | `VARCHAR` | `TEXT` | 0 | 0.00% | 3 | `high` | `medium` | `medium`, `high` |
| `language` | `VARCHAR` | `TEXT` | 0 | 0.00% | 2 | `de` | `en` | `de`, `en` |
| `tag_1` | `VARCHAR` | `TEXT` | 0 | 0.00% | 148 | — | — | `Backup`, `Bug` |
| `tag_2` | `VARCHAR` | `TEXT` | 46 | 0.23% | 204 | `API` | `Zoom` | `Customer`, `Integration` |
| `tag_3` | `VARCHAR` | `TEXT` | 95 | 0.47% | 344 | `API` | `Xero` | `Bug`, `IT` |
| `tag_4` | `VARCHAR` | `TEXT` | 1,539 | 7.70% | 481 | `API` | `Zoho Books` | `Documentation`, `IT` |
| `tag_5` | `VARCHAR` | `TEXT` | 6,909 | 34.55% | 578 | `API` | `macOS` | `Performance`, `Incident` |
| `tag_6` | `VARCHAR` | `TEXT` | 12,649 | 63.24% | 566 | `AI` | `macOS` | `Feature`, `Documentation` |
| `tag_7` | `VARCHAR` | `TEXT` | 16,072 | 80.36% | 492 | `API` | `macOS` | `Documentation`, `Performance` |
| `tag_8` | `VARCHAR` | `TEXT` | 18,093 | 90.47% | 386 | `2019` | `Zoho` | `Incident`, `Error` |

## `raw.support_tickets_v3`
- Source file: [dataset-tickets-multi-lang3-4k.csv](../../datasets/customer_support/dataset-tickets-multi-lang3-4k.csv)
- Rows: **4,000** | Columns: **17** | Exact duplicate rows: **0**
- Note: Multilingual customer support tickets snapshot 3-4k (en/de/es/fr/pt, 4,000 rows). Includes business_type and tag_9.

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `subject` | `VARCHAR` | `TEXT` | 467 | 11.68% | 3,533 | — | — | `Urgent: Issue with Zoom Screen`, `Service outage resolution requ` |
| `body` | `VARCHAR` | `TEXT` | 1 | 0.03% | 3,999 | — | — | `Estimado equipo de soporte de `, `Dear Customer Support,  I hope` |
| `answer` | `VARCHAR` | `TEXT` | 0 | 0.00% | 4,000 | — | — | `Dear <name>,  Thank you for re`, `Dear <name>,  Thank you for co` |
| `type` | `VARCHAR` | `TEXT` | 0 | 0.00% | 4 | `Change` | `Request` | `Request`, `Problem` |
| `queue` | `VARCHAR` | `TEXT` | 0 | 0.00% | 10 | `Billing and Payments` | `Technical Support` | `Billing and Payments`, `IT Support` |
| `priority` | `VARCHAR` | `TEXT` | 0 | 0.00% | 3 | `high` | `medium` | `high`, `medium` |
| `language` | `VARCHAR` | `TEXT` | 0 | 0.00% | 5 | `de` | `pt` | `es`, `pt` |
| `business_type` | `VARCHAR` | `TEXT` | 0 | 0.00% | 9 | `Adobe Photoshop 2024` | `_IT_Services_` | `IT Services`, `Tech Online Store` |
| `tag_1` | `VARCHAR` | `TEXT` | 0 | 0.00% | 42 | `Account Assistance` | `Warranty Claim` | `Sales Inquiry`, `IT Support` |
| `tag_2` | `VARCHAR` | `TEXT` | 0 | 0.00% | 61 | `AWS Support` | `Warranty Claim` | `Order Issue`, `Software Bug` |
| `tag_3` | `VARCHAR` | `TEXT` | 0 | 0.00% | 73 | `AWS Management` | `Wireless Setup` | `Incident Report`, `Service Notification` |
| `tag_4` | `VARCHAR` | `TEXT` | 1 | 0.03% | 102 | `AWS Management` | `Wireless Connectivity` | `Service Recovery`, `Order Issue` |
| `tag_5` | `VARCHAR` | `TEXT` | 637 | 15.93% | 94 | `AWS Assistance` | `Wireless Setup` | `Service Recovery`, `Incident Report` |
| `tag_6` | `VARCHAR` | `TEXT` | 1,819 | 45.48% | 89 | `AWS Management` | `Warranty Claim` | `Service Recovery`, `Incident Report` |
| `tag_7` | `VARCHAR` | `TEXT` | 2,955 | 73.88% | 72 | `AWS Implementation` | `WiFi Connectivity` | `Software Bug`, `Cloud Services` |
| `tag_8` | `VARCHAR` | `TEXT` | 3,731 | 93.28% | 53 | `AWS Configuration` | `Warranty Claim` | `Service Recovery`, `Cost Optimization` |
| `tag_9` | `VARCHAR` | `TEXT` | 4,000 | 100.00% | 0 | — | — | — |
