# i003 AI review answers

The candidate has 3 planted bugs. The existing tests catch bugs 1 and 2, and bug 3 is silent. Line numbers refer to the committed `ai_candidate.py`.

**Bug 1:** `weighted_board_distance` returns too early (lines 206 and 207).

The function returns as soon as a relaxed link touches a target pin. At that moment the cost is only one candidate, because a cheaper route may still be waiting in the heap. Dijkstra's algorithm makes a cost final when the pin is popped.

- **Input:** `entries = [("s", ["a"]), ("m", ["c"]), ("t", ["e"])]` and `pin_links = [("a", "e", 9), ("a", "c", 1), ("c", "e", 2)]`, from board `s` to board `t`.
- **Wrong output:** 9
- **Right output:** 3, through the route `a`, `c`, `e`.
- **Caught by:** `WeightedTests.test_later_link_lowers_a_waiting_cost`, `test_more_hops_can_cost_less`, `test_shared_pin_parallel_links_and_no_path` and `test_random_against_brute_force`.

```diff
         if cost > best[pin]:
             continue
+        if pin in targets:
+            return cost
         for neighbor, weight in neighbors[pin]:
             new_cost = cost + weight
             if neighbor not in best or new_cost < best[neighbor]:
-                if neighbor in targets:
-                    return new_cost
                 best[neighbor] = new_cost
```

**Why an LLM makes it:** The early return on discovery is correct in BFS, and the same file uses it there. A model copies the pattern into Dijkstra's algorithm, where links no longer cost the same.

**Bug 2:** `shortest_path_score` mishandles a pin compared with itself in board moves (line 157).

The formula `hops - 1` holds only for a chain of at least one hop. When the start is the destination, `hops` is 0 and the result is -1. That value is also the default for "no path", so a caller would read the same pin as unreachable.

- **Input:** `shortest_path_score({"x": ["a"]}, "a", "a", "board_moves")`
- **Wrong output:** -1
- **Right output:** 0
- **Caught by:** `ScoreTests.test_both_units`, in the case where the start and the end are both `lake`.

```diff
-    return hops if unit == PIN_HOPS else hops - 1
+    return hops if unit == PIN_HOPS else max(0, hops - 1)
```

**Why an LLM makes it:** The model derives the formula from the typical case and writes a convincing comment about it. It does not check the formula at zero hops.

**Bug 3:** `board_distance` passes lists to `_fewest_hops`, so the search has a hidden quadratic step (lines 127 and 128, with the slow lookup on line 82).

The call turns both pin sets into sorted lists. The test `neighbor in targets` then scans the whole target list for every new pin. If the search visits $V$ pins and the second board holds $T$ pins, the lookups take $O(V \cdot T)$ time. The statement asks for boards with tens of thousands of pins, and the docstring claims linear time. The returned values are still correct.

- **Input:** Board `left` holds `s`. Board `middle` holds `s` and 20,000 other pins. Board `right` holds 20,000 separate pins. Ask for `board_distance(entries, "left", "right")`.
- **Wrong output:** The answer -1 is right, but the call makes about 400 million comparisons. It took about 2.5 seconds in one measured run, and doubling both boards makes the work four times larger.
- **Right output:** The answer is -1 in linear time. The fixed version took about 0.015 seconds on the same machine.
- **Caught by:** silent: no existing test catches it. The large timing tests call only `pin_distance` and `are_connected`, which have one target. The long chain test calls `board_distance`, but its boards hold only two pins.

```diff
-    sources: Sequence[str],
-    targets: Sequence[str],
+    sources: Set[str],
+    targets: Set[str],
 ...
-    return _fewest_hops(board_pins, pin_boards, [first_pin], [second_pin])
+    return _fewest_hops(board_pins, pin_boards, {first_pin}, {second_pin})
 ...
-        sorted(board_pins[first_board]),
-        sorted(board_pins[second_board]),
+        board_pins[first_board],
+        board_pins[second_board],
```

**Why an LLM makes it:** Sorting looks like a harmless way to make the search order repeatable. The slow lookup sits in another function, and `in` looks the same for a list and a set.

This test method catches the bug. Add it to `BoardDistanceTests`, which already has `time` imported in its file.

```python
    def test_large_target_board_is_linear(self):
        size = 40000
        entries = [
            ("left", ["s"]),
            ("middle", ["s"] + [f"m{i}" for i in range(size)]),
            ("right", [f"t{i}" for i in range(size)]),
        ]
        begin = time.perf_counter()
        self.assertEqual(board_distance(entries, "left", "right"), -1)
        self.assertLess(time.perf_counter() - begin, 3.0)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the faulty line and the broken rule.
- Give 1 point for a failing input with the wrong and the right result. For bug 3, an input size with a growth argument or a timing counts.
- Give 1 point for a correct and small fix that breaks no other test.

A score of 8 or 9 is strong, and it requires finding the silent bug. A score of 5 to 7 is a pass that needs more care with cost or edge cases. A score below 5 means that you should repeat the card after a review of Dijkstra's algorithm and set lookups. Subtract 1 point for each reported bug that is not real, such as a claim that the opened-board check skips valid pins.
