-- Intermediate: every listing with its price converted to each LATAM currency,
-- using the FX rates captured on the same snapshot date. Wide layout.

with listings as (

    select * from {{ ref('stg_laptop_listings') }}

),

fx as (

    select
        snapshot_date,
        max(usd_to_currency) filter (where currency_code = 'MXN') as usd_mxn,
        max(usd_to_currency) filter (where currency_code = 'COP') as usd_cop,
        max(usd_to_currency) filter (where currency_code = 'BRL') as usd_brl,
        max(usd_to_currency) filter (where currency_code = 'ARS') as usd_ars,
        max(usd_to_currency) filter (where currency_code = 'CLP') as usd_clp,
        max(usd_to_currency) filter (where currency_code = 'PEN') as usd_pen
    from {{ ref('stg_fx_rates') }}
    group by snapshot_date

)

select
    l.*,
    round(l.price_usd * fx.usd_mxn, 2) as price_mxn,
    round(l.price_usd * fx.usd_cop, 0) as price_cop,
    round(l.price_usd * fx.usd_brl, 2) as price_brl,
    round(l.price_usd * fx.usd_ars, 0) as price_ars,
    round(l.price_usd * fx.usd_clp, 0) as price_clp,
    round(l.price_usd * fx.usd_pen, 2) as price_pen
from listings as l
left join fx
    on l.snapshot_date = fx.snapshot_date
