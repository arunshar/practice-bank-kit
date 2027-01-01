# t002: Fastest single-mode commute on a grid (solution)

Let $R$ and $C$ be the numbers of rows and columns, and let $k$ be the number of modes.

**Clarifying questions:**

- Do `S` and `D` add any time or cost? The source says that they add nothing.
- What happens when `S` touches `D`? I return `""` for the direct step, because it uses no mode. A longer route through numbered cells still counts.
- Which mode wins when time and cost are both equal? I pick the smaller digit.
- Can a digit exceed `k`? I treat that as bad input and raise `ValueError`.
- For the switching version, do you want the last mode, the total or the whole route? The question leaves this open, so I return the last mode and keep the full trip in a helper.

**Brute force:** Run one breadth-first search (BFS) per mode. Each search enters only the cells with that mode's digit, and it stops at `D`. Then compare the pairs (total time, total cost). This takes $O(kRC)$ time and $O(RC)$ space when each search clears its own visited grid. The searches share no numbered cell, so with a hash set of visited cells the total time is only $O(RC + k)$. The single search below has that same bound and needs no loop over the modes. Listing every route also works on tiny grids, but the number of routes can grow exponentially. The tests use that method as the reference.

**Optimal approach:** One search is enough for all modes. A numbered cell belongs to exactly one mode, so routes of different modes never share a numbered cell.

1. Find `S` and `D`, and put every numbered neighbor of `S` in the queue with a block count of 1.
2. Pop a cell and move only to unvisited neighbors that carry the same digit. Each new cell gets the count of its parent plus 1.
3. Look at the numbered neighbors of `D` that were reached. Each one gives a complete trip of `blocks * times[mode]` minutes and `blocks * costs[mode]` dollars.
4. Return the name with the smallest tuple (time, cost, mode index).

BFS fits because every block of one mode has the same time and the same cost. The route with the fewest blocks is therefore the best route for that mode in both time and cost. The modes have different speeds, so the first arrival at `D` does not decide the winner. The totals have to be compared at the end.

**Why it is optimal:** In step 2 the queue holds block counts in nondecreasing order, so each cell gets its true minimum count within its mode. Every trip enters `D` from a numbered neighbor, so step 3 sees the best trip of every mode.

No correct algorithm can beat $\Omega(RC)$ time in the worst case. Take a corridor of `1` cells that snakes through the grid and covers about half of the cells, with `X` elsewhere. It gives the only route. Suppose an algorithm answers with the mode name without reading some corridor cell. Changing that cell to `X` flips the right answer to `""`, and the algorithm cannot notice. It therefore has to read every corridor cell. The BFS matches this bound.

**Complexity:** The base solution takes $O(RC + k)$ time and $O(RC)$ space. Each cell enters the queue at most once and looks at four neighbors.

**Variants:**

- **Mode switching:** Steps now have different weights, so I use Dijkstra's algorithm with the key (time, cost, switches, mode). A step into a cell adds that cell's time and cost, plus the penalty when the digit changes. Python compares tuples from left to right, and adding the same step to two tuples keeps their order. Dijkstra's argument therefore still holds for the tuple. The source keeps the mode in the state and quotes $O(RCk \log(RCk))$. The current cell already fixes the mode, so the state is just the cell. The time is $O(RC \log(RC))$ and the space is $O(RC)$.
- **A cap on switches:** The best (time, cost) per cell is no longer enough. A slower arrival with fewer switches may be the only one that can still finish. The state becomes (cell, switches used). A popped label is dropped when an earlier label at the same cell used no more switches, because the earlier one is at least as good in time, cost and switches. A cap of $M$ gives at most $M + 1$ kept labels per cell. The time is $O(RCM \log(RCM))$ and the space is $O(RCM)$ for $M \ge 1$. A shortest trip never repeats a cell, so a cap above $RC$ changes nothing.
- **Whole trip:** Each kept label stores the id of the label before it. Walking back from the last label rebuilds the route. Storing one parent per cell would be wrong under a cap, because one cell can hold several labels.
- **Turn penalty:** The cost of the next move depends on the last direction, so the state is (cell, direction). There are at most $4RC$ states, and Dijkstra takes $O(RC \log(RC))$ time. The move into `D` can also be a turn, so it gets its own heap entry. The search may stop at the first popped arrival, because the key compares time, then cost, then mode.

**Follow-ups:**

