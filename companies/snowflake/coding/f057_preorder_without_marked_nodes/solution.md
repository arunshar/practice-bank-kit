# f057 solution: preorder traversal that skips marked nodes

**Clarifying questions:**

- Does each edge point from parent to child, or can it go either way? Is the root given?
- Which order do siblings follow: the edge list or the labels?
- Do promoted children take the exact place of the invalid node, or do they go to the end of the new sibling list?
- What should I return when the root is invalid? I would list the surviving trees one after another.
- Can the tree be very deep, and can the input be malformed?

**Brute force:** Build the ordered child lists. For each invalid node, find it in its parent's list and replace it with its own children. Then run a normal preorder. One replacement can scan and shift a long list, so a star with many invalid leaves costs $O(n^2)$ time. The space is $O(n)$.

**Optimal approach:** The tree does not need to be changed. The answer is the preorder of the original tree with the invalid labels left out.

The reason is simple. Preorder prints a node and then the subtrees of its children from left to right. Take one invalid node $v$ with child subtrees $T_1, \dots, T_k$. Its parent's sequence contains the block $v, T_1, \dots, T_k$. After the promotion, the same place holds $T_1, \dots, T_k$. So removing $v$ from the tree removes exactly one entry from the sequence and moves nothing else. Repeating this for every invalid node proves the claim. An imaginary node above the root covers the case of an invalid root.

The code has three steps:

1. Read the edges into a dict from each node to its ordered children, and remember which nodes have a parent.
2. Take the only node without a parent as the root, and check that it reaches every node.
3. Walk with an explicit stack. Pop a node, output it if it is valid, and push its children in reverse order in both cases.

**Why it is optimal:** When no node is invalid, the output has $n$ labels, so any algorithm needs at least $n$ steps in the worst case. This method takes $O(n)$ expected time, which matches that bound.

**Complexity:** A tree has $n - 1$ edges. Building the dict and walking the tree take $O(n)$ expected time with hashing. The space is $O(n)$ for the child lists, the invalid set and the stack.

**Variants:**

- **Edges without a direction:** Store both neighbors for each edge and walk from the given root. The first time a node is seen, it becomes a child of the current node. The input is a tree exactly when it is connected and has $n - 1$ edges. The cost stays $O(n)$.
- **Return the new tree:** Carry a second value on the stack, which is the child list that the node will join if it is valid. A valid node passes its own new list down. An invalid node passes down the list that it received. The cost is $O(n)$, even when many invalid nodes sit in a row.
- **Smallest label first:** Filtering is no longer correct here, because promoted children can end up between their new siblings. In `[(1, 2), (1, 3), (2, 5)]` with node 2 invalid, sorting first and filtering later gives `[1, 5, 3]`, but the right answer is `[1, 3, 5]`. Build the new tree, sort each child list, and then walk. The sorts take $O(n \log n)$ in total.
- **One node at a time:** The walk is a generator. Building the tree still takes $O(n)$ before the first label. The checks run in a normal function that returns the generator, so bad input fails at the call.

**Follow-ups:**

1. **Constant extra space:** Go to the first child if there is one. Otherwise climb the parent links until a node has a next sibling, and go there. Each edge is used at most once going down or sideways and at most once going up, so the time is $O(n)$. The walk stores only the current node and a counter. Building such arrays from an edge list still takes $O(n)$ space, so this helps only when the tree already has links.
2. **Marks that change:** The full preorder never changes, because the marks only filter it. Compute it once and store each node's position. Keep a Fenwick tree (an array of partial sums) with 1 at every valid position. A change of a mark takes $O(\log n)$, and so does finding the k-th valid node. The full list still takes $O(n)$ to print.
3. **Streaming edges:** In general, no label is safe to print early. Until the stream ends, a new edge can still place a new node above the current root, and that node would come first if it is valid. If the producer sends edges in the depth-first order of the tree, each child can be printed as soon as its edge arrives, and the memory is only the invalid set. The root is printed first.
4. **Several threads:** Split the tree into subtrees and let each worker produce the filtered list of one subtree. Then join the lists in preorder. For a direct write into one output array, first compute the number of valid nodes in each subtree. The start position of each subtree is then known, and the workers never write to the same cell. A long chain gives little parallel work with this split. Python threads do not speed up this kind of work in the standard build with the global interpreter lock, so I would use processes or another language.
5. **Postorder:** The same argument holds for postorder, because the block $T_1, \dots, T_k, v$ becomes $T_1, \dots, T_k$. It does not hold for level order, because promoted nodes move to a higher level. For level order, build the new tree first and then run a breadth-first search.

**Pitfalls:**

- Stopping at an invalid node loses its whole subtree.
- Pushing children without reversing them prints the siblings from right to left.
- Recursion fails on a chain longer than about 1000 nodes with Python's default limit.
- A cycle that is separate from the root leaves one clear root, so the root check alone misses it. The count of reached nodes finds it.
- A test such as `if not root` breaks when the root label is 0. Compare with `None`.
- Sorting the children before the promotion gives the wrong order in the third variant.

**How to say it in the interview:**

1. "I will confirm three points first: edges go from parent to child, siblings follow the edge order, and promoted children take the place of the removed node."
2. "I could splice the children into the parent's list for each invalid node, but that can take quadratic time."
3. "Removing a node this way deletes one entry from the preorder and moves nothing else. So I can walk the original tree and skip the invalid labels."
4. "I build ordered child lists, find the node without a parent, and use a stack so that a deep tree is safe."
5. "I will test two invalid nodes in a row, an invalid root, a single node, all nodes invalid and a long chain."
6. "The time and space are linear. If you want siblings sorted by label after the move, I must build the new tree first."
