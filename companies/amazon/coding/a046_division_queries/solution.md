# a046: Evaluate division queries under heavy volume (solution)

**Clarifying questions:**

- Can the equations contradict each other? I assume that they cannot, and variant 4 checks it.
- What is `x / x` when `x` appears in no equation? I return `-1.0`, because nothing is known about `x`.
- Are all values positive? I assume so. Zero has no inverse, and a negative answer could look like the `-1.0` marker.
- Do all queries arrive in one batch, or one at a time? Do the equations change after loading? These two answers decide the high-volume design.

**Brute force:** Treat each name as a node, and follow every simple path from `x` until one reaches `y`. A simple path is a path that repeats no node. Without a shared visited set, a dense graph has a number of simple paths that grows exponentially with the number of names. This wastes work, because all paths between two names give the same product.

**Optimal approach:** Build a weighted graph. The fact `a / b = v` adds an edge from `a` to `b` with weight $v$ and an edge from `b` to `a` with weight $1/v$. Multiplying weights along a path cancels the middle names:

$$\frac{x}{m} \cdot \frac{m}{y} = \frac{x}{y}$$

So a query asks whether `y` can be reached from `x`, and if so, what the product along any path is. BFS answers both parts while it visits each name at most once.

The report expects you to explain the traversal before you code. This is the argument:

- The question is about reachability, and both BFS and DFS decide reachability in linear time.
- The equations are consistent, so hidden sizes exist that satisfy all of them. The product along any path from `x` to `y` then equals `size(x) / size(y)`. The first path found is as good as any other, and Dijkstra's algorithm would add cost for nothing.
- BFS and DFS have the same worst case here. I pick BFS with a queue because a recursive DFS would hit Python's default recursion limit of 1000 on a long chain. An iterative DFS is equally good.

For high volume, note that one traversal can serve every query. Pick a root in each connected component and store `ratio[name] = name / root` with a component id. Then `x / y = ratio[x] / ratio[y]` when the ids match. That takes two dictionary lookups and one division. `FixedEquationService` does this.

**Why it is optimal:** Take equations that form one chain, and ask for the ratio of its two ends. Changing any single value changes the answer, so a correct algorithm must read all $E$ values. It must also write $Q$ answers. That gives a lower bound of $\Omega(E + Q)$ on such inputs. The precomputed version takes $O(E + Q)$ expected time, so it matches the bound. BFS per query matches it only when the number of queries is bounded by a constant.

**Complexity:** $V$ is the number of names, $E$ the number of equations and $Q$ the number of queries. Every name comes from an equation, so $V \le 2E$. Hash operations count as expected constant time, and names count as short.

| Version | Setup | One query | Extra space |
|---|---|---|---|
| BFS per query | $O(E)$ | $O(V + E)$ | $O(V + E)$ |
| Saved answers, limit $C$ | $O(E)$ | $O(1)$ on a hit, $O(V + E)$ on a miss | $O(V + E + C)$ |
| Ratio to a root | $O(V + E)$ | $O(1)$ | $O(V)$ after setup |
| Growing equations | none | amortized $O(\alpha(V))$ | $O(V)$ |

Here $\alpha$ is the inverse Ackermann function, which is at most 4 for any input size that fits in a computer.

**Variants:**

1. **Repeated queries:** `RepeatQueryService` keeps an LRU cache keyed by `(x, y)`. It checks for unknown names before it touches the cache, so junk names cannot push out useful answers. It does save `-1.0` for two known names that are not linked, because that search visits a whole component. Saving one direction and inverting it for the other would halve the entries, at the cost of one more rounding step.
2. **Fixed equations:** `FixedEquationService` runs one BFS per component and stores each name's ratio to the root.
3. **Growing equations:** `GrowingEquationService` uses union-find with weights. Each name stores its ratio to its parent. When `a / b = v` joins two sets, the ratio between the roots is $\frac{A}{B} = \frac{v \cdot (b/B)}{a/A}$, where $A$ and $B$ are the roots of `a` and `b`. The smaller set goes under the larger one, and `_find` shortens paths with a loop.
4. **Conflicting equations:** `first_contradiction` adds the equations in order. When both names already share a root, it compares the new value with the implied ratio under a relative tolerance.

