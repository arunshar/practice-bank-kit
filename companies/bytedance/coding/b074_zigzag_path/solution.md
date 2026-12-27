# b074 solution: longest zigzag path in a grid

**Clarifying questions:**

- Can the path use a cell twice? This is the most important question, because it decides whether the answer is finite. I assume that it cannot.
- Do moves go in all four directions, or only right and down? I solve four directions and keep the other version as a variant.
- How large is the grid? An exact answer with four directions needs a small grid.
- Do equal neighbours end the path? The word strictly suggests that they do.
- Does the length count cells or moves? I count cells.

**Brute force:** Start at each cell and try every step that reaches an unused cell and reverses the last direction. Record the longest path, and undo each step on the way back. The first step has at most 4 choices and each later step has at most 3. With $N = mn$ cells the time is therefore $O(N \cdot 3^{N})$, and the space is $O(N)$. The tests check the solution against a short version of this method.

**Version to type under time pressure:** This is the plain backtracking that the reported candidate used. It is correct for the base problem. Here `step` is 1 for a rise, -1 for a fall and 0 for equal values, and `last` is 0 before the first step.

```python
def longest_zigzag_short(grid):
    rows, cols = len(grid), len(grid[0]) if grid else 0
    used = set()

    def extend(r, c, last):
        used.add((r, c))
        best = 1
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in used:
                step = (grid[nr][nc] > grid[r][c]) - (grid[nr][nc] < grid[r][c])
                if step and step != last:
                    best = max(best, 1 + extend(nr, nc, step))
        used.remove((r, c))
        return best

    return max((extend(r, c, 0) for r in range(rows) for c in range(cols)), default=0)
```

The function does not check its input. It is recursive, so a path of about 1000 cells passes Python's default recursion limit. Say both points aloud.

**Hand trace:** Take `[[1, 2, 3], [6, 5, 4], [7, 8, 9]]` and try both first directions.

| First step | One longest path (values) | Cells as (row, column) | Comparisons | Length |
|---|---|---|---|---|
| Rise | `7, 8, 5, 6, 1, 2` | (2,0), (2,1), (1,1), (1,0), (0,0), (0,1) | `7 < 8 > 5 < 6 > 1 < 2` | 6 |
| Fall | `2, 1, 6, 5, 8, 7` | (0,1), (0,0), (1,0), (1,1), (2,1), (2,0) | `2 > 1 < 6 > 5 < 8 > 7` | 6 |

The two paths use the same cells in opposite order. A path with an even number of cells that starts with a rise ends with a rise, so its reverse starts with a fall.

**Optimal approach:** I keep the backtracking, but I first split the grid into small independent parts.

1. Colour the cells like a chessboard, black where row plus column is even. Every step changes colour.
2. Suppose that a step goes from a black cell up to a white cell. The next step goes from white to black and must fall, so that black cell is lower than the white one too. This repeats along the whole path.
3. The key insight follows. On one path, either every step joins a lower black cell to a higher white cell, or every step joins a higher black cell to a lower white cell. The reverse also holds, because a simple path that uses only one kind of step alternates by itself.
4. So I put each unequal pair of neighbours into one of two graphs, `black_low` or `black_high`. The answer is the longest simple path in either graph, and the last direction disappears from the state.
5. Each graph breaks into connected components, and a path stays inside one component. When a component is a tree, its longest path is its diameter, and two BFS runs find it in linear time.
6. In a component with cycles, I backtrack with two limits. First, a path with alternating colours has at most $2 \min(b, w) + 1$ cells when the component has $b$ black and $w$ white cells. Second, at each step I count the unused cells that are still reachable, and I leave the branch when they cannot beat the best path.

In an interview I would write the short version above first. I would then add the graph split and the limits as time allows.

**Why it is optimal:** The method is exact. Steps 2 and 3 show that zigzag paths and simple paths in the two graphs are the same objects. Both limits are true upper bounds, so a skipped branch cannot hold a longer path.

I do not claim that its running time is the best possible, but close variants are known to be hard. Take the variant with walls, and fill the open cells with 0 on black and 1 on white. Every simple path is now a zigzag path. The answer equals the number of open cells exactly when the open cells have a Hamiltonian path, which is a path through all of them. That problem is NP-complete for grid graphs (Itai, Papadimitriou and Szwarcfiter, 1982), so the variant with walls is NP-hard.

The fixed-start variant is hard even without walls. Give each blocked cell the value of the other colour, so it equals all its open neighbours and a path from an open cell cannot enter it. Asking about every open start then decides the Hamiltonian path problem. I have not proved hardness for the exact base problem, where the start is free and there are no walls. In that case the blocked cells could form a longer path of their own.

**Complexity:**

- **Split and trees:** Building the graphs and solving all tree components takes $O(N)$ time and space.
- **Components with cycles:** A component with $k$ cells costs at most $O(k^2 \cdot 3^{k})$, because each step also counts the reachable cells in $O(k)$. The limits cut the work in practice, but I have no better worst-case bound.
- **Space:** The search uses $O(N)$, and it uses an explicit stack. All starts share one array of used cells. A new array for each start would add $O(N)$ time per start, which is slow on a large grid with many small components.
- **Measured time:** Full chessboards of 0 and 1 up to 8 by 8 took under a millisecond each. For twenty 8 by 8 grids with random values from 0 to 99, the median was about 0.1 seconds, but the slowest took 15.7 seconds. Twenty random 10 by 10 grids did not finish in 110 seconds. The times vary a lot between grids of the same size, so size alone does not predict them.
- **Alternative:** A DP over (set of used cells, last cell) takes $O(2^{k} \cdot k)$ time and memory for a component. Its time bound is better than mine, but at 25 cells it already has about 800 million states.

