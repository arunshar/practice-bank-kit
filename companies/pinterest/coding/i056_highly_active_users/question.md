# i056: Share of highly active users per country (SQL)

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Data Science (from the related report) | **Level:** not tagged | **Round:** technical phone screen with SQL and Python (from the related report) | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported Pinterest interview (Sep 2026).

## Problem

You have one table of impressions:

`impressions(impression_id, user_id, pin_id, surface, impression_ts, country_code)`

Each row says that a user saw a pin on some surface of the product. Sample `surface` values are `home`, `search` and `related_pins`.

Write SQL that looks at the latest 7 calendar days, and today is one of the 7. Judge a user separately in each country.

- An **active user** of a country has one or more impressions in that country inside the window.
- A **highly active user** of a country passes both of the next two tests with that country's impressions only.
  - The user was active on 4 or more different calendar dates.
  - On one date or more, the user used 3 or more different surfaces.

A user who reaches three surfaces only by adding up several days does not pass the second test.

Return one row per country with these columns, in this order:

1. `country_code`
2. `active_users`
3. `highly_active_users`
4. `highly_active_pct`, which is `highly_active_users / active_users * 100`, rounded to 2 decimals

Sort by `highly_active_pct` from high to low, and then by `country_code` from low to high.

**Practice interface:** `highly_active_report(rows, today)` takes rows in the column order above and `today` as `"YYYY-MM-DD"`. It returns a list of tuples with the four result columns. This interface is mine and it is not part of the source.

## Examples

**Example 1 (from the source, which gives it only as a summary):** In the US, `user_1` is active on 4 days, and one of those days has 3 different surfaces. `user_2` is active on 1 day.

```text
US, 2, 1, 50.00
```

The concrete rows below are mine. They match that summary with `today = "2026-09-10"`.

| user_id | surface | impression_ts | country_code |
|---|---|---|---|
| user_1 | home | 2026-09-07 09:00:00 | US |
| user_1 | search | 2026-09-07 10:00:00 | US |
| user_1 | related_pins | 2026-09-07 11:00:00 | US |
| user_1 | home | 2026-09-08 09:00:00 | US |
| user_1 | home | 2026-09-09 09:00:00 | US |
| user_1 | home | 2026-09-10 09:00:00 | US |
| user_2 | home | 2026-09-10 12:00:00 | US |

**Example 2 (mine):** A user has 4 active days and uses `home`, `search` and `related_pins` on three different days. The user is active and is not highly active, so a country with only this user returns `(code, 1, 0, 0.0)`.

## Constraints

The source states no size limits. The rules in the Problem section are the whole contract from the source. The Assumptions section fills the gaps.

## Variants

The source lists no variants.

## Follow-ups

The source lists no follow-ups. The practice follow-ups below are mine.

1. How would you port the query to PostgreSQL, and what changes when timestamps carry a time zone?
2. The table holds billions of rows. How do you keep this query affordable when it runs every day?
3. A product manager wants the same share for each of the last 30 days. How do you compute it?
4. How do you report each user in one home country only, instead of once per country?
5. How would you test this query before you trust its numbers?

## Assumptions

- **Today:** The caller passes today as a parameter, so a run can be repeated.
- **Window:** The window runs from `today - 6 days` at 00:00:00 through the last second of `today`. Rows before or after the window are ignored.
- **Time zone:** `impression_ts` is text in the form `YYYY-MM-DD HH:MM:SS`, in UTC and with no offset. A calendar date is the UTC date.
- **NULL values:** A row with a NULL `country_code`, `user_id` or `impression_ts` is ignored. A row with a NULL `surface` makes the user active on that date, but it adds no surface.
- **Surface and country names:** They are compared as exact strings, so `Home` and `home` are two surfaces. An empty string counts as a value.
- **Duplicates:** Repeated rows do not change any count.
- **Empty countries:** A country with no impression in the window has no row. A country with active users and no highly active user has a row with 0.0.
- **Rounding:** A value exactly halfway rounds up, so 3.125 becomes 3.13.
- **Sort ties:** The sort compares the rounded percentage. Two countries with the same rounded value are sorted by `country_code`.
- **Invalid input:** The practice function raises `ValueError` for a row that does not have 6 fields, and for a malformed or impossible `today` or timestamp. It also rejects `today = "9999-12-31"`, which has no following day.
