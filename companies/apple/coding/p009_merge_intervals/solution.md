# p009 solution: Merge overlapping intervals

**Clarifying questions:**

- Does a shared endpoint count as an overlap? The source says yes.
- Do `[1, 2]` and `[3, 4]` join because 2 and 3 are neighboring integers? The source says no.
- Is the input sorted, and may I change it? I assume that it is unsorted, and I leave it unchanged.
- Can the list be empty, and can a start be larger than its end? The limits rule out both. I return an empty list for the first and raise `ValueError` for the second.
- Does the output order matter? The source accepts any order.

**Brute force:** Look for any two intervals that overlap, replace them with their combined span, and repeat until no pair overlaps. One search checks $O(n^2)$ pairs, and each merge removes one interval, so there are at most $n - 1$ merges. A version that restarts the search after each merge takes $O(n^3)$ time. A graph version is better. It links every overlapping pair and spans each connected group, which takes $O(n^2)$ time. The tests use the graph version as the independent check.

**Optimal approach:** Sort the intervals by start and walk through them once. Keep a list of finished blocks, where the last block is still open.

- If the next start is at most the end of the last block, the two overlap. Set the block's end to the larger of the two ends.
- Otherwise, open a new block with this interval.

The key insight is that sorting makes one comparison enough. Suppose the next start is larger than the end of the last block. Every later start is at least as large, so nothing that comes later can reach that block. The block is final. Earlier blocks ended before the last block started, so they cannot overlap the new interval either.

For `[[1, 3], [1, 5], [6, 7]]`, the walk opens `[1, 3]`, extends it to `[1, 5]`, sees that 6 is larger than 5, and opens `[6, 7]`.

**Why it is optimal:** Sorting costs $O(n \log n)$. In the comparison model (more exactly, the algebraic decision tree model), no algorithm for general numbers has a better worst case. The argument is a reduction from element uniqueness, which asks whether $n$ numbers are all different and has a known $\Omega(n \log n)$ lower bound in that model. Turn each number $x$ into the interval $[x, x]$ and merge. The numbers are all different exactly when the output has $n$ intervals. A faster merge would therefore give a faster uniqueness test, which contradicts the bound. The bound does not cover small integers used as list indices, and Variant 1 uses that fact.

**Complexity:** The time is $O(n \log n)$ for the sort plus $O(n)$ for the walk. The extra space is $O(n)$ for the sorted copy and the output. With $n \le 1000$, this is far below any time limit.

**Variants:**

1. **Small known range:** `merge_intervals_in_range` stores, for each start value, the largest end that begins there. It then reads the starts in order from 0 to `max_value` and applies the same merge rule. With $U$ as `max_value`, the time is $O(n + U)$ and the extra space is $O(U)$. It beats sorting when $n$ is large compared with $U$. With the source limits, both are at most 1000, so I would write the sort first and mention this one.
2. **Allowed gap:** `merge_with_gap` changes one test. It joins when `start - last_end <= max_gap`. A gap of 0 gives the base rule. A gap of 1 is the right setting when each interval is a set of whole numbers, such as page numbers, and `[1, 2]` with `[3, 4]` should become `[1, 4]`.
3. **End not included:** `merge_half_open` uses `<` in place of `<=`, and it skips empty intervals. The skip is needed, because an empty interval would otherwise appear in the output as a block with no points.
4. **Sorted stream:** `merge_sorted_stream` keeps one open block and yields it when a later start passes its end. The time is $O(1)$ per interval and the extra space is $O(1)$. The last block comes out only when the stream ends, because a later interval could still extend it.

**Follow-ups:**

1. **Cost and improvement:** The sort dominates at $O(n \log n)$. The walk alone is $O(n)$, so sorted input needs only $O(n)$. Small integer endpoints allow $O(n + U)$. For general numbers, the lower bound above says that the worst case cannot be better.
2. **Less memory:** If I may change the input, I sort it in place and write the finished blocks over the front of the same list with a write index. Then I cut off the rest. The walk needs $O(1)$ extra space. Python's `list.sort` can still use $O(n)$ temporary space, so a strict limit would need a heap sort.
3. **Arrivals in any order:** I keep the merged blocks in a structure ordered by start. For a new interval, I find the first block whose end is at least the new start. I absorb blocks while their start is at most the new end, and then I insert the combined block. A balanced tree finds the place in $O(\log n)$ time. Each absorbed block is deleted once, so a sequence of $n$ insertions costs $O(n \log n)$ in total. A sorted Python list with `bisect` is simpler, but each insertion can shift $O(n)$ entries. Question p035 covers one such insertion.
4. **Too large for memory, or many machines:** On one machine, I sort by start with an external merge sort and pass the sorted file through the stream version. On many machines, each worker merges its own part first, which can shrink the data a lot. Workers may hold overlapping ranges after that step, so one more pass is needed. I can partition the partial results by start range, sort and merge inside each partition, and then walk over the partitions in order. A long block can cover several partitions, so this last walk must carry the largest end so far.
5. **JavaScript:** The algorithm is the same, but the sort needs a comparison function. The default `sort()` compares values as strings. It would place `[10, 11]` before `[2, 3]`. I also copy each pair so that the caller's data does not change. This code was run with Node on the two source examples, a two-digit case and an input-safety check.

   ```js
   function mergeIntervals(intervals) {
     const sorted = [...intervals].sort((a, b) => a[0] - b[0]);
     const merged = [];
     for (const [start, end] of sorted) {
       const last = merged[merged.length - 1];
       if (last && start <= last[1]) {
         last[1] = Math.max(last[1], end);
       } else {
         merged.push([start, end]); // a new pair, so the input is safe
       }
     }
     return merged;
   }
   ```

6. **Testing:** I test the touching case, neighboring integers, an interval inside another, equal starts, single points, unsorted input and an empty list. I add bad input and a check that the input is unchanged. Then I compare random small inputs with the brute force. Small value ranges matter there, because they create many ties.

**Pitfalls:**

- Setting the block's end to the new end without `max` shrinks the block when the new interval lies inside it. `[[1, 10], [2, 3]]` shows the bug.
- Using `<` in the base problem leaves `[1, 2]` and `[2, 3]` apart.
- Marking each covered integer in an array joins `[1, 2]` and `[3, 4]` by mistake, because the array cannot show the empty space between 2 and 3.
- Appending the caller's own pair to the output and then editing its end changes the input.
- A negative start in the small-range version would silently use the end of the Python list, so the code checks the range first.
- Forgetting the last open block is a common error in the stream version.

**How to say it in the interview:**

1. "I will treat a shared endpoint as an overlap, and I will keep `[1, 2]` and `[3, 4]` apart. Is that right?"
2. "The simple way compares every pair, which takes quadratic time or worse."
3. "If I sort by start, I only need to compare each interval with the last merged block. Once a start passes that block's end, no later interval can reach it."
4. Write the loop, and say aloud why the end needs `max`.
5. Trace `[[1, 3], [1, 5], [6, 7]]` by hand, then run a contained interval and a touching pair.
6. "The time is n log n for the sort, and the space is linear. If the values are small integers, I can replace the sort with an array." Then stop, because a frontend round has more topics to cover.
