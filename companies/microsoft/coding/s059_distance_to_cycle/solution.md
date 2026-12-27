# s059: Solution

The source shows only a short summary and no examples, so there is no source output to check. The card carries the tags BFS and topological sort, and both ideas appear below.

**Clarifying questions:**

1. Is the graph connected? The summary does not say so. If it is not, I need a value such as `-1` for nodes that cannot reach the cycle.
2. Is "exactly one cycle" a promise, or must I check it?
3. How are the nodes labeled, and do I receive an edge list or neighbor lists?
4. Can there be self loops or repeated edges? Either one would change what counts as a cycle.
5. How large is the graph? A long tail breaks plain recursion in Python.

**Brute force:** For each edge, remove it and test whether its two ends are still connected. If they are, both ends lie on the cycle. Then run a search from every node until it meets a cycle node. With $n$ nodes and $n$ edges, each of the $2n$ searches costs $O(n)$, so the time is $O(n^2)$ and the space is $O(n)$.

**Optimal approach:** A connected graph with one cycle is a ring with trees hanging from it. A node of degree 1 is the tip of a tree, so it is not on the cycle. If I remove it, its neighbor may become a tip as well. I repeat this until no tip is left, and the ring is what remains.

The key insight is that the removal also gives the distances. When a node is removed, exactly one of its neighbors is still present. I call that neighbor its parent. The path to the cycle must go through the parent, so the distance of the node is the distance of the parent plus 1. A parent is removed after its children or never, so I fill in the distances in reverse removal order.

1. Build neighbor lists and count the degree of each node.
2. Put every node of degree 1 in a queue.
3. Take a node out, record its parent, and lower the degree of the parent. If that degree becomes 1, add the parent to the queue.
4. Give distance 0 to every node that was never removed.
5. Go through the removed nodes from last to first, and set each distance to the parent's distance plus 1.

**Why the ring is what remains:** A cycle node keeps its two cycle neighbors, so its degree never falls below 2 and it is never removed. Now suppose some tree nodes were left over. Among them, take the one farthest from the ring. All of its children are gone, so its degree is 1 and it would have been removed. This contradiction shows that only the ring is left.

A common alternative for steps 4 and 5 is a breadth-first search (BFS) that starts from all cycle nodes together. It has the same complexity, and it is a good choice if the interviewer expects it. The code uses that search in variant 3.

**Why it is optimal:** Take a ring with $n \ge 4$ nodes, where every answer is 0. Suppose a deterministic algorithm returns without reading one edge. The edges it read form a path through all nodes. The unread edge could instead join the last node of the path to the node two places before it. That graph also has one cycle, but the first node of the path now has a distance above 0. The algorithm would give the same answer for both graphs, so it would be wrong for one of them. Any correct deterministic algorithm must therefore read all $n$ edges of a ring, which takes $\Omega(n)$ time. The approach above takes $O(n)$.

**Complexity:** Each node is removed at most once, and each edge is looked at a fixed number of times. A graph that meets the conditions has $n$ edges, so the time and the space are both $O(n)$. The repeated-edge check uses a set, so the time bound is an expected one. For variant 3 with $m$ edges, both are $O(n + m)$.

**Variants:**

1. **Separate parts:** The same removal works. A tree without a cycle is removed down to its last node, and that node has no neighbor left. I give it `-1`, and the reverse pass carries `-1` to the rest of its tree. I check the promise by counting. A graph with $c$ connected parts and no cycle has $n - c$ edges, and exactly one more edge means exactly one cycle.
2. **Cycle node reached:** In the reverse pass I copy the parent's label where the base problem adds 1 to the parent's distance. Cycle nodes start with their own label.
3. **Any number of cycles:** Removing tips is not enough here. A path that joins two rings has no tip, so it survives, although its inner nodes lie on no cycle. A node lies on a cycle exactly when it touches an edge that is not a bridge. A bridge is an edge whose removal separates its two ends. I find the bridges with one depth-first search that records, for each subtree, the earliest visited node it can reach. The search uses its own stack. A BFS from all marked nodes then gives the distances.

**Follow-ups:**

1. **Cycle order:** After the removal, start at any remaining node and step to a remaining neighbor. Keep going to the remaining neighbor that you did not just leave, until you are back at the start. Each cycle node has exactly two remaining neighbors, so the walk has one way forward.
2. **Edge lengths:** The removal does not change, because each tree node has only one simple path to the ring. The distance becomes the parent's distance plus the length of the joining edge. This stays $O(n)$ and needs no priority queue. With several cycles, a node may have several routes, so I would run Dijkstra's algorithm from all cycle nodes together.
3. **Directed edges, one outgoing edge per node:** Every connected part then has exactly one directed cycle. I remove nodes whose incoming count is 0, which is topological sort. The parent of a node is the target of its only outgoing edge. The reverse pass is the same. The cycle may have length 1 or 2 in that setting.
4. **Distance between two nodes:** Store for each node its depth, its cycle node and its tree ancestors for lowest common ancestor (LCA) queries. If both nodes have the same cycle node, the answer is the tree distance through their LCA. Otherwise add the two depths to the shorter way around the ring. With positions $p$ and $q$ on a ring of length $L$, that is $\min(|p - q|, L - |p - q|)$. Binary lifting needs $O(n \log n)$ preparation and $O(\log n)$ per query.
5. **No neighbor lists:** Keep only the degree of each node and the XOR of its neighbors' labels. When a node has degree 1, that XOR is the label of its one remaining neighbor. Removing the node means one XOR and one subtraction at the parent. This uses three integer arrays, and the time stays $O(n)$ when the input is trusted.
6. **Updates:** A new leaf gets the distance of its neighbor plus 1, and no other answer changes, so the update costs $O(1)$. An added edge between existing nodes creates at least one more cycle, so I would switch to variant 3. In the worst case many answers change, so I would recompute them in $O(n + m)$.

**Pitfalls:**

- A plain depth-first search that stops at the first visited node returns the whole path walked so far. The part before the repeated node is a tail and does not belong to the cycle.
- In an undirected search, the edge back to the parent is not a cycle.
- Recursion fails on a long tail, because Python's default recursion limit is 1000.
- The removal check must be "degree became 1". A check for "degree at most 1" after each step adds the last node of a separate tree to the queue twice. The distances survive that here, but a count of removed nodes would be wrong.
- The edge count alone does not prove that there is one cycle. A disconnected graph with $n$ edges can hold two cycles.
- A negative label would silently index from the end of a Python list, so the code rejects it.

**How to say it in the interview:**

1. "I will confirm that the graph is connected, that it has exactly one cycle, and that there are no repeated edges."
2. "The graph is a ring with trees attached. The simple way tests each edge for being on the ring and then searches from each node, which is quadratic."
3. "A node of degree 1 is not on the ring. I remove such nodes one after another, and what is left is the ring."
4. "When I remove a node, it has one neighbor left, and its route to the ring goes through that neighbor. So I replay the removals backward and add 1 each time."
5. "Each node and each edge is handled a fixed number of times, so time and space are linear. I use a queue, so a long tail is safe."
6. "I will test a pure ring, a triangle with a long tail, and a branching tree. If there can be several cycles, I would find bridges first, because removal alone keeps the paths between cycles."
