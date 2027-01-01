# c015: Tree sum, then link the leaves in order (solution)

**Clarifying questions:**

- May a node have any number of children, and is the order of the children fixed? I assume a list that is visited from left to right.
- Is a root with no children a leaf? I assume that it is.
- May I write temporary values into `next` on internal nodes? I assume yes, and the source's notes say to ask this.
- What must `next` hold on internal nodes at the end? I assume `None`.
- Does the call stack count as extra space? I assume that it does.
- How deep can the tree be? A long chain breaks a recursive Python solution at the default limit of 1000 frames.

**Brute force:** Run a depth-first traversal, append each leaf to an array, and then link neighbors in the array. This takes $O(n)$ time for $n$ nodes. It uses $O(L + h)$ extra space, where $L$ is the number of leaves and $h$ is the height. The array is easy to remove. One variable that remembers the previous leaf is enough, because each link joins only two consecutive leaves. That version is `link_leaves`, and it uses $O(h)$ space. The remaining cost is the traversal stack.

**Optimal approach:** A traversal stack only answers one question: which subtrees are still waiting? We can store that list inside the tree, because every node has a `next` field that is free until its final value is known.

Keep a linked list of pending subtree roots, joined by `next`. It starts as the root alone. Look at the node at the front.

1. If the node is internal, replace it in the list by its children, in order. The last child then points to whatever followed the node. Set the node's own `next` to `None`.
2. If the node is a leaf, save the rest of the list first. Then set `previous.next` to this leaf, make this leaf the new `previous`, and move on to the rest.

The invariant is short. The pending list, read from left to right, holds disjoint subtrees whose leaves are exactly the unvisited leaves in depth-first order. Step 1 keeps the invariant because the leaves of an internal node are the leaves of its children in order. Step 2 keeps it because a leaf's subtree is only that leaf.

This table traces Example 1.

| Front node | Action | Pending list afterwards |
|---|---|---|
| 1 | replace by 2, 3, 4 | 2, 3, 4 |
| 2 | replace by 5, 6 | 5, 6, 3, 4 |
| 5 | first leaf | 6, 3, 4 |
| 6 | link 5 to 6 | 3, 4 |
| 3 | link 6 to 3 | 4 |
| 4 | replace by 7 | 7 |
| 7 | link 3 to 7 | empty |

After leaf 3 is visited, its `next` still names node 4, which is internal. The last row corrects it. Every internal node has a leaf below it, so another leaf comes along whenever a leaf points to an internal node. The final leaf ends the pending list, so its `next` is already `None`.

**Why it is optimal:** Any correct algorithm must examine every node, so it needs $\Omega(n)$ time. For the sum, suppose that an algorithm never reads the value of some node. Changing that value changes the answer, but the algorithm returns the same number. For the links, suppose that it never checks whether node $x$ has children. Giving $x$ a new child $y$ adds a leaf that must appear in the chain, and the algorithm cannot know that. The $O(n)$ time bound therefore matches the lower bound, and constant extra space cannot be improved by more than a constant factor.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `tree_sum` | $O(n)$ | $O(h)$ |
| Array of leaves (brute force) | $O(n)$ | $O(L + h)$ |
| `link_leaves` | $O(n)$ | $O(h)$ |
| `link_leaves_constant_space`, `sum_and_link_leaves` | $O(n)$ | $O(1)$ |
| `link_leaves_binary` | $O(n)$ | $O(1)$ |

In Part 3 each node enters the pending list once and leaves it once, which gives $O(n)$ time. The space count covers references and one position in a children list. It treats the running sum as one machine word. The tests also measure the peak allocation on a chain and on a star of 20,000 nodes, and it stays under 8,000 bytes.

**Variants:**

