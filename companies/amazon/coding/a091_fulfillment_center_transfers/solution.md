# a091 solution: Fulfillment centers that can transfer inventory

The source gives only a short summary and tags the question as a graph and shortest-path problem. The details below are my own work. Let $n$ be the number of centers, $m$ the number of routes and $K$ the hop limit.

**Clarifying questions:**

1. Is the hop limit inclusive?
2. Can goods pass through a center that has no stock?
3. Should the destination be left out even when it has stock?
4. Does every route count the same, or do routes have costs?
5. Can the network be disconnected, and can routes repeat?
6. What output order do you want?

**Brute force:** Run one breadth-first search (BFS) from each stocked center and stop when it reaches the destination or passes $K$ hops. Each search takes $O(n + m)$ time, so the total is $O(n(n + m))$ time and $O(n + m)$ space.

**Optimal approach:** Run one BFS from the destination.

The key insight is that every route works in both directions. The shortest path from a center to the destination therefore has the same length as the shortest path back. One search that starts at the destination gives the hop count of every center.

1. Build a list of neighbors for each center from the routes.
2. Put the destination in a queue with hop count 0.
3. Pop a center. If its hop count is $K$, stop the search, because every center left in the queue is also $K$ hops away.
4. Otherwise give each new neighbor the popped hop count plus 1, and push it. Do this whether or not the neighbor has stock.
5. Keep the reached centers that are not the destination and have positive stock. Sort them.

In Example 1, the search gives center 1 and center 4 a hop count of 1. It gives center 2 a hop count of 2 and then stops. Center 1 is empty, so the answer is `[2, 4]`.

BFS is correct here because the queue holds centers in order of hop count. The first time the search reaches a center, it has used a shortest path.

**Why it is optimal:** Every correct deterministic algorithm needs $\Omega(n + m)$ time in the worst case, when $m \ge n - 1$ and $n \ge 3$. Two input families show this.

- **Routes:** Let every route be a copy of `(0, 2)`, with destination 0, $K = 1$ and stock at center 1. Center 1 is not in the answer. If the algorithm skips one route, that route could be `(0, 1)`, and center 1 would then belong in the answer. The algorithm must read all $m$ routes.
- **Inventory:** Let all other centers connect directly to the destination, and let every stock be 0. The answer is empty. If the algorithm skips one center's stock, that stock could be positive. The algorithm must read $n - 1$ stock values.

The search itself matches this bound. My code also sorts the answer.

**Complexity:** Building the lists and searching takes $O(n + m)$ time, because each center is queued at most once and each route is looked at a constant number of times. Sorting $r$ results adds $O(r \log r)$. A scan of the centers from 0 to $n - 1$ would give the same order in $O(n)$, which keeps the whole method at $O(n + m)$. The space is $O(n + m)$. The hop limit cuts the search short, but the code still reads every route once.

**Variants:**

1. **Report the hop counts:** The search already has the counts. Sort the pairs by hop count and then by center number. The time is $O(n + m + r \log r)$.
2. **One-way routes:** Goods travel toward the destination, but the search starts there. It must therefore follow each route backward. For a route `(a, b)`, store `a` in the list of `b` only. The time does not change.
3. **Routes with costs:** The path with the fewest hops may not be the cheapest, so BFS no longer works. Run Dijkstra's algorithm from the destination and drop any path that costs more than the limit. It needs costs of at least 0. The heap holds at most $2m + 1$ entries, so the time is $O(n + m \log m)$, plus the sort of the answer.
4. **Plan the shipment:** Take stock from the nearest eligible center first, and continue until the need is met. Suppose that a plan takes a unit from a far center while a nearer one still has stock. Moving that unit to the nearer center lowers the sum of units times hops, so the first plan was not the best. The time matches variant 1.

**Follow-ups:**

1. **Many queries on fixed routes:** Build the neighbor lists once, and run one BFS per distinct destination. Cache the hop counts for popular destinations. If $n$ is small, precompute all pairs with $n$ searches in $O(n(n + m))$ time and $O(n^2)$ space. Then a query only filters one row. At $n = 10^5$ that table has $10^{10}$ entries, so I would cache on demand.
2. **Fast inventory changes:** Hop counts do not depend on inventory. Keep the set of centers in range for the destination, and keep a second set of those with stock. Each inventory event adds or removes one center in $O(1)$ expected time.
3. **A route opens or closes:** A new route can only lower hop counts. Restart BFS from the endpoint whose count improved, and continue only through centers that improve. A closed route can raise counts, but only if its endpoints differ by exactly one hop. Rerunning the $O(n + m)$ search is a good first version when changes are rare.
4. **A network larger than one machine:** Split the centers among workers. Each round expands one hop level, and workers exchange the new centers that belong to other workers. The search needs at most $K$ rounds, so a small limit keeps the coordination cheap.
5. **As few centers as possible:** Among the eligible centers, take the largest stock first until the need is met. Any $j$ centers hold at most as much as the $j$ largest, so no smaller group can meet the need. Hop count can break ties.
6. **Return the path:** When the search first reaches a center, store the center it came from. Following these links leads from the sender to the destination along a shortest path. This adds $O(n)$ space.

**Pitfalls:**

- Do not skip empty centers during the search. They can still relay goods, so the stock check belongs in the final filter.
- A depth-first search with one visited set can give a wrong answer. In Example 2 it may reach center 2 through center 1 with 2 hops and stop there. It then misses center 3, which is 2 hops away.
- Do not expand a center that is already at the limit. This mistake returns centers at $K + 1$ hops.
- Do not loop $K$ times without checking for an empty queue, because $K$ can be far larger than $n$.
- The destination has hop count 0 and often has stock, so remove it explicitly.
- Python accepts index -1 and reads the last element. Check each label before you use it.
- In the one-way version, a search along the arrows finds the centers that the destination can supply. The question asks for the opposite set.

**How to say it in the interview:**

1. "I will confirm that the limit is inclusive, that empty centers can relay goods, and that the destination is never in the answer."
2. "The direct method searches from every stocked center, which costs about $n$ full searches."
3. "Routes are two-way, so distance is the same in both directions. I can run one BFS from the destination and get every hop count."
4. "I stop when I pop a center at the limit. Then I keep the centers with positive stock and remove the destination."
5. "The time and space are $O(n + m)$, plus a sort of the answer if you want it ordered."
6. "I will test an empty relay center, a center at exactly the limit, a disconnected center and a limit of 0."
