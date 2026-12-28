# n007: Solution

Notation: $p$ is the number of nodes, $S$ is the bytes in one shard, $d$ is the number of different values on a node, $e$ is the bytes in one (value, count) entry, and $N$ is the total number of elements.

**Clarifying questions:**

- What is the median of an even count, and who wins a tie for the mode?
- How is a link charged? I ask whether a node can send and receive at once, and whether a message has a fixed cost.
- How many different values exist? This number decides the mode strategy, and the data size does not.
- What is the value type, and can a node keep its table of counts in memory?
- Does every node need the answer, or only node 0?

**Brute force:** Every node sends its raw data to node 0. Node 0 receives $(p-1)S$ bytes at 1 byte per second, so the time is $S/10 + 9S$ for ten nodes. The network part takes 90 times as long as the read. The first improvement is `first_mode`, where each node counts locally and sends its table. That costs $S/10 + (p-1)de$ seconds.

**Optimal approach:** The read is a fixed cost, so read each shard once, turn it into counts, and use those counts for both answers.

*Mode:* The bottleneck in `first_mode` is node 0's single link. `global_mode` gives every value one owner by a hash. Each node sends an entry to the owner of its value. After the exchange an owner holds complete global counts for its values. It therefore needs to report only its single best entry, and those ten entries climb a binomial tree to node 0. The tables now travel over ten links at the same time.

*Median:* Do not move elements. Keep a range $[lo, hi]$ that contains the median and try the midpoint. Each node replies with the number of its elements in $[lo, mid]$. If the sum reaches the wanted rank, the median is in the left half. Otherwise subtract the sum from the rank and go right. All nodes start with the same range and compute the same midpoint, so the guess never has to be sent. Node 0 broadcasts one byte that says left or right. The reply is a short variable-length integer, which gets smaller as the range empties. Replies are added inside a tree, so node 0 handles 4 messages in each direction and not 9.

**Why it is optimal:**

- *Read:* In the worst case one unread element can change either answer, so the busiest node needs $S/10$ seconds. The code reaches this read cost.
- *Median:* The network cost is at most about $32 \cdot 2 \cdot 4 \cdot$ (a few bytes), and it grows only with $\log N$ through the size of the counts. For large shards the total is therefore the read time plus a small term. I do not claim that the small term is the least possible.
- *Mode:* An exact mode needs communication that grows with the number of different values in the worst case. Let two nodes hold sets $A$ and $B$. The highest count is 2 exactly when the sets share a value. After the mode is known, one more short exchange tells whether both nodes hold it. A cheap mode protocol would then solve set disjointness, which is known to need $\Omega(d)$ bits, even with randomness. So `global_mode` cannot be improved by more than about the entry size and constant factors on worst-case data. Data with a clear winner can be much cheaper, as `skewed_mode` shows.

**Complexity:** The times use the cost model in question.md, where a node sends or receives one payload at a time. The hash is assumed to spread values evenly.

| Function | Network seconds at the busiest node | Local work |
|---|---|---|
| `first_mode` | $(p-1)de$ | $O(d \log d)$ to sort at each sender and $O(pd)$ at node 0 |
| `global_mode` | about $2\frac{p-1}{p}de + e\lceil\log_2 p\rceil$ | $O(d \log d)$ |
| `global_median` | $O(\log R \cdot \log p \cdot c)$ for range $R$ and reply size $c$ | $O(d \log d + \log R \log d)$ |

I ran the code in the simulated cluster of the test file. These are network seconds with ten nodes, and reading is extra.

| Input | Raw copy | `first_mode` | `global_mode` | `skewed_mode` | `global_median` |
|---|---|---|---|---|---|
| 1,000 elements, 10 different values | 3,600 | 216 | 144 | 1,346 | 112 |
| 1,000 elements, random 32-bit values | 3,600 | 4,463 | 1,078 | 2,506 | 332 |
| 100,000 elements, random 32-bit values | 360,000 | 357,275 | 83,704 | 85,275 | 355 |
| 100,000 elements, half of them equal to 42 | 360,000 | 183,611 | 43,846 | 1,502 | 401 |

**Variants:**

1. *Small performance screen:* The second row shows that counting can lose to raw copying. When nearly all values differ, an entry carries a value and a count, so it is larger than the raw value. For the topology, look at what is being combined.
   - A fixed-size sum of $L$ bytes costs node 0 $(p-1)L$ in a star and $\lceil\log_2 p\rceil L$ in a tree. A ring that splits the vector into $p$ pieces costs each node about $2\frac{p-1}{p}L$ to reduce, but it needs $p-1$ steps. Each node then holds one finished piece, so node 0 spends about $\frac{p-1}{p}L$ more to collect them. A tree suits tiny messages and a ring suits long vectors.
   - A tree does not help for tables with little overlap. Merged tables grow on the way up, and node 0 still receives about nine tables. It helps when all nodes hold the same few values.
   - Skew in the values makes tables smaller, so it reduces traffic after local counting. Skew in the keys' hash or in the shard sizes makes one node the bottleneck.
