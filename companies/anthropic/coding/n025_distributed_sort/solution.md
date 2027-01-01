# n025 solution: Sort a dataset that is spread across many nodes

The source gives only a title and two keywords, so there was no source example to check. The code follows the standard form of the problem and the Assumptions list in question.md.

**Clarifying questions:**

- What must the final shards look like? I assume that each one is sorted, and that node $i$ holds nothing larger than node $i + 1$.
- How even must the sizes be? I assume a fixed limit first, and I offer exact sizes as an extension.
- Can there be many equal values? I assume yes, because this case breaks simple solutions.
- What is slow: reading, computing or the network? I assume the network.
- Does one shard fit in memory? I assume yes, and I name external sorting as the change if it does not.
- Does `send` block, and does `recv` name its sender? I assume that `send` does not block and that `recv` names the sender.

**Brute force:** Send everything to node 0, sort it there and send the shards back. Let $N$ be the number of values and $p$ the number of nodes. Node 0 receives and then sends $(p-1)N/p$ values, so its traffic is close to $2N$. It also needs memory for all $N$ values, which the question rules out, and one processor does all $O(N \log N)$ comparisons. `gather_sort` does this, and it is still the reference answer for tests.

**Optimal approach:** The method is called sample sort. The key insight is that the nodes only need to agree on $p - 1$ boundary values. A small sample is enough to choose good boundaries. After that, each value travels directly to its final node, and it travels once.

1. **Sort locally:** Give each value a unique name, the triple (value, node, position). Equal values now have an order, so a boundary can fall inside a long run of equal values.
2. **Agree on a stride:** Node 0 adds up the shard sizes and broadcasts $s = \max(1, \lfloor N / (4p^2) \rfloor)$.
3. **Sample:** Each node sends the last triple of every full block of $s$ sorted values. Each sample stands for $s$ values, so a large shard sends more samples than a small one.
4. **Choose boundaries:** Node 0 sorts the $m$ samples and picks the ones at positions $\lfloor km/p \rfloor$ for $k = 1, \dots, p - 1$. It broadcasts these $p - 1$ splitters.
5. **Cut and exchange:** Each node finds its cuts by binary search and sends part $k$ to node $k$.
6. **Merge:** Each node receives $p$ sorted runs and merges them with a heap.

The binary search has three cases for equal values. A node before the splitter's node keeps all equal values below the cut. A node after it puts them above the cut. The splitter's own node cuts right after the splitter's position.

**Why it is balanced:** Take any sample $x$, and let $S$ be the number of samples up to and including $x$. On each node, the number of values up to $x$ is at least $s$ times the local samples up to $x$, and it exceeds that by at most $s - 1$. Summing over the nodes gives a global rank $R$ with

$$sS \le R \le sS + p(s - 1).$$

Two neighboring splitters are at most $m/p + 1$ samples apart, and $sm \le N$. A final shard therefore holds at most $N/p + s + p(s - 1)$ values. The same bound holds for the first and the last shard. When $s = 1$, this is $N/p + 1$. When $s > 1$ and $p \ge 2$, we have $s \le N/(4p^2)$, so the shard holds at most $\left(1 + \tfrac14 + \tfrac1{4p}\right) N/p \le 1.375\,N/p$. The proof never uses how the values are placed, so uneven shards and repeated values are covered.

**Why it is optimal:** I claim this for the model in which values are opaque, so a value reaches another node only when it is sent.

- **Traffic:** Take an input in which no node can keep any of its starting values within the size limit. One example is equal sorted shards moved by $p/2$ nodes, for an even $p \ge 6$ and $N$ much larger than $p$. All $N$ values must then cross the network. The exchange sends each value at most once, so it matches this bound. For randomly placed values in equal shards, an average of $(1 - 1/p)N$ values must move.
- **Extra traffic:** There are fewer than $8p^2$ samples, because $s = 1$ implies $N < 8p^2$ and otherwise $s > N/(8p^2)$. The overhead is $O(p^2)$ numbers, which is small when $N$ is much larger than $p^2$.
- **Computing:** Comparison sorting needs $\Omega(N \log N)$ comparisons in total, so some node does at least $\Omega((N/p) \log N)$. With equal starting shards, each node spends $O((N/p)\log(N/p))$ on sorting and $O((N/p) \log p)$ on merging. Their sum is $O((N/p) \log N)$.

I ran both versions on 10 nodes with 4,000 random values each, with five random seeds. The simple version put $1.8N$ on the busiest node. Sample sort put $0.22N$ to $0.23N$ on the busiest node, and all its messages together were $0.93N$ to $0.94N$. Its largest shard was 5% to 16% above the average.

**Complexity:** Let $n$ be the largest starting shard, and recall that a final shard is $O(N/p + 1)$.

| Function | Time on a node | Traffic of the busiest node |
|---|---|---|
| `gather_sort` | $O(N \log N)$ on node 0 | about $2N$ |
| `distributed_sort`, `sort_records` | $O(n \log n + p \log n + (N/p) \log p)$, plus $O(p^2 \log p)$ on node 0 | at most $n + 1.375N/p + 1$, plus the samples and splitters |
| `exact_sort` | the same, plus $O(N/p + p)$ | the same, plus at most $O(N/p)$ |
| `is_globally_sorted` | $O(n)$ for the shards that it is given, plus $O(p)$ on node 0 | $O(1)$, and $O(p)$ on node 0 |
| `external_sort` | $O(N \log N)$ | none |

