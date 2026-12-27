# b014 solution: Best path sum in a binary tree, then return the path

**Clarifying questions:**

1. Can a path be a single node, and must it hold at least one node? I assume yes to both, so an all-negative tree returns its largest value.
2. What should an empty tree return? I assume an error, because 0 would look like a real sum.
3. When two paths have the same sum, is either one fine? I assume yes, and I state which one my code picks.
4. Should the path come back as values or as nodes? I assume values, listed from the left end to the right end. Values can repeat, so nodes would be the safer return type for a caller.
5. How deep can the tree be? The answer decides whether recursion is safe in Python.

**Brute force:** Start at every node and walk to every other node through parent and child links while you add the values. Any two nodes of a tree are joined by exactly one path, so this checks every path. Each start costs $O(n)$, so the total is $O(n^2)$ time with $O(n)$ extra space. The test file uses this idea as its oracle. It stores the full paths, so it costs more than $O(n^2)$ there.

**Optimal approach:** Every path has exactly one highest node, which I call its top. The path is the top, plus an optional arm that goes down on the left, plus an optional arm that goes down on the right. The best path is therefore easy to find when each node knows its best arms.

Define `gain(node)` as the best sum of a path that starts at `node` and only goes down. The recursion computes two different numbers at each node:

- The value for the parent is `node.val + max(left, right)`. A parent can extend only one arm, because using both would make the path turn twice.
- The candidate for the answer is `node.val + left + right`. The path may turn at this node.

Here `left` is `max(0, gain(node.left))`, and `right` is the same for the other child. The maximum with 0 means that an arm with a negative sum is left out. The two numbers differ, and mixing them up is the main bug in this problem.

This is the score version for the whiteboard:

```python
def max_path_sum(root):
    if root is None:
        raise ValueError("an empty tree has no path")
    best = root.val

    def gain(node):
        nonlocal best
        if node is None:
            return 0
        left = max(0, gain(node.left))
        right = max(0, gain(node.right))
        best = max(best, node.val + left + right)
        return node.val + max(left, right)

    gain(root)
    return best
```

This is the trace for `[-10,9,20,null,null,15,7]`, in the order in which the nodes finish:

| node | left arm | right arm | candidate | returned gain | best so far |
|---|---|---|---|---|---|
| 9 | 0 | 0 | 9 | 9 | 9 |
| 15 | 0 | 0 | 15 | 15 | 15 |
| 7 | 0 | 0 | 7 | 7 | 15 |
| 20 | 15 | 7 | 42 | 35 | 42 |
| -10 | 9 | 35 | 34 | 25 | 42 |

The source does not print the answer. The trace gives 42 with the path `[15, 20, 7]`, and the brute force agrees.

**Why it is optimal:** The answer is correct because each path has one top node. For a fixed top, the two arms are independent, so the best choice takes the best arm on each side or no arm at all. The code tries every node as the top, so it covers every path.

The running time also matches a lower bound. Suppose that an algorithm returns a sum $S$ without reading the value of some node. Raise that value to $S + 1$. The algorithm sees the same input and still returns $S$, but the single node is now a path with sum $S + 1$. The algorithm is wrong, so any correct algorithm must read all $n$ values, and $\Omega(n)$ time is needed.

**Complexity:** Here $n$ is the number of nodes and $h$ is the height of the tree.

| Function | Time | Extra space |
|---|---|---|
| `max_path_sum_recursive` | $O(n)$ | $O(h)$ stack |
| `max_path_recursive` | $O(n)$ | $O(n)$ in the worst case for the stack and the arms |
| `max_path_sum`, `max_path` | $O(n)$ | $O(n)$ for the arrays |
| `max_root_to_leaf`, `max_path_avoiding_root`, `max_path_without_leaves`, `max_leaf_to_leaf` | $O(n)$ | $O(n)$ |
| `has_downward_sum` | expected $O(n)$ with hashing | $O(h)$ |
| `build_tree` | linear in the length of the list | $O(n)$ |

**Variants:**

1. **1A, best root-to-leaf path:** Drop the turn and drop the `max(0, ...)`, because the path must reach a leaf. The recurrence is `down(node) = node.val + down(better child)`, where only a child that exists can be chosen. When every value is positive, any downward path can be extended up to the root and down to a leaf, and each step raises the sum. The best downward path is therefore a root-to-leaf path.
2. **1B, downward path with a target:** Ask first where the path may start and end.
   - **Path from the root:** Pass the running sum down and compare it with the target. Compare at every node, or only at leaves when the path must end at a leaf.
   - **Path from any node:** Keep a hash map with the root-to-node sums of the current node's ancestors, plus one entry for the empty prefix with sum 0. A path that ends here has sum `prefix - earlier`, so check whether `prefix - target` is in the map. Remove a prefix when its subtree is finished, so that one branch does not see the sums of another.
   - **Counts:** The map needs counts because a zero or negative value can repeat a sum. With strictly positive values, the sums on one branch are all different and a set is enough.
