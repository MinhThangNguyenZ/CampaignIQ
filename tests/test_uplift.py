import unittest

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.uplift import CONTROL, EMAILS, SEED, _curve, _predict_uplift, evaluate_uplift


class RankingTests(unittest.TestCase):
    def setUp(self):
        self.pair = pd.DataFrame({
            "segment": [EMAILS[0], CONTROL, EMAILS[0], CONTROL],
            "conversion": [1, 0, 0, 1],
            "spend": [20, 0, 0, 10],
        })

    def test_fractional_tie_and_signed_area(self):
        # At 25% coverage, choose one person at random from the two tied for first.
        scores = np.array([1, 1, 0, 0])
        curve = _curve(self.pair, EMAILS[0], scores).set_index("fraction")
        self.assertEqual(curve.loc[0.25, "gain"], 1)
        self.assertEqual(curve.loc[0.25, "spend_lift"], 20)
        self.assertEqual(curve.loc[0.50, "qini"], 1)
        self.assertEqual(curve.loc[1.00, "spend_lift"], 5)
        self.assertAlmostEqual(curve.loc[1.00, "qini_area"], 0.5)
        reversed_curve = _curve(self.pair, EMAILS[0], -scores)
        self.assertAlmostEqual(reversed_curve["qini_area"].iloc[0], -0.5)

    def test_all_ties_follow_random_for_unequal_arms(self):
        self.pair.loc[2, "segment"] = CONTROL
        curve = _curve(self.pair, EMAILS[0], np.ones(4))
        for name in ("gain", "qini", "conversion_lift", "spend_lift"):
            np.testing.assert_allclose(curve[name], curve["random_" + name])
            self.assertEqual(curve[name].iloc[0], 0)
        self.assertAlmostEqual(curve["conversion_lift"].iloc[-1], 1 - 1 / 3)
        self.assertAlmostEqual(curve["spend_lift"].iloc[-1], 20 - 10 / 3)
        self.assertAlmostEqual(curve["qini_area"].iloc[0], 0)

    def test_first_prefix_can_have_no_controls(self):
        curve = _curve(self.pair, EMAILS[0], np.array([4, 2, 3, 1]))
        self.assertTrue(np.isfinite(curve.select_dtypes("number")).all().all())
        with self.assertRaisesRegex(ValueError, "both arms"):
            _curve(self.pair.iloc[:1], EMAILS[0], np.ones(1))


class HoldoutTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(SEED)
        size = 900
        self.frame = pd.DataFrame({
            "segment": np.repeat([CONTROL, *EMAILS], size // 3),
            "channel": rng.choice(["Phone", "Web"], size),
            "zip_code": "Urban",
            "history": rng.uniform(10, 500, size),
            "recency": rng.integers(1, 13, size),
            "mens": rng.integers(0, 2, size),
            "womens": rng.integers(0, 2, size),
            "newbie": rng.integers(0, 2, size),
            "conversion": rng.binomial(1, 0.2, size),
        })
        self.frame["spend"] = self.frame["conversion"] * 30.0
        self.train, self.test = train_test_split(
            self.frame, test_size=0.30, stratify=self.frame["segment"], random_state=SEED
        )

    def test_holdout_labels_and_assignment_do_not_affect_scores(self):
        unseen = self.test.assign(channel="new channel")
        original = _predict_uplift(self.train, unseen)
        changed = unseen.assign(conversion=1, visit=1, spend=900, segment="unknown")
        pd.testing.assert_frame_equal(original, _predict_uplift(self.train, changed))

    def test_endpoints_use_only_the_correct_holdout_pair(self):
        curves = evaluate_uplift(self.frame)
        self.assertEqual(len(curves), 42)
        means = self.test.groupby("segment")[["conversion", "spend"]].mean()
        for email in EMAILS:
            curve = curves.loc[curves["segment"] == email]
            end = curve.iloc[-1]
            self.assertEqual(end["holdout_n"], 180)
            self.assertEqual(end["fraction"], 1)
            self.assertAlmostEqual(end["gain"], end["random_gain"])
            diff = means.loc[email] - means.loc[CONTROL]
            self.assertAlmostEqual(end["conversion_lift"], diff["conversion"])
            self.assertAlmostEqual(end["spend_lift"], diff["spend"])

    def test_missing_training_class_fails_clearly(self):
        with self.assertRaisesRegex(ValueError, "buyers and non-buyers"):
            _predict_uplift(self.train.assign(conversion=0), self.test)

    def test_invalid_outcomes_stop_evaluation(self):
        with self.assertRaisesRegex(ValueError, "binary"):
            evaluate_uplift(self.frame.assign(conversion=2))
        with self.assertRaisesRegex(ValueError, "finite"):
            evaluate_uplift(self.frame.assign(spend=np.nan))
