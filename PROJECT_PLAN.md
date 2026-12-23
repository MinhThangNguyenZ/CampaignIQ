# CampaignIQ

**Business question** — Which promotional email, if any, generates enough additional customer spending to justify sending it? With a limited budget, who should receive it?

**Progress** — Local ingestion and warehouse models are verified. Snowflake remains opt-in and has not been run against a live account.

**Next step** — Build customer and channel comparisons with SQL.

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

Give analysts reusable queries for comparing campaigns across customer groups.

- [ ] Define segments from prior spending, purchase recency and channel.
- [ ] Use CTEs and window functions to rank segments and calculate each segment’s share of revenue.
- [ ] Compare purchasing behavior and campaign performance with the no-email group. Check SQL results against pandas.

### 4 · Statistical experimentation

Quantify how much uncertainty surrounds the observed differences.

- [ ] Document hypotheses and outcomes for the two A/B comparisons against the shared control. Identify questions prompted by the exploratory analysis.
- [ ] Use SciPy and Statsmodels to estimate absolute and relative conversion lift, incremental revenue and confidence intervals.
- [ ] Test for statistical significance, adjust for multiple comparisons and explain whether each effect matters to the business.

### 5 · Uplift modeling

Find customers whose purchasing behavior is likely to change because of an email.

- [ ] Reserve a test set before fitting or tuning. Keep each campaign and control represented. Use only information available before assignment as customer features.
- [ ] Estimate treatment effects for each email versus control with XGBoost and scikit-learn.
- [ ] Evaluate targeting on held-out data with uplift and Qini curves. Compare with random targeting at the same audience size.

### 6 · Interactive web application

Help a decision-maker explore evidence and test budget assumptions separately.

- [ ] Build Executive Overview, Campaign Experiment Analysis and Customer Intelligence views in Streamlit and Plotly.
- [ ] Build the Interactive Budget Optimization Simulator with controls for budget, cost per email, profit margin and targeting percentage.
- [ ] Show measured results separately from simulated revenue and profit. Explain assumptions and test zero-budget and full-audience cases.

### 7 · Production and deployment

Make the project reproducible for reviewers and easy to demonstrate.

- [ ] Add automated tests, logging, error handling and GitHub Actions for continuous integration and deployment.
- [ ] Write the README, setup guide, architecture diagrams and executive report with findings and limitations.
- [ ] Verify the project from a clean checkout, review what will be public and deploy the application after approval.
