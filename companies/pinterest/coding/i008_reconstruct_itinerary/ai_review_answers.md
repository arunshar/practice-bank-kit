# i008 AI review answers

Read this file only after you finish the review. The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent.

**Bug 1:** The closed trip starts at the wrong city.

- **Where:** `find_itinerary_any_start`, line 89, the fallback value `tickets[0][0]`.
- **What is wrong:** When every city is balanced, the trip is a loop and it can start at any city. Assumption 8 asks for the first trip in dictionary order over all valid origins, so the smallest city must win. The code takes the origin of the first ticket, so the answer depends on the order of the pile.
- **Minimal input:** `find_itinerary_any_start([["B", "A"], ["A", "B"]])`
- **Wrong output:** `["B", "A", "B"]`
- **Right output:** `["A", "B", "A"]`
- **Caught by:** `AnyStartTest.test_closed_trip_takes_smallest_origin`. The two tests in `RandomizedTest` also catch it.
- **Fix:**

```diff
-    origin = next((city for city, diff in balance.items() if diff > 0), tickets[0][0])
+    origin = next((city for city, diff in balance.items() if diff > 0), min(balance))
```

- **Why an LLM makes this mistake:** The usual Eulerian path template accepts any start for a circuit, and that is correct when any path will do. The model copies the template and forgets that this variant keeps the dictionary-order rule. The comment "can start at any city" is true, so the line looks right.

**Bug 2:** Tickets that the walk cannot reach are dropped without an error.

- **Where:** `find_itinerary`, line 72, where the route is reversed and returned with no length check. The helper `_has_eulerian_path` (lines 38 to 43) checks only the degree counts, although its docstring promises more.
- **What is wrong:** Balanced degrees are necessary, but they are not enough. The tickets must also be connected to the start city. A separate loop has balanced degrees, so it passes the check, and the walk never visits it.
- **Minimal input:** `find_itinerary([["A", "B"], ["B", "A"]])`
- **Wrong output:** `["JFK"]`
- **Right output:** `ValueError`, because no trip from `JFK` uses these tickets.
- **Second input:** `find_itinerary([["JFK", "A"], ["B", "C"], ["C", "B"]])` returns `["JFK", "A"]`, and it should also raise `ValueError`.
- **Caught by:** `NoTripTest.test_impossible_piles` in the cases "separate loop" and "loop that never meets the start". `AnyStartTest.test_impossible_piles` and `RandomizedTest.test_arbitrary_piles` also catch it.
- **Fix:**

```diff
+    if len(route) != len(tickets) + 1:
+        raise ValueError("some tickets cannot be reached from the start city")
     route.reverse()
     return route
```

- **Why an LLM makes this mistake:** The degree rule is the well-known part of the theorem, and the connectivity condition is often left out of short explanations. The public problem also promises a valid trip, so most published solutions have no check to copy.

**Bug 3:** Taking the next ticket is linear, so a hub city makes the walk quadratic.

- **Where:** `find_itinerary`, line 68, `remaining.pop(0)`. The ascending sort on line 59 makes this call necessary.
- **What is wrong:** `list.pop(0)` moves every remaining element one place to the left. If $d$ tickets leave one city, that city costs $O(d^2)$ in total. The module docstring claims $O(E \log E)$, and this claim is false for a pile with a hub.
- **Minimal input:** Use a hub with `n` round trips, `[["JFK", x_i], [x_i, "JFK"]]` for `n` different cities. The output is correct, and only the time is wrong. A small input cannot show this bug.
- **Wrong behavior:** In one local run, 50,000 round trips took 0.21 seconds and 200,000 took 2.81 seconds. Four times the input took about 13 times as long.
- **Right behavior:** With only the fix below, the same two inputs took 0.05 and 0.24 seconds, which is about 5 times as long. Your times will differ, but the growth should be similar.
- **Caught by:** silent: no existing test catches it. `test_many_copies_of_one_round_trip` has a hub with 20,001 departures, but the shift is a fast memory move at that size and the test has no time limit. `test_long_route` has one ticket per city, so each shift moves nothing.
- **Fix:**

```diff
-    for origin, destination in sorted(tuple(ticket) for ticket in tickets):
+    for origin, destination in sorted((tuple(t) for t in tickets), reverse=True):
         destinations[origin].append(destination)
...
-            stack.append(remaining.pop(0))
+            stack.append(remaining.pop())
```

Both lines must change together. If you change only `pop(0)` to `pop()`, the walk takes the largest city first and the dictionary order breaks. A `deque` with `popleft()` or a heap per city is also a valid fix.

- **Why an LLM makes this mistake:** "Sort, then take the first" matches the wording of the task, and `pop(0)` reads like a constant-time step. The model states the textbook complexity of the algorithm and does not check the cost of the list operation.
- **Missing test:** This method compares the growth between two sizes, so it does not depend on the speed of the machine. Add it to `AdversarialTest`.

```python
    def test_hub_city_grows_almost_linearly(self):
        import time

        def best_time(size):
            names = [f"C{i:06d}" for i in range(size)]
            tickets = [pair for name in names for pair in (["JFK", name], [name, "JFK"])]
            expected = ["JFK"] + [city for name in names for city in (name, "JFK")]
            times = []
            for _ in range(3):
                begin = time.perf_counter()
                route = find_itinerary(tickets)
                times.append(time.perf_counter() - begin)
                self.assertEqual(route, expected)
            return min(times)

        # Four times the input should cost about 4 to 6 times as much, not 16 times.
        self.assertLess(best_time(200_000), 9 * best_time(50_000))
```

**Scoring:** Give one point for each part below, for a total of 12 points.

- **Find (3 points):** Give one point for each bug that you located at the right line.
- **Prove (3 points):** Give one point for each bug with a concrete input, the wrong result and the right result. For Bug 3, a hub input with a timing or a clear cost argument counts.
- **Fix (3 points):** Give one point for each fix that keeps the other tests green.
- **Tests (3 points):** Give one point for each bug where you named the test that catches it, or wrote the missing one.

A score of 10 or more is strong. A score of 7 to 9 is a pass if Bugs 1 and 2 are both found and fixed. A score below 7 means that you should repeat the card after a few days. Take off one point for each correct line that you reported as a bug and could not prove.
