# u011 AI review answers

Do not read this file before you try the card in `ai_review.md`. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_best_chain`, line 106 (called from `_solve`, line 132). The search keeps only one label per charger.

- **What is wrong:** The code keeps the smallest `(capacity, moves)` pair at each stop and drops every other pair. A pair with a smaller capacity can lose its lead later, because a long last leg raises the capacity of both routes to the same value. The dropped pair may have had fewer moves. The affected functions are `best_route_metrics` and `best_route`.
- **Failing input:** Both ways reach the charger at `(2, 8)` with two charges. The top way has longest leg 6 after 12 moves. The bottom way has longest leg 7 after 8 moves. The last leg has 7 moves, so both routes need capacity 7.

```text
....C....#######
.#######.#######
S......CC......D
```

- **Wrong output:** `best_route_metrics` returns `(2, 7, 19)`.
- **Right output:** The answer is `(2, 7, 15)`.
- **Caught by:** silent: no existing test catches it. Grid 4 looks close, but its two ways meet at an open cell and use different last chargers. The two complete routes are then compared only at `D`, where the comparison is correct. The grids in the random tests are too small or too crowded to show the bug.
- **Fix:** Use two passes. The first pass finds the best capacity. The second pass drops every leg above that capacity and minimizes the moves alone.

```diff
 def _best_chain(
-    layers: list[list[Cell]], legs: Legs
+    layers: list[list[Cell]], legs: Legs, limit: int | None = None
 ) -> tuple[dict[Cell, tuple[int, int]], dict[Cell, Cell]]:
 ...
         for stop in layer:
+            if stop not in best:
+                continue
             capacity, moves = best[stop]
 ...
+                if limit is not None and length > limit:
+                    continue
                 label = (max(capacity, length), moves + length)
-                if end not in best or label < best[end]:
+                key = 0 if limit is None else 1
+                if end not in best or label[key] < best[end][key]:
 ...
 # in _solve
-    best, previous = _best_chain(layers, legs)
+    limit = _best_chain(layers, legs)[0][goal][0]
+    best, previous = _best_chain(layers, legs, limit)
```

- **Why an LLM makes this mistake:** The goals are listed in a strict order, so comparing tuples in that order looks like a direct translation. The comparison is correct for complete routes. It is not safe for partial routes, because `max` can turn a strict lead into a tie.
- **Missing test:** Add this method to a test class in `test_solution.py`. The helper `measure` already exists there.

```python
def test_lead_at_a_shared_charger_is_lost_on_the_last_leg(self):
    grid = [
        "....C....#######",
        ".#######.#######",
        "S......CC......D",
    ]
    self.assertEqual(best_route_metrics(grid), (2, 7, 15))
    self.assertEqual(measure(grid, best_route(grid)), (2, 7, 15))
```

**Bug 2:** `fewest_moves_with_capacity`, line 193. The battery check is off by one.

- **What is wrong:** The code skips a leg when `length >= capacity`. The robot may arrive at `C` or `D` with exactly 0 units, so a leg of length `capacity` is legal.
- **Failing input:** `fewest_moves_with_capacity(["SD"], 1)`
- **Wrong output:** The function returns `None`.
- **Right output:** The answer is `1`. The grid from variant 4 also shows the bug. Capacity 4 gives `6` where `4` is right, and capacity 3 gives `None` where `6` is right.
- **Caught by:** `ExampleTests.test_fixed_capacity`, `EdgeTests.test_start_next_to_destination`, `EdgeTests.test_start_may_be_crossed_again` and `RandomTests.test_fixed_capacity_against_brute_force`.
- **Fix:**

```diff
-            if length >= capacity:
+            if length > capacity:
                 continue
```

- **Why an LLM makes this mistake:** The phrase "runs out of battery" suggests that 0 units is a failure. The rule about arriving with exactly 0 units is in the assumptions, and the model does not connect it to the comparison.

**Bug 3:** `best_metrics_moves_before_capacity`, line 169. The variant ignores its last goal.

- **What is wrong:** The code replaces a stop's label only when the new route has fewer moves. When two routes have the same moves, the first one found stays, even if it needs a larger capacity. The third goal of this variant is the smallest capacity.
- **Failing input:** Both ways around the ring have 2 charges and 7 moves. Their longest legs are 5 and 3.

```text
SC..#
.##.#
.##.#
C..CD
```

- **Wrong output:** The function returns `(2, 5, 7)`.
- **Right output:** The answer is `(2, 3, 7)`.
- **Caught by:** `ExampleTests.test_capacity_breaks_the_last_tie_when_moves_come_first`. No other existing test catches it.
- **Fix:** Compare the pair (moves, longest leg). One pass is enough here, because a smaller sum of moves stays smaller after any leg is added.

```diff
                 total = fewest[stop] + length
-                if end not in fewest or total < fewest[end]:
+                need = max(longest[stop], length)
+                if end not in fewest or (total, need) < (fewest[end], longest[end]):
                     fewest[end] = total
-                    longest[end] = max(longest[stop], length)
+                    longest[end] = need
```

- **Why an LLM makes this mistake:** The variant looks like a plain shortest-path problem once moves come first. The model writes the familiar relaxation step and carries the capacity along as extra data, so the tie rule disappears.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the wrong line and the broken rule.
- Give 1 point for a failing input with both the wrong output and the right output.
- Give 1 point for a correct fix, with the reason that it is correct.

| points | reading |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 6 to 7 | This is a passing result. You handled the two bugs that the tests catch, and you may have suspected the third. |
| 3 to 5 | This is a borderline result. Practice reading the code against each rule before you run the tests. |
| 0 to 2 | Study `solution.md` and try the card again on another day. |

Take away 1 point for each correct line that you report as a bug without a failing input. A candidate who stops when the tests turn green can reach at most 6 points, because Bug 1 is still in the code.
