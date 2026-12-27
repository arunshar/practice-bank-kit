# g054 solution: Minimum-cost tree disconnection

## Clarifying questions

**Clarifying questions:**

- Is a leaf defined by the original tree? (Yes. A node that loses its children after a cut does not become a new target.)
- What should an empty tree return, and what should a single node return? I propose 0 for empty and infinity (or an error) for a single node, because a node that is both root and leaf cannot be separated from itself.
- Are weights always non-negative? Could they be zero?
- Is the tree strictly binary, or can a node have more children?
- Do you want only the cost, or also the edges to delete?
- How large can the tree be? A chain of $10^5$ nodes would break naive recursion in Python.

## Brute force

**Brute force:** Try every subset of the $n - 1$ edges. For each subset, delete those edges and run a DFS from the root to check whether any original leaf is still reachable. Keep the cheapest subset that works. This takes $O(2^{n} \cdot n)$ time and $O(n)$ space. It is only useful as a test oracle, and the test file uses it that way.

## Optimal approach

**Optimal approach:** Use a post-order tree DP. Let $F(v)$ be the smallest cost to make sure that $v$ cannot reach any original leaf in its own subtree.

- A leaf cannot be separated from itself, so $F(\text{leaf}) = \infty$.
- For an internal node, each child $c$ is handled on its own. Either we delete the edge $(v, c)$ at cost $w(v,c)$, or we keep it and must separate $c$ from its own leaves at cost $F(c)$. So $F(v) = \sum_{c} \min\big(w(v,c),\ F(c)\big)$.

The answer is $F(\text{root})$. The key insight is that the subtrees of different children share no edges and no leaves. So the best choice for one child never affects the best choice for another, and the per-child minimum is safe to sum.

The code in `solution.py` runs the DP with an explicit stack. It first collects nodes in pre-order, then reverses that list so every child is processed before its parent.

## Why it is optimal

**Why it is optimal:** Correctness follows by induction on subtree height. Every valid cut set either contains the edge $(v,c)$ or does not. If it contains the edge, no other edge in that child's subtree is needed, and with non-negative weights adding more edges can only raise the cost. If it does not, the cut set restricted to the child's subtree must already separate $c$ from its leaves, which costs at least $F(c)$. The recurrence takes the minimum of exactly these two cases.

For the running time, any correct algorithm must read every edge weight, because changing one unread weight to a very small value could change the answer. So $\Omega(n)$ time is a lower bound, and the DP matches it.

## Complexity

**Complexity:** Each node and edge is processed once, so time is $O(n)$. The DP values take $O(n)$ space in the iterative version. A recursive version uses $O(h)$ stack space, where $h$ is the height, and $h = n$ on a chain. That is the reason to say "the recursion stack counts" out loud.

## Variants

**Variants:**

- **General (n-ary) tree:** The recurrence is the same, with the sum running over all children. `min_cut_cost_nary` takes `(parent, child, weight)` triples and runs in $O(n)$.
- **Return the cut set:** After computing $F$, walk down from the root. At each child, if $w(v,c) \le F(c)$, record the edge and stop there. Otherwise, descend into $c$. `min_cut_edges` does this, and ties go to cutting the edge so the cut set stays small.
- **Negative weights:** See the first follow-up below. `min_cut_cost_with_negatives` and `min_cut_cost_nary(..., allow_negative=True)` implement it.

## Follow-ups

**Follow-ups:**

1. **Negative weights:** The original recurrence fails. On the chain `A --(-1)--> B --(-1)--> C`, it computes $F(B) = \min(-1, \infty) = -1$ and then $F(A) = \min(-1, -1) = -1$. The true optimum is $-2$, because deleting both edges is allowed and each one lowers the total. The bug is the claim that once we cut an edge we never need anything below it. With negative weights, every negative edge below a cut is free money. The fix adds a second state, $A(v)$, the best optional cost inside the subtree of $v$ once $v$ is already cut off. Only negative edges are worth taking there, so $A(\text{leaf}) = 0$ and $A(v) = \sum_c \big(\min(0, w(v,c)) + A(c)\big)$. Then $F(v) = \sum_c \min\big(w(v,c) + A(c),\ F(c)\big)$ with $F(\text{leaf}) = \infty$. Each edge is counted in exactly one branch, so nothing is double counted. Time stays $O(n)$. The randomized test checks this against brute force on 500 small trees with mixed signs.
2. **Recursion stack:** A recursive DFS uses $O(h)$ extra space. On a chain this is $O(n)$, and Python's default limit of about 1,000 frames fails on a deep tree. The iterative post-order removes that risk, and a test runs a chain of 100,000 nodes.
3. **Test cases without a runner:** Trace these by hand: an empty tree, a single node, a root with one child, a chain, two leaves on the root, a case where cutting low is cheaper than cutting high, a tie, zero weights, and weights near $2^{31} - 1$. The stated bound keeps the true answer inside a 32-bit `int`, but an infinity sentinel added to a weight overflows, and a lifted bound would break the sum, so a 64-bit `long` is the safe choice in Java.
4. **Empty and single node:** Return 0 for an empty tree. For a single node, the problem has no valid answer, so return infinity or raise an error, and say which before coding.

## Pitfalls

**Pitfalls:**

- Treating a node that lost its children as a new leaf. The targets come from the original tree only.
- Using `Integer.MAX_VALUE` as infinity in Java and then adding to it, which overflows. Use a `long` sum and check for the sentinel before adding.
- Treating the root as a leaf when it has exactly one child. A leaf has no children at all.
- Forgetting that the single-node case is impossible, which returns 0 by accident in many codings.
- Keeping the non-negative recurrence after the interviewer allows negative weights.
- Writing a recursive solution for a tree of unknown depth in Python.

## How to say it in the interview

**How to say it in the interview:**

1. "I want to confirm three things: leaves come from the original tree, weights are non-negative, and what I return for an empty tree and a single node."
2. "A brute force tries every edge subset and checks reachability, which is exponential, so I will use a tree DP."
3. "Let F of v be the cheapest way to cut v off from the leaves below it. A leaf gets infinity. For each child I either cut the edge or pay F of the child, and I add up the minimums because children share nothing."
4. "This is one post-order pass, so it is O(n) time. Space is O(h) for recursion, which is O(n) on a chain, so I will write it iteratively."
5. "I will trace a chain, two leaves on the root, and a case where cutting two low edges beats one high edge."
6. "If weights can be negative, my recurrence breaks on a chain of two negative edges. I add a second state for the optional negative cuts below a cut edge, and the pass is still linear."
