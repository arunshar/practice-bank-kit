# g011 solution: file system total size

**Clarifying questions:**

- Is the structure a strict tree, or can hard links share a node or create a cycle? If it is a strict tree, I skip the visited set, because extra cycle handling there looks like over-engineering.
- Does a directory have any size of its own, or only the sum of its contents? I assume 0.
- How deep can the tree get? A chain of $2 \cdot 10^5$ directories needs an iterative walk.
- Can sizes be large? The total can pass $2^{31}$, so Java or C++ code needs a 64-bit sum.
- In the entity form, what should happen for an unknown target id? I raise an error.
- For the validity follow-up, which rules count as "valid"? I ask before coding, because the reporter could not recall them.

**Brute force:** For every directory, scan the full entity list to find its children, then recurse. Each lookup costs $O(N)$, so the walk costs $O(N^2)$ time. Repeated queries on an uncached tree cost $O(N)$ each, so $Q$ queries cost $O(QN)$.

**Optimal approach:** Walk the tree once and add up file sizes. A directory's total is the sum of its children's totals, so a post-order DFS computes it directly. Because addition does not depend on order, the iterative version only needs a stack. It pops a node, adds the size if the node is a file, and pushes the children if it is a directory. For the entity form, first build a hash map from id to entity, so each child lookup is $O(1)$, and then walk from the target id. For hard links, keep a visited set keyed on node identity, and skip any node already seen.

**Why it is optimal:** Any correct answer must read the size of every file under the target. Changing one unread file would change the true total without changing the output, so $\Omega(k)$ work is required for a subtree of $k$ nodes. The DFS touches each node and edge once, which matches that bound.

**Complexity:** The walk takes $O(N)$ time for $N$ nodes. The recursive version uses $O(h)$ space, where $h$ is the depth. The explicit stack can hold $O(N)$ pending children in a wide tree, even when $h$ is 1. The entity map adds $O(N)$ space. The cycle-safe version adds an $O(N)$ visited set.

**Variants:**

- **Cycle-safe walk:** Add a visited set keyed on `id(node)` or the entity id. A node already in the set is skipped, so a shared file counts once and a cycle terminates. Cost stays $O(N + E)$.
- **Entity-by-ID query:** Parse the lines into `id -> (kind, size, children)`. Start the stack at the target id. A file target returns its own size immediately. The code is `entity_total` in `solution.py`.
- **Record form:** The walk is the same. It reads `class`, `size` and `contains` from a dict, as in `total_size_records`.
- **Iterative traversal:** `total_size_iterative` uses an explicit list as a stack. It handles the 200,000-deep chain in the tests, which the recursive version would not.

**Follow-ups:**

- **Complexity:** The answer is $O(N)$ time. Extra space is $O(h)$ for recursion, with $h$ up to $N$ for a chain, and up to $O(N)$ for the explicit stack.
- **Cache for repeated queries:** Run one post-order pass that stores the total of every directory in a map. After that, each query is an $O(1)$ lookup. The one-time pass is $O(N)$, so $Q$ queries cost $O(N + Q)$ in total. Do not build the cache by calling `add_file` for each file, because each call walks up to the root and a deep tree then costs $O(N^2)$.
- **Cache under updates:** Store a parent pointer on every node. When a file of size $s$ is added, walk up from its parent and add $s$ to each ancestor's total. When a file is resized, propagate the difference. When a file or subtree is removed, subtract its cached total from every ancestor. Each file update costs $O(h)$, and no query ever sees a stale value. Removing a subtree of $s$ nodes costs $O(h + s)$, because its stored nodes are deleted too. This is better than marking ancestors dirty and recomputing lazily, because a lazy recompute can still cost $O(N)$ on the next query. `CachedFileSystem` implements the delta version. In a very deep and update-heavy tree, an Euler tour plus a Fenwick tree gives $O(\log N)$ updates and queries, which is a good extra to mention.
- **Validity check:** Confirm the rules first. My version checks unique ids, known kinds, a correct child count, non-negative file sizes, children that exist, at most one parent per entity, and exactly one root. It then walks from that root and requires every entity to be reached. With single parents and one root, an entity that is not reached must lie on a detached cycle, so this one walk also catches cycles. All of it runs in $O(N)$. The code is `validate_file_system`.

**Pitfalls:**

- Recursion on a deep chain raises `RecursionError` in Python and can overflow the stack in other languages.
- A 32-bit sum overflows, because $2 \cdot 10^5$ files of size $10^9$ total $2 \cdot 10^{14}$.
- An empty directory must return 0, and a file target must return its own size.
- A visited set keyed on value equality would merge two different files that happen to have the same size. Key on identity or id.
- In the cache, forgetting to subtract a removed subtree from its ancestors leaves stale totals.
- A cycle with no root and a detached cycle beside a valid tree are different failure cases, and both must be caught.

**How to say it in the interview:**

1. I restate the task, ask whether the input is a strict tree, and confirm that directories have no size of their own.
2. I explain that a directory's total is the sum of its children's totals, so one DFS in $O(N)$ answers the question.
3. I write the recursive version first, then the explicit-stack version, and I explain that the stack version survives deep trees.
4. For the entity form, I build a hash map from id to entity and start the walk at the target.
5. For repeated queries, I store totals on directories, and for updates I propagate size changes up the parent chain in $O(h)$.
6. I test on the 65 and 37 examples, then an empty directory, a single file, and a deep chain.

**Reference examples:** Both examples in the record check out. The tree example sums to $10 + 20 + 5 + 30 = 65$, and the entity example sums to $10 + 20 + 7 = 37$.
