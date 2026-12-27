# q011 solution: Fixed-size windows that contain a target, then the window with the most copies

**Clarifying questions:**

- Do you want every qualifying window or only the best one? Do you want starts or the elements?
- What should each part return when `k` is longer than the array, or when `k` is zero or negative?
- If two windows tie, does the smallest start win?
- If the target never appears, is start 0 the right answer for Part 2? All windows then tie at zero copies.

**Brute force:** Look at each of the $n-k+1$ windows and count the target from scratch. This takes $O((n-k+1) \cdot k)$ time. The worst case is about $n^2/4$ steps, when $k$ is near $n/2$. The extra space is $O(1)$ if you count by index.

**Optimal approach:** Two neighboring windows share $k-1$ elements. When the window moves one step to the right, one element leaves and one element enters, and nothing else changes. So you can keep one number, the count of the target in the current window.

1. Count the target in the first $k$ elements.
2. For each later `start`, subtract 1 if `nums[start - 1]` is the target. Add 1 if `nums[start + k - 1]` is the target.
3. For Part 1, record `start` when the count is above zero.
4. For Part 2, replace the best window only when the count is strictly greater than the best count so far.

The invariant is that the count equals the number of targets in `nums[start : start + k]` each time you check it. The code puts this loop in one helper that yields the count for each start, so both parts are short and share the same boundary logic.

On `[3, 1, 3, 2, 3, 3, 4, 3]` with `k = 4` and target 3, the counts are 2, 2, 3, 2, 3. The best start becomes 0 and then 2. The last window ties at 3 and does not replace start 2.

**Why it is optimal:**

- **Part 1:** Take any $1 \le k \le n$ and an array without the target. The answer is `[]`. Every element belongs to at least one window. If an algorithm skips an element, that element could be the target, and the answer would change. So it must read all $n$ elements on this input, and $O(n)$ time matches that bound.
- **Part 2:** Take $k < n$ and an array without the target. The answer is 0. If an algorithm skips an element at index $k$ or later, that element could be the target. Window 0 would then have zero copies while another window has one, so the answer would change. The algorithm must read at least $n-k$ elements, which is at least $n/2$ when $k \le n/2$. So linear time is the best worst case over all $k$. Follow-up 4 covers a large $k$.

**Complexity:** Both parts take $O(n)$ time. The extra space is $O(1)$, and the output of Part 1 can hold up to $n-k+1$ starts.

**Variants:**

- **Warm-up only:** Part 1 stands alone. Another valid method keeps the index of the latest target seen so far. A window that ends at `end` qualifies when that index is at least `end - k + 1`.
- **Windows as lists:** `window_contents_with_target` slices each qualifying window. The output alone can hold $(n-k+1) \cdot k$ elements, so say this cost aloud and offer starts as the cheaper output.
- **Many targets:** `best_window_starts` keeps one count per requested target in a dictionary. Each step changes at most two counts. Only the entering value can reach a new record, so the work per step is $O(1)$ on average. The total is $O(n + q)$ expected time and $O(q)$ space for $q$ targets. Separate passes would take $O(nq)$ time.
- **No target given:** `most_repeated_window` counts every value in the window. The best count so far never falls, and only the entering value can beat it. This avoids a scan for the maximum at each step. It takes $O(n)$ expected time and $O(k)$ space. This is the version where a hash map is really needed. The base problem has one target, so one integer is enough even though the source tags it with hash maps.

**Follow-ups:**

1. **From every window to the best window:** Keep the same loop. Replace the output list with `best_start` and `best_count`, and update them on a strict improvement. The strict test gives the smallest start on ties. With `>=`, the code would return the largest start.
2. **Prefix counts:** Let `pref[i]` be the number of targets among the first `i` elements. The count for a window is `pref[start + k] - pref[start]`. This also takes $O(n)$ time, but it needs $O(n)$ extra space and an array of length $n+1$. I would prefer it when many queries use different values of `k` on the same array and target, because it answers the count for any one window in $O(1)$.
3. **One pass over a stream:** `best_window_start_from_stream` keeps the positions of the targets inside the current window in a queue. It drops the oldest position when that position leaves the window. The time is $O(n)$, and the queue holds at most $k$ positions. Memory is small when targets are rare.
4. **Very large `k`:** Part 2 compares windows, so only differences between counts matter. Start the running number at 0 without counting the first window. The loop then reads only the $n-k$ elements that can leave and the $n-k$ elements that can enter. The time drops to $O(n-k+1)$. Elements that belong to every window add the same amount to each count. The bound above shows that at least $n-k$ reads are needed, so this is optimal up to a constant factor. It does not give the actual best count, and Part 1 cannot use it.
5. **Many machines:** Split the starts into ranges. Give each worker its range plus the next $k-1$ elements, so that windows across a boundary are not lost. For Part 1, join the lists in order. For Part 2, each worker returns its best count and start, and you pick the highest count and then the smallest start. The overlap is cheap only when each range is much longer than $k$. For a larger `k`, compute prefix counts across the shards and subtract them.

**Pitfalls:**

- The last start is $n-k$, so the loop is `range(1, n - k + 1)`. A missing `+ 1` drops the last window.
- The entering index is `start + k - 1` and the leaving index is `start - 1`. An error of one in either index breaks the invariant.
- The first window needs its own check before the loop starts.
- `k > n` needs a guard. Without it, the first count reads past the end of the array.
- An absent target gives 0 in Part 2. The value -1 means only that no window fits.
- `sum(... for x in nums[:k])` copies `k` elements, so it uses $O(k)$ extra space. Count by index if you claim $O(1)$ space.
- The reported code returns `[]` or `-1` for `k <= 0`. Some interviewers may prefer an exception, so ask.

**How to say it in the interview:**

1. "I will confirm the output first. Part 1 returns starts in increasing order, and Part 2 returns one start with ties going to the smallest."
2. "The direct method recounts each window, which takes $O(nk)$ time. Neighboring windows share all but two elements, so I can update one count."
3. "I will count the first window, then subtract the element that leaves and add the element that enters. I record the start when the count is above zero."
4. "For Part 2, I keep the loop and track the best count. I update only on a strict increase, so the earliest window wins a tie."
5. "I will trace the example with counts 2, 2, 3, 2, 3. Then I will test `k` longer than the array, `k` equal to the length, and an absent target."
6. "Both parts take linear time and constant extra space, apart from the output. If you ask about many targets, I would move to one count per target in a dictionary."
