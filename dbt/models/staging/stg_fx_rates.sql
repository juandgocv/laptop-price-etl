-- Staging: one row per snapshot date and currency, USD to local currency.

select
    snapshot_date,
    upper(trim(currency))               as currency_code,
    upper(trim(base_currency))          as base_currency,
    rate::numeric(18, 6)                as usd_to_currency,
    source                              as source_name,
    fetched_at_utc,
    provider_updated_utc
from {{ source('raw', 'fx_rates') }}
