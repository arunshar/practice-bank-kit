# Solution p046: Top K frequent elements, then large data and streams

Symbols: $n$ is the number of elements and $U$ is the number of distinct values, so $U \le n$.

**Clarifying questions:**

- May I return the values in any order? The source says yes.
- What happens when two values tie for the last place? The source promises a unique answer. I still state a rule, which is that the smaller value wins.
- Can $k$ be larger than the number of distinct values? The source says no, so I raise an error.
- How large are $n$, $k$ and the value range? Here the values fit in a range of 20,001 integers, so at most 20,001 counters exist.
- Will this stay a batch job, or will the data arrive as a stream? This decides whether a heap that supports updates is worth building.

**Brute force:** For each distinct value, scan the whole list and count it. Then sort the values by count. This costs $O(nU + U \log U)$ time, which is $O(n^2)$ when all values differ. A better first step is one hash map for the counts and a full sort of the map. That costs $O(n + U \log U)$ expected time and $O(U)$ space.

**Optimal approach:** A count is a whole number between 1 and $n$. This small range means that no comparison sort is needed, because the count itself can be an array index.

1. Count every value with a hash map.
2. Create $n + 1$ empty buckets. Put each value into the bucket whose index is its count.
3. Read the buckets from index $n$ down to 1, and collect values until there are $k$ of them.

When the uniqueness promise holds, the last bucket that is read is used completely. If the promise is broken, the code takes only the smallest values it needs from that bucket. That extra step costs $O(b \log k)$ for a bucket of $b$ values, and it does not run on valid input.

**Why it is optimal:** Any correct deterministic algorithm must read at least half of the list on some inputs. Take $m + 1$ copies of $a$, $m$ copies of $b$, and $k = 1$. The unique answer is $a$. Suppose the algorithm skips one position that holds $a$. Changing that position to $b$ makes $b$ the unique answer, but the algorithm sees no difference and still returns $a$. It must therefore read all $m + 1$ positions that hold $a$, so the time is $\Omega(n)$. The bucket method runs in $O(n)$ expected time and matches this bound. Hashing causes the word "expected". An array of 20,001 counters would remove it for this value range.

**Complexity:**

| Build | Time | Space |
|---|---|---|
| Buckets (`top_k_frequent`) | $O(n)$ expected | $O(n)$ |
| Min-heap of size $k$ (`top_k_frequent_alternative`) | $O(n + U \log k)$ expected | $O(U + k)$ |
| Quickselect on the counts (not coded) | $O(n)$ expected with random pivots | $O(U)$ |

The source states $O(n \log k)$ for the heap. That bound is correct, but $O(n + U \log k)$ is tighter, because only distinct values touch the heap. The heap uses less extra memory than the buckets when $U$ is much smaller than $n$.

**Variants:**