1. **Switching costs extra:** Plain BFS counts blocks, and a route with more blocks can now be faster. I move to Dijkstra with (time, cost) as the key and add the penalty when the digit changes.
2. **At most 2 switches:** I add the switch count to the state and block a change when the count has reached the cap. My test for this uses a cell that is reached in 11 minutes with 1 switch or in 40 minutes with none. With a cap of 1, only the slow arrival can finish.
3. **What to return:** No single mode describes a mixed trip. I would propose the total time, the total cost and the route. The source's sample code returns the last mode, so my function does the same, and `best_switching_trip` returns everything.
4. **Complexity and tests:** The table gives the complexity of each stage.

   | Stage | Time | Space |
   |---|---|---|
   | One mode | $O(RC)$ | $O(RC)$ |
   | Switching | $O(RC \log(RC))$ | $O(RC)$ |
   | Cap of $M \ge 1$ | $O(RCM \log(RCM))$ | $O(RCM)$ |
   | Turn penalty | $O(RC \log(RC))$ | $O(RC)$ |

   For the base, I test the given example, a time tie, a walled-in `D` and `S` next to `D`. For switching, I test `S12D` with one switch and a high penalty that makes a detour better. For the cap, I test a cap that is exactly enough and a cap that is one too small.
5. **Keeping the first search:** Yes. The queue stays, and a cell enters it again whenever a better (time, cost) arrives. This is a label-correcting search, which is the queue form of Bellman-Ford. It gives the right answer because the weights are not negative. A cell and everything after it may be processed many times, and the worst-case bound is $O((RC)^2)$ on a grid. The priority queue needs about the same amount of code, so I prefer it. I would say this out loud and let the interviewer choose.
6. **Java collections for a Python reader:** `ArrayDeque` with `offer` and `poll` matches `deque.append` and `popleft`. `PriorityQueue` with a comparator matches `heapq` with tuples. `HashMap.getOrDefault` matches `dict.get` with a default. Java's `PriorityQueue` has no fast way to lower a key, so both languages push a new entry and skip the old one later.
7. **Returning the route:** For the base problem, store the parent of each cell when it enters the queue. Then walk back from the best neighbor of `D`. This adds $O(RC)$ space and does not change the time.
8. **A larger map with many queries:** For the single-mode rule, I first label the connected areas of each digit once. A query can then reject a mode at once when no area touches both `S` and `D`. Exact distances still need a search inside the area. Running BFS from both ends, or A*, usually visits fewer cells. With $d$ as the Manhattan distance to `D`, the A* estimate is $(d - 1)$ times the block time. The step into `D` is free, so using $d$ itself would guess too high. For the switching version, A* also has to use the smallest block time over all modes.

**Pitfalls:**

- The source's first code sample lets the search step from `S` straight into `D`. It then returns the first mode with a time of 0, which breaks the source's own special case. My code never makes that step.
- The stated lower limit of a 1x1 grid cannot hold both `S` and `D`. My code raises `ValueError` for it.
- Returning at the first arrival at `D` is wrong in the shared BFS, because fewer blocks does not mean less time across modes.
- Digit `i` maps to index `i - 1`. A `0` would become index `-1` and silently read the last mode in Python.
- `str.isdigit` accepts characters outside ASCII, so I look digits up in a fixed string.
- A shared `visited` mark on `D` would hide every mode after the first one.
- In the capped version, one `best` value per cell drops trips that are slower but still have switches left.
- In the turn version, forgetting the turn into `D` can change the winner.

**How to say it in the interview:**

1. "I read this as a graph. Cells are nodes, and a trip may use only one digit. Let me confirm that `S` and `D` are free and what you want when they touch."
2. "The simple plan is one BFS per mode in $O(kRC)$. Each cell belongs to one mode, so a single BFS covers all of them in $O(RC)$."
3. "Inside a mode every block has equal weight, so the fewest blocks is best. Across modes I compare time and then cost at the end."
4. "I will code the parsing, the search and the comparison, and then run the example, a tie and an unreachable case." One reported candidate lost about ten minutes to debugging. Ten minutes were then left, and they only covered test cases, so I write small tests early.
5. "With switching, the step weights differ, so I change the queue to a heap keyed on time and cost. The cell already tells me the mode, so the state stays small."
6. "With a cap, I add the switches used to the state, because a slower arrival with spare switches can still win. The cost grows by a factor of the cap."
