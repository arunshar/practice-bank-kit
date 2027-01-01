# u108 solution: Path queries that allow only edges below a length limit

**Clarifying questions:**

- Is the limit strict? The source says that every edge on the path must be shorter than the limit.
- Does the limit apply to each edge alone, or to the total length of the path? Here it applies to each edge alone.
- Do I know all queries before I answer the first one? That decides between the two designs below.
- Can two nodes share several edges, and can the graph have separate parts? Both are possible.
- Must the answers keep the input order? Yes.

**Brute force:** For each query, run a graph search from `p` that uses only edges shorter than `limit`, and check whether it reaches `q`. One search takes $O(n + E)$ time, so $Q$ queries take $O(Q(n + E))$. With all three numbers at $10^5$ that is about $2 \cdot 10^{10}$ steps.

**Optimal approach:** The path itself does not matter. The question is only whether `p` and `q` lie in the same connected part of the graph that keeps the edges below `limit`. When the limit grows, edges are only added, so connected parts can only merge. Union-find handles merges well. The queries are all known, so I can answer them in the order that suits me.

1. Sort the edges by length.
2. Sort the indexes of the queries by limit. Keep the indexes, because the answers must go back to the input order.
3. For each query in that order, merge the ends of every unused edge with `length < limit`. An edge that was used for a smaller limit stays valid for every later query.
4. The answer is `True` when `p` and `q` have the same root. Store it at the index of the query.

This trace uses example 1, where the sorted edges are 0-1 (2), 1-2 (4), 2-0 (8) and 1-0 (16):

| Query | Edges added first | Groups | Answer |
|---|---|---|---|
| `[0, 1, 2]` | none, because 2 is not below 2 | {0}, {1}, {2} | `False` |
| `[0, 2, 5]` | 0-1 (2) and 1-2 (4) | {0, 1, 2} | `True` |

**Why it is optimal:** The method is correct because, when a query is answered, the groups are exactly the connected parts formed by the edges below its limit. For a lower bound, take one query on two nodes and $E$ edges between them, all with a length of at least `limit`. The answer is `False`. An algorithm that skips one edge cannot know that this edge is not shorter than the limit. So every edge must be read, and every query needs an answer, which gives $\Omega(E + Q)$. The logarithms come from the two sorts, and I do not have a proof that they are needed. Lengths up to $10^9$ fit in 30 bits, so a radix sort could replace both sorts. I would mention that and use the built-in sort.

**Complexity:** Here $\alpha$ is the inverse Ackermann function, which is at most 4 for any input that fits in a computer.

| Function | Time | Extra space |
|---|---|---|
| `limited_paths_exist`, `reachable_counts` | $O(n + E \log E + Q \log Q + (E + Q)\,\alpha(n))$ | $O(n + E + Q)$ |
| `LimitedPathService`, setup | $O(n + E \log E + E \log n)$ | $O(n)$ after setup, and $O(E)$ more during the sort |
| `path_exists`, `longest_edge_needed` | $O(\log n)$ | $O(1)$ |

I ran both versions in Python on a random graph with $n = E = Q = 10^5$. Each one used about half a second of processor time.

**Variants:**

1. **Queries arrive one at a time:** The source names the standard answer. Build a minimum spanning forest, which is a set of shortest edges that connects everything without a cycle. The largest edge on the forest path between `p` and `q` is the smallest possible longest edge, so the answer is `True` when it is below `limit`.

   The code stores this information in the union-find tree itself. It merges by size and does not shorten paths, so every node is at most $\log_2 n$ steps from its root. Each link remembers the length of the edge that created it. Edges come in sorted order, so links never get shorter on the way up. Two nodes are connected below a limit exactly when the links between them are all below it. A query climbs from the node with the shorter link until both sides meet. The last link it used is the longest one. If both sides end at different roots, no path exists.
2. **How long must an edge be:** This is the same climb, and it returns the last link. `path_exists` then compares the result with `limit`.
3. **Count the reachable nodes:** Union-find already stores the size of each group at its root. Return that size in place of the comparison.

**Follow-ups:**

1. **An edge equal to the limit is allowed:** Change `<` to `<=` in step 3, and change the comparison in `path_exists` in the same way. Nothing else changes.
2. **New edges between the queries:** The sorted order no longer helps, because a short edge may arrive late. Keep a minimum spanning forest. When an edge of length $w$ arrives between two connected nodes, find the longest edge on their forest path. If that edge is longer than $w$, replace it. A link-cut tree does this in $O(\log n)$ amortized time per edge and per query. If new edges are rare, I rebuild the service from the at most $n - 1$ forest edges plus the new edge, which takes $O(n \log n)$ time.
3. **Limits on grid cells:** Connect each pair of neighboring cells with an edge whose length is the larger of the two heights. Two different cells are then connected below a limit exactly when a path of cells below the limit joins them. A query from a cell to itself needs a separate check, because the cell alone must be below the limit. Question u032 in this bank is a close relative.
4. **A limit on the total length:** The method does not work. Membership in a group says nothing about the sum of the lengths. That version is a shortest-path problem, so I would run Dijkstra's algorithm once for each different start node and compare the distance with the limit.
5. **Edges that do not fit in memory:** Read the edges in blocks. After each block, build the minimum spanning forest of the kept edges and the new block, and drop all other edges. A dropped edge is a longest edge on some cycle, so shorter or equal edges can replace it on every path. The memory is $O(n + B)$ for a block of $B$ edges. At the end, answer the queries on the kept edges.

**Pitfalls:**

- Writing `<=` in the merge step uses edges that are equal to the limit. The source's first query catches this.
- Forgetting the original indexes returns the answers in the order of the limits.
- Starting a new union-find for each query throws away the work of the earlier ones.
- Storing edges in a dictionary by node pair loses parallel edges, or keeps the longer one.
- In variant 1, normal path compression destroys the link lengths on the way up, so the climb would be wrong.
- Reading the limit as a limit on the sum leads to Dijkstra's algorithm and a much slower answer.
- A recursive `find` can pass Python's recursion limit on a long chain if merges ignore the group sizes.

**How to say it in the interview:**

1. "The limit applies to each edge and it is strict. All queries are known up front. Is that right?"
2. "A search per query would be about $2 \cdot 10^{10}$ steps, so I need to share work between queries."
3. "I only need to know whether two nodes are connected by edges below the limit. When the limit grows, groups only merge, so I sort the queries by limit and the edges by length."
4. "For each query I merge all edges that are now short enough, and then I compare two roots. I keep the index of each query to restore the order."
5. "I trace your first example. The edge of length 2 is not below the limit 2, so the first answer is false. Then the edges 2 and 4 join all three nodes, so the second answer is true."
6. "The time is the cost of two sorts plus almost constant work per edge and query. If queries arrive one at a time, I build a minimum spanning forest and compare its longest edge on the path with the limit."

**Practice:** Write the version with sorted queries and trace both source examples. Then test an edge whose length equals the limit, and two nodes in separate parts of the graph.
