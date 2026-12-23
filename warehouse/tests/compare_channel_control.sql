-- An independent grouped calculation verifies the window's comparison group.
with baseline as (
    select channel, avg(cast(conversion as double)) as rate, avg(spend) as revenue
    from {{ ref('stg_hillstrom') }}
    where segment = 'No E-Mail'
    group by channel
)
select b.channel
from baseline b
left join {{ ref('channel_comparison') }} c on c.channel = b.channel
group by b.channel, b.rate, b.revenue
having count(distinct c.segment) <> 2 or count(c.segment) <> 2
    or max(abs(c.control_conversion - b.rate)) > 0.000001
    or max(abs(c.control_revenue - b.revenue)) > 0.000001
