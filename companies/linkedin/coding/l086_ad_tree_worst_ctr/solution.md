# l086: Solution

**Clarifying questions:**

- Does an event ever arrive for an AdGroup or a Campaign, or only for an Ad?
- How do I know a node is an Ad, since `ADD` carries no type? Is an empty AdGroup a candidate?
- Are ids compared as strings, so that `A10` comes before `A2`?
- What is the CTR of an Ad with clicks and no impressions?
- How many queries are there compared with events, and how large is `k` in practice?

**Brute force:** Keep a log of all events and the parent of every node. For each query, find the leaves under the node, scan the whole log once per leaf to count clicks and impressions, and sort. With $E$ events, $L$ leaves and $n$ nodes this costs about $O(nh + LE + L \log L)$ per query, where $h$ is the depth.

**Optimal approach:** The key insight is to count at write time, so a query never reads the log.

- Each node stores its children, its parent and a map from date to `[clicks, impressions]`.
- An event walks from the Ad up to the root and adds 1 at each node. The statement asks for this roll-up, and the depth is at most 3 in the described hierarchy.
- A query walks the subtree with an explicit stack and collects `(ctr, id)` for every leaf.
- It then takes the `k` smallest pairs with `heapq.nsmallest`. The tuple order gives the required tie rule.

A float CTR is safe here. Python rounds `int / int` correctly, so equal fractions give the same float. Two unequal fractions $a/b$ and $c/d$ with $c > 0$ differ by a relative amount of at least $1/(bc)$. The counts are at most $2 \times 10^5$, so this is at least $2.5 \times 10^{-11}$. That is far larger than the float spacing of about $2 \times 10^{-16}$. When $c = 0$, the other fraction is positive and its float is positive too.

**Why it is optimal:** This argument covers a design that stores only per-node counts. Such a query must look at every leaf in the subtree. Any leaf that it skips could have CTR 0 and the smallest id, and would then belong first in the answer. Selecting with a heap of size `k` costs $O(L \log k)$, which is no worse than a full sort. It is not the tightest bound. A quickselect followed by a sort of the `k` winners takes $O(L + k \log k)$ expected time. I use the heap because it is one library call. An index that is maintained on writes can beat this bound, and follow-up 1 does that.

Be honest about the limits. A query on a Campaign with $10^5$ Ads takes tens of milliseconds or more in Python. If most of the $2 \times 10^5$ operations are such queries, the total is far too slow, even when `k` is 1. The read-heavy version below helps when many of those Ads have no clicks. It does not help much when almost every Ad has a positive CTR, because a query then steps over most of them. When `k` is also near $10^5$, the output itself is huge and no method can avoid writing it.

**Complexity:** Here $h$ is the depth, $s$ the subtree size and $L$ the number of leaves in it.

- `add_ad_entity` is $O(1)$.
- `consume_event` is $O(h)$.
- `get_worst_k` is $O(s + L \log k)$ time and $O(s)$ extra space.
- Stored space is $O(n + Eh)$ in the worst case.

**Variants:**

- **Program form:** `run_commands` parses the standard input format from the source and calls the class. It keeps an empty output line for `k = 0`.
- **Read-heavy form:** `ReadHeavyAdTree` keeps an ordered index on writes. It is described under follow-up 1. The source does not ask for it.

The source lists a file system design problem (LeetCode 588) as similar. Both keep a tree of named nodes and answer questions about one subtree or path.

**Follow-ups:**

These follow-ups are practice questions that I added. The source shows none.

1. **Cheaper queries:** Each node keeps a sorted list of the Ad ids below it. Each (node, date) pair also keeps a sorted list of `(ctr, id)` for the Ads with a CTR above 0. An event removes the old pair and inserts the new one in the lists of the Ad and its ancestors. A query first takes Ads with CTR 0 in id order, and then continues in the positive list. It costs $O(k + z)$, where $z$ counts the positive-CTR Ads it steps over. In the worst case $z$ is close to $L$, so say that openly. A Python list insert also shifts up to $L$ items. A balanced search tree brings an update to $O(h \log L)$. To remove the $z$ term, keep a second ordered set of zero-CTR Ads for each active date, at the price of more memory.
2. **Concurrency:** Two threads can both read a counter and then both write it, so one event is lost. A query can also see the Ad updated and the Campaign not yet updated. It can fail while it iterates over a map that a writer is changing. The simple fix is one lock per Campaign around writes and queries. For more throughput, send all events of one Campaign to one writer thread and let queries read a snapshot.
3. **Date ranges:** Sum each leaf's daily counts over the range, then rank by the summed ratio. Do not average the daily CTRs, because days have different traffic. The cost grows by a factor of the number of days $D$. Prefix sums over sorted dates make each leaf cost $O(\log D)$, but a late event then forces later sums to change. A Fenwick tree (a structure for fast range sums with updates) handles that.
4. **Many machines:** Partition the event stream by Campaign id, so one worker owns a whole tree and ancestor updates stay local. Store counts by (ad, date) and give each event a unique id, so a replayed event is not counted twice. A very large Campaign can be split by AdGroup. Each shard then returns its own worst `k`, and a coordinator merges those lists.

**Pitfalls:**

- Sorting by CTR alone loses the id tie rule.
- Dividing by zero happens for an Ad with no events or with clicks only.
- Ranking AdGroups is wrong, because the answer holds only leaves.
- Counts must be separated by date.
- A recursive walk is fine for three levels and fails on a very deep chain in Python.
- A negative `k` would slice from the end of a list, so reject it.
- With `k = 0` the program must still print an empty line.

**How to say it in the interview:**

1. Restate the tree, the three operations and the tie rule, and ask the clarifying questions.
2. Say that the counts are rolled up on each event, which costs only the depth of the tree.
3. Describe the query: walk the subtree, collect the leaves, take the `k` smallest by `(ctr, id)`.
4. State $O(h)$ per event and $O(s + L \log k)$ per query, and check the sample by hand.
5. Raise the weakness yourself: many queries on a large Campaign are slow.
6. Offer the ordered index, and name what it costs on writes and memory.
