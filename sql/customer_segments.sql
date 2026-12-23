-- One row per prior purchase channel, recency band and prior spend band.
-- Only information recorded before assignment determines cohort membership.
with assignments as (
    select
        channel,
        case
            when recency <= 3 then '01-03'
            when recency <= 6 then '04-06'
            when recency <= 9 then '07-09'
            else '10-12'
        end as months_since_purchase,
        case
            when history < 100 then 'Under $100'
            when history < 350 then '$100 to under $350'
            else '$350 or more'
        end as prior_spend_band,
        history, conversion, spend
    from {{ ref('stg_hillstrom') }}
),
cohorts as (
    select
        channel, months_since_purchase, prior_spend_band,
        count(*) as customers,
        avg(history) as avg_prior_spend,
        sum(conversion) as buyers,
        sum(spend) as revenue
    from assignments
    group by channel, months_since_purchase, prior_spend_band
),
ranked as (
    select
        *,
        cast(buyers as double) / customers as conversion_rate,
        revenue / customers as revenue_per_customer,
        revenue / nullif(sum(revenue) over (), 0) as share_of_revenue,
        dense_rank() over (partition by channel order by revenue desc) as channel_rank
    from cohorts
)
select
    *,
    -- Specify a stable ordering for ties so this running total is reproducible.
    sum(share_of_revenue) over (
        order by revenue desc, channel, months_since_purchase, prior_spend_band
        rows between unbounded preceding and current row
    ) as cumulative_revenue_share
from ranked
