# m021 solution: Mouse and cheese: collect the most reward on a grid path

**Clarifying questions:**

- Which moves are allowed? Right and down give a simple dynamic program. Four directions change the problem.
- With four directions, do you want the most reward or the smallest cost, and may a cell be used twice?
- Do I see the grid, or only a mouse object? If only a mouse, are its directions absolute, or does it turn? What should I return?
- Can rewards be negative? This decides whether 0 is a safe starting value. I assume that they can be.
- Are there walls, and what should I return when no path exists? I return `None`.
- Do both corner cells count? I assume that they do.
- In the hidden reward version, what does `move` return, does a cell pay twice, and how do I recognize the goal?

**Brute force:** Try every right/down path. A path in an open grid with $m$ rows and $n$ columns has $m + n - 2$ moves, and $m - 1$ of them go down. So there are $\binom{m+n-2}{m-1}$ paths, and checking each one costs $O(m + n)$. This count grows exponentially for square grids.

**Optimal approach:** I use dynamic programming over the cells.

The key insight is that the past matters only through its total. Two paths that arrive at the same cell have exactly the same choices from there on, because a right/down path never returns to an earlier cell. So I keep only the better total for each cell.

Let $B(r, c)$ be the best total of a path that ends at $(r, c)$, and let $g(r, c)$ be the reward there. The mouse arrives from above or from the left, so

$$B(r, c) = g(r, c) + \max\big(B(r - 1, c),\ B(r, c - 1)\big).$$

A wall has no value, and neither has a cell that no path reaches. I store `None` for both. I scan the rows from top to bottom, and each row from left to right. One row of memory is enough. Before I update `best[c]`, it holds the value from above, and `best[c - 1]` already holds the value from the left.

For the source example, the rows of $B$ are `1 4 5`, `2 9 10` and `6 11 12`. The answer is 12. For the grid `[[0, 2, 1], [4, 1, 6], [3, 0, 2]]`, the rows are `0 2 3`, `4 5 11` and `7 7 13`.

The source states the same recurrence and also calls this version memoized. The same recurrence works top-down: define the best total from a cell to the goal, recurse right and down, and cache the result. The recursion depth is up to $m + n - 1$ calls. That can pass Python's default limit of 1000 on long grids, so I use the loop.

**Why it is optimal:** Take an open grid where every reward is 0, so the answer is 0. Every cell lies on some right/down path between the corners. Suppose an algorithm skips one cell. If that cell holds 1, the answer is 1, and the algorithm cannot see the difference. So it must read all $mn$ cells, and the time bound $\Omega(mn)$ matches the method. I do not claim that the memory use is the minimum.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `max_reward` | $O(mn)$ | $O(n)$ |
| `best_moves` | $O(mn)$ | $O(mn)$ |
| `max_reward_hidden` | $O(V)$, with at most $2V$ checks and $2(V - 1)$ moves | $O(V)$ |
| `collect_all_hidden` | $O(V)$, with at most $4V$ checks and exactly $2(V - 1)$ moves | $O(V)$ |
| `max_reward_any_direction` | exponential in the number of cells | $O(mn)$ |
| `find_cheese` | $O(V)$, at most $2(V - 1)$ moves | $O(V)$ |
| `find_cheese_turning` | $O(V)$, at most $2(V - 1)$ moves | $O(V)$ |
| `min_cost_any_direction` | $O(mn \log(mn))$ | $O(mn)$ |

$V$ is the number of cells that the mouse can reach with the moves that the function uses. The hash-based versions have expected times.

**Variants:**

1. **Find the cheese:** I run a depth-first search with the real mouse. I keep a visited set of coordinates relative to the start, so the start is $(0, 0)$.
   - At each new cell I ask `is_cheese`. I try the four directions, and I step only into cells that I have not visited.
   - When a cell has no direction left, I step back with the opposite move. The mouse and my coordinates must move together.
   - When I find the cheese, I retrace the route so that the mouse ends at the start.
   - The code keeps its own stack, because a long corridor would pass Python's recursion limit. In the interview, the recursive form is shorter. State that limit if you write it.
2. **The mouse can turn:** The search is the same, but I also track the heading as a number from 0 to 3. In each cell I try the way ahead and then turn right, four times. After four turns the heading equals the heading on entry. To go back, I turn 180 degrees, step, and turn 180 degrees again. This restores the parent's heading, and then the parent turns right once. The source names forgetting this restore as the common bug. When the cheese is found in the middle of the turns, I undo them with left turns before each step back.
3. **Cheapest path:** Costs are not negative, so Dijkstra's algorithm applies. It always extends the cheapest known cell, so the total of the goal is final when it first leaves the priority queue. The cost of a path includes the start cell.
4. **Rewards in a hidden grid:** I run a depth-first search with the real mouse and keep my own coordinates.
   - At each new cell I try down and then right. If the next cell is new, I step in, record its reward, and explore it fully.
   - When a cell is finished, I know the best total from it to the goal. It is the cell's reward plus the best finished neighbor. Then I step back with the opposite move.
   - If a neighbor is already known, I reuse its stored answer and do not walk there again. This memoization keeps the work linear.
   - I still call `can_move` before I use a known neighbor, because a thin wall may separate two open cells.
   - Right and down moves cannot form a cycle, so a known neighbor is finished by the time I need its value.
