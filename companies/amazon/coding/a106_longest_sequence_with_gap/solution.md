# a106: solution

The source page gives the task, the tags array, sorting and greedy, some notes and some preparation advice. It has no worked examples to check. Its note on sorting the distinct values matches the approach below. Follow-ups 1 to 4 come from its preparation advice, and follow-ups 5 to 10 are mine.

**Clarifying questions:**

- Does the order of the input matter, or may I pick values from anywhere? I assume that order does not matter, as in LeetCode 128.
- Does a repeated value count once or every time? I assume once.
- Is a difference of exactly $k$ allowed? The phrase "at most" says yes.
- Is $k$ always positive? The source says so. I also accept zero and reject negative values.
- Do you want the length or the values?
- Is $O(n \log n)$ fine, or do you want linear time?

**Brute force:** Treat each distinct value as a node, and link two nodes when they differ by at most $k$. The answer is the size of the largest connected group. Comparing all pairs costs $O(n^2)$ time.

**Optimal approach:** Sort the distinct values and scan them once. Keep the length of the current run. If the step from the previous value is at most $k$, the run grows by one. If the step is larger, a new run starts at length 1. The answer is the longest run.

The key insight is that a step larger than $k$ between two sorted neighbors is a wall that no row can cross. Suppose that $a < b$ are neighbors in sorted order and $b - a > k$. A row with values on both sides must at some point move from a value $\le a$ to a value $\ge b$, or back. That move covers at least $b - a > k$, so the rule forbids it. Every row therefore stays inside one run. The whole run is itself a valid row in sorted order, so taking all of it is best.

**Trace:** For `[10, 4, 20, 1, 3, 12]` and $k = 2$, the sorted values are `1, 3, 4, 10, 12, 20`. The steps are `2, 1, 6, 2, 8`. The steps `6` and `8` break the list into runs of length 3, 2 and 1, so the answer is 3.

**Why it is optimal:** The argument above proves that the scan returns the right number. The sort is the only part that costs more than linear time.

- Any correct algorithm needs $\Omega(n)$ time when $k \ge 1$. Take the input $0, 1, \dots, n-1$, whose answer is $n$. If an algorithm skips one element, that element could be a far-away value, and the answer would then be at most $n - 1$. The algorithm cannot tell the two inputs apart.
- Sorting is above that bound by a $\log n$ factor. Follow-up 5 removes the factor with hashing, so its expected $O(n)$ time is optimal up to a constant.
- Hashing matters for variant 1. With $k = 0$, the answer to variant 1 is 1 exactly when all elements are distinct. That is the element distinctness problem, which has a known $\Omega(n \log n)$ lower bound for real inputs in the algebraic decision tree model. In that model, sorting is optimal for variant 1.

**Complexity:** The time is $O(n \log n)$ on average, because the set uses hashing. The space is $O(n)$ for the set and the sorted copy.

| Function | Time | Space |
|---|---|---|
| `longest_sequence` | $O(n \log n)$ | $O(n)$ |
| `longest_sequence_with_repeats` | $O(n \log n)$ | $O(n)$ |
| `longest_sequence_values` | $O(n \log n)$ | $O(n)$ |
| `longest_ordered_subsequence` | $O(n \log n)$ | $O(n)$ |
| `longest_sequence_faster` | $O(n)$ expected | $O(n)$ |
| `longest_for_each_k` with $q$ queries | $O(n \log n + q \log q)$ | $O(n + q)$ |
| `SequenceTracker.add` | $O(\log n)$ amortized, in expectation | $O(n)$ in total |

**Variants:**

1. **Repeated values count:** Sort the list without removing repeats. Two equal values differ by $0 \le k$, so they always join, and the same scan works.
2. **Return the row:** Store the start of the current run and the best range so far. Replace the best range only when the new one is strictly longer, so a tie keeps the smallest first value.
3. **Keep the input order:** The wall argument no longer gives the answer, because a run may appear in a bad order. Let $f(i)$ be the longest pick that ends at position $i$. Then $f(i) = 1 + \max f(j)$ over earlier $j$ with $|nums[j] - nums[i]| \le k$, and the maximum is 0 when there is no such $j$. The direct version costs $O(n^2)$. A segment tree over the sorted distinct values stores the best $f$ for each value, so each step becomes one range maximum and one update.

**Follow-ups:**

