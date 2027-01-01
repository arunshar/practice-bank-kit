# g055 solution: Nearest common manager for a set of employees

**Clarifying questions:**

- Can a listed employee be the answer if it manages the others? (Assume yes.)
- Can the list contain duplicates or be empty? (Assume duplicates are allowed and the list is non-empty.)
- Is the root always employee 0, or must I find it? (Find it as the node that is nobody's child.)
- Is this one query, or will many target sets arrive for the same tree?
- How deep can the tree get? A chain of $2 \cdot 10^5$ nodes rules out plain recursion in Python.

**Brute force:**

Build parent links, then walk from each target up to the root and record the path. Reverse each path so it starts at the root, and walk all paths together until they disagree. The last shared node is the answer. This costs $O(M \cdot H)$ time and $O(M \cdot H)$ space, which is $O(M \cdot K)$ on a chain. A second brute force folds the classic pair LCA over the list, which costs $O(M \cdot K)$ with a full traversal per pair.

**Optimal approach:**

Do one postorder traversal and let every node report how many distinct targets live in its subtree. A node's count is its children's counts plus one if the node itself is a target. Postorder finishes both children before the parent, so the first node whose count reaches $M$ (the number of distinct targets) is the deepest node that covers all of them. That node is the answer, and the traversal stops there.

This is the set version of the familiar rule "return a node if it is a target or if targets appear on both sides". Counting is cleaner than returning node pointers, because it handles a target that manages other targets and it handles duplicates without special cases. The traversal uses an explicit stack, so a deep chain does not overflow the call stack.

**Why it is optimal:**

For one query on a tree that arrives fresh, any correct algorithm must read the input. An adversary can hide the deciding structure anywhere, for example by placing a target deep inside a subtree the algorithm skipped, so $\Omega(K)$ time is required. The postorder pass is $O(K)$, which matches. For repeated queries the floor is $\Omega(M)$ per query, because every target must be looked at. The preorder index below reaches $O(M)$ per query.

**Complexity:**

- Single query: $O(K)$ time, plus $O(H)$ extra space for the explicit stack and $O(K)$ for the count array. The count array can be dropped by returning counts up the stack. The set of targets still takes $O(M)$ space, and finding the root still uses an $O(K)$ array unless the root is given.
- Preorder plus sparse table: $O(K \log K)$ build time and space, $O(1)$ per pair, $O(M)$ per set.
- Binary lifting: $O(K \log K)$ build time and space, $O(\log K)$ per pair, $O(M \log K)$ per set.

**Variants:**

1. **Pair version:** call the same function with two targets. The usual recursive two-sided rule also works, and it costs $O(K)$ time and $O(H)$ space.
2. **Many queries:** build `LCAIndex` once. Record each node's preorder position `tin`, its depth and its parent. For $u \ne v$ with $tin[u] < tin[v]$, the LCA is the parent of the shallowest node at positions $tin[u]+1$ through $tin[v]$. A sparse table answers "shallowest in a range" in $O(1)$. This is the Euler tour with RMQ idea, with an array of length $K$ instead of $2K-1$.
3. **Very large target sets:** in preorder each subtree is a contiguous block. So the LCA of a set equals the LCA of the two members with the smallest and largest preorder positions. A set query scans the targets once for that min and max and then does one $O(1)$ pair query, so the cost is $O(M)$ with no $\log$ factor. Binary lifting can also fold pairwise and stop calling the pair query once the running answer is the root.
4. **General org chart:** use `lowest_common_manager_from_parents`. Mark the manager chain of the first target. Every other target walks up until it reaches a marked node, and the set answer is the shallowest meeting point. Each walked node remembers its meeting point, so later walks stop early and the total work is $O(K)$. The preorder index and binary lifting also work unchanged on any rooted tree.
5. **K-th manager:** `BinaryLifting.kth_ancestor` first caps $k$ at the employee's depth, because nobody sits above the root. It then jumps by the set bits of $k$ in $O(\log K)$. Without the cap, a $k$ of $2^{\text{levels}}$ or more would lose its high bits and stop below the root.

**Follow-ups:**

- **Preprocessing for large sets or frequent queries:** I would build the preorder index once in $O(K \log K)$. After that a pair query is $O(1)$ and a set query is $O(M)$, because only the earliest and latest preorder positions matter. Binary lifting is an alternative, but it does not save memory. It also uses $O(K \log K)$ space, and it answers a pair in $O(\log K)$. Schieber-Vishkin or the Farach-Colton and Bender method reaches $O(K)$ preprocessing with $O(1)$ queries, but it is rarely worth the code in an interview. If all queries are known in advance, Tarjan's offline LCA with union-find answers them in near-linear total time.
- **Cost of one query:** $O(K)$ time and $O(H)$ stack space with the postorder pass. $H$ is $O(\log K)$ for a balanced tree and $O(K)$ for a chain.
- **Deep trees:** I would replace recursion with an explicit stack of `(node, children_done)` pairs. Raising Python's recursion limit is fragile because the interpreter can still crash on the C stack.

**Pitfalls:**

- Returning the first target found during traversal fails when the targets are not all under it. The count check avoids this.
- Counting duplicates twice makes the count overshoot or never match $M$. Deduplicate with a set first.
- Assuming the root is employee 0 breaks on inputs where it is not. Find the node with no parent.
- Forgetting that a single target is its own answer.
- Off-by-one in the sparse-table query: the range starts at $tin[u]+1$, not $tin[u]$, and the answer is the parent of the shallowest node in that range.
- Recursion depth on a chain of $2 \cdot 10^5$ employees.

**How to say it in the interview:**

1. Restate the problem as the LCA of a set and confirm that a target may be the answer and that duplicates are possible.
2. Mention the brute force of intersecting root paths and its $O(M \cdot H)$ cost.
3. Present the postorder count: each node sums target counts from its children, and the first node to reach $M$ is the answer, in $O(K)$ time.
4. Argue the $\Omega(K)$ lower bound for one query, and note the explicit stack for deep trees.
5. For the follow-up, describe preorder positions with a sparse table, then the min and max preorder trick that makes a set query $O(M)$.
6. Walk the example `[3, 7, 8]` to answer `1`, and test a single target and a target that manages the others.

The source record gave no numeric example, so the examples in question.md are constructed and checked by the tests.
