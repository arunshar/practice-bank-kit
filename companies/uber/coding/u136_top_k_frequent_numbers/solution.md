# u136: Solution

Symbols: $n$ is the length of the array and $U$ is the number of different values, so $U \le n$. With the limits in the source, $U$ is at most 2,001.

**Clarifying questions:**

- May I return the values in any order? The source says yes.
- Can two values tie for the last place? The source promises a unique answer. I still name a rule, which is that the smaller value wins.
- Can $k$ be larger than the number of different values? The source says no, so I raise an error.
- Is this one array, or will the numbers keep arriving? A stream changes the best method.

**Brute force:** Count each different value with its own scan of the array, and then sort the values by count. This costs $O(nU + U \log U)$ time. A better first step is one hash map of counts followed by a full sort, which costs $O(n + U \log U)$ expected time.

**Optimal approach:** A count is a whole number from 1 to $n$, so the count itself can be an array index. No comparison sort is needed.

1. Count every value with a hash map.
2. Create $n + 1$ empty buckets, and put each value into the bucket whose index is its count.
3. Read the buckets from index $n$ down, and collect values until there are $k$ of them.

For `[1, 2, 2, 3, 3, 3]` the counts are 1, 2 and 3 for the values 1, 2 and 3. With $k = 2$, bucket 3 gives the value 3 and bucket 2 gives the value 2.

When the answer is unique, the last bucket that is read is used completely. If the promise is broken, the code takes only the smallest values that it needs from that bucket. This costs extra time of $O(b \log k)$ for a bucket of $b$ values.

**Why it is optimal:** Some inputs force a correct deterministic algorithm to read more than half of the array. Take $m + 1$ copies of $a$, $m$ copies of $b$, and $k = 1$. The answer is $a$. Suppose that the algorithm skips one position that holds $a$. Changing that position to $b$ makes $b$ the answer, but the algorithm sees no difference. It must therefore read all $m + 1$ copies of $a$, which gives a lower bound of $\Omega(n)$. The bucket method takes $O(n)$ expected time. Hashing is the reason for the word "expected".

**Complexity:**

| Method | Time | Extra space |
|---|---|---|
| Buckets (`top_k_frequent`) | $O(n)$ expected | $O(n)$ |
| Min-heap of size $k$ (`top_k_frequent_second_method`) | $O(n + U \log k)$ expected | $O(U + k)$ |
| Quickselect (`top_k_frequent_third_method`) | $O(n)$ expected, $O(n + U^2)$ when every random pivot is bad | $O(U)$ |
| `TopKStream.add` | $O(1 + \log k)$ amortized and expected | $O(U + k)$ in total |
| `TopKStream.top_k` | $O(k \log k)$ | $O(k)$ |
| `top_k_from_servers` | $O(n + s + (U + sk) \log k)$ expected for $s$ servers | $O(n + s)$ |

The source states $O(n \log k)$ for the heap. That is a correct upper bound, and $O(n + U \log k)$ is tighter, because only different values reach the heap.

**Variants:**

1. **Stream:** Keep a map of all counts and a set of the current $k$ best values. Adding a number raises only one count, so the set either stays the same or swaps its weakest member for that number. A min-heap finds the weakest member.
   - When the count of a member rises, I push a new heap entry, and the old entry becomes outdated. Outdated entries are skipped when they reach the top.
   - Without a limit, outdated entries would pile up as long as the stream runs. The code rebuilds the heap from the members when it has more than $2k$ entries. A rebuild costs $O(k)$ and happens after at least $k$ additions, so it adds only a constant per addition.
2. **Several servers:** Each server counts its own numbers and sends each partial count to the one owner of that value. The owner adds the parts, so its counts are final. Each owner reports its own top $k$, and a last merge picks the winners. This is exact, because a value in the global top $k$ is also in the top $k$ of its owner.

**Follow-ups:**

1. **Two more methods and when to choose each:**
   - **Min-heap of size $k$:** Keep the $k$ best values with the weakest on top. A new value enters only if it beats the top. Choose it when $k$ is small and the counts come one by one, or when the $n + 1$ buckets cost too much memory.
   - **Quickselect:** Partition the different values around a random pivot until the first $k$ places hold the best values. Choose it when memory matters and the values are all available. Its worst case is quadratic in $U$, but random pivots make that unlikely.
   - **Buckets:** Choose them for one finished array. The method has no logarithm and no bad pivots, and it is short to write. For a phone screen I would write this one first.
2. **A small value range:** An array of 2,001 counters replaces the hash map. The index is the value plus 1,000. The time is then $O(n + 2001)$ in the worst case, and the word "expected" disappears.
3. **Merging only the local top $k$:** This is wrong in general. In the example with two servers and $k = 1$, the servers report 1 and 2 with three copies each. The value 9 has four copies in total, and no server reports it. Sending each value to one owner repairs this.
4. **Only the last 10,000 numbers:** Keep those numbers in a queue. Each arrival adds one count, and the number that leaves removes one. The heap from variant 1 no longer works, because a count can now fall, and a value outside the set can then deserve a place. Select the top $k$ from the counts at each request, or keep an ordered set of (count, value) pairs when requests are frequent.
5. **Counts that do not fit in memory:** Split the data by a hash of the value, so that all copies of a value land in one part. Count each part alone and merge the top $k$ of the parts, as in variant 2. If an estimate is enough, a count-min sketch plus a small heap uses a fixed amount of memory. The system design question u068 in this bank goes further.

**Pitfalls:**

- Creating $n$ buckets fails when all numbers are equal, because the count is then $n$.
- A max-heap with all different values also works, but it does not give the memory benefit of a heap of size $k$.
- In the min-heap the weakest value is on top. Comparing a new value with the best one is a common mistake.
- In a heap of `(count, value)` pairs, the larger value wins a tie. The code negates the value, so that the smaller one wins.
- Quickselect works on the different values. Running it on the raw array can return the same value more than once.
- Negative values cannot be used as array indexes directly, so shift them first.

**How to say it in the interview:**

1. "Any order is fine, the answer is unique, and k is at most the number of different values."
2. "I count with a hash map. Sorting the counts works, but I can avoid the logarithm."
3. "No count is larger than n, so I can use the count as a bucket index. Then I read the buckets from the top until I have k values."
4. Trace `[1, 2, 2, 3, 3, 3]` with k = 2 by hand.
5. "I test one value repeated n times, negative numbers, and k equal to the number of different values."
6. "The alternative is a min-heap of size k. I would choose it for a stream or a small k. Quickselect also gives linear expected time, but its worst case is quadratic."
