# g066 solution: minimum product path (Dijkstra variant)

**Clarifying questions:**

- Are edges directed or undirected? The practice version says directed.
- What range can the weights take? Integers from 1 to 10 is the stated range, and anything below 1 changes the algorithm.
- What should I return when t is unreachable, and when s equals t? The stated answers are -1 and 1.
- Can parallel edges and self-loops appear? Both can.
- Does the caller want the exact product, a value modulo a prime, or an approximation? The product can reach $10^{199}$.
- Do you also want the path itself, or only its cost?

**Brute force:**

Enumerate every simple path from s to t with depth-first search and keep the smallest product. Simple paths are enough because a weight of at least 1 means a repeated vertex can never lower the product. The number of simple paths can be exponential, roughly $O(n!)$ in a dense graph, so this only works for tiny inputs.

A middle option is Bellman-Ford with multiplication as the combine step. It relaxes every edge $n-1$ times, so it costs $O(nm)$ multiplications. That is about 400,000 steps at the stated limits, which is fast enough here but slower than needed.

**Optimal approach:**

Run Dijkstra, but combine costs with multiplication instead of addition. The heap stores pairs (product so far, vertex), and relaxing edge $(u, v, w)$ proposes the cost $\text{best}[u] \cdot w$ for $v$. The source starts at product 1, which is the identity for multiplication in the same way that 0 is the identity for addition.

The key insight is that Dijkstra never needs addition itself. It needs a combine step under which a path's cost never goes down when you extend it. With every $w \ge 1$, the inequality $c \cdot w \ge c$ holds for any $c \ge 1$, so this property holds for products too.

An equivalent view uses logarithms. Minimizing $\prod w_i$ is the same as minimizing $\sum \log w_i$, because $\log$ is increasing. The condition $w \ge 1$ makes every $\log w \ge 0$, which is exactly the nonnegative-weight condition that standard Dijkstra needs. The reference code multiplies exact integers and uses the log view only for the real-valued variant.

**Why it is optimal:**

Correctness follows the standard Dijkstra argument. When a vertex $u$ is popped with cost $c$, every vertex still in the heap has cost at least $c$. Any other path to $u$ must leave the finished set through some unfinished vertex, and extending that path can only multiply by factors of at least 1, so it cannot cost less than $c$.

For running time, any algorithm must read every edge in the worst case, because an unread edge could be the cheap one. That gives an $\Omega(n + m)$ lower bound. Binary-heap Dijkstra is within a log factor of that bound, and it is the accepted optimum for general single-source shortest paths in an interview setting.

**Complexity:**

- **Time:** $O((n + m) \log n)$ heap operations with a binary heap. Each multiplication works on numbers of up to about $n \log_2 10 \approx 660$ bits at the stated limits, so the big-integer cost adds a factor that is small and bounded here.
- **Space:** $O(n + m)$ for the adjacency list, the heap and the best-cost array. Each stored product takes $O(n)$ bits in the worst case.

**Variants:**

1. **Undirected graph:** Add each edge in both directions when you build the adjacency list. Nothing else changes. See `min_product_path_undirected`.
2. **Path output:** Store a parent pointer whenever a relaxation improves a vertex, then walk the pointers back from t and reverse the list. See `min_product_path_with_route`.
3. **Real-valued weights of at least 1:** Run ordinary additive Dijkstra on $\log w$ and return $e^{\text{dist}}$. The answer is approximate, and a very long path can overflow a float, so the code returns infinity in that case. See `min_product_path_log`.
4. **Zero weights allowed:** A zero edge makes any walk through it cost 0, and that breaks the "never decreases" property. Handle it directly. Run one BFS forward from s and one BFS backward from t. If some zero edge $(u, v)$ has $u$ reachable from s and t reachable from $v$, the answer is 0. Otherwise zero edges are useless, so drop them and run the base algorithm. See `min_product_path_with_zeros`.
5. **Answer modulo a prime:** The minimum must be chosen on the true product, because residues do not preserve order. Python compares exact integers, so the code reduces only at the end. In C++ or Java you would compare by the sum of logs and carry the residue alongside each heap entry. Two different products can have log sums that agree to within float error, so a careful answer adds an exact tie-break such as comparing prime-factor exponent vectors. With weights from 1 to 10, every product has the form $2^a 3^b 5^c 7^d$, so four small exponents represent it exactly. See `min_product_path_mod`.

