"""Smoke test the public demo without needing a raw file, warehouse or cloud account."""
import json
from pathlib import Path
import unittest

from streamlit.testing.v1 import AppTest

DASHBOARD = Path(__file__).resolve().parents[1] / "dashboard"


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(DASHBOARD / "app.py"), default_timeout=20).run()
        self.check_view(1)

    def check_view(self, charts):
        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)
        self.assertEqual(len(self.app.get("plotly_chart")), charts)

    def test_outcome_switch_and_channel_filter(self):
        self.app.radio(key="view").set_value("Experiment").run()
        self.app.radio[1].set_value("Revenue per customer").run()
        self.check_view(1)
        self.app.radio(key="view").set_value("Customers").run()
        self.app.selectbox[0].set_value("Phone").run()
        self.app.selectbox(key="model").set_value("Womens E-Mail").run()
        self.app.selectbox[2].set_value("Qini").run()
        self.check_view(2)
        self.assertIn("28,021", self.app.caption[0].value)

    def test_zero_budget_and_campaign_switch(self):
        self.app.radio(key="view").set_value("Budget simulator").run()
        self.app.selectbox(key="scenario-email").set_value("Womens E-Mail").run()
        self.app.number_input[1].set_value(0.0).run()
        self.check_view(1)
        self.assertEqual([metric.value for metric in self.app.metric], ["$0.00", "$0.00"])
        self.app.number_input[1].set_value(100.0).run()
        self.assertNotEqual(self.app.metric[0].value, "$0.00")

    def test_aggregate_contract(self):
        data = json.loads((DASHBOARD / "summary.json").read_text())
        self.assertEqual({k: len(rows) for k, rows in data.items()}, {
            "campaigns": 3, "effects": 4, "cohorts": 32, "channels": 6, "curves": 42,
        })
        self.assertEqual(sum(row["customers"] for row in data["campaigns"]), 64000)
        for rows in data.values():
            for row in rows:
                self.assertFalse({"assignment_id", "customer_id", "score"} & row.keys())
