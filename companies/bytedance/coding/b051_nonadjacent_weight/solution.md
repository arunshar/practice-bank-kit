# b051 solution: Largest total weight of non-adjacent nodes

**Clarifying questions:**

1. Is the input a tree or a general graph? This is the most important question, because a tree has a linear method and a general graph is NP-hard.
2. How does the tree arrive, as a root node or as an edge list? The method is the same, but an edge list must be rooted first.
3. Can weights be negative, and is the empty set allowed? I assume yes to both, so the answer is at least 0.
4. Do you need the total only, or also the picked nodes?
5. How deep can the tree be? The answer decides whether recursion is safe in Python.

**Brute force:** Try all $2^n$ subsets, check every edge for each subset, and keep the best legal total. This costs $O(2^n (n + m))$ time and $O(n)$ extra space. The test file uses it as the oracle on small inputs.

**Optimal approach:** Root the tree at any node. The rest of the tree interacts with a subtree only through its top node, and it only matters whether that top node is picked. Two numbers per node are therefore enough:

- `take` is the best total in the subtree when its top node is picked. Its children must then be left out, so `take = weight + sum of the children's skip`.
- `skip` is the best total in the subtree when its top node is left out. Each child is then free, so `skip = sum of max(child take, child skip)`.

The answer is the larger number at the root. This is the whiteboard version for a binary tree:

```python
def max_weight_binary_tree_recursive(root):
    def best_pair(node):
        if node is None:
            return 0, 0
        left_take, left_skip = best_pair(node.left)
        right_take, right_skip = best_pair(node.right)
        take = node.val + left_skip + right_skip
        skip = max(left_take, left_skip) + max(right_take, right_skip)
        return take, skip

    return max(best_pair(root))
```

This is the trace for the path with weights `[5, 1, 1, 5]`, rooted at node 0. The deepest node finishes first:

| node | weight | take | skip |
|---|---|---|---|
| 3 | 5 | 5 | 0 |
| 2 | 1 | 1 + 0 = 1 | max(5, 0) = 5 |
| 1 | 1 | 1 + 5 = 6 | max(1, 5) = 5 |
| 0 | 5 | 5 + 5 = 10 | max(6, 5) = 6 |

The answer is 10. Node 1 is left out and its child node 2 is also left out, which is why `skip` needs the maximum of both child values.

**Why it is optimal:** The two formulas are correct by induction on the height of the subtree. A single node gives `take = weight` and `skip = 0`. For a taller subtree, no edge joins the subtrees of two different children. Once the choice at the top node is fixed, the children can be solved separately, and the best total is the sum of their best totals. The choice at the top node only decides whether each child may be picked, and the two formulas cover both cases.

The linear time matches a lower bound. Take a tree in which every weight is 0, so the correct answer is 0. Suppose that a deterministic algorithm answers 0 without reading the weight of some node. Change that weight to 1. The algorithm sees the same data and returns 0 again, but the node alone now gives 1. A correct algorithm must therefore read all $n$ weights of this input, which takes $\Omega(n)$ time.

**Complexity:** Here $n$ is the number of nodes, $m$ is the number of edges, and $h$ is the height of the tree.

| Function | Time | Extra space |
|---|---|---|
| `max_weight_binary_tree_recursive` | $O(n)$ | $O(h)$ stack |
| `max_weight_binary_tree` | $O(n)$ | $O(n)$ |
| `max_weight_tree`, `max_weight_tree_vertices` | expected $O(n)$, because a hash set finds repeated edges | $O(n)$ |
| `max_weight_graph` | expected $O(n + m + 2^{n/2})$ when a mask fits in a machine word | $O(n + m + 2^{n/2})$ |
| `solve_text` | the cost of the method that it selects, plus the reading time | the same, plus the numbers |

The tree functions first check the edges, so a graph with a cycle costs them $O(n + m)$ before they raise an error.

**Variants:**

1. **Binary tree:** The code above is the whole answer. The function `max_weight_binary_tree` does the same work with an explicit stack.
2. **General graph:** Two values per vertex no longer work, because cycles let the branches interact. When every weight is 1, the task is the maximum independent set problem, which is NP-hard. No polynomial method exists unless P = NP. The DP state must therefore hold more information.

   Let `best(mask)` be the best total that uses only the vertices in `mask`. Take the lowest vertex `v` of the mask. Either skip it, or take it and also remove its neighbors:

   ```python
   from functools import cache

   def max_weight_graph_memo(weights, edges):
       n = len(weights)
       blocks = [0] * n
       for u, v in edges:
           blocks[u] |= 1 << v
           blocks[v] |= 1 << u

       @cache
       def best(mask):
           if mask == 0:
               return 0
           low = mask & -mask
           v = low.bit_length() - 1
           rest = mask ^ low
           return max(best(rest), weights[v] + best(rest & ~blocks[v]))

       return best((1 << n) - 1)
   ```

   The source gives $O(n + m + 2^n)$ time and $O(n + 2^n)$ space in the worst case, when a mask fits in a machine word. That bound is true, but it is loose when `v` is the lowest vertex each time. After the first $i$ vertices are decided, there are at most $2^i$ sets of earlier choices. The mask also holds only the last $n - i$ vertices, so it has at most $2^{n-i}$ values. The number of states is therefore at most $\sum_{i=0}^{n} \min(2^i, 2^{n-i}) < 4 \cdot 2^{n/2}$. For $n = 25$ this sum is 16,382, while $2^{25}$ is 33,554,432.

   The function `max_weight_graph` runs the same DP forward, one vertex at a time. It has no recursion and it stores only one level of masks. It also removes the vertices with weight 0 or less at the start. Dropping such a vertex from any legal set keeps the set legal and does not lower the total.
