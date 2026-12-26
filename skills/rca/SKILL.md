---
name: rca
description: Run a full root-cause analysis on a metric that moved, including an independent check. Use for "why is X down", "RCA this", "what happened yesterday".
---

# Metric RCA

1. Capture the metric, the period, the comparison period and who is asking. Take defaults from `product-context.md`.
2. If the number is new, recently changed or disputed, send `product-head:tracking-auditor` first. An RCA on broken data is wasted.
3. Send `product-head:metric-detective` with the definitions and sources.
4. If the finding will drive money, a rollback or a leadership message, send the write-up to `product-head:red-team` and fix what it proves wrong.
5. Deliver using `${CLAUDE_PLUGIN_ROOT}/templates/rca.md`. Lead with the verdict. Offer a stakeholder message.
