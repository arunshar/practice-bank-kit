# u018: Minimum triggers to absorb all balls by chain reaction, solution

The three source examples are correct, and the tests check them.

**Clarifying questions:**

- Is the distance Euclidean, or must the balls share a row or a column? Reports disagree, so I ask this first.
- Does a distance of exactly `d` count? The main report says no, and the row and column report says yes.
- Can two balls share a position? I assume yes, and they attract each other.
- Does a long chain still finish within one second? I assume yes.
- How large can the input be? With 1,000 balls, checking every pair is fine.

**Brute force:** Compute the chain that each ball starts. Then try every set of starting balls, from the smallest set upward, until the chains cover all the balls. This follows the wording directly, but it can test $2^n$ sets. The test file uses it on small inputs as an independent check.

**Optimal approach:** Treat each ball as a node, and draw an edge between two balls that attract directly. The key insight is that the order and the choice of triggers do not matter. One trigger absorbs exactly one connected component, whichever ball of that component I pick. The answer is therefore the number of connected components.

1. Start with $n$ groups, one for each ball.
2. Test every pair with `dx*dx + dy*dy < d*d`. There are at most 499,500 pairs for 1,000 balls.
3. When a pair attracts, join the two groups with union-find. A join of two different groups lowers the count by one.
4. Return the count.

**Why it is optimal:** The answer itself is the minimum for two reasons. A trigger never leaves its component, so each component needs at least one trigger. One trigger is also enough, because every ball in a component is reachable from every other ball in it.

The pair scan is a good choice for these limits, but it is not the fastest known method. Any correct algorithm must read every ball. If all the balls it reads share one position, an unread ball could be there too (answer 1) or far away (answer 2). This gives a lower bound of $\Omega(n)$. A Delaunay triangulation contains a Euclidean minimum spanning tree, and that tree is enough to find the components, so $O(n \log n)$ time is possible. I would mention that method and not code it, because 1,000 balls do not need it.

**Complexity:** Here $\alpha$ is the inverse Ackermann function, which is at most 4 for any input that fits in a real computer.

| Function | Time | Extra space |
|---|---|---|
| `min_seconds_to_absorb` | $O(n^2\,\alpha(n))$ | $O(n)$ |
| `min_seconds_to_absorb_second_way` | $O(n^2)$ | $O(n)$ |
| `min_seconds_same_line` | $O(n \log n)$ | $O(n)$ |
| `min_seconds_many_balls` | about $O(n)$ expected when the balls are spread out, $O(n^2)$ at worst | $O(n)$ |

**Variants:**

1. **Same row or column:** Sort the balls by row and then by `x`. Join two neighbors in this order when they share the row and their gap is at most `d`. Then do the same for the columns. Checking neighbors is enough. If two balls in one row are at most `d` apart, every gap between consecutive balls from one to the other is also at most `d`, so the neighbor joins already connect them. This shortcut does not work for the Euclidean rule, because close balls need not share a row or a column.
2. **A second method:** Keep a list of the balls that remain. Take one, count one second, and search outward from it. Each absorbed ball scans the remaining list once and removes the balls it attracts. Every ball does one scan, so the time is $O(n^2)$. The code uses an explicit stack, because recursion could fail on a chain of 1,000 balls in Python.
3. **Many balls:** Put the balls into square cells that are small enough for any two balls in one cell to attract each other. Coordinates are integers, so a cell of side $s$ allows a difference of at most $s - 1$ on each axis. The code picks the largest $s$ with $2(s-1)^2 < d^2$.
   - All balls in one cell join at once, without any distance test.
   - Balls that attract lie at most 2 cells apart on each axis, so each cell looks at 12 others, which is half of the 24 around it.
   - Two cells need only one close pair to join. The code stops at the first one, and it skips cells that are already in the same group.
   - The worst case is still quadratic, because two crowded cells may hold no close pair at all.

**Follow-ups:**

1. **The time bound:** With union by size and path halving, $m$ operations on $n$ items take $O((m + n)\,\alpha(n))$ time in total. That is an amortized bound, so a single lookup can still take $O(\log n)$. The logarithm is easy to show. An item gets one step deeper only when its tree joins a tree that is at least as large, so its own tree at least doubles. That can happen at most $\log_2 n$ times. Path halving makes later lookups cheaper, and Tarjan's analysis turns this into $\alpha(n)$. In this problem the pair scan does at most $n(n-1)/2$ joins, so the total is $O(n^2\,\alpha(n))$.
2. **Integer width and square roots:** Each difference can reach $2 \cdot 10^6$, so the squared distance can reach $8 \cdot 10^{12}$. That overflows 32 bits and fits easily in 64 bits. The cast must happen before the multiplication. A square root in double precision happens to give the right comparison within these limits, but single precision does not, and double precision also fails for much larger values. Comparing squared integers is exact and costs less, so I never take the root.
3. **Balls arrive one at a time:** Add the new ball as its own group, so the count rises by one. Compare it with every earlier ball and join the ones it attracts. Each arrival costs $O(n\,\alpha(n))$. The cell method lowers this when the balls are spread out. Union-find suits this case because groups only merge.
4. **Many values of `d`:** Build the Euclidean minimum spanning tree once, with Prim's algorithm in $O(n^2)$. Sort its $n - 1$ squared edge lengths. For each `d`, the answer is $n$ minus the number of tree edges with squared length below $d^2$. A binary search finds that number in $O(\log n)$.
5. **Each ball has its own reach:** The edges now have a direction. Find the strongly connected components, and count those with no edge coming in from another component. Each of these needs its own trigger, because nothing outside can reach it. Together they reach everything else. Building the edges takes $O(n^2)$, and Tarjan's or Kosaraju's algorithm is linear in the size of the graph.
6. **Which balls to start:** Return one ball from each group, such as the root of each union-find tree. Any ball of the group works.

**Pitfalls:**

- Using `<=` in the Euclidean rule breaks the third source example.
- Using `<` in the row and column rule breaks its boundary, because that rule includes a gap of exactly `d`.
- Lower the count only when the two roots differ. A ring of balls would otherwise lower it too often.
- Compare squared distance with $d^2$. Comparing it with `d` is a common slip.
- In the row and column rule, check that two sorted neighbors really share the row. The last ball of one row is next to the first ball of the following row.
- A grid with cells of side `d` that joins every pair in a cell is wrong, because opposite corners can be too far apart.

**How to say it in the interview:**

1. "I will first confirm the rule. Is it straight-line distance strictly below d, or a shared row or column with a gap up to d?"
2. "One trigger clears one connected component, so the minimum number of seconds is the number of components."
3. "With 1,000 balls there are about half a million pairs, so I can test each pair and join the close ones with union-find."
4. "I compare squared integers. That keeps the case of exactly d correct, and in C++ I would use 64-bit values."
5. "On the first example the count goes 4, 3, 2. Ball 3 never joins, so the answer is 2."
6. "If the rule is the row and column one, I sort each line and join neighbors, which takes n log n time. For far more balls under the Euclidean rule, I would group them into grid cells."
