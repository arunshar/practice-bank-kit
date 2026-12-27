# l028 solution: Count distinct values in a huge sorted array

**Clarifying questions:**

- Is the array sorted for certain? I rely on it and do not check it, because a check would read every entry.
- Can I read any index in constant time? The answer decides whether jumping around is cheap.
- How large is $k$ next to $n$? The source says hundreds against billions.
- Can the array be empty? I return 0 in that case.
- When are two entries the same value? I use `==`, and I exclude NaN because it differs from itself.

**Brute force:** Scan the array once. Start the count at 1 and add 1 each time an entry differs from the one before it. This takes $O(n)$ time and $O(1)$ extra space. It is correct, but it reads billions of entries and most of them repeat the last value.

**Optimal approach:** Jump from one run to the next. A run is a block of equal neighbors.

1. Stand on the first entry of a run and add 1 to the count.
2. Binary search to the right for the first index whose entry differs from the current value.
3. Move to that index. It is the first entry of the next run. When it equals $n$, stop.

The key insight is that the answer is the number of runs, so the entries inside a run carry no news. In a sorted array, the test "is this entry equal to the current value?" gives yes for the rest of the run and then no for everything after it. Binary search finds the point where a yes changes to a no.

Here is a dry run on `[1, 1, 2, 2, 2, 5]`.

| Run starts at | Value | Count | First index that differs |
| --- | --- | --- | --- |
| 0 | 1 | 1 | 2 |
| 2 | 2 | 2 | 5 |
| 5 | 5 | 3 | 6, which equals $n$, so stop |

**Why it is optimal:** Here is a lower bound on the number of reads, for sorted integer arrays. Let $m = k - 1$ with $m \ge 1$, and let $b = \lfloor n / m \rfloor$ with $b \ge 3$.

- Cut the array into $m$ blocks of $b$ entries. Block $i$ starts with the value $2i$ and ends with $2i + 2$, and it switches somewhere inside. Leftover entries at the end repeat the last value. The array has $k$ distinct values.
- Each block has $b - 1$ possible switch points. A read tells us about one block only, and it says "before the switch" or "after the switch". An opponent can answer so that at least half of the switch points of that block remain possible.
- Suppose that the algorithm stops while a block still has two possible switch points. Then an unread entry sits between the last known $2i$ and the first known $2i + 2$. That entry could hold $2i + 1$, which makes the count $k + 1$. The algorithm cannot tell the two arrays apart, so it is wrong on one of them.
- Every block therefore needs at least $\log_2(b - 1)$ reads, and the total is at least $(k - 1)\log_2(b - 1)$. This is $\Omega(k \log(n/k))$ when $n$ is at least a few times $k$.

Plain run jumping costs $O(k \log n)$. This matches the bound up to a constant factor when $k$ is much smaller than $n$, for example when $k \le \sqrt{n}$. Then $\log(n/k)$ is at least half of $\log n$. Variant 2 matches the bound for larger $k$ too.

**Complexity:**

| Function | Time | Extra space | Cost when all entries differ |
| --- | --- | --- | --- |
| Full scan | $O(n)$ | $O(1)$ | $O(n)$ |
| `count_distinct` | $O(k \log n)$ | $O(1)$ | $O(n \log n)$ |
| `count_distinct_in_range` on the whole array | $O(k + k \log(n/k))$ | $O(\log n)$ for the call stack | $O(n)$ |
| `count_distinct_any_k` | $O(k + k \log(n/k))$ | $O(1)$ | $O(n)$ |
| `value_counts` | $O(k + k \log(n/k))$ | $O(k)$ for the output | $O(n)$ |

I counted the reads for $n = 2 \times 10^9$ and $k = 300$ with runs of equal length. `count_distinct` read 9,155 entries, `count_distinct_in_range` read 13,210, and `count_distinct_any_k` read 14,098.

**Variants:**

1. **Inclusive range with a recursive form:** `count_distinct_in_range` follows the source's function.
   - An empty range gives 0. A range with equal end values gives 1, and this includes a single entry.
   - Otherwise it splits at `middle = (low + high) // 2`, adds the counts of the two halves, and subtracts 1 when the entries at `middle` and `middle + 1` are equal.
   - My version passes the two end values down the calls, so it does not read an entry again. The source's version reads them again, which changes only the constant.
   - The cost has a neat bound. A range is split only when its end values differ, so a run boundary lies inside it. Ranges on the same level do not overlap, so at most $k - 1$ of them are split on each level. Level $j$ also has at most $2^j$ ranges. Adding up the levels gives $O(k + k \log(n/k))$.
   - The range halves on each level, so the depth is about 31 for two billion entries. Python's recursion limit of 1000 is not a concern.
