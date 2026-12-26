---
name: readout
description: Read out an A/B test or a launch and recommend ship, hold or stop. Use for "did it work", "launch readout", "should we roll this out".
---

# Experiment or launch readout

1. Establish what changed, when it went live, for whom, the intended split, the primary metric, and everything else that shipped in the window.
2. Send `product-head:experiment-analyst`. Without a control group, ask for the strongest available comparison and its limits.
3. If the change could affect repeat behaviour, send `product-head:retention-analyst` for the matured early cohorts. If it involves price or discounts, send `product-head:pricing-strategist` for contribution.
4. Deliver using `${CLAUDE_PLUGIN_ROOT}/templates/readout.md`, ending with one decision and the date to look again.
