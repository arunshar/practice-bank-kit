# f065: Solution

The source gives only a title and keywords, so the first minute of this round should go to the edit rule. The answer below uses the rule in `question.md`: one edit adds or removes one leaf, and kept nodes do not move.

**Clarifying questions:**

- Does perfect mean that every inner node has two children and all leaves share one depth? A complete tree is a weaker condition, so say the definition aloud.
- Is an empty tree perfect?
- What is one edit? It could be one added node, one removed node, or a whole subtree.
- Do kept nodes stay in their positions, or may I move them for free?
- Do you want only the number, or also the final tree?
- How deep can the tree be? A deep chain breaks a recursive solution in Python.

**Brute force:** Number the positions like a heap, so the children of $p$ are $2p$ and $2p+1$. For each possible number of levels $h$ up to the height $H$, compare the set of used positions with the full set $\{1, \dots, 2^h - 1\}$. The cost is the number of positions that are in exactly one of the two sets. This builds sets of size up to $2^H - 1$, so a chain makes it exponential in $n$.

**Optimal approach:** Both parts need only the number of nodes on each level. Call it $w_d$ for depth $d$, where the root has depth 0.

- **Part 1:** Level $d$ has room for $2^d$ nodes. The tree is perfect exactly when every nonempty level is full. The code goes level by level and stops at the first level that is not full.
- **Part 2:** The final tree is fixed once you choose its number of levels $h$. Every level above the cut must be filled, which costs $2^d - w_d$ additions. Every level below the cut must be deleted, which costs $w_d$ removals.
- **Key insight:** Each level makes its own choice between filling and deleting. Filling is cheaper exactly when the level is more than half full. A level has at most twice as many nodes as the level above it, so the filled share $w_d / 2^d$ never grows as you go down. The levels worth keeping are therefore the top ones, and the scan can cut at the first level that is at most half full.

The last example has 1, 2, 3 and 1 nodes on its levels, so the shares are 1, 1, 3/4 and 1/8. The first three levels stay with one addition, and the last level goes with one removal. The answer is 2.

**Why it is optimal:** The proof has three steps.

1. **Lower bound for one target:** Compare the used positions with the positions of the target tree. One edit changes one position, so it reduces the number of differing positions by at most one. At least $\sum_{d<h} (2^d - w_d) + \sum_{d \ge h} w_d$ edits are needed for $h$ levels.
2. **The bound is reached:** Remove the extra nodes from the deepest level upward, and then add the missing nodes from the top downward. Each step touches a leaf, so each step is a legal edit.
3. **Best target:** Each level contributes at least $\min(2^d - w_d, w_d)$ to any target. The cut above reaches this minimum on every level at once, because $w_{d+1} \le 2 w_d$ makes the share non-increasing. Levels below the last nonempty one have $w_d = 0$, so filling them only adds cost.

The time is also optimal for the exact count. Any algorithm must look at every node of a perfect tree, because an unseen node could have a child below it that changes the answer.

**Complexity:** Both parts take $O(n)$ time. The memory is $O(W)$, where $W$ is the widest level, and $W$ can be about $n/2$. The perfect check stops early on a level that is not full.

**Variants:**

1. **Only additions:** All levels must stay, so the answer is $2^H - 1 - n$. This number is huge for a chain. Python handles it, but in Java or C++ you must ask about overflow.
2. **Only removals:** Keep the full levels at the top, and remove everything from the first level that is not full.
3. **Different prices:** With prices $a$ for adding and $r$ for removing, keep level $d$ while $a(2^d - w_d) < r w_d$. This says that the filled share is above $a/(a+r)$. The share never grows with depth, so one cut is still optimal.
4. **Nodes may move:** The shape no longer matters. The answer is the distance from $n$ to the nearest number of the form $2^k - 1$.
5. **Build the result:** Walk the old and the new tree together, level by level. The last kept level is more than half full, so the new tree has fewer than $2n$ nodes and the build takes $O(n)$ time.

