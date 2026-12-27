# m064 solution: Subarray that sums to a target

This is the family of "Subarray Sum Equals K" (LeetCode 560) and "Maximum Size Subarray Sum Equals k" (LeetCode 325). The source's own solution uses the same method as part 1 here, and its example is correct.

**Clarifying questions:**

- Do you want a yes or no answer, the longest length, or the block itself? The report is unclear on this point, so ask it first.
- Can values be negative or zero? This decides whether a sliding window works.
- Does an empty block count when the target is 0? I assume that it does not.
- What should I return when no block matches? I use `False` for existence and 0 for the length.
- How large are `n` and the values? The answer decides the integer type in C++ or Java.

**Brute force:** Fix each start and extend the end one step at a time while you keep a running sum. Compare the sum with the target at every step. This takes $O(n^2)$ time and $O(1)$ extra space. With $n = 2 \cdot 10^5$ there are about $2 \cdot 10^{10}$ blocks, which is too slow.

**Optimal approach:** Let $P_j$ be the sum of the first $j$ elements, with $P_0 = 0$. The block from index $i$ to index $j - 1$ has the sum $P_j - P_i$. The block sums to the target exactly when $P_i = P_j - target$. So each end $j$ needs one lookup: did an earlier prefix sum equal $P_j - target$?

- **Existence:** Keep a set of the earlier prefix sums, and start it with 0. For each element, update the running sum, look up `running - target`, and then add the running sum to the set.
- **Longest length:** Replace the set with a map from each prefix sum to the first position where it appeared. The earliest start gives the longest block for a fixed end. Never overwrite a stored position.

Here is a trace of the source example, `[1, 2, -1, 4, 0]` with target 3, for the longest length:

| $j$ | $P_j$ | Look up $P_j - 3$ | First position | Length |
|---|---|---|---|---|
| 1 | 1 | -2 | none | none |
| 2 | 3 | 0 | 0 | 2 |
| 3 | 2 | -1 | none | none |
| 4 | 6 | 3 | 2 | 2 |
| 5 | 6 | 3 | 2 | 3 |

Part 1 stops at $j = 2$ with `True`. Part 2 continues and returns 3.

**Why it is optimal:** Take a list of $n$ zeros and target 1, where the correct answer is `False`. Suppose an algorithm skips one element. Changing that element to 1 makes the answer `True`, but the algorithm sees the same input and still says `False`. So a correct deterministic algorithm must read all $n$ elements of this list, and $\Omega(n)$ time is needed in the worst case. The same list proves the bound for the longest length. The method matches this bound in expected time. I do not claim that $O(n)$ space is optimal, because the brute force uses less space and more time.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `has_subarray_with_sum` | $O(n)$ expected | $O(n)$ |
| `longest_subarray_bounds` and `longest_subarray_length` | $O(n)$ expected | $O(n)$ |
| `longest_length_nonnegative` | $O(n)$ worst case | $O(1)$ |
| `answer_from_text` | $O(n)$ expected, for numbers of bounded length | $O(n)$ |

The word "expected" is there because a hash table can have many collisions on a bad input.

**Variants:**

1. **Longest length:** The map of first positions solves it, as shown above. The loop cannot stop early at the first match, because a later end may give a longer block.
2. **Return the block:** Store `(start, end)` whenever the length is strictly larger. Ends are visited from left to right, so the first block of a given length also has the smallest start.
3. **No negative values:** Use a sliding window. Add the right element, and remove elements from the left while the sum is above the target. With no negative values, moving the left edge right never raises the sum. So the window holds the smallest start whose sum is at most the target. If any block with this end hits the target, the longest such block starts exactly there. Each element enters once and leaves at most once. A negative target returns 0 at once, because the shrink loop would run past an empty window.

**Follow-ups:**

1. **Endless stream:** The existence code already reads one number at a time, so it can report after each number in $O(1)$ expected time. Once the answer is `True`, it stays `True` and the set can be dropped. Until then the set grows with the number of distinct prefix sums. If memory is limited, ask whether only blocks of at most $W$ elements matter. In that case, store the latest position of each prefix sum and drop positions that are more than $W$ behind, which needs $O(W)$ space.
2. **Shortest block:** Store the latest position of each prefix sum and overwrite it every time. Keep the minimum length. The latest start gives the shortest block for a fixed end.
3. **Number of blocks:** Store how many times each prefix sum has appeared. Add the count of `running - target` to the total at each step, and then raise the count of `running`. This is question m016 in this bank.
4. **Integer sizes:** A prefix sum can reach $2 \cdot 10^5 \cdot 10^9 = 2 \cdot 10^{14}$ in absolute value. Subtracting the target can reach $3 \cdot 10^{14}$. A 32-bit integer overflows, and a signed 64-bit integer has plenty of room. Python integers do not overflow.
5. **Worst-case guarantee:** If many prefix sums collide in the hash table, the total can reach $O(n^2)$. Replace the hash table with a balanced search tree. Each lookup then takes $O(\log n)$, and the total is $O(n \log n)$ in the worst case. Another choice is to sort the pairs (prefix sum, position) and match each value $v$ with $v + target$ by a merge. Compare the first position of $v$ with the last position of $v + target$. This gives the longest block for that pair when the second position is larger. Sorting also suits data that does not fit in memory.

**Pitfalls:**

- Forgetting the starting prefix sum of 0 loses every block that begins at index 0.
- Adding the current prefix sum before the lookup makes target 0 match an empty block.
- Overwriting the first position in the map gives a block that is too short.
- Using a sliding window with negative values fails. On `[1, -1, 5, -2, 3]` with target 3, the window drops elements at the 5 and never gets the block of length 4 back.
- Looking up `target - running` is a sign error. The correct lookup is `running - target`.
- Testing `if start:` in Python treats position 0 as missing. Use `is not None`.

**How to say it in the interview:**

1. "I want to confirm the output first. Do you want a yes or no answer, or the longest length? I will also assume that an empty block does not count."
2. "The direct solution tries every start and end with a running sum. It takes quadratic time, which is too slow for two hundred thousand elements."
3. "A block sum is the difference of two prefix sums. For each end, I need to know whether an earlier prefix sum equals the current one minus the target."
4. "A hash set answers that in constant expected time. I start it with 0, and I add the current sum only after the lookup."
5. "For the longest length, I change the set to a map that keeps the first position of each prefix sum, and I scan the whole list."
6. "I will trace 1, 2, -1, 4, 0 with target 3. Then I will check target 0, a single element and a list with no match. The time is linear in expectation and the space is linear."
