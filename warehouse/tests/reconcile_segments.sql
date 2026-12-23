-- Guard against overlapping bands, double counting and the wrong window partition.
with totals as (
    select
        sum(customers) as customers,
        sum(buyers) as buyers,
        sum(revenue) as revenue,
        sum(share_of_revenue) as share,
        max(cumulative_revenue_share) as final_share
    from {{ ref('customer_segments') }}
)
select *
from totals
where customers is null or customers <> 64000 or buyers <> 578 or revenue <> 67258.13
    or share is null or abs(share - 1) > 0.0001
    or final_share is null or abs(final_share - 1) > 0.0001
