# Data Dictionary — `ecommerce_olist`

## `raw.olist_customers`
- Source file: [olist_customers_dataset.csv](../../datasets/ecommerce_olist/olist_customers_dataset.csv)
- Rows: **99,441** | Columns: **5** | Exact duplicate rows: **0**
- Note: Olist customers. customer_zip_code_prefix kept as TEXT to preserve leading zeros.

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `customer_id` | `VARCHAR` | `TEXT` | 0 | 0.00% | 99,441 | `00012a2ce6f8dcda20d059ce98491703` | `ffffe8b65bbe3087b653a978c870db99` | `18955e83d337fd6b2def6b18a428ac`, `49d0ea0986edde72da777f15456a0e` |
| `customer_unique_id` | `VARCHAR` | `TEXT` | 0 | 0.00% | 96,096 | `0000366f3b9a7992bf8c76cfdf3221e2` | `ffffd2657e2aad2907e67c3e9daecbeb` | `1175e95fb47ddff9de6b2b06188f7e`, `2a7745e1ed516b289ed9b29c7d0539` |
| `customer_zip_code_prefix` | `VARCHAR` | `TEXT` | 0 | 0.00% | 14,994 | `01003` | `99990` | `09790`, `89254` |
| `customer_city` | `VARCHAR` | `TEXT` | 0 | 0.00% | 4,119 | `abadia dos dourados` | `zortea` | `sao bernardo do campo`, `rio de janeiro` |
| `customer_state` | `VARCHAR` | `TEXT` | 0 | 0.00% | 27 | `AC` | `TO` | `SP`, `MG` |

## `raw.olist_geolocation`
- Source file: [olist_geolocation_dataset.csv](../../datasets/ecommerce_olist/olist_geolocation_dataset.csv)
- Rows: **1,000,163** | Columns: **5** | Exact duplicate rows: **261,831**
- Note: Olist geolocation points (1,000,163 rows; contains 261,831 exact duplicates preserved in raw).

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `geolocation_zip_code_prefix` | `VARCHAR` | `TEXT` | 0 | 0.00% | 19,015 | `01001` | `99990` | `01046`, `01041` |
| `geolocation_lat` | `DOUBLE` | `DOUBLE PRECISION` | 0 | 0.00% | 717,372 | `-36.6053744107061` | `45.06593318269697` | `-23.54612896641469`, `-23.546923208436723` |
| `geolocation_lng` | `DOUBLE` | `DOUBLE PRECISION` | 0 | 0.00% | 717,615 | `-101.46676644931476` | `121.10539381057764` | `-46.64482029837157`, `-46.63536053788448` |
| `geolocation_city` | `VARCHAR` | `TEXT` | 0 | 0.00% | 8,011 | `* cidade` | `óleo` | `sao paulo`, `são paulo` |
| `geolocation_state` | `VARCHAR` | `TEXT` | 0 | 0.00% | 27 | `AC` | `TO` | `SP` |

## `raw.olist_order_items`
- Source file: [olist_order_items_dataset.csv](../../datasets/ecommerce_olist/olist_order_items_dataset.csv)
- Rows: **112,650** | Columns: **7** | Exact duplicate rows: **0**
- Note: Olist order line items.

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `order_id` | `VARCHAR` | `TEXT` | 0 | 0.00% | 98,666 | `00010242fe8c5a6d1ba2dd792cb16214` | `fffe41c64501cc87c801fd61db3f6244` | `00018f77f2f0320c557190d7a144bd`, `000229ec398224ef6ca0657da4fc70` |
| `order_item_id` | `BIGINT` | `INTEGER` | 0 | 0.00% | 21 | `1` | `21` | `1`, `3` |
| `product_id` | `VARCHAR` | `TEXT` | 0 | 0.00% | 32,951 | `00066f42aeeb9f3007548bb9d3f33c38` | `fffe9eeff12fcbd74a2f2b007dde0c58` | `ac6c3623068f30de03045865e4e100`, `4535b0e1091c278dfd193e5a1d63b3` |
| `seller_id` | `VARCHAR` | `TEXT` | 0 | 0.00% | 3,095 | `0015a82c2db000af6aaaf3ae2ecb0532` | `ffff564a4f9085cd26170f4732393726` | `6426d21aca402a131fc0a5d0960a3c`, `1f50f920176fa81dab994f90235231` |
| `shipping_limit_date` | `TIMESTAMP` | `TIMESTAMP` | 0 | 0.00% | 93,318 | `2016-09-19 00:15:34` | `2020-04-09 22:35:08` | `2018-05-16 20:57:03`, `2018-03-21 11:10:11` |
| `price` | `DOUBLE` | `NUMERIC(12,2)` | 0 | 0.00% | 5,968 | `0.85` | `6735.0` | `21.9`, `19.9` |
| `freight_value` | `DOUBLE` | `NUMERIC(12,2)` | 0 | 0.00% | 6,999 | `0.0` | `409.68` | `17.87`, `11.85` |

