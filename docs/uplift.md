# Would a smaller mailing list still reach the right customers?

A frequent buyer may purchase with or without a promotion. To rank customers, we estimate how much an email changes their probability of buying. This difference is called **uplift**.

Run from the project root with the verified Hillstrom CSV in place. On macOS the [Makefile](../Makefile) uses the copy of OpenMP shipped with scikit-learn when available. If XGBoost still reports a missing `libomp.dylib`, install the OpenMP runtime for your machine.

```sh
make uplift
make test
```

## How the ranking works

[The model](../src/uplift.py) reserves 30% of assignments for evaluation before fitting anything. The split uses seed 42 and preserves the proportions of the three groups. All three models share one training set of 44,800 assignments, with each model fitted on just its own arm.

- A training-only encoder turns channel and area type into indicators. Other inputs are recency, prior spending, the two merchandise flags and new-customer status.
- Each XGBoost classifier estimates conversion under one assignment. With few buyers, we use shallow trees and initialize each model at its own training purchase rate. No feature uses a visit, purchase or dollar amount from the follow-up period.
- For each email, subtract the control prediction from the email prediction for the same person. This two-model comparison is a **T-learner**. A change from 1.0% to 1.4% earns a score of 0.4 percentage points.

We compare each ranking with random targeting on the corresponding held-out email and control groups. The two comparisons share the same 6,392 controls. The holdout did not determine any model settings or targeting threshold.

## Reading the curves

At each coverage level from 0% to 100% in five-point steps, we estimate the additional purchases if everyone in that top share received the email. Tied scores at a cutoff receive equal fractional weight. This prevents file order from deciding who gets counted.

Let `p` be the fraction assigned to the email in the entire held-out pair. For a selected audience with `T` observed email buyers and `C` observed control buyers, the estimated **cumulative gain** is `T / p − C / (1 − p)`. We use the fixed assignment weights across all cutoffs. The estimate stays defined even if the highest-ranked slice has no controls.

| Output | Meaning |
| --- | --- |
| `gain` | Estimated incremental purchases across the selected share of the held-out pair |
| `qini` | Fixed-propensity Qini gain, equal to `p × gain` on the treated group's scale |
| `qini_area` | Signed area between Qini and random targeting, using trapezoids on the coverage grid. This is an unnormalized score. |
| `conversion_lift` | Gain divided by the number selected, expressed as a fraction |
| `spend_lift` | The same calculation with observed spending in place of purchases, in dollars per contact |

Random targeting at 25% coverage earns one quarter of the expected gain at 100%. The two cumulative curves meet at full coverage. At zero contacts, the dashboard displays zero for all gains and rates by convention.

## What happened on the holdout

| Email | Test pair size | Estimated gain at 25% | Random gain at 25% | Qini area |
| --- | ---: | ---: | ---: | ---: |
| Men's | 12,784 | 12.00 | 15.00 | −1.14 |
| Women's | 12,808 | 11.87 | 4.40 | +5.32 |

The men's ranking trailed random targeting on average. The women's ranking did better on this split. Only 189 of the 19,200 held-out customers purchased, so a few buyers can move a curve substantially. The 25% example illustrates the comparison and carries no claim of optimality.

The simulator extrapolates the observed spending differences to a hypothetical audience. The ranking optimizes for conversion, and large purchases can move revenue in a different direction. Validate any proposed targeting rule in a fresh randomized test before using it to allocate a budget.

**Interview question** — Why can an accurate model of purchase probability still rank customers poorly for an email campaign?
