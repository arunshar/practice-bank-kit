# i018: Robot vacuum on an eight-direction grid (solution)

**Clarifying questions:**

- Do you want the set of cells, a count, or the path that the robot drives? I return the cells in row-major order.
- Can the start be blocked, and can there be more than one obstacle? I reject a blocked start, and I accept any number of obstacles.
- May the robot pass diagonally between two blocked cells? I allow it by default and keep a switch.
- For two vacuums, do you want the union of what each can reach, or a coordinated plan? I ask this before I write part 3, because the two problems have very different costs.
- If the plan is coordinated, do both move in the same tick, may one wait, and what counts as a collision?
- In the final matrix version, what is the direction order, and does a blocker end one path or the whole walk?

**Brute force:** Keep a set of reached cells. Scan every cell again and again, and add each open cell that touches a reached cell. Stop when a full scan adds nothing. With $N = \text{rows} \cdot \text{cols}$, one scan costs $O(N)$. A scan adds at least one cell except for the last one, so the total is $O(N^2)$.

**Optimal approach:** Each cell is a node, and each legal move is an edge. The answer is the connected part of this graph that holds the start.

1. Write one helper that lists the legal neighbors of a cell. It adds each of eight offsets and drops cells that are outside the grid or blocked.
2. Mark the start as seen and put it in a queue.
3. Take a cell from the queue. Mark each unseen neighbor and add it to the queue.
4. When the queue is empty, read the seen table row by row.

The key insight is that only newly reached cells can lead to more cells, so each cell needs to be expanded once. The brute force looks at old cells again in every scan. I mark a cell when it enters the queue. If I waited until it left the queue, several neighbors could add the same cell.

Part 1 needs no search if the interviewer allows a shortcut. In an open grid a vacuum can reach every cell, because it can walk to the right row and then to the right column. I still write the search, because part 2 then only adds one check to the helper.

**Why it is optimal:** The search is correct for two reasons. It only adds a cell after a legal move from a reached cell, so it adds no wrong cell. For the other direction, take any reachable cell and a path to it. The start is marked. If one cell on the path is marked, it is expanded later, and then the next cell is marked too. So the whole path is marked.

In an open grid the answer has $N$ cells. Writing them down takes $\Omega(N)$ time, so an $O(N)$ worst-case time cannot be improved by more than a constant factor.

**Complexity:** Each cell enters the queue at most once, and each has at most eight neighbors. The time is $O(N)$ and the space is $O(N)$. The blocked cells are kept in a set, so a check takes $O(1)$ expected time. If the grid were huge and the reachable part had only $K$ cells, a set of seen cells would replace the table. The search would then cost $O(K)$, plus $O(K \log K)$ if the output must be sorted.

**Variants:**

- **Final matrix:** Here the order of movement changes the answer, so I simulate the walk with depth-first search. A queue would be wrong, because it jumps between distant cells and a real robot cannot. I use a stack that holds the path back to the start, and each entry remembers which directions are still untried. If the blocker ends the whole walk, I return as soon as the robot tries to enter one. If it ends only the current direction, I skip it, and the result is every reachable cell. The cost is $O(N)$ time and space in both cases.
- **Trace of the example:** From (0,0) the robot moves right to (0,1) and (0,2). It then moves down to (1,2) and (2,2), and left to (2,1). From (2,1) it first tries up, which is the blocker (1,1), so the walk ends. The cells (1,0) and (2,0) stay unvisited.

**Follow-ups:**

