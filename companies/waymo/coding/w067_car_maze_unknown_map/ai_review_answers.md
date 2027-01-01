# w067 AI review answers

The candidate has three planted bugs, and the tests catch all of them. Six of the 16 tests fail. `find_path` is correct.

**Bug 1:** `_layered_search`, line 81 (`if neighbor not in visited`).

- **What is wrong:** The code marks a position as visited only when it leaves the queue. A position that is still waiting can therefore get a new parent, and the later parent may be one step farther from the start. The path is then too long. The same position can also enter the queue several times.
- **Minimal input:** The links are `s -> a, b` and `a -> b`. The start is `s` and the goal is `b`.
- **Wrong output:** `["s", "a", "b"]`
- **Right output:** `["s", "b"]`
- **Caught by:** `SearchTests.test_random` and `AdversarialTests.test_every_position_sees_every_other`.
- **Fix:**

```diff
-            if neighbor not in visited:
+            if neighbor not in parent:
                 parent[neighbor] = position
                 queue.append(neighbor)
```

- **Why an LLM makes this mistake:** The same late mark is harmless in many counting tasks. On a grid with two-way roads it is harmless too. Two neighboring cells never have the same distance from the start there, so a later parent is as good as the first one. Examples on a grid pass, and only a map with a triangle shows the bug.

**Bug 2:** `_layered_search`, line 76 (`len(visited) >= max_visits`).

- **What is wrong:** The code counts the present visit first and then raises when the count equals the limit. The last allowed visit is never used. A limit of 1 always fails. The code also raises when the whole maze was visited with exactly the allowed number of visits, and the right answer is then `None`.
- **Minimal input:** The maze has one position, which is the start and a goal. The limit is 1.
- **Wrong output:** The call raises `VisitLimitReached`.
- **Right output:** `[(0, 0)]`
- **Caught by:** `LimitTests.test_limit_boundaries`.
- **Fix:** Test the limit before the visit is counted.

```diff
-        visited.add(position)
         if max_visits is not None and len(visited) >= max_visits:
             raise VisitLimitReached(f"stopped after {len(visited)} visits")
+        visited.add(position)
```

- **Why an LLM makes this mistake:** "Add, then compare with the limit" is a common shape for a guard. The model does not test the two exact cases, where the goal is the last visit or the maze ends at the limit.

**Bug 3:** `drive_to_goal`, line 132 (`route.append(target)`).

- **What is wrong:** The route records every cell that the car enters, and this includes the way into a dead end and the way back. The question asks for a path without the dead ends. The car itself ends on the right cell.
- **Minimal input:** The maze is the single row `GS.`.
- **Wrong output:** `[(0, 1), (0, 2), (0, 1), (0, 0)]`
- **Right output:** `[(0, 1), (0, 0)]`
- **Caught by:** `DriveTests.test_examples`, `DriveTests.test_random` and `AdversarialTests.test_neighbors_that_are_read_late`.
- **Fix:** Remove the dead end and its parent from the route before the car drives back. The next line adds the parent again.

```diff
             target = came_from[cell]
             if target is None:
                 return None
+            del route[-2:]
         _drive(car, cell, target)
         route.append(target)
```

- **Why an LLM makes this mistake:** The word "route" fits both a log of the trip and the final path. The code is a correct log, so it looks right in review until someone draws a dead end.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the wrong line and the reason.
- Give 1 point for a concrete failing input with the expected and the actual output.
- Give 1 point for a small fix that keeps every other test green.

A score of 8 or 9 is strong. A score of 5 to 7 is acceptable, and it usually means that the reader relied on the failing tests. A score below 5 means that you should repeat the card after a few days. Take away 1 point for each reported bug that is not real.
