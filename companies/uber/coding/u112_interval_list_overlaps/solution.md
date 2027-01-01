# u112: solution

**Clarifying questions:**

1. Is each list sorted by start? The statement says yes.
2. Can two intervals of the same list share a point? The statement says no.
3. Are the endpoints closed? They are, so a shared endpoint is a one-point overlap.
4. What order and format should the output have? I return pairs in increasing order of start.
5. Can a list be empty, and how large can it be? Either list can be empty, and each one holds up to $10^5$ intervals.
6. Do the lists fit in memory? The base problem says so, and the follow-up removes this.

**Brute force:** Compare every interval of `first` with every interval of `second`. Keep the pair when `max(starts) <= min(ends)`. Let $m$ and $n$ be the two lengths. This takes $O(mn)$ time, plus a sort of the output if the pairs come out of order. At the stated limits, $mn$ is $10^{10}$, which is far too slow. The tests use this method as the reference answer.

**Optimal approach:** Keep one pointer in each list, and look at the current pair `a` and `b`.

- The only possible overlap of the pair is `[max(a.start, b.start), min(a.end, b.end)]`. It is real when its start is not past its end.
- Then move the pointer whose interval ends first. On a tie, either pointer may move.

The key insight is that the interval that ends first is finished. Suppose `a` ends first, so `a.end <= b.end`. Every later interval of `second` starts after `b.end`, so it also starts after `a.end` and cannot meet `a`. We have already checked `a` against `b`, so we lose nothing when we drop `a`. The same argument holds when `b` ends first.

Here is the start of the trace on example 2:

| a | b | Candidate | Result | Move |
|---|---|---|---|---|
| `[0,2]` | `[1,5]` | `[1,2]` | keep | `first`, because 2 < 5 |
| `[5,10]` | `[1,5]` | `[5,5]` | keep | `second`, because 5 < 10 |
| `[5,10]` | `[8,12]` | `[8,10]` | keep | `first`, because 10 < 12 |
| `[13,23]` | `[8,12]` | `[13,12]` | reject | `second`, because 12 < 23 |

**Why it is optimal:** The output alone can force linear time. Assume $1 \le m \le n$. Let the first interval of `first` be very long, and let all $n$ intervals of `second` be separate points inside it. Put the rest of `first` far to the right. The output then has $n \ge (m+n)/2$ overlaps, so any algorithm needs $\Omega(m+n)$ time to write it. The two-pointer scan matches this worst-case bound. When one list is much shorter and the output is small, binary search can do better, as follow-up 2 shows.

The output has at most $m+n-1$ overlaps when both lists are non-empty. Each loop step reports at most one overlap and moves one pointer. The loop stops as soon as one list is used up, so the other list still has an interval left, and there are at most $m+n-1$ steps.

**Complexity:** Let $N = m+n$, and let $k$ be the number of overlaps. The checks of the input are included.

| Function | Time | Extra space without the output |
|---|---|---|
| `interval_overlaps` | $O(m+n)$ | $O(1)$ |
| `stream_overlaps` | $O(m+n)$ for the whole run | $O(1)$, and the lists are never stored |
| `unsorted_overlaps` | $O(m \log m + n \log n)$ | $O(m+n)$ |
| `half_open_overlaps` | $O(m+n)$ | $O(1)$ |
| `all_pair_overlaps` | $O(N \log N + k)$ | $O(N)$ |
| `short_list_overlaps` | $O(m \log n + k)$, where $m$ is the short list | $O(1)$ |

**Variants:**

