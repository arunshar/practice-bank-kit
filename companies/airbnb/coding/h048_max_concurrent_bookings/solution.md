# h048 solution: Maximum concurrent bookings

**Clarifying questions:**

- Is the checkout day free for the next guest, or does it still count as booked?
- Can the list be empty, and should the answer then be 0?
- Can a booking have zero length, or is start always before end?
- Are all bookings for one listing, or should I group them first?
- Do you want only the count, or also the time of the peak?

**Brute force:** The number of active bookings goes up only at a start, so the largest count is reached at some start. For each of the $n$ starts, count the bookings with `s <= t < e`. This takes $O(n^2)$ time and $O(1)$ extra space. With $n = 100{,}000$ that is $10^{10}$ checks, which is too slow.

**Optimal approach:** The key insight is that I do not need to know which end belongs to which start. At time t, the number of active bookings is the number of starts at or before t minus the number of ends at or before t.

1. Sort all starts in one list and all ends in another list.
2. Walk through the starts in order. The variable `opened` counts the starts seen so far.
3. For each start, move the end pointer past every end that is at or before this start. The variable `finished` counts those ends.
4. The number of active bookings is `opened - finished`. Keep the largest value seen, and return it.

The end pointer stays inside the list. The booking that owns the current start ends after that start, so its end stops the pointer.

**Trace:** For (1, 5), (2, 4), (4, 8), the starts are 1, 2, 4 and the ends are 4, 5, 8.

| Start | Ends passed | Opened | Finished | Active | Best |
|---|---|---|---|---|---|
| 1 | none | 1 | 0 | 1 | 1 |
| 2 | none | 2 | 0 | 2 | 2 |
| 4 | 4 | 3 | 1 | 2 | 2 |

**Why it is optimal:** The bound below holds for algorithms that learn about the times only by comparing them. Take $n$ bookings with a gap between each one and the next, so the answer is 1.

- Suppose that the algorithm never compares the end of one booking with the start of the next one. These two times are neighbors in the sorted order of all $2n$ times. Swap their values. No other comparison changes, so the algorithm still answers 1. The two bookings now overlap, so the right answer is 2.
- So a correct algorithm must make all $n - 1$ of these comparisons, and their results fix the order of the bookings. The $n!$ possible orders must therefore reach $n!$ different leaves of the decision tree.
- A binary tree with $n!$ leaves has depth at least $\log_2(n!)$, which is $\Omega(n \log n)$. The method above matches this bound.

Integer times do not have to obey this bound. If the times are day numbers in a range of $D$ days, an array of daily changes gives $O(n + D)$ time and $O(D)$ space. That is a good choice for one year of stays.

**Complexity:** Sorting takes $O(n \log n)$ time. The walk takes $O(n)$ time, because each pointer only moves forward. The two lists take $O(n)$ space.

**Variants:**

1. **The end counts as active:** The walk is the same, and only the comparison changes. An end that equals the current start is not passed, because that booking is still active. The example (1, 5), (2, 4), (4, 8) then gives 3. With all events in one sorted list, this rule puts starts before ends at the same time. The base rule puts ends before starts.

**Follow-ups:**

1. **The earliest busiest time:** Save the current start each time the best count strictly increases. The count goes up only at starts, so the earliest busiest time is a start. The strict comparison keeps the first one.
2. **A unit for each booking:** Handle the bookings by start. Keep one min-heap of free unit numbers and one min-heap of pairs (time the unit frees up, unit). Open a new unit only when no unit is free. When a new unit opens at time t, every older unit holds a booking that is active at t. So the number of units never goes above the largest overlap. That many units are also needed, because those bookings are active together. The time is $O(n \log n)$.
3. **Bookings that arrive one at a time:** Keep a sorted list of boundary times and the active count of each piece between them. A new booking splits the pieces at its start and end, and then adds 1 to every piece between. The largest count never falls, so I store it. Each call takes $O(n)$ time in the worst case. For a faster version, use a segment tree over the times with range add and a global maximum. It creates its nodes on demand and takes $O(\log T)$ per call, where $T$ is the size of the time range.
4. **Bookings that do not fit in memory:** Sort the starts and the ends as two external sorts on disk, and then read both files as streams. The walk needs only one value from each file and three counters. Another option is to split the time line into ranges, and to copy each booking to every range that it touches. The answer is the largest result over the ranges. Separate machines can work on the ranges at the same time.
5. **SQL:** Turn each booking into two rows, one with +1 at the start and one with -1 at the end. Add up the changes for each time, take a running sum in time order, and return its maximum. Grouping by time first applies the checkout rule, because the changes at one time are added together. The query below matched the Python answer on 500 random inputs in SQLite. It uses only standard syntax, so it should also run in PostgreSQL, but it was not run there. In PostgreSQL the sums come back as numeric, so cast the result if the caller needs an integer.

```sql
WITH events AS (
  SELECT start_day AS day, 1 AS change FROM bookings
  UNION ALL
  SELECT end_day, -1 FROM bookings
),
daily AS (
  SELECT day, SUM(change) AS change FROM events GROUP BY day
),
running AS (
  SELECT SUM(change) OVER (ORDER BY day) AS active FROM daily
)
SELECT COALESCE(MAX(active), 0) AS max_concurrent FROM running;
```

**Pitfalls:**

- Choose the comparison from the checkout rule. Using `<` where `<=` is needed gives 2 for (1, 5) and (5, 9), and the right answer is 1.
- Return the largest count seen. The running count after all events is 0.
- Sort the ends on their own. Sorting pairs by start does not put the ends in order.
- Comparing only neighboring bookings is not enough, because one long stay can overlap many later ones.
- `UNION` in the SQL version would drop duplicate rows, so the query needs `UNION ALL`.

**How to say it in the interview:**

1. "I will confirm the rule first. If one guest checks out on day 5 and another checks in on day 5, I will treat them as not overlapping."
2. "The count of active bookings only rises at a start, so I only need to check the starts. Doing that directly is quadratic."
3. "I can sort the starts and the ends separately, because the count at any time is starts seen minus ends passed."
4. "At each start I pass every end that is at or before it, and I keep the largest difference."
5. "Let me run it on (1, 5), (2, 4), (4, 8). The counts are 1, 2, 2, so the answer is 2. Touching bookings give 1, and an empty list gives 0."
6. "The time is n log n for the sort, and the space is linear. If you want a unit for each booking, I would switch to a heap."
