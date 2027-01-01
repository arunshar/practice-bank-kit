# u127 solution: Which prefixes 1 to k sit together in a permutation

**Clarifying questions:**

- Is `p` guaranteed to be a permutation of 1 to `n`? I assume yes, and I reject anything else.
- Does the leftmost character stand for `k = 1`? I assume yes.
- How large is `n`? The stated limit is 200,000, so a quadratic scan is too slow.
- Do you want only the string, or the subarrays too? The same loop gives both.

**Brute force:** For each `k`, slide a window of length `k` over `p` and compare its sorted contents with 1 to `k`. There are $O(n^2)$ windows and each comparison costs up to $O(n \log n)$, so the total is $O(n^3 \log n)$. A better baseline looks up the positions of 1 to `k` again for each `k`, and it costs $O(n^2)$.

**Optimal approach:** Look at positions in place of windows. Record the index of every value. For a given `k`, let `left` be the smallest index among the values 1 to `k`, and let `right` be the largest.

Any subarray that holds all of 1 to `k` must cover the span from `left` to `right`. That span already contains the `k` wanted values. It contains nothing else exactly when its length is `k`. So character `k` is `1` if and only if `right - left + 1 == k`.

When `k` grows by one, only one new index joins the group. The code updates `left` with a `min` and `right` with a `max`, so each step takes constant time.

Here is the trace for `[3, 1, 4, 2, 5]`. The values 1 to 5 sit at the indices 1, 3, 0, 2, 4.

| k | new index | left | right | length | character |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 1 | 1 | 1 |
| 2 | 3 | 1 | 3 | 3 | 0 |
| 3 | 0 | 0 | 3 | 4 | 0 |
| 4 | 2 | 0 | 3 | 4 | 1 |
| 5 | 4 | 0 | 4 | 5 | 1 |

**Why it is optimal:** The output has $n$ characters, and writing them takes $\Omega(n)$ time. The algorithm runs in $O(n)$ time, so no method is faster by more than a constant factor.

**Complexity:** The time is $O(n)$ and the extra space is $O(n)$ for the index table.

**Variants:**

- **Report the subarrays:** The pair `(left, right)` is the answer when the length test passes. It is the only possible subarray, because each value has one position. `balanced_prefix_string` is built on this function.
- **Tight memory:** Start with a window on the value 1. At each step, extend the window by one entry toward the smaller neighbor, and track the largest value inside. The window of size `k` is a valid block exactly when its largest value is `k`. This works for the following reason. Suppose 1 to `k` fill a block and the current window lies inside that block but does not fill it. Then at least one neighbor is in the block and is at most `k`, while a neighbor outside the block is larger than `k`. The smaller neighbor is therefore in the block, so the window reaches exactly that block at size `k`. The time is $O(n)$ and the extra space is $O(1)$ apart from the output. A full check for repeated values would need more memory or a changed input, so the caller promises distinct values.
- **Repeated values:** A value no longer has one position, so the `min` and `max` argument fails. A valid block holds exactly one 1, and its maximum equals its length. First take the blocks whose maximum is at or to the right of their 1. Scan the right end across the array, and keep the maximum since the latest 1. That maximum fixes the length, so there is one candidate block per right end. The candidate passes if its values are distinct and its sum is $m(m+1)/2$ for length $m$. That is the smallest possible sum of $m$ distinct positive integers, and only 1 to $m$ reach it. Run the same scan on the reversed array for blocks whose maximum is to the left. The time is $O(n)$ on average with a hash map, and the space is $O(n)$.
- **Lights in a row:** After step $t$, exactly $t$ different lights are on. They are the lights 1 to $t$ exactly when the largest lit number is $t$. I keep a running maximum and count the steps where it equals the step number. The time is $O(n)$. The running maximum needs $O(1)$ extra space, and the permutation check in `count_aligned_steps` uses $O(n)$.

**Follow-ups:**

1. **Fixed characters:** The first and the last are always `1`. The value 1 alone is a block of length one, and the whole array holds 1 to `n`. For `n >= 3`, every other character can be `0`. For example, put 1 first, 2 last, and the rest between them. This gives a useful sanity check on the output.
2. **Input piece by piece:** It works when the index of value 1 arrives first, then the index of value 2, and so on. Character `k` depends only on the smallest and largest index among the first `k` values. In that order, the program keeps two numbers and prints each character in $O(1)$ time. If the array entries arrive from left to right, this does not work directly, because the value 1 may come last.
3. **Effect of a swap:** Suppose the swapped values are `x < y`. For `k < x` neither value is in the group, and for `k >= y` both are, so the set of indices is the same as before. Only the characters from `x` to `y - 1` can change. With stored prefix minimum and maximum indices, I recompute just that range in $O(y - x)$ time. This can still be linear. Swapping the ends of `1, 2, ..., n` with `n >= 4` turns the characters for `k = 2` to `n - 2` from `1` into `0`, so any method that rewrites the string must touch them all.
4. **Relation to the lights variant:** Read `order` as the array. A step $t$ counts when the first $t$ entries are the values 1 to $t$, so the block must start at index 0. In the base problem the block may start anywhere, so I need both ends of the span, and the table of positions gives me both. With the start fixed at index 0, the length of the block is the step number, and the maximum alone decides.
5. **Count of all runs a to b:** For distinct values, a subarray is a run exactly when its maximum minus its minimum equals `right - left`. Sweep `right` across the array. For each `left`, store `max - min - (right - left)`, which is never negative. Two monotonic stacks turn the changes in maximum and minimum into range additions on a segment tree. The tree stores its minimum value and how many times that minimum occurs. The entry at `left = right` is always 0, so the count of zeros over `left <= right` is the number of runs that end at `right`. The total time is $O(n \log n)$. I describe this one and do not code it here.

**Pitfalls:**

- The length is `right - left + 1`. Leaving out the `+ 1` is the most common slip.
- Indices can start at 0 or at 1, but use one choice everywhere. The span length does not change when every index shifts by one, and mixing the two choices breaks it.
- Do not reset `left` and `right` for each `k`. They carry over, and a reset brings back the quadratic cost.
- A zero or negative value would index from the end of a Python list without an error. Check the range before you write to the index table.
- Append characters to a list and join them at the end. Repeated string concatenation can cost quadratic time.
- In the low memory version, treat a missing neighbor as larger than every value.
- In the repeats variant, the sum test alone is not enough. The block `[2, 2, 2]` has sum 6, the same as `[1, 2, 3]`, so the distinctness test is needed too. The list `[2, 7, 3, 1, 6, 2]` has length 6 and sum 21, and it catches an off-by-one in that test.

**How to say it in the interview:**

1. "I will restate the task. For each `k`, I need to know whether the values 1 to `k` sit next to each other in some order."
2. "The direct way checks every window, and that is at least quadratic. I will look at the positions of the values."
3. "Any valid subarray must cover the smallest and the largest position among 1 to `k`. That span has no extra value exactly when its length is `k`."
4. "Moving from `k` to `k + 1` adds one position, so I keep a running minimum and maximum. The whole thing is linear."
5. "I will code it, then trace `[2, 4, 1, 3]` and expect `1001`. I also check that the first and last characters are `1`."
6. "If memory matters, I can grow a window outward from the value 1 toward the smaller neighbor and drop the index table."