## `raw.olist_order_payments`
- Source file: [olist_order_payments_dataset.csv](../../datasets/ecommerce_olist/olist_order_payments_dataset.csv)
- Rows: **103,886** | Columns: **5** | Exact duplicate rows: **0**
- Note: Olist order payments (multiple payment rows per order supported).

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `order_id` | `VARCHAR` | `TEXT` | 0 | 0.00% | 99,440 | `00010242fe8c5a6d1ba2dd792cb16214` | `fffe41c64501cc87c801fd61db3f6244` | `b81ef226f3fe1789b1e8b2acac839d`, `a9810da82917af2d9aefd1278f1dcf` |
| `payment_sequential` | `BIGINT` | `INTEGER` | 0 | 0.00% | 29 | `1` | `29` | `1`, `2` |
| `payment_type` | `VARCHAR` | `TEXT` | 0 | 0.00% | 5 | `boleto` | `voucher` | `credit_card`, `boleto` |
| `payment_installments` | `BIGINT` | `INTEGER` | 0 | 0.00% | 24 | `0` | `24` | `5`, `2` |
| `payment_value` | `DOUBLE` | `NUMERIC(12,2)` | 0 | 0.00% | 29,077 | `0.0` | `13664.08` | `107.78`, `81.16` |

## `raw.olist_order_reviews`
- Source file: [olist_order_reviews_dataset.csv](../../datasets/ecommerce_olist/olist_order_reviews_dataset.csv)
- Rows: **99,224** | Columns: **7** | Exact duplicate rows: **0**
- Note: Olist order reviews. Note: composite (review_id, order_id) is unique; review_id alone repeats.

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `review_id` | `VARCHAR` | `TEXT` | 0 | 0.00% | 98,410 | `0001239bc1de2e33cb583967c2ca4c67` | `fffefe7a48d22f7b32046421062219d1` | `4b49719c8a200003f700d3d986ea1a`, `23f75a37effc35d9a915b4e1ad4837` |
| `order_id` | `VARCHAR` | `TEXT` | 0 | 0.00% | 98,673 | `00010242fe8c5a6d1ba2dd792cb16214` | `fffe41c64501cc87c801fd61db3f6244` | `b18dcdf73be66366873cd26c5724d1`, `c31a859e34e3adac22f376954e19b3` |
| `review_score` | `BIGINT` | `SMALLINT` | 0 | 0.00% | 5 | `1` | `5` | `1`, `3` |
| `review_comment_title` | `VARCHAR` | `TEXT` | 87,656 | 88.34% | 4,527 | ` ` | `🔟 ` | `recomendo`, `Super recomendo` |
| `review_comment_message` | `VARCHAR` | `TEXT` | 58,247 | 58.70% | 36,159 | — | — | `Loja nota 10`, `Sempre compro pela Internet e ` |
| `review_creation_date` | `TIMESTAMP` | `TIMESTAMP` | 0 | 0.00% | 636 | `2016-10-02 00:00:00` | `2018-08-31 00:00:00` | `2018-04-13 00:00:00`, `2018-08-14 00:00:00` |
| `review_answer_timestamp` | `TIMESTAMP` | `TIMESTAMP` | 0 | 0.00% | 98,248 | `2016-10-07 18:32:28` | `2018-10-29 12:27:35` | `2018-03-11 03:05:13`, `2018-05-24 03:00:01` |

## `raw.olist_orders`
- Source file: [olist_orders_dataset.csv](../../datasets/ecommerce_olist/olist_orders_dataset.csv)
- Rows: **99,441** | Columns: **8** | Exact duplicate rows: **0**
- Note: Olist orders snapshot (Sep 2016 - Oct 2018). Raw source columns preserved verbatim.

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `order_id` | `VARCHAR` | `TEXT` | 0 | 0.00% | 99,441 | `00010242fe8c5a6d1ba2dd792cb16214` | `fffe41c64501cc87c801fd61db3f6244` | `53cdb2fc8bc7dce0b6741e21502734`, `136cce7faa42fdb2cefd53fdc79a60` |
| `customer_id` | `VARCHAR` | `TEXT` | 0 | 0.00% | 99,441 | `00012a2ce6f8dcda20d059ce98491703` | `ffffe8b65bbe3087b653a978c870db99` | `ed0271e0b7da060a393796590e7b73`, `494dded5b201313c64ed7f100595b9` |
| `order_status` | `VARCHAR` | `TEXT` | 0 | 0.00% | 8 | `approved` | `unavailable` | `invoiced`, `shipped` |
| `order_purchase_timestamp` | `TIMESTAMP` | `TIMESTAMP` | 0 | 0.00% | 98,875 | `2016-09-04 21:15:19` | `2018-10-17 17:30:18` | `2017-10-02 10:56:33`, `2017-11-18 19:28:06` |
| `order_approved_at` | `TIMESTAMP` | `TIMESTAMP` | 160 | 0.16% | 90,733 | `2016-09-15 12:16:38` | `2018-09-03 17:40:06` | `2017-10-02 11:07:15`, `2017-07-29 12:05:32` |
| `order_delivered_carrier_date` | `TIMESTAMP` | `TIMESTAMP` | 1,783 | 1.79% | 81,018 | `2016-10-08 10:34:01` | `2018-09-11 19:48:28` | `2017-10-04 19:55:00`, `2018-02-14 19:46:34` |
| `order_delivered_customer_date` | `TIMESTAMP` | `TIMESTAMP` | 2,965 | 2.98% | 95,664 | `2016-10-11 13:46:32` | `2018-10-17 13:22:46` | `2017-07-26 10:57:55`, `2018-03-12 23:36:26` |
| `order_estimated_delivery_date` | `TIMESTAMP` | `TIMESTAMP` | 0 | 0.00% | 459 | `2016-09-30 00:00:00` | `2018-11-12 00:00:00` | `2018-08-13 00:00:00`, `2017-09-28 00:00:00` |

