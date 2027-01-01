# g152 AI review answers

The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_evaluate`, line 128. The code tests `if call[2]` to ask whether the call already holds a value. A value of 0 is also false in Python, so the code treats a real 0 as missing and replaces it with the next argument.

- **Minimal input:** `evaluate("mul(0, 5)")`
- **Wrong output:** `5`
- **Right output:** `0`
- **Second symptom:** `evaluate("div(0, 0)")` returns `0`, but it must raise `ZeroDivisionError`, because the division never runs.
- **Why it hides:** `add(0, 1)` is still right, because adding 0 changes nothing.
- **Caught by:** `EvaluateTest.test_zero_is_a_real_argument`, with the input `mul(0, 5)`. With only this bug left in the code, `test_powers`, `test_numbers_and_spaces`, `test_deep_nesting`, `test_division_rounds_toward_zero`, `ExactTest.test_errors`, `ExactTest.test_huge_exponent_on_a_small_base` and both random tests also fail.

```diff
-        call[2] = _fit(function(call[2], value)) if call[2] else value
+        call[2] = _fit(function(call[2], value)) if call[1] > 1 else value
```

The fix uses the argument count, which the code increases a few lines earlier. Testing `call[2] is not None` works too.

**Why an LLM makes this mistake:** `if x` is the common short form for "x is present" in Python training data. It is safe for objects and wrong for numbers.

**Bug 2:** `_int_div`, line 60. The code divides with `//`, which rounds down. The statement says that division rounds toward zero. The two rules differ when the signs differ and the division is not exact.

- **Minimal input:** `evaluate("div(-7, 2)")`
- **Wrong output:** `-4`
- **Right output:** `-3`
- **Second symptom:** `evaluate_variadic("div(-7, 2, 2)")` returns `-2`, but the right value is `-1`.
- **Caught by:** `EvaluateTest.test_division_rounds_toward_zero`, with the input `div(-7, 2)`. With only this bug left in the code, `VariadicTest.test_examples` and both random tests also fail.

```diff
-    return a // b
+    quotient = abs(a) // abs(b)
+    return quotient if (a < 0) == (b < 0) else -quotient
```

The fix `int(a / b)` is not good enough. It goes through a float, so it loses digits on `div(9007199254740993, 1)`, which the same test also checks.

**Why an LLM makes this mistake:** `//` is the normal integer division in Python, and it agrees with the rule when both signs are equal. In C++ and Java, `/` on integers rounds toward zero, so a solution translated from those languages picks up this bug. The docstring says "drop the fraction", and the code does something else.

**Bug 3:** `_tokens`, lines 39 and 42. The code recognizes digits with `str.isdigit`, which also accepts digits of other writing systems. The statement allows ASCII digits only. `int` converts many of these characters without an error, so the malformed text gets a value.

- **Minimal input:** `evaluate("add(\u0661,2)")`, where `\u0661` is the Arabic-Indic digit one
- **Wrong output:** `3`
- **Right output:** `ValueError`
- **Caught by:** `EvaluateTest.test_malformed`, with the inputs `add(\u0661,2)` and `add(1\u0661,2)`. A superscript two is rejected anyway, because `int` refuses it, so that input alone would hide the bug.

```diff
-        elif ch == "-" or ch.isdigit():
+        elif ch == "-" or ch in "0123456789":
```

```diff
-            while j < n and text[j].isdigit():
+            while j < n and text[j] in "0123456789":
```

Both lines need the change. With only the first one fixed, `add(1\u0661,2)` still returns a value.

**Why an LLM makes this mistake:** `isdigit` is the name that everyone remembers, and no ordinary example contains a digit from another script.

**Scoring:** There are 3 bugs. Give one point for each bug that you find, one point for a correct failing input with the expected output, and one point for a correct fix. The total is 9 points.

- **8 to 9 points:** This is a strong result. You compared the code with the assumptions line by line.
- **5 to 7 points:** This is a passing result. You found at least two bugs and explained their causes.
- **0 to 4 points:** Practice again. Read the statement line by line and check each rule against the code before you run the tests.

Subtract one point for each reported problem that is not a real bug.
