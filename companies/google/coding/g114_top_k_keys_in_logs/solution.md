# g114: Top K most frequent keys in large logs

Symbols: $n$ is the number of lines or elements, $U$ is the number of distinct keys, and $U \le n$.

**Clarifying questions:**

- Does the order of the result matter, and may I break ties freely? I assume any order and any tie winner.
- What if fewer than $k$ distinct keys exist? I return all of them.
- Which part of a line is the key?
- Do the distinct keys fit in memory? The size of the file alone does not answer this.
- Is an approximate answer acceptable, and is the answer needed once or after every event?

**Brute force:** Count each distinct key with its own scan of the data. This takes $O(nU)$ time. A better baseline counts with a hash map and sorts all distinct keys, which takes $O(n + U \log U)$ expected time.

**Optimal approach:** All builds first count with a hash map in $O(n)$ expected time. They differ only in how they select from the $U$ pairs.

1. **Quickselect:** Pick a random pivot count. Partition the pairs into three blocks: above the pivot, equal to it, and below it. Continue only in the block that holds position $k$. Stop when position $k$ lies in the equal block.
2. **Min-heap of size $k$:** The weakest kept key is on top. A new key enters only if its count is higher than the top.
3. **Buckets:** A count is an integer from 1 to $n$, so it can be an array index. Read the buckets from the highest count down until $k$ keys are found.

I would write the heap first, because it is short and it also serves the streaming version. If linear time is the goal, I would write the buckets, and I would offer quickselect next.

**Why it is correct and optimal:**

- **Quickselect:** Every pair left of the open range has a count at least as high as every pair in the range, and every pair right of it has a count at most as high. A partition keeps this true. At the end, the first $k$ pairs are therefore a correct answer.
- **Heap:** After each step, the heap holds the best $k$ of the keys seen so far. A rejected key has a count no higher than all $k$ kept keys, and the lowest kept count never falls. The key would therefore never be needed later.
- **Buckets:** The keys come out in falling order of count, so the first $k$ are correct.
- **Lower bound:** A program must read $\Omega(n)$ elements in the worst case. Take $m + 1$ copies of $a$, $m$ copies of $b$ and $k = 1$. If one $a$ is not read, changing it to $b$ changes the only correct answer. Quickselect and buckets match this bound in expected time.

**Can it beat $n \log n$?** Yes, in expected time. Hashing uses the key as an address, so the lower bound for comparison sorts does not apply.

**Complexity:** The table shows the selection step only. Counting adds $O(n)$ expected time and $O(U)$ space to each row.

| Build | Average time | Worst time | Extra space |
|---|---|---|---|
| Full sort | $O(U \log U)$ | $O(U \log U)$ | $O(U)$ |
| Min-heap | $O(U \log k)$ | $O(U \log k)$ | $O(k)$ |
| Buckets | $O(n)$ | $O(n)$ | $O(n)$ |
| Quickselect, plain | $O(U)$ | $O(U^2)$ in general | $O(U)$ for the pairs |
| Quickselect with the round limit | $O(U)$ | $O(U \log U)$ | $O(U)$ for the pairs |

- The code needs only $c_{max} + 1$ buckets, where $c_{max}$ is the highest count, so its selection step takes $O(U + c_{max})$ time and space.
- The heap column looks slower, but a new key usually loses to the top at once. In that case the cost is one comparison.
- The hash map itself has a worst case. If all keys collide, one operation costs $O(U)$. One insert is $O(1)$ amortized, because the table sometimes doubles in size.
- The source gives $O(n \log k)$ for the heap. That bound is correct, and $O(n + U \log k)$ is tighter.

**Bad pivots:** A pivot is bad when almost all pairs stay in the open range.

- Choose the pivot at random, so no fixed input is always slow.
- Use three blocks. Logs have many keys with count 1, and a two-block partition can become quadratic on equal counts.
- Limit the number of rounds. My code allows about $2 \log_2 U$ rounds and then sorts the rest, so the worst case is $O(U \log U)$. The median of medians gives $O(U)$ in the worst case, but its constant is large.
- With three blocks, every round removes at least one distinct count value. Counts that are all different must add up to at most $n$, so at most about $\sqrt{2n}$ distinct count values exist. The plain version therefore also takes at most $O(U\sqrt{n})$ time on this problem.

**Variants:**

1. **Other keys:** `top_k_from_log` takes a function that reads the key. The first field works for the chat example and for logs that start with an IP address.
2. **Gigabyte list of IP addresses:** Let the file have 10 GB with one IPv4 address per line, and assume 16 bytes per line. These numbers were added for practice.
   - **Lines:** $n = 10^{10} / 16 = 6.25 \times 10^8$. One pass does this many hash updates.
   - **Key size:** An IPv4 address fits in 4 bytes, so parse it to an integer. A 4-byte count is enough, because $n < 2^{32}$. One entry is then 8 bytes, or 16 bytes per key in an open-addressing table that is half full.
   - **Map size:** With 10 million distinct addresses, the table takes 160 MB. In the worst case every line differs, and the table takes 10 GB.
   - **Fixed array:** One 4-byte counter for each of the $2^{32}$ addresses takes 16 GiB. It has no collisions, but it helps only if most addresses occur.
   - **Low memory:** Split the file into 64 parts by a hash of the address. If the hash spreads the data evenly, one part has about 156 MB of text and needs a table of at most about 156 MB. One very frequent address makes its part longer, but it still uses only one counter. The cost is one extra write and one extra read of the data.
   - **Selection:** The heap adds $O(U \log k)$ time and $O(k)$ space.

