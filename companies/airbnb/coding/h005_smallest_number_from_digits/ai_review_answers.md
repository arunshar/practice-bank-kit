# h005 AI review answers

This card has 3 planted bugs. Existing tests catch two of them, and one is silent. Line numbers refer to the original ai_candidate.py.

**Bug 1:** `smallest_arrangement_with_zeros`, lines 136 and 137, returns the sorted digits whenever there are more digits than the bound has.

- **What is wrong:** More digits means a larger number only when the first digit is not zero. This variant allows leading zeros, so a wide string can still have a small value. The shortcut never compares that value with the bound.
- **Minimal input:** `smallest_arrangement_with_zeros([0, 1], 2)` returns `"01"`, which has the value 1. The right output is `"10"`.
- **Caught by:** `Variants.test_leading_zeros_allowed` (digits `[0, 1, 2]` with bound 13) and `Randomized.test_against_brute_force`.
- **Fix:** Pad the bound to the full width and always run the equal-length walk.

```diff
     width = len(digits)
+    bound = bound.zfill(width)
     if width < len(bound):
         return NO_ANSWER
-    if width > len(bound):
-        return _sorted_text(counts)
     return _match_bound(counts, bound)
```

- **Why an LLM makes this mistake:** The same shortcut is correct in `_smallest_at_least`, where no result starts with a zero. A model tends to copy a working pattern into a variant and miss that the variant removes the rule behind it.

**Bug 2:** `next_number_same_digits`, line 152, uses `<` where it needs `<=` in the search for the swap partner.

- **What is wrong:** The digit that replaces the pivot must be strictly larger than the pivot. With `<`, the scan stops at a digit that equals the pivot. The swap then changes nothing, and the reversed tail makes the number smaller.
- **Minimal input:** `next_number_same_digits(121)` returns `"112"`, which is below 121. The right output is `"211"`.
- **Caught by:** `Randomized.test_integer_forms`. The fixed examples in `Variants.test_next_number` all pass, because none of them repeats the pivot digit in the tail.
- **Fix:** Skip equal digits too.

```diff
-    while digits[swap] < digits[pivot]:
+    while digits[swap] <= digits[pivot]:
         swap -= 1
```

- **Why an LLM makes this mistake:** The next-permutation routine has two similar loops with opposite comparisons, and it is easy to get one boundary wrong. Examples with distinct digits hide the error.

**Bug 3:** `smallest_number`, line 104, sorts the caller's list in place when there is no bound.

- **What is wrong:** `digits.sort()` changes the input. The assumptions in question.md say that the caller's list is not changed. The signature also accepts any `Sequence`, and a tuple has no `sort` method.
- **Minimal input:** Set `digits = [3, 0, 1]` and call `smallest_number(digits)`. The return value `"13"` is right, but `digits` is now `[0, 1, 3]`. It should still be `[3, 0, 1]`. The call `smallest_number((3, 0, 1))` raises `AttributeError`, and it should return `"13"`.
- **Caught by:** silent: no existing test catches it. `EdgeCases.test_input_is_not_changed` calls `smallest_number` only with a bound, and that path does not sort the list.
- **Fix:** Sort a copy.

```diff
     if lower_bound is None:
-        digits.sort()
-        return "".join(str(digit) for digit in digits if digit != 0)
+        return "".join(str(digit) for digit in sorted(digits) if digit != 0)
```

- **Why an LLM makes this mistake:** Sorting in place is a common short idiom, and the returned value is correct. A model checks the return value more readily than the side effects.

This test method catches the silent bug. Add it to `EdgeCases`:

```python
def test_no_bound_call_leaves_input_alone(self):
    digits = [3, 0, 1]
    self.assertEqual(smallest_number(digits), "13")
    self.assertEqual(digits, [3, 0, 1])
    self.assertEqual(smallest_number((3, 0, 1)), "13")
```

**Missing tests:** A strong answer asks for the test above. It also asks for a fixed example of the next larger number with a repeated pivot digit, such as 121. Only the random test covers that case now.

**Scoring:** Give each bug up to 3 points, for a total of 9. One point is for finding it, one is for a failing input with the expected output, and one is for a correct small fix.

- **8 to 9 points:** This is a strong result. You found all 3 bugs, including the silent one.
- **5 to 7 points:** This is a passing result. You probably fixed the two bugs that the tests show and missed the silent one, or you left out a proof.
- **0 to 4 points:** Repeat the card after you read solution.md again.

Take off one point for each report of a bug that is not real, unless you withdraw it after a check.
