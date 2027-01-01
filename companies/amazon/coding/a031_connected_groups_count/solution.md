# a031: Count connected groups, solution

Only a short summary of this question was available, so the interface and examples are mine. No source example needed a correction.

**Clarifying questions:**

- Are the items labeled `0` to `n - 1`, or do they have names?
- Does an item with no links count as its own group? I assume yes.
- Can links repeat, or join an item to itself? I assume both can happen, and neither changes the count.
- Do links have a direction? I assume no.
- Do all links arrive at once, or do queries come between them? This decides which method I prefer.

**Brute force:** Give each item its own group label. For each link whose two labels differ, scan all $n$ items and rewrite one label to the other. The answer is the number of distinct labels. At most $n - 1$ links cause a rewrite, so the time is $O(n^2 + m)$ for $m$ links, and the space is $O(n)$.

**Optimal approach:** Use union-find, also called a disjoint set.

The key insight is that the count needs only simple bookkeeping. Start with $n$ groups. A link between two different groups joins them, so the count drops by exactly one. A link inside one group changes nothing. The only hard part is to tell quickly whether two items are already together.

Each group is a tree, and its root is the group's name. `_find` walks up to the root. Two items share a group exactly when they have the same root. Two rules keep the trees shallow:

1. **Union by size:** The smaller tree hangs under the larger one. An item's depth grows by one only when its tree at least doubles, so the depth is at most $\log_2 n$.
2. **Path halving:** Each lookup points every second node on its path at its grandparent, so later lookups are shorter.

**Why it is optimal:** Take $n \ge 2$ and an input where every link is `(0, 0)`. The answer is $n$. Suppose a correct algorithm skips one link. That link could have been `(0, 1)`, which makes the answer $n - 1$, and the algorithm could not notice. So any correct deterministic algorithm must read all $m$ links on this input, and the worst case is $\Omega(m)$. Union-find is within the factor $\alpha(n)$ of reading the input, plus $O(n)$ for setup. The setup is avoidable, as follow-up 5 shows. Graph traversal runs in $O(n + m)$ with no $\alpha$ factor, but it stores all the links.

**Complexity:** Here $\alpha$ is the inverse Ackermann function, which is at most 4 for any input size that fits in a real computer.

| Function | Time | Extra space |
|---|---|---|
| `count_groups` | $O(n + m\,\alpha(n))$ | $O(n)$ |
| `group_sizes` | $O(n \log n + m\,\alpha(n))$ | $O(n)$ |
| `closes_cycle` | $O(n + m\,\alpha(n))$ | $O(n + m)$ with the output |
| `count_groups_second_way` | $O(n + m)$ | $O(n + m)$ |
| `link_accounts` | $O(k \log k + T\,\alpha(k))$ | $O(k + T)$ |

In the last row, $k$ is the number of accounts and $T$ is the total number of attribute entries. The bound treats name comparison and hashing as constant time.

**Variants:**

1. **Group sizes:** Store the size at each root and add the two sizes on a join. At the end, read only the roots, so each group appears once. The sort costs $O(n \log n)$. A counting sort would remove the log factor, because sizes are at most $n$.
2. **Links that close a cycle:** If both ends already have the same root, a path between them exists, and the new link closes a cycle. If the roots differ, no path exists, so no cycle can form. The flag is therefore the opposite of "this link joined two groups". The graph has a cycle exactly when some flag is `True`.
3. **A second method:** The related title names DFS. Build neighbor lists, scan the items, and start a traversal from each unvisited item. Each start is one new group. The code uses an explicit stack, because recursion fails on a chain longer than about 1000 items in Python. BFS gives the same count.
4. **Linked accounts:** Remember the first account that owns each attribute, and link every later owner to that first one. This gives one link per entry. Linking every pair of owners would cost quadratic time when many accounts share one attribute.

**Follow-ups:**

1. **Links arrive online:** `GroupTracker` keeps the count, so `group_count` is $O(1)$. The other operations take $O(\alpha(n))$ amortized time, and one operation takes $O(\log n)$ at worst. Running a traversal again for each query would cost $O(n + m)$ every time.
2. **Links can be removed:** Union-find cannot undo a join from the middle of its history. If all operations are known in advance and there are only removals, I process them backward, so each removal becomes an addition. If additions and removals are mixed but known in advance, I use a segment tree over time with a union-find that can roll back. That version uses union by size without path shortening, and it costs $O(\log n)$ for each join in each of $O(\log q)$ time segments, where $q$ is the number of operations. Fully online removal needs a dynamic connectivity structure, and I would name it without coding it in an interview.
3. **Links do not fit on one machine:** If $O(n)$ memory fits, one machine can stream the links from storage, because union-find never keeps them. To go parallel, each worker runs union-find on its shard and outputs only the links that joined two groups. That is at most $n - 1$ links per worker, and it keeps the shard's connectivity. A final step merges these short lists in the same way. If even $O(n)$ memory does not fit, I use repeated rounds of minimum-label propagation in a system such as Spark. The basic version needs a number of rounds that grows with the longest shortest path, so long chains need a method that also shortcuts label pointers.
4. **Directed links:** The question must be made precise first. If direction is ignored, the same code works, and the groups are called weakly connected components. If each item must reach every other item in its group, those are strongly connected components. Tarjan's or Kosaraju's algorithm finds them in $O(n + m)$.
5. **String names or a huge, sparse n:** Map each name to an integer on first sight, or keep the parent table in a dictionary that holds only items with links. The answer is still $n$ minus the number of joins. The cost becomes $O(m\,\alpha(m))$ expected time and $O(m)$ space, so it no longer depends on $n$.

**Pitfalls:**

- The count must drop only when the roots differ. Dropping it for every link is wrong for repeated links and self links.
- Compare and join the roots. Setting `parent[a] = b` on the items themselves breaks the groups.
- The parent of an item is not always its root after the last join. Call the lookup again before you group items by root.
- The size is correct only at a root.
- A label of `-1` silently reads the last item of a Python list, so the code checks the range.
- Remember the isolated items. Counting only the labels that appear in links misses them.
- An account name and an attribute can be the same text. Keep them in separate tables.

**How to say it in the interview:**

1. "I will confirm that links are undirected, that an item alone is a group, and that repeated links are allowed."
2. "Relabeling everything on each join works, but it costs quadratic time."
3. "I start with n groups. Each link that joins two different groups lowers the count by one, so I only need a fast same-group check."
4. "Union-find gives me that check. I use union by size and path halving, which makes each operation almost constant."
5. "I will trace six items with links 0-1, 1-2 and 3-4. The count goes 6, 5, 4, 3. A new link 0-2 finds the same root for both ends, so the count stays at 3."
6. "If all links are given at once, DFS is also linear. I prefer union-find because it handles new links, gives sizes, and flags the link that closes a cycle."
