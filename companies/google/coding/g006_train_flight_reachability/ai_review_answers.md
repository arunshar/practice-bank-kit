# g006 AI review answers

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_earliest_search`, line 88. The relaxation is `if nxt not in best:`, so the first train that reaches a station sets its arrival time for good. The search never improves a station when a later-scanned train arrives earlier. Edges are scanned in departure order, so a train that departs first but arrives late locks in the bad time. This turns Dijkstra into a "first one seen wins" search, and the earliest-arrival fact that the whole method rests on is lost.

- Input: `trains = [("A","Y",1,20), ("A","Y",2,5), ("Y","B",6,9)]`, `can_reach(trains, "A", "B")`.
- Wrong output: `False`. Also `earliest_arrival` gives `None` and `earliest_itinerary` gives `None`.
- Right output: `True`, earliest arrival `9`, itinerary `[1, 2]`.
- Caught by: `test_record_example`, `test_practice_json` and `test_against_brute_force`.

```diff
-            if nxt not in best:
+            if nxt not in settled and arr < best.get(nxt, float("inf")):
```

**Why an LLM makes it:** The model pattern-matches to BFS reachability, where "mark visited on discovery" is correct. In Dijkstra the key can still improve after discovery, and the problem's own Example 1 exists to punish exactly this shortcut.

**Bug 2:** `_earliest_search`, line 85. The ready time is `time + min_transfer` at every station, including the source. The transfer buffer belongs only to a connection. At the very start the traveler is not transferring, so a train that leaves exactly at `start_time` must stay boardable. With `min_transfer = 0` the bug is invisible, which is why the base examples still look fine.

- Input: `can_reach_strict([("A","B",3,4)], "A", "B", start_time=3)`.
- Wrong output: `False`.
- Right output: `True`. The same bug makes `can_reach([("A","B",0,5)], "A", "B", min_transfer=1)` return `False` when the answer is `True`.
- Caught by: `test_strict_rule_still_boards_at_start_time`, `test_equal_time_transfer`, `test_transfer_buffer` and `test_against_brute_force`.

```diff
-        ready = time + min_transfer
+        ready = start_time if station == source else time + min_transfer
```

**Why an LLM makes it:** The variant ("connections need a buffer") gets bolted on as one uniform formula. The model does not separate the first boarding from a connection, so the follow-up rule silently leaks into a case it should not touch.

**Bug 3:** `min_total_wait`, inner function `node_at`, line 180. It finds a time on a station's timeline with `timeline[station].index(time)`, which is a linear scan. Every train calls it twice, so a station with k events costs O(k) per lookup and the follow-up degrades to O(n^2) on a hub station. `solution.md` states an O(n log n) bound, and the input can hold 200000 trains. The answer is still correct, because every looked-up time is in the timeline by construction.

- Input: `trains = [("H", f"T{i}", i, i + 1) for i in range(60000)]`, `min_total_wait(trains, "H", "Z")`.
- Wrong output: `None` after about 15 seconds on a laptop. The time grows with the square of the hub's train count, so 200000 trains at one hub would be much slower.
- Right output: `None` in about 0.26 seconds.
- Caught by: no existing test. The scale tests use a chain, where each station has at most two events, so the linear scan stays cheap.

```diff
-        return offset[station] + timeline[station].index(time)
+        return offset[station] + bisect_left(timeline[station], time)
```

**Why an LLM makes it:** `list.index` reads as the obvious way to find a value's position, and it gives the right answer. The cost hides inside a helper, and the module already imports `bisect_left`, which makes the slip easy to miss in a skim.

**Missing test for Bug 3:** Add this test class to `test_solution.py`, which already imports `time`. It fails on the candidate (about 20 seconds) and passes on the fix (about 0.4 seconds).

```python
class TestHubScale(unittest.TestCase):
    def test_min_wait_hub_station_is_not_quadratic(self):
        # One station with many departures. Each timeline lookup must be
        # O(log k), so the whole call stays O(n log n).
        n = 50_000
        trains = [("H", f"T{i}", i, i + 1) for i in range(n)]
        t0 = time.time()
        self.assertIsNone(min_total_wait(trains, "H", "Z"))
        self.assertEqual(min_total_wait(trains, "H", f"T{n - 1}"), 0)
        self.assertLess(time.time() - t0, 2.0)
```

**Verification record:** With all three fixes applied, the candidate passes all 21 tests. With only Bug 1 left, 3 tests fail. With only Bug 2 left, 4 tests fail. With only Bug 3 left, all 21 tests pass and only the hub test above fails.

**Scoring:**

- **Bugs found:** Give 1 point for each bug found and proved with a concrete input and both outputs, for 3 points in total. A bug named without a failing input earns half a point.
- **Fixes:** Give 1 point for each correct minimal fix, for 3 points in total. A fix that rewrites the function or breaks another test earns nothing.
- **Missing tests:** Give 1 point for naming the hub-station scale test for Bug 3. Give 1 point for explaining why the base examples, which use `min_transfer = 0`, cannot expose Bug 2, and for naming a test that boards at `start_time` with a positive `min_transfer`.
- **False alarms:** Subtract 1 point for each claimed bug that is not a bug, such as calling the `settled` check or the free wait at the source wrong.
- **Bands:** A score of 7 or 8 is a strong hire signal. A score of 5 or 6 is a pass if Bugs 1 and 2 were both proved. Anything below 5, or missing Bug 1, is a no-hire signal for this round.
