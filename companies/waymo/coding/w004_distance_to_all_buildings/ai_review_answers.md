# w004 AI review answers

The candidate contains 3 planted bugs. The existing tests catch 2 of them, and 1 is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_totals`, lines 66 to 68, keeps houses that cannot reach every building.

- **What is wrong:** The loop starts from the cells that the first building reaches, and it adds each later distance only where that distance exists. A cell that a later building misses stays in `totals` with a sum that is too small. The early return handles only a building with no open neighbor, so it does not cover a map that is split into parts.
- **Minimal input:** Use `[[0, 1, 0, 1]]`. Column 0 touches the first building and cannot reach the second one.
- **Wrong output:** `shortest_total_distance` returns `1`, and `best_house_cells` returns `[(0, 0)]`.
- **Right output:** `shortest_total_distance` returns `2`, and `best_house_cells` returns `[(0, 2)]`.
- **Caught by:** `test_example_2_walled_off_cell`, `test_example_3_split_map`, `test_routes_do_not_cross_buildings`, `test_lowest_partial_sum_does_not_win`, `test_building_order_does_not_matter`, `test_best_cells_lists_all_ties` and `test_random_against_brute_force`.
- **Fix:** Keep only the cells that both maps contain.

```diff
-        for cell, steps in dist.items():
-            if cell in totals:
-                totals[cell] += steps
+        totals = {cell: total + dist[cell]
+                  for cell, total in totals.items() if cell in dist}
```

- **Why an LLM makes this mistake:** The check `if cell in totals` looks like a set intersection, but it filters only one side. The model also tends to picture one connected map, where every building reaches every empty cell and the code is correct.

**Bug 2:** `shortest_total_distance_open`, line 129, ignores the rule that the house must stand on an empty cell.

- **What is wrong:** The code takes the best row and the best column separately. The cell where they cross may hold a building or an obstacle. The function checks only that some empty cell exists.
- **Minimal input:** Use `[[1, 0]]`. The best row and the best column cross on the building.
- **Wrong output:** The function returns `0`.
- **Right output:** The function returns `1`.
- **Caught by:** `test_open_routes_cross_everything` and `test_random_against_brute_force`.
- **Fix:** Add the two costs for each empty cell, and take the minimum over those cells.

```diff
-    return min(_line_costs(per_row)) + min(_line_costs(per_col))
+    row_cost, col_cost = _line_costs(per_row), _line_costs(per_col)
+    return min(row_cost[r] + col_cost[c] for r, c in _cells_of(grid, EMPTY))
```

- **Why an LLM makes this mistake:** Splitting a Manhattan distance into a row part and a column part is a well-known trick. In its usual form the meeting point may be any cell, so the model copies the last step too. The docstring then gives a confident reason that leaves out the rule.

**Bug 3:** `shortest_total_distance`, line 81, uses an upper limit that is too low, so it can report `-1` for a map that has an answer.

- **What is wrong:** The limit assumes that no distance is larger than `rows + cols`. That holds for a straight walk on an open grid. Obstacles can force a route that visits a large share of the cells. When the best total is at or above the limit, the function returns `-1`.
- **Minimal input:** Use this 7 x 7 map. It is the smallest square map with one winding corridor and a building at each end that shows the bug.

```
grid = [[1, 0, 0, 0, 0, 0, 0],
        [2, 2, 2, 2, 2, 2, 0],
        [0, 0, 0, 0, 0, 0, 0],
        [0, 2, 2, 2, 2, 2, 2],
        [0, 0, 0, 0, 0, 0, 0],
        [2, 2, 2, 2, 2, 2, 0],
        [1, 0, 0, 0, 0, 0, 0]]
```

- **Wrong output:** `shortest_total_distance` returns `-1`, because the limit is `(7 + 7) * 2 + 1 = 29`. The code also contradicts itself, because `best_house_cells` returns 29 cells for the same map.
- **Right output:** `shortest_total_distance` returns `30`. The corridor has 31 cells, so the two buildings are 30 steps apart, and every empty cell between them has a total of 30.
- **Caught by:** silent: no existing test catches it. The random grids have at most 6 rows and 6 columns, which leaves little room for a long detour. The long corridor test is a straight line, so its total stays below the limit.
- **Fix:** Remove the limit and let an empty result mean `-1`.

```diff
-    # Start above the largest total that a house can have on this grid.
-    limit = (rows + cols) * len(buildings) + 1
-    best = limit
-    for total in _totals(grid, buildings).values():
-        best = min(best, total)
-    return best if best < limit else -1
+    return min(_totals(grid, buildings).values(), default=-1)
```

After this change `rows` and `cols` are unused, so the call can become `_validate(grid)`.

- **Why an LLM makes this mistake:** Many grid solutions start from a large number and compare with it at the end. A limit computed from the grid looks more careful than `float("inf")`, and the comment states the false claim as a fact. The claim is true for Manhattan distance, which is easy to confuse with walking distance around obstacles.

This test method catches the silent bug. Add it to the `EdgeCases` class:

```python
    def test_winding_corridor_is_longer_than_rows_plus_columns(self):
        grid = [[1, 0, 0, 0, 0, 0, 0],
                [2, 2, 2, 2, 2, 2, 0],
                [0, 0, 0, 0, 0, 0, 0],
                [0, 2, 2, 2, 2, 2, 2],
                [0, 0, 0, 0, 0, 0, 0],
                [2, 2, 2, 2, 2, 2, 0],
                [1, 0, 0, 0, 0, 0, 0]]
        self.assertEqual(shortest_total_distance(grid), 30)
        self.assertEqual(len(best_house_cells(grid)), 29)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the bug and its line.
- Give 1 point for a small failing input with the correct expected output.
- Give 1 point for a fix that is correct and does not break another test.

A score of 8 or 9 is strong, because it needs real work on the silent bug. A score of 5 to 7 is a pass, and it usually means that the two bugs with failing tests were handled well. A score of 4 or less means that you should repeat the card after a few days. Take away 1 point for each correct piece of code that you report as a bug without a failing input.
