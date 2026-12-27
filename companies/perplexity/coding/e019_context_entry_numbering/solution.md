# e019: Number the events of each context, daily and after a backfill (SQL)

**Clarifying questions:**

- Is `created_at` in one time zone, and is it the time the event happened or the time it arrived?
- Is `entry_uuid` unique, or can the raw table hold duplicate rows?
- Do we store `entry_number` on each row, or may readers compute it at query time?
- Can a daily job run again for a day that it already loaded?
- Does anything downstream use `(context_uuid, entry_number)` as a key?

**Brute force:** rerun the full history query every day and overwrite every number.

```sql
SELECT context_uuid,
       ROW_NUMBER() OVER (PARTITION BY context_uuid
                          ORDER BY created_at, entry_uuid) AS entry_number,
       entry_uuid
FROM entries;
```

It is correct for any late data. It costs $O(n \log n)$ per run for $n$ events in all of history, even when one event is new. This query is also the answer to Part 1.

**Optimal approach:** an event's number is the count of earlier events in its context, plus one. So a new event only needs that count, and the state table stores it.

*Daily load (Part 2).*

1. Take the events of the day window that are not numbered yet.
2. Number them inside each context from 1, and add `max_entry_number` from the state table (0 for a new context).
3. Insert the rows into `numbered_entries`.
4. Set the state of each touched context to the largest number in the batch.

Do steps 3 and 4 in one transaction. Otherwise a crash between them leaves rows without a matching state.

```sql
SELECT e.entry_uuid, e.context_uuid, e.created_at,
       COALESCE(s.max_entry_number, 0)
         + ROW_NUMBER() OVER (PARTITION BY e.context_uuid
                              ORDER BY e.created_at, e.entry_uuid) AS entry_number
FROM entries AS e
LEFT JOIN context_state AS s ON s.context_uuid = e.context_uuid
WHERE e.created_at >= :day_start AND e.created_at < :day_end
  AND NOT EXISTS (SELECT 1 FROM numbered_entries AS n WHERE n.entry_uuid = e.entry_uuid);
```

*Backfill (Part 3).*

1. Number the missing events from the state before the gap. The two-column state table no longer holds that value, because it has moved on. Read it from the last numbered row before `gap_start` in each context, and use 0 if there is none.
2. Count the inserted events per context. Add that count to every processed row at or after `gap_end`.
3. Add the same count to `max_entry_number`. Insert a state row for a context that is new.

All three steps go in one transaction. The job first stores the new rows in a temporary table, so the three steps agree on the same set.

*Interleaved late data (Variant 1).* One count per context is no longer enough, because different rows move by different amounts. For each affected context, find the earliest late event. Keep every number before it. Renumber the rest of that context, old and late rows together, starting after the last kept number. Then set the state to the new maximum.

**Why it is optimal:**

- A daily load must write a number for each of its $b$ new events, so it cannot do less than $\Omega(b)$ work. It reads the batch and one state row per context, and it does one key lookup per event.
- A backfill raises the correct number of every processed row after the gap in an affected context. A design that stores numbers on rows must therefore write each of those rows. The solution writes them and leaves all other processed rows alone.
- If backfills are frequent and the rows after a gap are many, stored numbers are the wrong design. A view that computes the number at read time avoids the rewrite and pays at read time.

**Complexity:** let $n$ be all events, $b$ the daily batch, $g$ the missing events and $a$ the processed rows after the gap in affected contexts. The bounds assume B-tree indexes on `entries(created_at)`, `numbered_entries(entry_uuid)` and `numbered_entries(context_uuid, created_at, entry_uuid)`.

| Job | Time | Extra space |
|---|---|---|
| Full history | $O(n \log n)$ | $O(n)$ |
| Daily load | $O(b \log n)$ | $O(b)$ |
| Backfill | $O((g + a) \log n)$ | $O(g)$ |
| Late repair with $\ell$ late rows and $t$ rows from the cut onward | $O((\ell + t) \log n)$ | $O(\ell + t)$ |