- **Second build:** Keep a min-heap with the $k$ best values so far, and keep the weakest one on top. A new value enters only if it beats the top. The heap entry is `(count, -value)`, so a larger value counts as weaker in a tie. In Java, compare counts with `Integer.compare(a, b)`. Subtraction is safe for counts, which are never negative, but it can overflow for general integers.
- **Log lines:** The method is the same with strings as keys. The work is in the details: line endings, blank lines, ties and a source that is read line by line. Real log lines contain timestamps, so exact lines rarely repeat. Ask which field to count, such as the message template or the URL. For the test harness, cover a normal case, a tie, empty input, $n$ larger than the number of lines, and a random comparison with a slow counter.
- **Sliding window:** Keep a deque of the last $W$ elements and a count map. An arrival adds one count and removes at most one, so it costs $O(1)$ expected. A query costs $O(U_W \log k)$ plus the $O(k \log k)$ ordering, where $U_W$ is the number of distinct values in the window. Delete a key when its count reaches zero, or the map keeps growing. The two-times-$k$ heap from `TopKStream` does not work here, because counts can fall and a value outside the heap can then deserve a place. If queries are very frequent, keep an ordered set of all `(count, value)` pairs, which costs $O(\log U_W)$ per update.
- **Several servers:** Each server counts its own values and sends each partial count to the one owner of that value. The owner adds the parts, so its counts are final. Each owner reports its top $k$, and a last merge picks the winners. This is exact, because a value in the global top $k$ is also in the top $k$ of its owner.
- **No fixed k:** Sort the counts, find the median, and keep everything above it. This costs $O(n + U \log U)$. Quickselect finds the median in $O(U)$ expected time if the output needs no order. The code compares `2 * count` with the sum of the two middle counts, so it uses no fractions. The lower middle count would give the same result, because no count lies strictly between the two middle ones.
- **Frequency threshold:** This is the heavy hitters problem, and Misra-Gries solves it with $k - 1$ counters. A value that has a counter adds one to it. A new value takes a free counter. If no counter is free, the new element cancels out and every counter loses one. Each such step removes $k$ elements with $k$ different values, so it happens at most $n/k$ times. A value with more than $n/k$ occurrences therefore keeps a positive counter. The survivors can include values that are not frequent, so a second pass counts them exactly. The source mentions one pass, and one pass is enough only to get the candidates. The time is $O(n)$, because each unit that is removed was added earlier. The space is $O(k)$.
- **Approximate answers:** A Count-Min Sketch has $d$ rows of $w$ counters. Each row has its own hash function. An addition raises one counter per row, and an estimate takes the smallest of the $d$ counters. Collisions only add, so the estimate is never too low.
  - With $w = \lceil e/\epsilon \rceil$, the expected overcount in one row is at most $n/w \le \epsilon n / e$. By Markov's inequality, one row exceeds $\epsilon n$ with probability at most $1/e$.
  - With $d = \lceil \ln(1/\delta) \rceil$ independent rows, all of them exceed it with probability at most $\delta$.
  - For $\epsilon = 0.001$ and $\delta = 0.01$, this gives 2,719 columns and 5 rows, which is 13,595 counters. In general the size is $O(\frac{1}{\epsilon} \log \frac{1}{\delta})$, and it does not grow with the stream. The source calls a depth of 5 to 10 typical.
  - The sketch cannot list its values, so `ApproximateTopK` also keeps the $k$ best candidates in a heap. An update costs $O(d)$ for the sketch plus amortized $O(\log k)$ for the heap.

**Follow-ups:**

1. **The data does not fit in memory:** First ask how many distinct values exist. With the stated value range, 20,001 counters are enough for a file of any length, and one pass solves it. The problem becomes hard only when the counters do not fit.
   - Split the file by a hash of the value, so all copies of a value land in the same part. Count each part alone, keep its top $k$, and merge. The merge is exact because every count is final. MapReduce uses the same pattern.
   - A part can still have too many distinct values. `top_k_from_file` then splits that part again with a different digit of the hash. Using the same digit again would send everything to one part, and the loop would never end.
   - Each level reads and writes the crowded data once. With 16 parts per level and $M$ counters, a good hash needs about $\log_{16}(U/M)$ levels.
   - An external sort also works. It places equal values next to each other, but it usually moves the data more often.
2. **An endless stream:** `TopKStream` keeps a map of all counts and the current $k$ best values. An addition raises only one count, so the best set either stays the same or swaps its weakest member for the new value. A min-heap finds the weakest member.
   - A member whose count rises gets a new heap entry, and the old entry becomes outdated. Outdated entries are skipped when they reach the top.
   - The published code never removes outdated entries that stay below the top. I ran its idea with $k = 2$ and 100,000 additions that alternate between two values, and the heap held 100,000 entries. Its memory is therefore not $O(k)$, and the stated amortized $O(\log k)$ does not follow, because the heap size depends on the stream length.
   - My version rebuilds the heap from the members when it has more than $2k$ entries. A rebuild costs $O(k)$ and happens after at least $k$ additions, so an update costs amortized $O(\log k)$. A query costs $O(k \log k)$ for the ordering.
   - The count map still grows with $U$. If that is too much, use a sketch, a sliding window or counts that decay over time.
