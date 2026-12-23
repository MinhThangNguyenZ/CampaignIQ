# CampaignIQ

**Business question** — Which promotional email, if any, generates enough additional customer spending to justify sending it? With a limited budget, who should receive it?

**Progress** — The [interactive app](dashboard/app.py) and all seven phases of code are implemented. Live Snowflake execution and public hosting remain optional.

**Next step** — Review the [business recommendation](docs/executive-report.md) and [delivery checks](https://github.com/MinhThangNguyenZ/CampaignIQ/actions). Obtain approval before any live deployment.

## Run the first analysis

1. Open the CampaignIQ folder in VS Code. If `data/raw/marketing.csv` already exists, keep it. On a fresh clone, create `data/raw/` and save the CSV from [Kevin Hillstrom’s experiment](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html?m=0) there as `marketing.csv`. If the source is unavailable, use this [CSV mirror](https://raw.githubusercontent.com/W-Tran/uplift-modelling/master/data/hillstrom/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv).
2. Open the notebook, choose `venv/bin/python` under **Select Kernel**, restart the kernel and select **Run All**. The first cell verifies the [TensorFlow Datasets checksum](https://raw.githubusercontent.com/tensorflow/datasets/master/tensorflow_datasets/recommendation/hillstrom/checksums.tsv) after accounting for the mirror’s different line endings.
3. Check that the file has 64,000 rows and 12 columns. Compare the campaign totals with the figures below.

Keep the raw file unchanged. Keep datasets, virtual environments, `.env` and credentials out of Git. Save only aggregate results in the analysis notebook.

## Roadmap and progress

### 1 · Exploratory data analysis

Establish what one row represents and which metrics are trustworthy before building a pipeline.

- [x] Inspect the repository, check installed dependencies and verify Git exclusions.
- [x] Locate the Hillstrom CSV and verify its contents against the published checksum.
- [x] Verify dimensions, column names, data types and missing values.
- [x] Check assignment groups, outcome ranges and consistency between purchases and spending.
- [x] Investigate identical rows and explain the decision to retain them.
- [x] Compare purchase histories across groups and explore purchase recency in the control group.
- [x] Calculate customer, visitor and buyer counts, conversion rates and spending by group.
- [x] Visualize customer behavior and campaign results and write a business summary.
- [x] Reconcile counts and spending with the CSV and verify matching outputs from clean kernels in the project root and `notebooks/`.

**Interview question** — How would removing identical records change the denominator of the conversion rate?

**Reference totals for SQL checks** — The three groups account for 64,000 assigned customers, 9,394 visitors, 578 buyers and $67,258.13 in observed spending over two weeks.

### 2 · Cloud data engineering

- [x] [Automate CSV ingestion](src/data.py) with a checksum and a fallback download.
- [x] [Load a complete snapshot](src/warehouse.py) and verify that repeat loads preserve 64,000 assignments.
- [x] Build [dbt staging and campaign models](warehouse/README.md) with a local DuckDB target and optional Snowflake configuration.
- [x] Test required fields, allowed values and outcome consistency and reconcile spending by campaign.
- [ ] Approve costs and access before running a live Snowflake build. Local tests exercise the cloud upload with mocks.

**Interview question** — How can a loader prevent double-counting without dropping identical purchases?

### 3 · Advanced SQL analytics

- [x] Build [customer segments](sql/customer_segments.sql) from recency, prior spending and channel.
- [x] Use CTEs and window functions to rank segments and calculate running revenue shares.
- [x] Verify 32 customer segments and six [email and channel comparisons](sql/channel_comparison.sql) against pandas.

[SQL notes and interview question](sql/README.md)

### 4 · Statistical experimentation

- [x] Document the two comparisons and retrospective outcome choices.
- [x] [Estimate conversion lift and revenue differences](src/experiment.py) with pointwise 95% confidence intervals.
- [x] Adjust four tests together using Holm’s method. Check inference and denominators with [synthetic tests](tests/test_experiment.py).

These comparisons do not test whether the two emails differ from one another.

### 5 · Uplift modeling

- [x] Reserve a stratified 30% holdout and fit preprocessing on training rows only.
- [x] Fit [XGBoost models](src/uplift.py) for each email and control and score the difference in purchase probability.
- [x] Compare Qini and cumulative gains against random targeting at equal coverage. [Test](tests/test_uplift.py) ties, leakage and curve endpoints.

The signed Qini areas were −1.14 for the men’s email and +5.32 for the women’s. These unnormalized values describe one holdout.

### 6 · Interactive web application

- [x] Build overview, experiment, customer intelligence and budget views with Streamlit and Plotly.
- [x] Produce an [aggregate snapshot](src/snapshot.py) so the demo needs no customer-level data or warehouse credentials.
- [x] Use budget, cost, margin, audience size and requested reach to compare ranked and random targeting at the same affordable contact count.
- [x] Separate measured outcomes from estimated effects and simulations. Test zero budget, full reach, fractional costs and negative profit.

[Simulation notes](docs/simulator.md) · **Interview question** — Why interpolate cumulative revenue instead of average revenue per selected customer?

### 7 · Production and deployment

- [x] Add Python tests, dbt tests, application error handling and a [GitHub Actions workflow](.github/workflows/campaigniq.yml).
- [x] Document setup in the [README](README.md), the [architecture and release process](docs/operations.md) and an [executive report](docs/executive-report.md).
- [x] Install the app on a clean checkout, verify the public dataset download and test the four views.
- [x] Provide a [container definition](Dockerfile) and a manually triggered deployment job.
- [ ] Approve a host, deploy publicly and verify the released application.
