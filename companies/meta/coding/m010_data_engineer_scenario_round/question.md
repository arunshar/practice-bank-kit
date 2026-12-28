# m010: Data engineer round: one scenario through modeling, SQL and Python

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** Data Engineer
- **Level:** IC5 and IC6
- **Round:** technical phone screen, one 60-minute session in CoderPad
- **Difficulty:** hard
- **Reported month:** Sep 2026
- **Mentions:** 4
- **Source:** a reported Meta interview (Sep 2026)

**What was reported and what is constructed:** The reports describe the format of the round, its rules and its timing. They do not give the product scenario, the schema, the broken query or the Python task. The scenario, tables, query, data and Python task below were written for this bank, so do not expect to see them in the real round.

## Problem

One business scenario runs through four sections with no breaks. Each section takes about 15 minutes and builds on the one before it.

| Section | Reported format | AI |
|---|---|---|
| 1. Business case | written answer in plain text | allowed |
| 2. Data model | written answer in plain text, with no SQL yet | allowed |
| 3. SQL debugging | runnable PostgreSQL 12.4 | not allowed |
| 4. Python | runnable Python project | allowed |

**Constructed scenario:** A live video product lets viewers send paid tips to creators during a stream. A viewer can ask for a refund, and one tip can be refunded in several parts. Leadership wants to know whether tipping helps creators. The safety team worries that some viewers spend too much in a short time. You own the data behind both questions.

### Section 1: business case

1. Write the clarifying questions that you would ask before you build anything.
2. Turn the business goals into technical terms: metric definitions, stakeholders, success measures and possible harms.

The reported grading looks at how well you spot ambiguity, whether you consider several stakeholders, and whether you name harms as well as success metrics.

### Section 2: data model

Sketch the fact and dimension tables in plain text. State the grain, the primary key and the partitioning of each table.

### Section 3: repair a broken query without AI

Use this practice schema (`SCHEMA_SQL` in the code). It is a reduced model that leaves out streams.

```sql
CREATE TABLE dim_date (
    date_day DATE PRIMARY KEY
);
CREATE TABLE dim_creator (
    creator_id INTEGER PRIMARY KEY,
    country    TEXT,
    is_test    INTEGER
);
CREATE TABLE fact_tip (
    tip_id       INTEGER PRIMARY KEY,
    sender_id    INTEGER NOT NULL,
    creator_id   INTEGER NOT NULL REFERENCES dim_creator (creator_id),
    sent_at      TIMESTAMP NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    status       TEXT NOT NULL CHECK (status IN ('settled', 'pending', 'failed'))
);
CREATE TABLE fact_refund (
    refund_id    INTEGER PRIMARY KEY,
    tip_id       INTEGER NOT NULL REFERENCES fact_tip (tip_id),
    refunded_at  TIMESTAMP NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0)
);
```

The daily report must follow these rules.

- It has one row for every real creator and every calendar day from `:start_day` to `:end_day`, both included. Days without tips appear with zeros.
- The `is_test` column holds only 1, 0 or NULL. A creator is a test account only when `is_test` is 1. A missing flag means a real creator. A missing country is shown as `unknown`.
- `gross_cents` adds the settled tips sent on that day. `refund_cents` adds every refund of those tips, whenever the refund happened. `net_cents` is gross minus refunds.
- `tippers` is the number of different viewers with a settled tip to that creator on that day.
- `net_7d_cents` adds `net_cents` for the same creator over that day and the six calendar days before it, including days before `:start_day`.
- Rows are ordered by day and then by creator id.

The query below (`BROKEN_DAILY_TIP_SQL`) runs, but it breaks several of these rules. Find and fix every fault. The reports mention four or more bugs, and this query has more than four.

```sql
WITH daily AS (
    SELECT
        d.date_day,
        c.creator_id,
        COALESCE(c.country, 'unknown')      AS country,
        COALESCE(SUM(t.amount_cents), 0)    AS gross_cents,
        SUM(r.amount_cents)                 AS refund_cents,
        COUNT(t.sender_id)                  AS tippers
    FROM dim_date d
    CROSS JOIN dim_creator c
    LEFT JOIN fact_tip t
        ON  t.creator_id = c.creator_id
        AND DATE(t.sent_at) = d.date_day
    LEFT JOIN fact_refund r
        ON  r.tip_id = t.tip_id
    WHERE d.date_day BETWEEN :start_day AND :end_day
      AND t.status = 'settled'
      AND c.is_test = 0
    GROUP BY d.date_day, c.creator_id, c.country
)
SELECT
    date_day,
    creator_id,
    country,
    gross_cents,
    refund_cents,
    gross_cents - refund_cents              AS net_cents,
    tippers,
    SUM(gross_cents - refund_cents) OVER (
        ORDER BY date_day, creator_id
        ROWS BETWEEN 7 PRECEDING AND CURRENT ROW
    )                                       AS net_7d_cents
FROM daily
ORDER BY date_day, creator_id
```

In the code, `fixed_daily_tip_sql()` returns the text of your repaired query. It must keep the eight output columns and the two named parameters.

### Section 4: Python on the same data

The safety team wants a list of viewers who spend too much too fast. Write `first_overspend_alerts(tips, limit_cents, window_hours=24)`.

- `tips` holds `Tip` rows with the same columns as `fact_tip`, in any order. Only settled tips count, and tips to all creators count.
- At time $t$, a viewer's running total adds the tips with a time in $(t - W, t]$, where $W$ is the window length.
- A viewer is flagged at the first tip time whose running total is strictly greater than `limit_cents`.
- Return one `Alert(sender_id, alert_at, total_cents)` for each flagged viewer, ordered by `alert_at` and then by `sender_id`.

