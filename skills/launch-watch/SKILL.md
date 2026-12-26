---
name: launch-watch
description: Set up and run early monitoring of a new launch with alert thresholds agreed in advance. Use for "monitor this launch", "keep an eye on", or the first hours and days after a release.
---

# Launch watch

Early monitoring finds breakage. It does not prove success.

1. Before launch, write down: core metrics, guardrails, segments, normal range at this hour and weekday, alert thresholds, who can roll back, and the end date.
2. Separate two questions. **Is it broken?** Errors, payment success, missing events: read hourly. **Is it working?** Conversion, order value, retention: read at the planned sample size only.
3. At each check, compare with the same hours in prior weeks, never with a full day.
4. Alert only when a threshold is crossed twice in a row, or once for a complete stop.
5. Keep each update under 12 lines: status (normal, watch, act), what moved, likely cause, next check. Append it to a log so that trends are visible.
6. When something breaks, run `/product-head:rca`. Recommend a rollback; do not perform one.
7. To repeat on a schedule, propose the schedule and its end date and let the user approve it.
8. At the end date, stop and hand over to `/product-head:readout`.
