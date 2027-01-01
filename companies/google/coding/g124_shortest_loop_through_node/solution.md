# g124 solution

Let $E$ be the number of edges and $V$ the number of different nodes in them, so $V \le 2E$.

**Clarifying questions:**

- Are the edges strictly directed? The source says yes.
- What should I return when `v` is on no cycle, `-1` or infinity?
- Can an edge go from a node to itself, and does that count as a cycle of length 1?
- Is the length the number of edges, or do edges have weights?
- Do I need the cycle itself, or only its length?

**Brute force:** Start at `v` and try every path that repeats no node, until an edge leads back to `v`. Keep the shortest. The number of such paths can grow exponentially with the number of nodes, so this only works for tiny graphs. The test file uses it as a check.

**Optimal approach:** A cycle through `v` is a path from `v` to some node $u$, followed by an edge from $u$ back to `v`. Its length is the length of the path plus 1. So we want the nearest node $u$ that has an edge to `v`.

Breadth-first search (BFS) visits nodes in order of their distance from `v`, which makes this easy.

1. Build a dictionary from each node to the targets of its edges.
2. Start the search at `v` with distance 0.
3. Take the next node from the queue and look at each of its edges. If an edge leads to `v`, return the distance of the node plus 1.
4. Otherwise, give each new target its distance and add it to the queue.
5. If the queue runs empty, return `-1`.

**Why it is correct:** Nodes leave the queue in order of distance that never goes down. The first node found with an edge to `v` therefore has the smallest distance among all such nodes. A shortest path from `v` to that node repeats no node, so the closed trip is a real cycle. Every cycle through `v` ends with such an edge, so none can be shorter.

Here is the trace for example 1, with `v = 0`.

| Node taken | Distance | Edge | Effect |
|---|---|---|---|
| 0 | 0 | 0 to 1 | node 1 gets distance 1 |
| 1 | 1 | 1 to 2 | node 2 gets distance 2 |
| 2 | 2 | 2 to 0 | the edge leads to `v`, so return 3 |

**Why it is optimal:** Take an input whose answer is `-1`, and suppose a correct algorithm leaves one edge unread. That edge could be `(v, v)`, and then the answer would be 1. So the algorithm must read all $E$ edges, which takes $\Omega(E)$ time.

**Complexity:** Hashing a node label is treated as constant time.

| Function | Time | Space |
|---|---|---|
| `shortest_cycle_through`, `shortest_cycle_nodes` | $O(V + E)$ expected | $O(V + E)$ |
| `lightest_cycle_through` | $O(E \log E)$ expected | $O(V + E)$ |
| `shortest_undirected_cycle_through` | $O(V + E)$ expected | $O(V + E)$ |

Building the dictionary reads every edge. If the interviewer hands you an adjacency list, the search reads only the edges of nodes that it takes from the queue.

**Variants:**

1. **Infinity for a missing cycle:** Return `math.inf` in the last line. This is handy when the caller takes a minimum over many nodes. With `-1`, such a caller must skip the missing answers first.

**Follow-ups:**

1. **Return the cycle:** Store the parent of each node in place of its distance. When an edge leads back to `v`, follow the parents from the current node to `v` and reverse the list. The cost does not change.
2. **Weighted edges:** Use Dijkstra's algorithm. Put the targets of `v`'s own edges into the heap first, and do not give `v` a distance of 0. Then `v` is treated like any other target. Return the total when `v` leaves the heap. Returning when an edge to `v` is first seen would be wrong, because a lighter way back may still be in the heap. Negative weights would need Bellman-Ford and a check for negative cycles.
3. **Edges that go both ways:** Suppose you add both directions to the directed code. Every node with a neighbor then gets the answer 2, or 1 if it has an edge to itself. The search walks over an edge and straight back, and that is not a cycle.
   - **Method:** Label each node with its branch, which is the first node after `v` on its BFS path. An edge between two different branches closes a cycle through `v`, with length equal to the two distances plus 1. Return the smallest such length.
   - **Why it works:** Paths in different branches share only `v`, so the cycle is real. In the other direction, a cycle through `v` starts and ends in different branches, so one of its edges must change branch. The length found at that edge is at most the length of the cycle.
   - **Trap:** The first such edge found may be one longer than the best, so finish the search or at least the current level.
4. **Every node:** One search per node takes $O(V(V + E))$ time. First find the strongly connected components in $O(V + E)$ time. A node is on a cycle exactly when its component has at least two nodes or it has an edge to itself. All other nodes get `-1` at once, and each search can stay inside its own component.
5. **A very large graph:** Search from both ends. One search follows edges forward from `v`, and the other follows edges backward from `v`, which needs an index of incoming edges. If each node has about $b$ edges each way and the answer is $L$, each side explores about $b^{L/2}$ nodes, while one search from `v` explores about $b^{L-1}$. The two searches stop when no undiscovered meeting point can beat the best length found so far. If long cycles do not matter, I would also set a depth limit.

**Pitfalls:**

- **`v` blocked by the visited test:** The search marks `v` as seen at the start. If the code tests "already seen" first, it skips the closing edge and returns `-1` for every input. Test for `v` first, as the code does, or leave `v` unmarked at the start.
- **Off by one:** The answer is the distance of the current node plus 1, because the closing edge counts too.
- **Treating the graph as undirected:** Example 5 must give `-1`.
- **Any cycle in place of a cycle through `v`:** In example 3 the cycle 1, 2, 1 is shorter, but it does not contain node 0. Cycle detection with colors answers a different question.
- **Depth-first search:** It finds some cycle, and that cycle need not be the shortest.
- **Missing keys:** A node with no outgoing edge has no entry in the dictionary, so read it with a default.

**How to say it in the interview:**

1. "The edges are directed, and I will return `-1` when `v` is on no cycle. I count an edge from `v` to itself as length 1."
2. "The shortest cycle through `v` is a shortest path from `v` to some node, plus one edge back to `v`."
3. "BFS from `v` reaches nodes in order of distance, so the first edge that leads back to `v` gives the shortest cycle."
4. "I check for `v` before I check for visited nodes, because `v` itself is already marked."
5. "The time and space are $V + E$. I will trace the triangle, the open chain and an edge from `v` to itself."
6. "With weights I would switch to Dijkstra and stop when `v` leaves the heap."

**Time plan:** The source advises writing this search from memory in under 12 minutes. That leaves time for the tests and for a weighted or undirected follow-up.
