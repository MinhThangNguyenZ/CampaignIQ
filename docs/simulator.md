# How the budget simulator works

The simulator asks what might happen if a future audience responded like the held-out customers for one email. The audience size, contact cost, budget, margin and target share are assumptions. The [experiment results](experiment.md) describe the original randomized groups.

## Follow the budget first

For example, targeting 40% of 10,000 eligible customers would require 4,000 contacts. At $0.03 per email, a $100 budget buys 3,333 contacts. The campaign spends $99.99, leaves $0.01 and reaches **33.33%** of the audience. The simulator reads the curve at that actual coverage.

Both caps round down to whole people. A zero budget permits free emails. An empty audience or a zero target leaves all funds unused.

## Estimate the extra spending

The model ranks customers by estimated conversion uplift. Outcomes on held-out customers supply the spending estimates for that ranking. At each cutoff, `spend_lift` is estimated additional spending per contacted customer over two weeks.

Suppose a hypothetical audience of 100 has an average lift of $4 for the first 50 people and $1 for the full 100. Total gains at those cutoffs are $200 and $100. At 75 contacts, interpolating those totals gives $150. Interpolating the two averages first would give $2.50 × 75 = $187.50, which overstates the gain.

In [the code](../dashboard/simulator.py), multiplying each cutoff fraction by its average lift converts the curve to cumulative gain per eligible customer. The simulator interpolates this quantity and multiplies by audience size. The random benchmark uses the full pool's average lift for the same contact count, so both strategies agree at full reach.

**Simulated incremental profit** equals additional revenue multiplied by the assumed margin, less the cost of contacting everyone selected. The calculation excludes fixed expenses. An estimate can be negative.

## Limits

The curve has one point every five percentage points. Below 5% coverage, the simulator applies the first interval's average even to a single recipient. Few purchases can move that result considerably. A larger hypothetical audience scales the estimate without adding any evidence.

Trying many cutoffs on the same holdout can make a lucky result look repeatable. Confirm any proposed strategy in a fresh randomized test before using it to allocate a real budget.

Run `python -m unittest discover -s tests -p test_simulator.py` to check the budget arithmetic and interpolation with synthetic examples.
