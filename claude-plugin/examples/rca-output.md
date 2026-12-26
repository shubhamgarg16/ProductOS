# RCA: orders per visitor, week 8

**Verdict.** The drop is real: orders per visitor fell from 9.78% to 7.27%. About half comes from a surge of low-converting social visitors, which lost no orders. About a third comes from fewer search and referral mobile shoppers finishing checkout, which cost roughly 135 to 167 orders.

The new mobile address form is the leading suspect for that second part, but it is not proven. Social shoppers on mobile did not drop at all, so a form that hurt every mobile shopper equally does not fit the data.

**Recommendation.** Put 80% of mobile traffic back on the old address form now, and keep 20% on the new one for a week to confirm the cause. Do not cut the social campaign because of this metric.

| | Weeks 1-7 | Week 8 | Change | Normal weekly range |
|---|---|---|---|---|
| Orders per visitor, all traffic | 9.78% | 7.27% | -2.51 points (-26%) | 9.24% to 10.32% |
| Orders per visitor, excluding social | 11.10% | 9.40% | -1.70 points (-15%) | weekly values ran 10.8% to 11.5% |
| Checkouts that become orders, search and referral mobile | 32.7% | 25.3% | -7.3 points (-22%) | weekly values ran 31.1% to 34.4% |
| Orders | 1,514 a week | 1,429 | -85 | weekly values ran 1,461 to 1,563 |

## Where the gap comes from

| Cause | Size (points) | Share of gap | Orders lost | Certainty | Evidence |
|---|---|---|---|---|---|
| More social visitors in the traffic mix | -1.42 | 57% | 0 | Size measured; campaign as the cause inferred | Social visitors rose from about 2,494 a week to 6,599, from 16% to 34% of traffic. They convert at about 3%, as before. |
| Search and referral mobile converting worse | -0.85 | 34% | about 167 (117 to 217) | Drop measured; address form as the cause inferred | The loss is all after checkout starts. The share of visitors starting checkout did not clearly change. |
| Unexplained: desktop converting worse | -0.28 | 11% | about 56 (7 to 106) | Measured, but a weaker signal | Down 8%. Inside the normal range, but both desktop segments had their lowest week of the eight. |
| Social converting slightly better | +0.05 | -2% | -9 | Noise | 2.91% to 3.05% |
| **Total** | **-2.51** | **100%** | **about 214 (137 to 291)** | | |

- **The shares depend on the split method.** Mix is 44% to 57% of the gap, and search and referral mobile is 34% to 43%.
- **The orders lost depend on the baseline.** The table compares each segment with its own weeks 1-7 rate, at week 8 traffic. Against week 7 alone, the total is about 173, with about 140 from search and referral mobile. Their checkout completion had already slipped from 34.4% in week 1 to 31.1% in week 7, so the lower figures may be fairer.
- **Total orders fell by only 85** because the extra social visitors placed about 129 more orders than usual.

### Is it the address form?

- **For:** the drop is in the same week, on the same device and at the same step as the form change.
- **Against:** social mobile checkout completion barely moved, from 29.3% to 28.8%. If the form had hurt it equally, we would expect about 159 social orders; there were 201. That gap is too large to be chance (p = 0.003).
- **Also against:** desktop dipped in the same week without the new form. Something affecting all non-social shoppers could explain part of the mobile loss, though mobile fell significantly more.
- **What could reconcile this (assumed, not checked):**
  - Social visitors were not shown the new form.
  - The form breaks saved addresses, which would mostly hurt returning customers.
  - The campaign brought keener buyers, who hid the damage.
  - The form is not the cause.

## Timeline

| When | What happened |
|---|---|
| Weeks 1-7 | Orders per visitor steady, between 9.50% and 10.13% |
| Week 6 | New recipe photography on the home page |
| Week 8, Monday | Paid social budget raised; new mobile address form launched |
| Week 8, Wednesday | Desktop footer redesigned |
| Week 8 | Orders per visitor falls to 7.27% |

The data is weekly, so it cannot show which day the drop began.

## Ruled out

| Suspect | How it was checked |
|---|---|
| Random variation | Week 8 is far outside the normal weekly range |
| Traffic mix as the whole story | The rate still fell from 11.10% to 9.40% with social removed |
| Lower-quality social visitors | Social conversion did not fall |
| Week 6 recipe photography | No clear change in weeks 6-7 against weeks 1-5. A delayed effect is unlikely but not excluded. |
| Missing or duplicate rows | All 40 expected rows are present, once each, with no impossible values |

**Not ruled out:** the desktop footer, as a cause of the desktop dip. It launched midweek and shares the week with other changes, so this data cannot test it.

## Actions

No owners or dates were supplied, so the teams and timings below are proposals.

| Action | Owner | Date | Expected effect |
|---|---|---|---|
| Confirm the old form can be restored, that mobile traffic can be split at random, and why the form was changed | Checkout engineering | Today, before the rollback | Neither source file covers this. If traffic cannot be split, roll back fully. |
| Put 80% of mobile visitors on the old form and 20% on the new one | Checkout engineering | Today, once confirmed | If the form is the cause, recovers roughly 110 to 135 orders a week. The 20% left on the new form costs about 35 orders over the week. |
| Compare week 8 mobile orders with payment records | Analytics | Today, alongside the rollback | Shows whether orders were lost or just not recorded |
| Check which form social visitors saw, and address-step errors by form version | Analytics and checkout engineering | Today, alongside the rollback | The quickest test of the evidence against the form |
| Read the test on search and referral mobile combined, counting orders from payment records | Analytics | After one full week | 70% to 90% chance of detecting a drop as large as week 8's. Results for single channels are only a guide. |
| Check desktop by day, before and after Wednesday's footer change | Analytics | This week | Shows whether the desktop dip is real and whether the footer fits |
| Keep the social campaign for now, and judge it on cost per extra order | Growth | This week | Avoids cutting a campaign over a mix effect |
| Report orders per visitor by channel and device beside the total | Analytics | Next weekly report | Stops traffic mix hiding or imitating a real problem |

**How to read the test.** Use the difference in checkout completion between the two forms. After one week it will carry a margin of about 4.5 points either way.

| Result | Decision |
|---|---|
| New form clearly worse (the margin excludes zero) | The form is a cause. Move everyone to the old form and fix the new one before relaunching. |
| No clear difference | Inconclusive, not a pass. Stay at 80/20 and run another week. |
| Old form also stays near 25% | The form is not the main cause. Look at what else differs for search and referral mobile. |
| Payment records show the "missing" orders were placed | Fix the tracking and keep the new form. |

## Still unknown

| Question | What would settle it |
|---|---|
| Does the form hurt returning customers more? | Checkout completion for new against returning customers, by form version |
| Which day did the mobile drop start? | Daily data. A start before Monday would clear the form. A Monday start would fit it but not prove it, because the campaign began the same day. |
| Is the social campaign paying back? | Spend, order value, and new against returning customers |
| What is the lost revenue? | Order value by segment |
| Was week 8 fully recorded when exported? | Export time, and any delay in recording orders |

Definition, sources and exclusions: orders per visitor is total orders divided by total visitors, across all channels and devices. The comparison is weeks 1-7 pooled unless stated. Sources are `funnel.csv` and `changes.md`, with nothing excluded. The mix effect uses weeks 1-7 conversion rates, and the segment effects use week 8 traffic shares. Bracketed ranges are 95% intervals covering sampling error only. There was no `product-context.md`, so the definition is assumed.
