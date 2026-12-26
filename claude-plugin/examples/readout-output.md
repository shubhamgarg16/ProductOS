# Readout: shorter sign-up form (Lumen Pantry)

**Decision.** Hold. Do not ship on Monday 28 December on the current numbers. The shorter form looks better (11.1% of users ordered, against 10.0%), but the traffic split was changed on day 6, so the 14-day totals are not a fair comparison. A daily breakdown could settle this without a new test. Look again on Monday; if the data has not arrived, the hold stands.

| Arm | Users | Conversions | Rate |
|---|---|---|---|
| Control | 9,120 | 912 | 10.0% |
| Treatment (shorter form) | 11,480 | 1,274 | 11.1% |

Conversion means an order within the session, the primary metric.

Difference, 95% interval, and what it is worth per month:

- **Difference:** +1.1 percentage points, or +11% relative.
- **95% interval:** +0.26 to +1.94 points (p = 0.011). This covers random noise only, not bias from the split change.
- **Monthly worth:** cannot be calculated. We have no monthly visitor count, order value or margin.

## Can we trust it?

Not yet.

- **Split check:** fails against the planned 50/50, because treatment got 55.7% of users. The day-6 change plausibly explains this: with even daily traffic, we would expect 55.7% to 56.4%, depending on when on day 6 the switch happened. The split still needs checking separately before and after the switch.
- **Effect of the split change:** treatment has a larger share of its users from the later days. If later visitors were more likely to order anyway, the lift is overstated; if less likely, it is understated. Assuming even daily traffic:

  | Late visitors' order rate above early visitors' | Effect on the result |
  |---|---|
  | About 11 to 12 points | Would explain the whole lift. Implausible on a 10% base. |
  | About 2.6 to 2.7 points | Would bring the bottom of the interval to zero. Possible, for example from a promotion or a different mix of weekdays. |

- **Contamination:** unknown. If existing users were re-assigned on day 6, some may have seen both forms. The figures above do not cover that problem.
- **Overlapping changes:** none are listed in `test.md`, but nobody has confirmed there were none.

## Guardrails

None were supplied.

| Metric | Control | Treatment | Reading |
|---|---|---|---|
| Cancelled or refunded orders | Not supplied | Not supplied | Needed before shipping |
| Payment failures | Not supplied | Not supplied | Needed before shipping |

## New and repeat customers

The test covered new visitors only, so it says nothing about existing customers. There is no repeat-purchase data. A shorter form could bring in less committed customers, so track repeat orders by arm after the test.

## What would change this decision

**Needed from engineering and analytics before Monday:**

1. Daily users and orders by arm, with the exact time of the switch.
2. Whether existing users kept their arm, and how many saw both.
3. Cancellations, refunds and payment failures by arm.
4. Any other launches or promotions during the 14 days.

With that, compare the arms separately before and after the switch, then combine the two results.

| What we find | Decision |
|---|---|
| Both splits are as expected, few or no users saw both arms, the combined interval stays above zero, and guardrails show no material harm | Ship |
| Data is clean, but the combined interval includes zero | Run a new test at a fixed split. At 60/40 it needs about 25,300 users, or three full weeks at current traffic, to have an 80% chance of detecting a 1.1-point lift |
| Users were re-assigned, or a split is off without explanation | Restart with fresh assignment |
| The combined effect is clearly negative, or a guardrail shows material harm | Stop |

These rules are proposed here; `test.md` does not include any agreed in advance. Whichever way this goes, do not change the split during a test again.
