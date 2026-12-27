# g014 solution: Sum of Distances in a Tree

**Clarifying questions:**

- Is the input always a connected tree with exactly `n - 1` edges, or must I validate it?
- Are nodes labeled `0` to `n - 1`, and can edges arrive in either direction?
- In the weighted version, are weights positive integers, and how large can they get?
- What is the largest `n`? The answer decides whether recursion is safe.
- What should `n = 1` return? I will assume `[0]`.
- What integer type does the output need? Sums can exceed 32 bits.

**Brute force:** Run a BFS (unit weights) or a DFS (weighted) from every node and add up the distances it finds. Each traversal costs $O(n)$, so the total time is $O(n^2)$ and the space is $O(n)$. With $n = 200000$, that is about $4 \times 10^{10}$ steps, which is far too slow. State this early and move on within about 10 minutes, because the interviewer rewarded that order.

**Optimal approach:** Root the tree at node 0 and make two passes.

1. **Bottom-up pass:** For each node `u`, compute `size[u]`, the number of nodes in its subtree. Also compute `down[u]`, the sum of distances from `u` to every node in its subtree. For a child `c` joined to `u` by weight `w`, every node in `c`'s subtree is `w` farther from `u` than from `c`. That gives $down[u] = \sum_c \left(down[c] + w_c \cdot size[c]\right)$.
2. **Top-down pass:** The root's answer is `down[0]`. Now move the root from a parent `p` to a child `c` across an edge of weight `w`. The `size[c]` nodes inside `c`'s subtree each get `w` closer. The other `n - size[c]` nodes each get `w` farther. So $ans[c] = ans[p] + w \cdot (n - 2 \cdot size[c])$.

The key insight is that crossing one edge changes every distance by exactly the edge weight, and the edge splits the nodes into two known groups. The unit-weight formula from LC 834 is the special case $w = 1$, which gives $ans[c] = ans[p] + n - 2 \cdot size[c]$.

Both passes use a BFS order instead of recursion. Reversing that order visits children before parents, which is what the bottom-up pass needs. The code is in `solution.py` as `sum_of_distances_weighted`, with `sum_of_distances` as the unit wrapper and `solve_text` for the reported text format.

**Why it is optimal:** The output holds `n` numbers, and the input holds `n - 1` edges. Any correct algorithm must at least read every edge and write every answer, so it needs $\Omega(n)$ time. This solution does a constant amount of work per node and per edge, so it meets that bound.

**Complexity:** Time is $O(n)$. Space is $O(n)$ for the adjacency list, the BFS order, and the `parent`, `size`, `down` and `ans` arrays.

**Variants:**

- **Weighted edges:** The structure stays the same. Only two lines change. The bottom-up pass adds `w * size[c]` instead of `size[c]`, and the top-down pass multiplies `(n - 2 * size[c])` by `w`. Store the weight of each node's parent edge (`pw` in the code) during the BFS so both passes can read it.
- **Text input:** Read `n`, then `n - 1` triples, and print the answers in node order. `solve_text` does this.

**Follow-ups:**

1. **Baseline first:** Say "BFS from every node, $O(n^2)$, too slow for 200000" within the first few minutes. Then point out that answers for neighboring nodes differ by a simple amount. That observation motivates re-rooting.
2. **Re-deriving the weighted transition:** Do not recall the formula, derive it. Pick the edge `(p, c, w)`. Every node lies on exactly one side of it. Nodes on `c`'s side are `w` closer to `c` than to `p`, and nodes on `p`'s side are `w` farther. Count each side and the formula follows.
3. **No recursion:** A recursive DFS on a chain of 200000 nodes goes 200000 frames deep. Python's default limit is 1000, and even C++ or Java can overflow the default stack. Build a BFS order with an explicit queue, use it reversed for the bottom-up pass, and use it forward for the top-down pass. An explicit stack with a post-order flag also works.
4. **Proof of correctness:** First, `down` is correct by induction on subtree height. A leaf has `down = 0`. If every child's `down` is correct, the parent's sum is correct, because each subtree node's distance to the parent is its distance to the child plus `w`. Second, `ans` is correct by induction on depth. The base case is `ans[0] = down[0]`, which covers the whole tree. For the step, assume `ans[p]` is correct. The edge `(p, c)` separates the `size[c]` nodes under `c` from the `n - size[c]` other nodes. For each node `x`, the path from `x` to `c` either goes through `p` or does not. If `x` is under `c`, then $d(x, c) = d(x, p) - w$. Otherwise $d(x, c) = d(x, p) + w$. Adding over all `x` gives the transition exactly.
5. **Integer size:** The largest answer comes from an end of a chain with all weights at $10^9$. That value is $10^9 \cdot \frac{(n-1)n}{2} \approx 2.0 \times 10^{19}$ for $n = 200000$. This exceeds the signed 64-bit maximum of about $9.22 \times 10^{18}$, and it also exceeds the unsigned 64-bit maximum of about $1.84 \times 10^{19}$. So a C++ or Java solution needs a 128-bit type (`__int128` or `BigInteger`), unless the problem guarantees smaller inputs. Python integers handle this with no change. Mention this, because "sums may exceed 32 bits" undersells the risk. The term `n - 2 * size[c]` can be negative, so it must be a signed type.

**Pitfalls:**

- Using the unit formula in the weighted problem. The `w` belongs in both passes.
- Mixing up the sign. A child with a large subtree should have a smaller answer, and `n - 2 * size[c]` is negative in that case.
- Doing the top-down pass in the wrong order. A child's answer needs its parent's final answer, so parents must come first.
- Recursion depth on long chains.
- Integer overflow in fixed-width languages, as described in follow-up 5.
- Forgetting `n = 1`, where there are no edges and the answer is `[0]`.
- Treating the edge list as directed. Add each edge to both endpoints.

**How to say it in the interview:**

1. "I will confirm the input is a valid tree, check the size of `n` and the weights, and note that the sums need wide integers."
2. "The baseline is a BFS or DFS from every node. It is correct and costs $O(n^2)$, which is too slow for 200000 nodes."
3. "Answers for neighbors are related. If I move the root across an edge of weight `w`, the nodes on the child's side get `w` closer and everyone else gets `w` farther."
4. "So I root at 0 and do a bottom-up pass for subtree sizes and subtree distance sums. That gives the root's answer directly."
5. "Then a top-down pass applies `ans[c] = ans[p] + w * (n - 2 * size[c])`. Both passes run over an iterative BFS order, so a long chain cannot overflow the stack."
6. "The total is $O(n)$ time and space, which matches the cost of reading the input. I will test it on the given example, a single node, a star, and a long chain."

**Note on the source examples:** Both reference examples were checked by hand and by the brute force in `test_solution.py`, and both are correct. The weighted page said its format and examples were a reconstruction, so treat the exact text format as a likely shape of the real prompt.
