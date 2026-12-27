# Solution m010: Data engineer round: one scenario through modeling, SQL and Python

The scenario, schema, query and Python task are constructed. The sample answers for sections 1 and 2 are ours as well.

**Clarifying questions:**

- **Goal:** Does "helps creators" mean total income, the number of creators who earn, or creators who keep streaming?
- **Money:** Is a refund charged to the day of the tip or to the day of the refund? Do we report gross, net, or both?
- **Time:** Which time zone defines a day? How fresh must the report be?
- **Volume:** How many tips arrive per day, and how large are the peaks during popular streams?
- **Sources:** Do tips come from the payment system, from app logs, or from both? Which one wins when they disagree?
- **Identity:** How are test accounts marked, and what does a missing mark mean?
- **Stakeholders:** Who reads this? Likely readers are leadership, creator support, finance, and safety.
- **Harm:** What counts as too much spending, and what will the safety team do with an alert?

**Section 1 sample answer:**

- **Success:** Use net tip income per active creator, the share of active creators with at least one tip, and 28-day creator retention.
- **Harm:** Use the share of viewers over a spending limit in 24 hours, the refund rate, the chargeback rate, and the share of income from the top 1% of viewers.
- **Technical terms:** "Tips per day" becomes the sum of settled tip amounts by creator and UTC day, minus all refunds of those tips.
- **Trade-off:** Gross income can rise because a few viewers overspend. Report income and concentration together, so that nobody reads one without the other.

**Section 2 sample answer:**

| Table | Grain | Primary key | Partition |
|---|---|---|---|
| `fact_tip` | one row per tip | `tip_id` | day of `sent_at` |
| `fact_refund` | one row per refund part | `refund_id` | day of `refunded_at` |
| `dim_creator` | one row per creator | `creator_id` | none |
| `dim_viewer` | one row per viewer | `viewer_id` | none |
| `dim_stream` | one row per stream | `stream_id` | start day |
| `dim_date` | one row per day | `date_day` | none |
| `agg_creator_day` | one row per creator and day | `(date_day, creator_id)` | `date_day` |

Refunds get their own table because one tip can have many refund parts, and each part has its own time. In PostgreSQL, a primary key on a partitioned table must include the partition column. The physical key of `fact_tip` would then be `(tip_id, sent_at)`, and the load job must check that `tip_id` alone is unique. A foreign key on `tip_id` alone is then not possible either, so the load job must also check that each refund has a tip.

**Brute force:** For each of the $D$ days and $C$ creators, scan all $T$ tips and all $R$ refunds, and repeat this for each of the seven days in the window. That costs about $O(D C (T + R))$ for the small test data. For the alerts, take each tip of a viewer and add up all of that viewer's tips in its window. That costs $O(n^2)$ for $n$ tips. The test file uses both methods as its reference.

**Optimal approach:** Read the query from the inside out, and check the grain after every join. The key insight is that a query stays correct when each step has a known grain. Here `refund_by_tip` has one row per tip, `daily` has one row per creator and day, and the window step keeps that grain.

The broken query has eight faults.

| # | Fault | Symptom | Fix |
|---|---|---|---|
| 1 | `t.status = 'settled'` is in `WHERE` | Creators without tips disappear, because NULL fails the test and the left join acts like an inner join | Move the test into `ON` |
| 2 | `c.is_test = 0` | Creators with a missing flag disappear | Use `COALESCE(c.is_test, 0) = 0` |
| 3 | Raw refund rows are joined to tips | A tip with two refunds is counted twice (2400, not 1400) | Sum refunds per tip before the join |
| 4 | `SUM(r.amount_cents)` has no default | Refund and net are NULL on days without refunds | Wrap the sum in `COALESCE(..., 0)` |
| 5 | `COUNT(t.sender_id)` | Repeat tips count as new viewers | Use `COUNT(DISTINCT t.sender_id)` |
| 6 | `7 PRECEDING` | The window has eight rows | Use `6 PRECEDING` |
| 7 | The window has no `PARTITION BY` | Creators share one running total | Add `PARTITION BY creator_id` |
| 8 | The start date is filtered before the window runs | The first six days miss earlier income | Filter on `:start_day` in the outer query |

