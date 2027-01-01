# b077: Solution

**Clarifying questions:**

- Does the start cell count? Yes, the reported rules charge its price at departure, so a single open cell returns its own price.
- Can I enter a recharge cell with 0 units left? The reported text charges a unit only for a step into a cell without recharge, so I allow it. I would still ask, because the stricter reading changes one line.
- May I arrive at the goal with exactly 0 units? The reported rules say yes.
- Can I use a recharge cell twice, and can I pass through a cell twice? I assume yes for both.
- Can prices be zero or negative? I assume zero or more.
- How large are the grid and `K`?

Let $R$ and $C$ be the numbers of rows and columns. The source calls them $m$ and $n$.

**Brute force:** Treat every pair (cell, fuel left) as a state, and relax all moves again and again until no cost changes. There are at most $RC(K+1)$ states. Each pass handles all of them, and the number of passes is at most the number of states plus one. The time is $O((RCK)^2)$ for $K \ge 1$. The tests use this method. Trying every route one by one is worse, because the number of routes can grow exponentially.

**Optimal approach:** Run Dijkstra's algorithm on the states (cell, fuel left).

Dijkstra on cells alone fails. The cheapest way to reach a cell can leave too little fuel, and a pricier way with more fuel can be the only one that reaches the goal. So the state must include the fuel.

The key insight is that most of these states can be dropped. Suppose that two states share a cell, and the first one costs no more and has at least as much fuel. The first state can copy every move of the second one, so the second state is useless. We say that the first state dominates the second one.

The heap returns states in order of cost. When a state comes out, every earlier state at the same cell cost no more. So the new state is useful only if it has more fuel than all of them. One number per cell, the best fuel seen so far, is enough for this check. A recharge cell always holds $K$ units after the step, so it is expanded only once.

1. Put the start in the heap with its own price and a full tank. The key is (cost, minus fuel), so the fuller tank comes out first when costs are equal.
2. Take out the smallest state. If it is the goal, return its cost.
3. Drop the state if its fuel is not above the best fuel of its cell. Otherwise record its fuel.
4. Look at each open neighbor. The new fuel is $K$ at a recharge cell, and one unit less elsewhere. Push the neighbor if the new fuel is at least 0 and above the best fuel of that cell.
5. Return `-1` when the heap is empty.

Here is the trace of Grid A with `K = 2`. The recharge cell is `(2, 0)`.

| state that comes out | cost | fuel | pushed states as cell, cost, fuel |
|---|---|---|---|
| `(0, 0)` | 3 | 2 | `(0, 1)`, 4, 1 and `(1, 0)`, 4, 1 |
| `(0, 1)` | 4 | 1 | `(0, 2)`, 5, 0 and `(1, 1)`, 13, 0 |
| `(1, 0)` | 4 | 1 | `(1, 1)`, 13, 0 and `(2, 0)`, 9, 2 |
| `(0, 2)` | 5 | 0 | none, because the tank is empty |
| `(2, 0)` | 9 | 2 | `(2, 1)`, 10, 1 |
| `(2, 1)` | 10 | 1 | `(2, 2)`, 11, 0 and `(1, 1)`, 19, 0 |
| `(2, 2)` | 11 | 0 | this is the goal, so the answer is 11 |

**Why it is optimal:** The first part is that the answer is the cheapest one.

- Prices are not negative, so the costs that leave the heap never decrease.
- A state is dropped only when an expanded state dominates it. Fuel rules are monotone, which means that more fuel before a move gives at least as much fuel after it. So the dominating state can follow the same moves at no greater cost.
- Therefore some cheapest trip always survives, and the first goal state that leaves the heap has the smallest cost.

The second part is the running time. Every price can matter. In a grid with one row and enough fuel, the answer is the sum of all prices, so a correct algorithm must read all of them. That argument gives only a bound that is linear in the grid size for this family of grids. I do not have a lower bound that matches the solution, so I would not claim that its time is the best possible.

**Complexity:** Let $L = \min(K, RC - 1) + 1$. Each cell expands at most $L$ states, for two reasons.

- The recorded fuel of a cell rises with each expanded state, and it lies between $0$ and $K$.
- An expanded state has made at most $RC - 1$ moves since the tank was last full. A longer stretch would visit some cell twice without a refill between the visits, and the second visit would be dominated by the first. So the fuel is also at least $K - (RC - 1)$.

