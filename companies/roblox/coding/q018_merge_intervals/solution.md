# q018 solution: Merge overlapping intervals

The source gives only a one-sentence summary and the name LeetCode 56, so there is no source example to check. The examples, variants and follow-ups here are mine.

**Clarifying questions:**

- Do intervals that only touch count as overlapping? I assume yes for closed intervals. Ask this first, because it changes `<` to `<=`.
- Is the input sorted by start? I assume that it is not.
- Can an interval have zero length, or have `start > end`? I accept the first and raise `ValueError` for the second.
- Are the endpoints integers that stand for whole days? If so, `[1, 3]` and `[4, 6]` may need to join. That is variant 1 with a gap of 1.
- May I change the input list? I leave it alone.

The interviewer may wrap the task in a story. Then name what plays the role of an interval, what its start and end are, and whether the end is included.

**Brute force:** Keep a list of groups. Look for any two groups that overlap, join them, and start again until nothing changes. One search costs $O(n^2)$ pair checks, and there are at most $n - 1$ joins, so the time is $O(n^3)$. Marking every covered point also works for small integers, but its cost depends on the size of the coordinates. The tests use both methods.

**Optimal approach:** Sort the intervals by start. Then scan them once and keep only the last merged interval open.

The key insight is that sorting makes one comparison enough. Suppose that the current merged interval ends at $E$, and the next interval starts at $s$.

- If $s \le E$, the next interval shares a point with the current one, because its start is not before the current start. Join them, and set the end to $\max(E, e)$.
- If $s > E$, there is a gap. Every later interval starts at $s$ or after it, so nothing can reach back into the current one. It is finished, and a new one begins.

Here is a dry run on `[[6, 9], [1, 3], [2, 5]]`, which sorts to `[[1, 3], [2, 5], [6, 9]]`:

| Next interval | Last merged end | Test | Merged list after |
| --- | --- | --- | --- |
| `[1, 3]` | none | start new | `[[1, 3]]` |
| `[2, 5]` | 3 | $2 \le 3$, join | `[[1, 5]]` |
| `[6, 9]` | 5 | $6 > 5$, start new | `[[1, 5], [6, 9]]` |

**Why it is optimal:**

- **The answer is right:** Every join combines two intervals that share a point, so the output covers exactly the same points. Two neighbors in the output have an uncovered gap between them. No single interval can cover points on both sides of a gap, so each output interval is needed and the list is the shortest one.
- **The time cannot be beaten with comparisons:** Take $n$ different numbers $x_1, \dots, x_n$ and build the intervals $[x_i, x_i]$. None of them share a point, so the output is the same numbers in sorted order. An algorithm that merges intervals therefore also sorts. Sorting by comparisons needs $\Omega(n \log n)$ steps in the worst case, so merging does too. This bound does not cover methods that use the integer values directly, as in follow-up 3.

**Complexity:** Let $n$ be the number of input intervals and $k$ the number of merged ones.

| Piece | Time | Extra space |
| --- | --- | --- |
| `merge_intervals`, `merge_with_gap`, `merge_half_open` | $O(n \log n)$ | $O(n)$ for the sorted copy |
| `total_covered` | $O(n \log n)$ | $O(n)$ |
| `insert_interval` | $O(k)$ | $O(k)$ for the output |
| `IntervalSet.add` | $O(\log k)$ to search, $O(k)$ to shift the lists | $O(1)$ |
| `IntervalSet.intervals` | $O(k)$ | $O(k)$ for the output |

**Variants:**

1. **Bridge small gaps:** Change the test to $s - E \le g$, where $g$ is `max_gap`. The base problem is the case $g = 0$, so `merge_intervals` calls this function. The case $g = 1$ on integers is the rule of q008, where neighboring bytes join.
2. **Touching stays separate:** Change the test to $s < E$. An empty slot would make the rule unclear, so the code rejects it.
3. **Total covered length:** Merge first and add the lengths. Adding the raw lengths counts shared parts twice. With `[[1, 5], [3, 8], [10, 12]]` the raw sum is 11, and the right answer is $7 + 2 = 9$.
4. **Insert into a merged list:** The order is already there, so no sort is needed. Intervals that end before the new start go to the left, and intervals that start after the new end go to the right. The new interval absorbs everything else. My code also checks the input order, which is still $O(k)$.
5. **Intervals arrive one at a time:** The stored intervals are disjoint, so the starts are sorted and the ends are sorted. One binary search on the ends finds the first interval that the new one can touch. One on the starts finds where the touching stops. Replace that block with one interval. Python shifts the list in $O(k)$, but this is a fast memory move. A balanced search tree makes each add $O(\log k)$ amortized, because each stored interval is removed at most once.

