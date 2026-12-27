# a022 AI review answers

Do not read this file before you try the card. The candidate has three planted bugs. Two of them fail existing tests, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_least_damage_start`, line 59, takes the minimum over the whole rest of the list and not over the rest of the window.

- **What is wrong:** The early window starts at `run` and ends just before `run + size`. Only the labels from `last` to `run + size - 1` can move in front of the ascending run. The slice `values[last:]` also reads labels past the end of that window. A small label there makes the code reject the early window and sort the last window, which gives a smaller list.
- **Minimal input:** `maximize_shipment_order([2, 4, 3, 1], 3)` returns `[2, 1, 3, 4]`, and the right answer is `[2, 3, 4, 1]`. For the same input, `best_window_start` returns 2, and the right answer is 1. The function `best_window_starts_for_all_sizes` uses its own correct test, so the two functions disagree with each other.
- **Caught by:** `BruteForceTests.test_label_just_past_the_window_does_not_matter`, `ExampleTests.test_early_window_beats_last_window`, `ExampleTests.test_repeats_example`, `BruteForceTests.test_every_short_list_with_repeats`, `BruteForceTests.test_random_longer_lists_with_repeats` and `BruteForceTests.test_two_operations_never_beat_one` fail only because of this bug. `BruteForceTests.test_every_permutation_up_to_seven` and `BruteForceTests.test_random_longer_lists` also catch it, but they stay red until Bug 2 is fixed too.
- **Fix:**

```diff
-    if min(values[last:]) >= values[last - 1]:
+    if min(values[last:run + size]) >= values[last - 1]:
         return run
```

- **Why an LLM makes this mistake:** The last window does end at the end of the list, so `values[last:]` is the right slice for that window. The model carries the same slice over to the rival window, which ends earlier. The idea "nothing later is smaller" also sounds correct in words, because the words do not say where "later" stops.

**Bug 2:** `minimize_shipment_order`, line 97, accepts a smaller label that is one position too far away.

- **What is wrong:** A window of size $k$ that starts at position $p$ covers positions $p$ to $p+k-1$. The next smaller label must therefore be at a distance of at most $k-1$. The check `<= window_size` also accepts the distance $k$. The code then stops at a position that no window can lower, and it sorts a window that cannot give the smallest list.
- **Minimal input:** `minimize_shipment_order([2, 3, 1], 2)` returns `[2, 3, 1]`, and the right answer is `[2, 1, 3]`.
- **Caught by:** `BruteForceTests.test_every_permutation_up_to_seven` and `BruteForceTests.test_random_longer_lists`. No hand-written example catches it. After Bug 1 is fixed, these two tests are the only ones that still fail.
- **Fix:**

```diff
-        if smaller < n and smaller - position <= window_size:
+        if smaller < n and smaller - position < window_size:
```

- **Why an LLM makes this mistake:** The phrase "within the window size" maps easily to `<= window_size`. The model mixes up the number of positions in a window with the largest distance between two of them. The example from the statement passes with both versions, so nothing prompts a second look.

**Bug 3:** `maximize_order_with_repeats`, lines 109 to 112, copies and scans every window to look for one that is already sorted.

- **What is wrong:** Each of the $n-k+1$ windows costs $O(k)$ time for the two slices alone, so the search costs $O((n-k+1)k)$. The intended cost of the whole function is $O(n + k \log k)$, and the module docstring claims that cost. For $n = 2 \cdot 10^5$ and $k = n/2$, the slices alone copy about $2 \cdot 10^{10}$ elements. The returned lists are not affected by this bug.
- **Minimal input:** Use `list(range(h)) * 2` as the values and `h + 1` as the window size. No window is sorted, but the window at 0-based start `i` begins with an ascending stretch of `h - i` values, so most of the scans run for a long time before they stop. The wrong behavior is the growth in running time. In one local run, `h = 10_000` took about 1.4 seconds and `h = 20_000` took about 5.7 seconds. With the fix, they took about 0.002 and 0.003 seconds. On a small case, `h = 200` makes the code copy more than 40,000 values out of a list of 400 values. The returned list is right in both versions.
- **Caught by:** This bug is silent: no existing test catches it. `LargeInputTests.test_largest_size_is_fast` never calls `maximize_order_with_repeats`.
- **Fix:**

```diff
-    for start in range(n - window_size + 1):
-        window = values[start:start + window_size]
-        if all(a <= b for a, b in zip(window, window[1:])):
+    run_length = 0
+    for i, value in enumerate(values):
+        run_length = run_length + 1 if i > 0 and values[i - 1] <= value else 1
+        if run_length == window_size:
             return list(values)
```

- **Why an LLM makes this mistake:** The helper `_best_start` uses a strict comparison, so it does not fit equal values. The model writes a new check for the variant and translates the sentence "some window is already sorted" directly into code. The slice and the `all` call look like one cheap step per window, and the claim in the docstring is never checked against the new loop.

This test catches Bug 3 without a timer. It counts the values that the function reads from its input. The fixed code reads a small multiple of $n$ values, so the limit of $20n$ leaves room for other linear solutions. Add the class and the test case to `test_solution.py`:

```python
class CountingList(list):
    """A list that counts how many of its values are read."""

    reads = 0

    def __iter__(self):
        self.reads += len(self)
        return super().__iter__()

    def __getitem__(self, key):
        result = super().__getitem__(key)
        self.reads += len(result) if isinstance(key, slice) else 1
        return result

class RepeatsCostTests(unittest.TestCase):
    def test_repeats_reads_a_linear_number_of_values(self):
        half = 200
        values = CountingList(list(range(half)) * 2)
        result = maximize_order_with_repeats(values, half + 1)
        self.assertEqual(result, [*range(half - 1), *range(half), half - 1])
        self.assertLessEqual(values.reads, 20 * len(values))
```

The counter sees only reads from the input list. A version that copies the input first and then scans every window of the copy needs a timed test on a large input.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the bug and its line.
- Give 1 point for proof. Bugs 1 and 2 need a failing input with the wrong and the right output. Bug 3 needs a cost argument, a count or a measurement.
- Give 1 point for a correct small fix that keeps the other tests green.

A score of 8 or 9 is strong, and it needs Bug 3. A score of 5 to 7 is a pass if Bugs 1 and 2 are both fixed. A score below 5 means that you should practice this card again. Take off 1 point for each false alarm that you insist on after checking it. A candidate who only makes the failing tests pass can earn at most 6 points, because the tests do not show Bug 3.
