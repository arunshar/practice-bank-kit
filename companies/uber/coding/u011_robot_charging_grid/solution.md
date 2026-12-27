# u011: Solution

**Clarifying questions:**

- Do you want the three numbers or the route? I return the numbers first and then add the route.
- What should I return when `D` is unreachable? I assume `None`.
- Does a second entry into the same `C` count again? I assume yes. Follow-up 3 shows that the answer is the same either way.
- May the robot arrive with exactly 0 units? I assume yes.
- Does the robot start with a full battery? I assume yes.
- How large is the grid, and how many chargers does it have?

Let $R$ and $C$ be the numbers of rows and columns, and let $K$ be the number of charging cells.

**Brute force:** Enumerate every simple route from `S` to `D`, compute its three numbers, and keep the smallest tuple. The number of simple routes can grow exponentially with the grid size. The tests use a safer brute force that steps through all sets of (cell, charges, longest stretch, current stretch) and also allows repeated cells.

**Optimal approach:** Split the route at the chargers, group the chargers by charge count, and then handle the last two goals in two passes.

The key insight has three parts.

- **The capacity is the longest leg:** A leg is a stretch between two refills, or from `S` to the first refill, or from the last refill to `D`. Every refill gives the same full battery, so the capacity must cover the longest leg and nothing more.
- **The charge count is fixed for each stop:** Take a route with the fewest charges. If it reached some charger with more charges than necessary, we could replace the first part of the route and save a charge. So it enters each charger with the fewest possible charges for that charger. Its legs go from layer 0 (`S`) to layer 1, then to layer 2, and so on.
- **The last two goals need separate passes:** The smallest longest leg must be known for the whole route before moves can break ties. Follow-up 4 shows what goes wrong with a single pass.

The steps are:

1. Run a breadth-first search (BFS) from `S`. It may enter a `C` or `D` cell, but it does not walk through one. This gives the shortest leg to each stop that is directly reachable.
2. The chargers found form layer 1. Run the same search from each of them to find layer 2, and continue. Stop at the first layer with a leg to `D`. Its number is the fewest charges.
3. **Pass 1:** For each stop, compute the smallest possible longest leg, layer by layer: $\text{longest}(v) = \min_u \max(\text{longest}(u), d(u, v))$. The value at `D` is the capacity $B$.
4. **Pass 2:** Drop every leg longer than $B$. Compute the fewest moves layer by layer: $\text{moves}(v) = \min_u (\text{moves}(u) + d(u, v))$.
5. For the route, remember the previous stop in pass 2 and rebuild each leg from its BFS parents.

**Why it is optimal:**

- **Charges:** A layer holds the stops whose fewest charge count is that layer number. The first layer with a leg to `D` therefore gives the smallest count.
- **Shortest legs:** For fixed stops, a shorter leg never increases the longest leg or the total moves. So only the BFS distance of each leg matters.
- **Capacity:** By the layer argument, every route with the fewest charges uses legs between neighbouring layers. Pass 1 takes the minimum over all such routes. The function $\max(x, d)$ never decreases when $x$ grows, so keeping only the smallest value at each stop is safe.
- **Moves:** A route has the best capacity exactly when all of its legs are at most $B$, because no route can do better than $B$. Pass 2 takes the shortest among those routes.

A correct algorithm must read a number of cells that grows with the grid. In a single open corridor, blocking any one cell changes the answer to `None`. That is only a linear bound, and it does not match the running time below. I would not claim that the time is the best possible.

**Complexity:** There are at most $K + 1$ searches, and each one costs $O(RC)$. The passes read at most $O(K^2)$ legs, and $K \le RC$. The total time is $O((K + 1) \cdot RC)$. The space is $O(RC + K^2)$ for the grid search and the stored legs. The search uses a queue, so a long corridor does not hit the recursion limit.

**Variants:**

1. **Smallest maximum battery:** It is the same goal. Every refill returns the battery to one shared capacity, so the smallest starting capacity and the smallest maximum battery both equal the longest leg.
2. **Return the route:** `best_route` uses the stops from pass 2. It runs one more search per leg, so the time bound does not change.
3. **Moves before capacity:** One pass is enough. Each stop keeps the smallest pair (moves, longest leg). Adding a leg keeps the order of two pairs, because a smaller number of moves stays strictly smaller. When the moves tie, the smaller longest leg stays at least as good.
4. **Fixed battery:** `fewest_moves_with_capacity` runs Dijkstra's algorithm on the stops, and it uses only legs of length at most `capacity`. The layer argument no longer applies, because charges are free. The best trip may enter a cell twice, as the dead-end grid shows. The time is $O((K + 1) \cdot RC + K^2 \log K)$, where the logarithm is at least 1.