I checked the plans with `EXPLAIN QUERY PLAN` in SQLite, without `ANALYZE` statistics. The late repair needs `CROSS JOIN`, which fixes the loop order. With a plain `JOIN`, SQLite scanned all of `entries` and all of `numbered_entries`. The bounds leave out the sorts, which add a log factor of the batch size. A warehouse without B-trees behaves differently.

**Variants:**

- **Interleaved late data:** `repair_late_events` in `solution.py` handles it, as described above. It also covers the gap case. `backfill_gap` is kept because the problem asks for the count shift, which does not renumber anything inside a window function.

**Follow-ups:**

1. **Late data that interleaves:** renumber each affected context from its earliest late event onward. The work grows with the tail of those contexts and not with all of history. Detect such rows at load time by comparing each new event with the last numbered `(created_at, entry_uuid)` of its context.
2. **A job that runs twice or dies halfway:** the writes are in one transaction, so a dead job leaves nothing behind. A second run skips every `entry_uuid` that is already numbered. A rerun of the backfill therefore inserts 0 rows and shifts nothing. Two copies of a job that run at the same time need a lock.
3. **State as of T-31:** it is the number on the last row before the gap, which `numbered_entries` still holds. Another choice is to keep a dated snapshot of the state table per day. A third is to take the current maximum minus the count of processed rows after the gap.
4. **Downstream keys:** a backfill changes numbers, so `(context_uuid, entry_number)` is not a stable key. Downstream tables should join on `entry_uuid`. Publish the list of affected contexts so that dependent tables can rebuild them.
5. **A warehouse with billions of rows:** partition by event date and cluster by `context_uuid`. Build the batch in a staging table, then apply it with `MERGE`. Join the list of affected contexts first, so that a backfill rewrites only the partitions and contexts it must. Before the swap, check that each context has `COUNT(*) = MAX(entry_number) = COUNT(DISTINCT entry_number)`.

**Pitfalls:**

- A window function runs after `WHERE`. The full history query with a date filter restarts every context at 1.
- `RANK` and `DENSE_RANK` give tied rows the same number. `ROW_NUMBER` with `entry_uuid` as the second key gives a fixed, unique order.
- Running the daily job over the missing days appends those events at the end. They need the backfill.
- Shifting rows with `created_at >= gap_start` after the insert also shifts the rows that were just inserted.
- A context with no event before the gap needs `COALESCE(..., 0)`.
- A state update that adds the batch size twice after a retry corrupts every later number.

**SQLite and PostgreSQL:** the tests run the SQL through `sqlite3`. I did not run it on PostgreSQL. These points differ there.

- `WHERE true` before `ON CONFLICT` is only needed by SQLite's parser.
- `CROSS JOIN` with an `ON` clause is a syntax error in PostgreSQL. Write `JOIN` there and check the plan.
- A temporary table can be declared as `CREATE TEMP TABLE batch ON COMMIT DROP AS SELECT ...`.
- `created_at` would be `timestamptz`, and a day window would use two timestamps.
- Text order depends on the collation, so the tie rule should name one, such as `"C"`. A native `uuid` column has its own byte order.
- The job should take a lock, such as `pg_advisory_xact_lock`, so that two runs cannot read the same state.
- `UPDATE ... FROM` and `ON CONFLICT ... DO UPDATE` exist in both.

**How to say it in the interview:**

1. "The number is a row number per context, ordered by time and then by id." Write the Part 1 query.
2. "A new event only needs the count before it, so I keep that count per context." Write the daily query with the join to the state table.
3. "The inserts and the state update go in one transaction, and a rerun skips ids that are already numbered."
4. "For the gap, I number the missing rows after the last row before the gap. Then I shift later rows and the state by the inserted count."
5. "If late rows interleave, one shift is wrong. I renumber each affected context from its earliest late row."
6. "I check the result with a full recomputation on a sample of contexts."