**Follow-ups:**

1. **Less memory for the check:** Walk down the left children from the root to get the expected number of levels $L$. Then run a depth-first search with an explicit stack. Every node above level $L$ needs two children, and every node on level $L$ needs none. Stop at the first violation. The stack holds $O(H)$ entries, which is $O(\log n)$ when the tree is perfect. Visiting the right child first helps on a long left spine whose right children are all leaves. The first right leaf is above level $L$, so the search stops at once. If nodes have parent pointers, a walk that remembers only the previous node, the current node and the depth needs $O(1)$ extra space.
2. **A tree that changes:** Store $w_d$ for each level, the total $n$ and the height $H$. Adding or removing a leaf at a known depth changes one counter, so an update takes $O(1)$ time. The tree is perfect exactly when $n = 2^H - 1$. A minimum-edit query scans only the levels that it keeps, plus one. There are $O(\log n)$ of them, because the last kept level has more than $2^{h-2}$ nodes. The removals are $n$ minus the nodes on the kept levels. With several threads, one lock around the counters keeps an update and a query consistent.
3. **Splitting the work:** Level counts add up. Give each worker a subtree and the depth of its root, let it return its list of counts, and add the lists position by position. Then one machine runs the same cut. The answer needs only the top $\lfloor \log_2 n \rfloor + 1$ counts and the total $n$, so the messages can stay short.
4. **Any subtree may become the final tree:** For each node $v$ and each number of levels $h$, let $K_v(h)$ be the number of nodes in the top $h$ levels below and including $v$. The cost is $n + 2^h - 1 - 2K_v(h)$. The children give $K_v(h) = 1 + K_l(h-1) + K_r(h-1)$, where a missing child counts as 0. Only $O(\log n)$ values of $h$ can win for each node, so a bottom-up pass takes $O(n \log n)$ time. A new parent above the root would be another edit type, so ask about it.
5. **One edit removes a whole subtree:** Ask first whether the final tree may be empty. If it may, one edit removes everything, so the answer is 0 for a perfect tree and 1 for any other tree. The question is only interesting when the root must stay. Then, for $h \ge 1$ levels, the cost becomes $\sum_{d<h}(2^d - w_d) + w_h$, because each node on level $h$ is the top of one removed subtree. The deeper levels are free. The simple half-full cut no longer applies, so compute this formula for every $h$ from 1 to $H$ and take the smallest value. It still takes $O(n)$ time, plus the big-number work for a very deep tree. You can stop once the additions alone reach the best cost so far, because the additions never shrink as $h$ grows.

**Pitfalls:**

- Checking only that each node has zero or two children is not enough. The tree with levels 1, 2, 2 passes that test when both lowest nodes share a parent, but its leaves have different depths.
- Checking only that $n$ has the form $2^k - 1$ is not enough. A chain of three nodes has that size.
- Do not try only the current height and one level less. In a tree with levels 1, 2, 1, 1 the best cut is two levels above the bottom.
- An exactly half-full level is a tie. State the rule, and compare with a strict inequality to get fewer levels.
- Test `node is None`, and never test the value of a node, because a value of 0 is a real node.
- Recursion fails on a chain with more than about 1,000 nodes in Python. The level loop has no such limit.

**How to say it in the interview:**

1. "I will first confirm the definition: all inner nodes have two children, and all leaves have the same depth. I will treat an empty tree as perfect unless you prefer otherwise."
2. "For the check, level $d$ must hold $2^d$ nodes. I go level by level and stop at the first level that is not full."
3. "For the follow-up, I assume that one edit adds or removes one leaf and that nodes do not move. Is that the rule you want?"
4. "The final tree depends only on its number of levels. Each level is either filled or deleted, and filling wins when the level is more than half full."
5. "The filled share cannot grow with depth, so I cut at the first level that is at most half full. That is one pass and $O(n)$ time."
6. "I will run it on an empty tree, one node, a node with one child, and a tree that needs both an addition and a removal."