5. **Collect everything:** This is the search of variant 1 with a running sum and no goal test. The mouse enters each new cell once and leaves it once, which gives $2(V - 1)$ moves. In a straight corridor that starts at the mouse, every link must be crossed in both directions, so no method can use fewer moves on every maze.
6. **Return the path:** I compute the best total from each cell to the goal, starting at the goal. Then I walk forward from the start and choose the better neighbor. I choose down on a tie. Working backward from the goal makes this tie rule easy, because each choice already sees the full rest of the path.
7. **Most reward in four directions:** The best way onward depends on which cells the path has used. So one number per cell is not enough. I use backtracking: mark the cell, try its neighbors, then unmark it. I also prune. No continuation can add more than the sum of the positive rewards of the unused cells. If the current total plus that sum does not beat the best found, I stop this branch. The pruning does not improve the worst-case bound.

**Follow-ups:**

1. **What if four directions are allowed?** The grid now has cycles, so there is no right/down order in which to fill the table. I first ask about the goal.
   - For the smallest total cost with costs of at least 0, I use Dijkstra's algorithm (variant 3).
   - For the most reward when the path may not repeat a cell, I search simple paths (variant 7). It is close to the Hamiltonian path problem on grid graphs: give every open cell the reward 1, and ask whether the best total equals the number of open cells. That problem is known to be NP-complete for general grid graphs when the two endpoints can be any cells. My version fixes the endpoints at opposite corners, and I have not proved that this special case is NP-complete. I still do not expect a polynomial method. Dijkstra's algorithm does not apply to this maximization, because a longer route can raise a total after a cell was settled.
   - If cells may repeat, each pays once, and no reward is negative, the mouse can collect everything it can reach. The answer is the sum over its connected region, provided that the goal is in that region.
   - If a cell pays on every visit, look for two touching open cells whose rewards have a positive sum. If the mouse can reach such a pair and can still reach the goal, it can step back and forth between them forever. Then no maximum exists.
2. **Why does the greedy step fail?** It cannot see what lies behind a neighbor. In the grid `[[0, 2, 1], [4, 1, 6], [3, 0, 2]]`, the mouse goes down to 4, and then greedy prefers 3 over 1. It finishes with 9, while the best total is 13, because the 6 lies behind the 1.
3. **How much memory is needed for the total?** One row is enough, so it is $O(n)$. If the grid is wide, I scan by columns and use $O(\min(m, n))$. To return the path I store one bit per cell for the chosen direction, or the full table as in `best_moves`.
4. **Why pass `rows` and `cols`?** The mouse cannot tell a wall from the border. Suppose it finds a dead end. The true corner may be that cell, or it may be a cell behind a wall. The size settles this. Another good contract is a third method that reports whether the mouse is on the cheese.
5. **What about two mice?** Two separate runs of the base solution can fail, because the first path may take cells that the pair should share out differently. I move both mice at the same time. After $t$ steps each mouse is on the diagonal $r + c = t$, so the state is $(t, r_1, r_2)$. Each state has four earlier states. If $r_1 = r_2$, the shared cell pays once. Two mice can share a cell only at the same step, because the step number fixes the diagonal. This takes $O((m + n)\,m^2)$ time, and $O(m^2)$ memory when only the previous step is kept.
6. **How would you test a function that only sees a mouse?** I write a fake mouse over a known grid. It raises an error on an illegal step, pays each cell only once, and counts the calls. I compare the result with a list of all right/down paths on small random grids. I also check that the mouse ends at the start and that the number of moves stays within the bound. For the cheese search I also compare the answer with plain reachability on the known grid. For the turning mouse I check the final heading from all four starting headings.
7. **Fewest steps to the cheese:** The depth-first search finds a route, but it may not be a shortest one. I first explore the whole maze with the same search and record which neighboring cells connect. Then I run a breadth-first search on that map, which needs no further mouse moves.

**Pitfalls:**

- Starting the table with 0 for unreachable cells gives wrong answers, because a path can then appear out of a wall. It also breaks when all rewards are negative.
- In Python, `best[c - 1]` with `c = 0` reads the last column without any error. The code checks `c > 0` first.
- `if best:` treats a real total of 0 as "no path". Compare with `None`.
- In a hidden grid, forgetting the step back leaves the mouse and your coordinates in different places.
- The value returned by a step back may be 0, so save each reward on the first entry.
- A search that unmarks cells in variants 1, 2 or 5 can take exponential time. A search that never unmarks cells in variant 7 misses paths.
- A turning mouse that steps back without restoring its heading makes the parent try the wrong directions.
- Returning as soon as the cheese is found leaves the mouse away from the start.

**How to say it in the interview:**

1. "First I want to confirm the moves. If the mouse goes only right and down, paths cannot loop, and that makes this a dynamic program."
2. "Brute force lists every path, which is exponential. But two paths that meet at a cell have the same future, so I keep only the better total there."
3. "The value of a cell is its reward plus the better of the cell above and the cell to the left. In the first row and column there is only one such neighbor."
4. "This reads each cell once, and one row of memory is enough. I will trace the 3 by 3 example."
5. "If I only get a mouse object, I explore with a depth-first search, keep relative coordinates, and undo every step and every turn on the way back."
6. "If you allow four directions, I need the goal. A smallest cost uses Dijkstra's algorithm, and a largest reward without repeats needs backtracking."

**Reported round notes:**

- The source says the visible grid version is asked more often. It was last asked on 19 Mar 2026, and the source rates its frequency as low.
- The source says the unknown maze version shows up in MLE phone screens, and that Robot Room Cleaner inspired it.

**Preparation target:** The source suggests writing the base problem from memory in under 8 minutes, and writing the restoring search twice.