3. **Questions for very large data:** Ask whether an approximate answer is acceptable, and how large the error may be. Ask whether the data is already sorted or partitioned by value, because then the split is free. Ask for the number of distinct values, since it decides whether plain counting fits. Also ask how often the answer is needed and how fresh it must be.
4. **A random sample:** It works when a few values dominate. With a sample of size $m$, a value with true share $p$ has an estimated share with standard deviation $\sqrt{p(1-p)/m}$. Two values with shares $p_1 > p_2$ need a sample of roughly $(p_1 + p_2)/(p_1 - p_2)^2$ times a safety factor before their order is reliable. Close counts near the last place are therefore often wrong. A sample is a fast first estimate, and a second pass can count the candidates exactly.
5. **Merging only the top k of each server:** This is wrong in general. Let server A hold [1, 1, 1, 9, 9], let server B hold [2, 2, 2, 9, 9], and let $k = 1$. The servers report 1 and 2 with count 3 each, but 9 has count 4 in total. There are three repairs.
   - Send each value to one owner, as `top_k_from_servers` does. This is exact.
   - Let each server report its top $m$ with $m$ much larger than $k$. This lowers the risk of a miss, but the result stays approximate.
   - Use three rounds for an exact answer with less traffic. First, collect each server's top $k$ and add the partial counts. The $k$-th largest sum $\tau$ is a lower bound for the true $k$-th count. Second, each of the $s$ servers sends every value with a local count of at least $\tau/s$. A value with a total of at least $\tau$ must reach $\tau/s$ on some server, so no winner is missed. Third, fetch exact counts for these candidates.
6. **k is not known in advance:** A heap of fixed size no longer helps. Sort all distinct values by count once in $O(U \log U)$, and then answer any $k$ by reading a prefix. The buckets give the same order of counts in $O(n)$.
7. **One very frequent value:** Its part of the file or its server receives most of the data. The count itself is still one number, so memory is safe, but the work is uneven. Count locally before sending, so each server sends one partial count per value and not one message per element. `top_k_from_servers` does this. The file version can do the same with a small map in front of the split.

The examples in the source are correct, and the code reproduces them.

**Pitfalls:**

- Creating $n$ buckets instead of $n + 1$ fails when all elements are equal, because the count is $n$.
- A max-heap of all distinct values works, but it costs more memory than a min-heap of size $k$. With the min-heap, remember that the weakest value is on top.
- In a heap of `(count, value)`, the larger value wins a tie. Negate the value if the smaller one should win.
- Checking only membership when you skip outdated heap entries is wrong. The count must match too.
- `hash(num) % B` is stable for integers in Python, but string hashes change between runs. Separate machines need a fixed hash function.
- The memory limits do not show in the results, so a test that compares only results misses a broken limit. My tests therefore measure the peak memory of `top_k_from_file`, `TopKStream` and `heavy_hitters`. They catch memory that grows with the data, but they do not catch a counter limit that is missed by a small amount.

**How to say it in the interview:**

1. "I will confirm the contract first. Any order is fine, the answer is unique, and k is at most the number of distinct values."
2. "I count with a hash map. A full sort of the counts would cost U log U, and I can avoid it."
3. "I can keep a min-heap of size k, or I can use the count as a bucket index, which is linear. I will code the buckets and mention the heap, because the heap helps later with streams."
4. Write the code, then trace [1, 1, 1, 2, 2, 3] with k = 2 by hand. Add tests for one element, all equal elements and negative values.
5. "For data beyond memory, I first ask how many distinct values exist. If the counters do not fit, I split by hash so each value stays in one part, and then I merge the top k of each part."
6. "For a stream, I keep the counts and a heap of the current best k, and I rebuild the heap when outdated entries pile up. If exact counts are too expensive, I offer a Count-Min Sketch and state its error."
