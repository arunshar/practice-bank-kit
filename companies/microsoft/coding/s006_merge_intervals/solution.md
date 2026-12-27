# s006: Merge intervals, with a variant that reports overlapping originals, solution

**Clarifying questions:**

1. Which output do you want: the merged union, the original intervals that overlap another one, or only the combined ranges? The source warns that the Hiring Event wording leaves this open.
2. Does touching at an endpoint count? The source says yes for the merge, so `[1,4]` and `[4,5]` become `[1,5]`.
3. Is the input sorted, and can it be empty or hold duplicates? I assume any order, and I allow both.
4. For the originals, should I keep the input order? I keep it, and I return each duplicate.
5. May I change the input? I leave it alone.

**Brute force:** For the merge, look for any two intervals that share a point, replace them with their union, and start again. One search costs $O(n^2)$, and at most $n-1$ joins can happen, so the total is $O(n^3)$ time. For the report of originals, compare every interval with every other one in $O(n^2)$ time. With $n = 10^4$ that is about 50 million pairs, which is slow in Python.

**Optimal approach:** Sort the intervals by start, then read them once. Compare each interval only with the last merged one.

- If `start <= last_end`, the two share a point. Set the last end to `max(last_end, end)`.
- Otherwise there is a gap, so append a new interval.

The key insight is that a gap is final after sorting. When the current start is past the last merged end, every later start is past it too. No later interval can reach back over the gap, so all earlier merged intervals are finished.

Here is a trace on `[[1,10],[2,3],[9,12]]`:

| Interval read | Test | Merged list after the step |
|---|---|---|
| `[1,10]` | the list is empty | `[[1,10]]` |
| `[2,3]` | 2 <= 10 | `[[1,10]]`, because max(10, 3) is 10 |
| `[9,12]` | 9 <= 10 | `[[1,12]]` |

**Why it is optimal:** Take $n$ single points $[x_i, x_i]$.

- **Merge:** If the $x_i$ are distinct, the sorted output lists them in order. The algorithm has then sorted $n$ numbers, which needs $\Omega(n \log n)$ comparisons in the worst case.
- **Both reports:** The answer is empty exactly when all the $x_i$ are distinct. This decides element uniqueness, which has a known $\Omega(n \log n)$ lower bound in the algebraic decision tree model.

These bounds hold for those models. The source limits the values to a range of $R = 20001$ integers. An array that stores the largest end for each start gives the merge in $O(n + R)$ time. For $n \le 10^4$ the sort is simpler and fast enough.

**Complexity:** Every function takes $O(n \log n)$ time for the sort and $O(n)$ for the scan. `overlapping_intervals` sorts the reported positions once more, within the same bound. The sorted copy or the position lists use $O(n)$ extra space, and the output holds at most $n$ intervals.

**Variants:**

1. **Report the originals:** Run the same scan on positions, and remember which positions joined each merged group. Return every member of a group with two or more members. This is correct for three reasons:
   - A later member joined because its start is at most the largest end so far. That end belongs to an earlier member, which also starts no later. Both therefore contain the later member's start.
   - The first member overlaps the second one, because the largest end was still the first member's own end when the second one joined.
   - Members of different groups are separated by a gap, so a group of one overlaps nothing.

   Sorting the reported positions restores the input order. Positions also keep duplicates apart, which a set of values would not do.
2. **Report combined ranges:** Use the same groups, and return the first start and the largest end of each group with two or more members.

A third reading asks for the regions that at least two intervals cover, such as `[2,3]` for `[1,3]` and `[2,6]`. That is a sweep over start and end events with a counter, where starts come before ends at equal points. I would name it while clarifying, and I did not code it here.

**Follow-ups:**

1. **Sort key:** I use `key=lambda interval: interval[0]`, which states that only the start matters. Among equal starts, all intervals join the same group and `max` picks the largest end, so their order does not change the result. A plain `sorted(intervals)` also works and compares ends on ties. `operator.itemgetter(0)` is an equal choice.
2. **Costs and sorted input:** The time is $O(n \log n)$ because of the sort, and the extra space is $O(n)$. If the input is sorted by start, I skip the sort, and the scan takes $O(n)$ time. The merge then needs $O(1)$ extra space beyond the output.
3. **Touching does not count:** Change `<=` to `<` in the scan, so `[1,4]` and `[4,5]` stay apart. The group argument still holds for intervals of positive length. Then I must ask what a zero-length interval means. If the end is excluded, `[3,3)` is empty, so I drop it before the scan.
4. **All overlapping pairs:** The answer itself can hold $n(n-1)/2$ pairs, so the worst case is quadratic. Sort by start and keep a heap of active intervals ordered by end. For each new interval, remove the active ones whose end is before its start, then pair it with all that remain. The cost is $O(n \log n + k)$ for $k$ pairs.
5. **Arriving intervals:** Keep the merged intervals sorted. Use binary search for the first one whose end is at least the new start, then absorb intervals while their start is at most the new end. A Python list costs $O(\log n)$ for the search and $O(n)$ for the shift. A balanced tree makes this $O(\log n)$ amortized, because each stored interval is absorbed at most once.
6. **Input larger than memory:** Sort by start with an external merge sort, then scan the sorted stream. The merge holds only the current interval in memory. For the report of originals, hold back the first member of a group until a second member arrives, and emit every later member at once. The output is then sorted by start. Restoring the input order needs a second external sort by position.

**Pitfalls:**

- Coding the merge when the interviewer wanted the originals wastes the round. Confirm the output with one small example first.
- Setting the last end to `end` without `max` breaks nested intervals. `[[1,10],[2,3]]` would give `[[1,3]]`.
- Comparing each interval only with its neighbor in sorted order misses overlaps. In `[[1,10],[2,3],[9,12]]`, the interval `[9,12]` overlaps `[1,10]` and does not overlap `[2,3]`.
- Forgetting the first member of a group is a common bug in the report of originals.
- Using `<` leaves touching intervals apart, which contradicts the second source example.
- Calling `intervals.sort()` or reusing an inner list changes the caller's data.

Both source examples agree with the closed-endpoint rule, and the code reproduces them.

**How to say it in the interview:**

1. "Do you want the merged ranges, or the original intervals that overlap something? Does touching at an endpoint count?"
2. "Comparing all pairs works in quadratic time or worse. Sorting by start lets me compare each interval with one running end."
3. "Once there is a gap, nothing later can reach back over it, so the earlier ranges are finished."
4. Write the loop while talking. Explain the sort key, why the test uses `<=`, and why the update uses `max`.
5. Check the empty list, one interval, a touching pair and a nested case by hand.
6. "The sort costs $O(n \log n)$ and the scan costs $O(n)$. For the originals, I run the same scan and keep the members of each group with at least two intervals."