The repaired query is below.

```sql
WITH refund_by_tip AS (
    -- One row per tip, so the join below cannot repeat a tip.
    SELECT tip_id, SUM(amount_cents) AS refund_cents
    FROM fact_refund
    GROUP BY tip_id
),
daily AS (
    SELECT
        d.date_day,
        c.creator_id,
        COALESCE(c.country, 'unknown')      AS country,
        COALESCE(SUM(t.amount_cents), 0)    AS gross_cents,
        COALESCE(SUM(r.refund_cents), 0)    AS refund_cents,
        COUNT(DISTINCT t.sender_id)         AS tippers
    FROM dim_date d
    CROSS JOIN dim_creator c
    LEFT JOIN fact_tip t
        ON  t.creator_id = c.creator_id
        AND DATE(t.sent_at) = d.date_day
        AND t.status = 'settled'            -- in ON, so empty days survive
    LEFT JOIN refund_by_tip r
        ON  r.tip_id = t.tip_id
    WHERE d.date_day <= :end_day            -- keep the days before the start
      AND COALESCE(c.is_test, 0) = 0        -- a missing flag means a real creator
    GROUP BY d.date_day, c.creator_id, c.country
),
rolling AS (
    SELECT
        date_day,
        creator_id,
        country,
        gross_cents,
        refund_cents,
        gross_cents - refund_cents          AS net_cents,
        tippers,
        SUM(gross_cents - refund_cents) OVER (
            PARTITION BY creator_id
            ORDER BY date_day
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        )                                   AS net_7d_cents
    FROM daily
)
SELECT date_day, creator_id, country, gross_cents, refund_cents,
       net_cents, tippers, net_7d_cents
FROM rolling
WHERE date_day >= :start_day                -- filter after the window has run
ORDER BY date_day, creator_id
```

A `ROWS` frame counts rows, and it matches calendar days here only because the join with `dim_date` creates a row for every day.

For the Python section, group settled tips by viewer and sort each group by time. Keep a running total and a left pointer. Add each new tip, then move the pointer past tips that are one window old or older. After the last tip of each second, compare the total with the limit. The pointer only moves forward, because the start of the window never moves back.

**Why it is optimal:** The report itself has one row per real creator and day, so writing it takes at least that many steps. Every tip and refund can also change a cell, so each one must be read. For the alerts, each settled tip can change the answer, so $\Omega(n)$ reads are needed. The method adds only the sorting cost to that. We do not claim that the log factor is needed in general. When tips already arrive in time order, a queue per viewer removes the sort by time.

**Complexity:**

- **SQL:** Let $D$ be the calendar days up to `:end_day`. With hash joins, the work is about $O(T + R + DC)$ plus the sorts for grouping, distinct counts and the window. The database planner decides the real plan.
- **Alerts:** The time is $O(n \log n)$ and the space is $O(n)$.
- **Values of one user:** For $M$ input values and $K$ results, the time is $O(M + K \log K)$ on average and the space is $O(m)$, where $m$ is the current user's value count.

**What differs in PostgreSQL:** The tests run in SQLite, and the query was not run on PostgreSQL 12.4.

- Named parameters such as `:start_day` are SQLite style. In `psql` write `:'start_day'`, and in psycopg write `%(start_day)s`.
- SQLite stores these dates as text. PostgreSQL returns real `date` values.
- `DATE(t.sent_at)` works on a PostgreSQL `timestamp`. For `timestamptz` the result depends on the session time zone, so write `(t.sent_at AT TIME ZONE 'UTC')::date`.
- PostgreSQL rejects a selected column that is neither grouped nor aggregated, unless the grouped columns include the primary key of its table. SQLite accepts any such column and picks a value, so this kind of bug can hide in SQLite.
- PostgreSQL 12 can inline a common table expression that is used once. Earlier versions always computed it separately.

**Variants:**

