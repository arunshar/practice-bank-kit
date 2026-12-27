# h042: Page dwell time from event logs in SQL, solution

**Clarifying questions:**

1. Does `session_id` alone define a session, or can the same id appear for two users?
2. Can two events of one session have the same time? If so, which column breaks the tie?
3. Should the last event be left out, or shown with a null?
4. What type is `event_time`, and is it in UTC?
5. Should I cut off very long gaps, for example when a visitor leaves the tab open?
6. Which SQL engine do we use? The function for a time difference depends on it.

**Brute force:** For each event, scan the whole table for later events of the same session and take the earliest one. With $n$ rows, this costs $O(n^2)$ time. The random tests use this method as the reference answer.

**Optimal approach:** Use `LEAD(event_time)`, partitioned by `session_id` and ordered by `event_time`. The candidate in the report also named `lead()` with a date difference.

The key insight is that a dwell time needs only one value from one other row, and that row is the direct neighbor in sorted order. After one sort, every event can read its neighbor, so no join is needed.

```sql
WITH ordered_events AS (
    SELECT session_id, user_id, page_id, event_time,
           LEAD(event_time) OVER (
               PARTITION BY session_id
               ORDER BY event_time
           ) AS next_event_time
    FROM page_events
)
SELECT session_id, user_id, page_id, event_time,
       CAST(strftime('%s', next_event_time) AS INTEGER)
     - CAST(strftime('%s', event_time) AS INTEGER) AS dwell_seconds
FROM ordered_events
WHERE next_event_time IS NOT NULL
ORDER BY session_id, event_time;
```

`WHERE` runs before window functions in the logical order of a query. The null test therefore has to sit outside the step that computes `next_event_time`. That is the reason for the common table expression.

Here is session s1 of example 1:

| page_id | event_time | next_event_time | dwell_seconds |
|---|---|---|---|
| home | 10:00:00 | 10:00:30 | 30 |
| search | 10:00:30 | 10:02:00 | 90 |
| listing | 10:02:00 | null | row removed |

**Other engines:** The tests run the SQLite text above. I did not run the two forms below.

- **PostgreSQL:** Use a `timestamptz` column and `EXTRACT(EPOCH FROM (next_event_time - event_time))`. The result keeps fractions of a second, so add `FLOOR(...)::bigint` when you want whole seconds. Text sorts by the collation of the database, so add `COLLATE "C"` to match SQLite's order.
- **MySQL:** Use `TIMESTAMPDIFF(SECOND, event_time, next_event_time)`. The earlier time comes first. Window functions need version 8.0 or later.

**Why it is optimal:** Every row must be read, because any one event can change a dwell time. That gives $\Omega(n)$. The output is also sorted. Take $n$ different times in one session. The output lists all of them except the largest in ascending order, so the query sorts them. A method that only compares times therefore needs $\Omega(n \log n)$ comparisons in the worst case. The window sort reaches this bound.

**Complexity:** The time is $O(n \log n)$ for the sort, plus one pass. The working space is $O(n)$ in the worst case, and a database can move it to disk. An index on `(session_id, event_time)` already holds the rows in the needed order. In SQLite, `EXPLAIN QUERY PLAN` showed that the window step reads this index, but the final `ORDER BY` still used a temporary sort.

**Variants:**

1. **Keep the last event:** Remove the `IS NOT NULL` filter. The difference with a null is null, so no `CASE` is needed. A null is better than 0 here, because 0 would pull averages down.
2. **Old engine:** SQL-92 has neither window functions nor `WITH`. A correlated subquery takes `MIN(event_time)` over the later events of the same session. With the index above, each lookup costs $O(\log n)$, so the total is $O(n \log n)$. Without an index, it can fall back to $O(n^2)$. The strict `>` matters, because `>=` would find the event itself.
3. **Idle visitors:** Add `<= :max_gap_seconds` next to the null filter. The next event must be found first, and the filter comes after that. Some teams cut the value down to the limit instead of dropping the row, so ask which one they want.
4. **Summary per page:** Group the filtered rows by `page_id`. Dwell times often have a few very large values, so I would also report the median. PostgreSQL has `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY dwell_seconds)` for that.
5. **Python:** Group the events by session, sort each group by time, and pair each visit with the one after it. This costs $O(n \log n)$ time and $O(n)$ space. The function also rejects bad rows and equal times.

**Follow-ups:**

1. **Equal times:** The order of tied events is then undefined, and two runs can give different pages a dwell time of 0. I add a second sort key that reflects the true order, such as an event sequence number from the client: `ORDER BY event_time, event_id`. If the rows are true copies from a logging retry, I remove the copies first. The subquery of variant 2 skips tied events, so it needs a change as well.
2. **Filter for one page and day:** The filter goes in the outer query. If it goes inside the common table expression, the other pages disappear before `LEAD` runs, and the next event becomes the next `listing` visit. A day filter has the same problem at midnight. To save reading, the inner query can read 1 September plus a margin after it, and the outer query then keeps only 1 September. The margin must be at least the longest allowed gap.
3. **Billions of rows:** I partition the table by date and cluster it by `session_id`. The daily job reads one day plus the margin, and it overwrites one output partition, so a rerun is safe. The engine must bring each session to one machine. One huge session, often a bot, can overload that machine, so I filter bots and watch the largest session size. Events that arrive late need a rerun of the affected days.
4. **No session id:** I use `LAG(event_time)` per user to find the gap before each event. An event starts a new session when there is no earlier event or the gap is longer than a limit, for example 30 minutes. A running `SUM` of these start flags per user gives a session number. The pair of user id and session number is the session key, and the dwell query then runs on top. The 30 minutes are a product choice, so I would ask.
5. **Trust in the number:** It measures the time between two logged events. A visitor may have left the desk or switched tabs, so it can be too high. The last page of every session is missing, and this matters for pages where people often finish, such as a booking confirmation. A session with one page gives no data at all. A page-hidden event or a regular heartbeat from the client would measure attention better.
6. **Checks:** The number of output rows must equal the number of events minus the number of sessions. The dwell times of one session must add up to its last time minus its first time. No value may be negative or null. I would also check for equal times inside a session and for sessions with more than one user.

**Pitfalls:**

- A filter on page or date inside the window step changes which event is next.
- A partition by `user_id` joins two sessions of the same person, for example two open tabs.
- `LEAD` in the `WHERE` clause of the same `SELECT` is an error.
- Subtracting two SQLite time texts does not give seconds, because SQLite turns each text into a number by its leading digits. `2026-09-01` becomes 2026, so a gap inside one year gives 0.
- In PostgreSQL, `EXTRACT(SECOND FROM ...)` returns only the seconds part. A gap of 90 seconds would give 30. Use `EPOCH`.
- Local times can be off by an hour at a clock change. Store UTC.
- The outer `ORDER BY` is needed. The order inside `OVER` does not promise the order of the result.

**How to say it in the interview:**

1. "One row is one visit, and its dwell time is the gap to the next event in the same session. I want to confirm that times are unique per session and that the last event is dropped."
2. "A self join would work, but it can compare every pair of events in a session. I only need the direct neighbor, so I will use `LEAD`."
3. "I partition by session, order by time, and compute the next time in a common table expression. Then I filter the nulls and take the difference outside."
4. "Let me trace one session: 10:00:00, 10:00:30 and 10:02:00 give 30 and 90 seconds, and the last visit disappears."
5. "The cost is one sort, and an index or clustering on session and time helps. As a check, output rows equal events minus sessions."
6. "In production, I would ask about idle tabs and repeated events, and I would keep page filters outside the window step."
