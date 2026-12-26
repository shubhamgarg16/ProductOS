---
name: setup
description: Create or refresh product-context.md for the current company - metric definitions, data sources, exclusions, segments and launches. Use when starting at a new company or product, or when agents keep guessing definitions.
---

# Set up the product context

Goal: a `product-context.md` in the user's working folder that makes every agent useful at this company.

1. If the file exists, read it and offer to refresh only stale parts.
2. Gather what you can first: README files, docs in the folder, connected analytics tools. Do not ask for what you can look up.
3. Ask for the rest in one short round, at most five questions: what the product sells and to whom, the one number that matters now, how it is defined, where the data lives, what must be excluded.
4. Fill `${CLAUDE_PLUGIN_ROOT}/templates/product-context.md`. Mark unknowns as `UNKNOWN`; never guess a definition.
5. Check one metric end to end: compute it and ask whether it matches the dashboard they trust.
6. If the folder is a git repository, confirm the file is ignored before writing it.

Never store passwords, keys or customer records in it. Store the name of the place where a key lives.
