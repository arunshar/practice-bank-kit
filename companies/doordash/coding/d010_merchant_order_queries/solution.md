# Solution for d010: SQL screen on merchants, menus, orders and dashers

The source page names the tables and three tasks, and it leaves the fourth task open. The columns, the exact rules, the fourth query and the examples are mine.

**Clarifying questions:**

- What does one row of each table stand for, and which columns are keys?
- Which order states count? I would use delivered orders only.
- Do I bucket orders or merchants, what are the edges, and does an edge value belong to the upper bucket?
- What is the top five measured by? On a tie, do you want exactly five rows or every tied row?
- How is an active merchant marked?
- Does a vegetarian merchant need an entirely vegetarian menu or one vegetarian item?
- Does an active merchant with no menu belong in the denominator?
- Which time zone defines a day?

**Brute force:** Load the rows into Python, or run one small subquery per output row. The subquery form for order totals reads all lines again for each order when no index helps. With $n$ orders and $l$ order lines, that costs $O(n \cdot l)$.

**Optimal approach:** The key insight is to fix the grain before each join. The grain is what one row stands for. Every query first reduces the data to one row per entity, and only then labels, ranks or joins it.

1. **Order sizes:** Build `order_totals` with one row per delivered order. A `LEFT JOIN` keeps an order with no lines, and `COALESCE` turns its NULL sum into 0. A `CASE` checks the lower edge first, so each later branch needs only one comparison.
2. **Top five:** Add up `order_totals` by merchant, sort by revenue descending and then by `merchant_id`, and take five rows. The second sort key makes the answer repeatable.
3. **Vegetarian percentage:** Reduce the menu to one row per merchant. `MIN(is_vegetarian)` is 1 exactly when every item is vegetarian. Start from the active merchants and `LEFT JOIN` these rows. `COALESCE` gives a merchant with no menu a 0. The percentage is `100.0 * SUM(flag) / NULLIF(COUNT(*), 0)`.
4. **Dasher activity:** Filter orders by time and count them per dasher. Then start from `dashers` and `LEFT JOIN` the counts, so that an idle dasher survives with 0.

**Why it is optimal:** Consider tasks 1 to 3 on tables with no extra index or summary. In the worst case, a correct method must read every delivered order's lines for tasks 1 and 2, and every active merchant's menu rows for task 3. For example, when every flag read so far is 1, one unread flag could still change the percentage. A method can stop early for a merchant once it sees a 0, but a fully vegetarian menu allows no such stop. So the worst-case work is at least linear in those rows. A hash join and a hash aggregation reach linear expected time, plus the cost of sorting the output. An engine may choose sorted or indexed plans, which add a logarithmic factor. SQLite uses nested loops with B-tree lookups, so it carries that factor.

**Complexity:** Let $n$ be orders, $l$ order lines, $m$ merchants, $i$ menu items and $d$ dashers. These are the costs with hash joins and hash aggregation, in expected time.

| Query | Time | Extra space |
|---|---|---|
| Order sizes | $O(n + l + n \log n)$, with the sort for output | $O(n)$ |
| Top $k$ merchants | $O(n + l + m \log k)$ with a top-$k$ heap | $O(n + m)$ |
| Vegetarian percentage | $O(i + m)$ | $O(m)$ |
| Dasher activity, $r$ orders in the period | $O(n + d \log d)$ without an index, $O(\log n + r + d \log d)$ with one | $O(d)$ |

**Variants:**

1. **Orders per size:** A plain `GROUP BY` on the label drops empty sizes. The query lists the three sizes in a small `VALUES` table and joins the orders to it with a `LEFT JOIN`. It counts `t.order_id`, because `COUNT(*)` would give 1 for an empty size.
2. **Equal groups:** `NTILE(groups)` splits sorted rows into groups whose sizes differ by at most one. Two orders with the same total can land in different groups. The `order_id` sort key makes that split repeatable.
3. **Keep ties:** `RANK()` gives equal revenue the same place and skips places after a tie. `DENSE_RANK()` does not skip, so it would return the top five distinct revenue values. `ROW_NUMBER()` never repeats a place.
4. **Top five in each city:** `LIMIT` applies to the whole result. `ROW_NUMBER()` with `PARTITION BY city` restarts the count in each city, and an outer query filters on it. The outer query is needed because `WHERE` runs before window functions.
5. **Any vegetarian option:** `MAX(is_vegetarian)` replaces `MIN(is_vegetarian)`. The denominator stays the same.
6. **Recent deliveries:** Count deliveries per dasher and day. Then sum over `RANGE BETWEEN 6 PRECEDING AND CURRENT ROW` on a day number. `ROWS` would count table rows, so it would reach too far back when a dasher skipped a day.
7. **Make it faster:** `date(delivered_at) = ?` hides the column inside a function, so a plain index on `delivered_at` cannot narrow the search. The rewrite compares the bare column with the start and the end of the day. The end is written as `24:00:00`, which sorts after every stored time of that day. The index on `(delivered_at, dasher_id)` then finds the range. The test reads the query plan and checks for `SEARCH`.

8. **Merchant sizes:** Count delivered orders per merchant and label the count with `CASE`. The join starts from `merchants`, and the status test sits in `ON`, so a merchant with no order keeps a 0. The cost is $O(n + m \log m)$ with the output sort.
9. **Busiest merchants:** Count rows per merchant, sort by the count and then by the id, and take `limit` rows. The cost is $O(n + m \log k)$ with a top-$k$ heap.
10. **Completion rate:** Both numbers come from one pass over the finished orders. `SUM(status = 'delivered')` works because SQLite stores a comparison as 0 or 1. The leading `100.0` stops integer division. The cost is $O(n + d \log k)$.
11. **Highest revenue values:** `DENSE_RANK()` numbers the distinct revenue values without gaps, so the filter `level <= limit` keeps the `limit` highest values. The cost is $O(n + l + m \log m)$.

