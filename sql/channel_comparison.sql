-- Compare like with like. Each email uses the no-email baseline in its own channel.
with performance as (
    select
        channel, segment,
        count(*) as customers,
        sum(visit) as visitors,
        sum(conversion) as buyers,
        avg(cast(conversion as double)) as conversion_rate,
        avg(spend) as revenue_per_customer
    from {{ ref('stg_hillstrom') }}
    group by channel, segment
),
with_control as (
    select
        *,
        max(case when segment = 'No E-Mail' then conversion_rate end)
            over (partition by channel) as control_conversion,
        max(case when segment = 'No E-Mail' then revenue_per_customer end)
            over (partition by channel) as control_revenue
    from performance
)
select
    *,
    100 * (conversion_rate - control_conversion) as conversion_gap_pp,
    revenue_per_customer - control_revenue as revenue_gap_per_customer
from with_control
-- Filtering earlier would remove the control rows before the window calculation.
where segment <> 'No E-Mail'
