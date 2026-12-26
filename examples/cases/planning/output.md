# Plan: Q3, Lumen Pantry

**The bet.** New customers come back when the first box arrives on time and week 2 is already chosen, so Q3 goes on those two things and little else. The evidence supports an expected 37.5% repeat rate, not 42%: fixing every known driver in full reaches only 39.55%.

**Decisions needed from leadership**
1. Replace the 42% target with 36% committed, 37.5% expected, 39% stretch.
2. Name an owner for late first deliveries. It is the largest driver and nothing on the roadmap addresses it.
3. Agree to leave out the home page redesign, loyalty points and dark mode (the CEO's request) this quarter.

## Goals

One outcome: more new customers order again within 30 days.

| | |
|---|---|
| **Definition** (assumed, not in the brief) | New customers who place a second order within 30 days of their first, divided by all new customers who joined that month |
| **Baseline** | 34.0% (34.2%, 33.8%, 34.0% last quarter; flat) |
| **Committed** | 36.0%: the week-2 fix delivers its full estimate and late delivery adds nothing |
| **Expected** | 37.5%: the week-2 fix in full, plus half the late-delivery estimate (the half is my assumption) |
| **Stretch** | 39.0%: both in full |
| **Measured on** | Customers who join in the last month of Q3, read 30 days after the quarter ends |
| **Leading indicators** | Share of first deliveries arriving late (25% now); share of new customers with no week-2 recipe (40% now) |
| **Guardrails** | Discounts and credits per new customer do not rise; new customers stay near 3,000 a month. Discount baseline is not in the brief; set it and a limit by week 2 |

**Why the last month.** Work ships during the quarter, so earlier customers will not have seen it. The 30-day wait also means that by the end of week 12, only customers who joined in roughly the first 54 days have a final result.

## Does it add up?

No, not to 42%.

| Driver | New customers affected | Lift for those affected | Effect on the goal | Roadmap item |
|---|---|---|---|---|
| First delivery arrives late | 25% (750 a month) | +12 points | **+3.00 points** | **None** |
| No recipe chosen for week 2 | 40% (1,200 a month) | +5 points | +2.00 points | Week-2 recipe suggestions |
| Did not install the app | 55% (1,650 a month) | +1 point | +0.55 points | App install banner |
| **All three** | | | **+5.55 points, to 39.55%** | |

**Gap to target:** the ask is +8 points. All three drivers fixed in full leave it **2.45 points short**, about 74 customers a month.

- **The roadmap as proposed does worse.** Only two of its five items map to a driver. Together they add at most 2.55 points, to 36.55%.
- **It also does not fit.** The five items need 35 engineer-weeks; 28.8 are available.
- **5.55 is probably a ceiling.** It assumes no customer has two of these problems. Overlap would shrink the total.
- **These are estimates, not proven effects.** Customers who choose a recipe or install the app may be the ones who would have returned anyway.

## Roadmap

Capacity: 3 engineers x 12 weeks = 36 engineer-weeks, less 20% for on-call and support = **28.8**.

| Horizon | Item | Driver | Engineer-weeks | Confidence |
|---|---|---|---|---|
| **Now** (weeks 1-2) | Find out why first deliveries are late and size a fix | Late delivery | 2 (my timebox) | High that it is worth doing |
| **Now** (weeks 1-4) | Week-2 recipe suggestions | No week-2 recipe | 6 | Medium: sized, effect untested |
| **Next** (weeks 3-8) | Fix the main cause of late first deliveries | Late delivery | Up to 11.2 (a cap, not an estimate) | Low until diagnosed; highest impact |
| **Later** (weeks 9-12) | App install banner | App not installed | 3 | Low: small effect |
| **Later** (weeks 9-12) | Held for whichever of the two main fixes needs more work | Either | 6.6 | Not applicable |
| | **Total** | | **28.8** | |

**Why this order**

| Item | Points on the goal | Engineer-weeks | Points per engineer-week | Easy to undo? |
|---|---|---|---|---|
| Late first delivery | 3.00 | Not sized | Unknown; 0.23 if it uses the full 13.2 | Depends on the fix |
| Week-2 suggestions | 2.00 | 6 | 0.33 | Yes (assumed) |
| App install banner | 0.55 | 3 | 0.18 | Yes (assumed) |

- Late delivery has the most impact and the least certainty, so it gets a cheap diagnosis before any build.
- The cap is what the team can deliver by week 8: 19.2 engineer-weeks, less 6 for suggestions and 2 for diagnosis. A fix that lands later misses the customers we measure.
- The banner ships too late to count towards the Q3 number, so no target relies on it.

## Not doing, and why

| Item | Engineer-weeks | Why | What would bring it back |
|---|---|---|---|
| Home page redesign | 10 | "Overall engagement" is not one of the known drivers | Evidence that the home page affects second orders |
| Loyalty points | 12 | "Retention" with no driver or estimate behind it; would take 42% of capacity | A small test showing rewards bring new customers back without raising discount cost |
| Dark mode | 4 | No link to repeat orders | A CEO decision to fund it as a labelled exception. It would use 4 of the 6.6 held weeks |

## Checkpoints

| Date | What we look at | What would change the plan |
|---|---|---|
| **End of week 2** | Causes of late deliveries, and a sized fix | No fix that fits 11.2 engineer-weeks and ships by week 8: drop expected to 36%, tell leadership that week, and move the freed time to week-2 suggestions |
| **End of week 6 (mid-quarter)** | Share with no week-2 recipe, suggestions against a group without them; progress on the late-delivery fix | Share still above 30% with suggestions on (my threshold): rework before full release. Late-delivery fix not on track for week 8: drop expected to 36% |
| **End of week 8** | Both fixes live for all new customers; late share falling | Late share still above 12.5%, half of today's: the expected target is at risk, so use the held weeks here |
| **30 days after quarter end** | Final repeat rate for last-month customers | Below 36%: the driver estimates were too high; redo them before planning more on the same drivers |

**What the tests can and cannot show in Q3**
- **Week-2 suggestions:** proving a 5-point lift takes about 2,900 affected customers, or 73 days, plus 30 days to mature. That does not fit, so judge it in-quarter on recipe choice.
- **Late delivery:** proving a 12-point lift takes about 520 affected customers, or 21 days, plus 30 to mature. Start a partial release as early as possible; the result will probably land after quarter end.
- **App banner:** a 1-point lift would take over 70,000 affected customers. It cannot be proven at this volume.
- **Final reading:** with 3,000 customers, a month's rate can differ from the 34% baseline by about 2 points through chance alone. A result of 36% would sit right at that edge.

Test sizes use 34% as the starting rate for every group, because the brief gives no rate by driver.

## Certainty

- **From the brief:** baseline, monthly volume, driver sizes and lifts, effort for the five items, team size, 20% support load.
- **Calculated from those:** effects on the goal, the 2.45-point gap, capacity, test sizes.
- **Assumed by me:** the metric definition, the half-effect in the expected target, the 2-week diagnosis, the 30% checkpoint, the week-by-week timing, about 100 new customers a day, and that any engineer can work on any item.

## Open questions

1. Does "+12 points" assume every late delivery is fixed, or a realistic share? If every one, stretch needs late deliveries near zero.
2. How many customers have more than one of the three problems? This decides how far below 39.55% the real ceiling is.
3. Is lateness something engineers can fix, or does it sit with the courier or warehouse? If the latter, engineering time will not move it alone.
4. Had last quarter's final month completed its 30 days when it was measured? If not, the baseline is too low.
5. Is Q3 seasonally different? Three months of history cannot show it.
