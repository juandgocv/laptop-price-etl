-- Brand (OEM) share of listings and price statistics per snapshot date.

with by_brand as (

    select
        snapshot_date,
        brand,
        count(*)                                                as listings,
        round(avg(price_usd), 2)                                as avg_price_usd,
        round((percentile_cont(0.5) within group (order by price_usd))::numeric, 2)
                                                                as median_price_usd,
        min(price_usd)                                          as min_price_usd,
        max(price_usd)                                          as max_price_usd
    from {{ ref('stg_laptop_listings') }}
    group by snapshot_date, brand

)

select
    snapshot_date::text || '-' || brand                         as snapshot_brand_key,
    snapshot_date,
    brand,
    listings,
    round(listings::numeric / sum(listings) over (partition by snapshot_date), 4)
                                                                as share_of_listings,
    avg_price_usd,
    median_price_usd,
    min_price_usd,
    max_price_usd
from by_brand
