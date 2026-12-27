# w008: Subarray sum variants, solution

**Clarifying questions:**

- Can the values be negative or zero? The answer is yes, and it decides which methods are correct.
- Do you want a count, a yes or no answer, a position or a length?
- Does the empty subarray count when `k` is 0? This bank says no.
- Which answer do you want when several subarrays tie?
- How large can the sums be? This matters in a language with fixed-width integers.

**Brute force:** Fix each start index and extend the end one step at a time while you keep a running sum. This checks all $n(n+1)/2$ subarrays in $O(n^2)$ time and $O(1)$ extra space. Recomputing each sum from scratch would take $O(n^3)$ time.

**Optimal approach:** Let $P_m$ be the sum of the first $m$ elements, with $P_0 = 0$. The subarray from index $i$ to index $j$ has sum $P_{j+1} - P_i$. It equals $k$ exactly when $P_i = P_{j+1} - k$.

The key insight is that a subarray sum is the difference of two prefix sums. At each position you know the current prefix sum, so you know the one earlier value that would complete a match. A hash map tells you how many earlier prefixes had that value.

The loop does three steps for each element:

1. It adds the element to the running prefix sum.
2. It adds the number of earlier prefixes equal to `prefix - k` to the answer.
3. It records the current prefix sum in the map.

The map starts as `{0: 1}` because the empty prefix $P_0$ exists before the first element.

Here is a trace of Example 1 with `k = 7`.

| Index | Value | Prefix | Needed (prefix - 7) | Earlier prefixes with that sum | Total |
|---|---|---|---|---|---|
| 0 | 3 | 3 | -4 | 0 | 0 |
| 1 | 4 | 7 | 0 | 1 (the empty prefix) | 1 |
| 2 | -7 | 0 | -7 | 0 | 1 |
| 3 | 1 | 1 | -6 | 0 | 1 |
| 4 | 3 | 4 | -3 | 0 | 1 |
| 5 | 3 | 7 | 0 | 2 | 3 |
| 6 | 1 | 8 | 1 | 1 | 4 |
| 7 | -4 | 4 | -3 | 0 | 4 |

**Why it is optimal:** Any correct algorithm must read every element in the worst case. Take an array of $n$ zeros with $k = 1$, where the correct count is 0. If the algorithm skips one element, that element could be 1, and then the count would be at least 1. The algorithm would give the same answer for both arrays, so it would be wrong on one of them. The time is therefore $\Omega(n)$, and the solution matches it in expectation. This argument covers time only. It does not show that $O(n)$ space is needed.

**Complexity:** The time is $O(n)$ in expectation, because each element costs a constant number of hash map operations. The space is $O(n)$, because the map can hold $n + 1$ different prefix sums. If many keys collide, the time can grow to $O(n^2)$. Sorting pairs of prefix sum and index gives a worst-case time of $O(n \log n)$ without hashing.

**Variants:**

- **Existence:** Replace the map with a set of earlier prefix sums that starts as `{0}`. Return as soon as `prefix - k` is in the set.
- **Position:** Map each prefix sum to the smallest prefix length that has it, starting with `{0: 0}`. A prefix of length $m$ ends just before index $m$, so the stored value is also the start index of the match. The first hit has the smallest end, and the earliest stored prefix gives the smallest start.
- **Longest:** Use the same map, but scan the whole array and keep the best length. For a fixed end, the earliest matching prefix gives the longest subarray, so never overwrite a stored position. A strict `>` comparison keeps the leftmost answer in a tie.
- **Divisible sums:** The difference $P_{j+1} - P_i$ is divisible by $k$ exactly when both prefixes have the same remainder modulo $k$. Count earlier prefixes with the same remainder. The map holds at most $\min(n + 1, k)$ keys.
- **Balanced bits:** Read each 0 as -1. A subarray then has equally many 0s and 1s exactly when its sum is 0, so the longest variant with `k = 0` solves it.

