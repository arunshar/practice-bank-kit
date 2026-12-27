# s031: Solution

The source example is correct. From node 3 the fire goes to 1, 5, 4, and then to 9 and 2, which takes 4 seconds.

**Clarifying questions:**

1. Does each node really have a `parent` field, and is it `None` at the root? This decides whether I need any setup step.
2. Do I receive the node object, or a value that I must look up?
3. Does the fire move up as well as down? It does here.
4. Does the target burn at time 0, so that one node gives 0?
5. How deep can the tree be? A chain of 100000 nodes rules out plain recursion in Python.

**Brute force:** Replay the fire. In each second, scan all nodes and light every node that touches a burning one. A tree with $n$ nodes needs up to $n - 1$ seconds, and each scan costs $O(n)$, so the time is $O(n^2)$. The space is $O(n)$.

**Optimal approach:** A tree with parent links is an undirected graph in which each node has at most three neighbors. The fire moves one edge per second, so a node burns at the second equal to its distance from the target. The answer is therefore the largest distance from the target.

Breadth-first search (BFS) from the target visits nodes in order of distance. The code does the following:

1. Put the target in a queue with distance 0, and mark it as seen.
2. Take a node out, and look at its left child, right child and parent.
3. Mark each new neighbor as seen and add it with a distance one larger.
4. Return the distance of the last node that leaves the queue.

The seen set stops the search from stepping back to the node it came from. The function needs neither the root nor a parent map.

**Why it is optimal:** A binary tree with $n$ nodes has $n + 1$ empty child links. Suppose an algorithm returns without reading one of them. A long chain could hang from that link, which would raise the answer while everything the algorithm read stays the same. So a correct algorithm must read all $n + 1$ empty links, and the time is $\Omega(n)$. BFS takes $O(n)$ and matches this bound.

**Complexity:** The time is $O(n)$, because each node enters the queue once and has at most three neighbors. The space is $O(n)$ for the seen set.

**Variants:**

- **Standard form, no parent links:** `burn_time_by_value` works from the bottom of the tree to the top and computes the height of each subtree. The height of the start node is the first candidate. For each ancestor at distance $d$ from the start, the fire can turn into the other child, and this gives the candidate $d + 1 + h$, where $h$ is the height of that child. A missing child has height $-1$, so the candidate becomes $d$, the ancestor itself. The time and the space are $O(n)$. An equally good answer builds a parent map in one pass and then runs the same BFS.
- **Small memory:** `burn_time_small_memory` climbs from the target to the root and uses the same candidates. It finds each height with a walk that has no stack. The walk remembers only the previous node. If it came from the parent, it goes down. If it came from the left child, it tries the right child. Otherwise it goes up. The subtrees do not overlap, so the total time is $O(n)$ and the extra space is $O(1)$.

**Follow-ups:**

1. **No parent links:** I add one pass from the root that stores the parent of each node, and the BFS stays the same. I can also do it in one bottom-up pass, as in the first variant.
2. **Constant extra memory:** The parent links already let me return from a subtree without a stack. I combine the height below the target with the height of the other side at each ancestor. This is the second variant.
3. **Several fires:** I put all start nodes in the queue with distance 0 and mark them all as seen. Each node then gets the distance to its nearest fire. The cost stays $O(n)$. The bottom-up and climbing methods do not carry over directly, because they assume one start.
4. **Burn order or last nodes:** BFS already visits nodes in burn order. I append each node to a list for its second. The final list holds the nodes that burn last.
5. **Different edge times:** Only one simple path joins two nodes of a tree, so the arrival time is the sum of the times on that path. Any traversal that adds the edge times and keeps the maximum works in $O(n)$. Nodes may now leave the queue out of time order, so I must take a maximum and cannot use the last value. Dijkstra's algorithm is not needed on a tree.
6. **Every target:** Running BFS from each node costs $O(n^2)$. In a tree, a farthest node from any start is always one of the two ends of a longest path. I find such ends $a$ and $b$ with two BFS runs. The answer for node $v$ is then $\max(dist(v, a), dist(v, b))$. The total time is $O(n)$.

**Pitfalls:**

- Some candidates build an adjacency map out of habit. The parent links make that step useless here.
- The search must go up as well as down. The height of the target alone is wrong for any target whose farthest node lies above it.
- Marking a node when it leaves the queue is a weak habit. Marking it when it enters keeps duplicates out in every graph.
- A loop that adds one second per layer often returns one too many, because the last layer lights nothing new. Storing the distance with the node avoids this.
- The seen set must hold node objects. If the given class defines equality by value, use `id(node)`.
- Recursion fails on a chain of 100000 nodes, because the default Python limit is 1000.
- This was one of three problems in the round, so a long setup costs time. The source advises practicing the standard form once, and then rewriting it for a node with a `parent` field.

**How to say it in the interview:**

1. "I want to confirm the node shape. It has left, right and parent, and I get the node itself."
2. "Fire moves one edge per second, so the answer is the distance to the farthest node from the target."
3. "With parent links the tree is already a graph, so I run BFS from the target over at most three neighbors."
4. "I mark nodes when I add them, so the fire does not bounce back between a parent and a child."
5. "Each node enters once, so time and space are $O(n)$. I must see every node, so the time cannot be better."
6. "I will test one node, the root, a leaf and a chain. If you want less memory, I can climb to the root and use subtree heights."
