# Should SAVE20 become permanent?

## Recommendation

**No. Do not make SAVE20 permanent; let it end.** Compared with the same 1,200 customers placing their usual order, contribution (profit after variable cost) was **$14,578 lower, down 69%**. No customer's order earned more than their usual one.

The code would only have paid for itself if about 830 of the 1,200 orders (69%) would not have happened without it. With no holdout we cannot rule that out, but nothing in the data supports it. If you want bigger baskets, test a small reward set above each customer's own usual spend.

**The "2,000+ redemptions" are 1,200 payments.** The file has 2,049 redemption rows, but 577 payments were logged two or three times. All 1,200 payments are from different customers, so no one paid with the code twice.

## Economics

| | Usual order | With SAVE20 | Change |
|---|---|---|---|
| Average basket before discount | $58.58 | $54.25 | -$4.33 (-7%) |
| Discount per order | $0 | $10.85 | |
| Contribution per order | $17.57 | $5.42 | -$12.15 (-69%) |
| Contribution, 1,200 orders | $21,088 | $6,510 | **-$14,578** |

Total discount given was $13,019. The remaining $1,559 of the loss is margin on smaller baskets.

**Break-even**

- **More orders:** at the $54.25 basket, each order earns $5.42 instead of $16.28, so orders would have to triple.
- **Bigger baskets:** a customer's basket would also have to triple for 20% off to pay on a 30% margin. The customers who moved up added 27% on average.

**If made permanent:** the same loss every four weeks would be about $190,000 a year. This is a scale guide, not a forecast: it assumes redemptions hold and every order would have happened anyway.

## Who gains, who pays

| Customers | Share | Usual basket | Basket with code | Discount | Contribution change |
|---|---|---|---|---|---|
| Already at $50+, spent the same | 707 (59%) | $56.15 | $56.15 | $7,939 | -$7,939 |
| Already at $50+, **came down** | 216 (18%) | $89.45 | $51.50 | $2,225 | -$4,684 |
| Below $50, moved up | 277 (23%) | $40.70 | $51.53 | $2,855 | -$1,955 |

- **The $50 gate is too low.** 77% of redeemers already spent $50 or more, and none of them spent more with the code. They received 78% of the discount money.
- **The threshold pulled large baskets down.** 216 customers came down towards $50, against 277 who moved up. The code may have caused this, or they may have split orders or simply had a smaller shop.
- **Even the group that responded lost money.** They added $3.25 of margin each and cost $10.31 each in discount.

## What to do instead

One job: a larger basket from repeat customers. Test this before any rollout.

| Rule | Proposal |
|---|---|
| Threshold | About 25% above the customer's own 90-day average basket, rounded; never at or below it |
| Reward | 3% of the threshold, as a fixed amount |
| Example | Usual basket $58.58: spend $73, get $2.20 off |
| Order-size ceiling | None needed, because the reward is a fixed amount |
| Uses | One per customer during the test, counted per payment |
| Stacking | None |
| End date | Four weeks, no automatic renewal |
| Budget | Hard cap agreed before launch, with an off switch |

In the example, a customer who really moves up adds $4.39 of margin for a $2.20 reward. The offer breaks even if **half** of redeemers would not have reached the threshold anyway. At a 5% reward that rises to 83%; at 6% it cannot make money.

Whether 3% is enough to move people is **unknown**. If it is not, the right answer is no basket discount.

**Existing SAVE20 users:** honour any end date already promised, then stop. Do not replace it with another blanket code.

## How we will measure it

- Randomly split eligible repeat customers into offer and no-offer groups before launch.
- **Decide on:** contribution per eligible customer, after discount, including those who never redeem. Cover the four offer weeks and the four weeks after.
- **Also watch:** orders per customer, median basket, and the numbers moving up and coming down to the threshold.
- Set the group sizes once we have the normal order rate and spread of contribution per customer. These files contain neither.

## When to stop

- **During the test:** stop if the budget cap is reached, or if more than half of redeemers had already reached their threshold in a recent order.
- **At the end:** do not roll out unless contribution per eligible customer beats the no-offer group by more than normal variation.

**What would change my mind on SAVE20:** evidence that at least 69% of these orders were additional, or that they brought enough later full-price orders to recover $14,578. That is about 830 extra usual-size orders.

## How sure are we

- **Measured** (`payments_with_code.csv`, `redemptions.csv`): payment, customer and redemption counts, baskets, and discounts. Every discount is 20%, every basket is $50 or more, and every redemption matches a payment.
- **Inferred:** the contribution loss, using the brief's 30% margin and each customer's prior 90-day average as the comparison.
- **Assumed:** Lumen Pantry pays the whole discount, and margin is 30% on every basket. If some variable costs are fixed per order, such as delivery, small baskets earn less than shown.
- **Unknown:** whether the code brought orders forward, added orders or kept customers from leaving. The files have no dates, no orders without the code and no non-redeemers.
- **Check the baseline:** 707 customers have a basket exactly equal to their 90-day average, to the cent. That is unusual in real orders, so confirm how the field was filled. If it was copied from the promo basket, those customers' true change is unknown. The discount alone still cuts contribution on each order by two-thirds.

**Quickest next check:** pull all orders for eligible customers for the 90 days before, the four promo weeks and the four weeks after. That would show whether order frequency rose or later orders fell, though only a holdout can prove the cause.

No `product-context.md` was found in the working folder. Definitions here come from the brief; `/product-head:setup` would record them for next time.
