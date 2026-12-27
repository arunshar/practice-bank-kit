# h044: Top results with ties in SQL, solution

**Clarifying questions:**

- What does "top" measure, and over which rows? I would confirm whether cancelled bookings count.
- If two results tie at the cut, do you want exactly N rows, every tied row, or the top N distinct values? This is the question that the round is looking for.
- If you want exactly N rows, which column breaks the tie?
- Is this one list, or a top N inside each group?
- Should an entity with no activity appear with zero?
- Which database is it? Some databases have a shortcut for ties.

**Brute force:** Compute the total of each listing. Then count, for each listing, how many listings have a higher total. With $B$ bookings and $M$ listings that have totals, the counting step compares $O(M^2)$ pairs. Variant 4 is this method.

**Optimal approach:** Aggregate first, then rank, then filter. The key insight is that the tie rule is the same thing as the choice of ranking function.

| Rule | Function | Places for totals 9, 7, 7, 5 | Rows for "top N" |
|---|---|---|---|
| `exact` | `ROW_NUMBER()` | 1, 2, 3, 4 | at most N |
| `with_ties` | `RANK()` | 1, 2, 2, 4 | N or more, when N listings exist |
| `distinct_values` | `DENSE_RANK()` | 1, 2, 2, 3 | every listing with one of the N highest totals |

This is the query for the default rule:

```sql
WITH totals AS (
    SELECT l.listing_id, l.name, SUM(b.nights) AS nights
    FROM bookings AS b
    JOIN listings AS l ON l.listing_id = b.listing_id
    WHERE b.status = 'completed'
    GROUP BY l.listing_id, l.name
),
ranked AS (
    SELECT RANK() OVER (ORDER BY nights DESC) AS place, listing_id, name, nights
    FROM totals
)
SELECT place, listing_id, name, nights
FROM ranked
WHERE place <= :limit
ORDER BY place, listing_id;
```

For `exact`, the ranking line becomes `ROW_NUMBER() OVER (ORDER BY nights DESC, listing_id)`. The extra key makes the answer repeatable. The same key must stay out of `RANK` and `DENSE_RANK`, because it would make every row different and remove all ties.

**Why it is optimal:** The query must read every completed booking when no summary exists, because one unread booking could change a total and the winner. That gives $\Omega(B)$ work. The ranking then sorts $M$ totals in $O(M \log M)$. A pure top N can do better than a full sort. A heap of size $N$ needs $O(M \log N)$, so the window query is not the cheapest method for a small $N$. I would still choose it, because it states the tie rule clearly and the sort usually costs less than reading the bookings.

**Complexity:** With hash aggregation, the expected time is $O(B + M \log M)$ and the extra space is $O(M)$. A database that groups by sorting pays $O(B \log B)$ for that step. The $B$ term assumes a lookup of a listing by its key in about constant time. An index lookup adds a $\log$ factor.

**Variants:**

1. **Compare the rules:** `compare_places` puts all three functions in one `SELECT`. This is a good query to show an interviewer, because the difference is visible in one table.
2. **Top places in each city:** Add `PARTITION BY city` inside `OVER`. The place starts again at 1 in each city. A plain `LIMIT` cannot do this, because it cuts the whole result once.
3. **One value:** `SELECT DISTINCT nights ... ORDER BY nights DESC LIMIT 1 OFFSET n - 1` gives the n-th distinct total. Without `DISTINCT`, a tie would count twice. The function returns `None` when no row comes back.
4. **Old database:** Place equals one plus a count over the totals that come before this one. `COUNT(*)` of strictly higher totals gives the `RANK` place. `COUNT(DISTINCT nights)` gives the `DENSE_RANK` place. Counting equal totals with a lower id as well gives the `ROW_NUMBER` place. The cost is $O(M^2)$ without an index on the totals.
5. **Warn about the cut:** Sort by total and id, then read the rows at positions `limit` and `limit + 1`. The cut splits a tie exactly when both rows exist and their totals are equal. Tied rows sit next to each other in sorted order, so checking this one pair is enough.

**What differs in PostgreSQL:** I ran the queries in SQLite only.

