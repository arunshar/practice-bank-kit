# p024 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `AnagramTracker.remove`, line 186, keeps a pair that has just been broken.

- **What is wrong:** The code lowers the matched count only when `own[char] < other[char]`. When the two counts are equal, every copy on this side has a partner, so removing one copy breaks a pair. The test must therefore be `<=`. After the error, the tracker reports a pair that no longer exists, and every later answer can be wrong.
- **Minimal input:** On a new tracker, call `add("first", "a")`, `add("second", "a")` and `remove("first", "a")`. Then read `distance()` and `score()`.
- **Wrong output:** The distance is 0 and the score is 1, although one side is empty and the other holds `a`.
- **Right output:** The distance is 1 and the score is 0.
- **Caught by:** `TrackerTests.test_small_walk` and `TrackerTests.test_random_against_recompute` catch it.
- **Fix:**

```diff
-        if own[char] < other[char]:
+        if own[char] <= other[char]:
             self._matched -= 1
```

- **Why an LLM makes it:** The strict test is correct in `add`, and `remove` looks like its mirror image, so the model copies the condition. The two methods read the count before they change it, and that makes the boundary different. Adding needs a spare copy on the other side, while removing breaks a pair even when the counts are equal.

**Bug 2:** `weighted_score`, in `repair_cost` at line 139, always charges the full replacement cost.

- **What is wrong:** One removal and one addition do the same work as one replacement. When `replace_cost` is more than `missing_cost + extra_cost`, the cheapest repair uses that route. The code ignores it, although the docstring promises the cheapest repair cost.
- **Minimal input:** `weighted_score("ab", "a", 1, 1, 3)`
- **Wrong output:** 3/4. The code prices the worst case as one replacement and one addition, which is 3 + 1 = 4.
- **Right output:** 2/3. The cheapest worst case is one removal and two additions, which is 3. The real repair costs 1.
- **Caught by:** `WeightedTests.test_random_against_search` catches it. The hand-written weighted tests all use a replacement cost that is no more than the other two costs together, so they pass.
- **Fix:**

```diff
+    swap_cost = min(replace_cost, missing_cost + extra_cost)
+
     def repair_cost(missing: int, extra: int) -> int:
         replaced = min(missing, extra)
         return (
-            replaced * replace_cost
+            replaced * swap_cost
```

- **Why an LLM makes it:** With every cost equal to 1, a replacement is always the best way to repair a missing and an extra character together. The model carries that plan over to the weighted variant and only multiplies by the new costs. It does not ask whether the plan is still the cheapest.

**Bug 3:** `compare`, lines 86 and 87, returns the evidence in the wrong order.

- **What is wrong:** The `AnagramReport` docstring says that the pairs are in character order. The code returns them in the order in which the characters first appear in the string. The characters and counts are right, but two orderings of the same text now give reports that are not equal.
- **Minimal input:** `compare("ba", "").missing`
- **Wrong output:** `(("b", 1), ("a", 1))`
- **Right output:** `(("a", 1), ("b", 1))`
- **Caught by:** silent: no existing test catches it. The strings in `test_report_evidence` already have their missing characters in character order, and the other report test has one character on each side.
- **Fix:**

```diff
-        missing=tuple(missing.items()),
-        extra=tuple(extra.items()),
+        missing=tuple(sorted(missing.items())),
+        extra=tuple(sorted(extra.items())),
```

- **Why an LLM makes it:** `Counter` subtraction gives the right content in one short line, and simple examples such as `abc` come out sorted by luck. The ordering rule appears only in the docstring of the class, away from the function that must obey it.

This test method catches the silent bug. Add it to `ScoreTests`.

```python
    def test_report_evidence_is_in_character_order(self):
        report = compare("cab", "zyx")
        self.assertEqual(report.missing, (("a", 1), ("b", 1), ("c", 1)))
        self.assertEqual(report.extra, (("x", 1), ("y", 1), ("z", 1)))
```

This test method covers Bug 2 directly and does not depend on random costs. Add it to `WeightedTests`.

```python
    def test_expensive_replacement_is_never_forced(self):
        self.assertEqual(weighted_score("ab", "a", 1, 1, 3), Fraction(2, 3))
```

**Scoring:** Give up to three points for each of the 3 bugs, for a total of nine. One point is for finding it, one is for a failing input with the expected output, and one is for a correct small fix.

- **8 to 9 points:** This is a strong result. You found all three bugs, including the silent one, and proved them.
- **5 to 7 points:** This is a passing result. You fixed the two bugs that the tests show, and you may have suspected the third.
- **0 to 4 points:** Practice again. Trace one add and one remove by hand, then try a very expensive replacement, and then compare each docstring with what the code returns.

Take away one point for each correct piece of code that you reported as a bug without a failing input. Naming the missing tests decides a close score.
