# p027: Solution

**Clarifying questions:**

- Is the distance counted in edges, and can the path go up as well as down? The source says yes to both.
- Can two nodes hold the same value? The source says yes, so I will track node objects.
- Is the target given as a reference to a node or as a value? The source gives a node, and the runnable form gives its index in the array.
- Can `K` be 0, or larger than the tree allows? Both can happen. `K = 0` returns the target, and a distance that no node has returns an empty list.
- Does the output need an order? The function can return any order, and the runnable form prints ascending values.
- How deep can the tree be? This decides whether recursion is safe in Python.

**Brute force:** For every node, find its path from the root and the path of the target. The distance is the number of edges on both paths below their last shared node. Keep the node if that distance is `K`. Each comparison costs up to $O(n)$ on a chain, so the total is $O(n^2)$ time and $O(n)$ space.

**Optimal approach:** The key insight is that a tree is also an undirected graph. Only the upward links are missing, so I add them.

1. Walk the tree once and record the parent of each node.
2. Start a breadth-first search (BFS) from the target. Each node has at most three neighbors, which are its left child, its right child and its parent.
3. Keep a visited set of node objects, so that the search does not step back.
4. BFS visits nodes in layers, and layer $d$ holds exactly the nodes at distance $d$. Return layer `K` and do not expand it. Return an empty list if the queue empties first.

**Why it is optimal:** Take a tree where the target is a leaf and the left child of the root. Let the right side be a chain of $n - 2$ nodes, and set $K = n - 1$. The only answer is the last node of the chain. An algorithm can reach that node only by following the $n - 2$ child links that lead to it, one after another. So any algorithm that receives only the root and the target needs $\Omega(n)$ steps on this input. The BFS solution takes $O(n)$ steps, so its worst-case time cannot be improved beyond a constant factor. This argument covers time only and says nothing about space.

**Complexity:** Here $n$ is the number of nodes, $h$ is the height in edges and $m$ is the output size.

| Function | Time | Extra space without the output |
|---|---|---|
| `distance_k` | $O(n)$ | $O(n)$ |
| `within_distance_k` | $O(n)$ | $O(n)$ |
| `distance_k_low_memory` | $O(n)$ | $O(h)$ |
| `distance_k_from_array` | $O(n + m \log m)$ | $O(n)$ |

The array form also reads the null entries, so its $n$ is the array length. Set and dictionary operations count as expected constant time.

**Variants:**

- **Within K:** `within_distance_k` collects every BFS layer from 0 through `K`. The last layer is still not expanded. The time and space stay $O(n)$.
- **No parent map:** `distance_k_low_memory` finds the path from the root to the target and keeps only that path. The answers then fall into three groups.
  1. Some lie below the target at depth `K`.
  2. One may be the ancestor that is exactly `K` edges up.
  3. The rest lie in the other subtree of an ancestor that is $u$ edges up, where $u < K$. The step down into that subtree uses one edge, so the search continues to depth $K - u - 1$ below the root of that subtree.

  These subtrees do not overlap, so the total work is $O(n)$. The code uses explicit stacks, so a deep chain does not hit the recursion limit.

The source describes the same idea with recursion. If a child is $d$ edges from the target, then its parent is $u = d + 1$ edges away. The other child therefore starts with $K - d - 2$ edges left, which is the same number as $K - u - 1$. The recursive form below is shorter to write on a whiteboard. Python's default recursion limit is 1000, and the source limits allow a chain of up to 1001 nodes. Say this limit aloud if you write it.

```python
def distance_k_recursive(root, target, k):
    result = []

    def collect(node, depth):
        if node is None or depth < 0:
            return
        if depth == 0:
            result.append(node.val)
            return
        collect(node.left, depth - 1)
        collect(node.right, depth - 1)

    def distance_to_target(node):
        """Return the edges from node down to target, or -1 if it is not below."""
        if node is None:
            return -1
        if node is target:
            collect(node, k)
            return 0
        for child, other in ((node.left, node.right), (node.right, node.left)):
            d = distance_to_target(child)
            if d >= 0:
                if d + 1 == k:
                    result.append(node.val)
                else:
                    collect(other, k - d - 2)
                return d + 1
        return -1

    distance_to_target(root)
    return result
```

This recursive form is not in `solution.py`. I ran it once against `distance_k` on 500 random trees with every target and every useful `K`, and the results matched.

**Follow-ups:**

1. **`K` larger than the height:** The answer may still be non-empty, because a path can climb from one leaf and go down to another. In a tree of height $h$ the largest possible distance is $2h$. The example with target index 3 and `K = 4` shows this, since the tree has height 2. The source answers with an empty list, and that is correct only when `K` is larger than the greatest distance from the target. The code needs no special case, because the queue empties and the loop stops.
2. **What the visited set stores:** It stores node objects, or `id(node)` if the node class compares by value. Values are wrong because two nodes can share one. The reporting candidate first said values, and the interviewer corrected it. A tree has no cycles, so a second option is to store the previous node with each queue entry and skip only that neighbor.
3. **Distance at most `K`:** Collect all layers up to `K` and include the target. Nothing else changes.
4. **No parent pointers:** Use the path method above. It lowers the extra space from $O(n)$ to $O(h)$. That is a large saving on a balanced tree, but a chain has $h = n - 1$, so the bound does not improve there. In an interview I would write the BFS version first and then offer this one, because its depth arithmetic is easy to get wrong. A later commenter on the report agreed that coding this version is risky, since a bug that you cannot find may cost you the round.

**Pitfalls:**

- Marking visited nodes by value loses nodes when values repeat.
- Returning early because `K` is larger than the height drops valid answers.
- The other subtree starts one edge below the ancestor. Using $K - u$ in place of $K - u - 1$ is off by one.
- When the ancestor itself is at distance `K`, add it and do not search below it.
- Comparing the target by value can pick the wrong node.
- A test such as `if value:` treats a real node with value 0 as missing.
- A negative index silently reads from the end of a Python list, so the code checks the range first.
- The compact array is different from the heap layout, where the children of index $i$ sit at $2i + 1$ and $2i + 2$. Confirm the format before you parse it.

**How to say it in the interview:**

1. "Distance here goes both ways, but the tree only points down. I will treat it as an undirected graph."
2. "Values can repeat, so I will track node objects. I also want to confirm that `K = 0` returns the target."
3. "I record each parent in one pass. Then I run BFS from the target over left, right and parent."
4. "Layer `K` of that BFS is the answer. If the queue empties earlier, I return an empty list. Time and space are both $O(n)$."
5. "I will trace a leaf target with `K = 4` in a tree of height 2, because it shows that `K` can be larger than the height."
6. "For at most `K`, I collect every layer. To avoid the parent map, I keep only the root-to-target path and search the other subtree of each ancestor with the edges that remain. That uses $O(h)$ space."
