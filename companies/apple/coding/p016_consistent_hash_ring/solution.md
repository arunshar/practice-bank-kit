# p016: Consistent hashing ring by hand, solution

The source gives only a short summary of this question, so there is no source example to check against. All examples are mine, and the tests cover each one.

**Clarifying questions:**

- Is a key that lands exactly on a node owned by that node? I assume yes.
- What happens when two nodes share a position? I let the smaller name win, so every client agrees.
- May I pick the hash function, and must different machines agree on it? I assume yes to both.
- What should a lookup on an empty ring return? I return `None`.
- Do lookups greatly outnumber node changes? I assume yes, so I make lookups fast and accept a linear cost for changes.
- Do you want several positions per node now, or as an extension? I build one position first and leave room for more.

**Brute force:** Store the nodes in any order. For each key, compute the clockwise distance `(node_position - key_position) % ring_size` to every point and keep the smallest. With $P$ points on the ring, a lookup costs $O(P)$ time. Adding a node costs $O(1)$ per point.

**Optimal approach:** Keep all points in one list sorted by position. The clockwise walk from a key ends at the first point whose position is greater than or equal to the key's position. That is exactly what a binary search for the left insertion index finds. If the index falls past the end of the list, the walk has passed position 0, so the answer is the first point. The expression `index % len(points)` covers this case.

Each point is a pair `(position, node)`. Python compares pairs by position and then by name, so the tie rule comes from the sort order. The search looks for `(position, "")`. The empty string is smaller than every valid name, so a point exactly at the key's position is included and the smallest tied name comes first. Both tied points stay in the list, so removing the winner reveals the other one.

To add a node, append its points and sort again. The list is then two sorted runs, which Python's sort merges in linear time. To remove a node, filter its points out.

**Why it is optimal:**

- **Lookup:** Suppose that an algorithm only compares the key's position with node positions. With $N$ nodes that each own at least one position, there are $N$ possible answers. A decision tree with two-way comparisons needs at least $N$ leaves, so its depth is at least $\lceil \log_2 N \rceil$. With one point per node, binary search meets this bound up to a small constant. The bound does not cover methods that compute with the position itself, such as a table of buckets.
- **Keys moved:** When a node joins, a key changes owner only if the new node now comes first on its walk. So every moved key goes to the new node, and no key moves between two old nodes. If the new node must end up with a fair share of $K/(N+1)$ out of $K$ keys, at least that many keys must move under any scheme. The ring moves exactly the keys that the new node receives, so it wastes no movement.

**Complexity:** $P$ is the total number of points, $V$ is the number of points of the changed node, and $N$ is the number of nodes. Hashing a string is counted as $O(1)$.

| Operation | Time | Extra space |
|---|---|---|
| `get_node`, `owner_at` | $O(\log P)$ | $O(1)$ |
| `add_node` | $O(P + V \log V)$ | $O(P)$ |
| `remove_node` | $O(P)$ | $O(P)$ |
| `nodes` | $O(N \log N)$ | $O(N)$ |
| `get_nodes` | $O(\log P + P)$ worst case | $O(\text{count})$ |
| `owned_positions` | $O(P)$ | $O(N)$ |
| `moves_if_added` | $O(P + V \log (P + V))$ | $O(P)$ |

The ring itself takes $O(P)$ space. The constructor adds the nodes one at a time and sorts after each one, so building a ring costs $O(N \cdot P + P \log P)$ time. Collecting all the points first and sorting once would cost $O(P \log P)$.

**Variants:**

1. **Several positions per node:** With one point per node, the arcs differ a lot in length. If points are uniform and independent, the longest of $N$ arcs has an expected share of $H_N / N$, where $H_N$ is the harmonic number. That is about $\ln N$ times the fair share. With $V$ points per node, the relative standard deviation of one node's share is $\sqrt{(N-1)/(NV+1)}$, which is close to $1/\sqrt{V}$ for large $N$. A weight multiplies the number of points, so the expected share grows in proportion.
2. **Copies of a key:** Walk clockwise from the owner and skip every node that was already seen. The skip matters because the next point can belong to the same node. The walk stops after `min(count, N)` different nodes, so it does not loop forever.
3. **Balance report:** Each point owns the positions after the previous point, up to and including its own. The first point also owns the stretch after the last point, so the code starts with the last position minus `ring_size`. A tied later name adds 0.
4. **Transfer plan:** Merge the new points into the sorted list. Each new point that is first at its position takes the arc from the previous point to itself. No old point lies strictly inside that arc, so the whole arc has one old owner.