2. *Smaller harness:* `mode_with_plain_recv` uses `v % worker_num` as the source suggests. Every worker sends one part to every other worker, even when it is empty, so a receiver knows when it has everything. Without a barrier, a fast worker's winner can reach worker 0 before a slow worker's part. Each message therefore carries a tag for its kind.
3. *Mode only:* Use the same exchange and stop there.
4. *Few dominant values:* `skewed_mode` adds up 256 bucket totals. A bucket total is an upper bound on the count of every value in it. The exact global counts of each node's local winner give a lower bound on the best count. Any bucket below that lower bound is dropped, and only the remaining entries are exchanged. Picking just the largest bucket would be wrong, because many rare values can add up to the largest total.
5. *Uneven nodes:* `uneven_mode` first collects the ten table sizes. It then compares even ownership with letting the largest node own everything, and picks the cheaper one.
6. *Approximate median:* `median_interval` stops when the range is narrow enough. On one run with 100,000 random values, widths of 0, 256, 65,536 and 16,777,216 cost 360, 296, 232 and 168 seconds. Eight bits of precision cost about 64 seconds each time.

**Follow-ups:**

1. *One node holds 90% of the data:* Work stealing does not pay in this model. The heavy node must read $x$ bytes in $x/10$ seconds before it can send them, and sending takes $x$ more seconds. Counting them locally is free once they are read. So I move small tables to the big node and leave the big shard where it is. In a run with 90,000 random values on one node and 1,111 on each other node, `global_mode` took 327,206 network seconds and `uneven_mode` took 45,783. The median is not affected, because every node sends only counts. Stealing makes sense when CPU is the bottleneck, or when another node can read a replica of the shard from its own disk. If many queries follow, resharding once can pay for itself over time.
2. *Exact median of floats:* The order of 64-bit floats matches the order of 64-bit integers after a small bit change. Positive numbers get their sign bit set, and negative numbers get all bits flipped. The same bisection then works and needs at most 64 rounds, so sort-merge is not forced. The budget is still useful at the end. When the elements left in the range fit in `element_budget`, they are sent to node 0, sorted, and the one with the wanted rank is picked. For 100,000 normal values, budgets of 0, 200, 2,000 and 20,000 bytes took 675, 417, 974 and 4,303 seconds. A small budget helps and a large one hurts. A full sort-merge of 8-byte floats would send $9 \cdot 10{,}000 \cdot 8 = 720{,}000$ bytes to node 0.
3. *Bandwidth model:* I write `seconds = read / 10 + sent + received` for one node, and then I find the busiest node. The simulator in the test file adds waiting time. Its results stay within 20% of `predicted_mode_seconds` in the tests.
4. *Why the first solution can win:* With few different values the tables are a few dozen bytes, so there is little to save. Real links also have a fixed cost per message, and the exchange sends up to 90 messages where the first version sends 9. The improved version wins when $de$ is large compared with that fixed cost. The number of different values decides this.
5. *Sending only the top few values:* This is not exact. Let each of ten nodes hold five private values three times each and the value 777 twice. Every local top five misses 777, but its global count is 20 and the others have 3. A repair is to bound what was not sent. If each node's smallest sent count is $t_i$, an unseen value has a count of at most $\sum t_i$. The answer is proven when the best exact count is above that sum, and otherwise the nodes send more.
6. *Huge range, approximate median:* Each node builds a quantile sketch, and sketches merge along the tree. KLL gives a bound on the rank error with high probability. A t-digest is more precise near the tails and has no comparable worst-case bound. The size depends on the wanted error, which is the trade between precision and bandwidth. A plain merge of sorted lists would send every element. Medians of medians are wrong too. The shards `[1, 2, 9]`, `[1, 3, 8]` and `[4, 5, 6]` have medians 2, 3 and 5, whose median is 3, but the global median is 4. Bisection stays attractive here, since doubling the range adds only one round.

**Pitfalls:**

- A guess of one byte, as in the source's cost estimate, fits only a tiny range. Sending just the left or right decision makes one byte enough for any range.
- `v % 10` as the owner sends everything to one node when all values are multiples of 10. A mixing hash avoids this.
- A read can end inside a value, so the leftover bytes must be kept for the next read.
- Use "at least the rank" when the count is compared, and move `lo` to `mid + 1`. Setting `lo = mid` loops forever on a range of two values.
- Bucket pruning must keep buckets that equal the lower bound, or a tie can return the wrong value.
- If `send` waited for the receiver, a round in which everyone sends first would deadlock. Pairs would then need an agreed order.
- In a language where the remainder can be negative, such as C++, `v % 10` can give a negative worker id.

**How to say it in the interview:**

1. "I will write the cost model first. Reading costs a tenth of a second per byte, and each byte on a link costs one second at both ends."
2. "Copying everything spends 90 times as long on node 0's link as on reading. I will count locally and send the counts, and I will run that version first."
3. "Node 0's link is now the bottleneck. I will give each value an owner, so ten links work at once and each owner reports one winner."
4. "For the median I will send counts and no elements. All nodes know the range, so one byte per round is enough to steer them."
5. "Now I will measure both against the model, with uniform, skewed and uneven data, and explain where the simple version is good enough."
6. "If you want to go further, I can prune by bucket totals for skewed values, or stop the median early for an approximate answer."

**Preparation from the source:** Write counting and a median for one node quickly, so that the time goes to the network part. The usual streaming median keeps a max-heap for the lower half and a min-heap for the upper half, and their sizes differ by at most one. Practice the bisection loop, and rewrite the cost model each time the strategy changes. Candidates lost points when they skipped the two speeds and improved the wrong part.

All examples and measured numbers here are mine, because the source shows none.
