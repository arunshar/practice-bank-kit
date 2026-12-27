# Solution p028: BST to sorted circular doubly linked list in place

**Clarifying questions:**

- Must I reuse the nodes, or may I build a new list? The source requires the existing nodes.
- Which node do I return? It is the smallest one, which is the head.
- What should an empty tree and a single node give? The empty tree gives `None`, and a single node links to itself on both sides.
- How high can the tree be? This decides whether recursion is safe.
- Can values repeat? The answer does not change the code, but it changes what "sorted" promises.

**Brute force:** Walk the tree in any order and put all nodes into a list. Sort the list by value, then link each node to its neighbors and close the ring. This takes $O(n \log n)$ time and $O(n)$ extra memory for $n$ nodes. It ignores the order that the tree already holds.

**Optimal approach:** An inorder traversal visits the left subtree, then the node, then the right subtree. In a search tree this order is the sorted order. Each new node therefore belongs directly after the node visited just before it.

1. Keep two references. `first` is the first node visited, and `last` is the most recent one.
2. When you visit a node and `last` exists, set `last.right = node` and `node.left = last`. When `last` is missing, this node is the head, so save it in `first`.
3. Move `last` to the node.
4. After the walk, link `first.left = last` and `last.right = first`.

The walk changes links that it also reads, so its safety needs an argument. The code overwrites `node.left` when it visits the node, and by then the whole left subtree is finished. It overwrites `node.right` only when it visits the next node. The walk has already read the old `node.right` by that time. No tree link is lost before it is used.

The base code uses its own stack in place of recursion. The stack holds the nodes whose left side is still being handled.

**Why it is optimal:** Any solution needs $\Omega(n)$ time. A tree with $n \ge 1$ nodes has $2n$ links, and $n-1$ of them lead to a child, so $n+1$ links are `None`. A finished ring has no `None` link. Every solution must therefore write at least $n+1$ links, and the $O(n)$ walk matches this up to a constant factor. The stack memory is not optimal, because variant 4 needs only a fixed number of variables.

**Complexity:** Let $h$ be the height of the tree in nodes.

| Function | Time | Extra memory |
|---|---|---|
| `tree_to_circular_list` | $O(n)$ | $O(h)$ for the stack |
| `tree_to_circular_list_shallow` | $O(n)$ | $O(h)$ for the call stack, with $h \le 500$ |
| `tree_to_circular_list_frugal` | $O(n)$ | $O(1)$ |

The height is about $\log_2 n$ for a balanced tree and $n$ for a chain.

**Variants:**

- **Recursive version:** The linking step is the same, and the call stack remembers the path. The stated limits allow a chain of 1001 nodes, because 2000 entries can describe one. I ran a plain recursive version in Python 3.14 with the default recursion limit of 1000. It passed at 995 nodes, and it raised `RecursionError` at 1000 and 1001 nodes. The exact limit depends on how many calls are already open. `tree_to_circular_list_shallow` therefore checks the height first and refuses a tree above 500 levels before it changes any link.
- **Iterative version:** This is the base function. The tests run it on chains of 50,000 nodes that lean left, lean right and zigzag.
- **Program version:** `build_tree` reads the entries with a queue of parents. Each parent takes the next two entries. `ring_values` follows `right` exactly m times, because a ring has no `None` at which a loop could stop.
- **Fixed extra memory:** Look at the root of the part that is not linked yet. If it has a left child, rotate the tree to the right, so that the child moves up and the old root becomes its right child. A rotation keeps the inorder order. If it has no left child, it is the smallest remaining node, so link it and continue with its right child. Consider the chain that starts at the current root and follows `right`, together with the nodes already linked. Each rotation adds one node to this group, and no node leaves it. There are at most $n-1$ rotations and exactly $n$ linking steps, so the time is $O(n)$.

**Follow-ups:**

1. **Empty tree:** Return `None` before the step that closes the ring. Without that check, `first` is `None` and `first.left = last` raises an error.
2. **Iterative version:** Push nodes while going left, pop one, link it to `last`, and then go to its right child. Repeat until the stack is empty and there is no current node. The linking step does not change.
3. **No memory that depends on the height:** Use the rotation method above. It suits this task because the tree is destroyed anyway. Morris traversal is another choice with $O(1)$ memory. It stores temporary links in empty `right` fields.
4. **Failure halfway or a second holder of the root:** The structure is part tree and part list during the conversion, so nobody else may read it then. After the conversion, code that still treats the old root as a tree will go around the ring without end. The function should own the tree while it runs, and callers should drop the old root. If the tree must survive, copy the nodes first and accept $O(n)$ memory.
5. **Equal values:** The code never compares values, so it does not change. Equal nodes come out in their left-to-right tree order. The brute force does not promise this, because its order for equal values depends on how the nodes were collected.

**Pitfalls:**

- Forgetting to save the head during the walk forces a second search for it at the end.
- Closing the ring on an empty tree raises an error on `None`.
- Setting only one direction gives a list that looks right when you print it forward. Check `head.right`, `tail.left`, `head.left` and `tail.right`.
- Printing the ring with `while node is not None` never ends. Count the steps, or stop when you are back at the head.
- Returning the old root is wrong unless the root happens to be the smallest node.
- Catching `RecursionError` does not repair the tree, because some links have already changed.

**How to say it in the interview:**

1. "I will reuse the nodes, return the smallest one, and return `None` for an empty tree. Is that right?"
2. "Inorder traversal gives sorted order, so each node only has to be linked to the one visited before it."
3. "I keep `first` for the head and `last` for the latest node. I need `first` at the end to close the ring." The report says that the interviewer liked hearing this before any code.
4. "A node's right link is overwritten only after I have read it, so changing links during the walk is safe."
5. "It takes linear time, and the memory grows with the height. Recursion can fail on a long chain in Python, so I would use my own stack."
6. "I will trace an empty tree, one node, a left chain and a right chain, and I will check the four links at the ends."
