# u007: Longest window whose spread stays within a limit, solution

**Clarifying questions:**

- Is a spread exactly equal to `limit` allowed? The statement says yes.
- Can the array be empty, or can `limit` be negative? The stated limits rule out both. I return `0` for an empty array and raise `ValueError` for a negative limit.
- Do you want the length, or the window itself? I return the length, and variant 2 returns the window.
- Is the whole array in memory? If it arrives as a stream, the same method works.

**Brute force:** For each start index, extend the window to the right and update its maximum and minimum. Stop when the spread passes `limit`. This takes $O(n^2)$ time and $O(1)$ extra space. For $n = 10^5$ that can reach about $5 \times 10^9$ steps, which is too slow. The scan is still useful as a check on the fast version.

**Optimal approach:** Two facts make a single pass possible.

1. **Validity passes down to smaller windows:** Removing elements cannot increase the maximum or decrease the minimum. If $[\ell, r]$ is invalid, then $[\ell, r+1]$ is invalid too. The best left end for each right end therefore never moves left, so two pointers are enough.
2. **Old values can be dropped:** Let $i < j$ with `nums[i] <= nums[j]`. A window that ends at or after $j$ and contains $i$ also contains $j$. So $i$ is not needed for the maximum once $j$ has arrived. The mirrored rule holds for the minimum.

I keep two deques of indices. The deque `highs` has strictly decreasing values, so its front is the window maximum. The deque `lows` has strictly increasing values, so its front is the window minimum. Each new index `right` triggers these steps:

1. Pop from the back of `highs` while the value there is at most the new value, and then append `right`.
2. Pop from the back of `lows` while the value there is at least the new value, and then append `right`.
3. While the front of `highs` minus the front of `lows` exceeds `limit`, remove the front with the smaller index and set `left` to that index plus one.
4. The best window that ends at `right` has length `right - left + 1`. Update the answer.

Step 3 jumps instead of moving `left` by one. Every start up to the smaller front index gives a window that holds both extremes, so all of those starts are invalid. The two fronts have different indices, because their values differ by more than `limit`, which is at least 0. The front that stays has an index of at most `right`, so the deques never become empty.

This is a trace of the second source example with `limit = 5`. The deque columns show values so that they are easy to read, but the code stores indices.

| `right` | New value | `highs` after the step | `lows` after the step | `left` | Length |
|---|---|---|---|---|---|
| 0 | 10 | 10 | 10 | 0 | 1 |
| 1 | 1 | 1 | 1 | 1 | 1 |
| 2 | 2 | 2 | 1, 2 | 1 | 2 |
| 3 | 4 | 4 | 1, 2, 4 | 1 | 3 |
| 4 | 7 | 7 | 2, 4, 7 | 2 | 3 |
| 5 | 2 | 7, 2 | 2 | 2 | 4 |

**Why it is optimal:** Take $n \ge 2$ and an array whose values are all equal to $c$. The right answer is $n$. Suppose an algorithm answers without reading some element. Changing that element to $c + \texttt{limit} + 1$ makes the full array invalid, but the algorithm would still answer $n$. (If the value range has an upper limit, pick $c$ small enough and a limit that leaves room.) A correct algorithm must therefore read all $n$ elements on such an input, so the worst case is $\Omega(n)$. The deque method matches this bound.

**Complexity:** The time is $O(n)$. Each index enters each deque once and leaves it at most once, so all the inner loops together do at most $2n$ removals. The extra space is $O(w)$, where $w$ is the longest valid window plus the newest element, and this is $O(n)$ in the worst case. A strictly increasing array with a large limit fills `lows` with all $n$ indices.

**Variants:**

- **Length at every right end (source):** The pass already computes `right - left + 1` for every `right`, so `running_lengths` stores each value. The time stays $O(n)$, and the output takes $O(n)$ space.
- **Report the window (bank):** `longest_window_bounds` saves `(left, right)` only when the length is strictly larger than the best so far. The strict test keeps the leftmost window on a tie.
- **Streaming (bank):** `BoundedWindowStream` stores `(position, value)` pairs, because the old array is not available. Each `push` costs amortized $O(1)$ time. A single `push` can cost $O(w)$ when it clears a deque.

