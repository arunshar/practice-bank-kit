# i057: Top two categories by engagement rate in each country (SQL)

**Metadata:** kind coding, topic heaps, top-k, intervals and sweep line, roles Data Science (from the related report), level not tagged, round technical phone screen with SQL and Python (from the related report), difficulty not tagged, reported Sep 2026, 1 mention.

**Source:** a reported Pinterest interview (Sep 2026). The source defines the tables, the query rules, the output columns and one small example. The function signatures, the variants, the follow-ups and Example 2 are ours.

## Problem

You have two tables.

| Table | Columns |
|---|---|
| `events` | `event_id`, `user_id`, `pin_id`, `event_type` (`impression` or `click`), `event_ts`, `country_code` |
| `pin_info` | `pin_id`, `category` |

`pin_info` gives the category of each Pin. Write SQL that reports category engagement over the most recent 30 calendar days, with today counted as one of them.

1. Match each event to its category through `pin_id`.
2. For every pair of `country_code` and `category`, report `impressions` (the number of impression events), `clicks` (the number of click events) and `engagement_rate`, which is `clicks / impressions`.
3. Keep only the pairs that have at least 2 impressions.
4. Inside each country, rank the categories by `engagement_rate` from high to low. Equal rates share a rank.
5. Return every row with rank 1 or 2, including all tied rows.

The columns are `country_code, category, impressions, clicks, engagement_rate, rank`. Sort by `country_code`, then `rank`, then `category`, all ascending.

Write this function, which runs your query through an open `sqlite3` connection and returns a list of tuples in the column order above:

```python
top_categories(conn, today, days=30, min_impressions=2, max_rank=2)
```

`today` is a date string such as `"2026-03-30"`. The last three arguments hold the numbers from the rules.

## Examples

**Example 1 (from the source):** The source gives only the counts. In the US, `food` has 2 impressions and 1 click, and `travel` has 2 impressions and 1 click. Both rates are 0.5, so both get rank 1.

```text
US, food, 2, 1, 0.5, 1
US, travel, 2, 1, 0.5, 1
```

**Example 2 (ours):** `today` is `2026-03-30`, and all events below are inside the last 30 days.

| country_code | category | impressions | clicks |
|---|---|---|---|
| CA | art | 3 | 0 |
| CA | food | 2 | 0 |
| US | art | 5 | 1 |
| US | diy | 1 | 1 |
| US | food | 4 | 2 |
| US | home | 4 | 1 |
| US | travel | 2 | 1 |

The result is:

```text
CA, art, 3, 0, 0.0, 1
CA, food, 2, 0, 0.0, 1
US, food, 4, 2, 0.5, 1
US, travel, 2, 1, 0.5, 1
US, home, 4, 1, 0.25, 2
```

`diy` has only 1 impression, so it is left out. `art` in the US has rank 3, so it is left out too.

## Constraints

The source states no size limits. These are ours.

- Either table can be empty.
- `pin_id` is unique in `pin_info`, and `event_id` is unique in `events`.
- `event_ts` is text in the form `YYYY-MM-DD HH:MM:SS`, in UTC.
- No column is `NULL`.

## Variants

The source lists none. These are ours.

1. **Older database:** `top_categories_basic_sql(conn, today)` returns the same rows as `top_categories` with its default numbers. The query may use only joins, `WHERE`, `GROUP BY`, `HAVING`, `DISTINCT`, `ORDER BY`, plain aggregates, `CASE`, subqueries and `WITH`.
2. **Count people, not events:** `top_categories_by_users(conn, today)` returns `(country_code, category, viewers, clickers, engagement_rate, rank)`. `viewers` is the number of different users with an impression of the pair in the 30 days. `clickers` is the number of those users who also have a click on the pair in the 30 days. The rate is `clickers / viewers`. A pair needs at least 2 viewers. Ranks, the cut at 2 and the sorting stay the same.
3. **Missing categories:** `unmapped_events(conn, today)` returns `(country_code, impressions, clicks)` for the events of the last 30 days whose Pin has no row in `pin_info`. It lists only countries that have such events, sorted by `country_code`.

## Follow-ups

The source lists none. These are ours.

1. Which ranking function do you choose, and what changes with the other two?
2. Why can you not filter on the rank in the same `WHERE` clause that reads the events?
3. A category with 2 impressions and 1 click beats one with 10,000 impressions and 4,900 clicks. What do you do?
4. The `events` table has billions of rows. How do you make the query fast enough for a daily dashboard?
5. The business reports by the local date of each country. What changes?
6. A category shows an engagement rate above 1. How can that happen, and what do you do?

## Assumptions

1. **Ranking:** Ranks have no gaps, so rates 0.5, 0.5, 0.25 get ranks 1, 1, 2. The source says to keep ties. One of its topic tags points to ranks without gaps, but its text does not rule on gaps.
2. **Tie:** Two rates tie when the fractions are equal, such as 1/2 and 2/4. The rate is not rounded, either before ranking or in the output.
3. **Window:** An event counts when its date is from `today - 29 days` to `today`, both included. Events dated after `today` do not count.
4. **Time zone:** Dates are UTC dates. The caller passes `today`, so the result does not depend on the clock.
5. **Pins without a category:** Their events are left out of the main result.
6. **Threshold:** The minimum applies to impressions inside the window, and it applies before ranking. A dropped pair takes no rank.
7. **Clicks:** A click counts by its own timestamp and country, even without a matching impression. A rate can therefore exceed 1.
8. **Duplicates:** Every row of `events` counts as one event. Repeated impressions by one user all count.
9. **Text:** Country codes and categories are compared and sorted byte by byte, which is the SQLite default. `Food` and `food` are different categories.
10. **Bad arguments:** `today` must be a real date written as `YYYY-MM-DD` with ASCII digits. `days`, `min_impressions` and `max_rank` must be integers of at least 1, and a Boolean is rejected. A window that leaves the years 1 to 9999 is rejected, counting the day after `today`. All of these raise `ValueError`.
