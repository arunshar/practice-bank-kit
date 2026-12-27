# w025 solution: Do parent-child edges form a forest

**Clarifying questions:**

- Does an empty list count as a forest? I assume yes, with zero trees.
- Is a repeated edge an error, or should I ignore it? I assume that it is an error, because the child is then listed twice.
- Can a node exist without any edge? An edge list cannot show such a node, so I would need a separate node list.
- What type are the labels, and how many edges can there be? I assume strings and up to 200,000 edges, so I avoid recursion.
- Do you need only a yes or no answer, or also the reason?

**Brute force:** Find every node without a parent. From these roots, count the directed walks that reach each node, using walks of up to $V$ edges. The graph is a forest exactly when each node is reached by one walk. A pure cycle has no root, so its nodes get zero walks. This costs $O(V \cdot E)$ time and $O(V)$ space. The tests use it because it follows the definition directly.

**Optimal approach:** Two checks are enough.

1. No node appears as a child more than once.
2. There is no cycle.

Union-find keeps groups of connected nodes and can tell whether two nodes are in the same group. I read the edges once. For each edge, I reject it if the child already has a parent. I also reject it if both ends are already in the same group. Otherwise I join the two groups and mark the child.

The key insight explains why union-find works here, although it ignores edge direction. Without direction, a loop of $k$ nodes has $k$ edges. Each of these edges names one of the $k$ nodes as its child. If no node is a child twice, each node is the child of exactly one loop edge. All the arrows then point the same way around, so the loop is a real directed cycle.

The two checks are also sufficient. Start at any node and follow parents upward. Each node has at most one parent, so the walk never has a choice. There is no cycle and the graph is finite, so the walk ends at one root. Each node therefore has exactly one root and one path from it, which is the definition of a forest.

The second method stores one parent per child and walks upward from every node. It marks nodes as unseen, on the current walk, or finished. The graph has a cycle exactly when a walk meets a node of the same walk. This is depth-first coloring, made simpler because each node has at most one way up.

**Why it is optimal:** Any correct method must read every edge in the worst case. Suppose the input is a forest and a method skips one edge. Changing that edge to a self-loop makes the right answer `False`, but the method sees the same data and still says `True`. The time is therefore $\Omega(E)$. The upward walk matches this bound with expected $O(E)$ time, because hash tables give expected constant time per step.

**Complexity:** Let $V$ be the number of nodes in the edges, so $V \le 2E$.

| Function | Expected time | Space |
|---|---|---|
| `is_forest`, `first_bad_edge` | $O(E \, \alpha(V))$ | $O(E)$ |
| `is_forest_second_method` | $O(E)$ | $O(E)$ |
| `count_trees` with $N$ extra nodes | $O(E \, \alpha(V) + N)$ | $O(E + N)$ |

Here $\alpha$ is the inverse Ackermann function, which is below 5 for any input that fits in a computer. The code first copies the edges to validate them, and this copy also takes $O(E)$ space.

**Variants:** The source reports none. These two belong to this bank.

- **Tree count:** In a forest, each node except a root is the child of exactly one edge. The number of trees is therefore $V - E$, with extra nodes included in $V$. Union-find gives the same count, because each successful join lowers the number of groups by one. The formula is only valid after the forest check passes. For example, a triangle cycle beside one separate edge gives $5 - 4 = 1$, but it is not a forest.
- **First bad edge:** Removing edges from a forest leaves a forest. Once a prefix fails, every longer prefix fails too, so the first failure in a single pass is the answer. Union-find fits this variant because it gives an answer after each edge.

**Follow-ups:** These are likely questions written for this bank.

1. **Edges without direction:** The parent check disappears, because no edge names a child. I keep only the union-find check and reject an edge whose ends are already connected. A repeated edge is then a loop of two edges, so I would ask whether to reject it.
2. **One single tree:** I run the same checks and also require `count_trees(edges) == 1`. The caller must decide whether an empty graph is a tree. With this code it has zero trees, so the answer is `False`.
3. **Nodes without edges:** I accept a node list. Each node without an edge is a tree with one node, so it changes the count and leaves the yes or no answer alone.
4. **Showing the cycle:** I use the parent map from the second method. When the walk meets a node of the same walk, I follow parents from that node until it appears again. I then reverse the list to print it from parent to child. For a second parent, I report the child and both parents.
5. **Harmless duplicates:** I remove repeated pairs with a set first and then run the same code. A child with two different parents still fails.
6. **Edges that arrive and leave:** For additions only, each new edge costs amortized $O(\alpha(V))$ time with union-find. Plain union-find cannot undo an arbitrary old edge. With removals I would use a link-cut tree, which supports link, cut and find-root in amortized $O(\log V)$ time. If updates are rare, a full recheck in $O(E)$ is simpler.
7. **A graph larger than one machine:** I group edges by child, and any child with two rows fails. A self-loop also fails at once. I save the list of roots, which are the nodes that are never a child. I then store a pointer from each node to its parent, and a root points to itself. In each round, every node replaces its pointer with its pointer's pointer. After $\lceil \log_2 V \rceil$ rounds, each node in a forest points to a saved root. A node that does not point to a saved root is on a cycle or below one. The saved list matters, because a node on a cycle of length two points to itself after one round.

**Pitfalls:**

- Counting parents alone misses cycles. In a to b to c to a, every node has exactly one parent.
- Checking for cycles alone misses shared children. A diamond has no directed cycle, but its bottom node has two parents.
- Starting a search only from the roots misses a pure cycle, because a pure cycle has no root. You must also check that every node was reached.
- A recursive search can fail on a long path, since Python's default recursion limit is 1000. Both methods here use loops.
- Calling `len(nodes) - len(edges)` before the forest check gives a number that looks valid and means nothing.
- A plain visited set is not enough in the second method. Meeting a node from an earlier, finished walk is fine. Only a node of the current walk shows a cycle.

**How to say it in the interview:**

1. "A forest means that each node has at most one parent and there are no cycles. I will treat an empty list as a valid forest with zero trees. Is that fine?"
2. "Before I code, I will write my tests: one tree, two trees, a shared child, an edge from a node to itself, a three-node cycle, a repeated edge and no edges at all. I will write them as asserts."
3. "I read the edges once. I reject a child that already has a parent, and I use union-find to reject an edge that closes a loop."
4. "Union-find ignores direction, but that is safe here. With at most one parent per node, any loop must be a directed cycle."
5. "The time is close to linear in the number of edges, and the space is linear. I must read every edge, so I cannot do better than linear."
6. "Now I will run my tests on screen. As a cross-check, I can walk up the parent pointers and compare the two answers."

The round is watched through screen sharing, so think aloud for the whole time and make no notes away from the shared screen.