The samples and splitters add $O(p^2)$ numbers on node 0. A node that starts with a share $n/N$ of the data sends about that share of the samples, so this part is $O(p)$ for equal shards and $O(p^2)$ for a node that starts with nearly everything.

Memory is $O(n + N/p)$ values on each node, plus $O(p^2)$ samples on node 0.

**Variants:**

1. **Exact sizes:** Run the base, then share the $p$ sizes. Each node now knows the global rank of all its values, so it knows which ones belong elsewhere. A splitter's rank is at most $ps + 1$ away from its ideal place, and $ps \le N/(4p)$ when $s > 1$. So at most about $N/4$ values move a second time. In five runs of the setup above, all messages together were between $1.00N$ and $1.04N$.
2. **Records:** The triple is (key, node, position), and the whole record travels only in the exchange. The local sort, the triple order and the merge all keep the starting order of equal keys. This makes the full sort stable.
3. **Check the result:** Each node checks its own order and sends that answer with its first and last value. Node 0 drops the empty shards and compares each last value with the next first value. It broadcasts one Boolean.
4. **External sort:** Read `memory_items` integers, sort them and write one run to disk. Then merge the runs with a heap, which holds one integer per run. The code opens at most 16 runs at a time and merges in several passes when there are more. The read buffers count against memory too. I tried 60,000 values with runs of 1,000, all 60 files open at once, and the default buffers. In Python 3.14 the peak memory was about 8.5 MB, and the values themselves need only about 2 MB in a list. Runs are written as hexadecimal text, because Python refuses to convert decimal text above 4,300 digits.

**Follow-ups:**

1. **How much data must cross:** For opaque values, up to $N$ values in the worst case and $(1 - 1/p)N$ on average for random placement. Sample sort adds only the samples and the splitters. Compression helps in practice, because each part is sorted and neighboring integers have small gaps.
2. **Half of the values are equal:** If I cut by value alone, one node gets all of them, which is $N/2$ values. With triples, the run is split over several nodes and the bound of $1.375N/p + 1$ still holds. If the caller needs all equal keys on one node, as in a group-by, then this limit cannot hold. I would combine counts locally before the exchange.
3. **1,000 or 10,000 nodes:** Up to $8p^2$ samples at node 0 become the problem, which is 8 million at 1,000 nodes. I would use random samples of about $O(p \log N)$ in total, which gives balance with high probability, or refine the splitters in rounds with histograms. The broadcast should use a tree. The exchange sends $p^2$ messages, so I would sort in two levels: first between groups of about $\sqrt{p}$ nodes, then inside each group. Each value then travels twice, but each node sends far fewer messages.
4. **Slow or failed nodes:** I would save the splitters and each sorted part to replicated storage. The parts are then a fixed function of the input and the splitters, so another node can redo one part without a full restart. For a slow node, I would start a second copy of its task and keep the first result. The cost is more disk writing.
5. **`send` blocks:** The exchange can then deadlock, because every node sends before it receives. I would use a combined send and receive call, or receive on a background thread. A schedule of pairs also works, where the lower id sends first in each pair. The gather and the broadcast are safe, because node 0 only receives in one and only sends in the other.
6. **`recv()` from any sender:** I would wrap each message as (sender, phase, payload) and keep early messages in a buffer by phase and sender. Without the phase, a fast node's exchange data can arrive while a slow node still waits for the splitters.
7. **Nothing lost or duplicated:** Each node computes its count and the sum of a strong 64-bit hash of its values, modulo $2^{64}$, before and after the sort. Node 0 compares the totals. Order does not change a sum. I would not use XOR, because two copies of one value cancel each other. Equal totals are strong evidence and not a proof.
8. **Where does the time go:** Assume 10 nodes, 10 GB per node, 1 GB/s disks and 100 MB/s links that send and receive at once. Reading takes 10 seconds, and the exchange takes about 90 seconds. I would first shrink the exchange through compression. I would also overlap it with the merge.
9. **When is the simple version right:** It is right when all data fits easily on one node and the total is small, for example when $N$ is near $p^2$. The samples are then about as large as the data. It has less code and fewer steps to get wrong.

**Pitfalls:**

- Cutting by value alone sends every copy of a common value to one node.
- Taking the same number of samples from every node is wrong when the shards differ in size. A node with 10 values would count as much as a node with 10 million.
- Using the smallest and largest value to form equal ranges fails on skewed data.
- `N < p` and empty shards produce fewer samples than nodes, so a splitter may not exist.
- Sorting the received data from scratch still works, but it ignores that each run is already sorted.
- NaN compares false with everything, so it silently breaks the order.
- In the checker, an empty shard between two others can hide a wrong boundary.

**How to say it in the interview:**

1. "I will restate the goal: sorted shards, in node order, with similar sizes and little traffic. May I assume that the network is the bottleneck?"
2. "The simple version collects everything on node 0. It costs about $2N$ on one link and needs all the memory there. I will write it first as a reference."
3. "The nodes only need to agree on $p - 1$ boundaries. So I sort locally, sample at a regular stride, choose splitters and exchange once."
4. "Equal values are the hard case. I break ties by node and position, so a boundary can cut a run of equal values."
5. "Each sample stands for $s$ values, so the error of a boundary is at most $p$ times $s$. That lets me choose the stride and prove the size limit."
6. "I test with random data, one full node, all values equal and fewer values than nodes. Then I count the traffic and discuss larger clusters and failures."
