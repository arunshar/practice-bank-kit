# q025 solution: Closest value in a binary search tree

**Clarifying questions:**

- What should I return on a tie? The source does not say. I return the smaller value.
- Is the target a real number, and can it lie outside the range of the tree? I assume yes to both.
- Can the tree be empty, and is it balanced? I raise an error for an empty tree, and I do not assume balance.
- The report calls this a variant, so I would ask whether anything differs from the standard problem.
- Is this one query or many queries on the same tree?

**Brute force:** Visit all $n$ nodes and keep the value with the smallest distance. This takes $O(n)$ time and $O(h)$ space for the stack, where $h$ is the height of the tree. It ignores the order that the tree already gives.

**Optimal approach:** Walk down from the root once and keep the two neighbors of the target.

1. Set `lower` and `upper` to nothing.
2. If the node equals the target, return it. No other value can have distance 0.
3. If the node is below the target, store it in `lower` and go right.
4. If the node is above the target, store it in `upper` and go left.
5. When the walk leaves the tree, return the closer of `lower` and `upper`. The smaller value wins a tie.

The key insight is that only two values can win: the largest value at or below the target, and the smallest value above it. Every other value lies behind one of these two, so it is farther away.

One walk finds both. Suppose that a node is below the target. Everything in its left subtree is smaller than the node, so none of it can be a better lower neighbor. Those values cannot be the upper neighbor either, because they are below the target. The walk can therefore skip the left subtree. Each new lower value comes from the right subtree of the previous one, so it is larger, and the last one stored is the best. The other side is the mirror image.

The last comparison has a simple exact form. For $a < b$ on the two sides of the target $t$, the value $a$ wins exactly when $t$ is at or below the midpoint, which means $a + b \ge 2t$. Equality is the tie, and $a$ wins it.

A shorter version keeps one variable, `best`, and updates it at each node of the same walk. It is also correct when its comparison includes the tie rule. I keep two neighbors because the tie rule is then checked in one place.

**Why it is optimal:** Suppose that the target equals the value of a deepest node. The answer is that node. Code that starts at the root must follow $h$ links to reach it, so the worst case is $\Omega(h)$ for every tree shape. The walk reads at most $h + 1$ nodes, so it matches this bound.

**Complexity:** Here $h$ counts the links on the longest path from the root.

| Function | Time | Extra space |
| --- | --- | --- |
| `closest_value` | $O(h + 1)$ | $O(1)$ |
| `closest_values_tied` | $O(h + 1)$ | $O(1)$ |
| `closest_k_values` | $O(h + k)$ | $O(h)$ for the stacks, plus $O(k)$ for the answer |
| `RepeatedClosest` | $O(n)$ once, then $O(\log n)$ per query | $O(n)$ |
| `build_tree` | $O(n)$ | $O(n)$ |

For a balanced tree, $h$ is $O(\log n)$. For a tree that is one path, $h = n - 1$.

**Variants:**

1. **Report every winner:** Find the same two neighbors. Return both when $a + b = 2t$, and return the closer one otherwise. There are never more than two winners, because one distance fits at most one value on each side.
2. **The `k` nearest values:** Keep the nodes of the walk on two stacks.
   - Nodes at or below the target go on `below`, and the others go on `above`. The two tops are the two neighbors of the target.
   - Take the closer top $k$ times. After taking a node from `below`, push its left child and then keep going right. The `above` stack uses the mirror image.
   - Values from `below` arrive in descending order. Reverse them and add the values from `above`, so no sort is needed.
   - The first walk pushes at most $h + 1$ nodes. Each later push stays on a stack or is popped by one of the $k$ steps. Each stack holds nodes from one path, so at most $2(h + 1)$ nodes are left over. The total is $O(h + k)$.
3. **Many queries on one tree:** `RepeatedClosest` stores the sorted values once. Each query uses binary search to find where the target would go, and the two neighbors sit on either side of that place. If the tree is already balanced, the plain walk is just as fast in big-O terms, and it needs no copy.
4. **Tree from a list:** `build_tree` keeps a queue of nodes that still need children. Each node takes the next two entries, and a missing node never enters the queue.

**Follow-ups:**

1. **Do you have to visit every node?** "No. I read one node per level, so at most $h + 1$ nodes. At each node, the search order rules out one whole subtree." A test counts the nodes read on a full tree of $2^{14} - 1$ nodes and accepts at most 14.
2. **What if the tree is not balanced?** The answer stays correct, and the cost is still set by the height. The height can reach $n - 1$, so the worst case is $O(n)$. If I own the tree, I would use a self-balancing tree. If many queries arrive on a fixed tree, I would store the sorted values once.
3. **What if the larger value should win a tie?** Only the last comparison changes. The value $a$ then wins only when $a + b > 2t$. The walk stays the same.
4. **What about repeated values?** The walk still works when the sorted order is non-decreasing. If the target equals a repeated value, the walk stops at the first copy it meets. Otherwise all copies of one value lie on the same side of the target, so the two neighbors do not change.
5. **How do you compare distances safely?** Subtraction can round. With the values $-10^9$ and $10^9$ and the target $10^{-9}$, both computed distances round to $10^9$. A rounded test sees a tie and picks $-10^9$, but $10^9$ is closer. My test compares $a + b$ with $2t$. Python adds integers exactly, doubling a double in this range is exact, and Python compares an integer with a float exactly. In C++ or Java, I would add in 64-bit integers, because $a + b$ can reach $2 \cdot 10^9$. That still fits in a signed 32-bit integer, but only barely.
6. **What about changes from other threads?** A rotation or a delete can move a node while I walk, so I can miss the true neighbor. The simplest fix is a read-write lock held for the whole query, which is short. With many readers, I would copy the changed path on each write, so each query reads one fixed version.

**Pitfalls:**

- **Last node only:** The answer can be any node on the path. In the third example, the walk ends at 7, but the root 10 is closer to 9.
- **Greedy stop:** The distance can grow and then shrink along the path. For the tree `[10, 5, 20, 1, 7]` and the target 8, the walk meets 10, 5 and 7, and the distances are 2, 3 and 1. Code that stops when the distance grows returns 10, but the answer is 7.
- **Tie rule:** With one `best` variable, a strict comparison alone keeps the value that was met first. That value may be the larger one. Test both tree shapes for the values 1 and 3 with the target 2.
- **Missing side:** When the target is outside the range of the tree, one neighbor does not exist. Compare with `None`, because the test `if not lower` also treats the value 0 as missing.
- **Recursion:** A recursive walk fails in Python on a path of $10^4$ nodes, because the default recursion limit is 1000. The loop has no such limit.
- **Bad targets:** Every comparison with `nan` is false, so the walk would return a value without any warning. The code raises `ValueError`.

**How to say it in the interview:**

1. "I will confirm the tie rule, whether the tree can be empty, and whether it is balanced."
2. "Scanning every node takes $O(n)$ time. The search order lets me do better."
3. "Only the nearest value below the target and the nearest value above it can win. One walk from the root finds both, because each step rules out one subtree."
4. "I will write it as a loop. It takes $O(h)$ time and $O(1)$ extra space, which is $O(\log n)$ time on a balanced tree."
5. "I will trace `[10, 5, 20, 1, 7]` with the target 9. The upper neighbor is 10, and the lower neighbor goes from 5 to 7. The value 10 is 1 away and 7 is 2 away, so I return 10."
6. "I would test an exact match, a tie, a target on each side of the range, a single node and a long path. If you want the `k` nearest values, I would keep the path on two stacks and move outward."
