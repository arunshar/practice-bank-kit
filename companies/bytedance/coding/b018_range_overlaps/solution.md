# b018: Overlaps between two interval lists, solution

**Clarifying questions:**

1. Is each list sorted by start? The experience report says yes, and the question page leaves it open.
2. Can two intervals of the same list share a point? The base problem says no.
3. Are the endpoints closed? The report says yes, so a shared endpoint is a one-point overlap.
4. What order and format should the output have? I return pairs in increasing order of start.
5. Can a list be empty, and how large can it be? The report allows empty lists and up to 200000 intervals per list.

**Brute force:** Compare every interval of $A$ with every interval of $B$. Keep the pair when `max(starts) <= min(ends)`. This takes $O(mn)$ time, plus a sort of the output if the pairs come out of order. At the stated limits, $mn$ is $4 \cdot 10^{10}$, which is far too slow. The tests use this method as the reference answer.

**Optimal approach:** Keep one pointer in each list, and look at the current pair `a` and `b`.

- The only possible overlap of the pair is `[max(a.start, b.start), min(a.end, b.end)]`. It is real when its start is not past its end.
- Then move the pointer whose interval ends first. On a tie, either pointer may move.

The key insight is that the interval that ends first is finished. Suppose `a` ends first, so `a.end <= b.end`. Every later interval of $B$ starts after `b.end`, so it also starts after `a.end` and cannot meet `a`. We have already checked `a` against `b`, so we lose nothing when we drop `a`. The same argument holds when `b` ends first.

Here is the start of the trace on the source example:

| a | b | Candidate | Result | Move |
|---|---|---|---|---|
| `[0,2]` | `[1,5]` | `[1,2]` | keep | A, because 2 < 5 |
| `[5,10]` | `[1,5]` | `[5,5]` | keep | B, because 5 < 10 |
| `[5,10]` | `[8,12]` | `[8,10]` | keep | A, because 10 < 12 |
| `[13,23]` | `[8,12]` | `[13,12]` | reject | B, because 12 < 23 |

**Why it is optimal:** The output alone can force linear time. Assume $1 \le m \le n$. Let the first interval of $A$ be very long, and let all $n$ intervals of $B$ be separate points inside it. Put the rest of $A$ far to the right. The output then has $n \ge (m+n)/2$ overlaps, so any algorithm needs $\Omega(m+n)$ time to write it. The two-pointer scan matches this worst-case bound. When one list is much shorter and the output is small, binary search can do better, as follow-up 1 shows.

The output has at most $m+n-1$ overlaps when both lists are non-empty. Each loop step reports at most one overlap and moves one pointer. The loop stops as soon as one list is used up, so the other list still has an interval left, and there are at most $m+n-1$ steps.

**Complexity:** Let $N = m+n$, and let $k$ be the number of overlaps.

| Function | Time | Extra space without the output |
|---|---|---|
| `interval_overlaps` | $O(m+n)$ | $O(1)$ |
| `half_open_overlaps` | $O(m+n)$ | $O(1)$ |
| `unsorted_overlaps` | $O(m \log m + n \log n)$ | $O(m+n)$ |
| `all_pair_overlaps` | $O(N \log N + k)$ | $O(N)$ |
| `short_list_overlaps` | $O(m \log n + k)$, where $m$ is the short list | $O(1)$ |

The function `solve` reads all of the text into memory, so it uses $O(m+n)$ space.

**Variants:**

1. **Unsorted lists:** Sort a copy of each list by start, and then run the same scan. The sort dominates the cost. If the output must be sorted, a comparison-based method needs $\Omega(n \log n)$ time in the worst case. To see this, let $A$ be one long interval and let $B$ be $n$ different points inside it. The output is then the sorted list of those points.
2. **Half-open intervals:** Change the test from `start <= end` to `start < end`. The pointer rule stays the same. If `a.end <= b.end`, every later interval of $B$ starts at or after `a.end`, and `a` does not contain `a.end`. The strict test also removes empty intervals such as `[3,3)`.
3. **Overlaps inside one list:** The two-pointer scan is wrong here. For $A$ = `[[1,10],[2,3]]` and $B$ = `[[2,2],[3,8]]`, it drops `[2,2]` and `[3,8]` before it ever looks at `[2,3]`. Use a sweep instead:
   - Put all intervals in one list sorted by start, and remember which input each one came from.
   - For each list, keep the ends of the intervals that may still be open.
   - When an interval arrives, scan the open ends of the other list. Remove each end that is before the new start, and report an overlap for each one that remains.
   - Each scanned item is either removed once or reported, so all scans together cost $O(N+k)$. The value $k$ can reach $mn$, and then the output itself is that large.

   Ask whether the caller wants every pair or only the points that both lists cover. For the second meaning, merge each list first (see b004), and then run the base scan.

