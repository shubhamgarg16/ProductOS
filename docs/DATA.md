# File formats

CSV with a header row. Comma, semicolon, tab and pipe separators work. Fields in **bold** are required. Other common header names are recognised, and you can match columns by hand.

| Type | Columns | Notes |
|---|---|---|
| events | **user_id**, **event_date**, event_name, feature | Without `event_name`, every row counts as use |
| users | **user_id**, **signup_date**, segment | Without this file, join dates come from sign-up events, or from the first event seen |
| revenue | **user_id**, **payment_date**, **amount**, is_first | Negative amounts are refunds. Use one currency. `is_first` (1 or 0) marks a customer's first ever payment, and adds new against repeat averages and the 30-day repeat rate |
| feedback | **text**, user_id, date, rating, source | Without `user_id`, one person writing often looks like many |
| roadmap | **item**, **reach**, **impact**, **confidence**, **effort**, theme, description | Confidence as 0.8 or 80. Effort in person-weeks |
| competitors | **competitor**, **feature**, **support**, **is_us**, source, observed_on, theme | Support: yes, partial or no. `is_us`: yes on your own rows |

**Themes** link roadmap items and competitor features to customer feedback. Use these words: `reliability`, `performance`, `output_quality`, `usability`, `onboarding`, `pricing`, `billing`, `integrations`, `export`, `support`, `collaboration`, `trust`.

**Dates** can be ISO, such as 2026-01-31, or day and month with slashes. The order is worked out from the whole column. If it could be either, day comes first and the Data page says so.

**Rows left out:** rows with a missing or unreadable required value are skipped. The Data page shows how many and why. Repeated rows are dropped only when the file has an `event_id`, `payment_id`, `feedback_id` or `id` column.
