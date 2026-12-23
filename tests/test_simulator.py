import unittest

import pandas as pd

from dashboard.simulator import simulate


class SimulatorTests(unittest.TestCase):
    def setUp(self):
        self.curve = pd.DataFrame({
            "segment": "Mens E-Mail",
            "fraction": [0, 0.5, 1],
            "spend_lift": [0, 4, 1],
        })
        self.inputs = dict(audience=100, budget=100, cost=1, margin=0.4, target=1)

    def run_scenario(self, **changes):
        return simulate(self.curve, **{**self.inputs, **changes})

    def test_budget_cap_changes_where_the_curve_is_read(self):
        result = self.run_scenario(budget=75.50)
        self.assertEqual(result["contacts"], 75)
        self.assertEqual(result["coverage"], 0.75)
        self.assertEqual(result["spend"], 75)
        self.assertEqual(result["unused_budget"], 0.50)
        # Halfway between 50 × $4 and 100 × $1 is $150.
        self.assertEqual(result["incremental_revenue"], 150)
        self.assertEqual(result["profit"], -15)
        self.assertEqual(result["random_revenue"], 75)
        self.assertEqual(result["random_profit"], -45)

    def test_decimal_boundaries_and_whole_contacts(self):
        for changes in (dict(budget=0.29, cost=0.01), dict(target=0.29)):
            result = self.run_scenario(**changes)
            self.assertEqual(result["contacts"], 29)
            self.assertAlmostEqual(result["incremental_revenue"], 116)
        self.assertEqual(self.run_scenario(audience=9, target=0.5)["contacts"], 4)

    def test_zero_contacts_preserve_budget(self):
        for changes in (dict(target=0), dict(budget=0), dict(audience=0), dict(cost=101)):
            result = self.run_scenario(**changes)
            self.assertEqual(result.pop("unused_budget"), changes.get("budget", 100))
            self.assertTrue(all(value == 0 for value in result.values()))

    def test_free_contacts_and_full_reach(self):
        result = self.run_scenario(budget=0, cost=0)
        self.assertEqual(result["contacts"], 100)
        self.assertEqual(result["profit"], 40)
        self.assertEqual(result["profit"], result["random_profit"])
        self.assertEqual(self.run_scenario(margin=0)["profit"], -100)

    def test_negative_effect_remains_visible(self):
        self.curve.loc[1, "spend_lift"] = -1
        result = self.run_scenario(target=0.5)
        self.assertEqual(result["incremental_revenue"], -50)
        self.assertEqual(result["profit"], -70)

    def test_invalid_scenarios(self):
        for key, value in [
            ("audience", 1.5), ("audience", -1), ("budget", -1), ("cost", -1),
            ("target", 1.1), ("margin", -0.1), ("margin", float("nan")),
            ("cost", float("inf")),
        ]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.run_scenario(**{key: value})

    def test_invalid_curves(self):
        for curve in [
            self.curve.iloc[0:0], self.curve.iloc[:2], self.curve.iloc[::-1],
            self.curve.assign(segment=["A", "A", "B"]),
            self.curve.assign(fraction=[0, 0, 1]),
            self.curve.assign(spend_lift=[0, float("nan"), 2]),
        ]:
            with self.assertRaises(ValueError):
                simulate(curve, **self.inputs)
