# h039: Solution

The base problem matches LeetCode 773. The code is in `solution.py`, and it was written from scratch.

**Clarifying questions:**

- Is the board fixed at 2 by 3, and is the goal fixed? The source says yes to both.
- Does the input always hold each number from 0 to 5 once? The source says yes, and the code still checks it.
- Do you want only the count, or the moves too? The base problem wants only the count.
- What should a solved board return? I return 0.

**Brute force:** Try every sequence of 1 move, then every sequence of 2 moves, and so on. The empty cell has at most 3 neighbors, so depth $d$ costs up to $3^d$ sequences. The hardest board needs 21 moves, so this is far too slow without a memory of visited boards. It also never stops on a board that has no solution, unless you add a depth limit. The test file uses this method only on boards that are at most 7 moves from the goal.

**Optimal approach:** Treat each arrangement of the board as one node in a graph. Two nodes share an edge when one slide turns one arrangement into the other. The question then asks for a shortest path in a graph where every edge costs 1, and breadth-first search (BFS) solves that.

1. Flatten the board into a tuple of six numbers. A tuple can go into a set, and a list cannot.
2. Precompute which flat positions touch each other: 0 touches 1 and 3, 1 touches 0, 2 and 4, 2 touches 1 and 5, and so on.
3. Put the start in a queue with 0 moves, and put it in a `seen` set.
4. Pop a state. Return its move count when it equals the goal.
5. Otherwise, swap the empty cell with each neighbor. Add each new state to `seen` and to the queue with one more move.
6. Return -1 when the queue is empty.

The key insight is that the graph is tiny. It has at most $6! = 720$ nodes, so a plain search is enough and no clever move strategy is needed.

**Why it is optimal:** BFS removes states from the queue in order of their distance from the start. The start has distance 0. When the search removes the states at distance $d$, it adds exactly the unseen states that are one move further, and those have distance $d + 1$. By induction, each state gets its smallest move count. The first time the goal leaves the queue, its count is therefore the answer. When the queue empties, the search has seen every reachable state, so -1 is correct.

The cost of the search is bounded by a constant, because the board size is fixed. A table lookup is faster per query, and variant 2 builds that table.

**Complexity:** Let $n$ be the number of cells. There are at most $n!$ states. Each state has at most 4 neighbors, and copying a state costs $O(n)$, so the time is $O(n \cdot n!)$. The memory is also $O(n \cdot n!)$. For $n = 6$, both are small constants: a search visits at most 360 states.

**Variants:**

1. **Return the moves:** Store, for each state, the previous state and the tile that moved. When the goal is reached, walk back to the start and reverse the list. The cost is the same as the base search.
2. **Answer every board at once:** Run one BFS from the goal. Every move can be undone, so the distance from the goal to a board equals the distance from the board to the goal. The table has 360 entries, and each later query is one dictionary lookup.
3. **Solvable or not, for any size:** Count the inversions, which are pairs of tiles where the larger one comes first in reading order. Ignore the empty cell.
   - A sideways slide does not change the reading order of the tiles.
   - A vertical slide moves one tile past $c - 1$ others, where $c$ is the number of columns. Each tile that it passes changes the inversion count by one.
   - When $c$ is odd, $c - 1$ is even, so the parity of the inversions never changes. The goal has 0 inversions, so a solvable board needs an even count.
   - When $c$ is even, each vertical slide flips the parity, and it also moves the empty cell by one row. The parity of inversions plus the rows below the empty cell never changes. That sum is 0 for the goal, so a solvable board needs an even sum.
   - This argument proves that a board with the wrong parity cannot be solved. The other direction, that the right parity is enough when both sides are at least 2, is a classical theorem (Johnson and Story, 1879). I do not prove it here. The tests confirm it on every 2 by 2, 2 by 3 and 3 by 2 board, and on random 3 by 3 boards.
   - A board with one row or one column is a special case. Tiles cannot pass each other there, so the tiles must already be in order.
   - The code compares all pairs in $O(n^2)$, and a merge sort count would take $O(n \log n)$.
4. **Fewest moves, for any size:** First use variant 3 to reject boards that have no solution. Then run A* search, which picks the state with the smallest value of moves so far plus an estimate of the moves left. The estimate is the sum of the grid distances from each tile to its home cell.
   - Each move slides one tile by one cell, so the estimate never exceeds the true number of moves left. This keeps the answer minimal.
   - The empty cell must stay out of the sum. If it counts, one slide can lower the sum by 2, and the estimate can be too high.
   - A 3 by 3 board has 181,440 reachable states. On the 31-move board in the tests, A* popped 6,958 queue entries in my run.

**Follow-ups:**

1. **How many boards can reach the goal?** There are 720 boards, and exactly 360 can reach the goal. The parity rule rejects half of them, because swapping tiles 1 and 2 pairs each even board with an odd one. The table in variant 2 has 360 entries, so every board with the right parity is reachable. The farthest board is `[[4, 5, 0], [1, 2, 3]]`, at 21 moves.
2. **Millions of queries:** I would build the table from variant 2 once at startup. Each query becomes a lookup, and a missing key means -1. The table is small enough to ship as a constant.
3. **Visiting fewer boards:** The parity check rejects half of all boards before any search starts. For the rest, I could search from both ends and stop when the two searches meet, or I could use A*. On a 2 by 3 board, none of this matters in practice, so I would keep plain BFS.
4. **A 4 by 4 board:** It has $16!/2$ reachable states, which is about $10^{13}$, so BFS cannot store them. I would check parity first. Then I would use IDA*, which runs depth-first searches with a growing limit on moves plus estimate, and needs little memory. Better estimates, such as pattern databases, cut the search further. Finding a shortest solution on $n$ by $n$ boards is NP-hard in general (Ratner and Warmuth), so for large boards I would accept a solution that is not the shortest. `min_moves_any_size` accepts a 4 by 4 board, but it can run out of memory on a hard one.
5. **A cost per tile:** Edges no longer have equal weight, so BFS is wrong. I would use Dijkstra's algorithm with a heap. The costs must not be negative. For A*, I would multiply each tile's grid distance by its cost.
6. **Testing:** I would cover the solved board, a board at one move, and an impossible board. The state space is small, so I would also compare all 720 boards against a second method. Finally, I would replay the returned moves and check that each one is legal and that the last board is the goal.

**Pitfalls:**

- Index 2 and index 3 are next to each other in the flat tuple, but they do not touch on the board. Using `index + 1` without a column check gives 2 for `[[1, 2, 4], [0, 5, 3]]`, and the right answer is 10.
- Mark a state as seen when it enters the queue. Marking it when it leaves the queue gives the right answer but queues duplicates.
- A depth-first search with a `seen` set finds a path, but the path may not be the shortest.
- Joining the cells into a string works for digits 0 to 9 only. On larger boards, `1, 12` and `11, 2` give the same string, so tuples are safer.
- Copy the state before each swap. Changing one shared list corrupts the states that wait in the queue.

**How to say it in the interview:**

1. "I will confirm the board size, the goal, and what to return for a solved board and for an impossible one."
2. "Each arrangement is a node, and each slide is an edge of cost 1. I need a shortest path, so I will use breadth-first search."
3. "There are at most 720 arrangements, so the search is cheap. I will store each one as a tuple in a seen set."
4. "I will write the neighbor lists first, because the end of row one must not touch the start of row two. Then I will write the queue loop."
5. "I will test the solved board, the one-move example, and the impossible example. Then I will trace one board by hand."
6. "If you want more, I can return the moves, precompute every answer from the goal, or use parity and A* for bigger boards."
