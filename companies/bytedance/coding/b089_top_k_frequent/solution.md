# b089 solution: Top K frequent elements

The source shows only the title of this question. The problem statement is the standard form, and every example, variant and follow-up was written for this bank.

**Clarifying questions:**

- Is the answer set unique, or can values tie at the cutoff? If they can tie, which value wins?
- Does the output order matter?
- Can `k` be larger than the number of distinct values, and can the array be empty? This solution raises `ValueError` in both cases.
- Does the data fit in memory on one machine, or is it a stream?
- Is there one query, or do queries arrive between updates?

**Brute force:** For each distinct value, scan the whole array to count it, and then sort the values by count. With $n$ items and $d$ distinct values, this takes $O(nd + d \log d)$ time, which is $O(n^2)$ when all values differ. A hash table reduces the counting to expected $O(n)$. The sort then leaves $O(n + d \log d)$, which is still $O(n \log n)$ in the worst case.

**Optimal approach:** Count with a hash table, and then group the values by their counts.

The key insight is that a count is a small integer. No value can occur more than $n$ times, so every count lies between 1 and $n$. We can therefore use the count as an array index. `buckets[c]` lists the values that occur exactly `c` times.

1. Count every value in one pass.
2. Put each distinct value into the bucket of its count.
3. Walk the buckets from the highest count down, and stop when `k` values are collected.

For `[4, 7, 4, 9, 7, 4]`, the counts are 4 → 3, 7 → 2 and 9 → 1. The walk visits bucket 3 and then bucket 2, so `k = 2` gives `[4, 7]`.

A Python dictionary keeps the order in which keys were inserted. Each bucket is therefore ordered by first occurrence, and the tie rule needs no extra work.

**Why it is optimal:** Every algorithm that is correct on all inputs must read all $n$ items on some input of each length $n \ge 3$, even when the answer set is promised to be unique.

Take $k = 1$ and let an adversary choose the values while the algorithm reads them. For odd $n = 2m + 1$, the first $2m$ items read are $m$ copies of $a$ and $m$ copies of $b$. For even $n = 2m + 2$, the adversary also hands out one copy of a third value $c$. One item is still unread. If it is $a$, the only correct answer is $a$. If it is $b$, the only correct answer is $b$. An algorithm that stops before the last read gives the same answer in both cases, so it is wrong in one of them. The time is therefore $\Omega(n)$ in the worst case, and the bucket solution matches this bound in expectation.

The hash table matters. Suppose an algorithm handles every input, including ties, and may only compare values with $<$, $=$ and $>$. Take its answer for $k = 1$ and count that value with $n$ more comparisons. This tells us whether the array has a duplicate. On an array of distinct values, such a test must compare every pair of neighbors in sorted order. If it skipped one pair, we could make those two values equal without changing any other result, and the test would miss the duplicate. The comparisons therefore reveal the full order. There are $n!$ orders, so some input needs at least $\log_2(n!) - n$ comparisons, which is $\Omega(n \log n)$. Hashing avoids this bound because it uses more than comparisons.

**Complexity:** Here $n$ is the number of items and $d \le n$ is the number of distinct values. All times assume expected $O(1)$ hash operations.

| Version | Time | Extra space |
|---|---|---|
| Count and sort | $O(n + d \log d)$ | $O(d)$ |
| Buckets (base answer) | expected $O(n)$ | $O(n)$ |
| Heap of size $k$ | $O(n + d \log k)$ | $O(d + k)$, which is $O(d)$ |
| Quickselect on counts | expected $O(n)$, worst case $O(n + d^2)$ | $O(d)$ |
| Live tracker | expected $O(1)$ per update, $O(k)$ per query | $O(d)$ |
| Heavy hitters with $p$ parts | expected $O(n + h \log h)$, two passes | $O(p)$ |

In the last row, $h < p$ is the number of returned values, and the $h \log h$ part comes only from sorting them for the output.

The bucket array has `max count + 1` slots. The largest count $f$ satisfies $f + (d - 1) \le n$, so the buckets and their contents together use $O(n)$ space.

**Variants:**

1. **Bounded heap:** `top_k_frequent_heap` keeps the best `k` values in a min-heap. The root is the weakest kept value, so one comparison decides whether a new value belongs. The entry is `(count, -rank, value)`, where the rank is the order of first occurrence. This gives exactly the same tie rule as the base answer.
2. **Selection:** `top_k_frequent_select` runs quickselect on the distinct values, ordered by count. One split into larger, equal and smaller counts tells us which block holds the cut, and the other blocks need no more work. The three-way split matters here because many values often share one count.
3. **Words with a tie rule:** `top_k_words` ranks by the key `(-count, word)`. `heapq.nsmallest` keeps only `k` candidates, so it needs $O(d \log k)$ key comparisons. Comparing two words costs up to their common length. With a hand-written min-heap, the root must be the alphabetically largest word among the lowest counts, so the word order must be reversed.
4. **Keep all ties:** `top_k_with_ties` walks the same buckets but takes whole buckets until it has at least `k` values.
5. **Live updates and sliding window:** `FrequencyTracker` keeps an array sorted by count, plus the first and last index of each block of equal counts. To raise a count, swap the value to the front of its block and move the block border by one. To lower a count, swap it to the back. Each update is therefore $O(1)$, and the top `k` is a slice. `sliding_window_top_k` adds the new value, removes the expired one and reads the slice, for $O(nk)$ total time.
6. **Limited memory:** `misra_gries` keeps at most $m$ counters. When a new value arrives and no counter is free, it lowers every counter by one and drops the arrival. Each such step cancels $m + 1$ occurrences of different values, so it happens at most $n/(m+1)$ times. No count is therefore too low by more than $n/(m+1)$. With $m = p - 1$ counters, every value that occurs more than $n/p$ times survives, and a second pass gives its exact count. The lowering steps cost $O(n)$ in total, because each unit removed was added by an earlier arrival.