- **Python, values of one user:** Start from the current user's set and remove the values of every other user. This never builds one large set for all users. Ask whether values can repeat, whether the output needs an order, and what to do for an unknown user.
- **Short SQL task:** The reports give no query. Drill joins, grouping, NULL handling and window functions.
- **Game metrics:** Use net revenue as the main outcome. Break it into active players, the share who pay, and revenue per paying player. Add retention after a purchase, refund rate and concentration of spending as guardrails. Propose a daily health report, a cohort report on lifetime value, and a purchase funnel by platform and app version.
- **Is it really broken:** First check the data. Look at row counts, freshness and recent changes to logging or definitions. Compare with an independent source, such as the payment provider. Then split by platform, version and country, and try to reproduce the failure by hand.
- **Is it really fixed:** Write down the expected recovery before the release. Reproduce the fault in a test, release to a small group, and compare it with a holdout. Watch the metric for a full weekly cycle, and backfill the damaged days.
- **Architecture:** Collect events with a unique id and an event time. Land them unchanged in a raw layer, then validate and remove duplicates in a clean layer. Build facts and dimensions, then daily summary tables, then dashboards. To optimize, partition by day, read only needed columns, summarize early, load only changed days, and handle very large creators apart from the rest.

**Follow-ups:**

1. **Late refunds:** The refund belongs to the tip's day, so an old day changes. Each run finds the tip days touched by new refunds and rebuilds those partitions of `agg_creator_day`. The rolling total also changes for the six days after each touched day. Overwrite whole partitions, so that a retry gives the same result. Finance may also need a frozen copy of each month.
2. **A billion rows a day:** Partition `fact_tip` by day and build the daily summary once. The report then reads the small summary table. Replace `DATE(t.sent_at) = d.date_day` with a range such as `t.sent_at >= d.date_day AND t.sent_at < d.date_day + 1`. An index on `(creator_id, sent_at)` can then help, and a constant range on `sent_at` lets the planner skip partitions. Limit the calendar to six days before the start, because the practice query reads all earlier days.
3. **Alerts within seconds:** Keep a queue of recent tips and a running total for each viewer, keyed by `sender_id`. Each event adds one tip and drops the expired ones. Remove duplicates by `tip_id`, because a retry would double the amount. Wait a short time for late events, and run the batch job each day to correct the rest.
4. **Proof of the repair:** Check that `(date_day, creator_id)` is unique and that the row count equals days times real creators. Check that the gross total equals a direct sum over settled tips of real creators, without any refund join. Check that no measure is NULL. Then add a small fixture for each fault and compare random data with a slow reference, as the tests here do.
5. **Creator moves country:** Decide with the readers. To show the country at the time of the tip, keep a history table with `valid_from` and `valid_to`. Join on `sent_at >= valid_from AND sent_at < valid_to`, so that each tip matches one row. For days without tips, use the country valid at the start of the day. To show today's country, keep the current table and accept that history changes.

**Pitfalls:**

- Do not use AI in the SQL section. The reports say that candidates often miss this rule.
- Do not stop at four bugs. Check every output column against its definition.
- `COUNT(DISTINCT ...)` hides a repeated join for viewers, but `SUM(DISTINCT ...)` is not a fix for money. Two real tips can have the same amount.
- A filter on the right table of a left join belongs in `ON`. A filter on the left table belongs in `WHERE`.
- An alert decided in the middle of one second depends on the input order. Add all tips of that second first.
- Weak questions in section 1 cause schema mistakes in section 2. Refund timing and the meaning of a missing flag are the two examples here.

**How to say it in the interview:**

1. "Before I design anything, I want to settle what a day is, how refunds are dated, and who reads this report."
2. "My success metric is net income per active creator, and my harm metric is the share of viewers who go over a spending limit."
3. "I will state the grain of each table first. A tip is one row, and a refund part is one row in its own table."
4. "For the broken query, I check the grain after each join, then the filters, then NULLs, then the window. I run it after every fix."
5. "The gross is 2400 and I expect 1400. The extra 1000 is the tip with two refunds, so the join repeats it."
6. "For the alerts, I sort each viewer's tips and slide a 24-hour window. A total equal to the limit does not alert, and I will test that edge."

**Practice plan:** The source suggests three drills. Repair a broken query of about 30 lines in 15 minutes without AI, and look at joins, grouping, NULLs and window frames. Rehearse clarifying questions about volume, latency, data sources and stakeholders. Model three to five product scenarios as star or snowflake schemas.
