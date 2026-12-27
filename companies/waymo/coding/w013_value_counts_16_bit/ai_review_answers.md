# w013 AI review answers

Do not read this file before you finish the card in `ai_review.md`.

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. The unchanged candidate passes 37 of 48 tests.

**Bug 1:** `count_values_prefix`, lines 16 and 46 to 56. All calls share one module-level table, and a call that raises an error leaves its counts behind.

- **What is wrong:** The scan at the end sets each used slot back to 0, so the table is clean after a normal call. An invalid item raises `ValueError` inside the first loop, before that scan runs. The items counted before it stay in `_COUNTS`, and the next call reports them as its own. The shared table is also unsafe when two threads count at the same time.
- **Minimal input:** Call `count_values([3, -1])`, which correctly raises `ValueError`. Then call `count_values([9])`.
- **Wrong output:** The second call returns `[(3, 1), (9, 1)]`.
- **Right output:** The second call returns `[(9, 1)]`.
- **Caught by:** `CountValuesTest.test_single_item`, `CountValuesPrefixTest.test_zero_length` and `CountValuesPrefixTest.test_counts_only_the_prefix`. Each one fails only because a test that expects `ValueError` runs just before it. All three pass when you run them alone, and that difference is the clue that state leaks between calls.
- **Fix:** Create the table inside the call, and delete the module-level `_COUNTS` and its comment.

```diff
-_COUNTS = [0] * VALUE_LIMIT
...
+    counts = [0] * VALUE_LIMIT
     for index in range(length):
         value = buffer[index]
         _check_value(value, VALUE_LIMIT)
-        _COUNTS[value] += 1
+        counts[value] += 1

-    pairs: List[Tuple[int, int]] = []
-    for value, count in enumerate(_COUNTS):
-        if count:
-            pairs.append((value, count))
-            _COUNTS[value] = 0
-    return pairs
+    return [(value, count) for value, count in enumerate(counts) if count]
```

- **Why an LLM makes this mistake:** Reusing a buffer is a well-known way to save allocations, and follow-up 4 asks about many small calls. The model checks that the normal path cleans up, and it does not follow the path where an exception leaves the function early.

**Bug 2:** `_counting_sort_by_half`, line 71. The counting sort is not stable, so the 32-bit result can be out of order.

- **What is wrong:** `slot_end` holds the end of each key's block, and the loop fills each block from the back. The loop reads the input from the front, so items with equal keys come out in reverse order. The second pass must keep the order that the first pass made. It reverses that order instead, so values with the same high half come out in descending order.
- **Minimal input:** `count_values_32_bit([1, 2])`
- **Wrong output:** `[(2, 1), (1, 1)]`
- **Right output:** `[(1, 1), (2, 1)]`
- **Caught by:** Eight tests of `CountValues32BitTest` catch it. They are `test_source_example`, `test_equal_counts_follow_value_order`, `test_last_run_has_one_item`, `test_values_around_byte_borders`, `test_same_high_half`, `test_values_that_differ_in_one_bit`, `test_random_against_brute_force` and `test_random_mixed_halves`.
- **Fix:** Read the input from the back when the blocks fill from the back.

```diff
-    for value in values:
+    for value in reversed(values):
         key = (value >> shift) & mask
         slot_end[key] -= 1
         result[slot_end[key]] = value
```

- **Why an LLM makes this mistake:** Two correct versions of counting sort are common. One uses block starts with a forward loop, and the other uses block ends with a backward loop. The model mixes the two. A single pass still sorts by its key, so the function looks correct when it is read alone.

**Bug 3:** `render_input`, lines 115 and 116. The shortcut for n = 0 returns before the number of values is checked.

- **What is wrong:** The statement says that `render_input` raises `ValueError` if the text does not hold exactly n values. When n is 0, the function returns an empty string and never looks at the remaining tokens. Extra values are dropped without an error, and so is text that is not a number.
- **Minimal input:** `render_input("0\n5")`
- **Wrong output:** `""`
- **Right output:** The call raises `ValueError`.
- **Caught by:** silent: no existing test catches it. The tests use n = 0 only with no values after it, and the test of an extra value uses n = 1.
- **Fix:** Delete the shortcut. The general path already returns an empty string for n = 0 with no values.

```diff
     n = _parse_number(tokens[0])
-    if n == 0:
-        return ""
-
     values = [_parse_number(token) for token in tokens[1:]]
```

- **Why an LLM makes this mistake:** Models often add an early return for empty input because it looks careful. The return gives the right answer for valid input, so it hides the fact that it also skips a check.

Add this method to `RenderInputTest`. It fails on the candidate and passes after the fix.

```python
    def test_rejects_values_after_zero_n(self):
        for text in ("0\n5", "0\nx"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                render_input(text)
```

**Scoring:** Give each of the 3 bugs up to 3 points, for a total of 9.

- Give 1 point for naming the wrong line and the rule that it breaks.
- Give 1 point for a small failing input with the right expected output.
- Give 1 point for a correct fix that keeps the other tests green.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug by reading the statement, and you proved it. |
| 5 to 7 | This is a passing result. You fixed the bugs that the tests show, and you should practice reading for untested cases. |
| 0 to 4 | Try the card again after you reread the Assumptions section of the question. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input. For Bug 1, a proof needs two calls in a row. The best missing-test answer names n = 0 with extra values, and a valid call right after a rejected call in the same test.
