# d009 solution: Start day of the best run of days

The source page states the Python task in two sentences and shows no examples. The examples and most variants and follow-ups are mine, and `question.md` says which points come from the page.

**Clarifying questions:**

- Does the run have exactly `length` days, or may it be longer? I assume exactly `length`.
- Which start day do you want when two runs tie, or do you want all of them? I return the earliest one.
- Is the run length fixed? I assume it is, so the answer is one number. Variant 5 covers the other case.
- What should I return when the run is longer than the data? I return `None`, and I raise `ValueError` for a length below 1.
- Can totals be negative? I allow them, because refunds can exceed sales on a day.
- Does the list hold one entry for every calendar day? The base problem assumes this, and variant 2 handles missing dates.

**Brute force:** Add up each run from scratch and keep the best. There are $n - k + 1$ runs of $k$ days, so this takes $O(k(n - k + 1))$ time, which is at most $O(nk)$. It uses $O(1)$ extra space. The worst case is $k$ near $n/2$, where the work grows as $n^2$.

**Optimal approach:** Use a sliding window with a running sum. Two neighboring runs share all but two days. When the run moves forward by one day, one old day leaves and one new day enters. The new sum is therefore the old sum plus the new day minus the old day.

1. Add up the first $k$ days. This is the first best sum, and its start is day 1.
2. Move the run one day at a time and update the sum with one addition and one subtraction.
3. Replace the best only when the new sum is strictly larger. This keeps the earliest start on a tie.
4. Convert the 0-based position to a 1-based day at the end.

Here is a trace of `[3, 1, 4, 1, 5, 9, 2, 6]` with a length of 3.

| start day | leaves | enters | sum | best start |
|---|---|---|---|---|
| 1 | | | 8 | 1 |
| 2 | 3 | 1 | 6 | 1 |
| 3 | 1 | 5 | 10 | 3 |
| 4 | 4 | 9 | 15 | 4 |
| 5 | 1 | 2 | 16 | 5 |
| 6 | 5 | 6 | 17 | 6 |

**Why it is correct:** The running sum equals the true sum of the first run, and each update keeps it equal to the true sum of the next run. The loop visits every start exactly once, so the largest sum is seen. The strict comparison means that a later equal sum never replaces an earlier one.

**Why it is optimal:** Take $k < n$ and suppose an algorithm never reads day $d$, where some run contains $d$ and another run does not. The algorithm must give the same answer whatever the total on day $d$ is. If its answer is a run that contains $d$, make that total very negative, and a run without $d$ is now better. If its answer is a run without $d$, make that total very large, and a run with $d$ is now better. Either way the answer is wrong, so every such day must be read.

The only days that need no reading are those that lie in every run, which are days $n-k+1$ to $k$ when $2k > n$. An algorithm must therefore read at least $\min(n,\ 2(n-k))$ totals. This is all $n$ of them when $2k \le n$, so $O(n)$ time matches the bound there. When $k$ is very close to $n$, a method could read fewer totals. My code still reads all of them, because it checks that each one is valid.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$, counting each addition as one step.

**Variants:**

1. **All tied starts:** Keep a list of starts. Clear it when a strictly larger sum appears, and append to it on an equal sum. The time is $O(n)$, and the output can hold $n - k + 1$ days.
2. **Dated rows with gaps:** Add up the rows by date, fill the missing dates with 0, and run the base function on the filled list. With $r$ rows and a calendar span of $D$ days, the time and space are $O(r + D)$. The common mistake is to treat neighboring rows as neighboring days.
3. **Live feed:** Keep the last $k$ totals in a queue, together with their sum and the best result so far. Each `add` takes $O(1)$ time, and the memory is $O(k)$. The best sum never needs to be recomputed, because old runs do not change.
4. **SQL:** Use a window frame that starts at the current row and covers the next $k - 1$ rows.

```sql
WITH runs AS (
    SELECT day,
           SUM(total) OVER w AS run_total,
           COUNT(*)   OVER w AS days_in_run
    FROM daily_totals
    WINDOW w AS (ORDER BY day ROWS BETWEEN CURRENT ROW AND :days_after FOLLOWING)
)
SELECT day
FROM runs
WHERE days_in_run = :length
ORDER BY run_total DESC, day
LIMIT 1;
```

The `days_in_run` filter matters. Without it, a short run at the end of the data can win, for example a single day with a large total.

SQLite adds integers in 64 bits and raises an error when a sum does not fit. The Python versions have no such limit.

The tests run this query in SQLite. I did not run it in PostgreSQL, where three points differ:

- The placeholder style depends on the driver. The common Python driver uses `%(length)s`.
- `ORDER BY ... DESC` puts NULL first in PostgreSQL and last in SQLite. The column is `NOT NULL` here, but a nullable column would need `NULLS LAST`.
- `SUM` over an `integer` column returns `bigint`, and `SUM` over `bigint` returns `numeric`.

`ROWS` counts rows, so the query needs one row per day. With missing dates, first join to `generate_series` in PostgreSQL. A `RANGE` frame with an interval also respects the calendar, but then the row count can no longer identify a full run.