**Follow-ups:**

1. **Why not the remainder?** Going from $N$ to $N+1$ nodes changes the remainder for almost every key. For a uniform hash, a key stays only when `hash % N == hash % (N + 1)`. This holds for a $1/(N+1)$ share of the hash values, so a share of $N/(N+1)$ moves. With 9 nodes growing to 10, that is 90%. For a cache, this is a burst of misses that lands on the database.
2. **How many keys move?** On a join, the expected share is $1/(N+1)$ for equal nodes. On a leave, only the keys of the lost node move, which is $1/N$ on average. With one point per node, all of them go to a single neighbor, which can overload it. With many points per node, they spread over many neighbors.
3. **How many positions?** I start near 100 to 200 per node and then measure. At $V = 100$ the relative standard deviation is about 10%. More points cost memory and slower changes, but lookup time grows only with the logarithm.
4. **Separate machines and racks:** `get_nodes` already returns different nodes. For racks, I store the rack of each node and also skip nodes whose rack was seen. If there are fewer racks than copies, I fall back to different nodes and raise an alert.
5. **Popular key:** The ring does not help, because one key has one owner. I would keep a small local cache in front, or spread the key over several copies and read a random one. Consistent hashing with bounded loads caps each node at a set multiple of the average load and passes the overflow clockwise.
6. **Threads:** I treat the sorted list as immutable. A writer takes a lock, builds a new list, and replaces one reference. A reader takes that reference once at the start of the lookup, so it sees either the old ring or the new ring. The code in this folder changes the list in place on add, so it needs this change before threads share it.
7. **Clients that disagree:** Two clients can send the same key to different nodes for a while. For a cache, this costs extra misses and can serve a stale value, so I use expiry times. For a store of record, I give each ring a version number from a consistent service such as etcd, and a node rejects requests that carry an old version.
8. **Alternatives:** Rendezvous hashing scores every node for a key and picks the highest score. It needs no ring and balances well, but a plain lookup costs $O(N)$, so I pick it for small clusters. Jump consistent hash uses almost no memory and balances very evenly. It numbers the buckets, so only the last one can leave cleanly, and it fits numbered shards. A fixed number of slots, as in Redis Cluster, stores an explicit slot table and gives operators direct control.
9. **Around Kubernetes:** Proxies such as Envoy offer ring hash load balancing, which sends one session to the same pod while pods come and go. A sharded controller can also use a ring to split objects among its replicas. A plain Service does not do this for each key.

**Pitfalls:**

- Python's built-in `hash` is salted per process for strings. Two servers would then disagree about every key, so use a fixed hash function.
- The wrap is easy to miss. A key after the last node belongs to the first node, and without the wrap the code raises `IndexError`.
- `bisect_right` on positions sends a key that sits exactly on a node to the next node.
- A dictionary from position to node loses a node when two nodes collide. Removing the winner then deletes the position for both.
- The label `"a" + "#1"` equals the name of a node called `a#1`. The code bans `#` in names for this reason.
- `get_nodes` must count different nodes. Counting points can return the same machine twice.
- A hash function that returns a negative number breaks the wrap without any error, so the code checks the range.
- An add that fails halfway can leave some points behind. The code computes all points before it changes anything.

**How to say it in the interview:**

1. "A remainder moves almost every key when the node count changes. A ring moves only the keys of the node that changed."
2. "I put nodes and keys on the same circle. A key belongs to the first node clockwise, and I include the key's own position."
3. "I keep the points sorted. A lookup is a binary search with a wrap at the end, so it takes logarithmic time. An add or a remove is linear, which is fine because lookups dominate."
4. "I store pairs of position and name, so a tie has the same winner on every machine. I also need a hash that is the same in every process."
5. I write the code and trace four keys by hand: one between two nodes, one exactly on a node, one just past a node, and one past the last node.
6. "One point per node gives uneven load. Next I would add several points per node, then weights, and then copies on different nodes."
