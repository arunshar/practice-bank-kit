# h007 AI review answers

Read this file after you finish the card. It covers three planted bugs. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_hosting_pairs`, line 75, lets a second host take zero days. The error shows in `ordered_split_pairs`, and in `split_stay_pairs` with `include_full=True`.

- **What is wrong:** The code sets `needed = length - head`. When the first listing is free for the whole range, `needed` is 0. Every other listing then passes the test, even one that is not free on the last day. The statement says that each host takes at least one day.
- **Minimal input:** `ordered_split_pairs({"P": [1, 2], "Q": [1]}, 1, 2)`
- **Wrong output:** `[("P", "Q"), ("Q", "P")]`
- **Right output:** `[("Q", "P")]`
- **Second input:** `split_stay_pairs({"P": [1, 2, 3], "Q": [2]}, 1, 3, include_full=True)` returns `[("P", "Q")]`, and the right output is `[]`.
- **Caught by:** `test_full_listing_needs_a_partner_with_an_end_day`, `test_empty_inputs`, `test_ids_sort_as_strings_and_generators_are_accepted` and `test_against_brute_force` all catch it.
- **Fix:**

```diff
-        needed = length - head
+        needed = max(1, length - head)
```

- **Why an LLM makes this mistake:** The rule "head plus tail reaches the length" is short and sounds complete. The model writes it down and forgets the lower limit of one day. The default of `split_stay_pairs` hides the bug, because it removes the full listings first. `count_split_stay_pairs` handles the full listings in a separate step, so it is correct. With `include_full=True` the two functions disagree on the second input, and comparing them is a quick way to find this bug.

**Bug 2:** `disjoint_split_pairs`, lines 168 and 174, compares only the two streaks and ignores the other free days.

- **What is wrong:** The code accepts a pair when `head + tail == length`. This proves that the two hosted blocks do not overlap. The variant asks for more, because no requested day may be free in both listings. A listing can have a free day outside its streak, and that day can be free in the other listing too.
- **Minimal input:** `disjoint_split_pairs({"P": [1, 3], "Q": [2, 3]}, 1, 3)`
- **Wrong output:** `[("P", "Q")]`
- **Right output:** `[]`, because day 3 is free in both listings.
- **Caught by:** `test_against_brute_force` is the only existing test that catches it. The hand-written variant tests pass.
- **Fix:** Keep the set of requested days, and require that the streak holds all of them. Both sides need the check. All of these changes are inside `disjoint_split_pairs`, because the first removed line also appears in other functions.

```diff
-    streaks = _all_streaks(listings, start, end)
+    free = {listing: _requested_days(days, start, end) for listing, days in listings.items()}
+    streaks = {listing: _streaks(days, start, end) for listing, days in free.items()}
...
-        if 1 <= tail < length:
+        if 1 <= tail < length and len(free[listing]) == tail:
...
-        if 1 <= head < length:
+        if 1 <= head < length and len(free[first]) == head:
```

- **Why an LLM makes this mistake:** The model reuses the helper from the main problem, and the helper has already thrown away the days in the middle. The comment about streaks that "meet exactly" is true for overlapping streaks, but it does not cover the scattered days. A confident comment like this can make a reviewer skip the line.

**Bug 3:** `fewest_stays`, lines 272 to 276, takes quadratic time on a long free run.

- **What is wrong:** The inner `while` loop starts again from every day of a run. A run of `R` days costs about `R * R / 2` steps. The module docstring says that the functions stay fast, and the statement allows about 1,000,000 listed days. One listing with that many days in a row would need about 500 billion steps.
- **Minimal input:** `fewest_stays({"P": range(1, 20_001)}, 1, 20_000)`
- **Wrong output:** The returned value is 1, which is correct, but the call took between 6 and 18 seconds in our runs. The time grows about four times when the number of days doubles.
- **Right output:** The value is 1, and the fixed code returned it in about 0.01 seconds.
- **Caught by:** silent: no existing test catches it. The large test uses runs of at most three days.
- **Fix:** Start the inner loop only on the first day of a run, and then fill in the whole run at once.

```diff
         for day in days:
+            if day - 1 in days:
+                continue
             last = day
             while last + 1 in days:
                 last += 1
-            reach[day] = max(reach.get(day, day), last)
+            for covered in range(day, last + 1):
+                reach[covered] = max(reach.get(covered, covered), last)
```

- **Why an LLM makes this mistake:** The loop looks like the well-known method for the longest run of consecutive numbers in a set. That method is linear only because it skips every day whose previous day is present. The model remembers the loop and drops the skip, and small tests still pass.
- **Missing test:** Add this method to `RandomTests`. The test file already imports `time`.

```python
    def test_fewest_stays_is_fast_on_one_long_run(self):
        homes = {"P": range(1, 20_001)}
        began = time.perf_counter()
        self.assertEqual(fewest_stays(homes, 1, 20_000), 1)
        self.assertLess(time.perf_counter() - began, 1)
```

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the wrong line and the broken rule.
- Give 1 point for a concrete failing input with the actual and expected results. For Bug 3, a timing or a step count is the proof.
- Give 1 point for a fix that passes the tests, plus the test that was missing.

A score of 8 or 9 is strong, and 6 or 7 is a pass. A score of 5 or less means that you should repeat the card on another day. Take away 1 point for each correct line that you report as a bug without a failing input. A candidate who stops when `practicebank test h007 --target candidate` turns green has missed Bug 3, so always compare the running time with the stated limits.
