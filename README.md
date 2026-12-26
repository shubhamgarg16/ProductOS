# ProductOS

A working set of AI agents for product leaders. Upload your product data, ask a question, and see which specialists worked on it, what they found, and the evidence behind every claim.

![The dashboard with demo data](docs/dashboard.jpg)

It runs without an API key in demo mode, or with Claude when you add one.

## Start it

You need macOS or Linux, Python 3 and Node.js 22.

```bash
git clone https://github.com/shubhamgarg16/ProductOS.git && cd ProductOS && ./scripts/dev.sh
```

Open http://localhost:3000. The script installs Python 3.12, PostgreSQL and all packages inside the project folder. Nothing is installed system-wide.

With Docker instead: `docker compose up --build`. The Docker setup has not been run yet; see [Limits](#limits).

## The agents

| Agent | What it does | File it needs |
|---|---|---|
| Product Strategy | Scores the roadmap, gives each item a verdict, finds problems nobody planned for | roadmap |
| Product Analytics | Active users, activation, retention, revenue, feature adoption | events or revenue |
| Customer Intelligence | Themes, sentiment and pain points, counted by customer and not by message | feedback |
| PRD Writer | Turns an idea into requirements, edge cases, tracking and a rollout plan | none |
| Competitive Intelligence | Gaps and advantages, checked against what your customers ask for | competitors |

The **Copilot** picks the specialists for a question, runs the analysts in parallel, passes their findings to Strategy or the PRD Writer, and combines the result.

![The copilot, with four agents working on one question](docs/copilot.jpg)

## How it keeps answers honest

- **Code does the arithmetic.** Every metric is computed in Python from the files. Agents receive the results and explain them.
- **Claims cite evidence.** Each one is marked measured, inferred or assumption, and links to the fact, method and file.
- **A check runs after every answer.** Invalid citations are removed, claims left without support become assumptions, and numbers that match no evidence raise a warning. In Claude mode, the agent gets one chance to fix them first.
- **Data is labelled.** A product holds demo data or your data, never both. Exports carry the same label.
- **Nothing leaves without approval.** A GitHub issue is drafted, shown in full, and sent only when you approve it.

## Demo mode and Claude mode

| | Demo mode | Claude mode |
|---|---|---|
| Needs a key | No | Yes |
| Numbers | Computed from the files | The same |
| Who writes the answer | Fixed rules | Claude |
| Understands your wording | No, runs a standard analysis | Yes |
| Copilot routing | Keywords | Claude |
| Web research on competitors | No | Optional |

**With your Claude plan, no key.** Install [Claude Code](https://code.claude.com/docs/en/setup), run `claude` once to sign in, set `LLM_MODE=plan` in `.env`, and restart. Usage counts towards your plan limits. This is for your own use on your own computer: do not serve other people through your plan. Web research is not available this way, and it does not work inside Docker.

**With the Claude API, billed separately.** Choose one:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

With an API key, put it in `.env`. With `ant auth login`, set `LLM_MODE=live` in `.env`. Then restart.

In API mode, the default model is `claude-opus-5-6`, which needs 30-day data retention on your Anthropic account. Under zero data retention, set `ANTHROPIC_MODEL=claude-opus-5-5`. If a safety filter declines a request, Anthropic's fallback feature retries it on another model. New runs stop when the day's estimated spend reaches `DAILY_COST_LIMIT_USD`, which is $5 by default.

In Claude mode, computed facts and up to 400 feedback messages per run go to Anthropic. Emails and phone numbers are removed and customer ids replaced, but names inside messages are not. Raw events and payments are not sent.

## Use your own data

Add a product on the Data page and upload CSV files. Each product has its own folder in `products/`, with a context file for goals, definitions and past findings. Git ignores those folders. A product can also [refresh its files from Metabase](products/README.md). Column names are detected and you can correct them. [File formats](docs/DATA.md).

## Tests

```bash
./scripts/test.sh
```

This runs unit, API, Claude-mode and evaluation tests side by side. The demo data has known answers planted in it, such as a drop in activation, one customer who writes 40 times, one very large payer, and an instruction hidden inside a feedback message. The [evaluations](backend/evals/test_agents.py) check that each agent handles them.

To score Claude itself (this costs money):

```bash
cd backend && EVAL_LIVE=1 EVAL_ANTHROPIC_API_KEY=your-key .venv/bin/python -m pytest evals
```

## Use the agents inside Claude Code

[`claude-plugin/`](claude-plugin/README.md) holds ten more agents and eight workflows for everyday product work: finding why a metric moved, reading out experiments, pricing, tracking audits and stakeholder updates.

```
/plugin marketplace add shubhamgarg16/ProductOS
/plugin install product-head@shubham-product
```

## Limits

- **Claude answers have not been scored.** Plan mode has run one real copilot question and one PRD. API mode has been tested only with the real SDK and a local stand-in. The evaluations have not been run on Claude yet.
- **Docker files are written but not run.** The machine this was built on has no Docker.
- **There is no login.** Run it on your own computer. Do not put it on the internet as it is.
- Demo-mode themes come from English keyword matching, so unusual wording is missed.
- Uploads are limited to 8 MB and 500,000 rows.
- The daily spend limit is checked before each call, so agents running at the same time can go slightly over it.

More: [architecture](docs/ARCHITECTURE.md) · [tasks](TASKS.md) · [development log](DEVELOPMENT_LOG.md) · MIT licence
