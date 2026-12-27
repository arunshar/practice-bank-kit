# x020: Solution

**Clarifying questions:**

- Who creates `event_id`, and does a retry reuse it? Deduplication by id works only when it does.
- Does "new subscriber" include people who come back? I count every start and offer the first-time version.
- Does "last 7 days" mean 168 hours or 7 full calendar days, and in which time zone?
- Is the watch time in an event a difference or a running total? A running total needs the maximum per session, and a sum would be wrong.
- How late can a repeat arrive? The answer sets the window N in Part C.

## Part A: the model

**Grain first:** I say what one row means before I name columns. One fact row is one real playback event.

| Table | One row is | Primary key | Main columns |
|---|---|---|---|
| `app_user` (dimension) | one user | `user_id` | `country`, and signup time or birth year band when needed |
| `title` (dimension) | one title | `title_id` | `title_name`, and type, genre, runtime and release date |
| `subscription` | one subscription from start to cancellation | `subscription_id` | `user_id` (FK), `started_at`, `ended_at` |
| `subscription_plan` (SCD Type 2) | one period on one plan | `subscription_id`, `valid_from` | `plan_name`, `valid_to` |
| `raw_playback_event` | one arrival, with repeats | none | the event as it came |
| `playback_event` (fact) | one real event | `event_id` | `user_id` (FK), `title_id` (FK), `session_id`, `event_type`, `event_ts`, `ingested_ts`, measure `watched_seconds` |

The playback part is a star, because the fact joins straight to the user and the title. The subscription side adds one more level, so the whole model leans toward a snowflake.

- **Plan history:** A plan change closes the open row by setting `valid_to`, and it inserts a new row in the same transaction. The period includes `valid_from` and excludes `valid_to`, so exactly one row matches at the moment of a change. Keeping the start date in its own `subscription` table prevents a common error. In a single history table, every plan change looks like a new subscription.
- **Idempotent load:** The raw table keeps every arrival. The load ranks the copies of each id, keeps the first one, and skips ids that the fact table already has. A second run adds nothing.
- **Two times:** `event_ts` drives the business reports. `ingested_ts` drives incremental loading, delay monitoring and the choice between copies.
- **Partition and clustering keys:** I partition the fact by the date of `event_ts`, because nearly every report filters on time and old partitions are easy to drop. I cluster by `title_id` for the title reports. Partitioning by `user_id` or `title_id` would create far too many partitions, and a popular title would make one partition very large.

## Part B: the queries

**Brute force:** Read all rows into Python and compute each report with loops and dictionaries. For a top 10, a naive version rescans all $R$ events once for each of the $T$ titles, which costs $O(R \cdot T)$.

**Optimal approach:** Filter on time first, so that the database can skip old partitions. Aggregate once with `GROUP BY`, and only then rank the small result.

New subscribers per day:

```sql
SELECT date(started_at) AS start_day, COUNT(DISTINCT user_id) AS new_subscribers
FROM subscription
GROUP BY date(started_at)
ORDER BY start_day;
```

Top 10 titles over the last 7 days, in the short form that I would write on a whiteboard:

```sql
SELECT t.title_id, t.title_name, SUM(e.watched_seconds) AS total_seconds
FROM playback_event AS e
JOIN title AS t ON t.title_id = e.title_id
WHERE e.event_ts >= datetime(:as_of, '-7 days')
  AND e.event_ts <  :as_of
GROUP BY t.title_id, t.title_name
HAVING SUM(e.watched_seconds) > 0
ORDER BY total_seconds DESC, t.title_id
LIMIT 10;
```

`solution.py` uses `ROW_NUMBER` in place of `LIMIT`, so that one query text also serves the version with ties.

First playback of each user:

```sql
SELECT user_id, MIN(event_ts) AS first_play_ts
FROM playback_event
GROUP BY user_id;
```

A plain `MIN` is enough here. A window function is needed only when another column of the same row is wanted, such as the first title.

**PostgreSQL differences:** The tests run on sqlite3. I did not run the following forms on PostgreSQL.

