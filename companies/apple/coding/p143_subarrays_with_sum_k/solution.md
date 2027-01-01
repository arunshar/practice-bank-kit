# p143: Count the subarrays that add up to k

**Clarifying questions:**

1. Can values be negative or zero? Yes, the page says so, and this rules out a plain sliding window.
2. Does the empty subarray count when `k` is 0? No, a subarray has at least one element.
3. Do you want the count, the positions or the longest one? The question asks for the count.
4. How long is the list, and how large are the values? At most 20,000 values between -1000 and 1000. This decides whether a quadratic method is fast enough, and the integer type in C++ or Java.

**Brute force:** Fix each start, extend the end one step at a time, and keep a running sum. This checks all $n(n+1)/2$ subarrays in $O(n^2)$ time with $O(1)$ extra space. For $n = 20{,}000$ that is about 200 million additions, which is slow in Python. Computing every sum from scratch would cost $O(n^3)$. The tests use that slower form as the reference answer.

**Optimal approach:** Let $P_j$ be the sum of the first $j$ values, with $P_0 = 0$. The subarray from index $i$ to index $j-1$ has the sum $P_j - P_i$. It equals $k$ exactly when $P_i = P_j - k$.

The key insight is that each end needs only one question: how many earlier prefix sums equal $P_j - k$? A hash map from prefix sum to number of occurrences answers it in expected constant time. The scan does three steps for each value:

1. Add the value to the running prefix sum.
2. Add `seen[prefix - k]` to the answer.
3. Record the new prefix sum in `seen`.

The map starts as `{0: 1}`. This entry is the empty prefix $P_0$, and it covers the subarrays that start at index 0.

Here is a trace on `[2,-1,3,1,-2,2]` with $k = 4$:

| Value | Prefix | Looked up | Found | Answer so far |
|---|---|---|---|---|
| 2 | 2 | -2 | 0 | 0 |
| -1 | 1 | -3 | 0 | 0 |
| 3 | 4 | 0 | 1 | 1 |
| 1 | 5 | 1 | 1 | 2 |
| -2 | 3 | -1 | 0 | 2 |
| 2 | 5 | 1 | 1 | 3 |

**Why it is optimal:** Every correct algorithm must read all $n$ values in the worst case. Take a list of $n$ zeros with $k = 1$, where the answer is 0. Suppose an algorithm skips index $i$. Changing that value to 1 makes the answer at least 1, but the algorithm sees the same input and still returns 0. The time is therefore $\Omega(n)$, and the hash map method matches this bound in expectation. This argument says nothing about space, and I do not claim that $O(n)$ space is the minimum.

**Complexity:** Let $n$ be the length of the list and $m$ the number of matching subarrays. For a matrix, let $s$ be the shorter side and $t$ the longer side. Each addition, comparison and hash operation counts as one step, and the hash map times are expected times.

| Function | Time | Extra space without the output |
|---|---|---|
| `count_subarrays` | $O(n)$ expected | $O(n)$ |
| `SubarraySumCounter.add` | $O(1)$ expected per value | $O(n)$ after $n$ values |
| `count_subarrays_nonnegative` | $O(n)$ | $O(1)$ |
| `list_subarrays` | $O(n + m)$ expected | $O(n)$ |
| `longest_subarray` | $O(n)$ expected | $O(n)$ |
| `count_divisible_subarrays` | $O(n)$ expected | $O(\min(n, d))$ for divisor $d$ |
| `count_subarrays_guaranteed` | $O(n \log n)$ worst case | $O(n)$ |
| `count_submatrices` | $O(s^2 t)$ expected | $O(st)$ for the copy of the matrix |

All functions use loops, so recursion depth is not a concern.

**Variants:**

