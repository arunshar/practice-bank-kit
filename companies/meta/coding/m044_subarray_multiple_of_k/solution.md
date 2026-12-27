# m044 solution: Subarray whose sum is a multiple of k

**Clarifying questions:**

- Do you want a yes or no answer, or the subarray itself? I assume yes or no first.
- Does a sum of 0 count as a multiple? I assume that it does.
- Can values be negative, and can `k` be 0? I allow negative values and require `k` to be at least 1.
- How long can the list be? I plan for about $10^5$ values, so a quadratic method is too slow.

**Brute force:** Fix each start, extend the end one step at a time, and keep a running sum. Return `True` when the length is at least 2 and the sum is divisible by $k$. This takes $O(n^2)$ time and $O(1)$ extra memory.

**Optimal approach:** I use prefix sums with a hash map from each remainder to its first position.

Let $P_j$ be the sum of the first $j$ elements, with $P_0 = 0$. The subarray from index $i$ to $j - 1$ has the sum $P_j - P_i$ and the length $j - i$.

The key insight is that $P_j - P_i$ is a multiple of $k$ exactly when $P_i$ and $P_j$ leave the same remainder after division by $k$. So I look for two equal remainders that are at least 2 positions apart. For a fixed $j$, the earliest position with the same remainder gives the longest subarray. If that one is too short, every other one is too short as well. One stored position per remainder is therefore enough.

1. Start the map as `{0: 0}`, because zero elements have the sum 0.
2. For each end $j$, update the running remainder.
3. If the remainder is new, store $j$.
4. If it was seen first at $i$, return `True` when $j - i \ge 2$. Otherwise keep $i$ and continue.

Here is a trace for `[5, 3, 4, 1]` with $k = 7$. The remainders at positions 0 to 3 are 0, 5, 1 and 5. The remainder 5 appears at positions 1 and 3, so `nums[1:3] = [3, 4]` works.

**Why it is optimal:** The scan stops after at most $2k$ values. Among the positions 0 to $2k$, the $k + 1$ even positions cannot all have different remainders. Two of them match, and they are at least 2 apart. So the scan reads at most $\min(n, 2k)$ values.

This count is the best possible when $2 \le n < 2k$. The list `[0, 1, 0, 1, ...]` of length $n$ gives `False`, because each remainder appears only at neighboring positions. Suppose an algorithm answers `False` without reading position $i$. I can change that value so that it and one neighbor add up to $k$. The right answer becomes `True`, but the algorithm still says `False`. So every correct algorithm must read all $n$ values of that list.

When $n \ge 2k$, a yes or no function could return `True` from the length alone. The loop does not need that special case. I make no claim that the memory use is the minimum.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `has_multiple_subarray` | $O(\min(n, k))$ expected | $O(\min(n, k))$ |
| `find_multiple_subarray` | $O(\min(n, k))$ expected | $O(\min(n, k))$ |
| `has_multiple_subarray_of_length` with minimum $L$ | $O(\min(n, kL))$ expected | $O(\min(n, k))$ |
| `shortest_multiple_subarray` | $O(n)$ expected | $O(\min(n, k))$ |

In an interview, $O(n)$ time and $O(\min(n, k))$ memory is a good short answer. The word "expected" assumes constant-time hash lookups on average. The bounds also treat one addition and one remainder as constant time.

**Variants:**

- **Return the subarray:** The map already holds the start, so I return `(i, j)`. The scan stops at the smallest end that works, and the first stored position is the smallest start for that end.
- **Any minimum length:** I replace 2 with $L$ in the length check. The even-position argument becomes one about positions $0, L, 2L, \dots, kL$, so the scan stops after at most $kL$ values.
- **Shortest subarray:** Now I need the latest matching position, so I overwrite the stored value. I must not use position $j - 1$, because that gives length 1. So I add each position to the map one step late. The scan can stop when it finds length 2, because nothing shorter is allowed.

**Follow-ups:**

1. **What if `k` is 0 or negative?** The multiples of $-k$ and $k$ are the same, so I use $|k|$. For $k = 0$ the only multiple is 0, and a remainder by 0 is undefined. In that case I use the full prefix sum as the map key and look for two equal prefix sums at least 2 apart. The $2k$ bound no longer applies, so this takes $O(n)$ expected time and $O(n)$ memory.
2. **What goes wrong in C++ or Java?** The `%` operator gives a negative remainder when the left side is negative. Then -1 and 2 look different for $k = 3$, although they belong together. I write `((r % k) + k) % k`. I also do the addition in 64 bits and store only the remainder, so the running value stays small.
3. **When is the answer certain?** It is certain when $n \ge 2k$, by the argument above. The bound is tight, because `[0, 1, 0, 1, ...]` with $2k - 1$ values gives `False`. The tests check both sides of this limit.
4. **What if values arrive one at a time?** I keep the map, the position and the running remainder. Each new value costs $O(1)$ expected time. Once the answer is `True`, it stays `True`, because old subarrays do not disappear. I can then drop the map.
5. **How would you count all of them?** I store how many times each remainder has occurred. I add each position to the map one step late, so that length 1 never counts. For each end, I add the stored count for its remainder. This takes $O(n)$ expected time. Entry m016 covers the count without the length rule.
6. **Would a sliding window work for nonnegative values?** The usual window does not work, because there is no single target sum. The sum may be $k$, $2k$ or any other multiple. When the sum passes $k$, the window cannot tell whether to grow toward $2k$ or to shrink back. Take $k = 5$ and a window `[3, 4]` with the sum 7. If the next value is 3, the window must keep both elements to reach 10. If the next value is 1, it must drop the 3 to reach 5. The right move depends on a value that it has not read yet.

**Pitfalls:**

- Leaving out `{0: 0}` misses subarrays that start at index 0, such as `[2, 3, 5]` with $k = 10$.
- Overwriting the first position breaks the base problem. For `[1, 5, 0]` with $k = 5$, the remainders are 0, 1, 1 and 1. The answer needs position 1, and an overwrite replaces it with 2.
- A set of remainders without positions accepts `[7, 3]` with $k = 7$, because it cannot check the length.
- Testing `if remainder in map and map[remainder]` fails for position 0, because 0 counts as false in Python.
- Checking only whether the sum equals $k$ misses 0 and the larger multiples.

**How to say it in the interview:**

1. "I will confirm three rules: the length is at least 2, a sum of 0 counts, and `k` is positive."
2. "Brute force tries every start and end in quadratic time. I want one pass."
3. "A subarray sum is the difference of two prefix sums. It is a multiple of `k` exactly when both prefix sums have the same remainder."
4. "I store the first position of each remainder, starting with remainder 0 at position 0. If I see a remainder again at least 2 positions later, I return true."
5. "I will trace `[5, 3, 4, 1]` with 7, and then `[7, 3]` with 7 to show that a single element does not count."
6. "This is linear time, with at most `k` entries in the map. If you want the subarray, I return the stored position and the current one."