- The three window functions work the same way there. The named parameter `:limit` depends on the driver.
- PostgreSQL 13 and later has a shortcut for the `with_ties` rule on one list. SQLite does not support it.

```sql
SELECT listing_id, nights
FROM totals
ORDER BY nights DESC
FETCH FIRST 2 ROWS WITH TIES;
```

- The `ORDER BY` in that shortcut must hold only the measure. Adding `listing_id` there would remove the ties.
- `NULL` sorts first under `DESC` in PostgreSQL and last in SQLite. `NULLS LAST` makes the choice explicit.
- City names may sort by language rules. `COLLATE "C"` gives byte order for UTF-8 text.
- BigQuery and Snowflake offer `QUALIFY`, which filters on a window function without the outer query. PostgreSQL and SQLite do not have it.

**Follow-ups:**

1. **How to treat ties:** I ask what the result is for. If a page has N slots, I use `ROW_NUMBER` with a stated tie-breaker. If the list is a ranking or an award, dropping an equal result is unfair, so I use `RANK` and accept extra rows. If the request is about the top N price levels or scores, I use `DENSE_RANK`. When nobody can answer, I return the ties and say so, because the reader can cut the list later but cannot see a row that I dropped.
2. **Place in `WHERE`:** SQL evaluates `WHERE` and `GROUP BY` before window functions. The place does not exist yet at that point. A CTE or a subquery computes it first, and the outer query filters it.
3. **`NULL` and floating-point measures:** Ranking functions treat `NULL` values as equal to each other, so they all share one place. I filter them out or set `NULLS LAST`, and I ask what a missing value means. For floats, two averages that should be equal can differ in the last bits, because the sum depends on the order of addition. That breaks a tie by accident. I would rank on an exact decimal type, or round to an agreed number of digits before ranking.
4. **Billions of rows:** The dashboard should not read raw bookings. I would keep a table of nights per listing per day, and update it as bookings complete or get corrected. The query then sums far fewer rows, and the top list itself can be stored for a few minutes. An index on the stored total lets the database read the best rows first. Each worker in a distributed engine can keep only its local best rows, once the totals for a listing are complete on one worker. With ties, a worker must also keep rows equal to its last kept total. For the top N distinct values, it keeps every row with one of its N highest totals.
5. **Exactly 10, but fair:** I would agree on a second measure with a business meaning, such as more completed bookings or a better rating, and keep `listing_id` as the last key. Another option is to show the ties and label them as a shared place. A random choice is fair on average, but it needs a stored seed so that the list does not change on every refresh. Variant 5 tells us how often the problem occurs.
6. **Testing:** I would build small tables by hand for these cases: a tie at the cut, a tie above the cut, all rows equal, fewer rows than N, and empty tables. I would then compare the query with a slow and simple version on random data with few distinct values, because small ranges create many ties. On real data, I would check that no returned total is lower than a total that was left out.

**Pitfalls:**

- `ORDER BY nights DESC LIMIT N` drops tied rows without a warning. Without a tie-breaker, the database may also pick different rows on different runs.
- Mixing up `RANK` and `DENSE_RANK` gives the same rows for some limits, such as `limit = 2` in the example. Test a limit just after a tie.
- Adding a unique key to the `ORDER BY` of `RANK` turns it into `ROW_NUMBER`.
- Filtering cancelled bookings after the aggregation is too late, because they are already in the sum.
- Grouping by name merges two listings that share a name.
- The `ORDER BY` inside `OVER` does not sort the final output. The outer query needs its own `ORDER BY`.

**How to say it in the interview:**

1. "Before I write anything, what should happen when two results tie at the cut? I can return exactly N, all tied rows, or the top N distinct values."
2. "I will also confirm the measure, the rows that count, and whether this is one list or one list per group."
3. "First I aggregate to one row per listing, so that the ranking works on totals."
4. "Then I rank. The tie rule picks the function: `ROW_NUMBER`, `RANK` or `DENSE_RANK`. You want ties kept, so I use `RANK`."
5. "The filter goes in an outer query, because `WHERE` runs before window functions. I sort the final output explicitly."
6. "I will check it on totals 9, 7, 7, 5 with N equal to 2 and 3, because those limits show the tie and the gap after it."
