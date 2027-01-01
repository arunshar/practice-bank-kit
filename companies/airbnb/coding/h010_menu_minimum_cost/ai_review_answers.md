# h010 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** The tie-break in `cheapest_order` ignores the number of bundles (lines 63 to 75, with the comparison built on line 69).

- **What is wrong:** The table stores `(total, positions)`. When two totals are equal, Python compares the positions next, so an order with more bundles can win. Assumption 2 says that the order with the fewest bundles wins, and that the list of positions decides only after that.
- **Minimal input:** `cheapest_order([(["a"], 100), (["b"], 100), (["a", "b"], 200)], ["a", "b"])`
- **Wrong output:** `(200, [0, 1])`
- **Right output:** `(200, [2])`
- **Caught by:** `BaseTests.test_tie_prefers_fewer_bundles` is the clearest one. These tests also fail: `BaseTests.test_all_free_menu_uses_no_useless_bundle`, `BaseTests.test_free_and_empty_bundles`, `BaseTests.test_random_against_brute_force`, `CountTests.test_one_portion_each_matches_base` and `EachOnceTests.test_one_portion_each_is_the_base_problem`.
- **Fix:**

```diff
-    best: dict[int, tuple[int, tuple[int, ...]]] = {0: (0, ())}
+    best: dict[int, tuple[int, int, tuple[int, ...]]] = {0: (0, 0, ())}
...
-        for covered, (total, picks) in list(best.items()):
+        for covered, (total, count, picks) in list(best.items()):
...
-            candidate = (total + price, picks + (position,))
+            candidate = (total + price, count + 1, picks + (position,))
...
-    total, picks = best[full_mask]
+    total, _, picks = best[full_mask]
```

- **Why an LLM makes this mistake:** The usual form of this problem returns only the total, or any one best order. Comparing tuples looks like it handles ties by itself, so the missing middle key is easy to overlook. `cheapest_order_with_counts` does keep the count, and that difference is a useful clue. `cheapest_order_any_tie` promises no tie-break, so it does not need one.

**Bug 2:** `cheapest_order_with_counts` counts a repeated food in a bundle as one portion (line 144).

- **What is wrong:** `1 if food in foods else 0` only asks whether the food is present. Variant 2 says that a food listed twice in a bundle supplies two portions. The code therefore buys too many bundles.
- **Minimal input:** `cheapest_order_with_counts([(["egg", "egg"], 150)], {"egg": 2})`
- **Wrong output:** `(300, [0, 0])`
- **Right output:** `(150, [0])`
- **Caught by:** `CountTests.test_repeated_name_is_another_portion`, `CountTests.test_extra_portions_are_allowed`, `CountTests.test_random_against_brute_force` and `EachOnceTests.test_random_against_brute_force`.
- **Fix:**

```diff
-        supply = tuple(1 if food in foods else 0 for food in needed)
+        supply = tuple(list(foods).count(food) for food in needed)
```

- **Why an LLM makes this mistake:** In the base problem a repeated name counts once, so a membership check is right there. The model carries that idea into the variant and misses the one rule that changed. The examples in variants 2 and 3 use bundles without repeats, so they still pass.

**Bug 3:** `cheapest_order_with_counts` skips the menu check when no portions are needed (lines 133 to 135).

- **What is wrong:** The early return for an empty goal runs before `_validate_menu(menu)`. Assumption 6 says that bad bundles raise `ValueError` even when the wish list is empty. The other two functions follow this rule, and this function does not.
- **Minimal input:** `cheapest_order_with_counts([(["a"], -1)], {})`
- **Wrong output:** `(0, [])`
- **Right output:** The call raises `ValueError`.
- **Caught by:** silent: no existing test catches it. `BaseTests.test_bad_input` checks a bad menu with an empty wish list only for `cheapest_order`, and `AnyTieTests.test_bad_input` does so only for `cheapest_order_any_tie`. `CountTests.test_bad_input` uses a bad menu only with a food that is needed.
- **Fix:**

```diff
+    _validate_menu(menu)
     _validate_foods(wanted_counts)
...
     if not needed:
         return 0, []
-    _validate_menu(menu)
```

- **Test that catches it:** Add this method to `CountTests`.

```python
    def test_bad_menu_raises_even_when_nothing_is_needed(self):
        bad_menus = ([(["a"], -1)], [(["a"], 1.5)], [("tea", 1)], [([""], 1)])
        for menu in bad_menus:
            for counts in ({}, {"a": 0}):
                with self.subTest(menu=menu, counts=counts):
                    with self.assertRaises(ValueError):
                        cheapest_order_with_counts(menu, counts)
```

- **Why an LLM makes this mistake:** An early return for the trivial case looks clean and saves work. The model places it as soon as the needed foods are known, and it does not check the order against the rule about bad input.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the rule in `question.md` that it breaks.
- Give 1 point for a small failing input with both the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The candidate also found and proved the silent bug. |
| 6 to 7 | This is a good review. Both bugs that the tests catch are fixed, but the silent bug is missing or only partly proved. |
| 3 to 5 | This is a partial review. The candidate relied on the failing tests and did not compare the code with every rule. |
| 0 to 2 | This needs another attempt after a fresh reading of the assumptions. |

Take away 1 point for each false claim of a bug that the candidate does not withdraw after testing it. A strong candidate also says that the missing test is a bad menu with nothing to buy in the portions variant.
