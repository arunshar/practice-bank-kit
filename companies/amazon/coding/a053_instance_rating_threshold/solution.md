# a053: Solution

This is the H-index problem with service instances in place of papers. The source names that shape itself.

**Clarifying questions:**

- Can a rating be 0, or larger than the number of instances? I assume that both are valid.
- What do I return when no positive `k` works, or when the array is empty? I return 0.
- Are ratings whole numbers? I assume that they are, and I reject negative values.
- Must `k` be one of the ratings? I assume that it does not have to be. For `[9, 8, 10]` the answer is 3.

**Brute force:** Try every `k` from $n$ down to 0. For each one, scan the array and count the ratings that are at least `k`. Return the first `k` whose count is at least `k`. This takes $O(n^2)$ time and $O(1)$ extra space. No `k` above $n$ can work, because there are only $n$ instances.

**Optimal approach:** There are two good versions, and both are in `solution.py`.

1. **Sort first (`largest_threshold`):** Sort the ratings from highest to lowest. The number `k` works exactly when the `k`-th best rating is at least `k`. With 0-based positions, this test is `ordered[k - 1] >= k`. Moving right, the ratings never rise while the required value grows by 1. Once the test fails, it therefore fails at every later position. The scan stops at the first failure and returns the number of positions that passed.
2. **Count in buckets (`largest_threshold_fast`):** The answer is at most $n$, so a rating above $n$ behaves exactly like a rating of $n$. Clamp each rating to $n$ and count how many ratings have each value from 0 to $n$. Then walk `k` down from $n$ and keep a running total of the ratings that are at least `k`. The first `k` whose total reaches `k` is the answer.

The key insight is the clamp. For any $k \le n$, the test $r \ge k$ gives the same result as $\min(r, n) \ge k$. A table of $n + 1$ counters is therefore enough, even when ratings reach $10^9$.

Here is a dry run of the bucket version on `[4, 2, 7, 1, 4]`, where $n = 5$ and the 7 is clamped to 5.

| k | ratings equal to k after the clamp | total at least k | total >= k |
|---|---|---|---|
| 5 | 1 | 1 | no |
| 4 | 2 | 3 | no |
| 3 | 0 | 3 | yes, so return 3 |

**Why it is optimal:** Any correct algorithm for unsorted input must read all $n$ ratings on some inputs. Take the array in which every rating is $n$, so the answer is $n$. Suppose that an algorithm skips one rating. Changing that rating to 0 changes the answer to $n - 1$, but the algorithm sees the same values and gives the same output. It is wrong on one of the two arrays. Time $\Omega(n)$ is therefore necessary, and the bucket version matches it.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `largest_threshold` | $O(n \log n)$ | $O(n)$ for the sorted copy |
| `largest_threshold_fast` | $O(n)$ | $O(n)$ |
| `largest_threshold_sorted` | $O(\log n)$ | $O(1)$ |
| `LiveThreshold` | $O(1)$ expected amortized per call | $O(d)$, where $d$ is the largest number of distinct ratings present at one time |

**Variants:**

1. **Faster version:** This is the bucket version above. Its worst case is $O(n)$, because it does one pass over the ratings and one pass over the counters.
2. **Ratings already in order:** Use binary search on `k`. In ascending order, the `k` best ratings are the last `k` values, and the weakest of them sits at index $n - k$. The number `k` works exactly when `ratings[n - k] >= k`. If `k` works, then every smaller number works too, so the search is valid. The number of reads is also the smallest possible in the worst case. Consider only arrays whose values are 0 or $n$. Each read has two outcomes, and there are $n + 1$ possible answers, so at least $\lceil \log_2(n + 1) \rceil$ reads are needed.

**Follow-ups:**

1. **Live ratings:** Store a count for each rating, the current answer `k`, and the number of ratings that are at least `k`. Adding one rating raises each "at least" count by at most 1, so the answer rises by at most 1. To test `k + 1`, subtract the count of ratings equal to `k` from the stored number. Removing a rating is the mirror case, and the answer falls by at most 1. Each update looks at a fixed number of counters. `LiveThreshold` implements this. A rating change is one `remove` and one `add`. A count that reaches 0 is deleted, so its slot can be reused. Python does not shrink a dict on deletion, so the space follows the peak number of distinct ratings.
2. **Many machines:** First add up the machine sizes to get the global $n$. Each machine then clamps its ratings to $n$ and builds its own counts. A coordinator adds the counts and runs the same downward walk. A machine with $m$ ratings sends at most $\min(m, n + 1)$ nonzero counters, so many distinct ratings can still mean a lot of data. Binary search over `k` sends less. In each round the coordinator sends one `k`, and every machine replies with one count. This needs about $\log_2 n$ rounds.
3. **Very little memory:** Binary search on the answer between 0 and $n$. For each candidate `k`, scan the array and count the ratings that are at least `k`. This takes $O(n \log n)$ time and $O(1)$ extra space, and it does not change the array. If I may change the array, an in-place sort is another choice.
4. **Small rating scale:** The answer cannot exceed the highest rating, so it is at most 5. Five counters are enough, and the walk starts at $\min(n, 5)$. The time is still $O(n)$ for one pass, but the extra space is constant. This metric then says little about a large fleet, because it reaches 5 as soon as five instances have five stars. I would raise that point with the interviewer.
5. **Decimal ratings:** For a whole number `k`, the test $r \ge k$ gives the same result as $\lfloor r \rfloor \ge k$. The sort version works without a change to its logic. The bucket version rounds each rating down before it clamps. The bank's code rejects decimals, because its assumption is whole numbers.

**Pitfalls:**

- An off-by-one error is the main risk. Position `i` in the 0-based descending order must be compared with `i + 1`.
- The clamp is needed before indexing. Without it, a rating of $10^9$ is out of range or forces a huge table.
- A negative rating would silently index from the end of a Python list, so the code raises `ValueError` first.
- The count table needs $n + 1$ slots, because both 0 and $n$ are valid indices.
- Returning the rating at the last valid position is wrong. For `[9, 8, 10]` that gives 8, and the answer is 3.
- The binary search must round the middle up. Rounding down loops forever when `low` works and `high` is `low + 1`.

**How to say it in the interview:** The report places this problem in an online assessment, so there may be no one to talk to. This track is for a live round.

1. "I want the largest `k` such that at least `k` instances are rated `k` or higher. I will return 0 when nothing positive works, and I will accept ratings of 0 and ratings above `n`."
2. "The brute force checks every `k` with a full scan, and it costs $O(n^2)$."
3. "If I sort from highest to lowest, `k` works exactly when the `k`-th best rating is at least `k`. I scan until the first failure. That is $O(n \log n)$."
4. "The answer is at most `n`, so I can clamp every rating to `n` and count. Then I walk down from `n` with a running total. That is $O(n)$ time and space."
5. "I will trace `[4, 2, 7, 1, 4]`. The totals are 1 at 5, 3 at 4 and 3 at 3, so I return 3."
6. "I will also test all zeros, all large values, an empty array, and duplicates exactly at the threshold."