5. **Run length not fixed:** Walk from the last day to the first. The best sum of a run that starts on a day is that day's total, plus the best sum from the next day when that sum is positive. Keep the starts that reach the largest of these sums, and reverse them at the end. The time is $O(n)$. The returned list can hold $n$ days. The extra space is also $O(n)$ in the worst case, because the code keeps every start that ties for the best sum so far, and a larger sum can still replace up to $n - 1$ of them. For `[1, 0, 0]` it first keeps days 3 and 2, and then it returns only day 1. The code is `best_run_start_days_any_length`.

The top five and bucket variants on the source page are SQL tasks, and follow-up 7 and the SQL notes below cover them.

**Follow-ups:**

1. **A run of `length` days or more:** The sum of days $i$ to $j$ is the total up to day $j$ minus the total before day $i$. For each last day $j$, the best first day is the one with the smallest total before it, among first days that leave at least $k$ days. One new first day becomes allowed each time $j$ moves, so one variable can hold the smallest value. The time is $O(n)$ and the extra space is $O(1)$. The code is `best_run_of_at_least`.
2. **Floating-point revenue:** Subtracting a float does not exactly undo adding it, so the running sum can drift. For `[2.0, 2.0, -1e17, 3.0, 3.0]` and a length of 2, the update `running += new - old` gives 0.0 for the last run. The true sum is 6.0. A float version of this loop would then pick day 1, and the correct answer is day 4. I would store money as whole cents, which is exact in Python. If floats are forced on me, I would use `decimal.Decimal` with enough precision, or add up each run with `math.fsum` at a cost of $O(nk)$. I would also agree on a tolerance for ties.
3. **History too large for one machine:** Split the days into consecutive ranges, and assign each run to the range that holds its start day. Each worker also reads the $k - 1$ days after its range, so it can finish the runs that cross the boundary. It returns its best sum and start day. The final step takes the largest sum and breaks ties by the smallest start day. With $p$ workers the extra reading is at most $(p - 1)(k - 1)$ days. If the file only fails to fit in memory, variant 3 reads it in one pass with $O(k)$ memory.
4. **Every merchant at once:** Group the rows by merchant and run the same method in each group. After grouping, the work is linear in the total number of rows. In SQL, add `PARTITION BY merchant_id` to the window. Then rank the full runs with `ROW_NUMBER() OVER (PARTITION BY merchant_id ORDER BY run_total DESC, day)` and keep rank 1. I would ask whether a merchant with too little history should appear with NULL or be left out.
5. **Largest average:** Nothing changes when every run has exactly $k$ days. The average is the sum divided by the same positive number, so the ranking is the same. It becomes a different problem when the run may be longer than $k$ days, because the divisor then varies and follow-up 1 no longer gives the answer.
6. **Return all tied runs:** I would ask which the caller needs. For all of them, I keep a list of starts, clear it on a strictly larger sum and append on an equal sum. The time stays $O(n)$. This is variant 1.
7. **Exactly five rows or ties:** For exactly five rows I use `ORDER BY order_count DESC, merchant_id LIMIT 5`, so the second key makes the result repeatable. `RANK() <= 5` keeps every row that has fewer than five rows strictly ahead of it. `DENSE_RANK() <= 5` keeps every row in the five highest distinct values. For the counts 10, 9, 9, 9, 9, 8, `RANK` keeps five rows and `DENSE_RANK` keeps all six. The source page offers `DENSE_RANK` for ties, so I would say which meaning I intend.

**SQL notes from the source page:** The full queries and their tests are in d010. I ran the rank counts and the percentage query once in SQLite on small tables, and I did not run the rest.

- Fixed buckets use `CASE WHEN total >= :large THEN 'large' WHEN total >= :medium THEN 'medium' ELSE 'small' END`. `NTILE(n)` makes groups whose sizes differ by at most one, so it can split equal values across two groups.
- A dasher's completion rate is delivered orders divided by assigned orders. I would ask which statuses count, and I would guard the division with `NULLIF`.
- The page takes the vegetarian percentage over active merchants only. The query is `SELECT 100.0 * SUM(CASE WHEN vegetarian THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0) FROM merchants WHERE active`. The `100.0` avoids integer division. The d010 schema has an `active` column, and its third task applies this filter.

**Preparation from the source:**

- Do first the part that you write fastest, either Python or SQL.
- Practice this Python task until you can write it from memory, with the start day counted from 1.

**Pitfalls:**

- Starting the best sum at 0 gives a wrong result when every run is negative.
- Returning the 0-based position is an easy slip, because the question counts days from 1. The source page calls this the most common bug.
- Using `>=` in the comparison returns the latest tied start.
- Stopping the loop one step early skips the last run. The last 0-based start is `n - k`.
- Slicing past the end of a Python list gives no error, so a run that is too long can look valid.
- `True` is an integer in Python, so the length check needs a separate test for booleans.

**How to say it in the interview:**

1. "I will restate the task. I need the start day, counted from 1, of the run of exactly k days with the largest sum."
2. "I have three quick questions about ties, negative totals, and a run that is longer than the data."
3. "The direct method adds up every run, which costs n times k. Neighboring runs share all but two days, so I can update one sum."
4. "I will start from the first real run, move one day at a time, and replace the best only on a strictly larger sum."
5. "I will test a normal case, a tie, all-negative data, k equal to 1, k equal to n, and k larger than n."
6. "This takes linear time and constant extra space. On real tables I would check for missing dates first, because a missing row breaks the idea of consecutive days."
