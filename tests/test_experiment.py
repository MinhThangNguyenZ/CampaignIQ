"""Small, synthetic experiments keep the tests independent of the raw CSV."""

import unittest

import pandas as pd

from src.experiment import analyze_experiment


class ExperimentTests(unittest.TestCase):
    def setUp(self):
        # Unequal arm sizes make a subtraction of total sales give the wrong result.
        amounts = {
            "No E-Mail": [10, 30] + [0] * 8,
            "Mens E-Mail": [20] * 8 + [0] * 4,
            "Womens E-Mail": [8] + [0] * 7,
        }
        self.df = pd.DataFrame(
            [(arm, int(x > 0), float(x)) for arm, values in amounts.items() for x in values],
            columns=["segment", "conversion", "spend"],
        )

    def test_denominators_and_effect_direction(self):
        original = self.df.copy()
        result = analyze_experiment(self.df).set_index(["segment", "metric"])
        pd.testing.assert_frame_equal(self.df, original)
        self.assertEqual(len(result), 4)
        conversion = result.loc["Mens E-Mail", "conversion"]
        self.assertEqual((conversion.treatment_n, conversion.control_n), (12, 10))
        self.assertAlmostEqual(conversion.effect, 8 / 12 - 2 / 10)
        self.assertAlmostEqual(conversion.relative_lift, (8 / 12) / (2 / 10) - 1)
        self.assertTrue(pd.isna(conversion.incremental_revenue))
        women = result.loc["Womens E-Mail", "revenue_per_customer"]
        men = result.loc["Mens E-Mail", "revenue_per_customer"]
        self.assertEqual(women.effect, -3)
        self.assertEqual(women.incremental_revenue, -24)
        self.assertAlmostEqual(men.incremental_revenue, 160 - 12 * (40 / 10))

    def test_pointwise_intervals_and_holm_family(self):
        result = analyze_experiment(self.df)
        self.assertTrue((result.ci_low < result.effect).all())
        self.assertTrue((result.ci_high > result.effect).all())
        self.assertTrue((result.p_holm >= result.p_value).all())
        self.assertAlmostEqual(result.p_holm.min(), 4 * result.p_value.min())
        # Two nominal positives disappear when all four tests count together.
        self.assertEqual((result.p_value < 0.05).sum(), 2)
        self.assertFalse(result.significant.any())

    def test_zero_baseline_has_no_relative_lift(self):
        self.df.loc[self.df.segment == "No E-Mail", ["conversion", "spend"]] = 0
        result = analyze_experiment(self.df)
        self.assertTrue(result.relative_lift.isna().all())
        self.assertTrue((result.effect == result.treatment_mean).all())

    def test_invalid_assignments_and_outcomes_are_rejected(self):
        invalid_values = [
            ("segment", "Unknown"), ("conversion", 2), ("spend", -1),
            ("spend", float("inf")), ("spend", None),
        ]
        for field, value in invalid_values:
            with self.subTest(field=field, value=value):
                invalid = self.df.copy()
                invalid.loc[0, field] = value
                with self.assertRaises(ValueError):
                    analyze_experiment(invalid)
        with self.assertRaises(ValueError):
            analyze_experiment(self.df[self.df.segment != "No E-Mail"])
        with self.assertRaises(ValueError):
            analyze_experiment(self.df.assign(spend=0, conversion=0))
