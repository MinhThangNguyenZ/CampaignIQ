-- dbt fails a singular test if this query returns any rows.
select assignment_id
from {{ ref('stg_hillstrom') }}
where recency not between 1 and 12
    or history < 0
    or spend < 0
    or mens not in (0, 1)
    or womens not in (0, 1)
    or newbie not in (0, 1)
    or visit not in (0, 1)
    or conversion not in (0, 1)
    or zip_code not in ('Urban', 'Suburban', 'Rural')
    or channel not in ('Phone', 'Web', 'Multichannel')
    or segment not in ('Mens E-Mail', 'Womens E-Mail', 'No E-Mail')
    or conversion > visit
    or conversion <> case when spend > 0 then 1 else 0 end
