# g015 solution: Expression tree single-leaf mutation

**Clarifying questions:**

- Is XOR always binary, and does NOT always have exactly one child? Which slot holds the NOT child?
- Is the tree guaranteed to be valid, or should I check it and raise an error?
- Do the nodes have parent pointers? If not, may I build a side map during the first pass?
- Are flips temporary (restore after each one) or permanent?
- How deep can the tree be? A very deep tree rules out plain recursion in Python.
- Is the input already a tree, or do I need to parse an expression string?

**Brute force:**

Collect the leaves in left to right order. For each leaf, flip it, evaluate the whole tree again, record the root, and flip it back. With $n$ nodes and $L$ leaves this costs $O(n \cdot L)$ time, which is $O(n^2)$ in the worst case because $L$ can be close to $n/2$. Extra space is $O(n)$ in `flip_results_brute`, because it stores the leaf list and a value for every node. A recursive version that visits the leaves without storing them needs only $O(h)$ extra space beyond the output, where $h$ is the height.

**Optimal approach:**

There are two good answers, and an interviewer will accept either one if you explain it well.

The expected answer caches every subtree value in one postorder pass. It also builds a parent map, because the nodes have no parent pointer. To process a leaf, put its flipped value into a small temporary dictionary called `override`. Then walk up the parent chain and recompute each parent from its children, reading `override` first and the cache second. If a parent's new value equals its cached value, stop. Nothing above it can change, so the root keeps its old value. If the walk reaches the root, the root flipped. Restoring is free, because you just throw `override` away and the cache is never touched.

The optimal answer turns this around and needs only two linear passes. The key fact is about one gate and one changed input:

- An AND output flips exactly when the other input is True.
- An OR output flips exactly when the other input is False.
- An XOR or NOT output always flips.

A leaf flip reaches the root exactly when every edge on its path passes the flip upward. So define $\text{sens}(\text{root}) = \text{True}$ and $\text{sens}(c) = \text{sens}(p) \land \text{pass}(p, c)$ for a child $c$ of parent $p$. One top-down walk computes this for every leaf, using the cached sibling values. The answer for a leaf is $\text{base} \oplus \text{sens}(\text{leaf})$, where base is the original root value.

**Why it is optimal:**

The output has $L$ entries, and you must read every node at least once, because any node can change some answer. So $\Omega(n)$ time is a lower bound. The sensitivity method does one bottom-up pass and one top-down pass, which is $O(n)$, so it meets that bound. The path method costs $O(n + \sum \text{depth})$ in the worst case. That is $O(n \log n)$ on a balanced tree and $O(n^2)$ on a skewed XOR chain, where early stopping never fires.

**Complexity:**

- Sensitivity method: $O(n)$ time and $O(n)$ space for the value cache and the stack.
- Path method with early stop: $O(n)$ to build the cache and parent map, plus $O(\text{path length})$ per leaf. Space is $O(n)$ for the cache and parent map.
- Brute force: $O(n \cdot L)$ time, and $O(n)$ extra space as written in `flip_results_brute`.

**Variants:**

- **No parent pointer:** Build `parent[id(child)] = node` during the first walk. The sensitivity method needs no parent map at all, because it pushes information down. This is a strong point to raise with the interviewer.
- **Expression-shaped input:** Define `Node(op, left, right, value)`, where op is AND, OR, XOR, NOT or LEAF, and NOT uses only `left`. `parse_expression` in solution.py is a stack-based parser that reads tokens and pops a frame on each closing parenthesis. It checks the argument count for each operator. After parsing, the same solvers run unchanged.

**Follow-ups:**

1. **Path recompute only:** Cache subtree values once, then recompute only the leaf-to-root path per flip. This is `flip_results_path`.
2. **Early stop:** When a recomputed parent keeps its cached value, stop and reuse the old root. On an AND with a False sibling, the flip dies right away. This is often a large saving on real trees, but it does not help a chain of XOR or NOT nodes.
3. **Linear total time:** Use the sensitivity pass described above. It is $O(n)$ on any shape, including a skewed chain. This is `flip_results`.
4. **Permanent flips:** Keep the cache as live state. On each flip, update the leaf, walk up, write new values into the cache, and stop when a value is unchanged. This is `DynamicBooleanTree.flip`, and each update is $O(h)$. The sensitivity labels become stale after a permanent flip, so use path updates here. For a skewed tree with many queries, a heavy-light decomposition or a link-cut style structure could bring each update to polylog time, but that is beyond a 45-minute round.
5. **Where to keep temporary state:** Keep the base cache read-only and put new path values in a small `override` dictionary for each leaf. Restoring a leaf means dropping that dictionary. This avoids the bug where you forget to undo cache writes. The record notes that one L4 candidate drifted back to brute force because this choice was unclear, so decide on it out loud before you write code.

**Pitfalls:**

- Forgetting to restore the leaf, or the cached values on the path, before the next leaf. Every later answer is then wrong.
- Treating NOT as binary and reading a missing right child. Store the NOT child in `left` and handle NOT separately.
- Reading the sibling from the wrong slot when the flipped child is the right child.
- Mixing up the gate rules. AND passes a flip when the sibling is True, and OR passes it when the sibling is False.
- Leaf order. A preorder walk that pushes the right child before the left child produces left to right leaves.
- Recursion depth. A chain of thousands of NOT nodes overflows Python's default recursion limit, so the code uses explicit stacks.
- Using the node itself as a dictionary key is fine only if nodes hash by identity. The code keys on `id(node)` to be explicit.
- The empty tree and the single leaf both need their own check.

**How to say it in the interview:**

1. Restate the problem, confirm the operator arities and the missing parent pointer, and give the brute force at $O(n \cdot L)$.
2. Say that a flip only touches the path to the root. Propose one postorder pass that caches values and builds a parent map.
3. State the update-state design before coding: the cache stays read-only and a per-leaf `override` dictionary holds the new path values. Then add the early stop when a parent's value is unchanged.
4. Point out that a skewed XOR chain still costs $O(n^2)$. Then give the gate rules and the top-down sensitivity pass, which is $O(n)$ total.
5. Code the sensitivity version, or the path version if the interviewer prefers, and walk through the example `XOR(OR(F, T), AND(T, NOT(T)))` to get `[T, F, T, F]`.
6. Close with edge cases (empty tree, single leaf, deep chains) and the permanent-flip follow-up.
