# p020 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

## The bugs

**Bug 1:** `FoodRatings.changeRating`, line 66, pushes a heap entry only when the rating rises.

- **What is wrong:** After a rating falls, the map holds the new rating but the heap holds only the old entry. `highestRated` sees that the old entry disagrees with the map and pops it. The food then has no entry at all, so later queries cannot find it. The heap method needs one entry with the current rating for every food.
- **Minimal input:** Use `FoodRatings(["a", "b"], ["x", "x"], [9, 5])`, then `changeRating("a", 6)`, then `highestRated("x")`.
- **Wrong output:** The query returns `"b"`.
- **Right output:** The query returns `"a"`, because 6 is still larger than 5.
- **Second symptom:** With one food rated 5 that drops to 1, the heap becomes empty and the query raises `IndexError`. The right answer is that food.
- **Caught by:** `FoodRatingsTest.test_single_food_cuisine`, `FoodRatingsTest.test_old_entry_tied_with_the_answer` and `FoodRatingsTest.test_random_against_scan` catch it. `test_lowering_the_best` misses it, because each lowered food there falls below the correct answer.
- **Fix:**

```diff
-        if newRating > old_rating:
+        if newRating != old_rating:
```

- **Why an LLM makes it:** The shortcut looks like a safe saving, because a lower rating seems unable to produce a new best food. The model forgets that the query deletes old entries and does not replace them.

**Bug 2:** `FoodCatalog._is_current`, lines 218 to 221, checks the rating of an entry but ignores its cuisine.

- **What is wrong:** A removed food may come back under another cuisine. Its old entry stays in the first heap. If the new rating equals the old one, that entry still looks valid, so the food appears in a cuisine that it has left. The rebuild in `_compact_if_large` uses the same check, so it can also keep such entries.
- **Minimal input:** Use `FoodCatalog(["a", "b"], ["x", "x"], [9, 5])`, then `removeFood("a")`, then `addFood("a", "y", 9)`, then `highestRated("x")`.
- **Wrong output:** The query returns `"a"`.
- **Right output:** The query returns `"b"`, because `"a"` now belongs to cuisine `"y"`.
- **Caught by:** `FoodCatalogTest.test_food_moves_to_another_cuisine_with_the_same_rating` and `FoodCatalogTest.test_random_menu_against_scan` catch it.
- **Fix:** Pass the cuisine to the check, and update both callers.

```diff
-    def _is_current(self, entry: tuple[int, str]) -> bool:
+    def _is_current(self, cuisine: str, entry: tuple[int, str]) -> bool:
         """Return whether a heap entry still matches the stored rating of its food."""
         negated, food = entry
-        return food in self._info and self._info[food][1] == -negated
+        return self._info.get(food) == (cuisine, -negated)
```

```diff
-            if self._is_current(entry) and entry[1] not in best:
+            if self._is_current(cuisine, entry) and entry[1] not in best:
```

```diff
-            fresh = list({entry for entry in heap if self._is_current(entry)})
+            fresh = list({entry for entry in heap if self._is_current(cuisine, entry)})
```

- **Why an LLM makes it:** In the base class a food never changes its cuisine, so comparing the rating is enough. The model carries that check into the variant and does not ask which new rule breaks it.

**Bug 3:** `FoodCatalog.topRated`, line 198, searches a list to skip repeated foods.

- **What is wrong:** `entry[1] not in best` scans every food picked so far. The answers are correct, but a call with a large `k` makes about k²/2 name comparisons. The heap method should cost O((k + s) log m), where s counts the discarded entries and m is the size of the heap.
- **Minimal input:** Put `n` foods with different ratings in one cuisine and call `topRated("x", n)`. With `n = 2000` the growth is already clear.
- **Wrong output:** The returned list is right, but the call makes 1,999,000 name comparisons, which is n(n - 1)/2 for n = 2000. In one local run, 20,000 foods took about 1.3 seconds, and doubling `n` made the call about four times slower.
- **Right output:** The same list comes back without a scan of the earlier picks. In the same local run, the fixed code took about 0.01 seconds for 20,000 foods.
- **Caught by:** This bug is silent: no existing test catches it. The largest test has 20,000 foods, but it calls only `highestRated`, which uses `k = 1`. Every `topRated` test has fewer than 10 foods.
- **Fix:** Equal entries leave the heap one after the other, so one comparison with the last kept entry is enough.

```diff
-            if self._is_current(entry) and entry[1] not in best:
+            if self._is_current(entry) and (not kept or kept[-1] != entry):
```

A separate set of picked names is also a correct fix. If you fix Bug 2 as well, keep `cuisine` as the first argument of `_is_current` on this line.

- **Why an LLM makes it:** `not in` on a result list reads well and passes every small test. The cost is hidden, because the same operator is fast on a set and slow on a list.

This test belongs in `FoodCatalogTest`, and it catches Bug 3. It counts name comparisons, so it does not depend on the speed of the machine:

```python
    def test_full_ranking_does_not_compare_every_pair_of_names(self):
        class CountingName(str):
            comparisons = 0
            __hash__ = str.__hash__

            def __eq__(self, other):
                CountingName.comparisons += 1
                return str.__eq__(self, other)

        n = 2_000
        names = [f"f{i:04d}" for i in range(n)]
        s = FoodCatalog([CountingName(name) for name in names], ["x"] * n, range(1, n + 1))
        CountingName.comparisons = 0
        self.assertEqual(s.topRated("x", n), names[::-1])
        self.assertLess(CountingName.comparisons, 50 * n)
```

## Scoring

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the function and the broken rule.
- Give 1 point for a concrete failing input with the wrong output and the right output. For Bug 3, a count or a timing that grows with the square of `k` is the proof.
- Give 1 point for a correct fix that breaks no other test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It includes the silent bug, which the tests do not show. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Compare each class with its rules before you run the tests. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input. Someone who only follows the failing tests can score at most 6.