1. **Inputs that do not fit in memory:** The scan only ever looks at the current interval of each list. `stream_overlaps` therefore holds one interval per input and asks for the next one from the input whose interval ended first. It yields each overlap as soon as it is found, so the output is not stored either. It remembers the previous end of each stream, and that is enough to detect data that is out of order.
2. **Unsorted lists:** Sort a copy of each list by start, and then run the same scan. The sort dominates the cost. If the output must be sorted, a comparison-based method needs $\Omega(n \log n)$ time in the worst case. To see this, let `first` be one long interval and let `second` be $n$ different points inside it. The output is then the sorted list of those points.
3. **Half-open intervals:** Change the test from `start <= end` to `start < end`. The pointer rule stays the same. If `a.end <= b.end`, every later interval of `second` starts at or after `a.end`, and `a` does not contain `a.end`. The strict test also removes empty intervals such as `[3,3)`.
4. **Overlaps inside one list:** The two-pointer scan is wrong here. For `[[1,10],[2,3]]` and `[[2,2],[3,8]]`, it drops `[2,2]` and `[3,8]` before it ever looks at `[2,3]`. Use a sweep instead:
   - Put all intervals in one list sorted by start, and remember which input each one came from.
   - For each list, keep the ends of the intervals that may still be open.
   - When an interval arrives, scan the open ends of the other list. Remove each end that is before the new start, and report an overlap for each one that remains.
   - Each scanned item is either removed once or reported, so all scans together cost $O(N+k)$. The value $k$ can reach $mn$, and then the output itself is that large.

   Ask whether the caller wants every pair or only the points that both lists cover. For the second meaning, merge the overlapping intervals inside each list first, and then run the base scan.

**Follow-ups:**

1. **Lists larger than memory:** I keep the same pointer logic and read each list as a stream, which is variant 1. In practice I read a file in chunks of a few thousand intervals, because one disk read per interval is slow. The memory is then one chunk per list. Each overlap is written out at once. If the files are not sorted, an external merge sort must run first. To use many machines, split the number line into ranges and send each interval to every range that it touches. An overlap is reported only by the range that contains its start, so nothing is reported twice.
2. **One list is much shorter:** For each interval of the short list, binary search the long list for the first interval whose end reaches the short interval's start. The ends increase because the list is sorted and does not overlap itself. Then walk forward while the starts are not past the short interval's end. This costs $O(m \log n + k)$ time, so it wins when $m \log n + k$ is well below $m+n$. The long list needs random access, and its order must be trusted, because a check would read all of it. The function `short_list_overlaps` does this, and a test counts its reads.
3. **Points that lie in all $k$ lists:** Keep the current interval of each list. The candidate runs from the largest current start to the smallest current end. Then move the list with the smallest end, and stop when any list runs out. A heap on the ends gives the next list to move. The largest start needs only one running maximum, because the starts in each list only grow. The total is $O(N \log k)$ time and $O(k)$ space, where $N$ counts all intervals and $k$ is the number of lists. A simpler choice is to intersect the lists two at a time, because the result of one step is again sorted and does not overlap itself.
4. **Only a total or a yes or no answer:** For the total length, add `end - start` for each overlap and store nothing else. One-point overlaps add zero length, so ask whether the caller wants to count integer points, where each overlap adds `end - start + 1`. For a yes or no answer, return at the first real overlap. The worst case of the scan is still linear when nothing overlaps.

**Pitfalls:**

- The test `start < end` loses the one-point overlaps of closed intervals. Example 2 then gives three overlaps where six are correct.
- Moving the pointer with the smaller start is wrong. For `[[0,10]]` and `[[1,2],[4,4]]`, it drops the long interval too early and misses `[4,4]`.
- Moving both pointers after each step is wrong, because one interval can meet several others.
- Moving both pointers on a tie is safe when neither list overlaps itself, but it adds a branch. Moving one pointer is simpler, and the next steps handle the other one.
- Two intervals in one closed list that touch, such as `[1,2],[2,3]`, break the contract. With `[[2,2]]` as the other list, the scan finds `[2,2]` once although two pairs meet. The code raises `ValueError`, and `all_pair_overlaps` handles that input.
- In the stream version, calling `list(first)` loads the whole input and defeats the purpose. A check of the full list before the scan does the same.

**How to say it in the interview:**

1. "I want to confirm four points. Both lists are sorted, no list overlaps itself, endpoints are closed, and the output is in order of start."
2. "Checking every pair takes $O(mn)$ time. The lists are sorted, so I can use one pointer in each list."
3. "The overlap of the current pair runs from the larger start to the smaller end. It is real if that start is not past that end."
4. "Then I drop the interval that ends first. Every later interval in the other list starts after that end, so the dropped interval has no more partners."
5. "This takes $O(m+n)$ time and constant extra space. The output can have linear size, so the worst case cannot be better."
6. "I will test empty lists, a shared endpoint, one interval that covers several others, and equal ends."
7. "If the lists do not fit in memory, the same loop works on two iterators, because it needs only the current interval of each one."
