# l011 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. The candidate passes 15 of the 18 tests.

**Bug 1:** `shortest_path`, line 90 (`visited.add(neighbor)`).

- **What is wrong:** The code marks a neighbor as visited before it asks the robot whether the step is free. One blocked step therefore removes the cell from the whole search. The question allows a thin wall between two open cells, so the same cell may still be reachable from another side. The turning version and the no-jump version call `shortest_path`, so they give the same wrong answer.
- **Minimal input:** The grid is `["ST", ".."]`, with a thin wall between `(0, 0)` and `(0, 1)`. The start is `(0, 0)` and the target is `(0, 1)`.
- **Wrong output:** `[]`
- **Right output:** `["D", "R", "U"]`
- **Caught by:** `EdgeTests.test_thin_wall_between_open_cells` and `RandomTests.test_against_brute_force`.
- **Fix:**

```diff
             if neighbor in visited:
                 continue
-            visited.add(neighbor)
             if not robot.can_move(direction):
                 continue
+            visited.add(neighbor)
             parent[neighbor] = (cell, direction)
```

- **Why an LLM makes this mistake:** Most grid problems draw every wall as a full cell. In those problems a blocked cell is blocked from every side, so the early mark is correct and saves some tests. The model repeats that pattern and misses the assumption about thin walls.

**Bug 2:** `shortest_path_turning`, line 132 (`if heading not in DIRECTIONS`).

- **What is wrong:** `DIRECTIONS` is the string `"URDL"`, and `in` on a string tests for a substring. The empty string and pieces such as `"UR"` pass the check. The adapter then stores the index of the first letter as the heading, and that may differ from the robot's real heading. A value that is not a string raises `TypeError`, but the question asks for `ValueError`.
- **Minimal input:** The grid is `["ST"]`, the robot really faces `"R"`, and the caller passes the heading `"UR"`.
- **Wrong output:** `[]`, which claims that the target is unreachable.
- **Right output:** The call raises `ValueError`.
- **Caught by:** `EdgeTests.test_bad_heading`, through the values `""`, `"UR"`, `None` and `0`.
- **Fix:**

```diff
-    if heading not in DIRECTIONS:
+    if heading not in tuple(DIRECTIONS):
         raise ValueError(f"heading must be one of U, R, D, L, got {heading!r}")
```

- **Why an LLM makes this mistake:** A string of letters looks like a set of letters, and `x in "URDL"` works for every valid value. The model checks the normal values and one bad letter such as `"N"`, and all of them behave correctly.

**Bug 3:** `shortest_path_guided`, lines 151, 153 and 172 (the heap entries).

- **What is wrong:** The heap breaks ties on `f` by insertion order, so the oldest cell wins. In open space every cell in the rectangle between the start and the target has the same `f`. The search then goes through that rectangle layer by layer, as breadth-first search would. The path is still shortest, but the variant also says that the code should visit few cells. A tie should go to the cell with the smaller estimate.
- **Minimal input:** The grid is an open 3 by 3 field, with the start at `(0, 0)` and the target at `(2, 2)`.
- **Wrong output:** The path has 4 moves, and the robot stands on 7 cells.
- **Right output:** The path has 4 moves, and the robot stands on 4 cells. On an open 20 by 20 field from corner to corner, the counts are 398 cells for the candidate and 38 cells after the fix.
- **Caught by:** silent: no existing test catches it. `SizeTests.test_guided_visits_fewer_cells` puts the target in the same row as the start. Only the cells of that row share the smallest `f`, so the tie rule never matters there.
- **Fix:**

```diff
-    heap = [(heuristic(start), next(order), start)]
+    heap = [(heuristic(start), heuristic(start), next(order), start)]
     while heap:
-        _, _, cell = heapq.heappop(heap)
+        _, _, _, cell = heapq.heappop(heap)
```

```diff
-            heapq.heappush(heap, (new_cost + heuristic(neighbor), next(order), neighbor))
+            estimate = heuristic(neighbor)
+            heapq.heappush(heap, (new_cost + estimate, estimate, next(order), neighbor))
```

- **Why an LLM makes this mistake:** Many A* examples put a counter in the heap entry so that Python never compares two nodes. The model copies that habit. The counter is harmless for correctness, so nothing in the returned path shows the extra work.
- **Test that catches it:** Add this method to `SizeTests`.

```python
    def test_guided_stays_narrow_on_a_diagonal(self):
        rows = ["." * 20 for _ in range(20)]
        rows[0] = "S" + "." * 19
        rows[19] = "." * 19 + "T"
        world = World(rows)
        robot = JumpingRobot(world)
        path = shortest_path_guided(robot, world.start, world.target)
        self.assertEqual(len(path), 38)
        self.assertLessEqual(len(robot.explored), 2 * len(path))
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the wrong line and the reason.
- Give 1 point for a concrete failing input with the expected and the actual output. For Bug 3 the output is the number of visited cells.
- Give 1 point for a small fix that keeps every other test green.

A score of 8 or 9 is strong, and it needs the silent bug. A score of 5 to 7 is acceptable, and it usually means that the reader relied on the failing tests. A score below 5 means that you should repeat the card after a few days. Take away 1 point for each reported bug that is not real, such as a claim that the early return in the guided search breaks the shortest path.
