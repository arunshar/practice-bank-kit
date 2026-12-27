# a012: solution

Here $n$ is the number of values, $m$ is the number of distinct values, and $k$ is how many to return.

**Clarifying questions:**

- Is any choice fine when counts tie, or do you want a fixed rule?
- Does the output order matter?
- Is $k$ guaranteed to be between 1 and the number of distinct values? What should happen otherwise?
- Is all the data here at once, or does it arrive as a stream?
- For a stream, do you need exact counts, and does one counter per distinct value fit in memory?

**Brute force:** Count each distinct value by scanning the whole list, which takes $O(nm)$ time. A hash map brings the counting down to $O(n)$ expected time. The simple next step sorts the distinct values by count and keeps the first $k$. That costs $O(n + m \log m)$ time and $O(m)$ space, and it is `top_k_frequent_baseline`. The reports call it $O(n \log n)$, which is the same bound when nearly all values are distinct.

**Optimal approach:** The key insight is that a count is a small integer. No value can occur more than $n$ times, so every count lies between 1 and $n$. We can therefore use the count as an array index, and no sorting is needed.

1. Count every value with a hash map.
2. Make $n + 1$ empty buckets, and put each value into the bucket whose index is its count.
3. Walk the buckets from $n$ down to 1, collect values, and stop at $k$.

For `[1, 1, 1, 2, 2, 3]`, bucket 3 holds 1, bucket 2 holds 2, and bucket 1 holds 3. The walk from the top meets 1 and then 2, so the answer for $k = 2$ is `[1, 2]`.

This is the version that the interviewer asked for in the first report. The extra slot exists because index $n$ must be valid.

**Why it is optimal:** Any correct algorithm must read all $n$ values on some inputs. Take $n = 2t + 1$ and $k = 1$. Answer the algorithm's first $2t$ reads with $t$ copies of $a$ and $t$ copies of $b$. If it stops there, one position is still unread. That position could hold $a$ or $b$, and the only correct answer changes with it. The algorithm would be wrong in one of the two cases, so it must read everything. This gives a worst-case bound of $\Omega(n)$, and the bucket version meets it in expected time.

**Complexity:**

| Version | Time | Extra space |
|---|---|---|
| Full sort | $O(n + m \log m)$ | $O(m)$ |
| Heap of size $k$ | $O(n + m \log k)$ | $O(m)$, of which the heap is $O(k)$ |
| Buckets | $O(n)$ | $O(n)$ |

All times are expected, because they rely on a hash map. The heap is a good choice when $k$ is small and $m$ is far below $n$, since it avoids the $n + 1$ buckets. Sizing the array by the largest count also cuts that memory.

**Variants:**

1. **Compare selection strategies:** The table above is the answer. `top_k_frequent_small_k` keeps a min-heap with the best $k$ values so far. The root is the weakest one kept, so a new value enters only when its count beats the root. The reported solution pushes every value and pops when the size passes $k$. Both have the same bound, and checking the root first skips most heap work.
2. **Request IDs as text:** `top_k_request_ids` checks the header and the number of IDs, then runs the heap version. Reading the text adds time linear in its length, and hashing an ID costs time linear in the ID's length.
3. **Write the priority queue yourself:** `SmallestFirst` is a binary heap in one list. The children of index $i$ sit at $2i + 1$ and $2i + 2$. A push appends the item and moves it up. A pop swaps the root with the last item, removes it, and moves the new root down toward the smaller child. Both take $O(\log s)$ time for $s$ items, and a peek takes $O(1)$. Practice this one until you can write it in about five minutes.
4. **Fixed tie rule:** `top_k_frequent_ranked` walks the same buckets and takes the smallest values from each one with `heapq.nsmallest`. A bucket of size $b$ costs $O(b \log k)$, so the total is $O(n + m \log k)$. A min-heap with a fixed rule is easy to get wrong, because the root must be the lowest count and, on a tie, the largest value.

**Follow-ups:**

1. **Live stream:** A new event raises one count by exactly 1, so a value only ever moves to the group just above its own. We need the count of each value, the members of each count group, and the order of the groups.
   - **The reported answer:** It uses the structure of an LFU cache. Each count has a node in a doubly linked list, and the node holds a linked list of its values. An add unlinks the value, and links it into the next group, which is created if it is missing. Empty groups are removed. An add takes $O(1)$ expected time. A query walks from the highest group and takes $O(k)$, because every group it visits holds at least one value.
   - **The version in the code:** `LiveTopK` keeps all values in one array, sorted by falling count. Each count group is a contiguous block, and we store the block's first index and its size. To raise a value, swap it with the first member of its block. That slot now belongs to the block above. The query is the slice of the first $k$ entries. The bounds are the same, and the code has no linked list pointers.
   - **Many ties:** Ties do not slow either operation, because one swap crosses a block of any length. Memory is $O(m)$.
   - **A weaker answer:** A size $k$ heap over live counts goes stale, because the count of a value inside it changes. It needs an index of positions, or lazy deletion, and that costs a log factor.
