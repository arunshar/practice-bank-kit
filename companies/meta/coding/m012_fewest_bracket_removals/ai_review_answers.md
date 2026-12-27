# m012 AI review answers

Do not read this file until you have finished the card in `ai_review.md`. Line numbers refer to the original `ai_candidate.py`. The function `min_remove` is correct.

**Bug 1:** `count_min_removals`, line 41, forgets openers that come after an unmatched closer.

- **What is wrong:** The variable `balance` goes below zero when a `)` has no partner, and the code never resets it to zero. Later openers then only bring it back toward zero. The number of openers that still wait at the end is `balance - lowest`. The code uses `max(balance, 0)`, so earlier bad closers hide later bad openers.
- **Minimal input:** `count_min_removals(")(")` returns 1. The right answer is 2, because both characters must go.
- **Caught by:** `BaseTests.test_examples_and_edges`, `BaseTests.test_random_against_brute_force` and `SeveralTypesTests.test_one_type_agrees_with_base`.
- **Fix:**

```diff
-    extra_openers = max(balance, 0)
+    extra_openers = balance - lowest
```

- **Why an LLM makes this mistake:** The balance and its lowest point are a well-known pattern, and the formula looks right. It gives the right answer for `(()`, `())` and every other input whose errors are all on one side. A model that checks only such inputs sees no problem.

**Bug 2:** `_largest_selection`, line 121 and the loop below it, tries only the nearest closer of the right type.

- **What is wrong:** The interval method must try every matching closer as the partner of opener `i`. The code takes the first one and never looks at the others. The nearest closer can force the deletion of a pair that lies across it. The public function `min_remove_multi` then deletes more than it needs to.
- **Minimal input:** `min_remove_multi("([)])")` returns `"[]"`, which costs 3 deletions. The right answer is `"([])"`, which costs 1 deletion. The outer `(` must pair with the last `)`.
- **Caught by:** `SeveralTypesTests.test_random_against_brute_force` and `SeveralTypesTests.test_long_valid_and_medium_crossing`. The fixed examples in `SeveralTypesTests.test_examples_and_edges` all pass.
- **Fix:**

```diff
-        match = next((k for k in range(i + 1, m) if chars[k] == closer), m)
+        matches = [k for k in range(i + 1, m) if chars[k] == closer]
         for j in range(i + 1, m + 1):
             best[i][j] = best[i + 1][j]
-            if match < j:
+            for match in matches:
+                if match >= j:
+                    break
                 pairs = 1 + best[i + 1][match] + best[match + 1][j]
```

- **Why an LLM makes this mistake:** Taking the nearest partner looks natural, and it removes a loop. The shortcut also never fails on input with one bracket type, because `_cancel_pairs` and `_without_partner` leave nothing for the table to solve there. A model that tests such input, or short crossings such as `([)]`, sees no problem. The table and the walk back through it still look like the standard method.

**Bug 3:** `remove_by_reported_rule`, line 52 (used on line 62), looks up indices in a list, so the function takes quadratic time.

- **What is wrong:** The test `i not in dropped` scans the list for every character. The docstring promises $O(n)$ time, but the cost is $O(n \cdot r)$ for $r$ deleted brackets. This becomes $O(n^2)$ when most brackets go.
- **Minimal input:** Every output is correct, so a small input shows nothing. Use `remove_by_reported_rule("(" * 40_000)`. The original code returned `""` after about 7 seconds on the machine that built this card. The right behavior is the same `""` in a small fraction of a second, and the fixed code took less than 0.01 seconds there.
- **Caught by:** silent: no existing test catches it. The tests for this function use strings of at most 9 characters, and the long tests call only the other functions.
- **Fix:**

```diff
-    dropped: list[int] = []
+    dropped: set[int] = set()
@@
-                dropped.append(i)
+                dropped.add(i)
@@
-    dropped.extend(i for i, _ in stack)
+    dropped.update(i for i, _ in stack)
```

- **Why an LLM makes this mistake:** Collecting items with `append` is the default habit, and `in` reads the same for a list and a set. The other two functions that build a string use a set, so a quick reader assumes that this one does too.
- **Missing test:** Add this method to `ReportedRuleTests`, and add `import time` at the top of the file.

```python
    def test_many_deletions_stay_fast(self):
        text = "(" * 40_000
        start = time.perf_counter()
        result = remove_by_reported_rule(text)
        elapsed = time.perf_counter() - start
        self.assertEqual(result, "")
        self.assertLess(elapsed, 1.0)
```

**Scoring:** Count one point for each of the 3 bugs that you found, proved with an input and fixed.

- **3 points:** This is a strong result. You read past the green tests and checked the stated running time.
- **2 points:** This is a passing result if the two are bugs 1 and 2. Practice comparing each docstring with the cost of every line.
- **1 point or 0 points:** Read `solution.md` again, and then repeat the card on another day.

Take away half a point for a bug that you named without a failing input or a measured time. Take away half a point for each correct piece of code that you reported as a bug. One example is a claim that `remove_by_reported_rule("([)")` must return `"()"`, because that function follows the rule and does not promise a minimum.
