-- Staging: type casting and all business parsing of the raw listings.
-- Grain: one row per product per snapshot_date.

with source as (

    select * from {{ source('raw', 'laptop_listings') }}

),

typed as (

    select
        snapshot_date,
        scraped_at_utc,
        source                                              as source_name,
        page                                                as page_number,
        nullif(trim(product_id), '')::integer               as product_id,
        trim(title)                                         as title,
        nullif(regexp_replace(price_raw, '[^0-9.\-]', '', 'g'), '')::numeric(12, 2)
                                                            as price_usd,
        trim(description)                                   as description,
        coalesce((regexp_match(reviews_raw, '(\d+)'))[1]::integer, 0)
                                                            as review_count,
        nullif(regexp_replace(rating_raw, '[^0-9.]', '', 'g'), '')::numeric(3, 1)
                                                            as rating,
        url
    from source

),

parsed as (

    select
        *,
        {{ normalize_brand('title') }}                      as brand,

        -- RAM: first 2/3/4/6/8/12/16/24/32/64 GB token that is not a storage device.
        (regexp_match(description, '\m(2|3|4|6|8|12|16|24|32|64)\s*GB\M(?!\s*(SSD|HDD|eMMC|Flash))', 'i'))[1]::integer
                                                            as ram_gb,

        -- Screen size in inches, written as 15.6" or 14 inch.
        (regexp_match(description, '(\d{1,2}(?:\.\d)?)\s*("|inch)', 'i'))[1]::numeric(4, 1)
                                                            as screen_in,

        case
            when description ~* '\m(core\s*(i[3579]|m\d?|2)|celeron|pentium|atom|xeon)\M' then 'Intel'
            when description ~* '(ryzen|\mamd\M|athlon|\m(a(4|6|8|9|10|12)|e[12])-\d|\mfx-\d)' then 'AMD'
            else 'Other'
        end                                                 as cpu_vendor,

        -- Gaming heuristic on title and description (GPU, brand lines and keywords).
        case
            when (title || ' ' || coalesce(description, '')) ~*
                '(\m(gtx|rtx|gaming|legion|rog|predator|omen|nitro|tuf|alienware|strix|zephyrus)\M|radeon\s*rx|\mmsi\s+g[efpt]\d)'
                then 'Gaming'
            else 'Non-Gaming'
        end                                                 as segment

    from typed

),

storage as (

    select
        *,
        -- Remove the RAM token first so the next size found is the primary storage.
        (regexp_match(
            regexp_replace(description, '\m(2|3|4|6|8|12|16|24|32|64)\s*GB\M(?!\s*(SSD|HDD|eMMC|Flash))', '', 'i'),
            '(\d+(?:\.\d+)?)\s*(TB|GB)', 'i'
        )) as storage_match
    from parsed

)

select
    snapshot_date,
    scraped_at_utc,
    source_name,
    page_number,
    product_id,
    title,
    brand,
    price_usd,
    description,

    case
        when cpu_vendor = 'Intel' then
            (regexp_match(description, '(core\s*i[3579](-\s?\w+)?|core\s*m\d?(-\w+)?|celeron\s*\w+|pentium\s*\w+|atom\s*\w+|xeon\s*\w+)', 'i'))[1]
        when cpu_vendor = 'AMD' then
            (regexp_match(description, '(ryzen\s*[3579]\s*\w+|\ma(4|6|8|9|10|12)-\w+|\me[12]-\w+|athlon\s*\w+|fx-\w+)', 'i'))[1]
    end                                                     as cpu_model,
    cpu_vendor,

    ram_gb,
    case
        when upper(storage_match[2]) = 'TB' then (storage_match[1]::numeric * 1000)::integer
        else storage_match[1]::numeric::integer
    end                                                     as storage_gb,
    case
        when description ~* 'ssd cache' then 'Hybrid'
        when description ~* 'ssd' then 'SSD'
        when description ~* 'emmc|flash' then 'eMMC'
        when description ~* 'hdd|\m\d+\s*(gb|tb)\M' then 'HDD'
        else 'Unknown'
    end                                                     as storage_type,
    screen_in,
    case
        when description ~* 'win' then 'Windows'
        when description ~* 'mac\s?os|os x' then 'macOS'
        when description ~* 'chrome' then 'ChromeOS'
        when description ~* 'linux|ubuntu' then 'Linux'
        else 'No OS / Other'
    end                                                     as os_family,
    segment,
    rating,
    review_count,
    url
from storage
