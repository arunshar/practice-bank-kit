# b077: Solution

**Clarifying questions:**

- Is the price attached to a cell or to a move, and does the start cell count? I charge each entry to a cell, so the start is free at departure.
- Does a station fill the tank or add a fixed amount? I assume that it fills the tank.
- Can I use a station twice? With full refills this does not change the answer, as shown under Variants. It matters when a station adds a fixed amount.
- May I arrive with exactly 0 units? I assume yes, for stations and for the goal.
- Can prices be zero or negative? I assume zero or more.
- How large are the grid and the fuel budget?

Let $R$ and $C$ be the numbers of rows and columns, and let $F$ be the fuel budget.

**Brute force:** Treat every pair (cell, fuel left) as a state, and relax all moves again and again until no cost changes. There are at most $RC(F+1)$ states. Each pass handles all of them, and the number of passes is at most the number of states plus one. The time is $O((RCF)^2)$ for $F \ge 1$. The tests use this method. Trying every route one by one is worse, because the number of routes can grow exponentially.

**Optimal approach:** Run Dijkstra's algorithm on the states (cell, fuel left).

Dijkstra on cells alone fails. The cheapest way to reach a cell can leave too little fuel, and a pricier way with more fuel can be the only one that reaches the goal. So the state must include the fuel.

The key insight is that most of these states can be dropped. Suppose that two states share a cell, and the first one costs no more and has at least as much fuel. The first state can copy every move of the second one, so the second state is useless. We say that the first state dominates the second one.

The heap returns states in order of cost. When a state comes out, every earlier state at the same cell cost no more. So the new state is useful only if it has more fuel than all of them. One number per cell, the best fuel seen so far, is enough for this check.

1. Put the start in the heap with cost 0 and a full tank. The key is (cost, minus fuel), so the fuller tank comes out first when costs are equal.
2. Take out the smallest state. If it is the goal, return its cost.
3. Drop the state if its fuel is not above the best fuel of its cell. Otherwise record its fuel.
4. If it has fuel, push each open neighbour. The new fuel is $F$ at a station, and one unit less elsewhere.
5. Return `-1` when the heap is empty.

**Why it is optimal:** The first part is that the answer is the cheapest one.

- Prices are not negative, so the costs that leave the heap never decrease.
- A state is dropped only when an expanded state dominates it. Fuel rules are monotone, which means that more fuel before a move gives at least as much fuel after it. So the dominating state can follow the same moves at no greater cost.
- Therefore some cheapest trip always survives, and the first goal state that leaves the heap has the smallest cost.

The second part is the running time. Every price can matter. In a grid with one row and enough fuel, the answer is the sum of all prices after the start. A correct algorithm must read all of them. That argument gives only a bound that is linear in the grid size for this family of grids. I do not have a lower bound that matches the solution, so I would not claim that its time is the best possible.

**Complexity:** Let $K = \min(F, RC - 1) + 1$. Each cell expands at most $K$ states, for two reasons.

- The recorded fuel of a cell rises with each expanded state, and it lies between $0$ and $F$.
- An expanded state has made at most $RC - 1$ moves since its last refill. A longer stretch would visit some cell twice without a refill between the visits, and the second visit would be dominated by the first. So the fuel is also at least $F - (RC - 1)$.

Each expanded state pushes at most four neighbours. The time is $O(RCK \log(RCK))$ and the space is $O(RCK)$. A huge budget such as $10^{12}$ is safe, because no array has a size that depends on $F$.

**Variants:**

1. **Return the route:** A route can enter a cell twice, as in Grid B, so one parent per cell would lose part of the route. Give each expanded state a number, and store its cell and the number of its previous state. Walk back from the goal. The bounds do not change.
2. **Stations add a fixed amount:** The dominance rule still holds, because more fuel is never worse. The new fuel is the old fuel minus one plus the amount, limited by the tank. The code also limits the stored fuel to $RC - 1$ units. That much fuel already allows the cheapest remaining route, since prices are not negative and some cheapest route has no repeated cell. The limit is needed when the tank has no capacity. A loop that gains fuel would otherwise create new states forever when the goal is walled off. The time is $O(RCT \log(RCT))$, where $T$ is one more than the smaller of the capacity and $RC - 1$.
3. **Each station works once:** First look at full refills. Filling twice at the same station gives the same state (station, full tank) at no lower cost, so the part between the two visits can be cut out. Single use therefore gives the same answer as the base problem, and a test checks this.
   With fixed amounts the rule matters. The state needs the set of used stations, which the code stores as a bit mask. It compares fuel only between states with the same cell and the same mask. The driver may also need to skip a station first, because a tank limit can waste units at one station when two are used in the wrong order. One test shows such a grid. The time is $O(2^S \cdot RCT \log(2^S \cdot RCT))$ for $S$ stations, so this fits only a small $S$.

