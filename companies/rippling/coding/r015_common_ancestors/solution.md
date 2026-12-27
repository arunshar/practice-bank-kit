# r015 solution: Common ancestors of two nodes in a directed acyclic graph

**Clarifying questions:**

- Can a node have several parents, or is this a tree? The guide keyword says "tree", so this question matters.
- Does a node count as its own ancestor? If `a` is above `b`, should `a` be in the answer?
- Do you want all common ancestors, or only the lowest one?
- Can `a` and `b` be the same node?
- Which end of an edge is the parent, and does the output need an order?
- Is the graph guaranteed to be acyclic? Is there one query or many?

**Brute force:** Test every node $x$. Search down from $x$ and check whether it reaches both $a$ and $b$. This costs $O(n(n + m))$ time. At the stated limits that is about $2 \times 10^5 \times 4 \times 10^5 = 8 \times 10^{10}$ steps, which is too slow.

**Optimal approach:** The key insight is to search upward from the two query nodes. The ancestors of $a$ are exactly the nodes that an upward search from $a$ reaches, so two searches replace $n$ searches.

1. Store the parents of each node. This reverses the direction of the edges.
2. Search upward from $a$ with an explicit stack, and put each parent in a set the first time it is seen.
3. Do the same from $b$ with a second set.
4. Scan the labels from 0 to $n - 1$ and keep those in both sets. The scan gives ascending order without a sort.

The code never puts the start node in its own set. The graph has no cycle, so the search cannot come back to the start. Each set therefore holds only true ancestors. If $a$ is above $b$, then $a$ is in the set of $b$ but not in its own set, so it drops out of the answer.

Another correct way is to mark the start nodes as visited, and then remove $a$ and $b$ from the intersection. Both ways give the same result on an acyclic graph.

The reference code also runs Kahn's algorithm while it reads the graph, so that a cycle raises an error. The problem guarantees an acyclic graph, so you can leave this step out in the interview and say so.

**Why it is optimal:** Any correct algorithm must read every edge in the worst case. Take a graph with a node $x$ that has no parents and one edge $x \to a$. The other edges, at least one, join a separate group of nodes that contains $b$. Every node in this group except $b$ is an ancestor of $b$. The correct answer is empty. Suppose an algorithm answers without reading one edge.

- If the edge is $p \to c$ in the group, replace it with $x \to c$. Now $x$ is above both $a$ and $b$.
- If the edge is $x \to a$, replace it with $p \to a$, where $p$ is any parent in the group. Now $p$ is above both.

Both new graphs are acyclic, because $x$ has no parents and $a$ has no children, and the correct answer is no longer empty. The algorithm cannot tell the old graph from the new one, so it must read all $m$ edges. The answer can also hold $n - 2$ labels, and writing them takes that many steps. The worst case is therefore $\Omega(n + m)$ over these two families of inputs, and the solution matches it.

**Complexity:** Building the lists takes $O(n + m)$ time. Each search handles a node once and an edge once, so it takes $O(n + m)$ time. The final scan takes $O(n)$ time. The total is $O(n + m)$ time and $O(n + m)$ space. The set operations are expected $O(1)$. If you sort the $k$ common ancestors in place of the scan, the time is $O(n + m + k \log k)$.

**Variants:**

1. **Lowest ones only:** Compute the set $C$ of common ancestors. Keep a node of $C$ when none of its direct children is in $C$. Checking direct children is enough. Suppose $x$ in $C$ has a path to another node $y$ in $C$. The first step on that path is $y$ itself or an ancestor of $y$, so it is also above $a$ and $b$, and it is in $C$. The time stays $O(n + m)$. The answer can have several nodes, as Example 1 shows.
2. **Tree version:** Find the depth of both nodes, lift the deeper one to the same depth, and then move both up together until they meet. This takes $O(h)$ time for height $h$ and $O(1)$ extra space. The reference code also checks every entry of the parent list, which adds $O(n)$ time. The usual version lets a node be its own ancestor. Here a node is not its own ancestor, so a meeting point equal to $a$ or $b$ must be replaced by its parent. In a tree, all common ancestors are this node and everything above it.
3. **More than two nodes:** Intersect the ancestor sets one by one, and stop when the intersection is empty. A group of $g$ different nodes takes $O(g(n + m))$ time and $O(n + m)$ space.

