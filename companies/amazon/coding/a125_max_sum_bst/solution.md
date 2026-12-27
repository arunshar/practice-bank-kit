# a125: Maximum Sum BST in a Binary Tree, solution

The source gave only the title. This solution answers the standard form of the problem, and it follows the assumptions in `question.md`.

**Clarifying questions:**

1. Does a subtree include every descendant of its top node? I assume yes.
2. Are equal values allowed in a BST here? I assume no, so both comparisons are strict.
3. What should I return when every BST sum is negative? I assume 0.
4. How deep can the tree be? I assume that it can be a chain, so I avoid deep recursion.
5. Can a sum overflow a 32-bit integer? Python integers grow as needed. With 40,000 nodes and values up to 40,000, a sum stays within 1.6 billion, which fits in a signed 32-bit integer.

**Brute force:** Visit each node. List its subtree in order (left subtree, node, right subtree), check that the list strictly increases, and add it up. A node is listed once for each of its ancestors and once for itself. The time is therefore $O(n \cdot h)$, where $h$ is the number of levels. That becomes $O(n^2)$ on a chain. The test file uses this method as its reference.

**Optimal approach:** Process children before their parent, and let each subtree pass a short summary upward. The summary holds the smallest value, the largest value and the sum. A subtree that is not a BST passes up a failure mark.

The key insight is that a parent does not need to look inside its children again. The subtree at a node with value $v$ is a BST exactly when three things hold:

- Both child subtrees are BSTs.
- The largest value on the left is less than $v$.
- The smallest value on the right is greater than $v$.

If they hold, the new sum is the left sum plus $v$ plus the right sum. The new smallest value comes from the left side, or it is $v$ when there is no left child. The new largest value comes from the right side in the same way. A missing child has smallest value $+\infty$, largest value $-\infty$ and sum 0, so it passes both comparisons.

This is the short recursive form to write on a whiteboard. It is an illustration, and the tested code is in `solution.py`.

```python
def max_sum_bst(root):
    best = 0

    def visit(node):
        nonlocal best
        if node is None:
            return float("inf"), float("-inf"), 0
        left = visit(node.left)
        right = visit(node.right)      # Visit both sides before any early return.
        if left is None or right is None:
            return None
        if not left[1] < node.value < right[0]:
            return None
        total = left[2] + node.value + right[2]
        best = max(best, total)
        return min(node.value, left[0]), max(node.value, right[1]), total

    visit(root)
    return best
```

`solution.py` uses the same rule with an explicit stack. It lists the nodes as node, right, left and then reverses the list, so every child comes before its parent.

**Why it is optimal:** Any correct algorithm must read every value on some inputs. Take a BST with positive values in which neighbors in sorted order differ by at least 2. The answer is the sum of the whole tree. Suppose an algorithm never reads the value of one node. Raise that value by 1. The tree is still a BST with positive values, but the correct answer grows by 1. The algorithm sees the same data and gives the same answer, so it is wrong on one of the two trees. Every algorithm therefore needs $\Omega(n)$ time in the worst case, and this one takes $O(n)$.

**Complexity:** Each node is listed once and combined once, so the time is $O(n)$. The iterative code uses $O(n)$ extra space for the node order and for the check that no node repeats. The recursive form uses $O(h)$ stack space, which is $O(n)$ on a chain. These bounds treat arithmetic on one integer as constant time.

**Walkthrough of example E:** The leaf 2 reports (2, 2, 2) as smallest, largest and sum. The leaf 12 reports (12, 12, 12). At node 5, the check 2 < 5 < 12 passes, so it reports (2, 12, 19) and the best is 19. The leaf 15 reports (15, 15, 15). At node 10, the largest value on the left is 12, so 12 < 10 fails. The answer stays 19.

**Variants:**

1. **At least one node:** `max_sum_nonempty_bst` takes the maximum over real subtrees and does not start from 0. A leaf is a BST, so a tree with a node has at least one candidate. An empty tree raises `ValueError`.
2. **Most nodes:** `largest_bst_size` adds a node count to the summary and maximizes the count. The largest BST need not have the largest sum. In example D the sizes favor the whole tree, and the sums favor the subtree at 6.
3. **Return the subtree:** `max_sum_bst_subtree` stores the node when a sum beats the best so far. The comparison is strict, so the first tied node stays. Children come before parents and left comes before right, so this node is the inner one, or else the one further to the left.

All three run in $O(n)$ time and use the same helper.

**Follow-ups:**

1. **Repeated values:** Suppose equal values may sit on the right side. The left check stays strict, and the right check becomes $v \le$ the smallest value on the right. In code, the test is `left.high < value <= right.low`. The rest does not change. I would confirm which side takes the equal value, because that choice changes the answer.
2. **Very deep trees:** The recursive form fails on a chain of 40,000 nodes, because Python's default recursion limit is 1000. Raising the limit is risky, since some Python versions can then run out of native stack. The explicit stack in `solution.py` avoids the problem, and a test runs chains of 40,000 nodes in both directions.
3. **Changing values:** Store the summary at every node, a pointer to its parent, and the best sum found anywhere inside its subtree. A value change affects only the node and its ancestors. Recompute those from the bottom up, using the stored results of the other children. The best inside a subtree is the maximum of the two child bests and its own sum if it is a BST. One update takes $O(h)$ time, and the answer is at the root. This is fast on a balanced tree and slow on a chain.
4. **Connected pieces:** The failure mark no longer works, because a bad branch can be cut off. Fix a top node and walk down with an allowed open range $(lo, hi)$. If a value $v$ is outside the range, the branch gives 0. Otherwise it gives $\max(0, v + f(left, lo, v) + f(right, v, hi))$. The top node itself must be kept, so its own total is not raised to 0. The two sides do not affect each other once the top values are fixed, so each can be maximized alone. One walk costs the size of that subtree. Over all top nodes the total is $O(n \cdot h)$. I have not implemented or tested this version.

**Pitfalls:**

- Comparing a node only with its two children is wrong. Example E would then return 44.
- Returning early after a bad left subtree skips the right subtree, and the best answer may be there.
- Returning a sum of 0 for a subtree that is not a BST makes it look like an empty child. Use a separate failure mark.
- Starting the best at 0 is right for the base problem and wrong for the variant that needs at least one node.
- Finding that the whole tree is a BST does not end the search. Negative values can make a smaller subtree better, as in example D.
- Using `<=` accepts repeated values, which the standard definition here does not allow.

**How to say it in the interview:**

1. "I will confirm that a subtree keeps all descendants, that equal values are not allowed, and that the answer is 0 when all sums are negative."
2. "The direct method checks every subtree from scratch. That takes quadratic time on a chain."
3. "The repeated work is unnecessary. A parent only needs the smallest value, the largest value and the sum from each child, or a mark that the child is not a BST."
4. "I will process children first. At each node I check that the left maximum is less than the value and that the right minimum is greater, and then I update the best sum."
5. "I will trace a tree where a grandchild breaks the rule, and then one where all values are negative."
6. "This takes linear time, and every value has to be read. The recursion uses space equal to the height, so I would switch to an explicit stack for very deep trees."
