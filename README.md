# CampaignIQ

[![CampaignIQ checks](https://github.com/MinhThangNguyenZ/CampaignIQ/actions/workflows/campaigniq.yml/badge.svg)](https://github.com/MinhThangNguyenZ/CampaignIQ/actions/workflows/campaigniq.yml)

**Did the emails generate additional sales, and would a smaller mailing list perform better?** CampaignIQ follows 64,000 randomized assignments from a verified CSV through a warehouse, statistical comparisons, uplift modeling and a Streamlit budget simulator.

[Executive report](docs/executive-report.md) · [Exploration notebook](notebooks/01_data_exploration.ipynb) · [Project plan](PROJECT_PLAN.md) · [Architecture and deployment](docs/operations.md)

## What the experiment showed

[Kevin Hillstrom’s email experiment](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html?m=0) measured visits, purchases and spending for two weeks. The campaign names describe the merchandise promoted.

| Assigned group | Customers | Buyers | Observed conversion | Observed spend per customer | Estimated additional spend per customer vs. control |
| --- | ---: | ---: | ---: | ---: | ---: |
| No email | 21,306 | 122 | 0.57% | $0.65 | Baseline |
| Men’s email | 21,307 | 267 | 1.25% | $1.42 | +$0.77 |
| Women’s email | 21,387 | 189 | 0.88% | $1.08 | +$0.42 |

Both emails increased estimated conversion and revenue relative to no email. The [analysis](docs/experiment.md) adjusts for four comparisons. A direct test between the two emails remains open.

**Targeting was less clear.** On the held-out sample, the women’s email ranking beat random selection on average. The men’s ranking trailed it. Only 189 held-out customers bought anything. Validate the policy on a new randomized sample before using it to allocate spending.

## Run the dashboard

Use Python 3.11 from the repository root. The demo reads a small [aggregate report](dashboard/summary.json). It runs without the CSV, a trained model or cloud credentials.

```sh
python3 -m venv venv
venv/bin/python -m pip install -r dashboard/requirements.txt
make app
```

Open [localhost on port 8501](http://127.0.0.1:8501). If Make is unavailable, run `venv/bin/python -m streamlit run dashboard/app.py`.

| View | What to explore |
| --- | --- |
| Overview | Switch between revenue per customer, conversion and visits. Compare buyer counts with spending per buyer. |
| Experiment | Inspect each email’s difference from control, 95% intervals and adjusted p-values. |
| Customers | Filter prior purchase channel, then compare cumulative uplift and Qini against random targeting. |
| Budget simulator | Adjust audience size, budget, unit cost, margin and targeting share. Compare hypothetical profit at equal reach. |

Try a $100 budget at $0.03 per send for 20,000 eligible customers and a 50% target. The simulator limits actual outreach to 3,333 contacts and applies the spending estimate at that coverage. Costs and margins are user assumptions. The original experiment did not record them.

## Rebuild the analysis

Keep the dashboard and modeling dependencies in `venv/` and the dbt adapters in `.venv/`. The original macOS package list remains in `requirements.txt`. The focused files below are used for reproducible builds.

```sh
# Start here after creating venv above.
venv/bin/python -m pip install -r requirements/analysis.txt
python3 -m venv .venv
.venv/bin/python -m pip install -r warehouse/requirements.txt
make verify
```

`make verify` downloads the public CSV if missing, verifies its checksum, reloads the DuckDB snapshot, runs dbt, computes the experiment results, compares the regenerated report with the published aggregates and runs the Python tests. An unexpected local file stops the build. [Manual download and source details](PROJECT_PLAN.md#run-the-first-analysis) are available if the host is unavailable.

- `make test` runs the Python tests. Optional integrations skip when the dependency or source data is unavailable.
- `make uplift` runs the held-out model evaluation. On macOS, Make checks for the OpenMP library bundled with scikit-learn.
- `make snapshot` rewrites the dashboard report after an intentional analysis change. Review the diff before publishing it.
- To explore the notebook in VS Code, choose the `venv/bin/python` kernel and **Run All**.

## How the pieces fit

```mermaid
flowchart LR
    A[Hillstrom CSV] --> B[Python checksum and validation]
    B --> C[DuckDB]
    B -. optional .-> D[Snowflake]
    C --> E[dbt staging and tests]
    D -.-> E
    E --> F[Campaign and customer SQL]
    B --> G[Randomized comparisons]
    B --> H[XGBoost uplift evaluation]
    F --> I[Verified aggregate report]
    G --> I
    H --> I
    I --> J[Streamlit and Plotly]
```

The dashboard build reads **local DuckDB**. The [Snowflake path](warehouse/README.md) is optional and has been checked offline only. No live cloud resources are required for the demo.

## Engineering notes

- [Loading and dbt](warehouse/README.md) — why repeat loads replace the snapshot while identical rows stay in the data.
- [Advanced SQL](sql/README.md) — how window functions compare each channel with its own control.
- [Statistical tests](docs/experiment.md) — why relative lift and percentage-point differences tell different stories.
- [Uplift modeling](docs/uplift.md) — how the split prevents leakage and how ties affect ranking.
- [Simulation](docs/simulator.md) — why the budget cap changes which part of the held-out curve applies.
