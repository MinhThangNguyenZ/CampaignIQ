"""Build the small, aggregate-only dataset shipped with the Streamlit demo."""
import argparse
import json
import logging

import duckdb
import numpy as np
import pandas as pd

from src.data import ROOT, load_data
from src.experiment import analyze_experiment
from src.uplift import evaluate_uplift
from src.warehouse import DATABASE

OUTPUT = ROOT / "dashboard" / "summary.json"


def build_snapshot() -> dict:
    if not DATABASE.is_file():
        raise FileNotFoundError("Run the warehouse build before generating the report.")
    # Select named aggregate columns only. A new field in staging must never
    # become public simply because the warehouse schema changed.
    with duckdb.connect(str(DATABASE), read_only=True) as db:
        campaigns = db.sql("""
            select segment, customers, visitors, buyers, total_spend,
                   visit_rate, conversion_rate, revenue_per_customer
            from analytics.campaign_metrics order by segment
        """).df()
        cohorts = db.sql("""
            select channel, months_since_purchase, prior_spend_band,
                   customers, buyers, revenue, channel_rank
            from analytics.customer_segments order by channel, channel_rank, months_since_purchase, prior_spend_band
        """).df()
        channels = db.sql("""
            select channel, segment, customers, buyers, conversion_gap_pp,
                   revenue_gap_per_customer
            from analytics.channel_comparison order by channel, segment
        """).df()

    data = load_data()
    # Catch a stale warehouse before mixing SQL and Python results.
    check = data.groupby("segment").agg(
        customers=("visit", "size"), visitors=("visit", "sum"),
        buyers=("conversion", "sum"), total_spend=("spend", "sum"),
    )
    actual = campaigns.set_index("segment")[check.columns]
    pd.testing.assert_frame_equal(check, actual, check_dtype=False, atol=0.001, rtol=0)
    np.testing.assert_allclose(
        [cohorts.customers.sum(), cohorts.buyers.sum(), cohorts.revenue.sum()],
        [len(data), data.conversion.sum(), data.spend.sum()], atol=0.001, rtol=0,
    )
    tables = {
        "campaigns": campaigns,
        "cohorts": cohorts,
        "channels": channels,
        "effects": analyze_experiment(data),
        "curves": evaluate_uplift(data),
    }
    # JSON has no NaN. Conversion tests have no dollar estimate.
    return {name: table.astype(object).where(table.notna(), None).to_dict("records")
            for name, table in tables.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the saved report without writing it.")
    args = parser.parse_args()
    snapshot = build_snapshot()
    if args.check:
        saved = json.loads(OUTPUT.read_text(encoding="utf-8"))
        if saved.keys() != snapshot.keys():
            raise ValueError("Dashboard tables changed. Review the schema and run make snapshot.")
        for name, rows in snapshot.items():
            # Compare values, not JSON bytes. Platforms may round the last decimal differently.
            pd.testing.assert_frame_equal(
                pd.DataFrame(saved[name]), pd.DataFrame(rows), obj=name, rtol=1e-7, atol=1e-12,
            )
        logging.info("Dashboard matches the regenerated aggregate tables.")
        return

    content = json.dumps(snapshot, indent=2, allow_nan=False)
    temporary = OUTPUT.with_suffix(".json.tmp")
    temporary.write_text(content + "\n", encoding="utf-8")
    temporary.replace(OUTPUT)
    logging.info("Updated %s with %s", OUTPUT.name, {k: len(v) for k, v in snapshot.items()})


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    main()
