-- Every assigned customer contributes to the denominator, including non-visitors.
select
    segment,
    count(*) as customers,
    sum(visit) as visitors,
    sum(conversion) as buyers,
    sum(spend) as total_spend,
    avg(visit) as visit_rate,
    avg(conversion) as conversion_rate,
    avg(spend) as revenue_per_customer
from {{ ref('stg_hillstrom') }}
group by segment