- Use the type `timestamptz` for the time columns. The day becomes `(started_at AT TIME ZONE 'UTC')::date`.
- The window start becomes `:as_of - INTERVAL '7 days'`. In a session time zone with daylight saving, use `INTERVAL '168 hours'`.
- The calendar in Variant 2 becomes `generate_series(first_day, last_day, INTERVAL '1 day')`.
- PostgreSQL has no `rowid`. Give the raw table an identity column to break ties between copies.
- `INSERT ... ON CONFLICT (event_id) DO NOTHING` also exists there. On a partitioned table, the unique key must contain the partition column, so the key becomes `(event_id, event_date)`. This works because a retry carries the same `event_ts`.
- Foreign keys are always enforced. In sqlite3 they need `PRAGMA foreign_keys = ON`. Many cloud warehouses accept key declarations but do not enforce them, so there the load must do the check.

## Part C: deduplication

**Brute force:** Keep a list of all past ids with their times, and scan it for every event. This costs $O(n)$ per event and $O(n^2)$ in total, and the memory grows forever.

**Optimal approach (window form):** A set answers "have I seen this id?" in $O(1)$ on average. A queue of `(time, id)` pairs handles the removal of old ids. The key insight is that all ids live equally long, so they expire in the order in which they were accepted. The oldest id is at the front of the queue, and no search or heap is needed. Each id enters and leaves the queue once.

**Optimal approach (bounded form):** One ordered dictionary maps each id to its last sighting. A sighting moves the id to the end and restarts its lifetime. The same order then gives both the next id to expire and the least recently seen id. A new id that does not fit pushes out the front one.

**The price of the bound:** An id that leaves too early can come back and pass as new. `early_evictions` makes this risk visible. While it stays at 0, the capacity has not caused a wrong answer.

**Why it is optimal:**

- **Reports:** Without an index or a stored summary, a correct answer depends on every row in the window. A row that the query skips could change the total, so $\Omega(R)$ work is needed, and one aggregation pass matches it apart from sorting the groups.
- **Window dedup, time:** The deduper must look at each event at least once, and it does $O(1)$ average amortized work for each one.
- **Window dedup, memory:** Suppose two different sets of live ids led to the same stored state. Some id is in one set and not in the other. Asking about that id would give the same answer in both cases, and one answer would be wrong. So an exact deterministic deduper needs a different state for each possible set. With $u$ live ids from $M$ possible ids, that is at least $\log_2 \binom{M}{u}$ bits. Only an approximate method can use less.

**Complexity:**

| Operation | Time | Extra space |
|---|---|---|
| `merge_raw_events` with $r$ raw rows, $F$ fact rows, $P$ users and $T$ titles | $O(r \log (r + F + P + T))$ | $O(r)$ |
| `daily_new_subscribers` with $S$ subscriptions | $O(S \log S)$ | $O(S)$ |
| `top_titles` with $R$ events in the window and $T$ titles | $O(R \log R)$ after the index search | $O(R)$ |
| `first_play_times` with $E$ events, reading the index on user and time | $O(E)$ | $O(1)$ beyond the output |
| `WindowDeduper.accept` | $O(1)$ average amortized, $O(u)$ worst single call | $O(u)$ for $u$ ids accepted in the window |
| `BoundedDeduper.accept` | $O(1)$ average amortized | $O(\min(u, \text{capacity}))$ |

The query plan shows that sqlite3 sorts the $R$ rows of the window by title before it groups them. An engine with a hash aggregate needs $O(R + T \log T)$ expected time and $O(T)$ space for the same query.

The merge reads the whole raw table in this small model. A real job would read only the new raw partitions.

**Variants:**

