-- Fails if any FX rate is zero or negative.
select snapshot_date, currency_code, usd_to_currency
from {{ ref('stg_fx_rates') }}
where usd_to_currency <= 0