**Follow-ups:**

1. **How do you report the running length for each right end?** I emit `right - left + 1` after the shrinking loop. At that moment `left` is the smallest valid start for `right`, so the value is exact. The cost stays $O(n)$. The shrinking loop must run until the window is valid. A known shortcut replaces the `while` with an `if` and never lets the window get smaller. It gives the right maximum, because the window grows only when it is valid, but it gives wrong running lengths. In `longest_bounded_window` the `while` could become an `if` for the same reason, and I keep the `while` so that every step has an exact window.
2. **Why is one deque not enough?** A deque with decreasing values keeps only what the maximum needs, and it throws away small older values. Take `limit = 5` and the windows `[9, 1, 5]` and `[9, 4, 5]`. The decreasing deque holds 9 and 5 for both. The first spread is 8, which is invalid, and the second spread is 5, which is valid. The deque cannot tell them apart, so the minimum needs its own deque.
3. **Which slower approach is still acceptable?** A balanced tree or a pair of heaps works. A sorted multiset of the window gives both extremes, and each insert or delete costs $O(\log n)$, so the total is $O(n \log n)$. Python has no built-in multiset, so I would use a max-heap and a min-heap of `(value, index)` and discard a top whose index is before `left`. That is also $O(n \log n)$ time, with $O(n)$ space. The source calls this acceptable but weaker than the deques.
4. **How do you count all the valid windows?** For a fixed `right`, the valid starts are exactly `left` to `right`, because every smaller window inside a valid one is valid. The count is the sum of the running lengths. It can reach $n(n+1)/2$, so C++ or Java needs a 64-bit integer.
5. **What changes for an endless stream?** The method reads left to right once, so I keep the two deques, the start position and the best length. Memory grows with the current valid window, and it is not bounded when all values stay close together. If the business rule allows it, I would cap the window by a count or by time and also expire fronts that are too old.
6. **What about the largest square in a matrix?** If a square of side $s$ is valid, then a smaller square inside it is valid, so I can binary search on $s$. For one side length, I compute the maximum and minimum of every $s \times s$ square with fixed-size window passes along the rows and then the columns. That check costs $O(RC)$ for an $R \times C$ matrix, so the total is $O(RC \log \min(R, C))$. The question u060 is a different square problem with ones and zeros, and it uses dynamic programming.

**Pitfalls:**

- Writing `>=` in the shrinking test rejects a spread equal to `limit`. The array `[1, 5, 9]` with `limit = 4` shows the bug.
- Updating the answer before the shrinking loop counts invalid windows.
- Moving `left` without removing expired fronts leaves an old extreme in place. If you move `left` one step at a time, remove a front when its index equals `left`, and check both deques.
- Setting `left` past the newer front instead of the older one skips valid windows.
- Resetting the window to the new element after a violation is wrong. In `[10, 1, 2, 4, 7, 2]` with `limit = 5`, the value 7 removes only the 1.
- Recomputing `max` and `min` of the window at each step costs $O(n^2)$ time.
- In C++ or Java, the difference of two values fits in 32 bits under the stated limits. If negative values are allowed, it can overflow, so use 64 bits.
- Popping equal values or keeping them both give correct answers. Popping them keeps the deques shorter.

**How to say it in the interview:** Aim to finish the base problem in about 15 minutes, so that time is left for the reported follow-ups.

1. "Every pair is within the limit exactly when the maximum minus the minimum is within the limit. I will confirm that a spread equal to the limit counts."
2. "Checking every window costs $O(n^2)$. If a window is invalid, every larger window around it is invalid, so I can use two pointers that only move right."
3. "I need the maximum and the minimum of a moving window. A new value makes every older value that is not larger useless for the maximum, and the same idea works for the minimum."
4. "I keep two deques of indices, one with decreasing values and one with increasing values. The fronts are the two extremes." Write the code while saying this.
5. "When the spread is too large, I drop the older front and start just past it. Each index enters and leaves each deque once, so the time is $O(n)$."
6. "I will trace the second example, and then test a single element, `limit = 0` and a spread equal to the limit. If you want the length at every right end, I can return it from the same loop."
