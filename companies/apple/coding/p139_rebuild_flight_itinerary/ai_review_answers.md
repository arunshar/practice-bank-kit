# p139 AI review answers

Read this file only after you finish the review. The candidate has 3 planted bugs. At least one test catches each of them, even when the other two are fixed.

**Bug 1:** The closed trip starts at the wrong airport.

- **Where:** `find_itinerary_any_start`, line 90, the fallback value `tickets[0][0]`.
- **What is wrong:** When every airport is balanced, the trip is a loop and it can start at any airport. Assumption 8 asks for the first trip in dictionary order over all valid origins, so the smallest airport must win. The code takes the origin of the first ticket, so the answer depends on the order of the pile.
- **Minimal input:** `find_itinerary_any_start([["SFO", "ATL"], ["ATL", "SFO"]])`
- **Wrong output:** `["SFO", "ATL", "SFO"]`
- **Right output:** `["ATL", "SFO", "ATL"]`
- **Caught by:** `AnyStartTest.test_closed_trip_takes_smallest_origin`. The tests `test_piles_from_a_real_walk` and `test_arbitrary_piles` in `RandomizedTest` also catch it.
- **Fix:**

```diff
-    origin = next((city for city, diff in balance.items() if diff > 0), tickets[0][0])
+    origin = next((city for city, diff in balance.items() if diff > 0), min(balance))
```

- **Why an LLM makes this mistake:** The usual Eulerian path template accepts any start for a circuit, and that is correct when any path will do. The model copies the template and forgets that this variant keeps the dictionary-order rule. The comment "can start at any airport" is true, so the line looks right.

**Bug 2:** Tickets that the walk cannot reach are dropped without an error.

- **Where:** `find_itinerary`, lines 73 and 74, where the route is reversed and returned with no length check. The helper `_has_eulerian_path` (lines 38 to 43) checks only the degree counts, although its docstring promises more.
- **What is wrong:** Balanced degrees are necessary, but they are not enough. The tickets must also be connected to the start airport. A separate loop has balanced degrees, so it passes the check, and the walk never visits it.
- **Minimal input:** `find_itinerary([["BOS", "LAX"], ["LAX", "BOS"]])`
- **Wrong output:** `["JFK"]`
- **Right output:** `ValueError`, because no trip from `JFK` uses these tickets.
- **Second input:** `find_itinerary([["JFK", "BOS"], ["LAX", "SFO"], ["SFO", "LAX"]])` returns `["JFK", "BOS"]`, and it should also raise `ValueError`.
- **Caught by:** `NoTripTest.test_impossible_piles` in the cases "separate loop" and "loop that never meets the start". `AnyStartTest.test_impossible_piles` and `RandomizedTest.test_arbitrary_piles` also catch it.
- **Fix:**

```diff
+    if len(route) != len(tickets) + 1:
+        raise ValueError("some tickets cannot be reached from the start airport")
     route.reverse()
     return route
```

- **Why an LLM makes this mistake:** The degree rule is the well-known part of the theorem, and the connectivity condition is often left out of short explanations. The source also promises a valid trip, so a model can treat the check as unnecessary. Assumption 4 in `question.md` still asks for the error.

**Bug 3:** Repeated tickets are used only once.

- **Where:** `find_itinerary`, line 60, where the tickets pass through a set before the sort.
- **What is wrong:** A traveler can fly the same route more than once, and each copy of a ticket must be used. The set keeps one copy of each pair, so the trip comes out too short. The degree check uses the full list, so it does not notice the loss.
- **Minimal input:** `find_itinerary([["JFK", "BOS"], ["BOS", "JFK"], ["JFK", "BOS"]])`
- **Wrong output:** `["JFK", "BOS", "JFK"]`. With only the fix for Bug 2 in place, the same input raises `ValueError`, which is also wrong.
- **Right output:** `["JFK", "BOS", "JFK", "BOS"]`
- **Caught by:** `FixedStartTest.test_repeated_tickets_are_all_used`. The three tests in `RandomizedTest` also catch it. In `AdversarialTest`, `test_many_copies_of_one_round_trip` and `test_recursive_form_agrees` catch it too.
- **Fix:**

```diff
-    for origin, destination in sorted({tuple(ticket) for ticket in tickets}, reverse=True):
+    for origin, destination in sorted((tuple(ticket) for ticket in tickets), reverse=True):
```

- **Why an LLM makes this mistake:** A set of pairs is the usual way to store the edges of a simple graph. The examples of the source have no repeated ticket, so nothing in them shows the loss. The problem is about a multigraph, which is a graph that can hold several equal edges.

**Scoring:** Give one point for each part below, for a total of 12 points.

- **Find (3 points):** Give one point for each bug that you located at the right line.
- **Prove (3 points):** Give one point for each bug with a concrete input, the wrong result and the right result.
- **Fix (3 points):** Give one point for each fix that keeps the other tests green.
- **Tests (3 points):** Give one point for each bug where you named a test that catches it, or wrote one.

A score of 10 or more is strong. A score of 7 to 9 is a pass if all three bugs are found. A score below 7 means that you should repeat the card after a few days. Take off one point for each correct line that you reported as a bug and could not prove.
