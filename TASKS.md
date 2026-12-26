# Tasks

`[x]` done and tested. `[~]` done, with a stated limit. `[ ]` open.

## Foundation
- [x] Python 3.12 and PostgreSQL inside the project folder
- [x] Database models and migration
- [x] Synthetic Groing workspace with planted patterns

## Agents
- [x] Shared LangGraph agent: gather, write, validate
- [x] Strategy, Analytics, Customer, PRD and Competitive agents
- [x] Copilot: route, analysts in parallel, builders, combined answer
- [x] Demo mode
- [~] Claude API mode: tested with a local stand-in, not the live API
- [x] Several products, each with a local folder, context file and data files
- [x] Claude plan mode: one copilot question and one PRD run for real
- [~] Web research on competitors: same limit

## API and dashboard
- [x] Runs, steps and history
- [x] CSV upload, column detection and row checks
- [x] PRD and report export
- [~] Approval gate: tested with a stand-in for GitHub, no real issue created
- [x] Dashboard, copilot, agents, data, history, approvals and settings pages

## Quality
- [x] Unit, API and Claude-mode tests
- [x] Evaluations for every agent, demo mode
- [x] Every flow checked in a browser, desktop and phone width
- [~] Docker: files written, not run
- [x] Earlier `product-head-agents` repository merged into `claude-plugin/`

## Next
- [ ] Run the evaluations against Claude and record the scores
- [ ] Run the Docker setup on a machine with Docker
- [ ] Add a login before any shared use