3. **Text input:** Read all the tokens, check them, and build the edge list. A graph with $c$ components has no cycle exactly when $m = n - c$. When there is no cycle, `solve_text` uses the linear method. Otherwise it uses the bitmask method.

**Follow-ups:**

1. **Return the picked nodes:** Keep `take` and `skip` for every node. Then go down from the root. A node is picked when its parent is not picked and `take > skip`. This adds $O(n)$ time. Joining lists of picked nodes inside the recursion is easy to write, but it can cost $O(n^2)$ on a chain.
2. **Very deep trees:** The recursive version raised `RecursionError` on a chain of 1000 nodes under Python's default limit of 1000, and it worked with 990. The other functions list the nodes with parents first and process the list backwards, so each child is ready before its parent. The tests use chains of about 50,000 nodes.
3. **A tree plus one extra edge:** Such a connected graph has exactly one cycle. Choose an edge $(a, b)$ on that cycle. No legal set holds both ends, so each legal set leaves out $a$ or leaves out $b$. Remove the edge and solve the tree twice, once with $a$ banned and once with $b$ banned. The larger total is the answer, and the time stays linear. In code, a weight of 0 is enough to ban a node, because such a node can be dropped from any set without a loss. With $k$ extra edges, the same idea needs up to $2^k$ tree runs.
4. **Larger general graphs:** The bound above gives about 3 million states for $n = 40$. On my test with 20 separate edges, the Python code took between 1 and 4 seconds, depending on how busy the machine was. Three ideas help beyond that:
   - Solve each connected component alone and add the results.
   - Branch on a vertex with at least 3 neighbors, because taking it removes at least 4 vertices. When no such vertex is left, only paths and cycles remain, and those are linear. The branch count then follows $T(n) = T(n-1) + T(n-4)$, which grows like $1.39^n$ at most.
   - Use an integer programming solver, or accept an approximate answer, when the graph is large and dense.
5. **Many weight updates:** A change at one node affects only the pairs on its path to the root. Store the pairs and fix them upward, which costs $O(h)$ per update. For deep trees, split the tree into heavy paths and keep a segment tree on each path. Each segment stores a 2 by 2 table of best totals, indexed by the choice at its two ends. An update then costs $O(\log^2 n)$.

**Pitfalls:**

- Do not add up alternate levels of the tree. On `[5, 1, 1, 5]` as a path, each alternate set gives 6, but the answer is 10.
- Do not pick the heaviest free node first. The star with weights `[10, 4, 4, 4]` gives 12 without its center.
- Do not write `skip` as the sum of the children's `take`. A child may also be left out.
- Do not use the tree method on a graph with a cycle. Ask about the structure first.
- Check the labels in an edge list. A label of -1 reads the last element of a Python list without an error.
- Do not call the plain recursion again for grandchildren without a memo, because the same subtrees are then solved many times.
- Do not promise a polynomial method for the general graph.

**How to say it in the interview:**

1. "First I want to know whether this is a tree or a general graph, because that decides the method. I also want to confirm that weights can be negative and that picking nothing is allowed."
2. "Trying all subsets is exponential. In a tree, a subtree only needs to tell its parent two numbers, the best total with its top node picked and the best total without it."
3. "If I take a node, I add the skip values of its children. If I skip it, each child gives the larger of its two values. The answer is the larger value at the root."
4. "I will trace the path 5, 1, 1, 5. The root gets 10 for take and 6 for skip, so the answer is 10, and two nodes in a row are skipped."
5. "Each node is handled once, so the time is linear, and the recursion uses stack space equal to the height. For a very deep tree I would use an explicit stack."
6. "For a general graph the problem is NP-hard. With about 25 vertices I would memoize on a bitmask of the vertices that are still allowed. If I decide the vertices in a fixed order, there are fewer than $4 \cdot 2^{n/2}$ states."

**Check of the source example:** The path with weights `[3, 2, 5, 4]` gives 8 from nodes 0 and 2. The code and the brute force both agree with the source.
