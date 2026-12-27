# g004 solution: Friend graph with a timeline

**Clarifying questions:**

- Is the log sorted by time, and can several events share a timestamp? If they share one, do they apply together?
- Are people given as labels or as integers 0 to N-1? Do people with no events still count toward N?
- Can the same pair become friends twice, and what does an unfriend on a non-friend pair do?
- What should I return when the group never becomes connected?
- Are all queries known up front (offline), or do they arrive one at a time between events (online)?
- For the hop question, do you want one person's eccentricity or the whole graph's diameter, and at which time?
- For the diameter question, does "after which" mean the condition must keep holding to the end of the log?

**Brute force:**

After each event, rebuild the graph and run BFS from one person to see if everyone is reached. With $E$ events and $N$ people this costs $O(E(N + E))$ time. For pairwise queries the same rebuild per query costs $O(Q(N + E))$.

**Optimal approach:**

*Base problem.* Sort the log by time and keep a union-find (disjoint set union) over the N people. Each union of two different groups lowers the group count by one. The first timestamp at which the count reaches 1 is the answer. The key insight is that a friend-only log only merges groups and never splits them. So we never need to look back, and union-find handles merges in near-constant time.

*Follow-ups 1 and 2 (pairwise queries and unfriend events).* Plain union-find cannot delete an edge. The offline trick turns deletions into time ranges.

1. Number the distinct timestamps as snapshots $0 \ldots m-1$. Snapshot $i$ is the graph after every event at time $T_i$.
2. Replay the log once. Each friendship becomes an alive range $[l, r)$ of snapshots, from its friend event to its unfriend event (or to $m$ if it never ends).
3. Build a segment tree over the snapshot indices. Store each alive range on the $O(\log m)$ tree nodes that exactly cover it.
4. Walk the tree depth first. On entering a node, union every edge stored there. On leaving, roll those unions back. At leaf $i$ the union-find holds exactly the edges alive at snapshot $i$. Answer that leaf's queries and record its group count.

Rollback needs a union-find without path compression, because path compression rewrites many pointers and cannot be undone cheaply. Union by size alone keeps trees at depth $O(\log N)$, so find stays $O(\log N)$. Each union pushes one record onto a stack, and undo pops it.

A query at time $t$ goes to snapshot $\text{bisect\_right}(T, t) - 1$. A result of $-1$ means no event has happened yet.

*Follow-up 3 (maximum hops).* Build the graph at the chosen snapshot and run BFS. With a source, the answer is the largest BFS distance from it. Without a source, run BFS from every person and take the largest finite distance.

*Follow-up 4 (connected with diameter at most k).* For a friend-only log, adding an edge never disconnects the graph and never makes any distance longer. So "connected and diameter at most k" is monotone over snapshots: once true, it stays true. Binary search over snapshots, and check each probe with an all-pairs BFS. With unfriend events the condition is no longer monotone, so binary search is wrong. Replay the log once, check every snapshot, and return the start of the final run of good snapshots.

**Why it is optimal:**

- Base: any correct algorithm must read every event up to the answer, since the last event read could be the one that joins the final two groups. That gives $\Omega(E)$. Sorting adds $O(E \log E)$ when the log is unsorted. Union-find adds only an inverse Ackermann factor, so the method matches the lower bound up to that factor and the sort.
- Follow-ups 1 and 2: each edge lands on $O(\log m)$ tree nodes, and each union costs $O(\log N)$. No known offline method beats this by more than log factors in practice. Online fully dynamic connectivity has a cell-probe lower bound of $\Omega(\log N)$ per operation (Patrascu and Demaine), so polylogarithmic cost per event is the right target.
- Follow-up 4: the diameter needs real distances, which union-find cannot give. Computing the exact diameter of a sparse unweighted graph is believed to need roughly $N \cdot E$ time in the worst case, so the per-check BFS cost is reasonable. Binary search reduces the number of checks from $m$ to $O(\log m)$.

**Complexity:**

