# a020 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`.

The original candidate passes 53 of the 56 existing tests. The three failures come from Bug 1 and Bug 2. `RandomTests.test_against_brute_force` checks several functions at once, so it stays red until both of those bugs are fixed.

**Bug 1:** `_rank_by_events`, line 85, which `build_report_by_events` uses. The total breaks a tie between users with the same number of events.

- **What is wrong:** The contract says that ties go by user name and that the total does not break a tie. The key places `-row.total` before the name, so the name decides only when the totals also match.
- **Minimal input:** Call `build_report_by_events(["1 e1 ana s 1", "2 e2 bob s 9"], 1)`.
- **Wrong output:** The call returns `[("s", "bob", 1, 9)]`.
- **Right output:** The call returns `[("s", "ana", 1, 1)]`.
- **Caught by:** `VariantTests.test_by_events_ignores_total_on_ties` and `RandomTests.test_against_brute_force`.
- **Fix:** Remove the total from the key.

```diff
-    return (-row.events, -row.total, row.user)
+    return (-row.events, row.user)
```

- **Why an LLM makes this mistake:** Many ranking problems use a second number to break ties, and the extra key looks like a careful improvement. The rule against it is one short sentence in the variant, so a model can follow the common pattern and miss it.

**Bug 2:** `build_report_between`, lines 182 and 183. The code applies the time range before it removes repeats.

- **What is wrong:** The contract removes repeats over the whole log first and applies the range afterwards. Here the filter drops an original that is outside the range. Its repeat inside the range then looks like a first event, and the report counts it.
- **Minimal input:** Call `build_report_between(["1 e1 ana s 5", "4 e1 ana s 5"], 1, 3, 9)`.
- **Wrong output:** The call returns `[("s", "ana", 1, 5)]`.
- **Right output:** The call returns `[]`, because the event was counted at time 1.
- **Caught by:** `VariantTests.test_between_removes_repeats_before_the_range` and `RandomTests.test_against_brute_force`.
- **Fix:** Remove the repeats first and filter second.

```diff
-    in_range = (entry for entry in _parse_all(lines) if start <= entry.timestamp < end)
-    return _aggregate(_unique(in_range), k)
+    in_range = (entry for entry in _unique(_parse_all(lines)) if start <= entry.timestamp < end)
+    return _aggregate(in_range, k)
```

- **Why an LLM makes this mistake:** Filtering early is a common habit, because it leaves less work and a smaller set of ids. The two steps look as if they can trade places, and the results agree on any log whose repeats fall on the same side of the range.

**Bug 3:** `_unique_within`, line 214, which `build_report_short_memory` uses. The order check compares a line with the last counted line, and it should compare with the last valid line.

- **What is wrong:** The contract raises `ValueError` for a valid line whose timestamp is below the one before it. The queue `recent` holds only counted lines, so an ignored repeat never updates the value used in the check. A timestamp can go down right after an ignored repeat, and the code accepts it.
- **Minimal input:** Call `build_report_short_memory(["1 e1 ana s 5", "3 e1 ana s 5", "2 e2 bob s 1"], 2, 5)`. The line at time 3 is an ignored repeat, and the next line goes back to time 2.
- **Wrong output:** The call returns `[("s", "ana", 1, 5), ("s", "bob", 1, 1)]`.
- **Right output:** The call raises `ValueError`, because 2 is below 3.
- **Caught by:** silent: no existing test catches it. The existing test for bad order uses two different ids, so both of its lines are counted. The random test sorts its timestamps.
- **Fix:** Remember the timestamp of every valid line in its own variable.

```diff
     recent_ids: set[str] = set()
+    previous: Optional[int] = None
     for entry in entries:
-        if recent and entry.timestamp < recent[-1].timestamp:
+        if previous is not None and entry.timestamp < previous:
             raise ValueError(f"timestamp {entry.timestamp} is out of order")
+        previous = entry.timestamp
```

- **Why an LLM makes this mistake:** The end of the queue already holds a recent timestamp, so using it saves a variable and looks neat. The shortcut is correct only if every valid line enters the queue, and the skip for repeats further down breaks that condition.

**Missing test:** This method goes in `FollowUpTests`. It fails on the original candidate, and it passes on `solution.py` and on the fixed candidate.

```python
    def test_short_memory_checks_order_after_an_ignored_repeat(self):
        lines = ["1 e1 ana s 5", "3 e1 ana s 5", "2 e2 bob s 1"]
        with self.assertRaises(ValueError):
            build_report_short_memory(lines, 2, 5)
```

**Scoring:** The card has 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a small input with both the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 5 to 7 | This is a passing result. You handled most of the bugs that the tests show, and you should practice looking past the tests. |
| 0 to 4 | Repeat the card on another day. Read the assumptions first and check each one against the code. |

Take away 1 point for each claimed bug that is not a real one. A correct remark about style costs nothing. Finding only the two bugs that the tests already show gives at most 6 points, because the round rewards reading as well as running.
