"""Rank customers by predicted conversion uplift and evaluate on a fixed holdout."""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBClassifier

from src.data import CONTROL, EMAILS, load_data

SEED = 42
COVERAGE = np.arange(0, 101, 5) / 100


def _predict_uplift(train: pd.DataFrame, holdout: pd.DataFrame) -> pd.DataFrame:
    """Estimate each email's change in purchase probability for the same people."""
    # Only information available before assignment enters a tree. The dollar
    # amount already captures the information in its band, history_segment.
    features = ColumnTransformer([
        ("numeric", "passthrough", ["history", "recency", "mens", "womens", "newbie"]),
        ("category", OneHotEncoder(handle_unknown="ignore"), ["channel", "zip_code"]),
    ])
    x_train = features.fit_transform(train)
    x_test = features.transform(holdout)

    probabilities = {}
    for arm in (CONTROL, *EMAILS):
        selected = train["segment"].eq(arm).to_numpy()
        target = train.loc[selected, "conversion"]
        if set(target) != {0, 1}:
            raise ValueError(f"{arm} needs both buyers and non-buyers in training.")

        # Start at the arm's observed training rate. Class balancing would change
        # the probability scale before we subtract the two predictions.
        model = XGBClassifier(
            objective="binary:logistic",
            base_score=float(target.mean()),
            n_estimators=60,
            learning_rate=0.05,
            max_depth=2,
            min_child_weight=5,
            reg_lambda=2,
            tree_method="hist",
            random_state=SEED,
            n_jobs=1,
        )
        model.fit(x_train[selected], target)
        probabilities[arm] = model.predict_proba(x_test)[:, 1]

    return pd.DataFrame({
        email: probabilities[email] - probabilities[CONTROL] for email in EMAILS
    }, index=holdout.index)


def _curve(pair: pd.DataFrame, email: str, scores: np.ndarray) -> pd.DataFrame:
    """Estimate the value of contacting the highest-ranked share of a test pair."""
    emailed = pair["segment"].eq(email)
    p = emailed.mean()
    if not 0 < p < 1 or not np.isfinite(scores).all():
        raise ValueError("Evaluation needs both arms and finite uplift scores.")

    # Use one assignment probability for the entire randomized pair. This
    # avoids dividing by zero if a small prefix has no controls or no recipients.
    weights = np.where(emailed, 1 / p, -1 / (1 - p))
    ranked = pd.DataFrame({
        "score": scores,
        "people": 1,
        "buyers": weights * pair["conversion"].to_numpy(),
        "dollars": weights * pair["spend"].to_numpy(),
    })

    # A cutoff through a tie takes the same fraction of every outcome in the
    # tied block. CSV row order should never decide which campaign looks better.
    totals = ranked.groupby("score").sum().sort_index(ascending=False).cumsum()
    targets = COVERAGE * len(pair)

    def cumulative(column):
        return np.interp(targets, np.r_[0, totals["people"]], np.r_[0, totals[column]])

    gain = cumulative("buyers")
    spend = cumulative("dollars")
    random_gain = COVERAGE * gain[-1]
    # Fixed-propensity Qini scales the gains to the size of the treated sample.
    qini = p * gain
    random_qini = p * random_gain
    # By convention the chart starts at zero gain and zero lift with no contacts.
    denominator = np.where(targets == 0, 1, targets)

    return pd.DataFrame({
        "segment": email,
        "fraction": COVERAGE,
        "holdout_n": len(pair),
        "gain": gain,
        "random_gain": random_gain,
        "qini": qini,
        "random_qini": random_qini,
        "conversion_lift": gain / denominator,
        "random_conversion_lift": random_gain / denominator,
        "spend_lift": spend / denominator,
        "random_spend_lift": COVERAGE * spend[-1] / denominator,
        "qini_area": np.trapezoid(qini - random_qini, x=COVERAGE),
    })


def evaluate_uplift(df: pd.DataFrame) -> pd.DataFrame:
    """Return aggregate holdout curves for each email versus no email."""
    if set(df["segment"]) != {CONTROL, *EMAILS}:
        raise ValueError("Expected both email campaigns and the shared control.")
    if not df["conversion"].isin([0, 1]).all():
        raise ValueError("Expected a binary purchase outcome for every assignment.")
    if not np.isfinite(df["spend"]).all() or (df["spend"] < 0).any():
        raise ValueError("Spending must be finite and nonnegative.")

    train, holdout = train_test_split(
        df, test_size=0.30, stratify=df["segment"], random_state=SEED
    )
    scores = _predict_uplift(train, holdout)
    curves = []
    for email in EMAILS:
        # The other email's recipients cannot stand in for untreated customers.
        selected = holdout["segment"].isin([email, CONTROL])
        pair = holdout.loc[selected]
        curves.append(_curve(pair, email, scores.loc[selected, email].to_numpy()))
    return pd.concat(curves, ignore_index=True)


if __name__ == "__main__":
    curves = evaluate_uplift(load_data())
    summary = curves.loc[curves["fraction"].isin([0.25, 0.5, 1]), [
        "segment", "holdout_n", "fraction", "gain", "random_gain",
        "spend_lift", "random_spend_lift", "qini_area",
    ]]
    print(summary.round(4).to_string(index=False))
