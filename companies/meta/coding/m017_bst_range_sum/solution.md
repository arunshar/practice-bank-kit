# m017 solution: range sums in a search tree

**Clarifying questions:**

- Are both ends of the range inclusive? The source says yes.
- Are the values distinct, and can they be negative? The source says distinct, from 0 to $10^5$.
- Is the tree balanced? The source does not promise it, so I plan for a chain of 20,000 nodes.
- What should I return when nothing is in range? I use 0 for the sum and `None` for the average.
- Will you ask one range or many ranges on the same tree? The answer decides whether preprocessing is worth it.

**Brute force:** Visit every node, test `low <= val <= high`, and add the matches. This takes $O(n)$ time for $n$ nodes and $O(h)$ stack space for a tree of height $h$. It ignores the order of the tree.

**Optimal approach:** Each node's value tells you whether one of its subtrees can be skipped.

- If `val < low`, everything in the left subtree is even smaller. Only the right subtree can hold matches.
- If `val > high`, everything in the right subtree is even larger. Only the left subtree can hold matches.
- Otherwise the node counts, and both subtrees may hold matches.

An out-of-range node does not end the search, because one of its subtrees may still reach into the range. The code keeps the nodes still to visit on an explicit stack. The recursive form is shorter and is fine on a whiteboard, but a chain of 20,000 nodes breaks Python's default recursion limit of 1000.

**Why it is optimal:** Let $m$ be the number of in-range nodes, and let $h$ be the height counted in nodes.

*Upper bound.* Take a visited node with a value below `low`. At each of its ancestors, the walk to this node made the same turn as a search for the gap just below `low`. That search goes left when `val >= low` and right when `val < low`. So all visited nodes below `low` lie on one root-to-leaf path. The same argument puts all visited nodes above `high` on a second path. The function therefore visits at most $m + 2h$ nodes.

*Lower bound.* Suppose an algorithm skips the value of an in-range node with value $v > 0$, in a tree whose values are at least 2 apart. Raising that value to $v + 1$ keeps the tree valid. The correct sum then changes, because it either grows by 1 or loses $v$. The algorithm cannot notice, so it must read all $m$ in-range values. Now take a range with `low > 0` that falls in a gap between values, so the answer is 0. Look at the search path for that gap. If the algorithm never touches some node on the path, it has seen nothing below that node either. That unseen subtree could hold the value `low`, which would make the answer nonzero. So the algorithm must touch the whole path, and for some gaps in a suitable tree that path has $h$ nodes. The worst-case cost over ranges is therefore $\Omega(m + h)$, which matches the upper bound.

**Complexity:**

| Operation | Time | Extra space |
|---|---|---|
| `range_sum`, `range_average` | $O(m + h)$, which is $O(n)$ at worst | $O(h)$ |
| `FixedTreeRanges` construction | $O(n)$ | $O(n)$ |
| `FixedTreeRanges` query | $O(\log n)$ | $O(1)$ |

The source quotes $O(\log n + m)$ on average. That bound needs $h = O(\log n)$, which holds for a balanced tree. For a chain, $h = n$ and the bound becomes $O(n)$, so say "height" first and "log n if balanced" second.

**Variants:**

1. **Average:** Run the same walk and keep a sum and a count together. Divide once at the end. Do not average the averages of the two subtrees, because the subtrees can hold different numbers of matches. Return `None` when the count is 0.
2. **Many ranges on a fixed tree:** An in-order walk lists the values in sorted order. Build `prefix`, where `prefix[i]` is the sum of the `i` smallest values. For a query, `start` is the number of values below `low`, and `stop` is the number of values at or below `high`. Two binary searches find them. The sum is `prefix[stop] - prefix[start]`, the count is `stop - start`, and the average is their quotient.

**Follow-ups:**

1. **How does the order reduce the work?** Each out-of-range node removes one whole subtree. The visited out-of-range nodes lie on at most two root-to-leaf paths, so the time is $O(m + h)$. A wide range still costs $O(n)$, because every match must be read.
2. **How do you speed up many queries?** Use the sorted list with prefix sums. With $q$ queries the total is $O(n + q \log n)$, compared with $O(q(m + h))$ for separate walks. For a single narrow query, the direct walk is better because it does not read the whole tree. Values here are at most $10^5$, so a table of running sums indexed by value also works. It answers each query in $O(1)$ and costs about $10^5$ entries.
3. **Product of the last K values (m077):** The source suggests a circular buffer with a running product that is rebuilt around zeros. For a fixed K, I would store the last K values, the product of the nonzero ones, and the number of zeros. When a value leaves the window, I divide it out if it is nonzero, or I lower the zero count. The answer is 0 while the zero count is positive. Each update uses $O(1)$ arithmetic operations and never needs a rebuild. The division is exact for integers, but rounding errors build up for floats. If K arrives with each query, I would keep prefix products since the last zero and divide two of them.
4. **What if the tree changes between queries?** The sorted list costs $O(n)$ per change. Keep a self-balancing search tree in which each node also stores the count and the sum of its subtree. Define $F(x)$ as the sum of the values at or below $x$, which one walk down the tree computes. The answer is $F(high) - F(low - 1)$ for integers. Queries and updates both take $O(\log n)$, and rotations must refresh the stored sums. If the possible values are known in advance, a Fenwick tree over them is simpler.
5. **What about equal values?** Ask where duplicates go. The walk in `range_sum` skips left only when `val < low` and skips right only when `val > high`. Duplicates on either side of an in-range node are therefore still found. `FixedTreeRanges` would need its check relaxed from strictly increasing to non-decreasing, and its two binary searches would still be right.
6. **Can you use constant extra space?** Morris traversal does it by temporarily pointing empty right links at the next node in order. It changes the tree while it runs, so it is unsafe when other threads read the tree. I would mention it and keep the stack.

**Pitfalls:**

- Returning 0 at an out-of-range node loses matches deeper down. In the tree 1 → 20 → 10 with the range 5 to 12, both upper nodes are out of range and 10 still counts.
- Swapping the two skip rules is easy to do under pressure. Say the rule aloud: a value that is too small sends you right.
- A range that ends exactly on a value must include it. Use `bisect_left` for `low` and `bisect_right` for `high`.
- A reversed range can make `stop` smaller than `start`, and the prefix difference then becomes negative. The code clamps it to an empty slice.
- Testing `if not total` to detect an empty range is wrong, because the value 0 is allowed. Test the count.
- In a language with fixed-size integers, check the total. With distinct values up to $10^5$ and 20,000 nodes, the largest sum is 1,800,010,000. That fits in a signed 32-bit integer, but looser limits would need 64 bits.

**How to say it in the interview:**

1. "Both ends are inclusive and values are distinct. I will return 0 for an empty range. Is the tree balanced?"
2. "Checking every node takes linear time. The search order lets me skip a subtree whenever a node is out of range."
3. "If the value is below low, I go right only. If it is above high, I go left only. Otherwise I add it and go both ways."
4. "I will trace the example with 7 to 15. I add 10, go left to 5, which is too small, so I go right to 7 and add it. Then I add 15, and 18 is too large. The total is 32."
5. "The time is the number of matches plus the height, and the space is the height. I use a stack because a chain could be 20,000 deep."
6. "For the average, I carry a count and agree on the empty case. For many queries, I flatten the tree once, build prefix sums, and answer each query with two binary searches."
