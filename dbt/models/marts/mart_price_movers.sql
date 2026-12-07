-- Latest snapshot only: products whose price changed versus their previous snapshot.

with latest as (

    select * from {{ ref('fct_price_snapshot') }}
    where snapshot_date = (select max(snapshot_date) from {{ ref('fct_price_snapshot') }})

),

changed as (

    select
        l.*,
        case when l.price_change_usd < 0 then 'drop' else 'increase' end as direction
    from latest as l
    where l.price_change_usd is not null
      and l.price_change_usd <> 0

)

select
    c.snapshot_date,
    c.product_id,
    p.title,
    c.brand,
    c.segment,
    c.cpu_vendor,
    c.prev_snapshot_date,
    c.prev_price_usd,
    c.price_usd,
    c.price_change_usd,
    c.price_change_pct,
    c.direction,
    row_number() over (
        partition by c.direction
        order by abs(c.price_change_pct) desc, c.product_id
    )                                                           as rank_in_direction
from changed as c
inner join {{ ref('dim_product') }} as p
    on c.product_id = p.product_id
