# s011 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `get_min_cost` | 81 and 87 to 91 | yes |
| 2 | `get_min_cost_limited_tank` | 274 | yes |
| 3 | `solve_text` | 230 to 238 | no |

**Bug 1:** `get_min_cost`, line 87, closes a city after its first expansion.

- **What is wrong:** The state is the pair (city, cheapest price seen), but `visited` holds only cities. A later arrival at the same city can cost more and still carry a lower price, and that lower price can win on the rest of the trip. The code throws that arrival away. It also cannot return to a city after a detour to buy cheap fuel. The check on line 91 has the same flaw as the check on line 87.
- **Minimal input:** `get_min_cost(3, [1, 1], [2, 3], [1, 10], [5, 1, 9], 1, 3)` returns 50, and the right output is 16. The best route is 1, 2, 1, 3, and it buys 1 unit in city 1 and 11 units in city 2.
- **Caught by:** Six tests in `MinCostTests` catch it: `test_dearer_arrival_with_lower_price_wins`, `test_route_may_visit_a_city_twice`, `test_free_loop_to_a_cheaper_city_and_back`, `test_lean_memory_when_many_labels_improve_many_times`, `test_random_against_brute_force` and `test_two_answers_agree_on_larger_graphs`. `LimitedTankTests.test_random` also catches it, because that test compares a large tank with `get_min_cost`. The source example hides the bug, and the code still returns 27 there.
- **Fix:** Keep the lowest expanded price for each city, and skip a state only when its price is not lower.

```diff
-    visited: set[int] = set()
+    lowest = [float("inf")] * (g_nodes + 1)
...
-        if city in visited:
+        if cheapest >= lowest[city]:
             continue
-        visited.add(city)
+        lowest[city] = cheapest
         for nxt, fuel in neighbors[city]:
-            if nxt not in visited:
-                next_cheapest = min(cheapest, price[nxt])
+            next_cheapest = min(cheapest, price[nxt])
+            if next_cheapest < lowest[nxt]:
                 heappush(heap, (cost + fuel * cheapest, next_cheapest, nxt))
```

- **Why an LLM makes this mistake:** Dijkstra's algorithm with a `visited` set of nodes is a very common pattern in the training data. The model adds the price to the heap entry but keeps the old set, so the state and the closed set no longer match.

**Bug 2:** `get_min_cost_limited_tank`, line 274, does not let the car use its last unit of fuel.

- **What is wrong:** The test `fuel < tank` demands that some fuel is left on arrival. Assumption 10 in `question.md` says that a car may arrive with an empty tank, and that a road whose weight equals the capacity can be driven. The code reports such a road as impossible. With a larger tank it buys units that the trip does not need, so the cost is too high. It also blocks a road of weight 0 when the tank is empty.
- **Minimal input:** `get_min_cost_limited_tank(2, [1], [2], [1], [3, 5], 1, 2, 1)` returns -1, and the right output is 3. The wrong cost shows up with a road of weight 4: `get_min_cost_limited_tank(2, [1], [2], [4], [3, 5], 1, 2, 5)` returns 15, and the right output is 12.
- **Caught by:** All five tests in `LimitedTankTests` catch it: `test_capacity_exactly_fits_the_road`, `test_source_graph`, `test_small_tank_forces_a_dear_purchase`, `test_zero_and_negative_capacity` and `test_random`. After you fix only this bug, `test_random` still fails because of Bug 1.
- **Fix:**

```diff
-            (cost, nxt, tank - fuel) for nxt, fuel in neighbors[city] if fuel < tank
+            (cost, nxt, tank - fuel) for nxt, fuel in neighbors[city] if fuel <= tank
```

- **Why an LLM makes this mistake:** The phrase "enough fuel for the road" reads like "more fuel than the road needs". The next check, `tank < capacity`, is correctly strict, so the model writes the same operator in both places.

**Bug 3:** `solve_text`, lines 230 to 238, depends on where the line breaks are.

- **What is wrong:** The code splits the text into lines and demands exactly `m + 3` of them, with a fixed count of numbers on each line. Assumption 9 in `question.md` says that any whitespace separates the numbers. A valid text on one line, with a blank line, or with one price per line raises `ValueError`.
- **Minimal input:** `solve_text("2 1 1 2 4 3 5 1 2")` raises `ValueError`, and the right output is 12. The same numbers on four lines work.
- **Caught by:** silent: no existing test catches it. Every valid text in `TextFormatTests` puts each record on its own line. The bad texts must raise `ValueError`, and they still do.
- **Fix:** Read all numbers as one stream, check the total count, and cut the stream by position. `_parse_row` is then unused, so delete it.

```diff
-    lines = text.strip().splitlines()
-    if not lines:
-        raise ValueError("the text is empty")
-    n, m = _parse_row(lines[0], 2)
-    if len(lines) != m + 3:
-        raise ValueError(f"expected {m + 3} lines, got {len(lines)}")
-    roads = [_parse_row(line, 3) for line in lines[1 : m + 1]]
-    prices = _parse_row(lines[m + 1], n)
-    a, b = _parse_row(lines[m + 2], 2)
-    g_from = [u for u, _, _ in roads]
-    g_to = [v for _, v, _ in roads]
-    g_weight = [w for _, _, w in roads]
-    return get_min_cost(n, g_from, g_to, g_weight, prices, a, b)
+    numbers = [_parse_int(token) for token in text.split()]
+    if len(numbers) < 2:
+        raise ValueError("the first line must hold n and m")
+    n, m = numbers[0], numbers[1]
+    if len(numbers) != 2 + 3 * m + n + 2:
+        raise ValueError("the text holds the wrong count of numbers")
+    roads_end = 2 + 3 * m
+    roads = numbers[2:roads_end]
+    prices = numbers[roads_end : roads_end + n]
+    a, b = numbers[-2:]
+    return get_min_cost(n, roads[0::3], roads[1::3], roads[2::3], prices, a, b)
```

- **Why an LLM makes this mistake:** The variant describes the input as "`n m`, then `m` lines `u v w`", so the model copies that layout into the parser. The rule about whitespace is in the assumptions, far from the variant, and the model drops it without a note.
- **Missing test:** Add this method to `TextFormatTests` in `test_solution.py`. It fails on the original candidate and passes on the reference solution.

```python
    def test_line_breaks_do_not_matter(self):
        self.assertEqual(solve_text("2 1 1 2 4 3 5 1 2"), 12)
        self.assertEqual(solve_text("2 1\n\n1 2 4\n3\n5\n1 2\n"), 12)
        self.assertEqual(solve_text(" ".join(self.TEXT.split())), 27)
```

**Correct code that can look wrong:** Do not count these as bugs.

- `get_min_cost_lean` finds the next shop with `min(pending, ...)`, which scans a set. That is right, because the scan keeps the memory small and the inner searches cost more on a connected graph.
- `get_min_cost_lean` stops at a strictly cheaper city and does not drive past it. That is right, because an optimal plan switches to the cheaper fuel there.
- `get_trip_plan` can expand one city several times. That is right, because each new expansion has a lower price.
- `_rebuild` starts a new purchase only at a strictly lower price. That is right, because any purchases with the least cost are valid.
- `_parse_int` compares each character with the ten ASCII digits. That is right, because `int` also accepts other digits and underscores.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by comparing the code with the assumptions.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice reading each function against its assumption before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
