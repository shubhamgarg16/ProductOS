# Can we trust `order_completed`? (1 to 14 May 2030)

**No, not as a raw count.** It shows 5,135 orders; the billing ledger has 3,829 paid orders, so it overstates by 1,306 (34.1%). Three defects explain the whole gap, with no remainder. Use the ledger for order counts until they are fixed.

**Do not just remove duplicates and move on.** That gives 3,836, only 7 above the ledger, but by luck: 138 failed web orders wrongly counted nearly cancel 131 paid orders never logged.

## Reconciliation (measured)

| Step | Orders |
|---|---:|
| Paid orders in ledger | 3,829 |
| + Android orders logged twice | +1,299 |
| + Failed web orders logged as completed | +138 |
| − Paid orders not logged on 9 May | −131 |
| **= `order_completed` rows** | **5,135** |
| Remainder | **0** |

I assumed "completed" means ledger status `paid`. The ledger's 4,200 rows also include 371 failed orders.

## Defects

| Defect | Since when | Size | Numbers affected |
|---|---|---|---|
| Android fires twice, always 2 seconds apart | 1 May or earlier, ongoing | All 1,299 logged Android orders | Android orders +94%; its share of orders shows 51%, really 35% |
| Web fires on failed orders | 1 May or earlier, ongoing | 138 of 140 failed web orders; the other 2 fell in the 9 May gap | Web orders; web payment success cannot be measured |
| No events on any platform | 9 May, 01:51 to 14:01 | 131 paid orders lost (51 web, 40 Android, 40 iOS) | 9 May: 48% of that day's paid orders |
| iOS sends no user id | 6 May, ongoing | All 605 iOS events since then | Buyers, repeat rate, funnels by user. Not order counts |

**Inferred, not proven:**
- Android: the fixed 2-second gap suggests an automatic retry or a second trigger, not customers ordering twice.
- Web: the event probably fires when the order is submitted, not when payment succeeds.
- 9 May: a shared pipeline or export failure is likely, because all platforms stopped together while the ledger kept recording.
- iOS: the clean start on 6 May suggests a release or configuration change.

## Fixes, in priority order

1. **Android: send once per order.** Check: over a full day, Android rows equal distinct Android `order_id`s.
2. **Web: fire only after payment succeeds; log failures as `order_failed` with a reason.** Check: a forced failed payment produces no `order_completed`, and no `order_completed` joins to a `failed` ledger row.
3. **9 May: find the cause, backfill from the ledger, add an alert.** Check: all 131 paid orders appear once; an hour with paid orders but no events triggers the alert.
4. **iOS: restore `user_id`; backfill by `order_id`.** Check: zero blank ids over a full day.
5. **Daily reconciliation against the ledger.** Check: it alerts when distinct events and paid orders differ by more than 0.5% on any platform.

## What to use meanwhile

- **Order counts, revenue and buyers:** the ledger, `status = paid`.
- **If you must use events:** count distinct `order_id`, join to the ledger, keep only `paid`, and exclude 9 May. The remaining 3,555 orders match the ledger exactly. For users, take `user_id` from the ledger.

## Periods to exclude from past reports

- **All 14 days:** raw totals, Android counts, platform share, and web counts.
- **9 May:** any event-based figure, even after removing duplicates.
- **6 May onward:** iOS figures by user.
- **Before 1 May:** treat as suspect. Android and web were already wrong on the first day of the export.

## Not verified

- Root causes: these need app code, release history and pipeline logs.
- Whether the 9 May events were lost at collection or only missing from this export. Checking the raw event store would settle it.
- Whether the ledger is itself complete, and whether `failed` orders were later paid under another order id.
- When events really fired. Every first event matches the ledger time to the second, so the timestamp may be copied from the order.
- The team's own definition of "completed": no `product-context.md` was in this folder, and parent folders could not be checked. `/product-head:setup` creates one.

## Appendix

**By platform (measured)**

| Platform | Event rows | Distinct orders | Paid in ledger | Raw error |
|---|---:|---:|---:|---:|
| Android | 2,598 | 1,299 | 1,339 | +94.0% |
| iOS | 963 | 963 | 1,003 | −4.0% |
| Web | 1,574 | 1,574 | 1,487 | +5.9% |
| Total | 5,135 | 3,836 | 3,829 | +34.1% |

**Outside 9 May, after removing duplicates:** Android (1,250) and iOS (928) match paid orders exactly. Web shows 1,508 against 1,377 paid; the 131 extra are all failed orders. This 131 is a different set from the 131 paid orders lost on 9 May.

**Against all 4,200 ledger rows:** 4,200 + 1,299 duplicates − 131 paid orders lost − 233 failed orders with no event (143 Android, 88 iOS, 2 web) = 5,135.

**Checks that passed:** no event lacks a ledger order, no ledger order id repeats, platforms always agree, and every filled-in user id matches the ledger. The 9 May gap is the only stretch with an hour of zero events.

**Tracking plan**

| Event | Fires when | Required properties | Question it answers | Priority |
|---|---|---|---|---|
| `order_completed` | Payment is confirmed, once per order | `order_id`, `user_id`, `platform` | How many orders were paid? | P0 |
| `order_failed` | Payment fails, once per attempt | `order_id`, `user_id`, `platform`, `failure_reason` | How often does payment fail, and why? | P0 |
