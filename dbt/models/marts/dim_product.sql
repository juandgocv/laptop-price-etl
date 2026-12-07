-- One row per product with its latest known attributes and lifecycle dates.

with ranked as (

    select
        *,
        row_number() over (partition by product_id order by snapshot_date desc) as recency_rank
    from {{ ref('stg_laptop_listings') }}

),

lifecycle as (

    select
        product_id,
        min(snapshot_date) as first_seen_date,
        max(snapshot_date) as last_seen_date,
        count(*)           as snapshots_count
    from {{ ref('stg_laptop_listings') }}
    group by product_id

),

latest_run as (

    select max(snapshot_date) as latest_snapshot_date from {{ ref('stg_laptop_listings') }}

)

select
    r.product_id,
    r.title,
    r.brand,
    r.cpu_vendor,
    r.cpu_model,
    r.ram_gb,
    r.storage_gb,
    r.storage_type,
    r.screen_in,
    r.os_family,
    r.segment,
    r.description,
    r.url,
    r.price_usd                                  as latest_price_usd,
    l.first_seen_date,
    l.last_seen_date,
    l.snapshots_count,
    (l.last_seen_date = lr.latest_snapshot_date) as is_active
from ranked as r
inner join lifecycle as l using (product_id)
cross join latest_run as lr
where r.recency_rank = 1