A common version of the longest variant stores indices and starts with `{0: -1}`. That length is `j - stored`. This code stores prefix lengths, so its length is `j - stored + 1`. Both are correct, but mixing them causes an off-by-one error.

**Follow-ups:**

1. **Explain the starting state:** The entry `{0: 1}` says that one prefix with sum 0 exists before any element is read, and that prefix is the empty one. A subarray that starts at index 0 pairs with it. Without the entry, the code misses every matching subarray that starts at index 0. For `[1, 2, 3]` with `k = 6`, it would return 0 when the answer is 1. The entry does not count the empty subarray, because the lookup runs before the current prefix is stored.
2. **Change the variant:** The loop, the running prefix and the lookup before the insert stay the same. Three things change, namely the key, the stored value and the update of the answer. Counting stores a frequency, the longest variant stores the earliest position, and divisibility uses the remainder as the key.
3. **Zero or positive values:** A sliding window then uses $O(1)$ extra space and $O(n)$ time. Growing the window never lowers its sum, and shrinking it never raises the sum. If all values are positive, each end has at most one matching start, so one window can count directly. If zeros are present, count the subarrays with sum at most $k$ and subtract those with sum at most $k - 1$. With negative values the window rule breaks. In `[5, 4, -6]` with `k = 3`, the sum passes 3 at once, yet the whole array is the answer.
4. **Endless stream:** After each number you can report the exact count so far in $O(1)$ expected time. The map gains one key for each new prefix sum, so memory can grow without a limit. If only the last $W$ numbers matter, also keep a queue of prefix sums and remove each one from the map when it leaves the window. To keep the count for the window exact, take the removed prefix sum $p$ and subtract the number of stored prefix sums equal to $p + k$. Those are the matches that started at the dropped number. Memory is then $O(W)$. The divisible variant needs at most $k$ keys for any stream length, although its counts still grow.
5. **C++ or Java port:** Use 64-bit prefix sums. An array of 100,000 values near $2^{31}$ has a sum near $2 \cdot 10^{14}$, which does not fit in 32 bits. The answer can also overflow 32 bits, because $n = 100{,}000$ zeros with $k = 0$ give 5,000,050,000 subarrays. If the values themselves use the full 64-bit range, a wider type is needed. The `%` operator in both languages can return a negative remainder, so write `((r % k) + k) % k`. In C++, reading a missing key with `map[key]` inserts it, so use `find`.

**Pitfalls:**

- The code forgets the starting entry and loses every match that starts at index 0.
- The code stores the current prefix before the lookup. When `k` is 0, it then counts one empty subarray for each element.
- The longest variant overwrites the first position of a prefix sum and returns a run that is too short.
- The candidate uses a sliding window although the values can be negative.
- The candidate stores a set for the counting task. A set loses repeated prefix sums, so Example 1 would give 3.
- The divisible variant accepts `k = 0` and fails with a division error in the middle of the loop. This code raises `ValueError` first.

**How to say it in the interview:**

1. "I will confirm that values can be negative, that the subarray is not empty, and that you want a count."
2. "The brute force checks every pair of endpoints in quadratic time. I will improve it with prefix sums."
3. "A subarray sum is the current prefix minus an earlier prefix. So at each element I ask how many earlier prefixes equal the current prefix minus `k`."
4. "I start the map with sum 0 seen once. That is the empty prefix, and it covers subarrays that begin at index 0. I look up before I insert, so `k = 0` does not count empty runs."
5. "I will trace a short array with a negative value, then test an empty array and all zeros with `k = 0`."
6. "The time is linear in expectation and the space is linear. For the longest version I would store the earliest position, and for divisibility I would use the remainder as the key."

The report says that the round was graded on the empty prefix case and on a clear complexity discussion, so steps 4 and 6 matter most. The related full report says that no time was left to optimize, so do not spend long on the brute force.

**Note on the examples:** The source had no examples to check. The examples in question.md belong to this bank, and the tests cover all of them.
