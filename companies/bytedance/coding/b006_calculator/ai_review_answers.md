# b006 AI review answers

Finish [ai_review.md](ai_review.md) before you read this file. The candidate has three planted bugs, and the existing tests catch all three. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_divide`, line 45. The quotient goes through floating point.

- **What is wrong:** `a / b` is a float, and a float holds only 53 significant bits. The result can be wrong once `a` is above $2^{53}$. The question promises that the inputs and the answer fit in 32 bits, but it makes no promise about intermediate values. All three functions call this helper, so all three are wrong.
- **Failing input:** `calculate("94906267*94906267/1-94906267*94906267")` returns `-1`. The right answer is `0`. The product is 9007199515875289, and the float drops it to 9007199515875288.
- **A second symptom:** `calculate_with_power("2^2000/3*0")` raises `OverflowError`, because the quotient is too large for a float. The right answer is `0`, and only the intermediate value is large.
- **Caught by:** `TestArithmetic.test_large_intermediate_value_stays_exact`. No other existing test catches it.
- **Fix:**

```diff
-    return int(a / b)
+    quotient = abs(a) // abs(b)
+    return quotient if (a < 0) == (b < 0) else -quotient
```

- **Why an LLM makes this mistake:** `int(a / b)` is the common short answer for division that rounds toward zero in Python, and it appears in many published solutions. It fixes the visible problem with `//` on negative numbers, and it passes every small example.

**Bug 2:** `calculate`, line 84. The waiting sign is not cleared after a bracket closes.

- **What is wrong:** At `)`, the code restores `negative` from the stack and applies it to the value of the bracket. It never sets `negative` back to `False`. The sign then applies a second time, to the next operand. The branch for plain numbers clears the flag, so only a minus before a bracket shows the problem.
- **Failing input:** `calculate("-(2)+3")` returns `-5`. The right answer is `1`. In the same way, `calculate("-(2)*3")` returns `6` and the right answer is `-6`.
- **Caught by:** `TestExamples.test_own_examples`, `TestSigns.test_sign_and_brackets`, `TestAdversarial.test_waiting_sign_and_operator_survive_brackets` and `TestRandomized.test_signed_against_parser`.
- **Fix:**

```diff
             total, term, op, negative = stack.pop()
             total, term = _combine(total, term, op, -value if negative else value)
+            negative = False
```

- **Why an LLM makes this mistake:** Two branches join an operand to the running pair, and each one needs the same cleanup. A model often writes the cleanup in the first branch and leaves it out of the second. The line that restores the saved state also looks complete by itself.

**Bug 3:** `_power`, line 131. The shortcut for small bases ignores whether the exponent is even.

- **What is wrong:** The shortcut returns the base itself for `-1`, `0` and `1`. That is right for `0` and `1` with a positive exponent. For `-1` it is right only when the exponent is odd.
- **Failing input:** `calculate_with_power("(-1)^2")` returns `-1`. The right answer is `1`.
- **Caught by:** `TestRandomized.test_power_against_parser`. No hand-written test catches it, because `test_size_limit` tries `-1` only with the odd exponent 999999999. The random failure is a long expression, so you must reduce it to a small input yourself.
- **Fix:**

```diff
-        return base
+        return base if exponent % 2 else abs(base)
```

Returning `1` for every even exponent is a wrong fix, because it turns `0^2` into `1`.

- **Why an LLM makes this mistake:** The question lists `-1`, `0` and `1` together as the bases that are exempt from the size limit. The model turns that one group into one rule. The comment above the line is true about size, and it draws attention away from the sign.

**Missing tests:** The random test finds Bug 3 only by chance. When I replaced its seed with each value from 0 to 39, it caught the bug with 36 of the 40 seeds. A direct test always catches the bug, and it gives a short failure message. Add this method to `TestPower`:

```python
    def test_minus_one_follows_the_parity_of_the_exponent(self):
        for text, value in (("(-1)^2", 1), ("(-1)^3", -1), ("(0-1)^4", 1),
                            ("(-1)^999999998", 1), ("0^2", 0), ("1^2", 1)):
            self.assertEqual(calculate_with_power(text), value, text)
```

Bug 1 also depends on one test. A good addition is a random test that multiplies several large numbers before it divides, and compares the result with integer arithmetic.

**Failures after each single fix:** The original candidate fails 6 of the 34 tests.

| Fixed alone | Failing tests left | Tests that start to pass |
|---|---|---|
| Bug 1 | 5 | `test_large_intermediate_value_stays_exact` |
| Bug 2 | 2 | the four tests listed under Bug 2 |
| Bug 3 | 5 | `test_power_against_parser` |
| All three | 0 | all six |

**Scoring:** Give up to 3 points for each bug, and up to 3 more for the review as a whole. The total is 12.

| Points | What earns them |
|---|---|
| 1 per bug | You name the function and explain the cause. |
| 1 per bug | You give a small failing input with the right expected output. |
| 1 per bug | Your fix is correct and breaks nothing else. |
| 1 | You found at least one bug by reading, before you ran the tests. |
| 1 | You name the weak tests: the single check on large division, and the missing even power of `-1`. |
| 1 | You report no false bugs, or you withdraw them after a check. |

- **10 to 12 points:** This is a strong result. You found all three bugs and proved them.
- **7 to 9 points:** This is a pass. You probably missed one bug or skipped a proof.
- **6 points or fewer:** Practise again. Trace each state variable through every branch, and test each shortcut against the general rule.
