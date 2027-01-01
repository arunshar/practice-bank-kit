# u041 solution: Best currency conversion rate

**Clarifying questions:**

- Does a record also allow the reverse exchange at `1 / rate`? The source says that records are directed, so I assume that it does not.
- Can a rate be above 1? It can, and this decides which algorithm is safe.
- What should I return when a loop of exchanges makes money? I return `INF` when the loop can be used on the way to the target.
- What should I return when source equals target, or when the target cannot be reached? I return 1 and `-1`.
- Do you want only the rate, or also the chain of exchanges?

**Brute force:**

Use depth-first search to list every simple path from source to target, and keep the largest product. Then list every simple loop and check whether one with a product above 1 can be used. A dense graph has a number of simple paths that grows like $(V-2)!$, so this works only for a handful of currencies. The tests use this method with exact fractions as the reference.

**Optimal approach:**

Treat each currency as a node and each record as a directed edge. The logarithm turns a product into a sum, and it keeps the order of positive numbers. So the largest product of rates is the smallest sum of $-\log(\text{rate})$, which is a shortest path problem.

The key insight is that a rate above 1 gives a negative edge cost. A gaining loop has a product above 1, so its total cost is negative. This is the exact situation that Bellman-Ford handles, including the detection of negative loops.

1. Give each currency an integer id, and run a breadth-first search from the source. If the target is not reached, return `-1`.
2. Run a second search from the target on reversed edges. Keep only the edges whose start is reachable from the source and whose end can reach the target.
3. Set the source cost to 0 and all others to infinity. Scan all kept edges again and again, and lower a cost whenever an edge offers a better one.
4. If a scan changes nothing, the costs are final, and the answer is $e^{-\text{cost}[\text{target}]}$.
5. If the parent pointers form a loop after a scan, return `INF`.

Step 2 simplifies the `INF` rule. Every loop that survives the filter is reachable from the source and can reach the target, so any gaining loop that is found settles the answer.

The write-up in the source uses a simpler check, and it is also correct. It runs $V-1$ scans, does one more scan, and returns `INF` if an edge still improves and its end can reach the target. That form is shorter to write on a whiteboard. The version here usually stops earlier when a gaining loop exists. A gaining loop of 20,000 records is found in the tests without 20,000 scans.

**Why it is optimal:**

*The answer is correct.* Suppose no gaining loop is usable. Removing a loop from a chain never lowers its product, so some best chain is a simple path with at most $V-1$ edges. After $k$ scans, each cost is at most the cost of the best chain with $k$ edges, apart from the small tolerance. So $V-1$ scans are enough.

*The loop check is correct.* A node that changes in scan $k$ has a parent that changed in scan $k-1$ or later. Its chain of parents therefore has at least $k$ edges, unless the chain runs into a loop. A chain without a loop has at most $V-1$ edges, so a change in scan $V$ forces a loop. The other direction also holds. A loop in the parent pointers can close only when its total cost is negative, so it is a gaining loop.

*About the running time.* Every method must read all records in the worst case, which gives an $\Omega(E)$ lower bound. I do not claim that $O(VE)$ is the best possible. Research algorithms with better worst-case bounds for negative edge costs exist, but they are far too long for an interview. Bellman-Ford is the standard expected answer.

**Complexity:**

- **Time:** $O(V + E)$ for the two searches, $O(E \log E)$ for sorting the edges, and $O(VE)$ in the worst case for the scans. The scans stop early when nothing changes.
- **Space:** $O(V + E)$.
- **Measured behavior:** On one laptop, 20,000 random records over 5,000 currencies took about 0.03 seconds. A hand-made bad case with 10,000 currencies and about 20,000 records took about 20 seconds of processor time in Python. If that case matters, split the graph into strongly connected components and process them in topological order. Then only the edges inside a component need repeated scans.

**Variants:**

