# g072: Union of sorted interval lists (solution)

**Clarifying questions:**

- Are the intervals closed or half-open? Should [1, 2] and [2, 3] merge into [1, 3]?
- Is each input list really sorted by start and free of internal overlaps, or should I check that?
- Can a list be empty, and can an interval be a single point with start equal to end?
- Should the output be a new list, or may I write into one of the inputs?
- How large are the inputs? Do they fit in memory, and could there be more than two lists?

**Brute force:** Concatenate both lists, sort by start, and run the classic merge scan. That costs $O((n+m)\log(n+m))$ time and $O(n+m)$ space. A cruder version marks every covered integer point in an array and reads off the runs. That costs time proportional to the coordinate range, which can be huge.

**Optimal approach:** Both lists are already sorted, so the sort is wasted work. Walk the two lists with two pointers, as in the merge step of merge sort. At each step, pick the interval with the smaller start. If its start is at most the end of the last output interval, extend that end to the larger of the two ends. Otherwise, append the interval as a new output entry. When one list runs out, keep draining the other one through the same rule.

The key insight is that the two-pointer walk produces intervals in nondecreasing order of start. That is the only property the merge scan needs. The invariant is simple: every interval consumed so far is covered by the output, and the output intervals are disjoint and sorted. A new interval can only touch the last output interval, because every earlier output interval ends before the last one starts.

**Why it is optimal:** Every input interval can change the answer, so any correct algorithm must read all $n+m$ intervals. That gives a lower bound of $\Omega(n+m)$ time, and the two-pointer walk matches it. The extra space is $O(1)$ beyond the output, and the output itself can hold up to $n+m$ intervals.

**Complexity:** Time is $O(n+m)$. Extra space is $O(1)$, plus $O(n+m)$ for the output.

**Variants:**

- **K sorted lists:** Put the first interval of each list into a min-heap keyed by start. Pop the smallest, feed it to the same merge rule, and push the next interval from that list. Time is $O(N \log K)$ for $N$ total intervals, and the heap holds at most $K$ entries. This is `union_k` in `solution.py`. Pairwise merging in a balanced tree also reaches $O(N \log K)$, but it allocates intermediate lists.
- **Streaming input:** Treat each list as an iterator and keep only its current interval in the heap. Hold one pending output interval. When a popped interval does not overlap the pending one, the pending interval is final, because every later start is at least as large. Yield it at that point. Working memory is $O(K)$. This is `union_stream`, which is a generator, so the output is a stream too.
- **Lists that overlap internally or arrive unsorted:** Sort all intervals by start and run the same merge scan. Time is $O(N \log N)$. This is `merge_unsorted`. The heap variants still work when each list is sorted but has internal overlaps, because they only need the global order of starts.

**Follow-ups:**

1. **Endpoint rules:** With closed intervals the merge test is `start <= last_end`, so touching intervals merge. With half-open intervals the test is `start < last_end`, so [1, 3) and [3, 5) stay as two pieces. Both outputs describe the same set of points. The code exposes a `closed` flag and defaults to closed. If the caller wants contiguous half-open runs joined, switch the test back to `<=`.
2. **Invariant:** Every interval before the pointers is already absorbed into a sorted, disjoint output prefix. The last output interval is the only one a new interval can touch. That holds because input starts arrive in nondecreasing order.
3. **K lists:** Use the min-heap described above. State the cost as $O(N \log K)$ time and $O(K)$ heap space. Mention that $K = 2$ reduces to the two-pointer walk with no heap at all.
4. **Out of memory data:** Read each list as a stream from disk, keep one buffered interval per list, and write each finished output interval as soon as it is final. Memory is $O(K)$ plus I/O buffers. If $K$ itself is too large for one heap, merge in passes of a fixed fan-out, as external merge sort does.
5. **Internal overlaps:** The two-pointer walk is still correct as long as each list is sorted by start, because the merge rule never assumes disjoint inputs. If the lists are unsorted, sort first and pay $O(N \log N)$.

**Pitfalls:**

- Writing `last_end = end` in place of `last_end = max(last_end, end)`. A short interval inside a long one would then shrink the output.
- Comparing the new interval with the previous interval from the same list in place of the last output interval.
- Forgetting to drain the remaining list after the other one is exhausted.
- Getting the touching-endpoint rule wrong for the agreed interval type.
- Mutating an input list in place while you still read from it.
- Point intervals such as [2, 2]. They must merge with a closed interval that ends at 2. In half-open mode, [2, 2) is empty and must be dropped.
- In the heap variants, pushing raw interval lists that Python then compares on ties. Push a tuple of (start, list index, position) so ties break on integers.

**How to say it in the interview:**

1. Confirm the endpoint rule, the empty cases, and that both lists are sorted and internally disjoint.
2. Name the brute force: concatenate, sort, and merge in $O((n+m)\log(n+m))$. Say that the sort wastes the given order.
3. Describe the two-pointer walk. Always take the smaller start, then extend or append against the last output interval.
4. State the invariant and why only the last output interval can overlap the new one.
5. Code it, then trace the example A = [[1, 3], [5, 9]] and B = [[2, 4], [10, 12]], which gives [[1, 4], [5, 9], [10, 12]].
6. Close with complexity, then offer the K-list heap, the streaming version, and the unsorted fallback.

**Note on the source:** The report gave the approach but no sample data. Every example in `question.md` was built for this bank and checked by the tests.
