-- Intel vs AMD vs Other, by snapshot date and segment (Gaming / Non-Gaming).

with counts as (

    select
        snapshot_date,
        segment,
        cpu_vendor,
        count(*)                       as listings,
        round(avg(price_usd), 2)       as avg_price_usd
    from {{ ref('stg_laptop_listings') }}
    group by snapshot_date, segment, cpu_vendor

)

select
    snapshot_date::text || '-' || segment || '-' || cpu_vendor  as snapshot_segment_cpu_key,
    snapshot_date,
    segment,
    cpu_vendor,
    listings,
    round(listings::numeric / sum(listings) over (partition by snapshot_date, segment), 4)
                                                                as share_within_segment,
    round(listings::numeric / sum(listings) over (partition by snapshot_date), 4)
                                                                as share_of_snapshot,
    avg_price_usd
from counts
