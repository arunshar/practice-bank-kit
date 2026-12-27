# l011 solution: Robot path in an unknown grid

**Clarifying questions:**

- Which directions does the robot use, absolute ones or its own heading? Does the row number grow downward?
- What counts as explored? Must the robot have stood on the cell, or is a successful wall test enough?
- Does a jump cost anything, and does it change the heading?
- Must the path be shortest, or is any path fine?
- Do I know the target coordinates, or does the robot only notice the target on arrival?
- Should I return moves, cells, or leave the robot standing on the target?

**Brute force:** Try every simple path (a path that repeats no cell) from the start with backtracking, and keep the shortest one. Each step has at most three new directions, so this can take $O(3^V)$ steps for $V$ open cells. It is correct but useless beyond tiny grids.

**Optimal approach:** Run breadth-first search (BFS) and let the robot answer the question "which neighbors are open?". BFS needs neighbors only when it expands a cell, so it never needs the full map.

The key insight concerns the robot, because BFS takes cells from many different places. The next cell in the queue is often far from the robot, and `move_to` closes that gap. A new cell has not been visited yet, so the robot cannot jump straight onto it. Its parent has been visited, so the robot jumps to the parent and takes one step.

1. Take a cell from the queue. If it is not the start, call `move_to(parent)` and then `move(direction)`.
2. The robot now stands on that cell. Test the four directions with `can_move`, and skip neighbors that were already seen.
3. For each new open neighbor, store its parent and the direction, and add it to the queue.
4. Stop when the target is found, and follow the parents back to the start.

The robot does not move during step 2, so the real position and the stored position cannot drift apart there. A common alternative steps into every neighbor at discovery and jumps back each time. It is also correct, but it needs up to two jumps per cell where this version needs one.

**Why it is optimal:** The answer is shortest because BFS expands cells in order of distance from the start. The target is first seen from a cell at the smallest possible distance, so no shorter path exists.

The number of robot calls is also of the best possible order in the worst case. Take a straight corridor of $V$ cells with walls all around it and the target outside. Suppose that an algorithm answers "unreachable" without testing one of the surrounding cells. That cell could be open and could lead through open space to the target, and every earlier test would have given the same result. The algorithm would then be wrong. A corridor has $2V + 2$ surrounding cells, and each call reveals at most one of them, so $\Omega(V)$ calls are needed.

**Complexity:** Let $V$ be the number of open cells that the search discovers.

- BFS takes $O(V)$ time and $O(V)$ space. It makes at most $4V$ wall tests, $V - 1$ jumps and $V - 1$ steps.
- With $V = 10^4$ that is at most 40,000 wall tests.

**Variants:**

1. **Turning robot:** Keep the search unchanged and wrap the robot in a small adapter that offers `can_move`, `move` and `move_to`. The adapter stores the heading and turns the robot before each test or step. It turns right once or twice, or left once, so it never needs three turns. Testing in clockwise order keeps the number of turns low. The bounds stay $O(V)$. If `move_to` reset the heading, only one line in the adapter would change.
2. **Mouse in a maze:** Use A* with the Manhattan distance $h$ to the target as the estimate. A* expands the cell with the smallest $f = g + h$, where $g$ is the number of steps so far.
   - The estimate is safe because each step changes the Manhattan distance by exactly 1, so $h$ never exceeds the true remaining distance. For the same reason, a cell has its final $g$ when it is expanded, and the parent on record at that point has been visited.
   - The code stops when it first sees the target from a cell with $h = 1$. That path costs $g + 1 = f$, and the smallest $f$ in the heap is a lower bound on every remaining path, so the early stop is correct.
   - Time is $O(V \log V)$ because of the heap, and wall tests stay at most $4V$.
   - The worst case is no better than BFS. When the target is unreachable, both visit every reachable cell. The gain appears in open space. On an open 41 by 41 grid with the target 15 columns to the right of the center, a run of this code visited 15 cells with A* and 393 cells with BFS.

**Follow-ups:**

1. **No jump:** BFS alone would now force the robot to walk back and forth between distant cells. Depth-first search fits better, because the next cell is always one step away and the robot undoes each step on the way back. The robot maps the whole reachable area with exactly $2(V - 1)$ steps and at most $4V$ wall tests. The code then runs the same BFS on the stored map with a simulated robot. Finding the target during the depth-first search is not enough, because that first path may not be the shortest. The code uses an explicit stack, since a corridor of $10^4$ cells would break Python's default recursion limit of 1000.
2. **Unknown target coordinates:** The Manhattan estimate is not available, so A* reduces to BFS. The check moves from discovery to arrival, right after the robot steps onto a cell. BFS visits cells in order of distance, so the first arrival still gives a shortest path. The robot visits more cells, because it may have to visit the rest of the target's layer.
3. **Already there or unreachable:** Return `None` for unreachable and keep `[]` for a path of length zero. An alternative is a small result object with a `found` flag. I would raise this early, because the reported contract gives both cases the same value.
4. **Changing walls:** The stored map can become stale, so treat every failed `move` as new information. The simple answer is to update the map and plan again from the current cell. Repeated planning can reuse earlier work with an incremental method such as D* Lite. A shortest path can be promised only for the map as known at planning time. The code here raises `RuntimeError` when a passage that was free becomes blocked, so it never continues with a wrong position.

**Pitfalls:**

- Trusting the search and neglecting the robot wrapper. The source says that most mistakes happen there, so trace the position and heading after every call on a corridor, a dead end and a branch.
- Jumping straight to a cell that was seen but never visited. The mock robot in the tests rejects this.
- Testing the next direction after stepping into a neighbor and forgetting to jump back. The search looks right on paper and reads the wrong walls.
- Forgetting to store the new heading after a turn, or mixing up left and right.
- Marking a cell as seen only when it leaves the queue. The same cell then enters the queue several times.
- Remembering "cell X is a wall" from one failed test. This is wrong when thin walls separate two open cells, so the code stores only open cells.
- In A*, ignoring a cheaper path to a cell that is waiting in the heap. A random test catches this.
- Writing the depth-first survey with recursion, which fails on a long corridor.

**Tests:** The mock robot hides the grid, rejects illegal jumps and stops endless loops. All versions agree with a brute-force relaxation on 500 seeded random grids. The source example is correct as given, and its answer is the only path of length 3.

**How to say it in the interview:**

1. "I want to confirm the interface first. Is a cell explored only after the robot stood on it, and is a jump free?"
2. "This is a shortest path with unit steps on a graph that I discover as I go, so I would use BFS and ask the robot for neighbors."
3. "The risk is that the robot is not where my code thinks it is. I expand a cell by jumping to its parent and taking one step, and then the robot stands still while I test four directions."
4. "I store the parent and direction for each cell, stop when I see the target, and read the path backward. This takes $O(V)$ time, $O(V)$ space and at most $4V$ wall tests."
5. "If the robot turns, I put the heading into an adapter and leave the search alone. I would test with a mock robot on a corridor, a dead end and a branch."
6. "Since I know the target position, A* with Manhattan distance keeps the path shortest and usually visits fewer cells. The worst case is still the whole reachable area."
