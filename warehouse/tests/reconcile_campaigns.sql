-- Fixed benchmarks make sense here because the public experiment is a frozen snapshot.
-- A full join also catches an entirely missing or unexpected campaign.
with expected as (
    select 'No E-Mail' as segment, 21306 as customers, 2262 as visitors,
           122 as buyers, 13908.33 as total_spend
    union all
    select 'Mens E-Mail', 21307, 3894, 267, 30311.69
    union all
    select 'Womens E-Mail', 21387, 3238, 189, 23038.11
)
select coalesce(e.segment, a.segment) as failed_group
from expected as e
full outer join {{ ref('campaign_metrics') }} as a on a.segment = e.segment
where e.segment is null or a.segment is null
    or a.customers <> e.customers
    or a.visitors <> e.visitors
    or a.buyers <> e.buyers
    or a.total_spend <> e.total_spend
