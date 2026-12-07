-- Brand shares of a snapshot must add up to 1 (allowing rounding noise from 4 decimals).
select snapshot_date, sum(share_of_listings) as total_share
from {{ ref('mart_brand_share') }}
group by snapshot_date
having abs(sum(share_of_listings) - 1) > 0.01
