# b055 solution: is there a path between two nodes in an undirected graph

**Clarifying questions:**

- Which rules differ from the standard problem? The reported interview used a variation, so I would ask this first.
- Are the edges undirected, and can they repeat or join a node to itself?
- Is the answer true when `source` equals `destination`?
- Is there one query or many, and is the edge list fixed?
- Do you want only true or false, or also the path?

**Brute force:** Keep a set of reached nodes that starts with `source`. Scan the whole edge list, and when one endpoint is reached, mark the other one too. Repeat until a scan adds nothing. Each useful scan adds at least one node, so there are at most $n$ scans. The cost is $O(nm)$ time, with $O(n)$ extra space.

**Optimal approach:** Build a list of neighbors for each node, and store each edge in both directions. Then run BFS from `source` with a visited array. Return true when the search meets `destination`, and return false when the queue becomes empty.

The key insight is that the search visits exactly the nodes that `source` can reach. Suppose a path exists and the search visits some node on it. The search then checks all neighbors of that node, so it also finds the next node on the path. By induction it finds `destination`. In the other direction, every visited node was found along a real edge from a visited node, so a true answer always has a real path behind it.

**Union-find alternative:** Put each node in its own set, and merge the two sets of each edge. The two nodes are connected exactly when they end in the same set. This is the method that the reported candidate used. The interviewer said that BFS or DFS was also fine.

**Why it is optimal:** Any correct algorithm must read every edge in the worst case. Take $n = 4$, `source` 0, `destination` 1, and $m$ copies of the edge (2,3). The correct answer is false. Suppose that a deterministic algorithm answers without reading one of the edges. Change that edge to (0,1). The algorithm sees the same data and still answers false, but the right answer is now true. The time bound is therefore $\Omega(m)$.

BFS takes $O(n + m)$, which matches this bound whenever $n$ is $O(m)$. The extra $n$ term pays for one list and one visited flag per node. When $n$ is much larger than $m$, a hash map that holds only the nodes with edges brings the expected time down to $O(m)$.

**Complexity:**

| Method | Time | Extra space |
|---|---|---|
| Repeated scans | $O(nm)$ | $O(n)$ |
| BFS or iterative DFS | $O(n + m)$ | $O(n + m)$ |
| Union-find | $O(n + m\,\alpha(n))$ | $O(n)$ |

Here $\alpha$ is the inverse Ackermann function, which is at most 4 for any input size that fits in a computer. The union-find bound needs union by size together with path halving.

**Variants:** The source does not say what the real variation was. These four are our own practice versions.

1. **Return the route:** I replace the visited array with a parent array, and each node stores the node that discovered it. I walk back from `destination` to `source` and reverse the list. BFS visits nodes in order of distance, so the path has the fewest edges. DFS also gives a path, but it can be longer. The cost stays $O(n + m)$.
2. **Edges arrive over time:** I keep one union-find. Each new edge is a merge, and each query compares two roots. Both take $O(\alpha(n))$ amortized time. Running BFS again for each query would cost $O(n + m)$ every time. The component count starts at $n$ and drops by 1 for each successful merge.
3. **First moment of connection:** I add the edges in order and compare the two roots after each successful merge. The first match gives the answer. The cost is $O(n + m\,\alpha(n))$, and the function never reads past the connecting edge. Binary search over prefixes with BFS also works, but it costs $O((n + m) \log m)$ and needs all the edges first.
4. **Directed edges:** I store each edge in one direction only and run the same BFS. The time stays $O(n + m)$.

**Follow-ups:**

1. **BFS, DFS or union-find:** All three are correct for one query. I choose BFS because it is short, it cannot overflow the call stack, and it gives a shortest path if the interviewer asks for one next. I choose union-find when edges arrive over time or when I do not want to store them. I avoid recursive DFS, because a chain of 200,000 nodes goes far past Python's default recursion limit of 1000.
2. **Many queries on a fixed graph:** I label every component once. I start a BFS from each unlabeled node and give all nodes it reaches the same number. This takes $O(n + m)$ time. Each query then compares two labels in $O(1)$.
3. **Edges can be removed:** Union-find cannot split a set, so a plain version does not work. If all operations are known in advance and there are only removals, I process them backward, and each removal becomes an added edge. If additions and removals are mixed but known in advance, I place each edge on a segment tree over time and use a union-find with rollback and no path compression. That takes $O((m + q) \log q \log n)$ for $m$ edge lifetimes and $q$ operations. For live updates there are dynamic connectivity structures with $O(\log^2 n)$ amortized updates. I would name them and not try to write one in 25 minutes.
4. **The edge list does not fit in memory:** Union-find reads the edges once from disk and keeps only $O(n)$ numbers. If there are several machines, each one runs union-find on its share and sends only the edges that caused a merge. That is at most $n - 1$ edges per machine, and one final union-find joins them. If even $O(n)$ does not fit, I would spread the nodes over machines and repeatedly pass the smallest label to neighbors until nothing changes.
5. **Huge graph with a neighbor lookup:** I run BFS from both ends, always expand the smaller frontier, and stop when the two searches meet. With about $b$ new neighbors per node and distance $d$, each side goes about $d/2$ levels deep, so the work is near $b^{d/2}$ in place of $b^d$. In the worst case it still reads the whole component. The visited sets are hash sets, because the total number of nodes may be unknown. A directed graph also needs a lookup for incoming edges.
6. **Union-find and directed edges:** A set stores a symmetric relation. If u is in the same set as v, then v is in the same set as u. Directed reachability is not symmetric. With edges (0,2) and (1,2), union-find puts 0 and 1 together, but neither one can reach the other.

**Pitfalls:**

- Each undirected edge needs two entries in the neighbor lists. If one is missing, the third example of ours, (3,2), (2,1), (1,0), fails.
- The case `source == destination` needs care. A BFS that checks only neighbors misses it when the node has no edges.
- Mark a node when it enters the queue. If you mark it when it leaves, repeated edges can fill the queue with copies.
- In Python, `neighbors[-1]` is the last node. An unchecked label of -1 gives a wrong answer without any error.
- Do not build an $n \times n$ matrix. With $n = 2 \cdot 10^5$ it would have $4 \cdot 10^{10}$ cells.
- In the parent array, node 0 is a valid parent. Compare with `None`, because `if parent[x]` treats 0 as missing.
- In union-find, merge the two roots and never the two nodes themselves. Compare `find(u)` with `find(v)`, because `parent[u]` may be out of date.
- When $m = 0$, the query is on the second line of the input.

**How to say it in the interview:**

1. "Before I start, let me confirm the rules. Edges go both ways, they can repeat, and a node reaches itself. Is anything different from the standard problem?"
2. "I need to know whether two nodes lie in the same connected component. Scanning the edges again and again would take n times m, so I will visit each edge a constant number of times."
3. "I build neighbor lists with both directions, and then I run BFS from the source with a visited array. I use a queue, so a long chain cannot overflow the stack."
4. "The time and the space are both O(n + m). Union-find is the other good choice. It needs only O(n) space and it handles edges that arrive later."
5. "I will trace the second example. From 0 the search visits 1 and 2, the queue becomes empty, and 5 was never found, so the answer is false. I will also check equal nodes and a graph with no edges."
6. "If you want the path, I store parents. If you want many queries, I label the components once."
