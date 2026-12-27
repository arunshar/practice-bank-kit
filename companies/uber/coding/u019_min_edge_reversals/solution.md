# u019: Solution

**Clarifying questions:**

1. Must the edges point away from the root or toward it? The two readings give different answers.
2. Do you want one minimum, or the cost of every root?
3. Do the node labels start at 1 or at 0?
4. How large is `n`, and is the input promised to be a tree?

**Brute force:** Fix a root and walk the tree from it. Every edge that the walk crosses against its arrow needs one reversal. Doing this for all $n$ roots costs $O(n^2)$ time. At $n = 10^5$ that is about $10^{10}$ steps, so it times out. The tests use an even slower check that tries every set of reversals, because it does not share any reasoning with the solution.

**Optimal approach:** First, note that the cost of a fixed root is easy to state. Once the root is chosen, every tree edge has exactly one allowed direction. Each edge that points the wrong way must be reversed, and no other edge should be. The cost is therefore the number of wrong edges.

The key insight is that neighboring roots have almost the same cost. Suppose the root moves from $u$ to its neighbor $v$. Every other edge has both of its ends on the same side of the edge $u$–$v$, so its required direction does not change. Only the edge between $u$ and $v$ changes its required direction:

- If the edge is $u \to v$, it was right for $u$ and it is wrong for $v$, so $cost(v) = cost(u) + 1$.
- If the edge is $v \to u$, it was wrong for $u$ and it is right for $v$, so $cost(v) = cost(u) - 1$.

This technique is called re-rooting. The source says that it appears in several Uber assessments and in onsite graph follow-ups. The steps are:

1. Build an undirected neighbor list. Store 0 for a step that follows the arrow and 1 for a step against it.
2. Walk from any node, and add up the stored values. The sum is the cost of that first root.
3. Spread the cost to every other node with the rule above, and return the minimum.

Steps 2 and 3 are usually written as two traversals. The code does both in one walk. It stores $cost(v) - cost(0)$ for each node during the walk, and it adds $cost(0)$ at the end.

**A worked case:** Take the third source example, with edges 2→1, 2→3 and 4→3. Starting at node 1, the walk crosses 2→1 backward, 2→3 forward and 4→3 backward, so $cost(1) = 2$. Moving to 2 gives $2 - 1 = 1$. Moving to 3 gives $1 + 1 = 2$. Moving to 4 gives $2 - 1 = 1$. The minimum is 1, which matches the source.

**Why it is optimal:** Take the path $1 \to 2 \to \dots \to n$, whose answer is 0. Turn around any single edge $i \to i+1$ with $i \ge 2$. Nodes 1 and $i+1$ now both have no incoming edge. A root can reach a node without incoming edges only if it is that node, so the answer is now at least 1. An algorithm that skips one of these $n - 2$ edges cannot tell the two inputs apart. Every correct algorithm therefore needs $\Omega(n)$ time, and this solution uses $O(n)$.

**Complexity:**

| Function | Time | Extra space |
| --- | --- | --- |
| `min_reversals`, `cheapest_roots` | $O(n)$ | $O(n)$ |
| `reversals_from_every_root`, `reversals_toward_every_root` | $O(n)$ | $O(n)$ |
| `min_reorder` | $O(n)$ | $O(n)$ |

**Variants:**

- **Cost of every root:** Return the full list of costs. The base problem already computes it.
- **Fixed root 0, edges toward it:** One walk from city 0 is enough. A road that the walk follows forward points away from 0, so it costs 1. A road crossed backward costs 0. The code uses the shared walk and returns $(n - 1) - cost(0)$, which is the same count. In an interview that asks only for this version, write the direct count.
- **Every root, edges toward it:** For a root $r$, each edge points either away from $r$ or toward $r$. The two costs add up to $n - 1$, so the "toward" cost is $(n - 1) - cost(r)$. The smallest "toward" cost comes from the root with the largest "away" cost.

**Follow-ups:**

1. **Which roots reach the minimum?** Compute all costs and keep the nodes that equal the minimum. Two neighbors always differ by exactly 1, so two cheapest roots are never adjacent.
2. **What if each edge has its own reversal cost $c$?** The set of wrong edges stays the same, so the first root costs the sum of $c$ over its wrong edges. Moving across an edge adds or subtracts that edge's $c$ in place of 1. The time stays $O(n)$.
3. **When is the answer 0?** The answer is 0 exactly when one node has no incoming edge and every other node has exactly one. It is enough to count the nodes without an incoming edge and check that there is exactly one. The other $n - 1$ nodes then share $n - 1$ incoming edges, so each of them has exactly one. Walking backward from any node cannot loop, because a tree has no cycle, so the walk ends at that single node. That node therefore reaches all others. This check needs no neighbor list. It still takes $O(n)$ time.
4. **How do you handle edge flips one at a time?** Suppose the edge $u \to v$ flips to $v \to u$. Removing it splits the tree into two sides. Every root on the side of $u$ had it right and now has it wrong, so its cost rises by 1. Every root on the side of $v$ drops by 1. Number the nodes in depth-first order from a fixed node, so that one side is a contiguous range and the other side is the rest. A segment tree with range add and global minimum then handles each flip in $O(\log n)$, after $O(n)$ setup.
5. **What if the graph is not a tree?** A root now needs only some set of $n - 1$ edges that reaches every node, and the other edges can stay as they are. Give each edge cost 0 in its own direction and add a copy with cost 1 in the reverse direction. The answer for one root is the cheapest directed spanning tree, which the Chu–Liu/Edmonds algorithm finds. To cover all roots at once, add an extra source with an edge of cost $n$ to every node, and subtract $n$ from the result. The high cost makes the best tree use only one of these source edges. If the graph is not connected when directions are ignored, no number of reversals works.

**Pitfalls:**

- Do not mix up the two directions. The introduction on the source page says "every node reaches the root", but its requirements and examples need "the root reaches every node". Test the first example, because the wrong reading gives 0 there.
- Do not get the sign of the update wrong. Check it on two nodes with one edge: the tail costs 0 and the head costs 1.
- Do not use plain recursion in Python. A path of $10^5$ nodes goes far past the default limit of 1000, so the code uses its own stack.
- Do not forget that labels start at 1 in the base problem. A label of 0 would become index $-1$ and silently read the last node.
- Do not start a new walk for every root. It passes the small visible tests and then times out.

**How to say it in the interview:**

1. "I will confirm the direction first. Edges must point away from the root, and I return the minimum over all roots."
2. "For one root, the cost is the number of edges that point the wrong way, because each edge has only one allowed direction."
3. "A walk per root is $O(n^2)$, which is too slow for $10^5$ nodes."
4. "When I move the root across one edge, only that edge changes status. The cost goes up by 1 if I follow the arrow, and down by 1 if I go against it."
5. "So I compute the cost of one root, spread it to all the others, and take the minimum. That is $O(n)$ time and space."
6. "I will use an explicit stack, because a path-shaped tree would break recursion. Then I will trace the third example."
