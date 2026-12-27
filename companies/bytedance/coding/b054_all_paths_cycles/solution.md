# b054: Solution

**Clarifying questions:**

- Do paths run from a given `s` to a given `t`, or between any two nodes?
- What should I return when `s` equals `t`? I would return the single-node path.
- Can the input hold self-loops or repeated edges, and does a self-loop count as a cycle?
- Is a cycle the same cycle when I start it from another node? Is its reverse a different cycle?
- Do you need sorted output, and do you need the whole list in memory?
- How large is $n$? The output can be exponential, so the answer decides whether a full list makes sense.

**Brute force:** Try every ordered selection of distinct nodes, and keep the ones whose neighbors are joined by edges. There are at most $e \cdot n!$ ordered selections of up to $n$ nodes, and each check takes $O(n)$ time. The total is $O(n \cdot n!)$ time, even for a graph with no edges. The tests use this method as the reference on small graphs.

**Optimal approach:** Use depth-first search with backtracking, and enter a node only when it can still lead to an answer. I build it in two steps.

*Step 1, the plain version.* This is the version to write first.

1. For paths, start at `s` and keep the current path in a list and in a set.
2. Step only to nodes that are not in the set. When the search reaches `t`, save a copy of the path.
3. When a call returns, remove its node from the list and the set, so that another path can use the node.
4. For cycles, run one search from each node `root`, and visit only nodes with a larger number. An edge back to `root` closes a cycle.

The key insight for cycles is that a cycle has exactly one smallest node. The search from that node finds the cycle, because all its other nodes are larger. A search from any other node on the cycle cannot find it, because it would need a node below its root. Each cycle therefore appears once, and no set of seen cycles is needed.

*Step 2, the pruned version.* The plain search can waste exponential time in a part of the graph that never reaches the goal. Before each step, search backward from the goal over nodes that are not on the current path. The search enters only the nodes that this backward search found. For a cycle, the goal is `root` itself, and nodes below `root` are left out.

Each node that is found has a route to the goal that avoids the current path. Every step the search takes therefore belongs to at least one answer.

**Order of the output:** The neighbor lists are sorted, so the search tries smaller nodes first and the paths come out in lexicographic order. No path to `t` is the beginning of another one, because `t` appears only at the end. For cycles, the roots go up from 0 to $n-1$. The closing edge to `root` is tried first, because `root` is the smallest allowed node. This matches the list order, where `0 1 0` comes before `0 1 2 0`. No final sort is needed.

**Dry run:** Take Example 1 with `s = 0` and `t = 3`. The neighbor lists are `0: [1, 2]`, `1: [2, 3]` and `2: [0, 3]`.

- From 0 the search goes to 1, then 2. Node 0 is on the path, so the next step is 3, and `0 1 2 3` is saved.
- It backtracks to 1 and steps to 3, which gives `0 1 3`.
- It backtracks to 0, steps to 2 and then to 3, which gives `0 2 3`.
- For cycles with root 0, the route 0, 1, 2 has an edge back to 0, which gives `0 1 2 0`. The route 0, 2 gives `0 2 0`.
- With root 1, the search may use only nodes 2 and 3. No edge leads back to 1, so there are no more cycles.

**Why it is optimal:** Let $L$ be the total number of nodes in the printed lists. Any method must write them, so it needs $\Omega(L)$ time. It must also read all $m$ edges in the worst case. Suppose that `s` and `t` differ, `s` has no outgoing edges, and a method skips one edge. If that edge were $(s, t)$, the answer would change, and the method would miss it. Together this gives $\Omega(m + L)$ time in the worst case.

The pruned method takes time polynomial in the size of the input plus the output. It does not match the lower bound exactly, because each step costs up to $O(n + m)$. A known algorithm by Johnson (1975) lists all $c$ cycles in $O((n + m)(c + 1))$ time. I would name it in the interview, but I would not try to write it from memory.

**Complexity:** Let $L_p$ and $L_c$ be the total number of nodes in the listed paths and in the listed cycles.

| Part | Time | Extra space without the output |
|---|---|---|
| Pruned paths | $O((n + m)(1 + L_p))$ | $O(n + m)$ |
| Pruned cycles | $O((n + m)(n + L_c))$ | $O(n + m)$ |
| Plain paths or cycles | at most $O(n \cdot n!)$, and it can be exponential even when the output is empty | $O(n + m)$ |

