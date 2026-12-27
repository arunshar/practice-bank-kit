# b075 solution: Count target-sum paths in an N-ary tree

**Clarifying questions:** The source already states that a path goes from parent to child and can start and end at any node. I still confirm it in one sentence.

1. Does a path only go down from parent to child, or can it turn? I assume that it only goes down.
2. Can it start and stop at any node? I assume yes, and I count a single node as a path.
3. Can values be zero or negative? I assume yes. This rules out stopping early when a sum passes the target.
4. What should an empty tree return? I assume 0, even when the target is 0.
5. How deep can the tree be? The answer decides whether recursion is safe in Python.

**Brute force:** Start at every node, walk down its whole subtree, and keep the running sum. Each node is visited once for each of its ancestors and once for itself. The time is $O(n \cdot h)$, where $n$ is the number of nodes and $h$ is the number of levels. That is $O(n^2)$ on a chain. The extra space is $O(h)$ for the walk. A version that adds up each candidate path again from its first node is slower still, at up to $O(n \cdot h^2)$.

**Optimal approach:** This is the problem of counting subarrays with sum $k$, applied to every root-to-node branch at once.

Define the prefix sum $P(v)$ as the sum of the values from the root down to $v$. A downward path that ends at $v$ is the branch down to $v$ with its top part cut off. Its sum is $P(v)$ minus the prefix sum just above its start. The path matches when that earlier prefix equals $P(v) - target$.

The search therefore keeps a counter of the prefix sums on the current branch. It does four steps at each node:

1. Compute the prefix sum of the node.
2. Add `live[prefix - target]` to the answer.
3. Add the prefix to the counter, and visit the children.
4. Remove the prefix from the counter when the subtree is finished.

The counter starts with one entry for the empty prefix, `{0: 1}`. That entry lets a path start at the root. The number of children never matters, so the binary code becomes the N-ary code when "left, right" becomes a loop over the children.

This is the short version for the whiteboard:

```python
def path_sum(root, target):
    live = {0: 1}

    def visit(node, above):
        prefix = above + node.val
        found = live.get(prefix - target, 0)
        live[prefix] = live.get(prefix, 0) + 1
        for child in node.children:
            found += visit(child, prefix)
        live[prefix] -= 1
        if live[prefix] == 0:
            del live[prefix]
        return found

    return visit(root, 0) if root else 0
```

The version in `solution.py` follows the same steps with an explicit stack, so depth is not a problem. Each stack frame holds a prefix sum and an iterator over the children that are still waiting.

This is the trace for the example tree with the target 3:

| node | prefix | looks for | matches | paths found | total |
|---|---|---|---|---|---|
| 2 (root) | 2 | -1 | 0 | | 0 |
| 1 | 3 | 0 | 1 | `[2,1]` | 1 |
| 2 (leaf) | 5 | 2 | 1 | `[1,2]` | 2 |
| -1 | 2 | -1 | 0 | | 2 |
| 3 (child of the root) | 5 | 2 | 1 | `[3]` | 3 |
| -2 | 0 | -3 | 0 | | 3 |
| 1 (leaf) | 1 | -2 | 0 | | 3 |
| 3 (last leaf) | 3 | 0 | 2 | `[2,-2,3]`, `[3]` | 5 |

The last row shows why the counter needs counts. The prefix 0 is on that branch twice, once for the empty prefix and once for the node -2.

**Why it is optimal:** Each path has exactly one last node, and it is counted only when the search enters that node. At that moment the counter holds exactly the prefixes above each possible start. So every matching path is counted once.

The time also matches a lower bound. Take any deterministic algorithm that is always correct, and suppose that it answers without reading the value of some node $v$. Consider two inputs that differ only in that value:

- Paths that avoid $v$ add the same number to both answers.
- When $v$ holds the target itself, the single node $v$ is a match, so at least one path through $v$ counts.
- When $v$ holds a large enough number, no path through $v$ matches, because there are only finitely many such paths.

The two answers differ, but the algorithm gives the same output for both. That is a contradiction, so it must read all $n$ values. The time is therefore $\Omega(n)$, and the search takes expected $O(n)$.

**Complexity:** Here $n$ is the number of nodes, $h$ is the number of levels, and $L$ is the total length of the listed paths. The dictionary operations cost $O(1)$ on average, so these bounds are expected times where a dictionary is used.

| Function | Time | Extra space |
|---|---|---|
| `path_sum` (also `count_paths`), `count_paths_binary` | $O(n)$ | $O(h)$ |
| `count_root_to_leaf` | $O(n)$, with no dictionary | $O(n)$ in the worst case for the stack |
| `list_paths` | $O(n + L)$ | $O(h)$ plus the output |
| `count_turning_paths` | $O(n \log n)$ | $O(n)$ |
| `build_tree` | $O(n)$, with no dictionary | $O(n)$ |

The counter stays at $O(h)$ entries because an entry is deleted when its count reaches 0.

**Variants:**

1. **Binary tree:** The search is the same. Only the function that lists the children changes, so both versions share the helper `_count_downward`.
2. **Root to leaf only:** The start is fixed, so no counter is needed. Carry the running sum down and compare it with the target at each leaf. Check that the node is a leaf, because an inner node can also have the right sum.
3. **Return the paths:** Store the depths where each prefix occurs, and not only how many there are. Keep the values of the current branch in a list. A match at depth `d` gives the path `branch[d:]`. The output can be much larger than the tree. A chain of $n$ zeros with the target 0 has $n(n+1)/2$ paths, so ask whether the count is enough.
4. **The path may turn once:** Every such path has one top node $w$, where it turns or starts. The path between $u$ and $v$ has the sum $P(u) + P(v) - 2P(w) + val(w)$.
   - **Counting:** Keep a counter of prefix sums for each finished subtree. At $w$, look for pairs from different child subtrees with $P(u) + P(v) = target + 2P(w) - val(w)$. Also count the pairs in which $w$ is one end, and the path that holds only $w$.
   - **Merging:** Keep the counter of the largest child subtree and merge the smaller ones into it. An entry moves only when its node lies in a smaller subtree. The merged subtree then has at least twice as many nodes, so each node moves at most $\log_2 n$ times. This gives $O(n \log n)$.
   - **Limit of the claim:** I do not claim that $O(n \log n)$ is the best possible time for this variant.
