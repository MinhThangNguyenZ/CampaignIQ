# Which promotion should we send next?

**Recommendation** — Run a head-to-head test before shifting the budget. Both emails outperformed no email, with a larger estimated revenue gain for the men’s promotion. The original analysis left the direct comparison open.

## What customers spent

The [Hillstrom experiment](../notebooks/01_data_exploration.ipynb) randomly assigned 64,000 previous customers to three groups and tracked purchases for two weeks. Each email featured a different merchandise category.

| Assignment | Customers | Buyers | Purchase rate | Observed revenue | Estimated extra revenue per 1,000 assigned (95% interval) |
| --- | ---: | ---: | ---: | ---: | ---: |
| No email | 21,306 | 122 | 0.57% | $13,908 | Baseline |
| Men’s email | 21,307 | 267 | 1.25% | $30,312 | $770 ($485 to $1,055) |
| Women’s email | 21,387 | 189 | 0.88% | $23,038 | $424 ($169 to $680) |

The control group shows how much customers might have spent anyway. Applying its average spending to the two emailed groups gives an estimated **$25,480 in additional revenue** across 42,694 assignments. The men’s group had more buyers, even though buyers in the women’s group spent about $8 more each.

The [statistical comparisons](experiment.md) found increases in both purchase rate and spending for each email after adjusting for four tests. The table shows a separate confidence interval for each revenue estimate.

## What the budget can support

For each 1,000 sends, multiply the estimated extra revenue by the contribution margin rate to get the break-even campaign cost. Use the lower end of the interval for a more cautious scenario. Supply actual margins and mailing costs in the [simulator](simulator.md) before making a spending decision. The dataset includes neither.

## How to test targeting

The [customer ranking](uplift.md) beat random selection on average for the women’s promotion and trailed it for the men’s. Only 189 people purchased in the 19,200-customer evaluation sample. A few purchases can change which audience size looks best.

Set the contact fraction and sample size in advance. Randomly divide eligible customers into four equal groups. Keep one group uncontacted. Send the men’s email to randomly selected customers in the second group and the women’s email to randomly selected customers in the third. Use the model to select recipients for the women’s promotion in the fourth. Keep send counts equal across all three lists.

Compare **two-week contribution after mailing costs per eligible customer**, including people left off the mailing list. The two randomly selected lists isolate the choice of promotion. The two women’s lists isolate the value of targeting.
