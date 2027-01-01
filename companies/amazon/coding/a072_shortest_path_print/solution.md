# a072 solution: Print the shortest path in a graph

The report gives only a one-line task, so the first job in this round is to fix the requirements. Two short sentences can cover both forms: use breadth-first search (BFS) when every edge counts the same, and use Dijkstra's algorithm when edges have weights of at least 0.

**Clarifying questions:**

1. Do edges have weights? If they do, can a weight be zero or negative?
2. Are edges directed?
3. Do I get one source and one target, or do you want paths from one source to every node?
4. How does the graph arrive: an edge list, an adjacency list, a matrix or a node class?
5. What should I print when no path exists, and is any shortest path acceptable when several tie?
6. Which part of the code already in the editor belongs to this problem, and may I delete the rest?

**Brute force:** Enumerate every path that repeats no node with a depth-first search, and keep the shortest one. A complete graph on $n$ nodes has at least $(n-2)!$ such paths between two nodes, because each ordering of the other $n-2$ nodes gives one. The time is therefore factorial. The test file uses this method as the reference on small graphs.

**Optimal approach:** BFS visits nodes in order of distance from the source. It handles the source first, then every node one edge away, then every node two edges away. The first time that BFS reaches a node, it has used as few edges as possible.

The distance alone does not give the path, so we also need a record of how we arrived. The key insight is that one parent per node is enough. When BFS first reaches `nxt` from `node`, store `parent[nxt] = node`. At the target, follow the parents back to the source and reverse the list.

1. Build adjacency lists and validate each label.
2. Return `[source]` when the two endpoints are equal.
3. Put the source in a queue and mark it as seen.
4. Pop a node. For each unseen neighbor, mark it, set its parent and push it.
5. Stop as soon as the target is found, and rebuild the path from the parents.
6. Return an empty list when the queue runs out.

**Why it is optimal:** There are two claims to support.

- **Correct length:** The queue holds nodes in nondecreasing distance, and their distances differ by at most 1. Suppose a node $v$ has true distance $d \ge 1$. Some neighbor $u$ on a shortest path has distance $d-1$. By induction, BFS gives $u$ the distance $d-1$ and pops it before any node of distance $d$. So $v$ is reached by then at the latest, with distance at most $d$. BFS only follows real edges, so the distance cannot be less than $d$.
- **Running time:** An algorithm that reads an edge list must read all $m$ records in the worst case. Take a graph where the source and the target are not connected. If one record is never read, changing it to `(source, target)` changes the right answer, and the algorithm cannot notice. A chain also forces an output of $n$ labels. BFS matches both bounds up to a constant when $m \ge n-1$.

**Complexity:** The time is $O(n + m)$ and the space is $O(n + m)$, for $n$ nodes and $m$ edges. Each node enters the queue at most once, and each edge is looked at no more than twice.

**Variants:**

1. **Weighted edges (`cheapest_path`):** BFS fails here because a path with more edges can cost less. In the example, `0 -> 1 -> 3 -> 4` has three edges and costs 12, while `0 -> 2 -> 1 -> 3 -> 4` has four edges and costs 11. Dijkstra's algorithm pops the unfinished node with the lowest known cost from a heap. That cost is final, because any other route must leave the finished set through a node that costs at least as much, and weights of at least 0 cannot lower the total. The code leaves old heap entries in place and skips them when they are popped. The heap holds at most $2m + 1$ entries, so the time is $O(n + m \log m)$ and the space is $O(n + m)$.
2. **Negative weights (`cheapest_path_signed`):** Dijkstra's argument breaks, so use Bellman–Ford. In the example, Dijkstra finishes node 1 at cost 4 before it sees the route through node 2 that costs 2. Bellman–Ford relaxes every edge in rounds. A path with no repeated node has at most $n-1$ edges, so round $n$ can only improve something when a negative cycle exists. The code first keeps only the nodes that the source reaches and that reach the target, so an unrelated negative cycle causes no error. The time is $O(n + nm)$.
3. **First path in list order (`smallest_shortest_path`):** Run BFS from the target over reversed edges to get each node's remaining distance. Then walk from the source and pick the smallest neighbor whose remaining distance is one lower. Sorting the neighbors in a forward BFS also works, but its proof is harder to give in an interview. The time stays $O(n + m)$.
4. **Every shortest path (`all_shortest_paths`):** Use the same remaining distances and backtrack only along edges that get one step closer. Every partial path that ends before the target then leads to a real answer. In a directed graph, the code also steps from the target to each neighbor that cannot reach it, and it backs up at once. A row of $k$ diamonds has $2^k$ shortest paths, so the output can be exponential. The code uses its own stack, because a long chain would exceed Python's default recursion limit of 1000.

