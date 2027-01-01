# g071 solution: delete nodes and return the forest

**Clarifying questions:**

1. Are all node values unique? The record says yes, which lets a value set identify nodes.
2. Does the output order matter? The original prompt said no, and the practice version sorts ascending.
3. Should I return node objects or values? I will return nodes and sort the values for the practice format.
4. May I modify the input tree in place? Cutting links to deleted children is the cleanest result.
5. Can to_delete contain values that are not in the tree, or repeated values? I will ignore both safely.
6. How deep can the tree get? A chain of 1000 nodes affects whether recursion is safe in Python.

**Brute force:** For each value in to_delete, search the tree for its node, remove it, and record its children as new roots. Each search costs $O(n)$, so the total is $O(nk)$ time for $k$ deletions. You also need parent pointers or a second pass to cut the parent link and to drop new roots that are deleted later. The bookkeeping is messy and slow, so this approach mainly serves to motivate one traversal.

**Optimal approach:** Put to_delete in a hash set so each membership check costs $O(1)$. Then visit every node once and decide two things about it.

A node starts a tree in the forest exactly when it survives and it has no surviving parent. In code, the parent either does not exist (the original root) or the parent was deleted. So the traversal carries one boolean, is_root, down to each child. The flag is true for the root, and a child inherits "my parent was deleted" as its own flag.

The second decision is about links. A surviving parent must drop its pointer to a deleted child, otherwise the deleted node stays reachable in the output tree.

The classic recursive version uses postorder. The helper fixes both subtrees first and returns either the node or None. A deleted node pushes its non-null children into the result and returns None, so its parent overwrites the link with None automatically. After the call, the original root goes into the result if the helper returned it.

The reference code uses an explicit stack for the top-down version, because Python's default recursion limit is about 1000 frames and a chain of 1000 nodes sits right at that edge.

**Why it is optimal:** Any correct algorithm must inspect every node. An unread node might be in to_delete, and that would change the answer. Reading the input already costs $\Omega(n + k)$, and this solution does constant work per node and per deletion value. The output alone can hold up to about $2n/3$ roots, so no output-sensitive shortcut beats linear time either.

**Complexity:** Time is $O(n + k)$, with one set build and one visit per node. Space is $O(k)$ for the set plus $O(h)$ for the stack or recursion, where $h$ is the height. The stack is $O(n)$ in the worst case for a chain. The forest list holds at most $O(n)$ references. Sorting for the practice output adds $O(r \log r)$ for $r$ roots.

**Variants:**

**Variant A (delete leaves with a target):** Use postorder, because a parent can only become a leaf after its children are processed. Rebuild each node from its new children, and return None when both are None and the value equals the target. One pass handles the cascade, so the cost is $O(n)$. The naive approach repeats sweeps until nothing changes, which costs $O(n^2)$ on a chain.

**Variant B (binary tree pruning):** This is Variant A with the target fixed to 0. A subtree contains no 1 exactly when its root is 0 and both pruned children are None. The cost is $O(n)$.

**Variant C (trim a BST):** The BST order lets you drop whole subtrees. When node.val is below low, every value in its left subtree is also too small, so the trimmed right subtree replaces the node. The case above high mirrors this. Otherwise keep the node with both trimmed children. The cost is $O(n)$ in general. A recursive version that only follows one child at out-of-range nodes still touches every kept node.

**Variant D (any-order output):** Return the forest list without sorting. That saves the $O(r \log r)$ sort and keeps the cost at $O(n + k)$.

**Follow-ups:**

**Follow-up 1 (can a node become a new root?):** Yes. A node becomes a new root exactly when it survives and its parent is deleted. The original root is a root when it survives. A child of a deleted node that is itself deleted does not become a root. Its own surviving children inherit the role instead, which handles chains of consecutive deletions.

**Follow-up 2 (can a condition line be removed?):** The report does not say which line was meant, so prepare for the two common candidates.

The first candidate is the null check before adding a child of a deleted node to the forest (if node.left: ...). That check cannot be removed in the recursive version. Without it, a deleted leaf pushes None into the result, and a caller that reads .val then crashes. In the stack version the check moves to the push step, which already skips None children, so no separate check is needed there.

The second candidate is the final check that adds the original root (if kept is not None). It also cannot be removed, because a deleted root would otherwise add None. You can remove it only by changing the design. Hang the root under a dummy parent that counts as deleted, which is exactly what the is_root flag does in the stack version. Then the root needs no special case.

Some candidates also write a separate "if node.val in doomed and is_root" branch. That branch is redundant, because a deleted node is never added regardless of the flag.

**Follow-up 3 (tests and complexity):** Name the cases out loud while coding. The record example gives 1, 6 and 7. Deleting the root splits the tree. Deleting every node gives an empty forest. Deleting a leaf creates no new root. A chain of consecutive deletions tests the hand-off of the root role. Values absent from the tree should be ignored. A single node should be tested both kept and deleted. A deep chain tests recursion depth. State the complexity as $O(n + k)$ time and $O(h + k)$ extra space.

**Pitfalls:**

1. Forgetting to cut the parent link to a deleted child. The returned tree then still contains deleted nodes.
2. Adding the children of a deleted node before checking whether those children are deleted too. Postorder avoids this because the children are already resolved.
3. Pushing None into the forest when a deleted node has a missing child.
4. Forgetting the original root, or adding it even when it is deleted.
5. Scanning a list for membership, which makes the solution $O(nk)$. Use a set.
6. Recursion depth on a skewed tree of 1000 nodes in Python. Use a stack or raise the limit.
7. Assuming deletion values exist in the tree. Unmatched values must be harmless.

**Source example check:** The record example (tree 1 to 7, deleting 3 and 5, output 1 6 7) is correct, and the tests confirm it.

**How to say it in the interview:**

1. Restate the task and confirm unique values, any-order output, and in-place modification.
2. State the key rule: a node is a forest root exactly when it survives and its parent is missing or deleted.
3. Propose a hash set plus one traversal, either postorder recursion or a stack carrying an is_root flag, and give $O(n + k)$ time.
4. Code it, and point out the two places where the null and root checks matter as you write them.
5. Walk through the 1 to 7 example by hand, then name the edge cases: root deleted, all deleted, consecutive deletions, absent values.
6. Close with space $O(h + k)$, mention the recursion-depth risk in Python, and offer the iterative version.
