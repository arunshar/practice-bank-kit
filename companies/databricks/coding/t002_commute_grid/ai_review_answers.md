# t002 AI review answers

This card has 3 planted bugs. The existing tests catch two of them, and one is silent. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `find_optimal_commute`, line 105. The time tie is broken by the cost per block.

- **What is wrong:** The ranking tuple holds `costs[mode]`, which is the price of one block. The rule compares the total cost of the trip, which is `blocks * costs[mode]`. The time in the same tuple is multiplied correctly, so the line looks right at a glance.
- **Minimal input:** `find_optimal_commute(["S1D", "222"], ["taxi", "bus"], [6, 2], [2, 1])`
- **Wrong output:** `"bus"`
- **Right output:** `"taxi"`. Both modes need 6 minutes. The taxi costs 2 dollars in total, and the bus costs 3.
- **Caught by:** `BaseProblem.test_time_tie_goes_to_lower_total_cost` and `BaseProblem.test_all_four_modes_and_a_late_winner`. The random test of the base function does not catch it with its current seed.
- **Fix:**

```diff
-        candidate = (blocks[cell] * times[mode], costs[mode], mode)
+        candidate = (blocks[cell] * times[mode], blocks[cell] * costs[mode], mode)
```

- **Why an LLM makes this mistake:** The prompt says that the lower cost wins, and a list named `costs` is in scope. The model matches the word to the variable and does not check the unit. Example 2 in the question also passes with the wrong formula, so a quick check against the examples finds nothing.

**Bug 2:** `find_optimal_commute_with_turns`, lines 174 to 175. The move into `D` is never charged as a turn.

- **What is wrong:** The function returns as soon as it pops a cell next to `D`. The last move can change direction, and that change costs `turn_time` and `turn_cost`. The first exit cell that is popped is therefore not always the best arrival.
- **Minimal input:** `find_optimal_commute_with_turns(["S2D", "111"], ["bike", "bus"], [1, 6], [1, 1], 2, 0)`
- **Wrong output:** `"bike"`
- **Right output:** `"bus"`. The bike crosses 3 blocks and turns twice, so it needs 3 + 4 = 7 minutes. The bus goes straight and needs 6. The candidate counts only one bike turn and sees 5 minutes.
- **Caught by:** `Turns.test_move_into_office_can_be_a_turn`, `Turns.test_turn_cost_breaks_a_time_tie` and `Turns.test_random_against_brute_force`.
- **Fix:** Give the arrival at `D` its own heap entry, and return only when that entry is popped.

```diff
-    exits = {cell for cell, _ in _street_neighbors(mode_at, dest)}
+    into_dest = {(dest[0] - dr, dest[1] - dc): d for d, (dr, dc) in enumerate(_STEPS)}
     settled: set[tuple[Cell, int]] = set()
     while heap:
         time, cost, mode, cell, direction = heapq.heappop(heap)
-        if cell in exits:
+        if cell == dest:
             return modes[mode]
         if (cell, direction) in settled:
             continue
         settled.add((cell, direction))
+        if cell in into_dest:
+            turned = int(into_dest[cell] != direction)
+            heapq.heappush(heap, (time + turned * turn_time, cost + turned * turn_cost,
+                                  mode, dest, into_dest[cell]))
```

- **Why an LLM makes this mistake:** The early return is correct in `best_switching_trip`, because entering `D` is free there. The model reuses the pattern in the next variant and does not ask whether the last move is still free.

**Bug 3:** `best_switching_trip`, lines 132 and 154. Every heap entry carries a full copy of its route.

- **What is wrong:** `path + [nxt]` copies the whole route for every push. A route can hold on the order of $RC$ cells, so one push can cost $O(RC)$ time and memory. Without a cap, the total can grow to $O((RC)^2)$. The expected bounds are $O(RC \log(RC))$ time and $O(RC)$ space. The returned trip is still correct, so only the resources are wrong.
- **Minimal input:** Use a 99 x 99 grid, which is inside the limits. A corridor of `1` cells snakes from `S` to `D`, and `2` cells fill the walls between its rows. Both modes have time 1 and cost 1, and `switch_time` is 1,000,000. The side entries then stay in the heap until the end, and each one keeps its own route.
- **Wrong output:** The peak traced memory was about 192 MB in my run.
- **Right output:** The peak was about 3.4 MB with the fix below. The trip is the same in both cases, with 4,899 minutes and 0 switches.
- **Caught by:** silent: no existing test catches it. The long corridor test has `X` walls, so its heap never holds many routes at once. The full-size cap test has routes of only about 100 cells.
- **Fix:** Store one `(cell, previous label)` pair for each settled label, and rebuild the route once at the end. One parent per cell would be wrong under a cap, because a cell can then hold several labels.

```diff
-    heap: list[tuple[int, int, int, int, Cell, list[Cell]]] = []
+    heap: list[tuple[int, int, int, int, Cell, int]] = []
+    labels: list[tuple[Cell, int]] = []
...
-        heapq.heappush(heap, (times[mode], costs[mode], 0, mode, cell, [start, cell]))
+        heapq.heappush(heap, (times[mode], costs[mode], 0, mode, cell, -1))
...
-        time, cost, switches, mode, cell, path = heapq.heappop(heap)
+        time, cost, switches, mode, cell, previous = heapq.heappop(heap)
         if cell in exits:
-            return Trip(time, cost, switches, modes[mode], path + [dest])
+            path = [dest, cell]
+            while previous != -1:
+                here, previous = labels[previous]
+                path.append(here)
+            path.append(start)
+            return Trip(time, cost, switches, modes[mode], path[::-1])
...
         fewest_switches[cell] = switches
+        labels.append((cell, previous))
...
-                                  nxt_mode, nxt, path + [nxt]))
+                                  nxt_mode, nxt, len(labels) - 1))
```

- **A test that catches it:** Add this method to the `Switching` class.

```python
def test_expensive_side_streets_do_not_store_whole_paths(self):
    import tracemalloc

    n = 61
    grid = [["1"] * n if r % 2 == 0 else ["2"] * n for r in range(n)]
    for r in range(1, n, 2):
        grid[r][n - 1 if r % 4 == 1 else 0] = "1"
    grid[0][0], grid[n - 1][n - 1] = "S", "D"
    tracemalloc.start()
    try:
        trip = best_switching_trip(grid, ["a", "b"], [1, 1], [1, 1], 10**6, 0)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    self.assertEqual((trip.time, trip.switches), (1919, 0))
    self.assertLess(peak, 8_000_000)  # about 29 MB with copied routes, about 1 MB without
```

- **Why an LLM makes this mistake:** Carrying the path in the queue is the shortest way to return a route, and it appears in many small examples. The answer is right on every small grid, so nothing pushes the model to count the copies.

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule or bound that it breaks.
- Give 1 point for a concrete failing input with the wrong and the right output. For Bug 3, a measured peak or a clear count of the copied cells is enough.
- Give 1 point for a fix that passes all the tests and breaks nothing else.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. The candidate also found the problem that the tests miss. |
| 5 to 7 | This is a passing result. The candidate used the failing tests well but may have stopped when they turned green. |
| 0 to 4 | The candidate should repeat the card after reviewing Dijkstra's algorithm and the tie rules. |

Take away 1 point for each false alarm that the candidate defends after seeing the rule in `question.md`. Two examples are the empty answer for `S` next to `D`, and the smaller digit on a full tie.
