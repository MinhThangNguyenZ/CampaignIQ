# What did each email add?

Over two weeks, 122 of the 21,306 customers assigned to no email bought something. That group gives us a baseline for purchases that would have occurred anyway. The estimates below compare each email with the same control, keeping everyone in the group they were assigned to.

| Email | Conversion difference (95% CI) | Relative lift | Revenue difference per customer (95% CI) | Estimated additional revenue |
| --- | ---: | ---: | ---: | ---: |
| Men's | +0.681 pp (0.501 to 0.864) | +118.8% | +$0.770 ($0.485 to $1.055) | $16,402.71 |
| Women's | +0.311 pp (0.150 to 0.475) | +54.3% | +$0.424 ($0.169 to $0.680) | $9,076.90 |

**Percentage points (pp) and relative lift answer different questions.** Conversion rose from 0.573% in control to 1.253% in the men's email group. The difference works out to about seven additional buyers per 1,000 assignments. Dividing the unrounded difference by the low control rate gives the much larger-looking 118.8% relative lift.

**Revenue depends on audience size.** The men's group spent $30,311.69. To estimate how much of that spending was additional, subtract what 21,307 people would have spent at the control average. This gives $30,311.69 − 21,307 × ($13,908.33 / 21,306) = $16,402.71. The same calculation uses 21,387 assignments for the women's email. Estimating profit would also require a margin and sending costs.

## How to read the evidence

- **Conversion** is the primary outcome. For each email, the null hypothesis is that purchase probability equals the control probability. Fisher's exact test compares counts of buyers and non-buyers. Newcombe intervals estimate the difference in rates.
- **Revenue per assigned customer** is secondary. The null hypothesis is equal mean spending. Welch's test and interval allow unequal variances. Most customers spent zero, so the approximation relies on the large group sizes. Small audience slices need separate checks.
- **Multiple comparisons** matter because we ask four questions about the same experiment. Holm adjusts the four two-sided p-values together at a 5% family-wise error rate, allowing for the shared control. All four adjusted p-values are below 0.002. The 95% intervals describe individual comparisons, so use the adjusted p-values for the family decision.

The two control comparisons don't establish that one email beats the other. A head-to-head comparison would need its own test. The analysis follows exploration of these data, so the outcome priorities are retrospective. Treat recency patterns as ideas to test in a future campaign.

## Reproduce

Run `python -m src.experiment` from the project root after [setting up the CSV](../PROJECT_PLAN.md#run-the-first-analysis). The [analysis](../src/experiment.py) returns unrounded estimates. Conversion differences and relative lifts are fractions. Multiply a conversion difference by 100 for percentage points. The [tests](../tests/test_experiment.py) include a case where two apparent positives disappear after the Holm correction.

**Interview question** — Why would comparing only people who visited the site change the effect you're estimating?
