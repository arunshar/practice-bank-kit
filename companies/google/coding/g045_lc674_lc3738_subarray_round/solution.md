# g045 solution: longest increasing subarray, then one replacement

**Clarifying questions:**

- Is the run strictly increasing or non-decreasing? Does that change in Part 2?
- Can the replacement be any integer, or must it come from a fixed range? Can it be a real number?
- Is the change "at most one", so that zero changes is allowed?
- Should I return a length or the indices of the run? How should ties break?
- What should an empty array return, and how large can `n` get?

**Brute force:**

For Part 1, check every subarray and test each adjacent pair. That costs $O(n^3)$, or $O(n^2)$ when each start extends until the first break. For Part 2, try each index `i` and each useful replacement value, then rescan. The useful values are the neighbors `nums[i-1]` and `nums[i+1]` (or their plus-one and minus-one versions in the strict case). That costs $O(n^2)$.

**Optimal approach:**

Part 1 is one pass. Keep `cur`, the length of the valid run that ends at the current index. When `nums[i-1] < nums[i]`, the run grows by one. Otherwise it restarts at `1`. Track the largest `cur` you see.

Part 2 uses two arrays. `left[i]` is the length of the valid run that ends at `i`, and `right[i]` is the length of the valid run that starts at `i`. Then treat each index `i` as the one you replace, and take the best of three cases:

1. The replaced element joins the run on its left, for length `left[i-1] + 1`.
2. The replaced element joins the run on its right, for length `right[i+1] + 1`.
3. The replaced element bridges both runs, for length `left[i-1] + 1 + right[i+1]`. This case is valid only when some value fits between the two neighbors, which for non-decreasing means `nums[i-1] <= nums[i+1]`.

The key insight is that a single replacement only matters at the place where it sits. Every other pair keeps its original values, so the run on each side of the change is already known from the precomputed arrays. Cases 1 and 2 always work, because an unbounded integer can always be chosen to fit one neighbor.

The same code solves every variant through two small tests. `ok(a, b)` says whether two kept neighbors are valid, and `bridge(a, b)` says whether a replaced value can sit between `a` and `b`.

**Why it is optimal:**

Any correct algorithm must read every element. If it skipped `nums[j]`, an adversary could set that value to break or extend the longest run, and the answer would change. So $\Omega(n)$ time is a lower bound, and both parts meet it.

**Complexity:**

Part 1 runs in $O(n)$ time and $O(1)$ space. Part 2 with the two arrays runs in $O(n)$ time and $O(n)$ space. The two-state DP below brings Part 2 down to $O(1)$ space.

**Variants:**

- **Non-decreasing with no change:** Use `ok(a, b) = a <= b` in the Part 1 scan.
- **Strict with one integer replacement:** Use `ok(a, b) = a < b` and `bridge(a, b) = b - a >= 2`. A gap of exactly one, such as `3` then `4`, leaves no integer strictly between them. So `[1, 2, 3, 3, 4, 5]` gives `4`.
- **Strict with one real replacement:** Use `bridge(a, b) = a < b`, because a midpoint always exists. The same array gives `6`.
- **Return the location:** Keep the start index of the current run. When the run breaks, move the start to `i`. Update the best only on a strictly longer run, so the first longest run wins ties.

**Follow-ups:**

- **Compare approaches:** The brute force is $O(n^2)$ or worse. The left and right arrays give $O(n)$ time and $O(n)$ space, and they are the easiest version to explain and test. The two-state DP gives $O(n)$ time and $O(1)$ space.
- **$O(1)$ space:** Keep three states for the run ending at `i`. `keep` uses no change. `used_here` replaced `nums[i]` itself, and the best value to put there is `nums[i-1]`, because the smallest valid value leaves the most room for later elements. `used_before` used a change earlier and still ends on the real `nums[i]`. Each state updates from the three states at `i-1` in constant time. The code is `longest_non_decreasing_one_change_dp`.
- **At most `k` replacements:** The left and right arrays no longer work, because the changes interact. One clean framing is that the kept elements inside a window must form a non-decreasing subsequence, and the replaced elements fill the gaps. For the non-decreasing case with unbounded integers, a window `[l, r]` is valid when its length minus its longest non-decreasing subsequence is at most `k`. Checking one window from scratch costs $O(n \log n)$ with patience sorting, so checking all $O(n^2)$ windows costs $O(n^3 \log n)$. A valid window stays valid when you drop an element from either end, so a two-pointer scan needs only $O(n)$ window checks. That brings the cost down to $O(n^2 \log n)$. For small `k` a DP over (index, changes used, last value class) is a practical answer. State honestly that a linear solution for general `k` is not the expected answer.
- **Streaming:** Part 1 needs only the previous value and `cur`. The DP version of Part 2 also needs only the previous value and the three states, so it works in one pass with $O(1)$ memory.

**Pitfalls:**

- Arrays of length 0, 1 and 2. In Part 2, any array of length 2 or less returns its own length.
- Forgetting the zero-change case. Take `max(left)` before you look at replacements.
- Checking the bridge with `nums[i-1] <= nums[i]` when it should compare `nums[i-1]` with `nums[i+1]`.
- Using `a < b` as the strict bridge test with integer values. Integers need `b - a >= 2`.
- Off-by-one errors at the ends. Index `0` has no left run, and index `n-1` has no right run.
- Assuming the answer is `max_run + 1` capped at `n`. That misses the bridge case, as `[1, 2, 9, 4, 5]` shows with an answer of `5`.
- In the DP, forgetting the run of length 2 made by replacing `nums[i-1]` with a very small value and keeping `nums[i]`. The randomized test caught this case in an early draft.

**How to say it in the interview:**

1. Restate Part 1, confirm strict versus non-strict, and confirm that an empty array returns `0`.
2. Give the one-pass scan with a running length, note that it is $O(n)$ time and $O(1)$ space, and code it.
3. For Part 2, say that a single replacement only affects the two pairs next to it, so the runs on each side are fixed.
4. Precompute `left` and `right`, then list the three cases for each replaced index and state the bridge condition.
5. Walk through `[1, 0, 3, 4, 5, 2, 3]` to show the answer of `5`, then test the edge cases.
6. Offer the $O(1)$-space DP and the strict-integer bridge rule as follow-ups, and explain why `k` changes need a different idea.

**Source note:** The record gives no example for the exact LC 3738 statement. The Part 2 examples here are worked out by hand and checked against a brute force in `test_solution.py`.