1. **No negative values:** The window sum never falls when the right end moves right, and it never rises when the left end moves right. A sliding window can therefore count the subarrays with sum at most $L$. For each right end, it finds the smallest valid left end and adds `right - left + 1`. The answer is the count for $L = k$ minus the count for $L = k - 1$. This subtraction handles zeros correctly, while a single window that stops at the first match misses some subarrays.
2. **List the subarrays:** Store the list of start indices for each prefix sum in place of the count. The output can hold $n(n+1)/2$ pairs, as in a list of zeros with $k = 0$.
3. **Longest subarray:** Store only the first index of each prefix sum, because the earliest start gives the longest subarray. Do not overwrite that index later.
4. **Divisible sums:** The sum $P_j - P_i$ is a multiple of $d$ exactly when both prefix sums have the same remainder. Count equal remainders. In C++ and Java, `%` can return a negative number, so use `((r % d) + d) % d`.
5. **Matrix form:** Fix a top row and a bottom row, and add up each column between them. The columns now form one list, so the base method counts the rectangles for that pair of rows. Transpose first when there are more rows than columns, so that the pairs run over the shorter side.

**Follow-ups:**

1. **Sliding window with negative numbers:** No, it does not work. A window needs the sum to move in one direction when it grows, and a negative value breaks this. Take `[4,-1]` with $k = 3$. The window reads 4, which is too large, so it drops the 4. It then reads -1 and never sees that the whole list sums to 3. With values of zero or more, a window does work, but it must count zeros with care. Variant 1 shows how.
2. **Stream of values:** The base method already reads the list once from left to right. Keep the prefix sum, the map and the total between calls, as `SubarraySumCounter` does. The map grows with the number of distinct prefix sums. If only the last $W$ values matter, keep the last $W + 1$ prefix sums in a queue and lower the count of each one that leaves. The running total then no longer applies, because old subarrays leave the window too.
3. **Guaranteed time:** Chosen inputs can force many collisions, and then a hash map can take $O(n^2)$ time in total. `count_subarrays_guaranteed` sorts all prefix sums and finds each one by binary search. An array of counters replaces the map, so the worst case is $O(n \log n)$. A balanced tree map gives the same bound. The limits of the source allow another way. All prefix sums lie in a range of at most $2 \cdot 10^7 + 1$ integers. A plain array with one counter per integer therefore removes the hashing too. It costs about 80 MB with 4-byte counters.
4. **Many values of k:** One scan per query costs $O(n)$, so $q$ queries cost $O(qn)$. When $q$ is much larger than $n$, count all $O(n^2)$ subarray sums once in a map, and then answer each query in expected $O(1)$ time. The map can need $O(n^2)$ space, so the choice depends on $n$ and $q$.
5. **Split across machines:** Cut the list into chunks. Each chunk returns its internal count, its total, a map of its non-empty prefix sums and a map of its non-empty suffix sums. When two neighbors merge, a crossing subarray is a suffix of the left chunk plus a prefix of the right chunk. Add `left_suffix[s] * right_prefix[k - s]` over all $s$. To build the merged prefix map, shift the right prefix sums by the left total and add them to the left map. Build the merged suffix map in the same way. The maps can grow as large as the data, so the network cost is the main limit.
6. **Integer types:** With the limits of the source, everything fits into 32 bits. A prefix sum is at most $2 \cdot 10^7$ in size, and the count is at most 200,010,000. Larger inputs are different. The count can reach $n(n+1)/2$, and this passes the signed 32-bit limit at $n = 65536$. I would then use a 64-bit type for the count and for the sums. In Python, integers do not overflow.

**Pitfalls:**

- Leaving out the starting entry `{0: 1}` loses every match that starts at index 0.
- Recording the prefix before the lookup counts the empty subarray when $k = 0$.
- Storing a set of prefix sums loses repeated sums. The map must hold counts.
- Looking up `k - prefix` in place of `prefix - k` gives a wrong answer.
- In C++, reading `seen[prefix - k]` with square brackets inserts a new key. Use `find` for the lookup.
- Floating-point sums are not exact, so ask about the value type before you use a hash map.

**How to say it in the interview:**

1. "Values can be negative, so a sliding window is out. The empty subarray does not count."
2. "The direct method fixes a start and extends the end. It takes $O(n^2)$ time and constant space."
3. "A subarray sum is the difference of two prefix sums. For each end, I need the number of earlier prefix sums equal to the current one minus k."
4. "A hash map holds those counts, and it starts with one zero for the empty prefix. I look up first and record second."
5. "I will trace `[0,0,0]` with k equal to 0. The answer grows by 1, 2 and 3, which gives 6."
6. "The time is expected $O(n)$ and the space is $O(n)$. If no value is negative, a sliding window brings the extra space down to $O(1)$."
