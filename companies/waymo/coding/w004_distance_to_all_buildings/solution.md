# w004 solution: Smallest total distance to all buildings

The source gives no sample input, so there is no source example to dispute. All examples in `question.md` are mine, and the tests check each one.

**Clarifying questions:**

- How are empty land, buildings and obstacles encoded? I assume 0, 1 and 2.
- Can a route pass through a building? The report says no.
- Must the house stand on an empty cell? The report says yes.
- Is at least one building guaranteed? If not, I return 0 when an empty cell exists.
- How large is the grid, and about how many buildings does it hold? This decides which side to search from.
- May I change the input grid? I leave it alone by default.

**Brute force:** Run a breadth-first search (BFS) from every empty cell. Add up the distances to the buildings it touches, and discard the cell if it misses any building. With $E$ empty cells, this takes $O(E \cdot mn)$ time and $O(mn)$ space. The test file uses this method as its reference.

**Optimal approach:** Distance is the same in both directions, because every step can be reversed. So I run one BFS from each building and let it spread over empty cells. Two grids collect the results:

- `total[r][c]` is the sum of distances from the buildings that have reached this cell.
- `reached[r][c]` is the number of buildings that have reached this cell.

The answer is the smallest total among empty cells whose count equals the number of buildings $B$. A low total alone proves nothing, because a cell that misses a building adds nothing for it. In `[[0, 1, 0, 0, 1]]`, column 0 has a total of 1, but it reaches only one building. The correct answer is 3.

The code also prunes. When `done` buildings are finished, the next BFS enters only cells whose count equals `done`. Raising the count to `done + 1` also marks the cell as visited, so no separate visited grid is needed. The source describes the same idea with a marker for walkable cells that drops by one after each pass. That version writes the marker into the input grid or a copy of it. If a pass reaches no cell, the answer is -1 and the code stops.

Pruning is safe for the following reason. Split the empty land into connected regions. When a building touches a region, its BFS reaches every cell of that region. So the cells of one region share the same count. A cell that an earlier building missed lies in a region where every cell is disqualified. A shortest route from a building to a cell that still qualifies stays inside that cell's own region, so pruning does not remove any part of it.

Here is a dry run on Example 3, `[[1, 0, 2], [0, 2, 0], [2, 0, 1]]`:

1. The first building reaches `(0, 1)` and `(1, 0)`. Both get a count of 1 and a total of 1.
2. The second building borders `(1, 2)` and `(2, 1)`. Their count is 0 and the pass needs 1, so it enters neither.
3. The second pass reached nothing, so the answer is -1.

**Why it is optimal:** BFS on unit steps visits cells in order of distance, so each value added to a total is a true shortest distance. The minimum is then taken over exactly the cells that qualify.

An algorithm must read all $mn$ cells in the worst case. Take a grid of at least two cells with one building and empty land everywhere else, where the answer is 1. Suppose the algorithm skips one cell. If that cell is empty, turning it into a building makes the answer at least 2 or -1. If that cell is the building, turning it into empty land makes the answer 0. The algorithm would give the same output for both grids, so it would be wrong on one. This proves a bound of $\Omega(mn)$.

The method matches that bound when $B$ is a constant. I do not claim that $O(B \cdot mn)$ is the best possible for every $B$. Follow-up 1 gives a better bound when buildings outnumber empty cells.

**Complexity:** Time is $O(B \cdot mn)$ in the worst case, plus $O(mn)$ to read the grid. Extra space is $O(mn)$ for the two grids, the building list and the queue.

**Variants:** The source reports no variants, and both of these are mine.

- **Variant 1, all best cells:** The same two grids already hold the answer. Find the minimum and list every qualifying cell that has it. The complexity does not change.
- **Variant 2, routes may cross anything:** The distance becomes $|r - r'| + |c - c'|$, so the row part and the column part separate. Count the buildings in each row and in each column. The total cost for row 0 is a direct sum. One step down adds 1 for each building at or above the old row and subtracts 1 for each building below it. Columns work the same way. The answer is the minimum of `row_cost[r] + col_cost[c]` over empty cells. This takes $O(mn)$ time and $O(m + n)$ extra space.

**Follow-ups:** The source reports no follow-ups, and I wrote these for practice.

1. **Far more buildings than empty cells:** I would run the BFS from each empty cell and count the distinct buildings it touches. Choosing the smaller side gives $O(\min(B, E) \cdot mn)$ time. The code keeps only the building side, because it is the version to write in the interview.
2. **Stopping early:** The count check already keeps later passes out of dead regions, and an empty pass ends the run. I would also start with the building that has the fewest open neighbors, because it may rule out more land. That ordering is a heuristic, and it does not improve the worst case.
3. **Cell-dependent costs:** I would replace BFS with Dijkstra's algorithm, which takes $O(B \cdot mn \log(mn))$ time with a binary heap. Costs must not be negative. Direction now matters. If the cost is paid on entering a cell, then a search that starts at the building must charge the cost of the cell it leaves, because the real trip goes the other way.
4. **Adding a building:** If it replaces an obstacle, old routes stay the same. One more BFS updates the two grids. If it replaces an empty cell $x$, it may also block old routes. I would then keep one full distance grid per building, without pruning, at $O(B \cdot mn)$ space. A building's grid stays valid if every neighbor of $x$ that is one step farther has another neighbor at the same distance as $x$. I would rerun the BFS only for buildings that fail this check, and run one BFS from the new building.
5. **Very large maps:** The passes are independent when pruning is off, so they can run in parallel and their grids can be added. An exact pruning method also exists. The Variant 2 total of a cell is never larger than its real total. I would visit empty cells from the lowest such bound upward, run one BFS per cell, and stop when the next bound is at least the best real total. This helps when obstacles are sparse, but its worst case is no better.

**Pitfalls:**

- The minimum total is wrong without the count check. This is the most common error.
- A BFS that enters other buildings gives routes that are too short. A building may only start a pass.
- Marking a cell when it leaves the queue, and not when it enters, adds its distance more than once.
- Python accepts index -1, so a missing lower bound check makes routes wrap around the border without an error.
- A visited grid that is not reset between buildings breaks the second pass. The rising count avoids that problem.
- Recursion is the wrong tool here. Depth-first search does not give shortest distances, and a long corridor would pass Python's recursion limit.

**How to say it in the interview:**

1. "I will confirm the cell codes, that routes use only empty land, and that the house needs an empty cell."
2. "The direct method searches from every empty cell. Distances are symmetric, so I can search from each building and add the results up per cell."
3. "I keep a distance sum and a count per cell. Only a cell with a count equal to the number of buildings can win, and that also gives me the -1 case."
4. "The count doubles as the visited mark. Pass k enters only cells that all earlier buildings reached, which is safe because a missed cell sits in a region that is already out."
5. "Time is buildings times cells, and space is linear in the cells. If empty cells are fewer than buildings, I would search from the empty side."
6. "I will test a cell walled off from one building, a split map that returns -1, and a 3 by 3 grid that I can trace by hand."