**Follow-ups:**

1. **Sorted input:** Skip the sort. The scan alone takes $O(n)$ time and needs only the open interval in memory, so it also works on a sorted stream.
2. **Too large for one machine:** Merging in parts is safe, because the merged list depends only on the set of covered points. Each machine merges its own part, and a final step merges the partial results. A test checks this property. If the partial results are still too large, split the number line into ranges and cut each interval at the range borders. Each machine merges one range. A last pass over neighboring ranges joins pieces that meet at a border. On one machine with a small memory, use an external sort and then the streaming scan.
3. **Small integer range:** Let the coordinates span $R$ values. Keep `reach[s]`, the largest end among intervals that start at `s`, and scan the positions from left to right. This takes $O(n + R)$ time and $O(R)$ space. It is better than sorting only when $R$ is small next to $n \log n$.
4. **Which inputs went in:** Sort the indices by start and keep a list of indices beside each merged interval. Append an index on every join. The complexity stays the same.
5. **Largest number active at once:** This needs a different method, because merging throws the counts away. Turn each interval into a start event and an end event, sort them, and keep a running count. For closed intervals, handle the starts before the ends at equal positions. For half-open slots, handle the ends first.
6. **SQL:** Compute the largest earlier end with a window: `MAX(end_at) OVER (ORDER BY start_at, end_at ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)`. A row starts a new group when that value is null or is smaller than `start_at`. A running sum of those flags gives a group number. Then group by it and take `MIN(start_at)` and `MAX(end_at)`. Using `LAG(end_at)` is a common mistake, because a long earlier interval can cover several later rows. The full query is below. It removes duplicate rows first, because two equal rows could otherwise be ordered differently by the two windows. A new group could then start at the wrong copy. I ran it in SQLite on random tables, including tables with duplicate rows, and it matched `merge_intervals`. I did not run it in PostgreSQL, but it uses only standard window functions.

   ```sql
   WITH flagged AS (
     SELECT start_at, end_at,
            MAX(end_at) OVER (
              ORDER BY start_at, end_at
              ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
            ) AS earlier_end
     FROM (SELECT DISTINCT start_at, end_at FROM intervals) AS pieces
   ), grouped AS (
     SELECT start_at, end_at,
            SUM(CASE WHEN earlier_end >= start_at THEN 0 ELSE 1 END) OVER (
              ORDER BY start_at, end_at
              ROWS UNBOUNDED PRECEDING
            ) AS group_id
     FROM flagged
   )
   SELECT MIN(start_at) AS start_at, MAX(end_at) AS end_at
   FROM grouped
   GROUP BY group_id
   ORDER BY MIN(start_at);
   ```

7. **Less extra memory:** Ask whether the input may change. If it may, sort the list in place and keep a write index for the last merged interval. The write index never passes the read index, so no unread interval is lost. Cut off the tail at the end. The scan then needs $O(1)$ extra space, but Python's sort can still use $O(n)$ temporary space. A heapsort removes that cost.

**Pitfalls:**

- Setting the end to `e` instead of $\max(E, e)$ breaks on `[[1, 10], [2, 3]]`.
- Comparing with the previous input interval, and not with the merged end, breaks on `[[1, 10], [2, 3], [4, 5]]`.
- Using `<` where the question wants touching intervals to join gives a wrong answer on `[[1, 4], [4, 6]]`.
- Appending the caller's own inner lists and then editing them changes the caller's data.
- Sorting by end does not work with this scan. A later interval can then start before several finished ones.
- An empty input needs a check before reading the last merged interval.

**How to say it in the interview:**

1. "The answer is the smallest set of intervals that covers the same points. Does touching count as overlap, and is the input sorted?"
2. "The direct way checks all pairs again after every join, which can take cubic time."
3. "If I sort by start, I only need to compare each interval with the last merged one. A gap there means that nothing later can reach back."
4. "I will write the loop now. I take the maximum of the two ends, because the next interval may sit inside the current one."
5. "Let me run an unsorted case, a touching pair, a contained interval and an empty list."
6. "The sort costs $O(n \log n)$ and the scan is linear. If the input is already sorted or arrives as a stream, I can adapt it, and I can show you how."
