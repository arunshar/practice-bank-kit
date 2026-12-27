# k017 solution: Find a local maximum in an array

The source gives only a title and says that the task is easy, so ask for the output form and the rules for ends and ties before you code.

**Clarifying questions:**

- Should I return an index, a value or every local maximum? I assume one index.
- Do the first and last positions count? I assume yes, and a missing neighbor is ignored.
- Can adjacent values be equal? I assume no in the main form. If they are equal, my base function accepts a tie.
- May I return any valid index? I assume yes. The first one is a harder target.
- Can the list be empty? I raise `ValueError` for it.

If the task comes on an online platform without an interviewer, look for these answers in the statement and its examples.

**Brute force:** Walk from the left and return the first index whose right neighbor is not larger. If there is none, return the last index. One comparison per step is enough, because reaching index $i$ means that the values have risen so far. This takes $O(n)$ time and $O(1)$ memory.

**Optimal approach:** I use binary search on the step between two adjacent values. The list does not need to be sorted.

1. Keep a range `[lo, hi]` that starts as the whole list.
2. Let `mid = (lo + hi) // 2` and compare `nums[mid]` with `nums[mid + 1]`.
3. If the values rise, set `lo = mid + 1`. Otherwise set `hi = mid`, because `mid` itself may be the answer.
4. Stop when `lo == hi` and return that index.

The key insight is that a rise guarantees a local maximum on its right. Walk right from `mid + 1`. Either the values stop rising at some point, and that point is an answer, or they rise to the end, and the last position is an answer. A step that does not rise guarantees an answer on the left side for the same reason.

The invariant has two parts. The value just left of `lo` is smaller than `nums[lo]`, and the value just right of `hi` is not larger than `nums[hi]`. Both parts hold at the start, because there are no outside values. Step 3 moves one end only after a comparison that proves the invariant for the new end. When `lo == hi`, the two parts say that this index is an answer. Without ties, "not larger" means "smaller", so the answer is strict.

**Why it is optimal:** Consider lists that rise up to position $p$ and then fall. Each such list has exactly one local maximum, and $p$ can be any of the $n$ positions. An algorithm that learns about values only through two-way comparisons must have at least $n$ different outcomes. With $c$ comparisons it has at most $2^c$ outcomes, so $c \ge \lceil \log_2 n \rceil$ in the worst case. The code meets this bound, because each round uses one comparison and leaves at most $\lceil s/2 \rceil$ of $s$ positions.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `find_local_maximum`, `local_maximum_value`, `find_local_minimum` | $O(\log n)$ | $O(1)$ |
| `find_all_local_maxima`, `find_flat_tops` | $O(n)$ | $O(1)$ beyond the output |
| `find_first_local_maximum` | $O(n)$ | $O(1)$ |

**Variants:**

- **Return the value:** Read `nums` at the index that the base function returns. The global maximum is also a valid answer, so `max(nums)` is a correct one-line $O(n)$ version when any local maximum is accepted.
- **Return every index:** Test each position against its neighbors, and skip the check on a side that has no neighbor. This needs $O(n)$ time. Take a list of equal values, where the right answer is `[]`. If the algorithm skips a position, that position could hold a larger value and be a local maximum. The same argument covers interior positions when the ends do not count.
- **Return the first index:** Scan once and remember whether the last step went up. The first position that was reached by a rise and is followed by a fall is the answer. Index 0 needs no rise before it, and the last index needs no fall after it. The list of equal values again shows that the worst case needs $n$ reads for $n \ge 2$.
- **Count a flat top once:** Find each longest run of equal values, then compare the values just outside it. Each position belongs to one run, so the total work is $O(n)$. The strict rule misses `[1, 4, 4, 1]`, and this version reports `(1, 2)`.
- **Local minimum:** Flip the comparison in the base function. Negating the values gives the same result.

**Follow-ups:**

1. **Why the returned index is always right:** The list does not need to be sorted. The search needs only one fact, which is that the kept range must hold an answer. One comparison between two neighbors proves this fact for one side. The other side may also hold an answer, but I do not need it.
2. **Strict answer with equal neighbors:** An answer may not exist, and `[5, 5, 5]` has none. An equal pair says nothing about where a strict local maximum lies, so binary search no longer works. I use the linear scan in `find_first_local_maximum`, and the argument above shows that a linear number of reads is needed in the worst case.
3. **Ends do not count:** An answer may not exist, because `[1, 2, 3]` has no interior local maximum. In a long increasing list the right answer is "none". If the algorithm skips an interior position, that position could hold a value above both neighbors, so the worst case needs $\Omega(n)$ reads. When the first step rises and the last step falls, binary search on the interior works again.
4. **Little time:** I say both versions aloud and write the linear one first, because it takes about a minute and is easy to check. I move to binary search when the interviewer or the statement asks for $O(\log n)$. The source calls this task easy, so a correct and tested linear scan may be all that is expected. The May 2026 trend guide says that Coinbase interviewers push back on optimal solutions, so I prepare the short proof of the search.
5. **Stream:** I keep the previous value and a flag that says whether the last step went up. When a new value is smaller and the flag is set, I report the previous index. Each value costs $O(1)$ time, and the memory is $O(1)$. A local maximum is known only after the next value arrives, and the last one is known when the stream ends. A flat top also needs the index where the current run began.
6. **Noisy curve:** A strict local maximum can come from noise alone. I first ask what "useful" means. One option is to smooth the curve with a moving average and then list its local maxima. Another option is a minimum distance: I visit the local maxima from the highest value down, and I drop one that lies too close to a maximum that I already kept. A third option is a minimum height above the surrounding low points. Each option has a parameter, so I choose it on held-out curves.

**Pitfalls:**

- Writing `while lo <= hi` with `hi = mid` loops forever when `lo == hi`, unless the read of `nums[mid + 1]` fails first at the end of the list.
- Setting `hi = mid - 1` can throw away the only answer.
- Reading `nums[i - 1]` at $i = 0$ gives the last element in Python. No error appears, and the answer can be wrong.
- Starting the scan at index 1 and stopping before the last index silently drops the ends. Do this only when the prompt says so.
- Padding with a number such as 0 or -1 fails for negative values. Check the position, or pad with `float("-inf")`.
- Returning the value when the prompt asks for the index gives a wrong answer even when the search is right.

**How to say it in the interview:**

1. "I will confirm the output and three rules first. I return any one index, the ends count, and adjacent values differ."
2. "A linear scan solves this in $O(n)$. I can do better, because one comparison of two neighbors tells me a side that must hold an answer."
3. "If the values rise from `mid` to `mid + 1`, then walking right must reach a stop or the end of the list, and either one is a local maximum."
4. "My invariant is that the values just outside the range do not exceed the ends of the range. When one position is left, it is the answer."
5. "I write the loop with `lo < hi`, so `mid + 1` is a valid index. Then I dry-run one value, two rising values and two falling values."
6. "This takes $O(\log n)$ time and $O(1)$ memory. If the prompt wants every local maximum, I use one linear scan."
