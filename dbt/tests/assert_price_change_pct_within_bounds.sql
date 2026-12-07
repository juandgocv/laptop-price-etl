-- A move below minus 90 percent or above plus 500 percent between snapshots is almost
-- certainly a parsing or scraping problem, not a real repricing.
select snapshot_product_key, price_change_pct
from {{ ref('fct_price_snapshot') }}
where price_change_pct is not null
  and (price_change_pct < -90 or price_change_pct > 500)
