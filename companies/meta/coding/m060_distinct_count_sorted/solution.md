# m060 solution: Count distinct values in a sorted array

**Clarifying questions:**

- Is the array sorted in non-decreasing order? I assume yes, and the code also accepts non-increasing order.
- Can the array be empty? I return 0.
- Do I know $K$ in advance? I assume no, so the method must stay correct and reasonably fast for every $K$.
- What is expensive here? I count reads of array positions, because a very long array may be on slow storage.

**Brute force:** Walk through the array and remember the previous value. Add one each time the current value differs from it. This takes $O(n)$ time and $O(1)$ memory. It is the right first answer, and `count_distinct` implements it.

**Optimal approach:** Equal values sit next to each other, so each value fills one block, which I call a run. If two positions hold the same value, every position between them holds it too. So I can jump over a run without reading its inside.

1. Stand on the first position of a run and add one to the count.
2. Look ahead with steps of 1, 2, 4 and so on, moving forward while the value stays the same.
3. The last jump lands on a different value or passes the end. Binary search between the last equal position and that point for the first position that differs.
4. That position starts the next run, so repeat from step 1 until the array ends.

The doubling steps make the cost depend on the length of the run. A plain binary search from the current position to the end of the array is also correct, but it costs about $\log_2 n$ reads for every run, even for a run of length 1.

**Why it is optimal:** The code uses $O(K + K \log(n/K))$ reads. For $K \ge 2$, no deterministic method can beat this in the worst case by more than a constant factor. The proof has two parts.

- **At least $K$ reads:** Suppose that a method never reads any position of one run. That whole run could hold the value of a neighboring run. The method would see the same data, but the right answer would be $K - 1$. So it must read every run at least once.
- **At least about $K \log_2(n/K)$ reads:** Cut the array into $K - 1$ blocks of length $m = \lfloor n/(K-1) \rfloor$, with $m \ge 2$, and give any leftover positions the last value. Block $j$ starts with some copies of $2j$ and ends with some copies of $2j + 2$, and the change can be at any of $m - 1$ places.
  - Suppose that a method stops while the last known $2j$ and the first known $2j + 2$ are not adjacent. An unread position between them could hold $2j + 1$, and the count would then be $K + 1$. So the method must find the exact place of every change.
  - A read in block $j$ tells nothing about the other blocks. An adversary can answer it so that at least half of the possible places remain. So each block needs at least $\log_2(m - 1)$ reads, and the total is at least $(K - 1)\log_2(m - 1)$.

The case $K = 1$ is special. Reading the first and last positions is enough when they are equal, and `count_distinct_large_alt` does exactly that. The jumping method still takes about $2\log_2 n$ reads there. I could add that end check in one line, but I left it out to keep the code short.

**Complexity:** Let the runs have lengths $r_1, \dots, r_K$, which add up to $n$. One run costs at most $2 + 2\log_2 r_i$ reads. The logarithm is concave, so the total is at most $2K + 2K\log_2(n/K)$. Since $\log_2 r \le r - 1$ for every whole number $r \ge 1$, the total is also at most $2n$.

| Function | Reads | Extra memory |
|---|---|---|
| `count_distinct` | $n$ | $O(1)$ |
| `count_distinct_large` | $O(K + K\log(n/K))$, at most $2n$ | $O(1)$ |
| `count_distinct_large_alt` | $O(K + K\log(n/K))$, at most $n$ | $O(K)$ |
| `distinct_runs` | same as `count_distinct_large` | $O(K)$ for the output |
| `count_distinct_in_pieces` | $O(K_i + K_i\log(n_i/K_i))$ for each non-empty piece $i$ | $O(1)$ |

For $n = 10^6$ and $K = 10$, the first formula gives at most about 352 reads.

**Variants:**

- **Few different values:** This is the optimal approach above.
- **A second method:** `count_distinct_large_alt` splits ranges in half and processes them level by level with a queue. The report describes a binary search with a breadth-first layer, so this is my corrected version of that idea.
  - If both ends of a range are equal, the whole range is constant and is dropped.
  - If the ends differ and the positions are adjacent, there is exactly one border between two values.
  - Otherwise read the middle and keep each half whose ends differ. The two halves share the middle position.
  - The answer is the number of borders plus one. At each level at most $K - 1$ ranges contain a border, and level $d$ has at most $2^d$ ranges. Adding the levels gives the bound in the table.
  - Each position is read at most once, because a range carries its end values with it.
- **Values with their counts:** `distinct_runs` uses the same jumps and stores the end minus the start of each run.

**Follow-ups:**

1. **Improve the scan when $K$ is much smaller than $n$:** Jump from the start of one run to the start of the next one. For one million elements and ten values, this takes a few hundred reads.
2. **Avoid counting a value twice:**
   - The problem appears when code splits the array and adds the distinct counts of both parts. In `[1, 2, 2, 3]` each half has two different values, so the sum is 4, but the right answer is 3. The value 2 lies on both sides of the split.
   - One fix subtracts one when the values on the two sides of the split are equal.
   - My second method counts borders. A border lies between two neighboring positions, so it belongs to exactly one half, and no correction is needed.
   - The jumping method counts a value only at the first position of its run, so it cannot count that value again.
3. **Consecutive pieces:** Each piece returns its count, its first value and its last value. Add the counts, and subtract one when the first value of a piece equals the last value of the previous non-empty piece. The pieces can be counted in parallel, because the merge needs only these three facts. A value that covers three pieces is counted three times and corrected twice.
4. **Almost every value is different:** The jumping method uses at most $2n$ reads, so it stays linear. A plain binary search for every run would take about $n \log_2 n$ reads. If I knew that $K$ is large, I would use the simple scan, because it reads memory in order and has little overhead.
5. **Unsorted array:** Put the values in a hash set. This takes $O(n)$ expected time and $O(K)$ memory. Every position must be read when the values may all be different, because a skipped position could repeat a value or hold a new one. If memory is too small for the set, an approximate counter such as HyperLogLog gives an estimate.

**Pitfalls:**

- Adding the counts of two halves without checking the value at the split counts that value twice.
- The last jump can pass the end of the array, so clip the search range to $n$. Clipping to $n - 1$ is also wrong, because the last run ends at $n$.
- The binary search must return the first different position. Returning the last equal position makes the outer loop count the same run again, and it may never finish.
- Using a value such as `None` or `-1` to mean "no previous value" can break when the array holds that value. The code checks the count first.
- Slicing the array copies it and loses the whole benefit.
- Checking that the array is sorted reads all $n$ positions, so state sorted order as an assumption.

**How to say it in the interview:**

1. "I will confirm that the array is sorted, that an empty array gives 0, and that I do not know $K$."
2. "The simple answer is one scan that counts value changes. It takes linear time and constant memory."
3. "When $K$ is small, most reads fall inside long runs. Equal ends mean that everything between them is equal, so I can skip the inside."
4. "From the start of each run I double my step until the value changes, and then I binary search for the exact border. The total is about $K \log(n/K)$ reads, and it stays linear when all values are different."
5. "I count a value only at the first position of its run, so a value is never counted twice. I will trace `[1, 2, 2, 2, 2, 2, 3]`, where 2 covers the middle."
6. "I will test an empty array, one element, one constant run, and a single different value at each end."

The candidate in the report sent another method and test cases by email after the round. The feedback still called this coding round a weak signal, although the candidate passed the whole loop. I would therefore trace the case with a value on the split before the interviewer asks about it.