**Follow-ups:**

1. **Very large file:** Iterate over the lines and never load the whole file. Memory depends on $U$ and not on $n$, apart from the size of the counters.
2. **The map does not fit:** The plain answer is an external sort by key. Equal keys become neighbors, one scan gives each count, and a heap of size $k$ keeps the best.
   - `top_k_external` counts in memory first and writes the map to disk, sorted by key, when it reaches `max_keys` entries. It then merges these runs and adds the counts of equal keys. A frequent key is written once per run and not once per line.
   - With $R$ runs and a merge of $f$ files at a time, the data passes through about $\lceil \log_f R \rceil$ merge rounds. Each merge needs only $f$ open lines in memory. The limit $f$ also avoids too many open files.
   - Splitting by a hash of the key is the other good answer. It avoids the sort, but a part can still be too large, and then it needs another split with a different hash.
3. **Distributed logs:** Each machine counts its own lines. It sends each partial count to the machine that owns the key, chosen by a stable hash. Every owner then has final counts and reports its top $k$. A k-way merge of the sorted reports gives the answer.
   - This is exact. If a key is in a correct global top $k$, fewer than $k$ keys have a strictly higher count, so it also belongs to a correct top $k$ of its owner.
   - The top $k$ of machines that are not partitioned by key is wrong in general. Let one machine hold x, x, x, z, z and another hold y, y, y, z, z. For $k = 1$ they report x and y with 3 each, but z has 4.
   - Counting locally first also handles a very frequent key, because each machine sends one number for it.
   - Python's `hash` for strings changes between runs, so the code uses a fixed hash function.
4. **Approximate counts:** A count-min sketch has $d$ rows of $w$ counters, and each row has its own hash. An event adds one to one counter per row. The estimate is the smallest of the $d$ counters.
   - Collisions only add, so an estimate is never too low.
   - With $w = \lceil e/\epsilon \rceil$ and $d = \lceil \ln(1/\delta) \rceil$, the estimate of one key is too high by more than $\epsilon n$ with probability at most $\delta$. For $\epsilon = 0.001$ and $\delta = 0.01$ this is 2,719 columns and 5 rows.
   - Sketches with equal settings merge by adding their cells, so no partition by key is needed.
   - A sketch cannot list its keys. Each machine must also keep candidate keys, as `ApproximateTopK` does. After the merge, look up the candidates of all machines in the merged sketch.
5. **Answers during the stream:** The short answer is "a hash map of counts plus a heap of size $k$ maintained online". The hard part is a key that is already in the heap when its count rises.
   - `OnlineTopK` pushes a new entry and leaves the old one. It skips an old entry when that entry reaches the top.
   - Old entries below the top would grow without limit, so the heap is rebuilt when it has more than $2k$ entries. An update costs $O(\log k)$ amortized. One single update can cost $O(k)$.
   - One event raises only one count. The best set therefore stays the same, or the new key replaces the weakest member.
   - This does not work for a sliding window, because counts can also fall there. A window needs an ordered structure over all counts, or a fresh selection for each query.

**Pitfalls:**

- Using a max-heap of all keys. It costs $O(U)$ space, while the min-heap needs $O(k)$.
- Creating $n$ buckets. A key can occur $n$ times, so index $n$ must exist.
- Comparing keys inside heap entries. Two keys of different types cannot be compared in Python, so the code adds a unique serial number.
- Testing for one fixed output. Ties allow several answers, so my tests compare the counts and not the keys.
- Saying that the heap build is $O(n \log k)$ with only $O(k)$ space. The count map still needs $O(U)$.
- Merging local top-$k$ lists before the data is partitioned by key.

**How to say it in the interview:**

1. "Counting is linear with a hash map. The question is how to select the top `k` from the distinct keys."
2. "A full sort costs U log U. A heap of size `k` costs U log k. Buckets and quickselect are linear, and quickselect only on average."
3. "I will write the heap, and then the partition step of quickselect with three blocks." Then trace the chat example, and say that B and C tie.
4. "For a huge file, I first ask for the number of distinct keys. The file size does not matter if the map fits."
5. "If the map does not fit, I spill sorted runs and merge them, or I split by a hash of the key."
6. "On many machines, I partition by key, take the top `k` per shard, and merge. If an estimate is enough, I use a count-min sketch, which never counts too low."

**Related question:** g017 covers top users in a communication log, and g103 covers log deduplication.