**Follow-ups:**

1. **Why is sorting not good enough, and what makes the faster answer possible?** Sorting puts all $d$ values in full order, and we need only the first $k$. It costs $O(d \log d)$ after counting. Counts are integers from 1 to $n$, so buckets can order them without comparisons.

2. **When would you choose each method?** Buckets are simple and linear, so they are my default for one query in memory. The heap is a good choice when `k` is small and $d$ is large, because it adds only $O(k)$ space to the counts and can consume them one at a time. Quickselect avoids the bucket array, but its linear time is only expected and its output is unsorted. If `k` is close to $d$, a plain sort is short and has a similar cost to the heap.

3. **What do you return when several values tie at the cutoff?** I ask first, because it is a product decision. The choices are any valid set, a fixed rule such as first occurrence or dictionary order, or all tied values. A fixed rule makes the output repeatable, which helps with tests, caching and paging.

4. **How would you solve this across many machines?** The local top `k` lists of an arbitrary split are not enough. Suppose machine A holds `[1, 1, 1, 3, 3]` and machine B holds `[2, 2, 2, 3, 3]` with `k = 1`. The local winners are 1 and 2, but 3 wins overall with four occurrences.

   The fix is to send each value to one machine chosen by its hash. First, each machine counts its own data, so it sends one record per distinct value and a hot value causes little traffic. Each receiving machine then adds the partial counts and has exact totals for its values. It sends its top `k` to a coordinator, which selects the final `k` from those lists. This is correct because fewer than `k` values beat a global winner overall, so fewer than `k` beat it on its own machine. Ties need one fixed rule on all machines.

5. **How would you show the top `k` hashtags of the last hour?** I would first ask how fresh and how exact the list must be. An exact window must store every event so that it can expire, and `FrequencyTracker` then gives $O(1)$ updates. A cheaper design keeps one count table per minute. When a minute ends, I add its table to the running total and subtract the table from 60 minutes earlier. The window edge is then accurate to one minute. I would partition by hashtag, merge the partition lists every few seconds, and serve the result from a cache.

6. **What changes when the counters do not fit in memory?** One exact option is to split the data into files by hash of the value, count one file at a time, and merge the local top `k` lists. This works if each file's distinct values fit in memory. If only one pass is possible, I would use an approximate summary. Misra-Gries never overestimates, and its error is at most $n/(m+1)$. A Count-Min sketch never underestimates when counts only increase, and it needs a separate heap to remember the candidates. Neither one can separate two values whose counts are closer than the error. I would report the error bound with the result.

7. **What can go wrong with the hash table?** The $O(1)$ cost is an expected cost. If many keys collide, one operation can take $O(d)$ time. Python randomizes string hashes per process, but integer hashes are fixed, so chosen integers can still collide. Counting by sorting gives a guaranteed $O(n \log n)$ instead. Equal keys of different types also merge in Python, because `1`, `1.0` and `True` are the same dictionary key.

**Pitfalls:**

- The bucket array needs `max count + 1` slots. With one slot fewer, the largest count is out of range.
- Bucket by count, and do not bucket by value. Values can be negative or very large.
- Use a min-heap for the bounded heap. A max-heap of all values also works, but it holds $d$ items.
- Stop as soon as `k` values are collected. A bucket can hold more than the remaining number.
- Validate `k`. In Python, `values[:0]` is empty and `values[:-1]` drops the last item, so a bad `k` can pass without an error.
- The heap entry must break ties before it reaches the value. Otherwise Python compares the values, which changes the tie rule and fails for types with no order.
- In the live tracker, delete a block when it becomes empty. Otherwise the table keeps one entry for every count that was ever reached, and the space is no longer $O(d)$.
- Say "expected $O(n)$", because the bound depends on hashing.

**How to say it in the interview:**

1. "I will confirm the tie rule, the output order and the range of `k` first."
2. "The direct method counts with a hash table and sorts by count. That is $O(n \log n)$ in the worst case, and the sort is the slow part."
3. "A count is an integer between 1 and $n$, so I can use it as an array index. I group the values by count and walk down from the highest count."
4. Write the code, and then trace `[4, 7, 4, 9, 7, 4]` with `k = 2`. Show buckets 3, 2 and 1 and the early stop.
5. "The time is expected $O(n)$ and the space is $O(n)$. We must read every item, so linear time is the best we can do."
6. "If `k` is small and there are many distinct values, I would use a heap of size `k`. For a live stream I would keep the values sorted by count with constant-time swaps, and with little memory I would use Misra-Gries."
