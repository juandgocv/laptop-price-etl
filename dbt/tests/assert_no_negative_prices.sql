-- Fails if any price in the fact table is zero or negative.
select snapshot_product_key, price_usd
from {{ ref('fct_price_snapshot') }}
where price_usd <= 0
