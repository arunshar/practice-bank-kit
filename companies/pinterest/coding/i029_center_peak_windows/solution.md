# i029: Windows that are monotonic from the center (solution)

**Clarifying questions:**

- Does "monotonic from the center" mean that values fall on both sides of the middle, or does a valley also pass?
- Must every step on each side go down, or is it enough that the middle is the largest value?
- Do equal neighbors pass?
- What is the center when `k` is even?
- Do you want one answer per full window, one per position, or only a count?

An online assessment has nobody to answer these questions. In that case, read the sample tests first and pick the reading that matches them.

**Brute force:** Take each window and check its $k - 1$ neighboring pairs. The left pairs must rise and the right pairs must fall. There are $n - k + 1$ windows, so the time is $O(nk)$ and the extra space is $O(1)$ beyond the output. This is a fine first version when time is tight, and it is a good reference for testing.

**Optimal approach:** Neighboring windows compare the same pairs again and again. The key insight is that a window passes when its middle has a long enough run on each side, and the runs do not depend on `k`.

1. Let `left[i]` be the number of steps you can walk left from `i` while the values keep strictly falling. If `values[i] > values[i - 1]`, then `left[i] = left[i - 1] + 1`. Otherwise it is 0.
2. Let `right[i]` be the same count for a walk to the right. Fill it from right to left.
3. Let $h = (k - 1) / 2$. The window with middle $i$ passes exactly when `left[i] >= h` and `right[i] >= h`.

For `[1, 3, 5, 4, 2, 6, 1]`, `left` is `[0, 1, 2, 0, 0, 1, 0]` and `right` is `[0, 0, 2, 1, 0, 1, 0]`. With $k = 5$ we need 2 on both sides, and only the value 5 at index 2 has that. The window that starts at index 0 is the only one that passes.

**Why it is optimal:** Take $k \ge 3$ and $n \ge k$. Build a list from mountains of width $k$, where each mountain shares its lowest edge value with the next one. The mountains cover more than half of the list, and each covered value lies in a window whose answer is `True`. Suppose a deterministic algorithm skips one covered value. We can change that value to equal a neighbor in the same mountain. That answer becomes `False`, but the algorithm sees no difference, so it is wrong on one of the two lists. The algorithm must therefore read more than $n/2$ values in this case, which gives $\Omega(n)$ time.

**Complexity:** The time is $O(n)$ for any `k`. The extra space is $O(n)$ for the two run arrays. Follow-up 1 reduces the extra space to $O(1)$.

**Variants:**

1. **Valley, either shape, or ties allowed:** The same runs work with another comparison. Use $<$ for a valley, and use $\ge$ or $\le$ when ties are allowed. For "either", compute the peak answer and the valley answer separately and join them with "or". Mixing the two inside one window is wrong, because the slope `1 2 3` would then pass.
2. **The middle is only the largest value:** For each position, find the nearest position on each side whose value is at least as large. The window passes when both blockers lie outside it. A stack of waiting positions finds all blockers on one side in $O(n)$, because each position enters and leaves the stack at most once. Equal values block each other, so I run one pass per side with `<=`.
3. **Even window sizes:** Replace the two copies of $h$ by the real side lengths. A center at offset $c$ needs `left >= c` and `right >= k - 1 - c`. The base function is the case $c = (k - 1) / 2$.
4. **One answer per position:** Near an end, ask only for the steps that exist. The left side needs $\min(h, i)$ steps and the right side needs $\min(h, n - 1 - i)$ steps. With $k = 3$, this finds the strict local maxima when missing neighbors count as negative infinity.

**Follow-ups:**

1. **Values arrive one at a time:** Keep the length of the current strict fall and the length of the strict rise just before it. The latest window passes when the fall has length exactly $h$ and the rise has length at least $h$. A longer fall means that the peak is already left of the middle. A tie resets both counts. Each `add` takes $O(1)$ time, and the state has a fixed number of fields. The case $k = 1$ passes on each value and needs its own branch.
2. **Many window sizes:** Let $r_i$ be the smaller of `left[i]` and `right[i]`. Position $i$ is a passing middle for size $k$ exactly when $r_i \ge h$. Count how many positions have each radius and add the counts from the largest radius down. The setup takes $O(n)$, and each size then takes $O(1)$. A radius never reaches past the list, so a size that does not fit returns 0.
3. **One value changes:** Only windows that contain the changed position can change, so at most $k$ answers are affected. Those windows cover at most $2k - 1$ values. Running the same method on that slice takes $O(k)$ time.
4. **NumPy is allowed:** Compute `d = np.diff(values)`, then make one 0/1 array for `d > 0` and one for `d < 0`. Take a cumulative sum of each. A window passes when its first $h$ steps contain $h$ rises and its last $h$ steps contain $h$ falls, and both counts are differences of the cumulative sums. This takes $O(n)$ time. I describe it here and did not include or run NumPy code.

**Pitfalls:**

- The maximum in the middle is not enough for the base reading. In `[2, 1, 5, 0, 1]`, 5 is the largest value but the sides are not monotonic.
- $h$ counts steps, so it is $(k - 1) / 2$ for odd $k$. Using $k / 2$ rounded up asks for one step too many.
- The result has $n - k + 1$ entries, and the entry at index `s` belongs to the middle `s + h`.
- A negative index in Python reads from the end of the list. Loop over full windows only, so that the middle never goes out of range.
- In the streaming version, testing `fall >= h` is wrong, because the peak has then moved left of the middle.
- The assessment also has other implementations to finish. Submit the simple version first if the fast one is not ready.

**How to say it in the interview:**

1. "The phrase is ambiguous, so I will state my reading. The middle value is a peak, and the values strictly fall on both sides."
2. "I will return one boolean per full window, and I will take odd `k` so that the middle is one position."
3. "The direct check compares $k - 1$ pairs per window, which is $O(nk)$. Neighboring windows repeat most of those comparisons."
4. "For each position I will store how far the values keep falling to the left and to the right. Two passes fill both arrays."
5. "A window passes when both numbers at its middle are at least half the window, so the total time is $O(n)$."
6. "I will test a tie, `k = 1`, a window larger than the list, and a case where the middle is the maximum but the sides are not monotonic."
