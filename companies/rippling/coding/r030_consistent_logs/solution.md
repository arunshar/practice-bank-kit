# r030 solution

**Clarifying questions:**

- Do I return the length or the subarray itself?
- Is `g` computed once from the whole array, or again for each subarray?
- What types are the log values, and how long can the array be?
- What do I return for an empty array?
- If two subarrays tie for longest, which one do you want?

**Brute force:** Compute `g` with one counting pass. Then try every start, extend the end one step at a time, and keep a count per value and the running maximum count. Every subarray is checked in $O(1)$ expected time, so the total is $O(n^2)$ time and $O(d)$ space, where $d$ is the number of distinct values. Recounting each subarray from scratch would cost $O(n^3)$.

**Optimal approach:** First count the whole array and take the smallest count `g`. Then look for the longest subarray where no value occurs more than `g` times. This replaces "exactly `g`" with "at most `g`", and the two give the same longest length.

**Why "at most" is safe:** Let $W$ be a longest subarray in which no value occurs more than $g$ times, for a non-empty array.

- Suppose $W$ is the whole array. Every value occurs at least $g$ times in the whole array, by the definition of $g$. No value occurs more than $g$ times in $W$. So every value occurs exactly $g$ times.
- Suppose $W$ is not the whole array. Then we can add a neighbor element to it. The longer subarray must break the limit, because $W$ is a longest one. Only the added value's count grew, so that value already occurred $g$ times in $W$.

In both cases the largest count in $W$ is exactly $g$.

**The window:** Keep a left end and a right end with a count per value. Move the right end one step and count the new value. While that value occurs more than `g` times, drop the leftmost element. The window was valid before the step, so only the new value can be over the limit. After the loop, the window is the longest valid subarray that ends at the right end. Record its length.

The left end never needs to move back. If a subarray breaks the limit, every longer subarray with the same right end or a later one still contains those copies.

**A related template:** The source also suggests tracking the count per value together with the current maximum count. This problem does not need the maximum, because only the newest value can pass the limit.

**Why it is optimal:** Any correct algorithm must read every element in the worst case. Take $n \ge 3$ distinct values, where the answer is $n$. Suppose an algorithm never reads position $i$. Change that element to equal some other element. Then `g` is still 1, but the whole array now holds a repeat, so the answer drops below $n$. The algorithm sees the same reads and still answers $n$, which is wrong. So the time is $\Omega(n)$, and the method above reaches $O(n)$.

**Complexity:** The time is $O(n)$ expected with a hash map. The right end moves $n$ times and the left end moves at most $n$ times. The extra space is $O(d)$. The window map deletes a value when its count reaches zero, and the counting pass also holds at most $d$ keys. I do not claim a lower bound on space.

**Variants:**

- **Given limit:** The source places the problem in the family of the public subarray problem that bounds the count of every value in a subarray. This variant is the same window with `cap` in place of `g`. A `cap` of 0 empties the window at every step, so the answer is 0. The argument that "at most" equals "exactly" uses the definition of `g`, so it does not carry over to an arbitrary `cap`.
- **Return the stretch:** Store the left and right ends whenever the length is strictly greater than the best so far. The strict comparison keeps the earliest start.
- **Count the stretches:** For one right end, the valid starts for "at most `c`" are `left` through `right`, so there are `right - left + 1` of them. The number with "exactly `g`" is the count for at most `g` minus the count for at most `g - 1`. The shortcut from the longest-length problem does not work here, so both passes are needed.

**Follow-ups:**

1. **"Exactly" against "at most":** The longest length is the same for a non-empty array, by the two-case proof above. The counts differ. In `[1, 1, 2]`, `g` is 1 and both versions accept the same subarrays, because every non-empty subarray has a maximum of at least 1. In `[1, 1, 2, 2]`, `g` is 2, and `[1]` passes "at most" but fails "exactly".
2. **Returning the subarray:** Keep the best pair of ends and slice once at the end. I return the earliest one on a tie, and I would confirm that with the interviewer.
3. **Counting:** Use the subtraction described under Variants. It costs two passes and stays $O(n)$.
4. **One-pass stream:** `g` depends on the whole stream, so this method cannot start its window until the stream ends. It then needs the elements again. You can save the stream to disk and read it twice. If `g` is given in advance, one pass works, but the window contents must still be buffered to know which element leaves.
5. **File too large for memory:** Read the file once to count values. Then read it again with two file cursors, one for each end of the window, so the window is never held in memory. The count maps still need $O(d)$ memory. If $d$ is also too large, partition the values by hash and count each part separately to get `g`. The window step does not split by hash, so it needs an external key-value store for its counts.

**Pitfalls:**

- Computing `g` inside the window instead of from the whole array.
- Shrinking until the maximum is below `g`. The loop must stop when the new value's count is back to `g`.
- Tracking the maximum count and never lowering it. That trick belongs to other window problems and needs its own proof here.
- Leaving zero counts in the map, which raises the space from the window's distinct values to all values seen.
- Using the "at most" count directly as the "exactly" count in the counting variant.
- Forgetting the empty array, where `min` of no counts raises an error.

**How to say it in the interview:**

1. "`g` is a property of the whole array, so I compute it first with one counting pass."
2. "I will search for the longest subarray where every value occurs at most `g` times."
3. "That equals the exact version. A longest subarray either is the whole array, or it cannot take a neighbor without a count passing `g`."
4. "I grow the window on the right and shrink it on the left while the new value is over `g`."
5. "Each end moves at most `n` times, so it is $O(n)$ time and $O(d)$ space."
6. "I will test an empty array, one repeated value, all distinct values and a case where the best subarray is at the end."