**Follow-ups:**

1. **Is a visited set of `(row, column)` enough?** No. Two routes can reach a cell with the same charge count but with different current legs, different longest legs and different moves. In Grid 4, a heap search that marks cells by position returns `(2, 5, 13)`, and the right answer is `(2, 5, 11)`. My solution can use a position-only BFS because each search covers one leg from one stop, where only the distance matters.
2. **How large is the state space?** A direct search has states (cell, charges, moves since the last refill). A leg never needs more than $RC - 1$ moves, so there are at most $RC \cdot (K + 1) \cdot RC$ states. On a route with the fewest charges, the charge count is fixed by the cell, so that factor goes away and $(RC)^2$ states remain. My version replaces the last factor with one search per charger.
3. **Count a repeated charger once or twice?** The answer is the same. Suppose that a route enters the same charger twice. Cut out the loop between the two entries. The battery is full after either entry, so the rest of the trip is unchanged. No count goes up, no leg gets longer, and the route has fewer moves. So some best route enters each charger at most once, and both ways of counting agree on it. A random test checks this.
4. **Can the heap order `(charges, capacity, moves)` fail?** Yes, if the search closes a state too early. In Grid 4, the way over the top reaches the shared cell `(2, 6)` with a longest leg of 4 after 9 moves. The way below reaches it with a longest leg of 5 after 7 moves. Both used 2 chargers, and both are 1 move past a refill. The heap prefers the first one and closes the state. The final leg has length 5, so both routes end with capacity 5, and the dropped route was shorter. Even the state (cell, charges, moves since refill) has this problem. I ran both heap versions on Grid 4, and both returned `(2, 5, 13)`. The source says that candidates have passed with a BFS and with a heap in this strict order. The order of the three goals is right, but the state must also keep enough information. There are two correct repairs:
   - Run the heap twice over states (cell, moves since refill). The first run orders by (charges, longest leg) and finds $B$. The second run bans legs above $B$ and orders by (charges, moves).
   - Run it once, but keep a state unless another state at the same cell is at least as good in all four numbers: charges, longest leg, moves and current leg.

   A state with moves since the last refill also needs a cap, such as $RC - 1$. Without a cap, the robot can circle forever at the same charge count when `D` needs one more charge or is unreachable.
5. **Different battery costs:** Replace the BFS in each leg with Dijkstra's algorithm and use battery units as the distance. If the third goal still counts moves, a leg has two costs. Pass 1 uses the battery cost alone. Pass 2 must then find the fewest moves for a leg within $B$ battery units, which needs the battery used as part of the state.
6. **A charger adds a fixed amount:** The legs are no longer independent, because leftover battery carries over. For a given capacity, search over states (cell, battery left). A robot with a larger starting battery can copy any trip of a smaller one, so I can binary search on the capacity after the charge count is fixed.
7. **A very large grid:** The capacity can be found faster. Compute the fewest charges for each cell with a 0-1 BFS. For a guess $B$, handle one layer at a time. Start one BFS from all chargers of that layer that are still reachable, stay on cells of that layer, and stop at depth $B$. Each guess costs $O(RC)$, so a binary search costs $O(RC \log(RC))$. The moves pass is harder, because a cell can need several pairs of (moves, current leg). I would keep only the pairs that no other pair beats.

**Pitfalls:**

- Do not compare moves before capacity. Grid 3 catches this mistake.
- Do not forget the last leg from the final charger to `D`, or the first leg from `S`.
- Do not let a leg search walk through a charger. That would hide a charge.
- Do not keep the best tuple per cell in a single pass, as follow-up 4 explains.
- Check the lower bound of row and column indices. In Python, index `-1` silently reads the other side of the grid.
- Do not use recursion for the search on a large grid.

**How to say it in the interview:**

1. "I will confirm the return value, the unreachable case, repeated chargers and whether arriving with zero battery is fine."
2. "The capacity equals the longest stretch between refills. So I can think of the route as legs between chargers."
3. "I run a BFS from the start and from each charger, and I stop each search at chargers. Layers of chargers give me the fewest charges."
4. "I cannot minimize capacity and moves in one pass, because a later long leg can make an early capacity advantage worthless. So I first find the best capacity, and then I find the fewest moves with legs no longer than that."
5. "The time is $O((K+1) \cdot RC)$ for $K$ chargers."
6. "I will test a grid with no charger, a tempting charger detour, a grid where the shorter route needs a bigger battery, a tie on capacity and an unreachable destination."
