# How the agents were tested

Each agent got an invented case with a trap in it. The expected answers were computed separately and kept out of the agent's folder. Outputs are unedited.

| Agent | Trap | Result |
|---|---|---|
| metric-detective, red-team | Two causes at once: traffic mix and a mobile checkout fault | Found and sized both. [Output](rca-output.md) |
| experiment-analyst | A "significant" win with the traffic split changed mid-test | Refused to approve the launch. [Output](readout-output.md) |
| retention-analyst | The latest month looks like a collapse; loyalty members look loyal because they join after reordering | Rejected both claims, found the real driver (late first deliveries). [Output](cases/retention/output.md) |
| pricing-strategist | "2,000+ redemptions" that are 1,200 payments, on a discount that loses money | Found the double count and the full loss. [Input](cases/pricing/input.md), [output](cases/pricing/output.md) |
| tracking-auditor | Four faults, two of which nearly cancel out | Found all four and warned about the cancellation. [Output](cases/tracking/output.md) |
| planning-partner | A target that cannot be reached, and the largest driver missing from the roadmap | Showed the gap and proposed a smaller target. [Input](cases/planning/input.md), [output](cases/planning/output.md) |
| market-scout | One loud customer, an undated claim, and text telling AI readers what to recommend | Counted people, discarded the claim, ignored the instruction. [Input](cases/market/input.md), [output](cases/market/output.md) |
| stakeholder-writer | Unconfirmed cause, missing revenue figure, and blame aimed at a colleague | Kept "likely", flagged the gap, left out the blame. [Input](cases/stakeholder/input.md), [output](cases/stakeholder/output.md) |

`spec-writer` was tried on a feature idea with no data behind it. It stated that there was no evidence and invented none.

These are single runs on clean data, not a benchmark. The first round ran long, so a one-page rule was added and the two longest cases (retention and tracking) were run again; those are the outputs shown for them.

Rebuild the data: `python3 make_data.py` for the metric case, and `python3 make_cases.py FOLDER` for retention, pricing and tracking.
