-- Preserve the source spelling in raw. Normalize it here for consistent grouping.
select
    assignment_id,
    recency,
    history_segment,
    cast(history as decimal(12, 2)) as history,
    mens,
    womens,
    case when zip_code = 'Surburban' then 'Suburban' else zip_code end as zip_code,
    newbie,
    channel,
    segment,
    visit,
    conversion,
    cast(spend as decimal(12, 2)) as spend
from {{ source('campaigniq_raw', 'hillstrom') }}