**Follow-ups:**

1. **One list is much shorter:** For each interval of the short list, binary search the long list for the first interval whose end reaches the short interval's start. The ends increase because the list is sorted and does not overlap itself. Then walk forward while the starts are not past the short interval's end. This costs $O(m \log n + k)$ time, so it wins when $m \log n + k$ is well below $m+n$. The long list needs random access, and its order must be trusted, because a check would read all of it. The function `short_list_overlaps` does this, and a test counts its reads.
2. **Sorted streams:** The scan needs only the current interval of each stream, so it uses $O(1)$ memory. Read the next interval from the stream whose interval ended first, and write each overlap as soon as it is found. Remember the previous end of each stream to detect data out of order. If the files are not sorted, run an external merge sort first. To use many machines, split the number line into ranges and send each interval to every range that it touches. An overlap is reported only by the range that contains its start, so nothing is reported twice.
3. **Points that lie in all k lists:** Keep the current interval of each list. The candidate runs from the largest current start to the smallest current end. Then move the list with the smallest end, and stop when any list runs out. A heap on the ends gives the next list to move. The largest start needs only one running maximum, because the starts in each list only grow. The total is $O(N \log k)$ time and $O(k)$ space, where $N$ counts all intervals and $k$ is the number of lists. A simpler choice is to intersect the lists two at a time, because the result of one step is again sorted and does not overlap itself.
4. **Only a total or a yes or no answer:** For the total length, add `end - start` for each overlap and store nothing else. One-point overlaps add zero length, so ask whether the caller wants to count integer points, where each overlap adds `end - start + 1`. For a yes or no answer, return at the first real overlap. The worst case of the scan is still linear when nothing overlaps.

**Pitfalls:**

- The test `start < end` loses the one-point overlaps of closed intervals. The source example then gives three overlaps where six are correct.
- Moving the pointer with the smaller start is wrong. For `[[0,10]]` and `[[1,2],[4,4]]`, it drops the long interval too early and misses `[4,4]`.
- Moving both pointers after each step is wrong, because one interval can meet several others.
- Moving both pointers on a tie is safe when neither list overlaps itself, but it adds a branch. Moving one pointer is simpler, and the next steps handle the other one.
- Two intervals in one closed list that touch, such as `[1,2],[2,3]`, break the contract. With `[[2,2]]` as the other list, the scan finds `[2,2]` once although two pairs meet. The code raises `ValueError`, and `all_pair_overlaps` handles that input.
- In the text format, an empty list may be followed by a blank line. Splitting on any whitespace handles both forms.

**Practice advice from the source:** Explain why the pointer move is safe before you write the loop. Write the overlap test for both endpoint rules. Test empty input, separate ranges, one interval inside another, touching ends, and one interval that meets several others.

**How to say it in the interview:**

1. "I want to confirm four points. Both lists are sorted, no list overlaps itself, endpoints are closed, and the output is in order of start."
2. "Checking every pair takes $O(mn)$ time. The lists are sorted, so I can use one pointer in each list."
3. "The overlap of the current pair runs from the larger start to the smaller end. It is real if that start is not past that end."
4. "Then I drop the interval that ends first. Every later interval in the other list starts after that end, so the dropped interval has no more partners."
5. "This takes $O(m+n)$ time and constant extra space. The output can have linear size, so the worst case cannot be better."
6. "I will test empty lists, a shared endpoint, one interval that covers several others, and equal ends. If the endpoints were half-open, I would only make the comparison strict."