2. **Any number of distinct values:** `count_distinct_any_k` changes only the search for the end of a run.
   - It probes 1, 2, 4, 8 and so on places after the start of the run, until a probe leaves the run or the array. Then it does a binary search between the last two probes. This is called galloping or exponential search.
   - A run of length 1 costs 2 reads. A run of length $r \ge 2$ costs at most $2\lceil \log_2 r \rceil + 1$ reads. Both are at most $2r$, so the total is at most $2n$ reads. This is inside the limit of $3n$.
   - The run lengths add up to $n$. The logarithm is concave, so the sum of $\log r$ is largest when all runs are equally long. That gives $O(k + k \log(n/k))$.
3. **Count of each value:** `value_counts` uses the same jumps. The length of a run is the next start minus the current start.

**Follow-ups:**

1. **Why may the function stop at equal end values?** "The array is sorted, so every entry in the range lies between the two end values. When the ends are equal, every entry must equal them too. The range holds one value, and I can return 1 without reading the inside. This fails on an unsorted array such as `[1, 2, 1]`."
2. **Why is a value on both sides of the middle counted once?** "The left half counts it and the right half counts it, but it is one value. Equal values are neighbors, so a shared value must be the last entry of the left half and the first entry of the right half. I compare those two entries and subtract 1 when they are equal. At most one value can cross a given split, so subtracting 1 is enough."
3. **Why does the recursive form take $O(n)$ time when all entries differ?** "No range with two or more entries has equal ends, so nothing is pruned. The recursion reaches all $n$ single entries and makes $n - 1$ splits with constant work each. That is $O(n)$. Plain run jumping is worse here. It does a full binary search for every entry, so it costs $O(n \log n)$. If I cannot trust that $k$ is small, I use galloping."
4. **When is $O(k \log n)$ much better than a scan?** "Each run costs at most about $\log_2 n + 2$ reads. The method reads less than a scan when $k(\log_2 n + 2) < n$. For $n = 2 \times 10^9$ that means $k$ below about 60 million. For $k = 300$ it is under 10,000 reads against 2 billion. On real hardware the scan reads memory in order, which is much faster per entry than random jumps. The true crossover therefore comes at a smaller $k$, and I would measure it."
5. **How do you combine sorted pieces from many machines?** "It depends on how the pieces were made. If they are consecutive parts of one sorted array, each machine returns its count, its first value and its last value. I add the counts and subtract 1 for each pair of neighboring nonempty pieces where the last value equals the next first value. If the pieces are sorted separately and their values overlap, this rule is wrong. Then each machine sends its distinct values, which are only hundreds, and I take the size of their union."
6. **What changes on disk?** "The cost is now the number of pages fetched. The last steps of a binary search often fall inside one page, so I would search the loaded page before I fetch another one. A sparse index with the first value of each page makes the search cheaper still. When a page usually holds several distinct values, I read the pages in order."
7. **What if the array is not sorted?** "Then no entry can be skipped, because any unread entry could hold a new value. I scan once with a hash set, which takes $O(n)$ expected time and $O(k)$ space. If $k$ is too large for memory and an estimate is fine, I use HyperLogLog. Sorting first would cost $O(n \log n)$, so I would not do it for this question alone."

**Pitfalls:**

- The last run has no next value. The search range must therefore include $n$ as a possible answer, and the code must never read index $n$.
- Add 1 when a run starts. If you add 1 only when a boundary is found, the last run is missed.
- Move `low` to `middle + 1` after an equal entry. Setting it to `middle` can loop forever.
- Do not slice the array in the recursion. A slice copies its entries, so the first two slices alone cost $O(n)$.
- Python's `bisect_right(values, current, start)` does the same search. Say that you know it, and be ready to write it by hand.
- In a language with 32-bit integers, `low + high` can overflow for an $n$ in the billions. Use 64-bit indices, or `low + (high - low) / 2`.
- Do not claim that the recursive form is sublinear in general. It is $O(n)$ when all entries differ.

**How to say it in the interview:**

1. "A scan is $O(n)$ and easy, but it ignores that there are only a few hundred values. I want a cost that depends on $k$."
2. "The answer is the number of runs. From the start of a run, I binary search for the first entry that differs and jump there."
3. "That is at most $k$ searches of $O(\log n)$ each. For two billion entries and 300 values it is under 10,000 reads."
4. Write the code, and then dry run `[1, 1, 2, 2, 2, 5]` by hand. Point out that the last search returns $n$ and ends the loop.
5. "There is also a divide and conquer form. It stops when both ends are equal, and it subtracts 1 when a value crosses the middle. It degrades to $O(n)$ when all entries differ."
6. "If $k$ might be large, I replace the binary search with galloping. The cost becomes $O(k + k \log(n/k))$, and it never reads more than $2n$ entries."