## Examples

No source shows any example. All examples here are constructed.

**Shared data:** `dim_date` holds every day from 2026-08-20 to 2026-09-10.

| creator_id | country | is_test |
|---|---|---|
| 1 | US | 0 |
| 2 | NULL | NULL |
| 3 | BR | 1 |

| tip_id | sender_id | creator_id | sent_at | amount_cents | status |
|---|---|---|---|---|---|
| 101 | 11 | 1 | 2026-08-26 10:00:00 | 500 | settled |
| 102 | 11 | 1 | 2026-09-01 09:00:00 | 1000 | settled |
| 103 | 11 | 1 | 2026-09-01 23:59:59 | 400 | settled |
| 104 | 12 | 1 | 2026-09-01 12:00:00 | 700 | failed |
| 105 | 12 | 3 | 2026-09-02 08:00:00 | 900 | settled |
| 106 | 12 | 1 | 2026-09-02 00:00:00 | 250 | settled |

| refund_id | tip_id | refunded_at | amount_cents |
|---|---|---|---|
| 1 | 102 | 2026-09-01 10:00:00 | 200 |
| 2 | 102 | 2026-09-05 10:00:00 | 300 |

**Example 1 (SQL):** The range is 2026-09-01 to 2026-09-02. The correct report is this table.

| date_day | creator_id | country | gross | refund | net | tippers | net_7d |
|---|---|---|---|---|---|---|---|
| 2026-09-01 | 1 | US | 1400 | 500 | 900 | 1 | 1400 |
| 2026-09-01 | 2 | unknown | 0 | 0 | 0 | 0 | 0 |
| 2026-09-02 | 1 | US | 250 | 0 | 250 | 1 | 1150 |
| 2026-09-02 | 2 | unknown | 0 | 0 | 0 | 0 | 0 |

The broken query returns this table on the same data.

| date_day | creator_id | country | gross | refund | net | tippers | net_7d |
|---|---|---|---|---|---|---|---|
| 2026-09-01 | 1 | US | 2400 | 500 | 1900 | 3 | 1900 |
| 2026-09-02 | 1 | US | 250 | NULL | NULL | 1 | 1900 |

**Example 2 (Python):** With `limit_cents=1200` and a 24-hour window, the result is `[Alert(11, "2026-09-01 23:59:59", 1400)]`.

**Example 3 (Python):** With `limit_cents=1100`, the result also holds `Alert(12, "2026-09-02 08:00:00", 1150)`, after the alert for viewer 11.

## Constraints

- The reports give no data sizes. For practice, assume up to $10^5$ tips in the Python section.
- Amounts are positive integers in cents. A `status` is `settled`, `pending` or `failed`.
- `tip_id` is unique. Times are UTC text in the form `YYYY-MM-DD HH:MM:SS`.
- `limit_cents` is an integer of at least 0, and `window_hours` is an integer of at least 1.
- Bad input raises `ValueError`.
- Sections 1 and 2 are written answers, so no test covers them.

## Variants

**Variant 1 (reported, IC6 Fullstack format):** This is a separate 60-minute session from Sep 2026. It comes with a separate 30-minute leadership interview. The section order and the AI rules are not confirmed, so ask the recruiter. The ban on AI in SQL was reported for the scenario format above. The session has four parts.

1. **Python:** Given a dictionary from users to their values, find the values that the current user has and no other user has. Ask about the container shape and the return format first. Here, `values_only_current_user_has(current_user, values_by_user)` returns an ascending list without repeats. A constructed example is `{"ana": [4, -1, 9, 4], "ben": [9, 2], "cy": []}` with current user `ana`, which gives `[-1, 4]`. Entry m062 covers this question in full.
2. **SQL:** Complete a short task. A candidate called it simple, and no report gives the query or the schema, so this entry has no code for it.
3. **Product metrics:** Choose measures for the paid features of a game company and propose reports. Also explain how you would test a component that seems broken. The two sources differ here. One asks how to confirm that a repair worked, and the other asks how to confirm that the breakage is real. Entry m100 goes deeper.
4. **Architecture:** Trace the data from collection to its final use, then explain how you would optimize queries and tables. Entry m099 goes deeper.

## Follow-ups

No source shows any follow-up. These are constructed.

1. A refund arrives five days after the tip. How do you keep the daily report correct?
2. The tip table grows to a billion rows a day. What changes in the tables and in the query?
3. The safety team wants the alert within seconds. How does the Python logic change?
4. How do you prove that the repaired query is right before you ship it?
5. A creator moves to another country. Which country should last month's rows show?

## Assumptions

- A day is a UTC calendar day. The real round should settle the time zone in section 1.
- `dim_date` has no gaps. It starts at least six days before `:start_day`, and it covers the whole requested range.
- A refund belongs to the day of its tip. The other choice is the day of the refund, and it gives a different report.
- Refunds of tips that are not settled are ignored, because those tips are not in the report.
- A tip at 00:00:00 belongs to the day that starts then. A tip at 23:59:59 belongs to the day that ends then.
- A range with the start after the end gives no rows.
- In Python, a total equal to the limit is not an alert. A tip that is exactly one window old no longer counts.
- Tips by one viewer in the same second count together, so input order cannot change the result.
- Alerts use the gross settled amount and ignore refunds, because the risk is the spending itself.
- A tip to a test creator still counts toward the viewer's total.
- A repeated `tip_id`, an unknown status, an amount that is not a positive integer, or a badly formed time raises `ValueError`, even when the tip is not settled.
- An unknown current user in Variant 1 raises `ValueError`.
