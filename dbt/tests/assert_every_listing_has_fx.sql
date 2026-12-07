-- Every listing must have been converted to all LATAM currencies.
select snapshot_date, product_id
from {{ ref('int_listings_enriched') }}
where price_mxn is null or price_cop is null or price_brl is null
   or price_ars is null or price_clp is null or price_pen is null
