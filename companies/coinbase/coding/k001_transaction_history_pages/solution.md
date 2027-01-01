# k001 solution: filter transaction history and return it in pages

**Clarifying questions:**

- Does the time range include both ends? I include the start and exclude the end, so two neighboring ranges never share a record.
- Is every filter optional, and do the filters combine with "and"? I assume yes to both.
- What is the order, and can two records share a time? The sample repeats times 10 and 11, so I need a second sort field.
- Does the user jump to page 7, or only move to the next and previous page? This decides between offset and cursor.
- Can records arrive while someone is paging? For a live account they can.
- Is the caller allowed to see the requested user? I assume that a layer above this one has checked it.

**Brute force:** Loop over all $n$ records, keep the ones that match, sort the $m$ matches by `(time, id)`, and slice out the page. This costs $O(n + m \log m)$ time and $O(m)$ space for every page. The reported interview accepted a loop, so write it first. It is `list_transactions` in `solution.py`.

**Optimal approach:** The key insight is that a page needs a position that does not move. An offset is a count of rows, and the count changes when a row arrives. A cursor names the last row that the client saw, and that row keeps its place in the order.

1. Sort by `(time, id)`. The id is unique, so no two records tie. A cursor that holds only the time would skip or repeat records at times 10 and 11.
2. Keep one sorted key list for each combination of user and currency, where either one may be "any". One record goes into four lists. Every filter then maps to exactly one list, and the time range is one contiguous slice of it.
3. Use binary search to find the slice and the cursor position.
4. Read `limit + 1` keys. The extra key only tells us whether another page exists, and it is not returned.
5. Read one key on the other side of the page. It tells us whether the way back is open.
6. Encode the query and the edge row's `(time, id)` as the cursor.

A backward page walks away from the cursor in the opposite direction and then reverses the rows it read. One function therefore serves both directions and both sort orders.

**Why it is optimal:** Any method must output $k$ rows, so it needs $\Omega(k)$ time. Finding where a cursor falls among $n$ distinct sorted keys has $n + 1$ possible answers. A method that only compares keys needs at least $\log_2(n + 1)$ comparisons in the worst case to tell them apart. Together these give $\Omega(\log n + k)$ for comparison-based search, and the solution matches it. The bound covers reads on a sorted list. It does not say that four lists are the best use of memory.

**Complexity:** Here $n$ is the number of stored records and $k$ is the page size.

| Operation | Time | Note |
|---|---|---|
| Cursor page in memory | $O(\log n + k)$ | It uses a few binary searches and one slice. |
| Offset page in memory | $O(\log n + k)$ | A Python list can jump to any index. |
| Offset page in SQL | $O(\text{offset} + k \log n)$, plus the count | The database reads and drops every skipped row. |
| Cursor page in SQL | $O(k \log n)$ | This holds when the planner uses the index that fits the filter and few records share the cursor's time. SQLite seeks to that time and then steps through the records that share it until it reaches the cursor. It also looks up each returned row in the table, because the index does not hold the amount. |
| `add` in memory | $O(n)$ worst case | The list shifts its tail. An append at the end is cheap. |
| Build from $n$ rows | $O(n \log n)$ | The rows are sorted first, so each insertion lands at the end. |

The four lists use $O(n)$ space with a constant factor of four.

**Variants:**

- **Object design version:** `TransactionHistory` is the interface. It owns validation, paging rules and cursors. A storage backend supplies only `add`, `_count` and `_fetch`. The same tests run against both backends.
- **Data shape:** The Java arrays have the order time, id, user_id, currency, amount, so `Transaction(*row)` reads them. `Transaction(**item)` reads the JSON objects. Named fields prevent mistakes such as swapping the time and the id.
- **Newest first:** The flag flips the walking direction. The cursor remembers the flag, because one position means different pages in the two orders.
- **Database version:** `SqlTransactionHistory` uses a keyset query (a query that starts from a key and does not count rows):

```sql
SELECT time, id, user_id, currency, amount
FROM transactions
WHERE user_id = ? AND currency = ? AND time < ? AND (time, id) > (?, ?)
ORDER BY time ASC, id ASC
LIMIT ?;
```

**Follow-ups:**

