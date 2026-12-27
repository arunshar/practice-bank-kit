# l046: Solution

**Clarifying questions:**

- Does `[u, v]` mean that `u` comes first? Some versions of this problem store the pair the other way round.
- Is any valid order accepted, or do you want the smallest one?
- What should I return for a cycle? I use an empty list.
- Can edges repeat, and can a node point to itself?
- For the follow-up, does distance mean the fewest edges, the most edges or a sum of costs? Does direction count?
- Can the follow-up graph have cycles? The answer decides whether DFS with saved results is safe.

**Brute force:** Try every permutation of the nodes and check each one against all $m$ edges. This costs $O(n! \cdot (n + m))$ time. For the distance, list every route from the source to the target. A graph of $k$ diamonds in a row has $2^k$ routes, so this grows exponentially.

**Optimal approach:** The key insight is that a task with no unmet prerequisite can safely go next.

1. Count the incoming edges of each node, and store the outgoing neighbors of each node.
2. Put every node with a count of zero into a queue.
3. Take a node from the queue, append it to the order, and lower the count of each neighbor by one per edge.
4. Add a neighbor to the queue when its count reaches zero.
5. Return the order if it holds all $n$ nodes. Otherwise return an empty list.

This method is called Kahn's algorithm. A node enters the order only after all of its prerequisites, so every returned order is valid. Suppose the queue runs dry early. Every node that is left still has a prerequisite that is also left. Following those prerequisites backward through a finite set must repeat a node, and that repeat is a cycle. In the other direction, a node on a cycle can never reach a count of zero, so a cycle always makes the order too short.

For the distance follow-up, there are two methods:

- **BFS:** It visits nodes in rounds, first all nodes one edge away, then all nodes two edges away. The first time it reaches a node, the distance is the smallest one. It works with cycles.
- **DFS on a graph without cycles:** Let $d(u)$ be the fewest edges from $u$ to the target. Then $d(target) = 0$, and $d(u) = 1 + \min d(v)$ over the neighbors $v$ that can reach the target. DFS finishes all neighbors before it finishes $u$. Saving each $d(u)$ means that each edge is used only a constant number of times.

The report asks for DFS, so I would offer the DFS version and say why I would choose BFS for a general graph.

**Why it is optimal:** Take an input without a cycle, and suppose a deterministic algorithm answers without reading one of its edges. Replace that unread edge with `[u, u]`. The algorithm still gives the same order, but the right answer is now an empty list. The algorithm therefore has to read all $m$ edges, and it has to write $n$ nodes. This gives a lower bound of $\Omega(n + m)$, which matches the upper bound. For the distance, take an input with no route and replace an unread edge with a direct edge from source to target. The answer changes, so all $m$ edges must be read in that case too.

**Complexity:** In this table, $n$ is the number of nodes and $m$ is the number of edges.

| Function | Time | Extra space |
|---|---|---|
| `valid_order` | $O(n + m)$ | $O(n + m)$ |
| `fewest_edges_between` | $O(n + m)$ | $O(n + m)$ |
| `fewest_edges_acyclic` | $O(n + m)$ | $O(n + m)$ |
| `least_cost_between` | $O(n + m)$ | $O(n + m)$ |
| `most_edges_between` | $O(n + m)$ | $O(n + m)$ |

**Variants:**

- **Direction ignored:** Add each edge in both directions and run the same BFS. The saved-result DFS does not carry over, because walking an edge both ways creates cycles.
- **Costs on edges:** Process the nodes in the valid order. When the loop reaches a node, every edge into it was already handled, so its total is final. Negative costs are safe because there are no cycles. If the graph can have cycles and no cost is negative, use Dijkstra's algorithm. If costs can be negative and cycles exist, use Bellman-Ford, which also detects a negative cycle.
- **Longest route:** Give each edge a cost of -1 and find the cheapest route. This needs a graph without cycles. The longest simple path in a general graph is NP-hard, because it would answer the Hamiltonian path problem.

**Follow-ups:**

1. **Why a plain DFS with a visited set is wrong:** DFS can reach a node by a long route first. With edges `[0, 1]`, `[1, 2]`, `[0, 2]`, it may reach node 2 through node 1 and report 2, although the answer is 1. The visited mark then blocks the shorter route. There are three correct repairs. Save $d(u)$ on a graph without cycles. Visit a node again whenever the new depth is smaller, which allows at most $n$ visits per node and costs $O(n(n + m))$ time. Use BFS, which is the simplest one. In a rooted tree there is only one route between an ancestor and a descendant, so plain DFS is right there.
2. **Many distance queries:** For many targets and one source, run BFS once and keep the whole distance array. For many sources, group the queries by source and run one BFS per distinct source. A full table costs $O(n(n + m))$ time and $O(n^2)$ space. At $n = 10^5$ that is $10^{10}$ entries, so I would cache results only for popular sources.
3. **Report the cycle:** After the queue runs dry, start at any node that is left and keep stepping to a prerequisite that is also left. The first repeated node closes a cycle. Reverse the nodes between the two visits to print the cycle in edge direction. The nodes that are left are not all on a cycle, because some only sit behind one.
4. **Smallest order:** Replace the queue with a min-heap. Each step takes the smallest ready node, which gives the lexicographically smallest order. The time becomes $O(m + n \log n)$, because each node enters and leaves the heap once.
5. **Many workers:** Run all ready tasks as one round, then collect the tasks that became ready. With enough workers and equal task times, the number of rounds is the number of nodes on the longest route. No schedule can do better, because the tasks on that route must run one after another. In a real scheduler, the counts live in a store with atomic decrements, and a repeated completion message must not lower a count twice.

**Pitfalls:**

- Reading the edge direction backward gives a reversed order.
- Removing repeated edges in only one of the two structures breaks the counts. Count and lower each copy, or remove copies from both.
- A partial order must not be returned when there is a cycle.
- A label of -1 silently reaches the last element of a Python list, so the code checks every label.
- Recursive DFS fails on a chain of $10^5$ nodes, because Python's default recursion limit is 1000. The code uses an explicit stack.
- Saved DFS results need a separate "finished" mark. Without it, a node that cannot reach the target is explored again and again.
- Saved DFS results are wrong on a graph with cycles, because a node can be read before its value is final.

**How to say it in the interview:**

1. "I will confirm that `[u, v]` means `u` first, that any valid order is fine, and that a cycle returns an empty list."
2. "A task with no unmet prerequisite can go next. I will keep a count per task and a queue of ready tasks."
3. "If the order comes out shorter than `n`, every task left is waiting for another task left, so there is a cycle."
4. "Each node and each edge is handled a constant number of times, so the cost is $O(n + m)$. Let me trace the chain, the two-node cycle and a repeated edge by hand."
5. "For the distance, I first want to agree on the meaning. For the fewest edges I would use BFS, because the first visit is the shortest."
6. "If you prefer DFS, it works here because the graph has no cycle. I save the best distance from each node, and I use an explicit stack for deep graphs."

**Note on the source:** Both source examples are correct. The formal version covers only the order. The report names DFS for the distance and the trends report lists BFS, so the code holds one version of each.
