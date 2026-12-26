# Architecture

```mermaid
flowchart LR
  UI["Next.js dashboard<br/>port 3000"] -->|/api, passed on by the server| API["FastAPI<br/>port 8000"]
  API --> DB[("PostgreSQL")]
  API --> R["Runner<br/>4 threads"] --> G["LangGraph"]
  G --> M["Python analysis"]
  G -->|Claude mode only| C["Claude API"]
  API -->|after approval| GH["GitHub"]
```

## One agent

All five agents run the same graph in [`base.py`](../backend/app/agents/base.py). A specialist is an `AgentSpec`: a name, an output schema, instructions, a `gather` function and a `compose` function.

```mermaid
flowchart LR
  gather["gather<br/>compute facts"] --> write["write<br/>rules or Claude"] --> validate["validate<br/>check citations and numbers"]
  validate -->|problems, first draft, Claude mode| write
  validate --> done["save"]
```

To add an agent, write its module, add its output class to `outputs.py`, and list it in `registry.py`. To let the copilot use it, also add it to the agent ids in `outputs.py`, to `ANALYSTS` or `BUILDERS`, and to the demo routing words in `copilot.py`.

## The copilot

```mermaid
flowchart LR
  route --> a["Analytics"] & b["Customer"] & c["Competitive"] --> gate --> d["Strategy"] & e["PRD"] --> answer
```

`route` picks the agents. The chosen analysts run in parallel. Strategy and PRD start after them and receive their findings and evidence. If one agent fails, the others still answer and the gap is reported.

## Where things are

| Path | Contents |
|---|---|
| `backend/app/analysis/` | Metrics, feedback, roadmap and competitor calculations. No database or AI |
| `backend/app/agents/` | Agents, copilot, output schemas, evidence check, Claude client |
| `backend/app/datasets.py` | CSV parsing, column detection, row checks |
| `backend/app/products.py` | Product folders: context file, data files, loading |
| `backend/app/sync.py` | Optional refresh of data files from Metabase |
| `backend/app/sample.py` | The synthetic product and its planted patterns |
| `backend/app/actions.py` | The only code that writes to an outside service |
| `backend/evals/` | Evaluations with known answers |
| `frontend/` | Dashboard |
| `claude-plugin/` | Agents and workflows for Claude Code |

## Security

- Keys are read from `.env` on the server. They are never sent to the browser, stored in the database or logged.
- There is no login, so the servers listen on this computer only. Requests that carry another site's address are refused, which stops other web pages from using the app.
- Customer text and web pages are marked as data in prompts, and an evaluation checks that an instruction hidden in feedback is not followed in demo mode. This lowers the risk of prompt injection but does not remove it, so agents have no tools that change anything.
- An approved action can be sent only once, even after a double click.

- In plan mode, ProductOS starts the Claude Code program with no tools, no personal settings and an empty folder. It never reads the sign-in, and it removes API keys from that program's environment.

## Metric rules

- **Active user:** did something other than sign up, log in or view a page.
- **DAU** is a 7-day average, **WAU** covers 7 days, and **MAU** covers 28. All end on the last date in the file.
- **Activation:** a value action within 7 days of joining. Newer users are left out.
- **Retention, week N:** active on days 7N to 7N+6 after joining. Users who have not had the full week are left out.
- **Average payment** is shown with the median and without the largest 1%.
