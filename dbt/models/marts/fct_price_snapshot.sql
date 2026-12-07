-- Grain: product x snapshot_date. Adds the change versus the previous snapshot
-- in which the product was listed.

with base as (

    select * from {{ ref('int_listings_enriched') }}

),

with_lag as (

    select
        *,
        lag(snapshot_date) over w as prev_snapshot_date,
        lag(price_usd)     over w as prev_price_usd
    from base
    window w as (partition by product_id order by snapshot_date)

)

select
    snapshot_date::text || '-' || product_id::text           as snapshot_product_key,
    snapshot_date,
    product_id,
    brand,
    segment,
    cpu_vendor,
    price_usd,
    price_mxn,
    price_cop,
    price_brl,
    price_ars,
    price_clp,
    price_pen,
    review_count,
    rating,
    prev_snapshot_date,
    prev_price_usd,
    price_usd - prev_price_usd                                as price_change_usd,
    round((price_usd - prev_price_usd) / nullif(prev_price_usd, 0) * 100, 2)
                                                              as price_change_pct
from with_lag