| Part | Time | Space |
|---|---|---|
| Base | $O(E \log E + E\,\alpha(N))$ | $O(N + E)$, or $O(N)$ if the log is already sorted and needs no copy |
| Follow-ups 1 and 2 | $O(E \log E + (E \log m + m + Q)\log N)$ | $O(N + E \log m + Q)$ |
| Follow-up 3 | $O(E \log E + N + E)$ with a source, $O(E \log E + N(N + E))$ without | $O(N + E)$ |
| Follow-up 4, friend only | $O(E \log E + \log m \cdot (E + N(N + E)))$ | $O(N + E)$ |
| Follow-up 4, with unfriend | $O(E \log E + m \cdot N(N + E))$ | $O(N + E)$ |

**Variants:**

- "Friends form a chain over time" is the base problem with different wording. The same union-find code solves it.
- The chess-piece framing (R and L among walls) was reported without rules. If it asks when two pieces can reach each other as walls appear, it is the same union-find over grid cells. If walls disappear, reverse time so that removals become additions, then use union-find again.

**Follow-ups:**

1. **Pairwise queries:** Use `TimelineConnectivity.are_connected_at`. If the log is friend-only, a simpler method works: sort queries by time, sweep events and queries together, and answer each query with a normal union-find. The segment tree is only needed once unfriend events appear.
2. **Fully dynamic connectivity:** Say three things. First, online deletion breaks union-find. Second, offline, the segment tree with a rollback union-find solves it in polylog time per event. Third, a true online answer needs link-cut trees (only for forests) or the Holm, de Lichtenberg and Thorup structure at $O(\log^2 N)$ amortized per update. In the room, write the rebuild-and-BFS version first if the interviewer wants working code fast. Then offer the offline method, which reuses the union-find from the base problem. One L4 interviewer kept asking for an optimization that reused the earlier union-find work, and the segment tree is exactly that reuse. If unfriend events only come after all friend events, a simpler trick applies: process the log in reverse so every unfriend becomes a friend.
3. **Maximum hops:** Ask the scope questions before coding. Then use `max_friend_hops`. Note that the diameter of each group is the largest eccentricity in it. For a tree you can get the diameter with two BFS passes, but for a general graph you need BFS from every node.
4. **Bounded diameter:** Use `earliest_connected_within_k`. Point out the monotone argument before you binary search, and point out that unfriend events break it. An exact incremental speedup is possible: once connected, keep the all-pairs distance matrix and update it per new edge $(u, v)$ with $d(x, y) = \min(d(x, y), d(x, u) + 1 + d(v, y), d(x, v) + 1 + d(u, y))$. That costs $O(N^2)$ per edge and avoids repeated BFS.

**Pitfalls:**

- Forgetting that isolated people count. With N = 3 and only (1, A, B, friend), the answer is None.
- Stopping on the first event of a timestamp. All events at one time apply together in input order, and only the final state counts. A friend followed by an unfriend at the same time cancels out, and an unfriend followed by a friend keeps the pair as friends.
- Treating a repeated friend event as a second edge. A later single unfriend then leaves a ghost edge behind. Store friendships as a set keyed by the sorted pair.
- Using path compression in the rollback union-find. It makes undo incorrect.
- Applying binary search to follow-up 4 when unfriend events exist. The condition is not monotone there.
- Deep recursion in the segment tree walk. The code uses an explicit stack so long timelines do not hit Python's recursion limit.
- Off-by-one on query times. A query at time $t$ includes events at exactly $t$.

**Reference example check:** Both examples from the record match the code. The base log gives 5, and the two follow-up queries give false and true.

**How to say it in the interview:**

1. "I will treat the people as nodes and friendships as edges. The question is when the graph first has one connected component."
2. "Friend events only merge groups, so a union-find with a component counter answers the base problem in one pass. It is near linear after sorting."
3. "For queries at many times, I can sort the queries with the events and sweep. Union-find cannot delete edges, so unfriend events need something else."
4. "Offline, I turn each friendship into an alive time range, put the ranges on a segment tree over time, and walk it with a union-find that can roll back. That is polylog per event. Online, the answer is the Holm, de Lichtenberg and Thorup structure, which I would not code in 45 minutes."
5. "Distance questions need BFS because union-find has no distances. For the diameter bound, adding edges is monotone, so I binary search the snapshot. Unfriend events break that, so I scan instead."
6. "I will test the empty log, a single person, isolated people, ties at one timestamp, and a friend plus unfriend at the same time."
