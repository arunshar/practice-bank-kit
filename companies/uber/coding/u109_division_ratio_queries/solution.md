# u109 solution: Ratio queries from known division equations

**Clarifying questions:**

- Can the equations contradict each other? I assume that they cannot, and variant 4 checks it.
- What is `x / x` when `x` appears in no equation? The source says `-1.0`, because nothing is known about `x`.
- Are all values positive? I assume so. Zero has no inverse, and a negative answer could look like the `-1.0` marker.
- Do all queries arrive in one batch, or one at a time? Do new equations arrive later? These two answers decide whether the simple version is enough.

**Brute force:** Treat each name as a node, and follow every simple path from `x` until one reaches `y`. A simple path is a path that repeats no node. Without a shared visited set, a dense graph has a number of simple paths that grows exponentially with the number of names. This wastes work, because all paths between two names give the same product.

**Optimal approach:** Build a weighted graph. The fact `a / b = v` adds an edge from `a` to `b` with weight $v$ and an edge from `b` to `a` with weight $1/v$. Multiplying weights along a path cancels the middle names:

$$\frac{x}{m} \cdot \frac{m}{y} = \frac{x}{y}$$

So a query asks whether `y` can be reached from `x`, and if so, what the product along any path is. BFS answers both parts while it visits each name at most once.

1. Build the graph once from all equations.
2. If either name is missing from the graph, the answer is `-1.0`. This check comes before the check for equal names, so an unknown `x / x` also gives `-1.0`.
3. If the names are equal, the answer is `1.0`.
4. Otherwise run BFS from `x` and carry the ratio `x / node` with each node. Return it when the node is `y`. Return `-1.0` when the queue is empty.

For the source's example, the edges from `a` to `b` and from `b` to `c` have the weights 2 and 4. The query `a / c` gives $2 \cdot 4 = 8$. The query `c / a` uses the reverse edges and gives $\frac{1}{4} \cdot \frac{1}{2} = 0.125$. The name `e` is unknown, so the third answer is $-1.0$.

Two points explain the choice of search:

- The equations are consistent, so hidden sizes exist that satisfy all of them. The product along any path from `x` to `y` then equals `size(x) / size(y)`. The first path found is as good as any other, and Dijkstra's algorithm would add cost for nothing.
- BFS and DFS have the same worst case here. I pick BFS with a queue, because a recursive DFS would hit Python's default recursion limit of 1000 on a long chain. An iterative DFS is equally good.

**For many queries:** Store the ratio of each name to one fixed root in its connected group. Then `x / y = ratio[x] / ratio[y]` when both names have the same root, and the answer is `-1.0` when the roots differ. Weighted union-find keeps these ratios up to date while equations arrive, and `GrowingEquationService` does this.

**Why it is optimal:** Take equations that form one chain, and ask for the ratio of its two ends. Changing any single value changes the answer, so a correct algorithm must read all $E$ values. It must also write $Q$ answers. That gives a lower bound of $\Omega(E + Q)$ on such inputs. The version with one precomputed ratio per name takes $O(E + Q)$ expected time, so it matches the bound. BFS per query matches it only when the number of queries is bounded by a constant. With the source's limit of 20 equations and 20 queries, every version is fast enough, so I would write BFS first.

**Complexity:** $V$ is the number of names, $E$ the number of equations and $Q$ the number of queries. Every name comes from an equation, so $V \le 2E$. Hash operations count as expected constant time, and names count as short.

| Version | Setup | One query | Extra space |
|---|---|---|---|
| `evaluate_queries`, BFS per query | $O(E)$ | $O(V + E)$ | $O(V + E)$ |
| `GrowingEquationService` | amortized $O(\alpha(V))$ per equation | amortized $O(\alpha(V))$ | $O(V)$ |
| `FixedEquationService` | $O(V + E)$ | $O(1)$ | $O(V)$ after setup |
| `RepeatQueryService`, limit $C$ | $O(E)$ | $O(1)$ on a hit, $O(V + E)$ on a miss | $O(V + E + C)$ |
| `first_contradiction` | none | $O(E \, \alpha(V))$ for the whole list | $O(V + E)$ |

So `evaluate_queries` takes $O(E + Q(V + E))$ in total. Here $\alpha$ is the inverse Ackermann function, which is at most 4 for any input size that fits in a computer.

**Variants:**