1. **Forward and backward paging:** `next_cursor` is the key of the last row on the page, and `prev_cursor` is the key of the first row. To go back, I reverse the sort, take the rows beyond the cursor, and reverse the result for display. A query for rows before the cursor in the normal order with a limit would return the start of the whole list, which is a common bug.

2. **Offset against cursor:**

| Point | Offset | Cursor |
|---|---|---|
| Jump to page 7 | It is easy. | The client must walk there or search by time. |
| Total count | It is natural to show, but the count costs a scan of the matches. | It is usually left out. |
| Deep pages | They get slower as the offset grows. | The depth does not matter. |
| New rows during paging | Rows repeat, and deletions make rows disappear. | Rows already seen do not repeat. |
| Sorting | Any order works, but ties need a unique field. | It needs a unique, stable order and a fitting index. |
| Client | It sends simple numbers. | It stores an opaque string. |

   I choose cursors for a transaction history, because the list is long, it changes, and people scroll through it. I choose offsets for a small admin table with page numbers.

   I measured the SQL class on 300,000 rows in an in-memory SQLite database on this machine. With no filter, a page of 20 rows near the end took about 3.4 ms by offset and about 0.05 ms by cursor. These numbers show the trend and are not a benchmark.

3. **A real database:** The filter and the page move into the query, and no loop over all rows remains. I add the indexes `(user_id, time, id)` and `(user_id, currency, time, id)`. The indexes that start with currency or time serve requests without a user, so I keep them only if such requests exist. Every index slows down writes.

   I send only the tighter bound on each side. My first version sent both `time >= start` and `(time, id) > cursor`. Without table statistics, SQLite started at the range start and walked to the cursor, and a deep page took about 10 ms for one user and currency. After I dropped the redundant bound, the same page took about 0.05 ms. The lesson is to read the query plan and to refresh statistics with `ANALYZE`.

   PostgreSQL differs in a few ways. The columns should be `BIGINT`, because `INTEGER` is 32 bits there. The driver uses `%s` or `$1` as the placeholder. A failed insert aborts the open transaction until a rollback. PostgreSQL also supports the row comparison `(time, id) > (a, b)` and can use a matching B-tree index for it. I ran only the SQLite version.

4. **A new record between requests:** With newest first, a new record pushes every row down by one. Offset 3 then shows record 23 a second time, and a test checks this. The cursor page continues with record 22. The cursor does not freeze the data. A late record that sorts ahead of the cursor is missed until a refresh, and one that sorts beyond it is shown. A true snapshot needs an upper bound on a commit sequence number, not on the event time.

5. **Before production:** The user id must come from the signed-in session, and the service must check that the caller may read it. The cursor is only encoded, and it is neither secret nor signed, so it must never grant access. I would add an HMAC signature if clients should not craft positions. I would also set a maximum page size and rate limits, return a 400 status for a bad cursor, and keep the version number in the cursor for later format changes. Money stays in integer minor units, never in floats. I would watch latency by page depth and by large accounts.

**Pitfalls:**

- A cursor with only the time loses or repeats rows when two records share a time.
- The test `if start_time:` ignores a start time of 0. Compare with `None`.
- A page of exactly `limit` rows does not prove that more rows exist. Read one extra row.
- A backward page comes out reversed unless the rows are flipped back.
- A cursor used with a different filter gives a wrong page without any error, so the code rejects it.
- User input must travel as query parameters. Pasting it into the SQL text allows injection.
- Python treats `True` as the integer 1, so the validation rejects booleans.

**How to say it in the interview:**

1. "I will confirm the range ends, the order and whether rows can share a time. The sample repeats times 10 and 11, so I will sort by time and then id."
2. "I will define a record type, a filter type and a page type first, and then one interface that a database could sit behind."
3. "I will write the simple loop for filtering and test it on the sample."
4. "Offset paging is easy and allows page jumps, but deep pages are slow and new rows shift it. For a history view I choose a cursor that holds the time and id of the edge row."
5. "I read one extra row to see whether another page exists. To go back, I walk the other way from the first row and reverse the result."
6. "With a database this becomes a range query on an index over user, time and id. I would check the query plan, take the user from the session, and test ties, exact page ends and inserts between pages."
