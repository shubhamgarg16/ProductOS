# Did repeat rate collapse in June, and should we push loyalty?

## Answer

**No on both counts. Do not put the retention budget into loyalty yet; reduce late first deliveries first.**

- **June did not collapse.** June customers have not had 30 days to come back. At the same age, they reorder at the usual rate.
- **Loyalty is not shown to drive repeat orders.** Of the 1,068 members who reordered within 30 days, only 16 joined before their second order.
- **Late first delivery is the strongest lead.** 23.3% of customers whose first delivery was late reorder, against 37.6% when it was on time.

*Repeat rate = customers placing a second order within 30 days of their first ÷ customers whose 30 days are complete by 30 June.*

## June

| First order in | Customers | Repeat rate as seen on that month's last day | Full 30-day repeat rate |
|---|---|---|---|
| January | 1,041 | 20.7% | 32.7% |
| February | 938 | 22.6% | 38.1% |
| March | 1,052 | 22.6% | 33.5% |
| April | 1,039 | 20.9% | 32.8% |
| May | 981 | 22.1% | 34.0% |
| June | 949 | 22.9% | Not known until 30 July |

The "collapse" compares June's 22.9% with the finished 33-38% of earlier months. Within 14 days of the first order, June is at 24.5% (503 customers with 14 full days) against 24.0% for January to May.

## The ladder

| Step | Customers | Rate | Value of one more point |
|---|---|---|---|
| First to second order | 5,051 (January to May) | 34.1% | About 10 more repeat customers a month, or 425 in sales |
| Second to third onward | None in the file | Cannot be measured | Unknown |

Sales are in the file's currency, which is not named.

## Drivers

| | Repeat rate | Can we trust it? |
|---|---|---|
| Late vs on-time first delivery | 23.3% vs 37.6%: 14.3 points lower (95% range 11.5 to 17.1) | **Gap measured, cause inferred.** It appears in all five months and holds after matching on month, weekday and order size. Region, courier and product could still explain it. |
| Loyalty member vs non-member | 86.5% vs 17.2% | **Misleading.** 770 of the 1,068 joined after the second order and 282 on the same day. Reordering seems to lead to joining. |

Among customers who had not reordered by day 7, those already in loyalty went on to reorder *less* often (12.3% vs 22.7%). With only 57 such members, this does not show that loyalty hurts.

## Levers ranked by size

1. **Halve late first deliveries** (24% of first orders, about 244 a month). If lateness is the cause, this adds about 17 repeat customers and 735 in second-order sales a month. Removing all lateness doubles that. It is a modest prize, so check it against the cost of the fix.
2. **Loyalty.** No size can be given: there is no evidence of a causal lift. To match lever 1, it would need to raise the overall repeat rate by about 1.7 points.

## Test plan with holdout

- **Delivery:** give a random half of new first orders priority handling for one quarter. Judge it on late share, aiming for 24% to 12%. A quarter is too short to prove the resulting repeat gain of about 1.7 points.
- **Loyalty:** before any wider push, invite a random half of new customers right after their first order and hold out the rest. Compare everyone invited with everyone held out, not members with non-members. Detecting a 5-point lift takes about 2,900 customers: three months, plus 30 days to mature.

**What would change this advice:** a loyalty lift in that test, or the delivery gap disappearing once region and courier are compared.

## Leading indicator

Track late share of first deliveries weekly, and 14-day repeat rate by first-order week (normal monthly range: 23-27%). Report 30-day rates only for complete groups.

## Unknown

- **The file may be cut off.** No customer has more than two orders, and no second order comes after day 30. Ask the data owner; longer-term loyalty effects cannot be judged until this is resolved.
- **Missing data:** delivery dates, region, courier, margin, loyalty costs, and the order of events when someone joins and reorders on the same day.

## Appendix

- Source: `orders.csv` (7,941 orders) and `customers.csv` (6,000 customers). There were no duplicate rows, zero-value orders or unmatched customers. Test accounts cannot be identified. No `product-context.md` was available, so the definitions here are assumed; `/product-head:setup` would fix them.
- June's 7-day rate is above normal (18.5% vs 14.9%), but the difference is gone by day 14, so it is not treated as an improvement.
- Without a delivery date, some fast reorders may precede the delivery. Among customers who had not reordered by day 7, the gap remains: 13.8% late vs 25.5% on time.
- Average second order: 42.10 (median 41.63).