1. **First-time subscribers:** Take `MIN(started_at)` per user first, and count per day after that. Filtering days first would be wrong, because it hides an earlier start.
2. **Days with zero:** A `GROUP BY` cannot return a day that has no rows. Build the list of days and use a `LEFT JOIN`. Count `s.user_id` and not `*`, because `COUNT(*)` gives 1 for an empty day.
3. **Ties at the last place:** Replace `ROW_NUMBER` with `RANK` and drop the tie-break from the window order. `DENSE_RANK` would be wrong, because it can return far more than 10 titles above the cut.
4. **First title:** Use `ROW_NUMBER` per user, ordered by time and then `event_id`, and keep number 1. `SELECT user_id, title_id, MIN(event_ts) ... GROUP BY user_id` is an error in PostgreSQL.
5. **Limited memory:** This is the bounded form above.

**Follow-ups:**

1. **Larger volume:** I partition the stream by a hash of `event_id`, so all copies of an event reach the same worker and each worker dedupes alone. At an assumed 1 million events per second and a 24-hour window, there are $8.64 \times 10^{10}$ ids. At 16 bytes each, the ids alone need about 1.4 TB, so the state must be split and kept on local disk. For the reports, I keep a daily table of seconds per title. The 7-day report then adds 7 small partitions, which fits a window that ends at midnight.
2. **Late events:** The fact table accepts the event, because the load checks the id against the table and has no time limit. The report for that past day is then stale. I recompute the days whose events arrived since the last run, which I find through `ingested_ts`. A streaming deduper with a 24-hour window has already forgotten the id. A repeat that arrives after three days therefore passes it, and the unique key in the fact table stops it. This is why I use both layers.
3. **Restart:** Memory alone is not enough. I save the set of ids together with the input position in one checkpoint. After a crash, the worker returns to both and reads the events again. Output that was written after the checkpoint appears twice, so the sink must also be idempotent through its unique key.
4. **Bloom filter:** It never misses an id that was added, but it sometimes reports a new id as seen. Used alone, it would drop real events without a trace. With 10 bits per id and 7 hash functions, the false positive rate is about 0.8%. I use it as a first check: "not seen" is certain and skips the lookup, and "maybe seen" goes to the exact store. A window needs one filter per hour, because a plain Bloom filter cannot delete.
5. **Watch time per plan:** Join each event to the plan period that contains its `event_ts`, so the rule is `valid_from <= event_ts` and (`valid_to` is null or `event_ts < valid_to`). The join goes from the event through the user's subscription. If a user could have two active subscriptions, each event would match twice, so I check that periods do not overlap. For heavy use, I would store the plan on the event row during the load.
6. **Data quality checks:** I test that `event_id` is unique in the fact, that each subscription has at most one open plan, and that plan periods do not overlap. I also watch the share of repeats, the delay between the two times, the number of raw rows with an unknown title, and events with a time in the future.

**Pitfalls:**

- Summing the raw table counts repeats. In Example 2, title 2 would show 1800 seconds and wrongly take first place.
- `BETWEEN` includes both ends, so an event exactly at `as_of` would enter two reports.
- Wrapping the column, as in `date(event_ts) >= ...`, can stop the database from using the index or skipping partitions.
- An `ORDER BY` without a tie-break makes the tenth row change from run to run.
- Using `ingested_ts` for the reports moves late events to the wrong day.
- `SELECT DISTINCT *` does not remove repeats here, because the copies have different `ingested_ts` values.
- A set without expiry works in a short demo and runs out of memory in production.
- The ranking filter in the merge is still needed next to `ON CONFLICT`. Without it, the database could pick any copy. My tests cannot tell the two apart on sqlite3, which happens to insert the first copy first.

**How to say it in the interview:**

1. "One fact row is one playback event. Users and titles are dimensions, and plan history gets its own table with start and end times."
2. "I keep event time and ingestion time apart. Reports use event time, and loading uses ingestion time."
3. "The raw table may hold repeats. The load is safe to run again, because `event_id` is unique in the fact table."
4. "For each query I state the grain, the window ends and the tie rule, and then I write it. I test it by hand on two or three rows."
5. "For the stream, I use a set for the lookup and a queue for expiry. That is constant time per event, and the memory follows the number of ids in the window."
6. "If memory must have a fixed limit, I use a cache and accept some missed repeats. I count the early evictions, and the unique key downstream catches what slips through."
