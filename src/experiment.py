"""Two-week effects of each Hillstrom email versus the shared control."""

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact, ttest_ind
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import confint_proportions_2indep

from src.data import CONTROL, EMAILS, load_data

ALPHA = 0.05


def _conversion_test(email, control):
    """Test the 2×2 buyer table and estimate the difference in purchase rates."""
    buyers, baseline = int(email.sum()), int(control.sum())
    table = [[buyers, len(email) - buyers], [baseline, len(control) - baseline]]
    p_value = fisher_exact(table, alternative="two-sided").pvalue

    # Newcombe combines two Wilson intervals, which behave well for rare purchases.
    low, high = confint_proportions_2indep(
        buyers, len(email), baseline, len(control), method="newcomb", alpha=ALPHA
    )
    return p_value, low, high


def _revenue_test(email, control):
    """Welch's test allows spending variability to differ across campaigns."""
    if email.nunique() == control.nunique() == 1:
        raise ValueError("A revenue comparison needs variation in at least one arm.")
    test = ttest_ind(email, control, equal_var=False, alternative="two-sided")
    low, high = test.confidence_interval(confidence_level=1 - ALPHA)
    return test.pvalue, low, high


def analyze_experiment(df: pd.DataFrame) -> pd.DataFrame:
    """Return four email-minus-control estimates with pointwise 95% intervals.

    Conversion and relative lift are fractions. Revenue effects are dollars per
    assigned customer. Incremental revenue covers only the observed email arm.
    """
    if set(df["segment"]) != {CONTROL, *EMAILS}:
        raise ValueError("Expected both Hillstrom emails and the no-email control.")
    if not df["conversion"].isin([0, 1]).all():
        raise ValueError("Each assignment needs a binary conversion flag.")
    spend = df["spend"]
    if spend.isna().any() or not np.isfinite(spend).all() or (spend < 0).any():
        raise ValueError("Every customer needs a finite, nonnegative spend amount.")

    # Keep non-buyers. Filtering on purchase changes the population after assignment.
    arms = df.groupby("segment", observed=True)
    if arms.size().min() < 2:
        raise ValueError("Each group needs at least two assignments.")
    control = arms.get_group(CONTROL)
    outcomes = [
        ("conversion", "conversion", _conversion_test),
        ("revenue_per_customer", "spend", _revenue_test),
    ]
    rows = []
    for segment in EMAILS:
        email = arms.get_group(segment)
        for metric, column, test in outcomes:
            treated_mean = email[column].mean()
            baseline = control[column].mean()
            effect = treated_mean - baseline
            p_value, low, high = test(email[column], control[column])
            rows.append({
                "segment": segment,
                "metric": metric,
                "treatment_n": len(email),
                "control_n": len(control),
                "treatment_mean": treated_mean,
                "control_mean": baseline,
                "effect": effect,
                "ci_low": low,
                "ci_high": high,
                "relative_lift": effect / baseline if baseline else np.nan,
                "p_value": p_value,
                "incremental_revenue": effect * len(email) if column == "spend" else np.nan,
            })

    # Both comparisons reuse the control. Holm allows dependence among the four tests.
    results = pd.DataFrame(rows)
    reject, adjusted, _, _ = multipletests(results["p_value"], alpha=ALPHA, method="holm")
    results["p_holm"] = adjusted
    results["significant"] = reject
    return results


if __name__ == "__main__":
    print(analyze_experiment(load_data()).to_string(index=False))