1. **Many queries, and equations keep arriving:** Each name stores its ratio to its parent in the union-find tree. `_find` walks to the root, multiplies the ratios, and links each name on the way directly to the root. When `a / b = v` joins two groups, the ratio between the roots is $\frac{A}{B} = \frac{v \cdot (b/B)}{a/A}$, where $A$ and $B$ are the roots of `a` and `b`. The smaller group goes under the larger one.
2. **Fixed equations:** `FixedEquationService` runs one BFS per connected group and stores each name's group number and its ratio to the start name. A query takes two dictionary lookups and one division.
3. **Repeated queries:** `RepeatQueryService` keeps an LRU cache keyed by `(x, y)`. It checks for unknown names before it touches the cache, so junk names cannot push out useful answers. It does save `-1.0` for two known names that are not linked, because that search visits a whole group. Saving one direction and inverting it for the other would halve the entries, at the cost of one more rounding step.
4. **Conflicting equations:** `first_contradiction` adds the equations in order to the service of variant 1. When both names already share a root, it compares the new value with the implied ratio under a relative tolerance.

**Follow-ups:**

1. **Millions of calls per day:**
   - **Size the load first:** One million calls per day is about 12 per second on average, and ten million is about 116. The peak will be higher, so ask for it. The rate itself is modest. The cost of a full search on each call is the problem when the graph is large.
   - **Cache results:** This is a small change, and it works well when a few pairs dominate. It has three weak points. The first request for each pair is still slow, there can be up to $V^2$ pairs, and a corrected equation makes saved answers wrong.
   - **Precompute the ratio to a root:** This is my choice when the equations change rarely. Every query is fast, including the first one, and memory is $O(V)$.
   - **Serve it:** Build the table once, give it a version number, and load a read-only copy on each server. Servers need no coordination for reads, so capacity grows by adding servers. A result cache in front is then rarely useful, since a hit costs about as much as the lookup itself.
   - **Watch it:** Track p99 latency, the share of `-1.0` answers, and the age of the table.
2. **Equations change while queries run:**
   - **Additions:** Weighted union-find handles them directly. A cached `-1.0` may become wrong after an addition, so clear those entries. With consistent equations, a cached ratio stays right.
   - **Corrections and removals:** Union-find does not support deletion. Rebuild the affected group, or rebuild the whole table in the background and swap one reference. Readers then see the old version or the new one, and never a mixture.
   - **Concurrency:** `_find` rewrites parent links even during a query, so `GrowingEquationService` needs a lock. The fixed table is read-only after setup and needs none.
3. **Floating-point trouble on long chains:**
   - **Rounding:** Each multiplication adds a relative error of at most about $1.1 \times 10^{-16}$. The worst-case error therefore grows roughly with the path length. Compare with a tolerance, and never with `==`.
   - **Overflow and underflow:** A long chain of large values can leave the double range. The code raises `OverflowError`, because a silent zero or infinity would produce wrong answers later. Storing a mantissa and an integer exponent for each ratio removes the limit in practice. Sums of logarithms also avoid it but lose some precision. `fractions.Fraction` is exact, but its numbers grow with the chain.
4. **Equations that contradict each other:** Detect the conflict on load with `first_contradiction`, and report the equation. Then ask what the business wants. It could reject the new fact, keep the most trusted source, or fit all facts at once. Taking logarithms turns the last option into a least-squares problem, because $\log a - \log b = \log v$ is linear.

**Pitfalls:**

- Returning `1.0` for `x / x` when `x` was never seen.
- Forgetting the reverse edge, or giving it weight $v$ where $1/v$ is needed.
- Omitting the visited set, which makes the search loop forever on `a - b - a`.
- Comparing only the stored ratios and forgetting the group. Names from two groups then produce a number that means nothing.
- Using `-1.0` to mean "not cached yet". Unlinked pairs are then searched again on every call, so check whether the key is present.
- Updating parent links from the bottom up in union-find, which multiplies by ratios that are not final yet.
- Accepting a string such as `"ab"` as a pair, which Python unpacks into `a` and `b`.

**How to say it in the interview:**

1. "I will confirm three rules first. Values are positive, equations agree with each other, and an unknown name gives -1, even for x over x."
2. "Each equation is a two-way edge, with v in one direction and 1 over v in the other. The product along a path is the ratio of its ends."
3. "I only need to know whether y is reachable, and every path gives the same product. BFS or DFS is enough, and I will use BFS to avoid deep recursion."
4. "I trace your example. The ratio a over c is 2 times 4, which is 8. The ratio c over a is one eighth, and e is unknown."
5. "Then I test an unknown name over itself, a known name over itself, and two separate groups."
6. "Each query costs a full search. For many queries I would store each name's ratio to a root with weighted union-find. A query then finds two roots and divides two numbers."

**Practice:** Write the BFS answer first. Then write the version that keeps a ratio to a root for each name, and run both on the same tests.