## `raw.olist_products`
- Source file: [olist_products_dataset.csv](../../datasets/ecommerce_olist/olist_products_dataset.csv)
- Rows: **32,951** | Columns: **9** | Exact duplicate rows: **0**
- Note: Olist products. Preserves source misspelled columns (product_name_lenght, product_description_lenght).

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `product_id` | `VARCHAR` | `TEXT` | 0 | 0.00% | 32,951 | `00066f42aeeb9f3007548bb9d3f33c38` | `fffe9eeff12fcbd74a2f2b007dde0c58` | `cef67bcfe19066a932b7673e239eb2`, `41d3672d4792049fa1779bb35283ed` |
| `product_category_name` | `VARCHAR` | `TEXT` | 610 | 1.85% | 73 | — | — | `artes`, `utilidades_domesticas` |
| `product_name_lenght` | `BIGINT` | `INTEGER` | 610 | 1.85% | 66 | `5` | `76` | `40`, `27` |
| `product_description_lenght` | `BIGINT` | `INTEGER` | 610 | 1.85% | 2,960 | `4` | `3992` | `261`, `745` |
| `product_photos_qty` | `BIGINT` | `INTEGER` | 610 | 1.85% | 19 | `1` | `20` | `1`, `3` |
| `product_weight_g` | `BIGINT` | `INTEGER` | 2 | 0.01% | 2,204 | `0` | `40425` | `225`, `154` |
| `product_length_cm` | `BIGINT` | `INTEGER` | 2 | 0.01% | 99 | `7` | `105` | `16`, `18` |
| `product_height_cm` | `BIGINT` | `INTEGER` | 2 | 0.01% | 102 | `2` | `105` | `18`, `17` |
| `product_width_cm` | `BIGINT` | `INTEGER` | 2 | 0.01% | 95 | `6` | `118` | `20`, `15` |

## `raw.olist_sellers`
- Source file: [olist_sellers_dataset.csv](../../datasets/ecommerce_olist/olist_sellers_dataset.csv)
- Rows: **3,095** | Columns: **4** | Exact duplicate rows: **0**
- Note: Olist sellers. seller_zip_code_prefix kept as TEXT to preserve leading zeros.

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `seller_id` | `VARCHAR` | `TEXT` | 0 | 0.00% | 3,095 | `0015a82c2db000af6aaaf3ae2ecb0532` | `ffff564a4f9085cd26170f4732393726` | `d1b65fc7debc3361ea86b5f14c68d2`, `e38db885400cd35c71dfd162f2c1db` |
| `seller_zip_code_prefix` | `VARCHAR` | `TEXT` | 0 | 0.00% | 2,246 | `01001` | `99730` | `13844`, `55325` |
| `seller_city` | `VARCHAR` | `TEXT` | 0 | 0.00% | 611 | `04482255` | `xaxim` | `rio de janeiro`, `brejao` |
| `seller_state` | `VARCHAR` | `TEXT` | 0 | 0.00% | 23 | `AC` | `SP` | `SP`, `PR` |

## `raw.olist_product_category_translation`
- Source file: [product_category_name_translation.csv](../../datasets/ecommerce_olist/product_category_name_translation.csv)
- Rows: **71** | Columns: **2** | Exact duplicate rows: **0**
- Note: Portuguese-to-English product category mapping (71 rows).

| Column | Source Type | PG Type | Nulls | Null % | Distinct | Min | Max | Samples |
|---|---|---|---:|---:|---:|---|---|---|
| `product_category_name` | `VARCHAR` | `TEXT` | 0 | 0.00% | 71 | — | — | `beleza_saude`, `automotivo` |
| `product_category_name_english` | `VARCHAR` | `TEXT` | 0 | 0.00% | 71 | `agro_industry_and_commerce` | `watches_gifts` | `health_beauty`, `furniture_decor` |
