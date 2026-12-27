# f054 solution: longest univalue path

The listing tags this problem with tree, depth-first search and recursion. The rest of this page is my own work.

**Clarifying questions:**

- Does the length count links or nodes? I use links, so a single node gives 0.
- May the path bend at a node, or must it only go down? I allow one bend.
- Must the path pass through the root? I assume it does not have to.
- What should an empty tree return? I return 0.
- How deep can the tree be? A deep chain decides whether recursion is safe in Python.

**Brute force:** Start a traversal from every node, and step only to neighbors with the same value. Keep the largest distance seen. Each traversal costs $O(n)$, so the total is $O(n^2)$ time in the worst case, when all values match. It also needs parent links or an adjacency list, which take $O(n)$ space.

**Optimal approach:** Every path in a rooted tree has exactly one highest node. From that node the path goes down on at most two sides. So the best path with a given highest node joins its longest matching chain on the left and its longest matching chain on the right.

Call a chain that goes down through one child an arm. The arm through a child has length 0 when the child is missing or holds a different value. Otherwise its length is 1 plus the longest matching chain below the child.

One bottom-up pass uses the two arms in two ways:

- It updates a shared `best` with `left + right`, because the path may bend at this node.
- It passes `max(left, right)` up to the parent, because a parent can extend only one side.

A mismatch resets only the arm. The subtree below the mismatch still has to be visited, because the best path may be inside it.

The recursive form is the one to write on a whiteboard:

```python
def longest_same_value_path(root):
    best = 0

    def down(node):
        nonlocal best
        if node is None:
            return 0
        left, right = down(node.left), down(node.right)
        left = left + 1 if node.left and node.left.val == node.val else 0
        right = right + 1 if node.right and node.right.val == node.val else 0
        best = max(best, left + right)
        return max(left, right)

    down(root)
    return best
```

`solution.py` does the same work without recursion. It lists parents before children and then reads the list backward, so both children are finished before their parent.

**Why it is optimal:** The pass is correct because it finds the best path for each possible highest node, and every path has one. For the lower bound, take a chain of $n \ge 2$ nodes that all hold the same value. The answer is $n - 1$. Changing the value of any one node makes the answer smaller. An algorithm that skips one value cannot tell these two inputs apart, so it must read all $n$ values on this input. The worst-case time is therefore $\Omega(n)$, and the pass meets it.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| Recursive form | $O(n)$ | $O(h)$ call stack for height $h$ |
| `longest_same_value_path`, `longest_same_value_nodes`, `longest_same_value_descent` | $O(n)$ | $O(n)$ |
| `longest_same_value_edges` | $O(n)$ | $O(n)$ |

The iterative form uses $O(n)$ space even for a balanced tree. It pays that cost to handle a chain safely.

**Variants:**

1. **Return the path itself:** Run the same pass and remember the node where `left + right` was largest. Then walk down from that node on each side. At each step, take the child with the longer arm. Reverse the left chain, then add the top node and the right chain.
2. **Downward paths only:** The path has no bend, so a top-down pass is enough. Each node stores the length of the matching run that ends at it. A child gets the run of its parent plus 1 when the values match, and 0 otherwise. The bottom-up pass also works if `best` uses `max(left, right)` in place of the sum.
3. **Tree given as edges:** Build adjacency lists and root the tree at node 0. A node can have many children, so keep only the longest finished chain `down[p]` for each parent `p`. When a child with the same value brings a chain, first test `down[p] + chain` as an answer, and then update `down[p]`. The two longest chains meet in this test when the later one arrives, so no sorting is needed.

There is a second way to see the problem. Delete every link whose two ends hold different values. Each remaining piece holds one value, and the answer is the longest path over all pieces. This reduces the task to the plain longest path in a tree.

**Follow-ups:**

1. **Count nodes instead of links:** A path with $k$ links has $k + 1$ nodes, so add 1 at the end when the tree is not empty. The empty tree stays at 0.
2. **A chain of $10^5$ nodes:** The recursive form passes Python's default recursion limit of 1000 and raises `RecursionError`. I would use an explicit order, as `solution.py` does. The tests run a chain of 100,000 nodes.
3. **One value changes:** Store two numbers at each node: the longest matching chain that goes down from it, and the best path inside its subtree. The second number is the maximum of `left + right` and the best paths of the two children. A change at one node can affect only that node and its ancestors, so I recompute those from the bottom up with parent links. This costs $O(h)$ for height $h$, and the root then holds the answer. On a chain it is still $O(n)$. If that is too slow, heavy-light decomposition with segment trees can bring an update down to a polylogarithmic cost.
4. **A table that does not fit in memory:** First compute the depth of each row, one level per round. Then process the levels from the deepest to the root.
   - For each level, join the rows to their parents on `parent_id` and keep the pairs with equal values.
   - For each parent, take the two largest values of `down + 1` among its matching children. Their sum is a candidate answer, and the larger one is the parent's own `down`.
   - The work is linear in the number of rows, apart from the cost of the joins. The number of rounds equals the height, so a very deep tree is slow. In that case I would look at methods that contract chains.
5. **Longest path for each value:** Keep a dictionary from value to best length. At each node, update the entry for `node.val` with `left + right`. The time stays $O(n)$ on average with hashing, and the space grows by the number of distinct values.

**Pitfalls:**

- Some answers return `left + right` to the parent. A parent can extend only one side, so the returned value must be `max(left, right)`.
- Some answers return the child's chain without checking the parent's value. The check belongs to the link between the node and its child.
- Some answers stop at a mismatch and never visit the subtree below it. This misses the 9s in the second example.
- Comparing the two children with each other is a mistake. Equal siblings do not form a path when their parent holds a different value.
- Counting nodes in the helper and links in the answer gives a result that is off by one.
- In the edge form, a negative label would silently index from the end of a Python list, so the code checks labels first.

**How to say it in the interview:**

1. "I will count links, and a single node gives 0. The path may bend and may miss the root. Is that right?"
2. "The simple method searches from every node through equal values, and it takes $O(n^2)$ time in the worst case."
3. "Every path has one highest node. So at each node I need the longest matching chain on each side."
4. "My helper returns the longer matching side, and it updates the best answer with the sum of both sides. That is one pass in $O(n)$ time."
5. "Let me trace `[5, 4, 5, 1, 1, null, 5]`. The two 1s do not match the 4, so that side gives 0. The right side gives a chain of two links, so the answer is 2."
6. "Recursion uses stack space equal to the height. For a very deep tree I would process the nodes in an explicit order with the children first."
