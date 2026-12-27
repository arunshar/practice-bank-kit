# Solution for m048: Merge two sorted lists of disjoint intervals

**Clarifying questions:**

- Should overlapping intervals from different lists become one interval? I assume yes.
- Do intervals that only touch, such as `(1, 2)` and `(2, 3)`, join? I assume yes. The source does not say, so ask this first.
- Are both ends included, and can an interval be a single point? I assume yes to both.
- Can I trust that each list is sorted and disjoint? The code checks this, and in an interview I would offer to skip the check.

**Brute force:** Put all intervals in one list, sort it by start, and sweep once to join overlaps. With $m$ and $n$ intervals this takes $O((m+n)\log(m+n))$ time and $O(m+n)$ space. It is correct, but it ignores the fact that both lists are already sorted.

**Optimal approach:** Use two pointers, as in the merge step of merge sort.

1. Compare the next unread interval of each list and take the one with the smaller start.
2. Look only at the last interval in the output. If the new start is at most the last end, set the last end to the larger of the two ends.
3. Otherwise append the new interval.
4. Continue until both lists are used up.

The key insight is that the intervals are taken in order of start. If the new start is beyond the last end, every later start is beyond it too. The last output interval is therefore final, and only one interval is ever open.

**Why it is optimal:** Suppose `first` is $(4k, 4k+1)$ for $k = 0, \dots, m-1$, and `second` continues the same pattern for the next $n$ values of $k$. No two of these intervals touch. Suppose an algorithm skips one interval. Raising that interval's end by 1 keeps the input valid but changes the correct output, so the algorithm must be wrong on one of the two inputs. Every correct algorithm therefore reads all $m+n$ intervals on this input, which gives a lower bound of $\Omega(m+n)$ in the worst case.

**Complexity:** The time is $O(m+n)$, because each step uses up one interval and does constant work. The output takes $O(m+n)$ space. The pointers need $O(1)$ extra space. The reference code also makes checked copies of the inputs, which adds $O(m+n)$, and the iterator version avoids those copies.

**Variants:**

1. **Touching stays separate:** Change the test from `start <= last_end` to `start < last_end`. Zero-length intervals are rejected because "overlap by a positive length" has no meaning for them.
2. **One result at a time:** Keep one unread interval per input and one open interval. Yield the open interval when the next start is beyond its end. The extra space is $O(1)$. One open interval can still grow forever if the inputs keep overlapping, and then nothing is yielded.
3. **Many lists:** Keep the next interval of each of the $k$ lists in a heap and run the same joining sweep. With $N$ intervals in total, the time is $O(N \log k)$ and the heap holds at most $k$ entries.
4. **Common part:** For the two current intervals, the common part runs from the larger start to the smaller end, if that range is valid. Then advance the list whose interval ends first. The time is $O(m+n)$. The code joins parts that touch, so the result follows the same format as the base problem.

**Follow-ups:**

1. **Why a finished interval is final:** The remaining intervals of each list start no earlier than the next one in that list. We take the smaller of the two next starts, so no unread interval starts earlier than the one just taken. If that start is beyond the open end, no unread interval can reach the open interval.
2. **Other joining rules:** For half-open intervals $[s, e)$, the rule `start <= last_end` still gives the smallest number of intervals that cover the same points. Use `start < last_end` when the boundaries must be kept. Drop any interval with `s = e` first, because it covers nothing in this form. To join neighboring integers, use `start <= last_end + 1`.
3. **One list far shorter:** Suppose $m$ is much smaller than $n$. For each short-list interval, binary search the long list for the first interval that ends at or after its start and the last one that starts at or before its end. This needs $O(m \log n)$ comparisons. Writing a full output list still copies up to $n$ intervals, so the gain is in comparisons, or in total time when the result can refer to slices of the long list.
4. **No second array:** Fill the array from the back. Take the interval with the larger end first, and join it to the open interval when its end is at least the open start. Then the open start becomes the smaller of the two starts. The number of slots written never exceeds the number of intervals read, so no unread interval is overwritten. The result ends up at the back of the array, and one final shift moves it to the front. This takes $O(m+n)$ time and $O(1)$ extra space.
5. **New intervals keep arriving:** Keep the disjoint intervals in a balanced search tree keyed by start. For a new interval, find the neighbor before it, remove every interval it overlaps, and insert the joined one. Each interval is inserted once and removed at most once, so the cost is $O(\log n)$ amortized per insertion. A sorted Python list also works, but an insertion then moves up to $n$ entries.
6. **Tests to propose:** I would test two empty lists, one empty list, no overlap, a chain that joins several intervals, one interval that contains many, a shared endpoint, a single point, and equal starts. I would also swap the inputs and compare random small cases with a brute force that marks covered points.

**Pitfalls:**

- Setting the last end to the new end loses coverage when the new interval lies inside the open one. Use the larger end.
- Comparing only `first[i]` with `second[j]` misses chains such as `(1, 4)`, `(3, 8)`, `(7, 10)`. Compare with the last output interval.
- The leftover part of a list cannot be copied blindly after the other list ends, because its first intervals may overlap the last output interval.
- Input checks must allow touching intervals inside one list if the agreed rules allow them.
- Changing `merged[-1]` in place can change the caller's data when the intervals are lists and the output shares them.

**How to say it in the interview:**

1. "I will confirm the rules first. Both ends are included, and touching intervals join."
2. "The simple solution sorts everything together in $O((m+n)\log(m+n))$. The lists are already sorted, so I can do it in one pass."
3. "I take the interval with the smaller start each time, and I compare it only with the last interval in my output."
4. "This is safe because later starts are never smaller, so once there is a gap the last interval is final."
5. "I will trace `[(1, 4), (7, 10)]` with `[(3, 8)]`. The open interval grows from `(1, 4)` to `(1, 8)` and then to `(1, 10)`."
6. "The time is $O(m+n)$ and the extra space is constant apart from the output. For $k$ lists I would use a heap."

**Source check:** The source shows no examples, so there was nothing to correct. Its trend table tags the question with the keywords interval, two-pointer and merge, which agrees with this approach.