Each expanded state pushes at most four neighbors. The time is $O(RCL \log(RCL))$ and the space is $O(RCL)$. Reading and checking the three grids costs $O(RC)$ more, which is inside this bound. A huge capacity such as $10^{12}$ is safe, because no array has a size that depends on $K$.

**Variants:**

1. **Return the route:** A route can enter a cell twice, as in Grid C, so one parent per cell would lose part of the route. Give each expanded state a number, and store its cell and the number of its previous state. Walk back from the goal. The bounds do not change.
2. **The bank's own rules:** The search is the same. It starts with cost 0, and it stops a state with 0 units before it looks at any neighbor. That stop is the one line that the stricter fuel reading needs. The reported question under the stricter reading has the answer of this variant plus the start price, and a test checks that. The bounds do not change.
3. **Stations add a fixed amount:** The dominance rule still holds, because more fuel is never worse. The new fuel is the old fuel minus one plus the amount, limited by the tank. The code also limits the stored fuel to $RC - 1$ units. That much fuel already allows the cheapest remaining route, since prices are not negative and some cheapest route has no repeated cell. The limit is needed when the tank has no capacity. A loop that gains fuel would otherwise create new states forever when the goal is walled off. The time is $O(RCT \log(RCT))$, where $T$ is one more than the smaller of the capacity and $RC - 1$.
4. **Each station works once:** First look at full refills. Filling twice at the same station gives the same state (station, full tank) at no lower cost, so the part between the two visits can be cut out. Single use therefore gives the same answer as variant 2, and a test checks this.
   With fixed amounts the rule matters. The state needs the set of used stations, which the code stores as a bit mask. It compares fuel only between states with the same cell and the same mask. The driver may also need to skip a station first, because a tank limit can waste units at one station when two are used in the wrong order. One test shows such a grid. The time is $O(2^S \cdot RCT \log(2^S \cdot RCT))$ for $S$ stations, so this fits only a small $S$.

**Follow-ups:**

1. **Very large `K`:** I would give three steps, from the cheapest change to the largest one.
   - **The pruned search already has a limit:** The bound above uses $\min(K, RC - 1)$, so a larger $K$ stops adding states at $RC - 1$. A table of size $R \times C \times (K + 1)$ has no such limit.
   - **Fuel stops mattering at $K \ge RC - 1$:** Some cheapest route has no repeated cell when prices are not negative, so it has at most $RC - 1$ moves. Plain Dijkstra on cells then gives the answer in $O(RC \log(RC))$ time. The preparation notes of the source claim a smaller limit, $K \ge m + n$. That claim is wrong when prices differ, because the cheapest route can wind. Grid B has $m + n = 8$, and its answer is 14 for `K = 8` and 10 for `K = 10`.
   - **Build a smaller graph:** The source suggests a graph whose nodes are the start, the recharge cells and the goal. The vehicle leaves each of these nodes with a full tank, so the outer search needs no fuel value. An edge is the cheapest path between two nodes that fits in one tank and has no recharge cell inside. A cheapest trip splits at its recharge cells into such edges, so the cheapest path in the small graph is the answer. `min_cost_large_capacity` does this. It computes the edges of a node only when that node leaves the heap.
   An edge still needs care, because the cheapest path inside one tank must respect both price and length. The code walks outward in layers by units used and keeps a cell only if its price improved. That gives at most $L$ layers per node. For $P$ nodes that are left, the time is $O(P \cdot RC \cdot L + P^2 \log P)$, and the space is $O(RC + P^2)$. For one question this is not better than the direct search in the worst case. It helps when $P$ is small or when many questions share one grid and one $K$, because the edges between recharge cells can be stored and used again.