5. **Input builder:** Create all nodes first and link them in a second pass, so a parent may come after its child. Check each index before you use it. Count the nodes that the root can reach, because a cycle beside the root gives every node a valid parent index.

**Follow-ups:**

1. **From the direct method to linear time:** The direct method starts a search at every node, so a node is read once for itself and once for each start above it. That costs $O(n \cdot h)$. The repeated work is the question "how many starts above this node give the target". One lookup answers it for all those starts, if I keep a count of the prefix sums above me. The search then visits each node once, for expected $O(n)$ time.
2. **Why the hash map is restored after each child subtree:** The counter must describe only the branch from the root to the current node. A downward path cannot start in one child subtree and end in a sibling subtree. So I add the prefix before I visit the children, and I remove one copy when the subtree is finished. In the example tree with the target 3, the leaf -1 has the prefix 2. If that entry stays, the root's child 3 looks for the prefix 2 and finds two copies. A version that never removes entries returns 6, and the correct answer is 5.
3. **Why a sliding window is wrong:** A window drops elements from the front when the sum is too large, and it never takes them back. That is only safe when adding later values cannot lower the sum. Negative values break this rule. On the chain `1 -> 2 -> -2` with the target 1, the window drops the 1 when the sum reaches 3, so it misses the path `[1,2,-2]`. Branching is a second problem, because one child may move the window's start forward and the next child needs the old start again.
4. **Testing a middle match:** I use a chain such as `5 -> 1 -> 2 -> 7` with the target 3. The only match is `[1,2]`. Code that only checks paths from the root returns 0, and so does code that only checks paths ending at a leaf.
5. **A tree with 50,000 levels:** The recursive version raises `RecursionError` near 1000 levels with Python's default limit. I would use an explicit stack of child iterators, as `solution.py` does. An iterator lets the code return to a node after each child, so it knows when the subtree is finished. Raising the recursion limit is a weaker fix, because the safe value depends on the platform and the Python version.
6. **All values are positive, so can the hash map be dropped?** Prefix sums now grow strictly along a branch, so each prefix occurs at most once on it. A set is enough, and each node ends at most one matching path. Without a hash map, keep the branch's prefix sums in a list, which is already sorted. A binary search for `prefix - target` costs $O(\log h)$, so the total is $O(n \log h)$. A window with two pointers also becomes correct on one branch here, but restoring its start after each child can repeat the same moves in many subtrees. The search can also skip a subtree in the root-to-leaf variant when the sum is already above the target.
7. **Many targets:** For $q$ distinct targets, keep one counter and do $q$ lookups at each node. This takes $O(n \cdot q)$ time and one pass over the tree. When $q$ is larger than the depth, compute the sum of every downward path once instead. That takes $O(n \cdot h)$ time, and each target is then one lookup in a table of counts. If only the wanted targets are stored in the table, it needs $O(q + h)$ space, where the $h$ is for the current branch.
8. **New leaves over time:** A new leaf only adds paths that end at that leaf. Store a parent pointer in each node, walk from the leaf up to the root, and count the suffix sums that match. This costs $O(h)$ per new leaf, and the old count stays valid. Changing the value of an existing node is harder, because it changes the paths that end anywhere in its subtree.
9. **Fixed-width integers:** The prefix sum can reach $n$ times the largest absolute value, so use a 64-bit type. The expression `prefix - target` can overflow too. The count can reach $n(n+1)/2$, which passes the 32-bit signed limit at 65,536 nodes. Python integers do not overflow.

**Pitfalls:**

- Look up before you insert the current prefix. In the other order, a target of 0 matches an empty path at every node.
- Start the counter with `{0: 1}`. Without it, every path that starts at the root is lost.
- Remove one copy of the prefix on exit. Do not delete the whole key, because an ancestor may have the same prefix.
- Do not stop early when the sum passes the target, because a negative value can bring it back.
- Do not read a `defaultdict` with square brackets for the lookup. Each miss adds a key, and the counter then grows with the whole tree. Use `get`.
- Do not give each child its own copy of the counter. That costs $O(h)$ per copy.
- In the turning variant, count a whole child group before you merge it. Otherwise two ends from the same child are joined at the wrong top node.

**How to say it in the interview:**

1. "I want to confirm the rules first. A path goes down from parent to child, it can start and stop anywhere, one node counts, and values can be negative."
2. "The direct way starts a search at every node. That is $n$ times the depth, so it is quadratic on a chain."
3. "Look at one branch from the root. It is an array, so this is the problem of subarrays with sum $k$. I keep a counter of the prefix sums above me and look up my prefix minus the target."
4. "The tree adds one rule. When I leave a node, I remove its prefix, so a sibling branch never sees it. The number of children does not matter, so binary and N-ary trees use the same code."
5. "I will trace the target 3 on a small tree. The last leaf finds the prefix 0 twice, which shows why I store counts and not a set."
6. "The time is linear on average, and the space is the depth. I would test an empty tree, a target of 0, a chain of zeros and a very deep chain. For the deep chain I would use an explicit stack."

**Source check:** The source shows no example, so there is no source answer to compare with. Its time goal of $O(n)$ matches the approach above. The expected values in question.md are mine. The tests compare every counting function with a separate brute force on random small trees.