1. **Show the trades:** Store the parent of each node when its cost drops, then walk back from the target. There is no loop in the parents at that point, so the walk ends at the source. See `best_route`.
2. **Every rate is at most 1:** All costs are now at least 0, so Dijkstra is safe and takes $O((V + E) \log E)$. No loop can gain, so `INF` never occurs. See `best_rate_all_losses`.
3. **Limited number of exchanges:** Keep the best cost for each currency after at most $j$ exchanges, and build round $j$ only from round $j-1$. Updating in place would let one round use two exchanges. This costs $O(k(V + E))$ for a limit of $k$, and a gaining loop is harmless because the number of uses is limited. See `best_rate_limited`.
4. **Records work both ways:** Add the reversed record with rate `1 / rate` and run the base solution. Two different quotes for the same pair now form a gaining loop. The answer becomes `INF` when that pair is connected to both the source and the target. If all records agree with each other, every path gives the same rate, and one graph search is enough. That special case is the public problem Evaluate Division. See `best_rate_two_way`.
5. **Find a money machine:** Start every node at cost 0 and not only the source. This has the same effect as an extra node with a free edge to every currency, so loops in all parts of the graph are found. See `find_gain_loop`.

**Follow-ups:**

1. **Dijkstra or Bellman-Ford:** The candidate in the report named both algorithms. Dijkstra fixes the cost of a node when the node leaves the heap, and this is right only when no edge cost is negative. A rate above 1 breaks that rule. In example 2, A to B at 0.9 has cost 0.105, and A to C at 0.5 has cost 0.693. Dijkstra finishes B first and answers 0.9, but the best rate is 0.5 x 3.0 = 1.5. Use Dijkstra when all rates are at most 1, and Bellman-Ford otherwise.
2. **Floating-point errors:** Each logarithm and each addition carries a tiny error. Without a tolerance, a break-even loop can look like a gain and produce a false `INF`. The code accepts an improvement only when it is above $10^{-12} + 10^{-15} \cdot |\text{cost}|$ in log space. The second part is needed because the rounding error of a sum grows with its size. With the fixed part alone, a break-even loop reached after a huge running amount, near $e^{10000}$, can give a false `INF`. The cost is that a loop of $L$ exchanges with a log gain below about $L \cdot 10^{-12}$ may be missed, and the answer can be off by a relative error of about $10^{-12}$ per exchange. A system that needs exact decisions should store decimal rates as exact fractions and check each candidate loop with them.
3. **Many queries:** For many targets from one source, run the scans once on all edges that the source can reach. Then mark every node that a gaining loop can reach as `INF`. For all pairs on a small graph, Floyd-Warshall takes $O(V^3)$. For a large sparse graph without gaining loops, use Johnson's method. It runs Bellman-Ford once to compute node potentials that make all costs nonnegative, and then it runs Dijkstra per source.
4. **Rates update every second:** Batch the updates and recompute on a snapshot, so each answer uses one consistent set of rates. Cache answers per snapshot version. If one rate rises, only chains that use this edge can improve, so scanning can start from its end node. A lower rate on an edge of the best route is harder, because the old costs may be too good, and a fresh run is the simple safe choice.
5. **Realistic exchanges:** A percentage fee multiplies the rate by a factor such as 0.999, so it fits the same model. A flat fee per trade makes the result depend on the amount, so the logarithm no longer turns the task into a fixed-cost shortest path. Limited amounts at each price turn the problem into a flow problem with gains on the edges, and they also remove the infinite result.

**Pitfalls:**

- Using Dijkstra without asking whether a rate can be above 1 gives wrong answers with no error.
- Returning `INF` for any gaining loop is wrong. The loop must be reachable from the source, and it must also reach the target.
- Forgetting the minus sign in $-\log(\text{rate})$ finds the worst rate.
- Comparing costs without a tolerance can report a false gain on a loop such as `r` and `1 / r`.
- Starting the source at 0 in product space makes every product 0. The start is 1 in product space and 0 in log space.
- Assuming that the direct record is best fails on the source example.
- Skipping the early stop makes every run take $V-1$ scans.

**How to say it in the interview:**

1. "Each currency is a node, and each record is a directed edge. I want the path with the largest product of rates."
2. "I take the negative log of each rate. The product becomes a sum, and the largest product becomes the shortest path."
3. "Can a rate be above 1? If it can, some costs are negative, so Dijkstra is unsafe and I will use Bellman-Ford. If all rates are at most 1, Dijkstra is faster."
4. "A loop with a product above 1 has negative total cost. I will agree with you on what to return, and I will check that the loop is reachable from the source and can reach the target."
5. "I scan all edges until nothing changes, for $O(VE)$ time and $O(V + E)$ space. A small tolerance protects against rounding errors."
6. "I will test the given example, a one-way pair, source equal to target, a break-even loop, and a gaining loop that cannot reach the target."

**Source example check:** The code prints `0.720000` for the source example, which matches the source.