**Follow-ups:**

1. **Smallest tank:** Prices do not matter here. If a tank of size $x$ works, every larger tank works too. Binary search on the budget with the base solution is a good first answer, and budgets above $RC - 1$ never help.
   A direct method is faster. Call the start, the goal and the stations key cells. A trip is a chain of key cells, and the tank must cover the longest leg. Run one breadth-first search (BFS) from all key cells at once, which gives each cell its nearest key cell and the distance $d$. For two touching cells $u$ and $v$ with different nearest key cells, add a link of length $d(u) + 1 + d(v)$. Add links from short to long with union-find until start and goal are joined. The last length is the answer.
   These links are enough. Take a shortest path of length $w$ between two key cells. For each touching pair on it, $d(u)$ is at most the distance to one end, and $d(v)$ is at most the distance to the other end. So each link on the path has length at most $w$, and together they join the two ends. Each link also describes a real path of its length. The time is $O(RC \log(RC))$ because of the sort.
2. **Equal prices:** The cost is the price times the number of moves, so a plain queue replaces the heap. BFS runs over (cell, fuel) and keeps a state only if its fuel is above the best fuel seen at that cell. The time falls to $O(RCK)$. A visited flag per cell is still wrong, because a later visit can have more fuel.
3. **Hard terrain:** Subtract the burn of the entered cell, and reject the move if the tank would drop below zero. The dominance rule still holds. The bound of $RC - 1$ units no longer applies, so a cell can have up to $F + 1$ useful states. On general graphs with arbitrary prices and burns, this is the constrained shortest path problem, which is NP-hard. So a time that depends on the value of $F$ is a reasonable result.
4. **Negative prices:** Dijkstra is no longer correct, because a later state can be cheaper than one that already came out. Bellman-Ford on the (cell, fuel) states handles negative prices. If a loop with a negative total can be repeated through a station, and the goal can still be reached from it, then no smallest cost exists. The code must detect that case.
5. **Large maps:** I would try three steps.
   - Run a reverse Dijkstra from the goal without the fuel rule. It gives a lower bound on the remaining price for each cell. Use it as the A* heuristic. The dominance check still works, because all states of one cell share the same bound.
   - Run a BFS from all stations and the goal. Drop a state when its fuel is less than the distance to the nearest of them, because it can reach neither.
   - Check `min_fuel_needed` first. If the budget is below it, return `-1` without the main search.

**Pitfalls:**

- One best cost per cell gives wrong answers, because it drops the pricier state with more fuel.
- Dropping only states with less fuel, and keeping equal ones, can take exponential time on a grid with equal prices. It never ends when the route can move between two touching stations and the goal is walled off. The check must be "less than or equal".
- Subtract the unit for the move before the refill. A tank with 0 units cannot move, even if the next cell is a station.
- Return when the goal leaves the heap. The first time that it enters the heap, a cheaper route may still exist.
- A visited set of cells forbids the return trip from a station in a dead end.
- Python accepts index `-1`, so a missing lower bound check connects the top row to the bottom row.
- An array of size $R \times C \times (F+1)$ fails for a huge budget. Limit $F$ to $RC - 1$ first if you use one.
- The search is iterative, so Python's recursion limit does not matter.

**How to say it in the interview:**

1. "I will fix the open rules first. I pay for each cell that I enter, a station fills the tank, I may arrive with 0 units, and I return -1 when there is no trip."
2. "Dijkstra on cells alone is wrong, because the cheapest way into a cell can leave too little fuel. My state is the cell and the fuel left."
3. "States come out in order of cost. So a later state at the same cell helps only if it has more fuel, and I need one best-fuel number per cell."
4. "I will write the heap loop with the key cost, then minus fuel. I subtract one unit for the move and then apply the refill."
5. "I will trace a small grid with a station in a dead end. The route goes in and comes back, and that shows why a visited set of cells is wrong."
6. "Each cell has at most $\min(F, RC-1) + 1$ useful states, so the time is that number times $RC$, with a log factor for the heap. If stations add a fixed amount, I change one line and cap the fuel at $RC - 1$."
