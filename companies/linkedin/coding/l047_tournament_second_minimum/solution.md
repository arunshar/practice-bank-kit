# l047 solution: Second smallest value in a tournament tree

**Clarifying questions:**

- Does "second smallest" mean the second item in sorted order, or the second distinct value? The source says the second item, so a repeated minimum is the answer. This choice decides whether $O(\log L)$ is reachable.
- Do I compare only leaves? The source says yes, because inner nodes repeat leaf values.
- Are all leaves at the same depth? The source says yes. This makes the height $\log_2 L$.
- What do I return for fewer than two leaves? The source says `-1`, although `-1` is also a legal value.

**Brute force:** Collect every leaf, then sort or keep the two smallest values in one pass. The one-pass version takes $O(L)$ time. It reads all $2L - 1$ nodes and ignores the results that the inner nodes already store.

**Optimal approach:** Follow the winner from the root to its leaf, and keep the smallest value that lost to it.

1. Start at the root. If it is missing or is a leaf, return `-1`.
2. At an inner node, the child with the smaller value is the winner, and the other child is the loser. On a tie, take the left child as the winner.
3. Update the answer with the loser's value.
4. Move to the winner and repeat until you reach a leaf.

The key insight is that every leaf except the champion sits below exactly one loser on this path. A loser's value is the smallest value in its whole subtree. The losers' subtrees together hold all the other leaves, so the smallest loser value is the smallest of all the other leaves. That is the second item in sorted order.

On the source example, the path is 1, 1, 1. The first loser is 3 and the second loser is 4, so the answer is 3.

**Why it is optimal:** Let $h = \log_2 L$ be the height. The path has $h$ losers, and their subtrees do not overlap. Take a tree whose minimum is 0 and whose other leaves are all at least 2. Suppose a method reads no node in one loser's subtree.

- If some other loser holds the answer $v$, set every value in the unread subtree to 1. The true answer changes from $v$ to 1.
- If the unread subtree itself holds the only smallest value, raise all its values. The true answer changes again.

Every ancestor of the unread subtree still holds 0, so the method sees the same data and returns the same result in both trees. It is wrong in one of them. A correct method therefore reads at least one node in each of the $h$ subtrees, which gives $\Omega(\log L)$. The walk reads $2h + 1$ nodes, so it matches this bound up to a constant.

**Complexity:** Let $h$ be the height of the tree and $L$ the number of leaves. In the source's trees, $h = \log_2 L \le 20$.

| Function | Time | Extra space |
| --- | --- | --- |
| `second_minimum` | $O(h)$ | $O(1)$ |
| `second_distinct_minimum` | $O(L)$ in the worst case | $O(h)$ for the stack |
| `two_smallest` | $O(n)$, with at most $n + \lceil \log_2 n \rceil - 2$ comparisons | $O(n)$ |
| `k_smallest` | $O(k h \log(k h))$ for $h \ge 2$ | $O(k h)$ |
| `TournamentTree` | $O(n)$ to build, $O(\log n)$ per call | $O(n)$ |

**Variants:**

1. **Second distinct value:** `second_distinct_minimum` must explore every node that equals the minimum, because a larger value can hide below any of them. It stops at the first node on each branch that is larger than the minimum, since that node already holds the smallest value of its subtree.
2. **Plain list:** `two_smallest` plays the tournament itself. Each player remembers the values it has beaten. Finding the champion takes $n - 1$ comparisons. The champion plays at most $\lceil \log_2 n \rceil$ matches, so choosing the best of its losers takes at most $\lceil \log_2 n \rceil - 1$ more. When a round has an odd number of players, the last one skips that round. A single pass with two variables is simpler and also takes $O(n)$ time, but it can use close to $2n$ comparisons.
3. **The `k` smallest values:** `k_smallest` keeps a heap of subtrees that together hold all the leaves not yet reported. It pops the subtree with the smallest value, reports that value, and walks down to the winning leaf. Each loser on that walk goes into the heap. With $k = 2$ this is the base method.
4. **Changing scores:** `TournamentTree` stores the tree in an array where slot $i$ has the children $2i$ and $2i + 1$. A replacement recomputes only the ancestors of one leaf. This layout works for every $n \ge 1$, not only for powers of two.