**What differs in PostgreSQL:** I ran the code only in SQLite, so the PostgreSQL notes come from knowledge of that system and not from a test run.

- `delivered_at` would be `timestamptz` and `is_vegetarian` and `active` would be `boolean`. `BOOL_AND` and `BOOL_OR` would replace `MIN` and `MAX`.
- The day would come from `(delivered_at AT TIME ZONE 'UTC')::date`. The rolling query could then use `RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW`.
- PostgreSQL cannot add up booleans, so Variant 10 would use `COUNT(*) FILTER (WHERE ...)`, which works in both systems. `FETCH FIRST 5 ROWS WITH TIES` is a PostgreSQL shortcut for Variant 3 when the query sorts by revenue alone.
- The named parameters such as `:limit` belong to `sqlite3`. A PostgreSQL driver has its own style.
- SQLite checks foreign keys only after `PRAGMA foreign_keys = ON`. PostgreSQL checks them by default.
- Integer division drops the fraction in both systems, so `100.0` matters in both.

**Follow-ups:**

1. **Five rows or all ties:** I ask first, because there are three readings. `LIMIT 5` with a second sort key gives exactly five rows. `RANK() <= 5` keeps every merchant that has fewer than five merchants above it. `DENSE_RANK() <= 5` keeps the five highest distinct values. For revenues 300, 200, 200, 200 and 100 with a limit of 3, `RANK` returns four merchants and `DENSE_RANK` returns five. The source page offers `DENSE_RANK() <= 5` for "all rows tied for rank 5", and that matches only the third reading.
2. **Ties in the Python half:** I ask whether one start day or every best start day is wanted. The page says to clarify it. The code for that screen half is in d009.
3. **Price on the order line:** A menu price changes over time, but a past order must keep the price that the customer paid. The line stores a copy from the moment of purchase. Reading the current menu price would rewrite old revenue.
4. **Join to menus and orders at once:** Each order would repeat once per menu item of its merchant, so revenue would be multiplied. This is called join fan-out. `SUM(DISTINCT ...)` does not repair it, because two real orders can have the same total. The fix is to aggregate each side to one row per merchant before the join.
5. **A slow query:** I would read the plan first, with `EXPLAIN QUERY PLAN` in SQLite or `EXPLAIN (ANALYZE, BUFFERS)` in PostgreSQL. I look for full scans under selective filters and for row estimates that are far from the real counts. Then I rewrite the filter, add an index that matches it, or aggregate earlier. I compare the results and the timing before and after, because each index also slows down writes.
6. **A dashboard every few seconds:** I would keep a summary table with one row per merchant and day, and update it as orders are delivered. The dashboard would add up a small number of rows. I would agree on how old the data may be, and I would rebuild recent days to catch late changes and refunds. A short cache is enough when many people ask the same question.
7. **A past date:** The current tables have no history. I would add `valid_from` and `valid_to` to each menu row and to the active status of each merchant, and filter to the rows valid on that date. The tables cannot answer for a date before that history began.
8. **Testing without expected output:** I would build a small set of rows by hand that contains each trap: a cancelled order, an order with no lines, a tie, an idle dasher, an inactive merchant and an active merchant with no menu. I would also check totals, such as whether revenue by merchant adds up to revenue by order. The random test here compares each query with plain Python loops.

**Preparation from the source:**

- Practice window functions on StrataScratch or DataLemur until you can write each pattern in under 5 minutes. The page names `ROW_NUMBER`, `RANK`, `DENSE_RANK`, `LAG`, `LEAD`, `NTILE` and `SUM() OVER (PARTITION BY ...)`, and it says that they cover about 80% of recent SQL prompts.
- Practice writing four queries over five tables in 30 minutes.
- Review `CASE`, `NULLIF` and `COALESCE`, which the bucket and ratio tasks use.
- A bug in any one query can use up the time for the fourth query.

**Pitfalls:**

- Putting a filter on the right-hand table of a `LEFT JOIN` in the `WHERE` clause removes the unmatched rows. Idle dashers then vanish.
- `COUNT(*)` after a `LEFT JOIN` counts the unmatched row as 1. Count a column from the right-hand table.
- Averaging `is_vegetarian` over all items measures items. The example has 5 vegetarian items out of 9, but the merchant answer is 2 out of 5.
- Integer division is the bug that the source page calls most common. `SUM(flag) / COUNT(*)` gives 0 for 2 out of 5. Multiplying by `1.0` gives a fraction, and a percentage needs `100.0`.
- An inner join from merchants to menus drops an active merchant with no menu from the denominator.
- Forgetting `active = 1` changes the example answer from 40 to 28.57.
- `BETWEEN` includes both ends, so an order at exactly midnight would count in two neighboring periods.
- `LIMIT 5` without a second sort key can return a different merchant on each run when revenue ties.
- Text timestamps compare correctly only when all of them share one zero-padded format. The schema and the argument checks enforce it here.

**How to say it in the interview:**

1. "I have 60 minutes for one Python task and four queries, so I will start with the part that I write fastest and keep time for the fourth query."
2. "I will confirm what one row means in each table, which orders count and what marks a merchant as active."
3. "For the buckets, I compute one number per order or merchant, then label it with a CASE, and an edge value goes to the upper bucket."
4. "For the top five, I aggregate to one row per entity and sort with an id as the tie rule. If you want to keep ties, I switch to RANK or DENSE_RANK."
5. "For the vegetarian percentage, I build one flag per menu, start from active merchants and divide with 100.0 so the fraction survives."
6. "I check a few rows by hand after each query, so that one bug does not use up the time for the next one."