**Variants:**

1. **Right and down only:** A path cannot return to a cell, so the pairs (cell, last direction) have no cycle and a DP is exact. Let `rise` be the longest path that ends at a cell with a rise, and let `fall` be the same with a fall. Then `rise` is 1 plus the largest `fall` of a smaller cell above or to the left, and `fall` is the mirror case. A cell without such a neighbour has 1. The time is $O(mn)$ and the extra space is $O(n)$, because one row of results is enough.
   - The time bound cannot be improved for grids with at least two cells. On a grid of equal values the answer is 1. If an algorithm skips a cell, that cell could differ from its neighbours and make the answer at least 2.
2. **Revisits allowed:** If two neighbours are unequal, the path can step between them forever, and the changes alternate. The length then has no limit. If all neighbours are equal, no step is possible and the answer is 1. One scan decides this in $O(mn)$.
3. **Fixed start:** I run the same search from the given cell in each of the two graphs and keep the longer result. The first step decides which graph the path uses. The tree shortcut is not used here.
4. **Return the path:** The search already holds the current path, so I copy it each time it sets a new record. The base function returns the length of that path.
5. **Walls:** I leave out every pair that touches a wall when I build the two graphs, and I do not start on a wall. Nothing else changes.

**Follow-ups:**

1. **Cache on (cell, last direction):** The source suggests this cache and gives $2mn$ states and $O(mn)$ time. The cache is wrong when cells cannot repeat, because the best continuation depends on which cells are already used. In `[[0, 2], [1, 1]]` the answer is 4, by `1, 0, 2, 1`. Scan the starts in row order and cache each result. The start at 2 steps down to 0 while the 2 is in use, so it stores a short result for "0, reached by a fall". The start at the bottom-left 1 later reads that result, and the method reports 3. Without the used set, the search does not end, because the states of two unequal neighbours form a cycle.
2. **A rule that makes it correct:** The state graph must have no cycle. Right and down moves give this. A rule that each move must go to a cell with a later time stamp would also give it.
3. **Polynomial algorithm:** I do not expect one. The variants with walls or with a fixed start are NP-hard, by the argument above. When one side of the grid is short, a DP can sweep cell by cell and store how the path crosses the frontier. Its cost is exponential only in the short side.
4. **Longest increasing path:** There the values rise at every step, so a path cannot return to a cell and one cached number per cell is enough. That gives $O(mn)$. Zigzag values go up and down, so this protection is gone.
5. **Changed rules:** To count moves, I subtract 1 from the length of a path that has at least one cell. If equal neighbours were allowed, I would ask whether an equal step counts as a rise, a fall or either one. If it may count as either one, I add the equal pairs to both graphs.
6. **A grid of 1000 by 1000:** I first ask whether the moves can be limited to right and down, because the DP then does constant work for each of the million cells. If they cannot, I still solve all tree components exactly. For the other components I run a search with a time limit, and I report the path together with the upper bound from the colour count.

7. **Under 20 minutes:** I write the short backtracking version first and run it on a 2 by 2 grid. I check the bounds, the used set and the two comparisons before anything else. I describe the graph split aloud and code it only if time remains.
8. **Hand trace:** The answer is 6 in both cases, as the table above shows. A rise first gives `7, 8, 5, 6, 1, 2`, and a fall first gives `2, 1, 6, 5, 8, 7`.

**Pitfalls:**

- Trusting the cache on (cell, last direction) with four directions gives wrong answers or an endless search.
- Forgetting to release a cell on the way back makes later paths too short.
- Comparing with `>=` lets equal neighbours join the path.
- Fixing the first direction as a rise misses the paths that begin with a fall.
- A recursive search on a strip with 5000 cells passes Python's default recursion limit of 1000. The code in `solution.py` uses an explicit stack. The short version above and the brute force in the tests are recursive.
- Spending the round on the faster method and finishing no working code is a real risk, because the resume talk leaves little time.
- A negative start index would silently read from the other end of a Python list, so the code rejects it.

**How to say it in the interview:**

1. "First I want to settle whether a cell can be used twice. If it can, any two unequal neighbours give a path without end, so I will assume that it cannot."
2. "The simple solution is backtracking with a used set and the last direction. It is exponential, and I will write it first."
3. "A cache on cell and direction looks natural, but it ignores the used cells. Here is a 2 by 2 grid where it fails."
4. "If the moves were only right and down, that cache would be exact and the cost would be $O(mn)$. Is that the version you want?"
5. "For four directions I can remove the direction from the state. On a chessboard colouring, the black cells of a path are all low or all high, so I split the pairs into two graphs."
6. "I then solve trees by their diameter and search the rest with upper bounds. I test one cell, equal cells, a strip and random small grids against the brute force."
