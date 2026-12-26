# Product agents for Claude Code

Part of [ProductOS](../README.md).

The team of AI agents I use to run product. Ten specialists and eight workflows for [Claude Code](https://claude.com/claude-code), covering the work a product head repeats every week: explaining why a number moved, deciding whether a launch worked, writing the spec, setting the target, and telling people about it.

They carry judgement, not just templates. The rules come from mistakes that are easy to make with real product data: calling a traffic-mix change a conversion problem, reading a retention curve before the users have had time to return, or celebrating an order-value jump caused by three large accounts.

## See it work

I built a [fictional dataset](examples/data/funnel.csv) with two causes hidden in it, then asked:

> Orders per visitor fell in week 8. Why, and what should we do?

| Hidden cause | What the agents reported |
|---|---|
| A burst of low-intent social traffic | 57% of the drop, zero orders lost, "do not cut the social campaign because of this metric" |
| Checkout completion fell for search and referral shoppers on mobile | 34% of the drop, about 167 orders lost, partial rollback with a test to confirm the cause |

The report also points out that social shoppers on mobile were unaffected, so the new address form is a suspect and not yet a proven cause. [Full RCA](examples/rca-output.md).

In a second case, a team wants to ship a test showing +11% with p = 0.011. The agents say hold: the traffic split was changed on day 6. [Full readout](examples/readout-output.md).

Every agent has been tried on a case with a trap in it: [see all the tests](examples/README.md). Outputs are unedited and all data is invented.

## The agents

| Agent | Job |
|---|---|
| [metric-detective](agents/metric-detective.md) | Why did this number move, and is the move real? |
| [experiment-analyst](agents/experiment-analyst.md) | Design tests, read them out, say ship or hold |
| [retention-analyst](agents/retention-analyst.md) | Who comes back, why, and which lever is largest |
| [pricing-strategist](agents/pricing-strategist.md) | Prices, plans and promotions that earn their cost |
| [tracking-auditor](agents/tracking-auditor.md) | Can these numbers be trusted? |
| [spec-writer](agents/spec-writer.md) | Ideas into documents engineers can estimate |
| [planning-partner](agents/planning-partner.md) | Targets, priorities, and whether the roadmap adds up |
| [market-scout](agents/market-scout.md) | Competitors and customer feedback, sourced and dated |
| [stakeholder-writer](agents/stakeholder-writer.md) | The update people read and act on |
| [red-team](agents/red-team.md) | Independent review before anything important is shared |

## The workflows

| Command | What it does |
|---|---|
| `/product-head:setup` | Teach the agents this company's metrics, data and definitions |
| `/product-head:chief-of-staff` | Hand over a broad request; it picks the agents |
| `/product-head:rca` | Investigate a metric, with an independent review |
| `/product-head:readout` | Ship, hold or stop |
| `/product-head:launch-watch` | Monitor a launch with thresholds set in advance |
| `/product-head:spec` | Idea to reviewed PRD |
| `/product-head:weekly-review` | One page: what moved, what shipped, what needs deciding |
| `/product-head:plan-quarter` | Baselines, targets, roadmap, and what not to do |

## Install

In Claude Code:

```
/plugin marketplace add shubhamgarg16/ProductOS
/plugin install product-head@shubham-product
```

Then open the folder you work in and run `/product-head:setup`.

## How it moves between companies

```mermaid
flowchart LR
  A["This repo<br/>methods, agents, templates"] --> C["Your working folder"]
  B["product-context.md<br/>private, one per company"] --> C
  C --> D["Analysis, specs, plans"]
```

The method is public and travels. Definitions, data and decisions live in one private file that stays with the company. The setup workflow creates it, and a [repository check](../scripts/check_repo.py) scans for email addresses, credentials, private links and any company terms I list, before I publish.

## Design choices

- **Arithmetic is code.** [`pmstats.py`](scripts/pmstats.py) handles mix and rate splits, experiment checks, sample size, revenue concentration, matured cohorts and promo break-even. It has no dependencies and has tests.
- **The reviewer does not see the author's reasoning.** `red-team` gets the output and the data, and recomputes the numbers that matter.
- **Certainty is labelled** as measured, inferred or assumed, and it survives into the final message.
- **Agents draft, people act.** They are instructed not to send messages, change live settings or roll back releases.

## Limits

- The tests are single runs on clean, invented data. Real data is messier, and the first job there is usually the tracking audit.
- The agents follow instructions; they are not a security boundary. Use read-only data access.
- Check any number before it drives an expensive decision.

## Related

[pm-artifacts](https://github.com/shubhamgarg16/pm-artifacts) holds my PRD, prioritisation, roadmap and unit economics templates.

MIT licence.
