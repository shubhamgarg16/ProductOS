# Your products

Each product is a folder here, and appears in the product menu in ProductOS. **Git ignores everything in this folder except this file**, so product data never reaches the repository.

```
products/
  my-product/
    context.md          what it is, goals, definitions, dated findings
    data/
      events.csv        any of: events, users, revenue, feedback, roadmap, competitors
    sync/
      events.sql        optional: refreshes data/events.csv from Metabase
```

**Add a product** on the Data page, or make the folder by hand and restart. Column names are in [docs/DATA.md](../docs/DATA.md).

**context.md** starts with `# Name`, then a one-line description. Claude reads it with every question. A line such as `- 2026-01-31: Activation was 41%` becomes a dated finding that agents can cite. They are told that it comes from earlier work and was not recomputed.

**Update from Metabase (optional).** In `.env`, set `METABASE_URL` and `METABASE_KEY_FILE`, the path of a file that holds only the key. Then add one query per file type:

```sql
-- database: 3
-- days: 180
SELECT user_id, DATE(created_at) AS event_date, name AS event_name
FROM events WHERE created_at >= '{since}'
```

- Only one SELECT per file. Use a read-only Metabase key as well: this check is a safety net, not a security boundary.
- Columns that look like emails, phone numbers, names or secrets are refused.
- Leave out today, which is only part of a day and looks like a sudden drop.
- A failed update keeps the last good file. If the server refuses access, the update stops and does not retry.

Removing a product in the app moves its folder to `products/.removed`.