**Follow-ups:**

1. **Many queries from one source:** Run the search once without the early stop and keep the parent array. Each query then costs time proportional to the length of its path. The parents form a tree, so the storage is $O(n)$ for all targets together. If the sources also vary, cache one tree per popular source and clear the cache when the graph changes.
2. **A very large graph with close endpoints:** Search from both ends and expand the smaller frontier one full level at a time. With branching factor $b$ and distance $d$, this touches about $2b^{d/2}$ nodes, compared with about $b^d$ for a one-sided search. Finish the whole level where the two searches meet, and take the meeting node with the smallest sum of distances. Directed graphs need a reversed adjacency list for the backward side.
3. **Map coordinates:** Use A*, which orders the heap by the cost so far plus an estimate of the remaining cost. Straight-line distance never exceeds road length, and it obeys the triangle inequality, so the answer stays optimal. A travel-time version divides that distance by the highest speed limit on the map.
4. **At most $k$ edges:** The state becomes the node together with the number of edges used. Run exactly $k$ Bellman–Ford rounds, and let each round read only the costs from the previous round. The time is $O(k(n + m))$, because each round also copies the $n$ costs. Plain Dijkstra with one cost per node is wrong here, because a cheaper route may have used too many edges. Store a parent for each pair of node and round to rebuild the path.
5. **String nodes or a grid:** For strings, use dictionaries for the neighbors, the parents and the seen set. For a grid, each open cell is a node and its neighbors are the up to four open cells beside it, so no edge list is needed. The search itself does not change.
6. **Testing with several right answers:** Check properties of the answer, and compare its length with a brute force on small random graphs. The path must start at the source, end at the target, use only real edges and repeat no node. The test file does this.

**Pitfalls:**

- Mark a node as seen when you push it. Marking it on pop puts duplicates in the queue and can overwrite a parent.
- Handle `source == target` before the loop. Otherwise the early stop on discovery never fires and the function reports no path.
- Check labels first. Label `-1` reads the last item of a Python list and returns a wrong answer without an error.
- Remember the reverse edge for undirected input, and leave it out for directed input.
- Do not store a whole path in each queue entry. A long chain then costs $O(n^2)$ time.
- In Dijkstra's algorithm, stop when the target is popped. Its cost may still drop after it is first pushed.
- A single undirected edge with a negative weight already forms a negative cycle, because you can walk back and forth. This is why variant 2 takes directed edges only.

**How to say it in the interview:**

1. "I don't see a written description, so let me state what I plan to build. I take a graph, a source and a target, and I print the nodes on a shortest path. Is that right?"
2. "Are the edges weighted or directed? Also, is this existing code part of the problem, or can I ignore it?"
3. "With equal edges I will use BFS, because it reaches nodes in order of distance. I will store one parent per node so that I can rebuild the path."
4. "This takes $O(n + m)$ time and space. With nonnegative weights I would replace the queue with a heap, which is Dijkstra's algorithm."
5. Write the code, then trace the first example by hand. The editor may not run code, so say the queue and the parents aloud at each step.
6. "I would test equal endpoints, an unreachable target, a cycle and a tie. A second problem may follow, so I will stop here unless you want the weighted version."

**Source note:** The report has no example output, so there was nothing to check the code against. Every example in `question.md` is mine, and the tests cover each one.