1. **One call for both results:** Part 3 already visits each node exactly once, so `sum_and_link_leaves` adds each value as its node reaches the front. Part 3 simply calls it and drops the sum.
2. **Internal `next` fields are off limits:** For a binary tree, use Morris traversal. Before the walk enters a left subtree, it stores a temporary thread in the `right` field of that subtree's rightmost node. The thread leads back to the current node. The walk removes the thread when it returns. Leaves appear in the same relative order in preorder and inorder, because both orders visit the left subtree before the right one. The leaf test needs care. A leaf that holds a thread has a non-empty `right` field, so it looks internal. The code therefore tests such a node just after it removes the thread. The searches for the rightmost node cross each edge a constant number of times, so the total time stays $O(n)$.

**Follow-ups:**

1. **Constant extra space:** Use the pending list described above. The interviewer's reported hint points the same way, since it says that `next` can hold temporary traversal data.
2. **Temporary values on internal nodes:** I would ask before coding. If they are allowed, Part 3 works and clears each internal `next` when it expands the node. If they are forbidden and the tree is binary, Variant 2 works. If each node also has a parent field and its position among its siblings, the walk can move up and down with neither a stack nor temporary writes.
3. **Memory of each version:** Recursion uses $O(h)$ stack frames, and $h$ can reach $n$ in a chain. An explicit stack moves that cost to the heap and avoids the recursion limit, but it does not change the bound. The contents of the stack also matter. A stack that pushes all children of a node can hold $n - 1$ nodes on a star, whose height is 1. My stack holds one child iterator per node on the current path, so it stays at $O(h)$.
4. **Running again after a change:** The result is correct because no old `next` value is trusted. Part 3 clears the root's field first, and it overwrites every other field when it expands the parent. A leaf that gained children is cleared when it is expanded. The cost is $O(n)$ for each run. If changes are frequent, a doubly linked leaf list allows a constant-time update when a leaf is removed and its parent keeps other children.
5. **Input that is not a tree:** With a cycle, Parts 1 and 2 never finish, and they use more and more memory. Part 3 may loop forever, but on some cyclic inputs it returns a meaningless result without any error. A leaf shared by two parents can end up pointing to itself. A separate check with a set of visited nodes finds both problems, but it uses $O(n)$ space. I would run that check where the data enters the system and keep it out of the linking function.
6. **Other threads that read the tree:** Part 3 is unsafe for concurrent readers of `next`, because a leaf can briefly point to an internal node. Variant 2 is worse, since it creates temporary cycles through `right`. Hold a write lock during the call, or link a private copy and then publish its root in one step.
7. **`first_child` and `next_sibling` fields:** The same method works. Expanding a node means walking its sibling chain, copying each sibling reference into `next`, and pointing the last sibling at the rest of the list.

**Pitfalls:**

- Claiming $O(1)$ space for a recursive solution is wrong, because the call stack counts.
- Overwriting a leaf's `next` before saving the rest of the list loses all remaining work.
- Forgetting to clear the root's old `next` value can send the walk into another structure or into a loop.
- Leaving values in the `next` fields of internal nodes breaks the promised final state.
- Linking only leaves that share a parent, or only leaves on the same level, solves a different problem.
- In Variant 2, testing for a leaf while its thread is still in place misses that leaf.

The source gives no examples, so there is no reported output to compare with.

**How to say it in the interview:**

1. "I will give each node a value, a list of children and a `next` reference. A leaf is a node whose list is empty."
2. "The sum is a depth-first traversal. It takes $O(n)$ time and $O(h)$ space, and I will write it iteratively so that a long chain is safe."
3. "For the links I only need the previous leaf. When I reach a new leaf, I point the previous one at it, so no array is needed."
4. "The stack is the only extra memory left. May I use `next` on internal nodes as scratch space if I clear it at the end?"
5. "I will keep the pending subtrees in a list joined by `next`. An internal node is replaced by its children, and a leaf is added to the answer. The pending list always covers the unvisited leaves in order."
6. "Each node enters and leaves the list once, so the time is $O(n)$ and the extra space is $O(1)$. I will test a single node, a chain, leaves at different depths, and a second run on the same tree."
