# Customer and campaign SQL

Run the [warehouse build](../warehouse/README.md) first. Both queries are dbt models and use the same staged assignments. To inspect the local results, open the DuckDB file from the repository root.

```sh
.venv/bin/python -c "import duckdb; print(duckdb.connect('data/processed/campaigniq.duckdb', read_only=True).sql('select * from analytics.customer_segments order by cumulative_revenue_share limit 5'))"
```

- **Customer segments** group prior purchasing behavior by channel, months since purchase and past spending. The dollar cutoffs combine adjacent source bands. The ranking resets per channel, but the contribution to revenue uses the full experiment. A large group can generate substantial revenue with modest spending per customer.
- **Channel comparisons** use each channel’s control as the baseline. A gap of 0.5 in `conversion_gap_pp` means half a percentage point. The window runs before the control is filtered out. These subgroup results are exploratory and do not establish a targeting policy.

**Interview question** — Why would filtering out the no-email group in the first CTE break the comparison?