**Follow-ups:**

1. **Many queries:** Process the nodes with parents first, and give each node a bit mask of its ancestors. The mask of a node is the OR of its parents' masks plus one bit for each parent. A query is one AND, and then the 1 bits are read out. With machine words of $w$ bits, the preparation takes $O(n + (n + m)\lceil n/w \rceil)$ time and each query takes $O(n)$ time to list the labels. The masks need up to $n^2$ bits. That is about 12.5 MB for 10,000 nodes, but 5 GB for 200,000 nodes. For the large graph I would run the two searches per query and cache the sets of nodes that repeat often. In a tree, binary lifting needs $O(n \log n)$ preparation and answers a lowest common ancestor query in $O(\log n)$ time.
2. **Only yes or no:** Finish the search from $a$. Then search from $b$ and stop at the first node that is in the set of $a$. The worst case stays $O(n + m)$. For many such queries, only the roots matter, where a root is a node with no parents. Suppose $x$ is above both nodes, and climb from $x$ to any parent until no parent is left. The climb ends because the graph is finite and acyclic, and that root is also above both nodes. So give each node a mask of the roots above it, and leave a root out of its own mask. The answer is yes when the AND of the two masks is not zero. This needs one bit per root and not one bit per node.
3. **Cycles:** The visited set still makes each search stop. The meaning changes, because a node on a cycle can reach itself. Kahn's algorithm detects a cycle in $O(n + m)$ time, since the nodes on a cycle never reach zero remaining parents. If cycles are legal, ask whether such a node counts as its own ancestor. The reference code raises an error for any cycle. Without that check, its search could put a query node in its own set, while the version that removes $a$ and $b$ at the end would never report one.
4. **New edges:** The two-search version only appends to a parent list, so an update takes $O(1)$ time. Stored masks are harder. A new edge $u \to v$ changes the mask of $v$ and of every node below $v$. To keep the graph acyclic, first check that $v$ is not $u$ and not an ancestor of $u$.
5. **Edges in a database:** Put an index on the child column, because each step asks for the parents of some nodes. Load the ancestors one level at a time, with one query per level for the whole frontier, and keep the visited set in memory. A recursive common table expression can do the same inside the database. Select only the node column and use `UNION` and not `UNION ALL`, so that a node reached by several paths is expanded once. Then intersect the two results and sort them.

**Pitfalls:**

- Searching down from $a$ and $b$ finds shared descendants, which is a different question.
- Reading the last pair as an edge breaks Example 1. The first line gives the number of edges.
- Marking the start node as an ancestor and forgetting to remove it is wrong when $a$ is above $b$, and when $a = b$.
- Without a visited set, the number of paths can double at each layer, and the search takes exponential time.
- Recursion can fail on a chain of 200,000 nodes, because Python's default recursion limit is 1000.
- The usual lowest common ancestor code for trees assumes one parent per node.
- Sorting labels as text puts 10 before 9.
- A negative label would silently read from the end of a Python list, so the code checks every label.

**How to say it in the interview:**

1. "Let me confirm two rules. A node can have several parents, and a node is not its own ancestor. So if `a` is above `b`, `a` is not in the answer. Is that right?"
2. "The direct way searches down from every node, which is $O(n(n + m))$. I only care about nodes above `a` and `b`, so I will reverse the edges and search upward twice."
3. "Each search uses a stack and a visited set. I add a parent when I first see it, and I never add the start node."
4. "The answer is the intersection. I scan the labels in order, so the output is sorted. The total is $O(n + m)$ time and space."
5. "On the example, the ancestors of 4 are 2, 0 and 1, and the ancestors of 5 are 3, 0 and 1. The answer is 0 and 1."
6. "I will test a pair where one node is above the other, the same node twice, a pair with no common ancestor, and a long chain. For many queries on a small graph, I would store ancestor bit masks."

**Related practice problem:** The source names All Ancestors of a Node in a Directed Acyclic Graph.

**About the source example:** The expected output `0 1` is correct. The input shows seven pairs after the header, and the seventh pair is the query.
