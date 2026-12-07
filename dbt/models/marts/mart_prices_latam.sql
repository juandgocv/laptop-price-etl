-- Latest snapshot: average price by brand in USD and in each LATAM currency.

select
    snapshot_date,
    brand,
    count(*)                       as listings,
    round(avg(price_usd), 2)       as avg_price_usd,
    round(avg(price_mxn), 2)       as avg_price_mxn,
    round(avg(price_cop), 0)       as avg_price_cop,
    round(avg(price_brl), 2)       as avg_price_brl,
    round(avg(price_ars), 0)       as avg_price_ars,
    round(avg(price_clp), 0)       as avg_price_clp,
    round(avg(price_pen), 2)       as avg_price_pen
from {{ ref('int_listings_enriched') }}
where snapshot_date = (select max(snapshot_date) from {{ ref('int_listings_enriched') }})
group by snapshot_date, brand