2. **Limited memory:** Exact answers need memory that grows with the number of distinct values. Here is the argument for a deterministic exact algorithm. Take a universe of $2m$ values, choose $m$ of them, and send each one twice. Suppose two different chosen sets $S$ and $T$ of size $m$ leave the same memory state, and let $x$ be in $S$ but not in $T$. Now send $x$ twice more and a new value $z$ three times. After $S$, the only top value is $x$ with count 4. After $T$, the only top value is $z$ with count 3. The same state must give both answers, which is a contradiction. The algorithm therefore needs a separate state for each of the $\binom{2m}{m} \ge 2^m$ sets, which takes at least $m$ bits.
   - **Tracked candidates:** `BoundedTopK` is the Space-Saving algorithm with $c$ counters. When a new value finds the table full, it takes over the smallest counter and adds 1. Each event adds 1 to the counter total, so the total equals the $N$ events seen, and the smallest counter is at most $N / c$. Every reported count is therefore too high by at most $N / c$, and every value that occurs more than $N / c$ times is in the table. The code also returns a lower limit for each count. An add takes $O(1)$ expected time.
   - **What it does not promise:** The order of values with close counts can be wrong. When the counts are nearly flat, the reported values may not be the true top $k$. The gap between `low` and `high` shows how far to trust a row.
   - **Count-Min Sketch:** The source names this option together with candidate tracking. `CountEstimator` has $d$ rows of $w$ counters, and each row hashes the value to one column. The estimate is the minimum over the rows. It is never too low, because collisions only add. With $w = \lceil e / \varepsilon \rceil$ and $d = \lceil \ln(1/\delta) \rceil$, it is too high by more than $\varepsilon N$ with probability at most $\delta$ for one query, given pairwise independent hashes. The sketch cannot list values, so it needs a small heap of candidates beside it. The code covers the sketch alone.
   - **Choice:** I would start with Space-Saving on one machine, because its error limit holds with certainty and it lists its own candidates. A sketch is attractive when many machines must combine results, because two tables with the same hashes merge by adding them cell by cell.
3. **Recent values only:** `RecentTopK` keeps the latest values in a queue and uses the same array of blocks. An arrival raises one count. When the queue is too long, the oldest value leaves and its count drops by 1. A drop swaps the value with the last member of its block. Each add takes $O(1)$ expected time, a query takes $O(k)$, and memory is $O(\text{size})$. For a window in minutes, keep one count table per minute, and subtract a table when it expires.
4. **Many machines:** Send each ID to a machine chosen by a hash of the ID. Each ID then lives on one machine, so its count there is complete. Each machine reports its own top $k$, and a coordinator picks the best $k$ of those. This is exact, because a global top value must also be in the top $k$ of its own machine, up to ties. If requests are split at random instead, a value can be just below the cut everywhere and still win globally. That layout needs full counts merged by ID, or mergeable summaries. One very hot ID can overload its machine, so count it locally first and send partial sums.

**Pitfalls:**

- With only $n$ buckets, the case where one value fills the whole list fails with an index error. Use $n + 1$.
- `[[]] * (n + 1)` creates one shared list. Build the buckets with a list comprehension.
- Break out of both loops at $k$. A break in the inner loop alone returns too many values.
- A heap of `(count, value)` pairs compares values on ties, and that fails for mixed types. A unique serial number in the middle avoids it.
- A max-heap of all values works but costs $O(m + k \log m)$ time and $O(m)$ heap space. Say which one you mean.
- In the stream version, a Python set or dict per group looks simple. Reading the first member can be slow after many deletions, because the iterator has to skip deleted slots. The array of blocks avoids this.
- All three source examples are correct. In the third one, `r3` occurs 4 times, `r1` 3 times and `r2` 2 times.

**How to say it in the interview:**

1. "I will first check the rules. Any choice is fine on ties, order does not matter, and $k$ is at most the number of distinct values."
2. "I count with a hash map in $O(n)$. Then I have three ways to pick the top $k$. Sorting costs $m \log m$, a heap of size $k$ costs $m \log k$, and buckets are linear."
3. "Buckets work because a count is at most $n$. I use the count as an index into $n + 1$ lists and walk down from the top."
4. "I will write it now, then trace `[1, 1, 1, 2, 2, 3]`. I will also test one value repeated $n$ times, and a tie at the cut."
5. "For a stream, one event moves a value up by one group. I keep the values grouped by count, so an add is $O(1)$ and a query is $O(k)$, even with many ties."
6. "If memory is limited, I cannot promise exact answers. I would use Space-Saving or a Count-Min Sketch with candidates, and I would state the error as a fraction of the traffic."
