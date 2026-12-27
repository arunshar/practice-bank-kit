# m018 AI review answers

Read this file only after you finish the review card. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `dinosaur_speeds_few_starts`, line 69. The binary search compares `end` with `start + min_dt`, but the contract defines the gap as the computed value of `end - start`.

- **What is wrong:** The two forms are equal in exact arithmetic, but they round differently for fractional times. The search can therefore accept an end whose computed gap is below `min_dt`. It can also skip an end whose computed gap is allowed. For example, `dinosaur_speeds_few_starts([0.6], [1.7], 3, 1.1, 2)` returns `[]`, but the right output is `[(0.6, 1.7, 2.727272727272727)]`. The function then disagrees with `dinosaur_speeds`, although it promises the same result.
- **Minimal input:** `dinosaur_speeds_few_starts([2.0], [2.3], 3, 0.3, 1.1)` returns `[(2.0, 2.3, 10.000000000000005)]`. The right output is `[]`, because `2.3 - 2.0` is `0.2999999999999998` in floating point. `dinosaur_speeds` returns `[]` for the same input.
- **Caught by:** `BaseTests.test_random_fractions_against_brute_force` catches it. No other existing test does, because the others use whole numbers or fractions that are exact in binary.
- **Fix:** Search on the gap itself. The `key` argument needs Python 3.10 or newer.

```diff
-        j = bisect_left(line2, start + min_dt, lo=j)
+        j = bisect_left(line2, min_dt, lo=j, key=lambda end: end - start)
```

- **Why an LLM makes this mistake:** Searching for `start + min_dt` is the standard way to write this step, and it is correct for whole numbers. The model rearranges the inequality as algebra and does not check the rule about computed gaps in the statement.

**Bug 2:** `pairs_faster_than_mph`, lines 153 to 155. The code shortens the window before it pairs the crossings, so the filter changes the pairs.

- **What is wrong:** The statement says that pairs are chosen first and filtered by speed afterward. A slow pair still uses up its crossings. With a shorter window, the slow dinosaur loses its partner, and a later dinosaur takes that crossing. The code then reports a fast pair that the base matching never made.
- **Minimal input:** `pairs_faster_than_mph([0, 1], [2], 88, 1, 5, 40)` returns `[(1, 2, 60.0)]`. The right output is `[]`. The base pair is `(0, 2)` at 30 miles per hour, and the filter removes it.
- **Caught by:** `ThresholdTests.test_mph_is_strict_and_converted` catches it in its last assertion, with starts 0 and 3 and one end at 4.
- **Fix:** Delete the shortcut. The strict comparison in the loop already does the filtering.

```diff
     scaled_distance = distance_feet * SECONDS_PER_HOUR
-    if mph > 0:
-        # A dinosaur slower than mph needs more time than this to cross.
-        max_dt = max(min_dt, min(max_dt, scaled_distance / (FEET_PER_MILE * mph)))
-
     result: list[Match] = []
```

- **Why an LLM makes this mistake:** Moving a filter earlier is a common and useful optimization, and the comment above the line is true for a single dinosaur. The model does not notice that the pairing is greedy, so removing one pair changes the later ones. The sibling function `pairs_faster_than` keeps the right order, which is a good clue for a reviewer.

**Bug 3:** `dinosaur_speeds_closest_first`, line 105. The code rebuilds the whole list of waiting starts for every end.

- **What is wrong:** The list comprehension checks every waiting start each time. When many dinosaurs are between the lines, the scan costs `O(nm)` time, but the docstring promises `O(n + m)`. The returned pairs are always correct, so only the cost is wrong. The latest start is on top of the stack. If it is too old, all the others are too old as well, so one check is enough.
- **Minimal input:** `dinosaur_speeds_closest_first([0, 1, 2], [3, 4, 5], 60, 1, 6)` returns `[(0, 5, 12.0), (1, 4, 20.0), (2, 3, 60.0)]` in both versions. The candidate subtracts 12 times, and the fixed code subtracts 9 times. For 2,000 starts at 0 to 1,999, 2,000 ends at 2,000 to 3,999 and a window of 1 to 4,000, the counts are 2,005,000 and 6,000.
- **Caught by:** silent: no existing test catches it. The large test covers only the other two matchers, and the tests of this function use at most nine crossings on each line.
- **Fix:** Check only the top of the stack.

```diff
-        # Drop the starts that are too old for this end and all later ends.
-        waiting = [start for start in waiting if end - start <= max_dt]
-        if waiting:
+        if waiting and end - waiting[-1] <= max_dt:
             start = waiting.pop()
```

- **Why an LLM makes this mistake:** Removing expired items looks like careful cleanup, and one line of code hides the loop. The model then states the running time of the known stack algorithm and does not count the work in the line it added.

This test method catches Bug 3. Add it to `ClosestFirstTests`. It counts subtractions, so it does not depend on the speed of the machine.

```python
    def test_work_stays_linear_on_a_busy_trail(self):
        class Tick(int):
            subtractions = 0

            def __sub__(self, other):
                Tick.subtractions += 1
                return int(self) - int(other)

        n = 2_000
        line1 = list(range(n))
        line2 = [Tick(n + t) for t in range(n)]
        result = dinosaur_speeds_closest_first(line1, line2, 60, 1, 2 * n)
        self.assertEqual(len(result), n)
        self.assertLessEqual(Tick.subtractions, 4 * (len(line1) + len(line2)))
```

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- **One point for finding it:** The candidate names the function and explains the cause.
- **One point for proving it:** The candidate gives a concrete input with the wrong and right outputs. For Bug 3, an operation count or a timing comparison is the proof.
- **One point for fixing it:** The fix is correct, and the candidate names or writes a test that covers it.

A score of 8 or 9 is strong, and it requires finding Bug 3 without help. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should repeat the card on another day. Subtract one point for each correct piece of code that the candidate reports as a bug and does not withdraw after testing.
