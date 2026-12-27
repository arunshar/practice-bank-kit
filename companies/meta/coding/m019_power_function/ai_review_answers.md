# m019 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `power`, line 44, inverts the final result when `n` is negative. It should invert the base before the loop.

- **What is wrong:** The loop computes $x^{|n|}$ first. That value can overflow to infinity or underflow to zero even when the contract defines the answer. An overflow makes the inverse 0. An underflow makes the last line divide by zero.
- **Minimal input:** `power(2.0, -1074)` returns `0.0`. The right output is `5e-324`, which is the smallest positive float. For base 2.0, the failures start at `n = -1024`, where the code returns `0.0` and the right output is `5.562684646268003e-309`.
- **Input that raises an error:** `power(0.5, -2147483648)` raises `ZeroDivisionError`. The right output is `inf`, because a result that is too large becomes infinity.
- **Caught by:** `FloatPowerTest.test_all_powers_of_two_in_float_range` and `FloatPowerTest.test_smallest_32_bit_exponent`.
- **Fix:**

```diff
     base = _validated_base(x, n)
+    if n < 0:
+        base = 1.0 / base
     exponent = abs(n)
@@
-    return 1.0 / result if n < 0 else result
+    return result
```

- **Why an LLM makes this mistake:** The rule $x^{-n} = 1 / x^n$ is exact in algebra, and many written solutions apply it as the last step. Small examples such as `power(2.0, -3)` give the right answer in both orders.

**Bug 2:** `power_mod`, line 99, starts with `result = 1`, which is not a valid remainder when `p` is 1.

- **What is wrong:** The result must lie between 0 and `p - 1`. When `n` is 0 the loop never runs, so the starting value is returned without a reduction. For every other exponent the loop reduces the product, and this hides the problem.
- **Minimal input:** `power_mod(5, 0, 1)` returns 1. The right output is 0.
- **Caught by:** `ModularPowerTest.test_question_examples`, `ModularPowerTest.test_modulus_one` and `ModularPowerTest.test_all_small_inputs`.
- **Fix:**

```diff
-    result = 1
+    result = 1 % p
```

- **Why an LLM makes this mistake:** The number 1 is the usual starting value for a product, and the model copies it from the float version. A modulus of 1 is rare, so common examples do not show the error.

**Bug 3:** `power_recursive`, lines 53 and 54, returns before it checks the arguments.

- **What is wrong:** The test `n == 0` runs before `_validated_base`. An invalid `x` is accepted whenever `n` is 0. The values `0.0` and `False` are also accepted as `n`, because both compare equal to 0 in Python. The statement says that these inputs raise `ValueError`, and that this function follows the same rules as `power`.
- **Minimal input:** `power_recursive("2", 0)` returns `1.0`. The right output is a `ValueError`.
- **More inputs:** `power_recursive(2.0, False)` and `power_recursive(10**400, 0)` also return `1.0`, and both should raise `ValueError`. The iterative `power` raises it for all three inputs.
- **Caught by:** silent: no existing test catches it. `FloatPowerTest.test_bad_types` never uses an exponent that equals 0.
- **Fix:** `_power_nonnegative` already handles an exponent of 0, so the early return can go.

```diff
-    if n == 0:
-        return 1.0
     base = _validated_base(x, n)
```

- **Why an LLM makes this mistake:** A recursive function usually opens with its base case, so the model writes that line first. The validation was added below it, and the result is still right for every valid input.
- **Missing test:** Add this method to `FloatPowerTest` in `test_solution.py`. It fails on the candidate and passes after the fix.

```python
    def test_zero_exponent_still_validates_arguments(self):
        for function in BOTH:
            for x, n in [
                ("2", 0), (None, 0), (True, 0), (10**400, 0),
                (2.0, 0.0), (2.0, False),
            ]:
                with self.subTest(function=function.__name__, x=type(x), n=n):
                    with self.assertRaises(ValueError):
                        function(x, n)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the function and the cause.
- Give 1 point for proof, which means a concrete input with the actual and the expected result.
- Give 1 point for a correct small fix that keeps the other tests green.
- A score of 8 or 9 is strong, and it must include the silent bug. A score of 5 to 7 is a pass with gaps. A score of 4 or less means you should repeat the card.
- Take away 1 point for each correct piece of code that you report as a bug without a failing input. The extended Euclid helper, the single recursive call in `_power_nonnegative` and the use of `abs(n)` are correct in Python.