**Follow-ups:**

1. **Why only direct opponents matter:** Take any leaf $x$ other than the champion $m$. If $x$ never met $m$, then $x$ lost to some other value $y \le x$, or lost to a chain of such values. The last value in that chain lost to $m$ directly and is at most $x$. So some direct opponent of $m$ is at least as small as every other leaf. The champion plays one match per level, so there are only $h$ opponents.
2. **Repeated values:** The argument uses $\le$ and never needs strict order. If the minimum appears twice, treat one copy as the champion. The other copy is below some loser, so that loser holds the minimum and the method returns it. The choice at a tie does not matter, because both choices return the second item of the same sorted list.
3. **Second distinct value in $O(\log L)$:** This cannot be done in the worst case. Let every leaf be 0, so the correct result is "none". Change any one leaf to 5. Its sibling is still 0, so every inner node stays 0 and only that leaf differs. A method that skips a leaf cannot tell the two trees apart, so it must read all $L$ leaves. When no value repeats, the $O(\log L)$ walk also gives the second distinct value.
4. **Leaves at different depths:** The same code is correct, because the proof never uses equal depth. The time becomes $O(h)$, and $h$ can be as large as $L - 1$ when the tree is one path. The loop uses no recursion, so a deep tree does not hit Python's limit of 1000 calls.
5. **The `-1` result:** Return `None` or an optional type, or raise an error for fewer than two leaves. I would keep `-1` only because the statement fixes it, and I would say that a caller cannot separate it from a real `-1`.
6. **Return the leaf or its position:** Remember the best loser node during the walk. Then go down from that node, and at each step enter the child whose value equals the node's value. This second walk also takes $O(h)$ time. To report a position in a tree with equal depths, build the index one bit per level, with 0 for left and 1 for right.

A stronger claim about variant 2 is also true for distinct values: no comparison method can guarantee fewer than $n + \lceil \log_2 n \rceil - 2$ comparisons.

- Give every value a weight of 1. When two values meet, let the heavier one win and take the loser's weight. When both weights are 0, answer in any consistent way.
- The champion ends with weight $n$. Its weight at most doubles in each match, so it beats at least $\lceil \log_2 n \rceil$ values directly.
- Each of the $n - 1$ other values loses at least once. Each direct opponent of the champion, except the true second value, must also lose to a value other than the champion, or it could still be second.
- Every comparison has one loser, so the total is at least $(n - 1) + (\lceil \log_2 n \rceil - 1)$.

**Pitfalls:**

- Comparing only the root's two children is wrong. In `[1, 2, 3, 4]` the root's children are 1 and 3, but the answer is 2.
- Skipping a loser that equals the minimum solves the distinct version and gives a wrong answer for `[2, 2, 5, 9]`.
- Searching both children whenever they are equal is not needed in the base problem. It turns a tree of equal values into an $O(L)$ search.
- Starting the answer at 0 or `-1` breaks on real values, so use "not set yet" or infinity.
- Testing `if not node.val` treats the value 0 as missing. Test for `None` on the children.
- In the array version, a negative index silently changes an inner slot or the wrong leaf, so `replace` checks the range first.
- In `k_smallest`, two heap entries can tie on value. Python then compares the nodes and raises a `TypeError`, so each entry carries a unique number.

**How to say it in the interview:**

1. "I will confirm the definition first. The second smallest is the second item in sorted order, so a repeated minimum counts. Is that right?"
2. "The simple method reads every leaf in linear time. The inner nodes already store match results, so I should be able to skip most of the tree."
3. "The root is the champion. Any other value lost to the champion directly, or lost to something at least as small that did. So the answer is the best of the champion's direct opponents."
4. "I walk from the root to the champion's leaf. At each level I record the sibling and move to the winner. That is one match per level, so it takes logarithmic time and constant space."
5. "On the example, the opponents are 3 and then 4, so I return 3. I will also trace two equal leaves and a single leaf by hand, because code execution may be off."
6. "If you want the second distinct value, this bound no longer holds. With repeated minimums a larger value can hide below any of them, so the worst case is linear."