1. **Obstacle:** Only the neighbor helper changes. One obstacle cuts the grid only when the grid is a single row or a single column and the obstacle is not at an end. Here is the reason. If the grid has at least two rows and two columns, the cells around the obstacle form a ring, or an unbroken part of a ring at a border. Neighboring cells of that ring touch each other. A path through the obstacle can therefore go around it. So part 2 returns $N - 1$ cells for such a grid, and a test checks this for all sizes from 2 by 2 to 4 by 4.
2. **Two vacuums:** For the union I put both starts into the queue at the beginning. This costs $O(N)$, the same as for one vacuum. If both starts lie in the same connected part, the second vacuum adds nothing. Collision rules do not change which cells can be covered either. Take any cell that is still missing. Call a vacuum that can reach it the first one, and take a shortest path from there. If the second vacuum is not on that path, the first one drives it while the second waits. If the second vacuum is on it, the second one drives the rest while the first waits. This works from every position, so a full plan always exists. The collision rules affect only the time.
3. **Minimum coverage time:** The position alone is not enough now, because the future also depends on what is already clean. The state is (first position, second position, set of visited cells). Each tick is one edge, so breadth-first search finds the fewest ticks. With $K$ cells to cover there are at most $K^2 2^K$ states and at most 81 joint moves from each one, so the joint search takes $O(81 \cdot K^2 2^K)$ time. Before it starts, the function spends $O(N)$ time to find those cells. The exponential part is why the function stops at 10 cells. Two moves meet halfway exactly when their midpoints are equal, and this one test covers both the swap and the crossing diagonals.
4. **Tight diagonals:** The helper refuses a diagonal move when both side cells are blocked. There is a useful fact here. If at least one side cell is open, the robot can replace the diagonal by two straight moves through it. So without squeezing, the reachable set is the same as with only four directions. A stricter rule that refuses a diagonal when even one side is blocked also gives the same set. A test checks the four-direction claim.
5. **Large grids:** The exact search is out of reach there, so I would give up the proof of a minimum. I would split the cells into two connected parts of similar size, one near each vacuum, and sweep each part in a back-and-forth pattern. I would add a rule that one vacuum waits when the two would collide. A simple bound shows how good the plan is. Two cells are clean at the start and each tick adds at most two, so at least $\lceil (K-2)/2 \rceil$ ticks are needed. For one robot, asking for a cover without any repeated cell is the Hamiltonian path problem. That problem is NP-complete for four-direction grids with holes. I have not proved the same for this exact two-robot version, so I would only say that I know no fast exact method.
6. **Unknown map:** I give the start the coordinates (0,0) and run the same depth-first search with real moves. The robot tries a direction. If the move works, it records the new cell and goes on from there. When a cell has no untried direction left, it drives back along the stack. It enters each new cell once and leaves it backward once, so $K$ cells need at most $2(K-1)$ successful moves, plus the failed attempts at walls.

**Pitfalls:**

- If you build the offsets with a double loop and keep (0,0), a cell becomes its own neighbor. A fixed table of eight offsets avoids this.
- In Python, `grid[-1]` reads the last row. Check both bounds before you index.
- A recursive search can pass Python's default recursion limit of 1000 on a grid of about 1000 cells. Use a queue or your own stack.
- Do not use the reachable set as an answer to the coordinated question. It says which cells can be cleaned, and it says nothing about time.
- In the joint search, a state with positions only is wrong. The robot may have to return to a cell, and then the visited set is what differs.
- Check a joint move for all three collisions: the same cell, a swap, and crossing diagonals.
- In the final matrix version, breadth-first search can give a matrix that no single walk produces when a blocker ends the walk.
- Test 1 by 1, a single row, a corner start and a start with all neighbors blocked.

**How to say it in the interview:**

1. "I treat cells as nodes and moves as edges, so part 1 asks for everything connected to the start."
2. "I write the neighbor helper first, with a table of eight offsets and a bounds check. The search uses a queue and marks a cell when it is added."
3. "For the obstacle I add one check to the helper. With two or more rows and columns, one obstacle cannot cut the grid, so I test it on a single row."
4. "Part 3 has two meanings. The union only needs both starts in the queue. A fastest joint plan needs both positions and the visited set in the state. Which one do you want?"
5. "The union is linear in the grid size. The joint plan is exponential in the number of cells, so it fits small grids. For large ones I would split the area and compare with the simple lower bound."
6. "I test one cell, one row, a corner start, blocked neighbors and two obstacles that touch at a corner."