**Follow-ups:**

1. **Why Dijkstra still works:** Dijkstra needs a combine step that is monotone, meaning that extending a path never lowers its cost. Multiplying by $w \ge 1$ is monotone, so the greedy choice of the smallest unfinished cost is always final.
2. **Huge products in fixed-width languages:** You can use a big-integer type such as Java's `BigInteger`. A cheaper option uses the weight range. Every weight from 1 to 10 factors into the primes 2, 3, 5 and 7, so a product is the vector of four exponents. Comparing two products then means comparing $a \log 2 + b \log 3 + c \log 5 + d \log 7$, and exact ties can be broken on the vectors themselves.
3. **Weights strictly between 0 and 1:** Such an edge has $\log w < 0$, which acts like a negative edge. Extending a path can now lower its cost, so Dijkstra can finalize a vertex too early. Use Bellman-Ford on the logs instead. A cycle whose product is below 1 makes the minimum unbounded (it tends to 0), and Bellman-Ford detects that case.
4. **Negative weights:** The sign of the product flips with each negative edge, so the minimum may be a large negative number reached through an odd count of negative edges. The log transform does not apply. One approach tracks the best positive and best negative product per vertex on a DAG, or bounds the hop count. On a general graph, the minimum is unbounded below when an s-to-t walk can repeat a cycle whose absolute product is above 1 and the walk can also end with a negative sign. A cycle with a negative product above 1 in absolute value is the simplest case.
5. **Avoiding big integers:** The log transform turns the problem into ordinary Dijkstra on floats. It runs fast, but it loses exactness. Two products such as 1000 and 1024 are easy to tell apart, but long paths with nearly equal products can tie in floating point. The exponent-vector idea from follow-up 2 restores exactness for this weight range.
6. **Many (s, t) queries:** For many queries from a few sources, cache one Dijkstra run per source, which costs $O(m \log n)$ each. For all pairs on a dense graph with $n \le 200$, run Floyd-Warshall on the log weights (or on exact products) in $O(n^3)$, which is about 8 million steps.

**Pitfalls:**

- Starting the source at 0 instead of 1 makes every product 0. The identity for multiplication is 1.
- Using an infinity sentinel of a fixed size, such as $10^{18}$, silently caps real answers that exceed it. Use `None` or a true infinity.
- Fixed-width overflow in C++ or Java wraps around and produces a small wrong value that Dijkstra then prefers.
- Comparing residues modulo $10^9+7$ to choose the minimum gives wrong answers, because modular reduction does not preserve order.
- Forgetting the s equals t case returns -1 or the cost of a self-loop. The empty path costs 1.
- Assuming fewer edges means a cheaper path is wrong. Three edges of weight 2 cost 8, which beats one edge of weight 9.
- Skipping the stale-entry check after a heap pop rescans edges of vertices that are already final, which makes the code slower on dense graphs.

**How to say it in the interview:**

1. "I will confirm the setup first. The graph is directed, weights are integers from 1 to 10, an unreachable target returns -1, and s equal to t returns 1."
2. "Taking logs turns the product into a sum. Weights of at least 1 give nonnegative logs, so this is ordinary single-source shortest path, and Dijkstra applies."
3. "I will multiply directly instead of using floats, because products never shrink when every weight is at least 1. The source starts at 1, and each relaxation proposes the parent's cost times the edge weight."
4. "Python integers are exact, so values like $10^{199}$ are safe. In Java I would use `BigInteger` or exponent vectors over the primes 2, 3, 5 and 7."
5. "The run time is $O((n+m)\log n)$ heap operations, and the space is $O(n+m)$."
6. "I will test the given example, an unreachable target, s equal to t, parallel edges, and a case where more edges cost less than one heavy edge. If weights could drop below 1, I would switch to Bellman-Ford on logs and check for cycles with product below 1."

**Source example check:**

The record's only example gives 6, and the code returns 6 on it with the path 0, 1, 3. Nothing in the source looked wrong. Examples 2 and 3 in question.md were added for coverage and are labeled that way.