2. **Equal prices:** The cost is the price times the number of entered cells, so the order of cost is the order of moves. A plain queue then replaces the heap. `fewest_moves` runs a breadth-first search (BFS) over (cell, fuel) and keeps a state only if its fuel is above the best fuel seen at that cell. The time falls to $O(RCL)$. The total price is the price of one cell times one more than the number of moves. A visited flag per cell is still wrong, because a later visit can have more fuel. When prices differ, BFS returns the route with the fewest moves, and that route can be expensive. In Grid B the fewest moves are 6 for a price of 14, and the cheapest route has 10 moves for a price of 10. Dijkstra is then needed.
3. **Smallest tank:** Prices do not matter here. If a tank of size $x$ works, every larger tank works too. Binary search on `K` with `fewest_moves` is a good first answer, and values above $RC - 1$ never help.
   A direct method is faster. Call the start and the recharge cells key cells. A leg of $w$ moves into a recharge cell needs $w - 1$ units, because the last step is free. A leg of $w$ moves into a goal without recharge needs $w$ units.
   - Run one BFS from all key cells at once. It gives each cell its nearest key cell and the distance $d$.
   - For two touching cells $u$ and $v$ with different nearest key cells, add a link that needs $d(u) + d(v)$ units. Its path has one more move than that.
   - Run Dijkstra from the start over these links, where the cost of a path is its largest link. This gives the tank that each key cell needs.
   - Run one BFS from the goal. The answer is the smallest value of max(tank for a key cell, distance from it to the goal). If the goal is itself a recharge cell, its own tank value is the answer.

   These links are enough. Take a shortest path of $w$ moves between two key cells. For each touching pair on it, $d(u)$ is at most the distance to one end, and $d(v)$ is at most the distance to the other end. So each link on the path needs at most $w - 1$ units, and together they join the two ends. Each link also describes a real path of its length. The time is $O(RC \log(RC))$ because of the heap, and the space is $O(RC)$.
4. **Hard terrain:** Subtract the burn of the entered cell, and reject the move if the tank would drop below zero. The dominance rule still holds. The bound of $RC - 1$ units no longer applies, so a cell can have up to $K + 1$ useful states. On general graphs with arbitrary prices and burns, this is the constrained shortest path problem, which is NP-hard. So a time that depends on the value of $K$ is a reasonable result.
5. **Negative prices:** Dijkstra is no longer correct, because a later state can be cheaper than one that already came out. Bellman-Ford on the (cell, fuel) states handles negative prices. If a loop with a negative total can be repeated through a recharge cell, and the goal can still be reached from it, then no smallest cost exists. The code must detect that case.
6. **Large maps:** I would try three steps.
   - Run a reverse Dijkstra from the goal without the fuel rule. It gives a lower bound on the remaining price for each cell. Use it as the A* heuristic. The dominance check still works, because all states of one cell share the same bound.
   - Run a BFS from all recharge cells, and another one from the goal. A state at a distance $g$ from the goal and $s$ from the nearest recharge cell can be dropped when its fuel is below both $g$ and $s - 1$. It can reach neither of them.
   - Check `min_fuel_needed` first. If `K` is below it, return `-1` without the main search.

**Pitfalls:**

- Forgetting the price of the start cell makes every total too small by that price.
- One best cost per cell gives wrong answers, because it drops the pricier state with more fuel.
- BFS on moves gives wrong answers when prices differ, even though every step uses one unit at most.
- Dropping only states with less fuel, and keeping equal ones, can take exponential time on a grid with equal prices. If the test before a push has the same slip, the search never ends when two recharge cells touch and the goal is walled off. The check must be "less than or equal".
- Apply the two fuel rules in the right order. Check whether the entered cell is a recharge cell first. Only a cell without recharge needs a unit.
- Return when the goal leaves the heap. The first time that it enters the heap, a cheaper route may still exist.
- A visited set of cells forbids the return trip from a recharge cell in a dead end.
- Python accepts index `-1`, so a missing lower bound check connects the top row to the bottom row.
- An array of size $R \times C \times (K+1)$ fails for a huge `K`. Limit `K` to $RC - 1$ first if you use one.
- The search is iterative, so Python's recursion limit does not matter.

**How to say it in the interview:**

1. "I will repeat the rules. I pay for the start and for each cell that I enter. A plain cell costs one unit, a recharge cell fills the tank, and I may arrive with 0 units. May I enter a recharge cell with 0 units left? I will assume yes."
2. "If all prices were equal, a breadth-first search with the fuel in the state would be enough. Prices differ here, so I need Dijkstra."
3. "Dijkstra on cells alone is wrong, because the cheapest way into a cell can leave too little fuel. My state is the cell and the fuel left."
4. "States come out in order of cost. So a later state at the same cell helps only if it has more fuel, and I need one best-fuel number per cell."
5. "I will trace a 3 by 3 grid with one recharge cell and `K = 2`, and then a grid where the recharge cell is in a dead end." Then run both.
6. "Each cell has at most $\min(K, RC-1) + 1$ useful states, so the time is that number times $RC$, with a log factor for the heap."
7. "For a very large `K`, fuel stops mattering at $RC - 1$ units. Below that, I can search a graph of only the start, the recharge cells and the goal."
