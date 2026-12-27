# Solution p050: Flatten a binary tree into a right-only chain

**Clarifying questions:**

- Which order should the chain follow? The standard problem uses preorder, which is node, left subtree, right subtree.
- Must I relink the existing nodes, or may I build a new list? The change happens in place, so I relink the nodes.
- Should every `left` link become `None`? Yes, and the last node also ends with `right` equal to `None`.
- How tall can the tree be? This decides whether recursion is safe.
- Is extra memory that grows with the height acceptable, or do you want a fixed amount?

**Brute force:** Walk the tree in preorder and store all nodes in a list. Then go through the list and link each node to the next one. This takes $O(n)$ time for $n$ nodes, and the list takes $O(n)$ extra memory on every tree. It is correct and easy to explain, so the only thing left to improve is the memory.

**Optimal approach:** Each change should keep the preorder sequence of the whole tree the same while it removes one left link. When no left link remains, preorder just follows the `right` links, so the tree is the chain we want.

1. Start with `node` at the root.
2. If `node` has a left child, find the rightmost node of the left subtree and call it `tail`. Go to the left child, then follow `right` until it ends.
3. Set `tail.right = node.right`. The old right subtree now hangs below `tail`.
4. Set `node.right = node.left`, then set `node.left = None`.
5. Move to `node.right` and repeat until no node is left.

The key insight is step 3. Preorder finishes everything on the left before it starts the right subtree. `tail` has no right child, so whatever we attach there is visited after the entire left subtree. That is exactly when the old right subtree was visited before. The sequence does not change, and one left link is gone. This is `flatten_tree_frugal`.

The base function `flatten_tree` is the version I would write first, because it is easier to get right. It runs a preorder walk with its own stack. It pops a node, pushes the right child and then the left child, and links the previously popped node to this one. Both children are on the stack before any link of the node changes, so nothing is lost.

**Why it is optimal:** Take any correct algorithm and suppose that on some tree it never touches the `left` link of some node. If that link holds a child, the child is still there at the end, so the answer is already wrong. If it is empty, hang a new child on it. The algorithm behaves exactly as before, so that `left` link is still not `None` at the end, and the answer is wrong. Every correct algorithm must therefore touch all $n$ left links, which takes $\Omega(n)$ time. Both versions run in $O(n)$ time. The second version uses a fixed number of variables, so its $O(1)$ extra memory cannot be improved in order of growth.

The inner loop of `flatten_tree_frugal` needs its own argument, because it is nested. When the walk reaches `node`, its left subtree is still as it was in the input. Every earlier splice attached something below a node outside that subtree. The loop walks down the right links that start at `node.left`, and these paths do not overlap for different nodes. All inner loops together therefore take fewer than $n$ steps.

**Complexity:** Let $h$ be the height of the tree in levels.

| Function | Time | Extra memory |
|---|---|---|
| `flatten_tree` | $O(n)$ | $O(h)$ for the stack |
| `flatten_tree_shallow` | $O(n)$ | $O(h)$ for the call stack with $h \le 500$, plus $O(w)$ for the height check |
| `flatten_tree_frugal` | $O(n)$ | $O(1)$ |

Here $w$ is the largest number of nodes on one level. The stack of `flatten_tree` holds at most one waiting right child per level, plus the next node to visit.

**Variants:**

- **Recursive version:** Visit the right subtree, then the left subtree, then the node. This is preorder backwards, so the chain grows at its front. Keep one variable, `following`, for the head of the chain built so far. At each node, set `right` to `following` and `left` to `None`, then make the node the new head. Both subtrees are finished by then, so overwriting the links is safe.
- **Fixed extra memory:** This is the approach above. The test runs it on 40,000 nodes and checks that the peak extra memory stays below 10,000 bytes.

**Follow-ups:**

1. **Can you drop the memory that depends on the height?** Yes. Use `flatten_tree_frugal`, which stores the waiting right subtree inside the tree itself. It needs no stack and no recursion.
2. **What happens to a plain recursive version on a very tall tree?** Python stops it at the recursion limit, which is 1000 by default. I removed the height check in Python 3.14 and ran it on left-leaning lines. It passed at 995 levels and raised `RecursionError` at 1000. The usual limit of 2000 nodes allows such a tree. `flatten_tree_shallow` checks the height first, so it refuses a tall tree before it changes any link.
3. **How would you build the chain in inorder or in postorder?** The linking step stays the same, and only the order of the walk changes. In inorder the head is the leftmost node, and in postorder it is the first leaf reached. The head can differ from the root, so the function must return it. Inorder can use a stack of left ancestors. For postorder, a backwards walk (node, right, left) can add each node to the front of the chain.
4. **Can the original tree be recovered from the chain?** The chain alone is not enough. The trees `1 2 null` and `1 null 2` give the same chain. With distinct values, saving the inorder sequence before the change is enough to rebuild the tree. Two bits per node, for "has a left child" and "has a right child", also work and allow equal values.
5. **What if the change stops halfway, or another thread reads meanwhile?** The answer depends on the version. The stack version can lose subtrees if it stops, because some nodes are then known only to its stack. Inside a splice, the frugal version briefly has the old right subtree attached at two places. Between splices it is still a valid tree with the same preorder. Readers need a lock around the whole call, or you build a new chain and switch one reference at the end.
6. **What if the caller must keep the tree?** Then do not relink anything. Write a generator that yields the nodes in preorder from a stack. It uses $O(h)$ memory and lets the caller stop early.

**Pitfalls:**

- A forward recursive walk that sets `node.right` before it saves the old right child loses the right subtree. Save it first, or walk backwards.
- It is easy to forget `left = None`. The `right` links then look correct, but the structure is no longer a chain.
- The `tail` node may have a left child of its own, so it may not be the last node in preorder. The splice is still correct, because that left child is handled later, when the walk reaches `tail`. The tree `1 2 5 null 3 null null 4` tests this case.
- The order of the three assignments in the splice matters. If `node.right = node.left` runs first, the old right subtree is lost.
- With the stack version, pushing the left child first gives node, right, left.
- Test `is not None` for nodes. Do not test node values for truth, because 0 is a valid value.

**How to say it in the interview:**

1. "I will confirm the contract first. The chain is in preorder, I reuse the nodes, every left link becomes null, and the root stays the head."
2. "The simple way is to list the nodes in preorder and link them. That is linear time with linear memory."
3. "I can link while I walk with a stack. I push right and then left, and I connect the last visited node to the current one. The memory drops to the height of the tree."
4. "To reach constant memory, I hang the right subtree under the rightmost node of the left subtree, then I move the left subtree over. The preorder sequence does not change."
5. "Each node is on at most one of the right paths that I search, so the total time is still linear."
6. "I will trace `1 2 5 3 4 null 6`. At node 1, node 5 goes below node 4. At node 2, node 4 goes below node 3. The result is 1 to 6. Then I test an empty tree, a single node and a left-only line."
