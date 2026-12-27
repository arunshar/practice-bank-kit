# f003 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 54 of the 60 tests. Bug 1 causes three of the failures, Bug 2 causes the other three, and Bug 3 is silent.

## The bugs

**Bug 1:** `NearestTargetStream.push`, line 287, uses `<` where the rule needs `<=`, so some answers come out too late.

- **What is wrong:** Let `L` be the latest target, `t` the number of values received, and `i` an open position. The earliest possible new target is at index `t`. The answer `i - L` is final when `i - L <= t - i`, because a new target at equal distance does not change it. The candidate waits in the case of a tie. The distances are correct, but the contract says that each answer comes out as soon as no future value can change it.
- **Minimal input:** Build `s = NearestTargetStream("c")`, then run `s.push("c")` and `s.push("a")`.
- **Wrong output:** The second call returns `[]`. The answer `(1, 1)` appears only at the next value or at `finish()`.
- **Right output:** The second call returns `[(1, 1)]`.
- **Caught by:** `StreamTests.test_example`, `StreamTests.test_finish_reports_open_answers` and `StreamTests.test_random_answers_are_right_and_as_early_as_possible`
- **Fix:**

```diff
-            while self._pending - self._latest < self._size - self._pending:
+            while self._pending - self._latest <= self._size - self._pending:
```

- **Why an LLM makes this mistake:** The phrase "closer to the old target than to any new one" translates directly to `<`. All final distances stay correct, so a check that only compares the complete list of answers does not show the delay.

**Bug 2:** `best_assignment`, lines 341 to 346, breaks ties toward the larger cake index.

- **What is wrong:** The walk back takes cake `j` whenever taking it reaches the best total. When skipping cake `j` gives the same total, the tie rule asks for the skip, because the list of cakes must be the smallest one. The total distance is still the best possible, but the mapping is wrong. `assigned_cake` returns the same wrong cake.
- **Minimal input:** `best_assignment([2, 1, 2])`
- **Wrong output:** `{1: 2}`
- **Right output:** `{1: 0}`
- **Caught by:** `AssignmentTests.test_ties`, `AssignmentTests.test_four_people_five_cakes` and `AssignmentTests.test_random_against_brute_force`
- **Fix:** Take cake `j` only when skipping it would cost more.

```diff
     while i > 0:
-        person, cake = people[i - 1], cakes[j - 1]
-        if cost[i][j] == cost[i - 1][j - 1] + abs(person - cake):
-            chosen[person] = cake
+        if cost[i][j] != cost[i][j - 1]:
+            chosen[people[i - 1]] = cakes[j - 1]
             i -= 1
         j -= 1
```

- **Why an LLM makes this mistake:** The usual way to recover a choice from a table is to ask whether taking the item explains the value. That gives some best answer, and most problems accept any of them. The tie rule is in the assumptions of `question.md`, far from the description of the follow-up, and the docstring of the candidate does not mention it.

**Bug 3:** `shortest_path`, lines 177 to 187, marks a cell as visited when it leaves the queue. It should mark the cell when it enters the queue.

- **What is wrong:** A cell can enter the queue once from every neighbor in the layer before it, and each copy adds its own copies of the next layer. The number of copies of a cell equals the number of shortest paths from the start to that cell. That number grows exponentially with the side of an open grid. The returned path is still a shortest path, but the docstring promises O(rows * cols) time. An open 11 by 11 grid already takes 520,676 dequeues, and each extra row and column multiplies the work by almost 4. An open 30 by 30 grid does not finish in practice.
- **Minimal input:** `shortest_path([[0] * 3 for _ in range(3)], (0, 0), (2, 2))`, while you count the calls to `queue.popleft()`. A larger open grid makes the effect easy to see.
- **Wrong output:** The search makes 14 dequeues for 9 cells. For an open 9 by 9 grid it makes 35,750 dequeues for 81 cells.
- **Right output:** Each cell leaves the queue at most once, so the counts are 9 and 81. The path has 5 cells for the small grid and 17 cells for the larger one.
- **Caught by:** silent: no existing test catches it. The random grids have at most 6 rows and 6 columns, and the only long input is a corridor with one row, where each cell has one shortest path.
- **Fix:**

```diff
-    visited: set[Cell] = set()
+    visited: set[Cell] = {start}
     queue = deque([start])
     while queue:
         cell = queue.popleft()
         if cell == target:
             break
-        visited.add(cell)
         for near in _neighbors(grid, cell):
             if near not in visited and grid[near[0]][near[1]] == 0:
+                visited.add(near)
                 parent[near] = cell
                 queue.append(near)
```

- **Why an LLM makes this mistake:** Depth-first search and Dijkstra's algorithm often mark a node when it is removed, and that habit carries over to breadth-first search. The results are correct on every small example, so nothing looks wrong. The other searches in the same file mark a cell when they add it, so comparing them exposes the bug.

This test catches Bug 3. Add the helper class at the top level of `test_solution.py` and the method to `PathTests`. It counts reads of the grid, so it does not depend on the speed of the machine.

```python
class CountingRow(list):
    reads = 0

    def __getitem__(self, index):
        CountingRow.reads += 1
        return super().__getitem__(index)

# Inside PathTests:
def test_open_grid_reads_each_cell_a_few_times(self):
    size = 9
    grid = [CountingRow([0] * size) for _ in range(size)]
    CountingRow.reads = 0
    path = shortest_path(grid, (0, 0), (size - 1, size - 1))
    self.assertEqual(len(path), 2 * size - 1)
    self.assertLess(CountingRow.reads, 10 * size * size)
```

## Code that looks suspicious but is correct

- `overwrite_with_distances` uses `rows + cols` as its large value. A real distance is at most `rows + cols - 2`, so the two cannot be confused.
- `_search_from_bathrooms` skips the neighbors of a desk when `desks_block` is true. The desk already has its distance at that point.
- `closest_pairs_first` leaves old entries in the heap. The check against `taken` discards them, and each pair that leaves adds at most one new entry.
- `nearest_target_distances` is called on validated cells and also on any other values. It needs no validation of its own, because the question allows any value there.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output. For Bug 3, a count of the work or a grid that does not finish is a valid proof.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found and proved. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each function with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
