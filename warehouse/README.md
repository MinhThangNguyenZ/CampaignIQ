# CampaignIQ warehouse

Run the commands from the repository root. The default target uses DuckDB on disk. It needs no cloud account. A separate `.venv` keeps the dbt adapters and their pinned dependencies separate from the application environment.

## Build locally

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r warehouse/requirements.txt
test -f warehouse/profiles.yml || cp warehouse/profiles.example.yml warehouse/profiles.yml
.venv/bin/python -m src.data --download
.venv/bin/python -m src.warehouse
.venv/bin/dbt build --project-dir warehouse --profiles-dir warehouse --target local
.venv/bin/python -m unittest discover -s tests -p test_warehouse.py
```

The download command verifies an existing CSV before use. The loader writes `data/processed/campaigniq.duckdb`. Rerun the last three commands to test a refresh. Snowflake-specific tests use mocks and skip when the connector is absent.

| Relation | What one row represents |
| --- | --- |
| `campaigniq_raw.hillstrom` | One original CSV assignment plus its one-based row position |
| `analytics.stg_hillstrom` | One assignment with fixed-point dollars and the source label `Surburban` corrected to `Suburban` |
| `analytics.campaign_metrics` | One randomized group with counts, rates and two-week spending |

**Why replace the whole table?** The file is one complete, frozen experiment. Appending a retry would count each assignment twice. Dropping identical rows would lose real observations. Replacing the snapshot avoids both problems. The row number is stable for the verified file, but it cannot identify a customer in another dataset.

**What should stay constant?** The [reconciliation test](tests/reconcile_campaigns.sql) checks counts and dollars for each group against the notebook. Across all groups, expect 64,000 assignments, 9,394 visitors, 578 buyers and $67,258.13 in spending. The [assignment test](tests/invalid_assignments.sql) catches invalid flags, categories and inconsistent outcomes.

## Optional Snowflake target

Use this only after agreeing on access and cost. Running queries can resume a warehouse and consume credits. Use a dedicated database, an approved warehouse with auto-suspend, and a role with access to both. Have the owner provision `CAMPAIGNIQ_RAW` and `ANALYTICS` schemas. The loader needs permission to create tables, stages and file formats in the raw schema and replace its own `HILLSTROM` table. dbt needs read access there and permission to create views in `ANALYTICS`.

After the local setup, install the optional adapter with `.venv/bin/python -m pip install -r warehouse/requirements-snowflake.txt`. Supply these environment variables through your shell or secret manager.

- `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, `SNOWFLAKE_DATABASE`, `SNOWFLAKE_WAREHOUSE` and `SNOWFLAKE_ROLE`
- `SNOWFLAKE_PRIVATE_KEY_PATH` pointing to an encrypted private key **outside this repo** and `DBT_ENV_SECRET_SNOWFLAKE_KEY_PASSPHRASE` for its passphrase. The account owner must already have registered the matching [public key](https://docs.snowflake.com/en/user-guide/key-pair-auth).

Both commands below explicitly opt in to cloud use. Confirm the target database before running them.

```sh
.venv/bin/python -m src.warehouse --snowflake
.venv/bin/dbt build --project-dir warehouse --profiles-dir warehouse --target snowflake
```

The loader uses [write_pandas](https://docs.snowflake.com/en/developer-guide/python-connector/python-connector-api#write-pandas) to upload to a temporary table. Only a successful upload with the expected row count reaches the [replacement statement](https://docs.snowflake.com/en/sql-reference/sql/create-table). This keeps the previous snapshot available after an incomplete upload.