3. **2A, avoid the root:** Run the same recursion, but do not update the best score at the root. Every other candidate already lies fully inside one subtree of the root. This change is one condition, which is why the interviewer asks for it.
4. **2B, only non-leaf nodes:** A leaf returns a gain of 0 and never updates the best score. In general, a forbidden node does both of these things. The helper `_best_path` takes this rule as a function, so 2A, 2B and the base problem share one body.
5. **2C, leaf to leaf:** An arm must now reach a leaf, so a negative arm cannot be dropped. Update the best score only at a node with two children. When a child is missing, the node must extend the other child. Using 0 for the missing side would let the path stop at a non-leaf node.
6. **Input builder:** Keep a queue of nodes that still wait for children, and read two entries for each one. A missing node never enters the queue, so it has no entries for its own children.

**Follow-ups:**

1. **Return the path:** Each arm must travel with its gain, and the best score and the best path must change together. There are three ways to do it:
   - **Lists:** Return `(gain, list)` and join the lists. This is easy to write, but each level copies the arm again. It costs $O(n \cdot h)$ in the worst case, which is $O(n^2)$ on a chain.
   - **Linked arms:** Return `(gain, (value, rest))`. Adding a node to an arm costs $O(1)$, and only the winning path is turned into a list. This keeps the total at $O(n)$, and `max_path_recursive` does it.
   - **Pointers:** Store the next node of the best arm for each node and remember the best top. Walk the two arms from the top at the end. This is also $O(n)$, and `max_path` does it.

   In every version, the left arm is stored from the top down, so it must be reversed before the top and the right arm are added.
2. **Why the best score is checked at every node:** The best path may have its top anywhere. The root's gain only describes paths that start at the root and go down. In the source example the root's own candidate is 34, while the answer 42 has its top at node 20.
3. **Costs:** The score alone takes $O(n)$ time and $O(h)$ stack space. The height is about $\log_2 n$ for a balanced tree and $n$ for a chain. With linked arms or pointers, returning the path keeps the time at $O(n)$ and raises the extra space to $O(n)$ in the worst case.
4. **Very deep trees:** Python raises `RecursionError` near 1000 levels by default. Raising the limit helps only up to a point, so I would switch to an explicit stack. List the nodes in root, right, left order and process the list backwards. Children then come before their parents, and the order equals the usual postorder.
5. **Any number of children:** Keep the two largest gains among the children, with 0 as the floor for both. The candidate adds both of them, and the parent receives only the larger one. The time stays $O(n)$, because each child is looked at once.

**Pitfalls:**

- Do not return `node.val + left + right` to the parent, because that path would turn twice.
- Do not start `best` at 0. An all-negative tree would then return 0, which is not the sum of any path. Start from `root.val` or from minus infinity.
- Do not forget `max(0, ...)`, because negative arms would then be forced into the path.
- Update the best sum and the best path in the same place, so that they cannot disagree.
- Save a copy of the best path if you build it in a shared mutable list, because later calls change that list.
- Reverse the left arm before you join the parts.
- Do not use `-1` as the index of a missing child in the array version. Python would read the last element without an error, so the code uses `None`.
- Remove `max(0, ...)` in the leaf-to-leaf variant, because an arm must reach a leaf there.
- Check the target before you add the current prefix to the map in variant 1B. In the other order, a target of 0 would match an empty path.

**How to say it in the interview:**

1. "I want to confirm three rules first. A path needs at least one node, it can turn once, and it does not need the root. For an empty tree I will raise an error unless you prefer another result."
2. "Checking every pair of nodes takes quadratic time. Every path has one highest node, so I can try each node as the top and use the best arm on each side."
3. "My helper returns the best sum that goes down from a node, because a parent can extend only one arm. The full candidate with both arms only updates the best score."
4. "I will code the score first and trace it on the tree with 15, 20 and 7. The candidate at 20 is 42, and it passes 35 up to its parent."
5. "To return the path, I carry a linked arm with each gain and update the score and the path together. The left arm is reversed at the end, and the time stays linear."
6. "I would test a single negative node, an all-negative tree, a tie, and a very deep chain. For the deep chain I would replace the recursion with an explicit stack."

**Practice plan:** The source suggests writing the score version in less than 8 minutes. It also suggests practicing the path version in two ways, once with the path in the return value and once with a shared list that every call can change.

**Check against an earlier solution:** I compared `max_path` with an older reference on 20,000 random trees of up to 14 nodes. All sums agreed. The paths differed on 1,884 trees in that run, and each pair of paths had the same sum. The count depends on the random trees. The older code keeps an arm that adds exactly 0, while this code drops it.
