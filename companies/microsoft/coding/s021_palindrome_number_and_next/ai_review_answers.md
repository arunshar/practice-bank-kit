# s021 AI review card, answer key

Do not read this file before your timed attempt. The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent.

**Bug 1:** `_digit_count`, line 36.

- **What is wrong:** The code counts digits with `math.log10`, which returns a rounded float. For 999999999999999 (15 nines) the true logarithm is just below 15, but the nearest float is exactly 15.0. The function then reports 16 digits. Both integer searches use this length, so they take the wrong half and mirror it to the wrong size. The question allows 19 digits, so these inputs are in range.
- **Minimal input:** `next_greater_palindrome(999999999999998)`. This is 10^15 - 2, the smallest input that gets a wrong length.
- **Wrong output:** `1000000000000001`. The code skips a valid palindrome.
- **Right output:** `999999999999999`.
- **Second symptom:** `previous_smaller_palindrome(999999999999999)` returns `99999999999999` (14 nines), and the right answer is `999999989999999`.
- **Caught by:** silent: no existing test catches it. The tests do call `next_greater_palindrome` on all nines, but the wrong length happens to give the right answer there. The random large inputs almost never land this close to a power of ten.
- **Fix:**

```diff
-    if x == 0:
-        return 1
-    return int(math.log10(x)) + 1
+    length, power = 1, 10
+    while power <= x:
+        length += 1
+        power *= 10
+    return length
```

The `import math` line is then unused, so remove it too.

- **Why an LLM makes this mistake:** `int(math.log10(x)) + 1` is a very common one-line digit count, and it is right for every small number. The model repeats it without asking how many digits a float can hold.
- **Test that catches it:** Add the method to `BeyondMachineSize`, which already has the imports it needs.

```python
def test_just_below_every_power_of_ten(self):
    for k in range(1, 60):
        nines = 10 ** k - 1
        self.assertEqual(next_greater_palindrome(nines - 1), nines, k)
        below = previous_smaller_palindrome(nines)
        self.assertEqual(next_greater_palindrome(below), nines, k)
```

**Bug 2:** `next_greater_palindrome_digits`, line 81.

- **What is wrong:** `str.isdigit` accepts digits from other scripts and also superscript digits. The statement allows only the ten ASCII digits and asks for `ValueError` on anything else. The function's own docstring says the same.
- **Minimal input:** `next_greater_palindrome_digits("\u0661")`, which is the Arabic-Indic digit one.
- **Wrong output:** `"2"`. No error is raised.
- **Right output:** `ValueError`.
- **Caught by:** `DigitStrings.test_bad_strings`.
- **Fix:**

```diff
-    if not digits.isdigit():
+    if not (digits.isascii() and digits.isdigit()):
```

- **Why an LLM makes this mistake:** The name `isdigit` sounds like the exact rule, and it rejects signs, spaces, letters and the empty string. Most training examples use only ASCII input, so the difference never shows.

**Bug 3:** `previous_smaller_palindrome`, lines 107 to 109 and line 114.

- **What is wrong:** The code treats only an exact power of ten as the case where the answer loses a digit. The same thing happens for a palindrome such as 11, 101 or 1001. Its mirror is not below `x`, and its half is a power of ten. Subtracting 1 makes the half one digit shorter (or 0), but the last line still mirrors it as if the length had not changed.
- **Minimal input:** `previous_smaller_palindrome(11)`.
- **Wrong output:** `0`. In the same way, `101` gives `9` and `1001` gives `99`.
- **Right output:** `9`. The right answers for `101` and `1001` are `99` and `999`.
- **Caught by:** `Previous.test_examples_and_edges`, `Previous.test_every_small_number`, `BeyondMachineSize.test_around_every_power_of_ten` and `BeyondMachineSize.test_next_and_previous_undo_each_other`.
- **Fix:** Test the half after the mirror has failed. This check also covers the exact powers of ten, so the early return can go.

```diff
-    if x == 10 ** (length - 1):
-        # A power of ten sits just above a number made only of nines (or above 0).
-        return x - 1
     half = _leading_half(x, length)
     candidate = _mirror(half, length)
     if candidate < x:
         return candidate
+    if half == 10 ** ((length - 1) // 2):
+        # Every smaller half is shorter, so the answer is all nines (or 0 for x = 1).
+        return 10 ** (length - 1) - 1
     return _mirror(half - 1, length)
```

- **Why an LLM makes this mistake:** The prompt gives `1000` as an example, so the model writes a special case for that shape of input. In the other direction, one special case for all nines is enough. The model assumes that the two directions are symmetric, but here two kinds of input lose a digit.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find and prove (1 point):** The candidate names the faulty lines and gives a concrete input with the wrong and the right result. For Bug 1, a general remark that floats are risky earns half a point. A full point needs a failing input.
- **Fix (1 point):** The change is correct and small, and it breaks no other test. For Bug 3, a special case for `11` alone earns nothing, because `101` and `1001` still fail. Adding a small constant to the logarithm in Bug 1 also earns nothing, because it only moves the error.
- **Explain and test (1 point):** The candidate says why the code is wrong and names a test that would catch it.

| Points | Reading |
|---|---|
| 8 to 9 | Strong. The silent bug was found and proved. |
| 5 to 7 | Good. Both bugs that the tests catch were handled well. |
| 3 to 4 | Mixed. The candidate leaned on the failing tests and explained little. |
| 0 to 2 | Practice again after you review `solution.md`. |

Take away 1 point for each correct piece of code that is reported as a bug without a failing input. A likely false alarm is `return x + 2` in `next_greater_palindrome`. It is right, because `x` is all nines on that line. Another one is the string comparison `candidate > digits`, which is safe because both strings have the same length.