**Follow-ups:**

1. **Heavy query volume:** The report says that the interviewer pointed toward caching, so start there and then improve on it.
   - **Size the load first:** One million calls per day is about 12 per second on average, and ten million is about 116. The peak will be higher, so ask for it. The rate itself is modest. The cost of a full search on each call is the problem.
   - **Cache results:** This is a small change, and it works well when a few pairs dominate. It has three weak points. The first request for each pair is still slow, there can be up to $V^2$ pairs, and any change to the equations can make entries stale.
   - **Precompute the ratio to a root:** This is my choice when the equations change rarely. Every query is fast, including the first one, and memory is $O(V)$.
   - **Serve it:** Build the table once, give it a version number, and load a read-only copy on each server. Servers need no coordination for reads, so capacity grows by adding servers. A result cache in front is then rarely useful, since a hit costs about as much as the lookup itself.
   - **Watch it:** Track p99 latency, the share of `-1.0` answers, and the age of the table.
2. **Equations change while queries run:**
   - **Additions:** Weighted union-find handles them directly. A cached `-1.0` may become wrong after an addition, so clear those entries. With consistent equations, a cached ratio stays right.
   - **Corrections and removals:** Union-find does not support deletion. Rebuild the affected component, or rebuild the whole table in the background and swap one reference. Readers then see the old version or the new one, and never a mixture.
   - **Concurrency:** `_find` rewrites parent links even during a query, so `GrowingEquationService` needs a lock. The fixed table is read-only after setup and needs none.
3. **Floating-point trouble on long chains:**
   - **Rounding:** Each multiplication adds a relative error of at most about $1.1 \times 10^{-16}$. The error therefore grows roughly with the path length. Compare with a tolerance, and never with `==`.
   - **Overflow and underflow:** A long chain of large values can leave the double range. The code raises `OverflowError`, because a silent zero or infinity would produce wrong answers later. Storing a mantissa and an integer exponent for each ratio removes the limit in practice. Sums of logarithms also avoid it but lose some precision. `fractions.Fraction` is exact, but its numbers grow with the chain.
4. **Equations that contradict each other:** Detect the conflict on load with `first_contradiction`, and report the equation. Then ask what the business wants. It could reject the new fact, keep the most trusted source, or fit all facts at once. Taking logarithms turns the last option into a least-squares problem, because $\log a - \log b = \log v$ is linear.

**Pitfalls:**

- Returning `1.0` for `x / x` when `x` was never seen.
- Forgetting the reverse edge, or giving it weight $v$ where $1/v$ is needed.
- Omitting the visited set, which makes the search loop forever on `a - b - a`.
- Comparing only the stored ratios and forgetting the component id. Names from two components then produce a number that means nothing.
- Using `-1.0` to mean "not cached yet". Unlinked pairs are then searched again on every call, so check whether the key is present.
- Updating parent links from the bottom up in union-find, which multiplies by ratios that are not final yet.
- Accepting a string such as `"ab"` as a pair, which Python unpacks into `a` and `b`.

**How to say it in the interview:**

1. "I will confirm three rules first. Values are positive, equations agree with each other, and an unknown name gives -1, even for x over x."
2. "Each equation is a two-way edge, with v in one direction and 1 over v in the other. The product along a path is the ratio of its ends."
3. "I only need to know whether y is reachable, and every path gives the same product. BFS or DFS is enough, and I will use BFS to avoid deep recursion."
4. "Now I will code the graph and the search, then trace one chain, one unknown name, x over x and two separate groups."
5. "Each query costs a full traversal. For millions of calls I could cache pairs, but the first call for each pair stays slow and the cache can grow with the square of the names."
6. "So I would precompute each name's ratio to a root. A query becomes two lookups and a division. If equations keep arriving, I would switch to weighted union-find."