1. **One-minute proof:** "Take any valid row and list its values in sorted order as a set. Suppose two neighbors in that sorted list differ by more than $k$. The row uses values on both sides, so at some point it steps across that space. That step is larger than $k$, which is not allowed. So the sorted form of a valid row is also valid. I may therefore search only sorted rows. Adding a value that lies inside a row never widens a step, so the best row is a whole run of the sorted distinct values."
2. **A list of $10^5$ values:** Sorting takes about $n \log_2 n \approx 1.7 \times 10^6$ comparisons, and the scan takes $10^5$ steps. That is small for one call, even in Python. The set and the sorted copy hold up to $10^5$ entries each. Comparing all pairs would need about $5 \times 10^9$ checks, which is too slow.
3. **The start test from LeetCode 128:** It cannot be reused without change. A value `v` starts a run only when no value lies in the range from `v - k` to `v - 1`. Checking each of those integers costs up to $k$ lookups, and walking forward has the same cost. The total can reach $O(nk)$. Sorting is the simpler answer. Follow-up 5 shows how to keep expected linear time.
4. **The case $k = 1$:** The function must return the LeetCode 128 answer. I first run it on `[100, 4, 200, 1, 3, 2]`, where the answer is 4. This checks the run logic before I test larger values of $k$. It does not test the boundary for larger gaps, so I also test a step of exactly $k$ and a step of $k + 1$.
5. **Expected linear time:** The LeetCode 128 trick looks up `v + 1` in a set. Looking up `v + 1` to `v + k` would cost $O(nk)$. Buckets remove the factor $k$.
   - Put each value `v` in bucket `v // (k + 1)`. Two integers in the same bucket differ by at most $k$, so a bucket is always inside one run.
   - Values in buckets $b$ and $b + 2$ differ by at least $k + 2$, so an empty bucket always breaks a run.
   - Buckets $b$ and $b + 1$ join exactly when the smallest value of $b + 1$ minus the largest value of $b$ is at most $k$. Each bucket therefore needs only its minimum, maximum and count.
   - Start a walk only at a bucket that does not join its left neighbor. Each bucket is then added to one total, so the work is linear.
   - With $k = 1$, this gives an expected linear-time solution to LeetCode 128. In practice, sorting may still be faster for normal input sizes, so I would measure before choosing.
6. **Many values of k:** Sort the distinct values once, and sort the steps between neighbors by size. Handle the queries from the smallest $k$ to the largest. As $k$ grows, more steps open, and each open step joins two runs. A run is stored only at its two ends, so a join is $O(1)$. If the queries arrive one at a time, build the table of (step size, best length) once and binary search it, which costs $O(\log n)$ for each query.
7. **Values arrive one at a time:** Keep the same buckets, and add union-find over them. A new value can only lower a minimum, raise a maximum or create a bucket. Runs therefore merge and never split, and that is the case that union-find supports. Each new value checks only its two neighbor buckets. The code joins the smaller group to the larger one, and it shortens paths during each lookup.
8. **Deletions too:** Union-find cannot split a group. Keep the values in a balanced search tree. Each node stores the smallest value, the largest value, the count, the longest run at its left edge, the longest run at its right edge and the best run inside. A parent combines its children and its own value in $O(1)$. Insert and delete then cost $O(\log n)$, and the root holds the answer. I did not code this one.
9. **More data than one machine holds:** Partition by value range, so that each machine owns one interval of values. Each machine removes repeats, sorts and scans. It returns its smallest value, its largest value, its count, its first-run length, its last-run length and its best run. A coordinator combines these summaries from left to right, and it joins two edge runs when the step between them is at most $k$. If one run covers a whole machine, its first run and last run are the same run, so the combine step needs a special case. Sample the data first to choose balanced ranges.
10. **Floating-point values:** The sorting method still works, but rounding can break a step of exactly $k$. In Python, `0.8 - 0.7` is slightly more than `0.1`, so the scan would split those two values when $k = 0.1$. Ask for a tolerance, or store scaled integers such as cents. The bucket method relies on integers with its width $k + 1$, so I would use sorting here. Reject NaN, because it breaks the sort order.

**Pitfalls:**

- Forgetting to remove repeats overcounts the base problem. If repeats must stay in the list, skip equal neighbors without resetting the run.
- Updating the best length only when a run breaks loses the last run.
- Using `< k` in place of `<= k` fails on `[-3, 0, 3]` with $k = 3$.
- A bucket width of `k` divides by zero when $k = 0$. A width of `k + 2` puts values that differ by $k + 1$ in one bucket and joins them wrongly. The width `k + 1` works for every integer $k \ge 0$.
- Joining neighbor buckets without checking the real step gives wrong answers. With $k = 2$, the values `0` and `5` sit in buckets 0 and 1, but they differ by 5.
- Integer division in Java and C++ rounds toward zero, so negative values need a floor division there. The difference of two 32-bit values also needs a 64-bit type.

**Practice drill from the source:** Solve LeetCode 128 again from a blank file with the hash-based linear method. Then change it into the sort and scan version, and estimate its running time for $10^5$ values.

**How to say it in the interview:**

1. "I will confirm two points first. Positions do not matter, and a repeated value counts once. Is that right?"
2. "The direct method links every pair within $k$ and finds the largest group. That is quadratic."
3. "After sorting, a step larger than $k$ is a wall, because any row that crosses it needs a move larger than $k$. So the answer is the longest run between walls."
4. "I will remove repeats, sort, and scan with a current length and a best length. That is $O(n \log n)$ time and $O(n)$ space."
5. "Let me trace `[10, 4, 20, 1, 3, 12]` with $k = 2$. The steps are 2, 1, 6, 2 and 8, so the runs have lengths 3, 2 and 1, and I return 3. I will also check an empty list and a step of exactly $k$."
6. "If you want linear time, I can group values into buckets of width $k + 1$ and compare only neighbor buckets."
