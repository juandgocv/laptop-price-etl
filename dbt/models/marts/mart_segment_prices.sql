-- Gaming vs Non-Gaming price statistics per snapshot date.

select
    snapshot_date::text || '-' || segment                       as snapshot_segment_key,
    snapshot_date,
    segment,
    count(*)                                                    as listings,
    round(avg(price_usd), 2)                                    as avg_price_usd,
    round((percentile_cont(0.5) within group (order by price_usd))::numeric, 2)
                                                                as median_price_usd,
    min(price_usd)                                              as min_price_usd,
    max(price_usd)                                              as max_price_usd
from {{ ref('stg_laptop_listings') }}
group by snapshot_date, segment
