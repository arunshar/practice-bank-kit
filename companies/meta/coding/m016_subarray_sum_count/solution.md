# m016 solution: Count subarrays whose sum equals k

**Clarifying questions:**

- Can values be negative or zero? The source says negatives are allowed, and this decides which methods are correct.
- Does the empty subarray count when `k` is 0? I assume it does not.
- Do you want the count, the longest length or the subarrays themselves? The base problem wants the count.
- How long can the list be? I plan for about $10^5$ values, so a quadratic method is too slow.

**Brute force:** Fix each start, extend the end one step at a time, and keep a running sum. Add 1 whenever the sum equals $k$. This takes $O(n^2)$ time and $O(1)$ extra memory. The source says that brute force does not work, but that wording is misleading. The method gives the right answer with negative values too, and its only problem is speed.

**Optimal approach:** I use prefix sums with a hash map of counts.

Let $P_j$ be the sum of the first $j$ elements, with $P_0 = 0$. The subarray from index $i$ to $j - 1$ has the sum $P_j - P_i$. So the sum equals $k$ exactly when $P_i = P_j - k$.

The key insight is that the question about subarrays becomes a question about pairs of prefix sums. For each end $j$, I need the number of earlier cut points $i < j$ with $P_i = P_j - k$. A hash map from each prefix sum to its number of occurrences answers this in one lookup.

1. Start the map as `{0: 1}`, because $P_0 = 0$ is a valid cut before the first element.
2. For each value, add it to the running prefix sum.
3. Add `seen[prefix - k]` to the answer.
4. Then add the current prefix sum to the map.

The third source example shows the method. For `[3, 4, -7, 1, 2, -1]` the prefix sums are 0, 3, 7, 0, 1, 3 and 2. With $k = 0$ I need pairs of equal prefix sums. The value 0 appears twice and the value 3 appears twice, so the answer is 2.

**Wrong source example:** The source prints 4 for that input. Direct enumeration in the tests also gives 2, from `[3, 4, -7]` and `[4, -7, 1, 2]`. I kept the code correct and put the answer 2 in the tests.

**Why it is optimal:** Any correct algorithm must read all $n$ values. Suppose it skips the value $x$ at position $i$, and fix all the other values. Subarrays without position $i$ contribute the same amount whatever $x$ is. If $x = k$, the subarray that holds only $x$ counts, so the subarrays that contain $i$ contribute at least 1. If $x$ is large enough, none of them sums to $k$, and they contribute 0. The two inputs have different answers, and the algorithm cannot tell them apart. The lower bound is therefore $\Omega(n)$, and the hash map method matches it in expectation.

This argument covers time only. I do not claim that $O(n)$ memory is the minimum.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `count_subarrays_with_sum` | $O(n)$ expected | $O(n)$ |
| `longest_subarray_with_sum` | $O(n)$ expected | $O(n)$ |
| `count_subarrays_divisible_by` | $O(n)$ expected | $O(\min(n, k))$ |
| `count_subarrays_with_sum_nonnegative` | $O(n)$ worst | $O(1)$ |

The word "expected" assumes that hash lookups take constant time on average. Many collisions could push a hash map toward $O(n^2)$ in total. Sorting the prefix sums or using a balanced tree gives $O(n \log n)$ in the worst case. These bounds also treat one addition as constant time.

**Variants:**

- **Longest subarray:** Store the first position of each prefix sum, and never overwrite it. The earliest cut gives the longest subarray for a fixed end. The map starts as `{0: 0}`, because zero elements have the sum 0.
- **Divisible sums:** $P_j - P_i$ is a multiple of $k$ exactly when both prefix sums leave the same remainder. So the map counts remainders. Python's `%` returns a value from 0 to $k - 1$ for positive $k$. C++ and Java can return a negative remainder, so there you write `((r % k) + k) % k`.
- **No negative values:** Extending a window never lowers its sum, and shrinking it never raises the sum. So a window can count the subarrays with sum at most $L$: for each end, every start from the left edge to the end works. The answer is $\text{atMost}(k) - \text{atMost}(k - 1)$. The subtraction is needed because of zeros. A plain window that adds 1 on each match finds only one of the two answers in `[0, 3]` with $k = 3$.

**Follow-ups:**

1. **Which tests would you propose?** I would group them by the bug that each one catches.
   - The empty list with $k = 0$ must give 0, and it catches code that counts the empty subarray.
   - One element equal to $k$ gives 1, and it catches a missing `{0: 1}` entry.
   - All zeros with $k = 0$ gives $n(n+1)/2$, and it catches code that stores a set where it needs counts.
   - `[4, -1]` with $k = 3$ gives 1, and it catches a sliding window.
   - `[1, 2, 3]` with $k = 0$ gives 0, and it catches code that inserts before it looks up.
   - Random small lists are compared with the brute force, and one list of $10^5$ values checks the speed.
2. **Why does a sliding window fail with negatives?** The window drops its left element when the sum is too large, because it assumes that more elements cannot lower the sum. A negative value breaks that assumption. Take `[4, -1]` with $k = 3$. The window sees 4, which is above 3, and drops it. It then sees only -1, so it misses `[4, -1]`, whose sum is 3.
3. **How would you return the subarrays?** Store a list of cut positions for each prefix sum, and emit one pair `(i, j)` for each match. The time becomes $O(n + m)$ expected for $m$ matches. The value of $m$ can reach $n(n+1)/2$, so I would ask whether a generator or a limit is acceptable.
4. **What if values arrive one at a time?** The loop already works that way. I keep the map, the prefix sum and the total as state, and each new value costs $O(1)$ expected time. The map keeps growing with the stream. If only the last $w$ values matter, I also keep the last $w + 1$ prefix sums in a queue. When a cut point leaves the window, I first remove it from the map. Then I subtract the subarrays that started at it, which is the count of remaining prefix sums equal to that cut's sum plus $k$.
5. **What about number sizes?** Python integers do not overflow. In C++ or Java I use 64-bit integers for the prefix sum. The count also needs 64 bits, because $n(n+1)/2$ passes the signed 32-bit limit at $n = 65{,}536$.

**Pitfalls:**

- Leaving out the starting entry `{0: 1}` misses every subarray that starts at index 0.
- Inserting the current prefix sum before the lookup counts empty subarrays when $k = 0$.
- Looking up `k - prefix` in place of `prefix - k` reverses the sign.
- Storing positions or a set loses repeated prefix sums, and the count comes out too low.
- Returning the longest length answers a different question. The source names this as a common bug.
- Overwriting the first position in the longest variant gives a length that is too short.

**How to say it in the interview:**

1. "I will confirm two points first. Values can be negative, and an empty subarray does not count."
2. "The brute force tries every start and end with a running sum. It is correct and takes quadratic time."
3. "A subarray sum is the difference of two prefix sums. So for each end, I need the number of earlier prefix sums equal to the current one minus $k$."
4. "I keep those counts in a hash map that starts with one zero for the cut before the first element. I look up first and insert second."
5. "I will trace `[1, 1, 1]` with $k = 2$. The prefix sums are 1, 2 and 3, the lookups are -1, 0 and 1, and the total is 2."
6. "This takes linear expected time and linear memory. If all values were nonnegative, two window passes would need only constant extra memory."
