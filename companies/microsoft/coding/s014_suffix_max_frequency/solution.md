# s014 solution: Count of the maximum value in each queried suffix

Let $n$ be the length of `nums` and $q$ the length of `query`.

**Clarifying questions:**

- What should an invalid position do? It could be rejected, ignored, or answered with a special value. I reject it with `ValueError` unless told otherwise.
- Can `nums` be empty? If it is, every position is invalid.
- Can queries repeat or come out of order? I assume that they can, and the answers keep the order of `query`.
- Are all queries known up front, and does `nums` stay fixed? The base solution assumes that `nums` is fixed.

**Brute force:** For each query, scan `nums[idx:]`, find the maximum and count it. This takes $O(nq)$ time and $O(1)$ extra space besides the output. Overlapping suffixes are scanned again and again.

**Optimal approach:** The suffix at $i$ is the value `nums[i]` followed by the suffix at $i+1$. So the answer for $i$ needs only `nums[i]` and two facts about the suffix at $i+1$: its maximum and the count of that maximum. Scan from right to left and keep those two facts. There are three cases.

1. The new value is larger than the maximum. It becomes the maximum, and the count goes back to 1.
2. The new value equals the maximum. The count goes up by 1.
3. The new value is smaller. Nothing changes.

After each step, store the count in `counts[i]`. The table `counts` holds, for each position $i$, the number of times that the maximum of `nums[i:]` occurs in `nums[i:]`. Each query is then one lookup.

The source example runs like this.

| i | nums[i] | maximum | count stored |
|---|---|---|---|
| 4 | 7 | 7 | 1 |
| 3 | 2 | 7 | 1 |
| 2 | 7 | 7 | 2 |
| 1 | 5 | 7 | 2 |
| 0 | 7 | 7 | 3 |

**Why it is optimal:** Take $n \ge 2$ and a query at position 0. Suppose that an algorithm skips one value. Let $M$ be the maximum of the values that it read, and let $c$ be the count of $M$ among them. If the skipped value is $M-1$, the answer is $c$. If it is $M$, the answer is $c+1$. The algorithm cannot tell these inputs apart, so it must read all $n$ values. It must also write $q$ answers. The worst case therefore needs $\Omega(n+q)$ time, and the scan matches that.

**Complexity:** The scan takes $O(n)$ time and $O(n)$ space. Each query takes $O(1)$ time, so the total is $O(n+q)$ time.

**Variants:**

1. **Invalid positions:** The same table serves all three rules, and only the branch for a bad position differs. Skipping breaks the match between `query[k]` and `answers[k]`, so I prefer an error or a special value. The value `-1` is safe because a real count is at least 1.
2. **The list grows:** One append can change the answer of every earlier suffix, so the table no longer works. A later, larger value hides every smaller value before it, for every suffix that contains both. Keep only the positions that are not hidden. Their values never increase from left to right. An append removes strictly smaller values from the end and then adds itself. For a query, binary search finds the first kept position at or after `idx`, and that position holds the maximum. A second binary search finds the end of the run of equal values. Appends cost $O(1)$ amortized, because each value is added once and removed at most once. A query costs $O(\log n)$.
3. **Any range, with changes:** Use a segment tree whose nodes store the pair (maximum, count). Two neighboring parts merge easily. The larger maximum wins, and equal maxima add their counts. Building takes $O(n)$, and a query or an update takes $O(\log n)$. The usual sparse table answer for range maximum uses two overlapping blocks. That works for the maximum, but it would count some positions twice here.

**Follow-ups:**

1. **Cost before and during queries:** The work before the first query is $O(n)$ time and $O(n)$ space. Each query is $O(1)$.
2. **Comparison with a fresh scan:** A fresh scan costs $O(nq)$ in the worst case. With $n = q = 10^5$, that is up to about $5 \times 10^9$ value reads for queries spread evenly over the list. The table needs about $2 \times 10^5$ steps. For a single query, one direct scan is just as good and needs no table.
3. **Test cases:** I would test strictly increasing, strictly decreasing, all equal, all negative, and repeated maxima. I would add repeated and unsorted queries, a single value, empty inputs, and the positions $-1$, $n-1$ and $n$. A random test against the brute force covers the rest.
4. **Less memory:** If all queries are known, sort the query numbers by position in descending order. Run the same scan, and fill in each answer when the scan reaches its position. This uses $O(q)$ extra space and $O(n + q \log q)$ time, and the scan can stop at the smallest position.
5. **Maximum value and positions:** Store the maximum next to the count for each position. For the positions, also keep a list of indices for each value, in ascending order. The occurrences for `idx` are the last `counts[idx]` entries of the list for that maximum. They are the last ones because the suffix runs to the end of `nums`. Returning them costs time in proportion to their number.

**Pitfalls:**

- Starting the maximum at 0 or $-1$ gives wrong answers for negative values. Start from the last value, or use a count of 0 to mean "nothing seen yet".
- A count must go back to 1 for a new maximum, and not to 0.
- In Python, a position of $-1$ silently reads the last entry of the table. Check the bounds first.
- Counting the global maximum is wrong, because a later suffix may not contain it. In `[9, 1, 1]`, the suffix at 1 has maximum 1 and count 2.
- In the growing variant, removing equal values from the kept list loses the count.

**How to say it in the interview:**

1. "I will restate the task. For each position, I take the rest of the list, find its maximum, and count how often it occurs. What should I do with an invalid position?"
2. "The direct way scans the suffix for each query, which is $O(nq)$. Neighboring suffixes overlap almost completely, so most of that work repeats."
3. "A suffix is one value plus the next suffix. If I go from right to left, I only need the current maximum and its count."
4. "A larger value resets the count to 1, an equal value adds 1, and a smaller value changes nothing. I store the count at each position."
5. "I will trace your example from the right: 1, 1, 2, 2, 3. Read from the left, that is 3, 2, 2, 1, 1, which matches."
6. "Preparation is $O(n)$ time and space, and each query is $O(1)$. I would test negative values, all equal values, and positions $-1$ and $n$."
