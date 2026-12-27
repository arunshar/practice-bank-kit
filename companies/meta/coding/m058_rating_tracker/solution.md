# m058 solution: Peak and final rating from a list of changes

**Clarifying questions:**

- Does the starting rating of 1500 count toward the peak? The source does not say, so I count it.
- What should an empty list return? I return `(1500, 1500)`.
- Can the rating go below 0? The source states no floor, so I allow it.
- In which order do you want the two results? I return the peak first and the final rating second.

**Brute force:** For each position $k$, add up the first $k$ changes from the beginning and keep the largest total. This takes $O(n^2)$ time for $n$ changes. Storing every rating in a list lowers the time to $O(n)$, but it uses $O(n)$ memory.

**Optimal approach:** I keep two numbers, the current rating and the highest rating so far.

1. Set both numbers to 1500.
2. For each change, add it to the current rating.
3. If the current rating is now above the peak, copy it into the peak.
4. Return the peak and the current rating.

The key insight is that the next rating depends only on the current rating and the next change. The new peak depends only on the old peak and the new rating. Older ratings are never needed again, so I do not store them.

After $k$ changes, the first number is $r_k = 1500 + d_1 + \dots + d_k$ and the second is $\max(r_0, \dots, r_k)$. This holds at the start, and each step keeps it true, so the result is correct at the end.

**Why it is optimal:** Every change affects the final rating. If a program skipped one change, I could alter that change, and the correct final rating would differ while the program's answer stayed the same. Any correct program must therefore read all $n$ changes, which takes at least $n$ steps. The loop does constant work per change, so its $O(n)$ time matches this bound.

**Complexity:** Every function takes $O(n)$ time and $O(1)$ extra memory. `RatingTracker.apply` takes $O(1)$ time per change. These counts treat one integer addition as one step.

**Variants:** The source reports none, so these three are my own practice versions.

- **The starting value does not count:** The peak begins as "not set", and the first rating after a change fills it. Starting the peak at 0 would be wrong when every rating is negative. An empty list has no answer, so it raises `ValueError`.
- **When the peak happened:** Store the number of applied changes each time the peak rises. The strict test `rating > peak` keeps the earliest position on a tie. Using `>=` would report the latest one.
- **Largest drop:** For a fixed end point, the best starting point is the highest rating so far. The loop therefore takes the maximum of `peak - rating` over all positions. The largest drop can end before the overall peak, so `peak - final` is not enough. For `[-100, 300, -20]` the answer is 100, but `peak - final` is 20.

**Follow-ups:** The source reports none, so these are my own.

1. **Changes that arrive one at a time:** `RatingTracker` keeps the same two numbers between calls. Each `apply` takes constant time, and both properties answer immediately. It checks the change before it updates anything, so a bad value leaves the state as it was. With several threads, a lock must cover both updates.
2. **32-bit integers:** The sum can overflow even when each change fits in 32 bits. In C++ I would hold the rating and the peak in `long long`. With 32-bit changes, a 64-bit total is safe for more than four billion changes. Python integers grow as needed.
3. **Parallel computation:** Each machine computes two values for its own part: the sum $s$ of its changes, and the largest prefix sum $m$, where the empty prefix counts as 0. Two neighboring parts combine as $s = s_1 + s_2$ and $m = \max(m_1, s_1 + m_2)$. The rule is associative, so parts can merge in a tree as long as their order is kept. The final answer is $(1500 + m, 1500 + s)$.
4. **A floor at 0:** After each change, set the rating to `max(0, rating + diff)`. The single loop still works. The simple merge rule in follow-up 3 no longer works, because the effect of a part now depends on the rating at which it starts.
5. **Correcting an old change:** Store the pair $(s, m)$ from follow-up 3 in every node of a segment tree, which is a binary tree over ranges of the list. One correction recomputes the pairs on one path, so it takes $O(\log n)$ time. The root then gives the peak and the final rating. The tree uses $O(n)$ memory. For rare corrections, I would run the simple loop again.

**Pitfalls:**

- Setting the peak to 0 or to the first change gives wrong answers. Set it to the starting rating.
- Updating the peak before adding the change misses a peak that occurs at the last step.
- Taking the largest single change is a different question. The peak comes from the running total.
- Returning the two values in the wrong order fails every hidden test where they differ, so read the required order twice.
- Using `sum(diffs)` and then a second loop reads the input twice, and a generator is empty the second time.
- In Python, `True` counts as the integer 1, so the type check must reject booleans separately.

**How to say it in the interview:** This was reported as an online assessment theme, so there may be no listener. In a live round I would say the following.

1. "I will confirm that the starting 1500 counts toward the peak, and that an empty list returns 1500 twice."
2. "I could store every rating and take the maximum, but I only need the current rating and the best so far."
3. "I add each change to the rating, and then I update the peak."
4. "I will trace `[100, -50, 200, -300]`. The ratings are 1600, 1550, 1750 and 1450, so the answer is 1750 and 1450."
5. "I will also test an empty list and a list with only losses, where the peak stays at 1500."
6. "This takes linear time and constant memory. The same two numbers also support a live stream of changes."