Each partial path in the pruned search is the beginning of at least one answer. The number of partial paths is therefore at most $L_p$ or $L_c$, plus one for each start. Each of them runs one backward search in $O(n + m)$ time. The stack holds the untried neighbors of the nodes on the path, and these lists have at most $m$ entries in total.

Sorting the neighbor lists adds $O(m \log n)$ time. The table leaves this term out, because it is small for the stated limits.

The output itself can be huge. In a complete directed graph with 12 nodes, there are 9,864,101 simple paths between two given nodes. The same graph has more than 100 million simple cycles.

**Variants:**

- **Paths between any two nodes:** Start one search from each node, and save every path as soon as it has one edge. Each extension is itself an answer, so there is nothing to prune. A path is saved before its extensions, and this keeps the lexicographic order. The time is $O(n + m)$ plus $O(n)$ for each saved path, because the search scans at most $n$ neighbors and copies at most $n$ nodes. `all_simple_paths` implements it.

**Follow-ups:**

1. **Detecting a cycle:** I use depth-first search with three states: new, active and done. An active node is on the current path. An edge to an active node closes a cycle. An edge to a done node is safe, because everything reachable from it has been checked. Two states are not enough. A plain visited set would call a diamond such as 0 to 1 to 3 and 0 to 2 to 3 a cycle. Keeping only the current path is correct, but it explores a chain of diamonds exponentially often. This takes $O(n + m)$ time, so I would use it when the question is only yes or no. Kahn's algorithm also works, and entry b002 covers it.
2. **Removing rotations:** The smallest-root rule prevents duplicates, so nothing has to be removed. The other choice is to rotate each cycle so that it starts at its smallest node, and to store the result in a set. The nodes of a cycle are distinct, so this rotation is unique. It finds a cycle of length $k$ up to $k$ times and keeps every cycle in memory, so I prefer the root rule. I would not sort the nodes of a cycle to compare cycles, because `0 1 2 0` and `0 2 1 0` would then look the same.
3. **Dead regions:** One backward search from `t` at the beginning removes nodes that can never reach `t`. That is not enough, because the current path can also cut a region off. For example, a region may reach `t` only through a node that the path has already used. The code therefore repeats the backward search at each step. Two tests use a region of 17 fully connected nodes, one for each case. Keeping one global visited set would be wrong, because a node can belong to many paths.
4. **Large output:** I return an iterator that yields one path at a time, so the memory is $O(n + m)$. The caller can stop after the first few results. The pruning helps here too. At most $n$ steps separate two paths, so the wait between them is $O(n(n + m))$ time. For cycles, some roots may have no cycle, and each of those adds one $O(n + m)$ search.
5. **Counting only:** For small $n$, I use dynamic programming over subsets. Let `ways[mask][v]` be the number of simple paths from `s` to `v` that use exactly the nodes in `mask`. Extend each entry by an edge to a node outside `mask`, and never extend from `t`. The answer is the sum of `ways[mask][t]` over all masks. This takes $O(2^n \cdot m)$ time for $m \ge n$, and $O(2^n \cdot n)$ space. For $n = 12$ there are only 4,096 masks. In a graph without cycles, a count in topological order takes $O(n + m)$ time. For general directed graphs the counting problem is known to be #P-complete, so no polynomial method is known.

**Pitfalls:**

- Saving `path` without a copy fails, because the list keeps changing after it is saved.
- Forgetting to remove a node from the set after a call loses every later path through that node.
- Starting a cycle search from each node without the rule on smaller nodes prints each rotation.
- Sorting the printed lines as text puts `0 10` before `0 2`. Compare the numbers.
- The suggested practice code skips self-loops, and the source does not state a rule. Ask, and say which rule you chose.
- A label of -1 silently reads the last entry of a Python list, so the code checks every label.
- The recursive versions go up to $n$ calls deep. Python's default limit is 1000, which is safe for $n \le 12$. The main versions use an explicit stack, and a test runs a ring of 1,500 nodes.

**How to say it in the interview:**

1. "I will confirm the rules first. Paths run from s to t with no repeated node, and a cycle counts once whatever its starting node is. May I ignore self-loops?"
2. "The output can be exponential, so I will use backtracking and measure the time against the output size."
3. "For paths, I run a depth-first search. The set holds only the nodes on the current path, and I remove a node when I go back."
4. "For cycles, I start from each node and visit only larger nodes. Each cycle has one smallest node, so I find it exactly once."
5. "I will trace a small graph with two cycles, and then check no edges, s equal to t, and a two-node cycle."
6. "The plain search can get lost in a part that never reaches t. A backward search from t at each step fixes that, and then every step leads to an answer."
