# u009 AI review answers

The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `evaluate`, line 83. The code tests `if not first:` to ask whether the first argument is still missing. A first argument of 0 is also false in Python, so the code treats a real 0 as missing and waits for a second comma.

- **Minimal input:** `evaluate("add(0,1)")`
- **Wrong output:** `ValueError: expected ',' in 'add', found ')'`
- **Right output:** `1`
- **Second symptom:** `evaluate("add(0,1,2)")` returns `3`, but it must raise `ValueError` because `add` takes exactly two arguments.
- **Caught by:** `EvaluateTest.test_numbers`, with the input `add(-0, 007)`. The tests `test_deep_nesting`, `test_random_valid` and `test_random_damaged` also fail.

```diff
-        if not first:
+        if first is None:
```

**Why an LLM makes this mistake:** `if not x` is the common short form for "x is missing" in Python training data. It is safe for objects and wrong for numbers. The usual examples, such as `add(1, 2)`, never put a 0 first.

**Bug 2:** `_apply`, line 187, which `calculate_four_operators` uses. The code divides with `//`, which rounds down. The statement says that division drops the fraction and rounds toward zero. The two rules differ when the signs differ and the division is not exact.

- **Minimal input:** `calculate_four_operators("-7/2")`
- **Wrong output:** `-4`
- **Right output:** `-3`
- **Second symptom:** `calculate_four_operators("10-7/2*2")` returns `2`, but the right value is `4`. The minus sign is stored inside the term, so the bug appears even when no literal is negative.
- **Caught by:** `InfixTest.test_four_operators`, with the inputs `-7/2` and `7/(-2)`. The tests `InfixTest.test_random` and `AdversarialTest.test_division_inside_a_negative_term` also fail.

```diff
-    return total, term // operand
+    quotient = abs(term) // abs(operand)
+    return total, quotient if (term < 0) == (operand < 0) else -quotient
```

The fix `int(term / operand)` is not good enough. It goes through a float, so it loses digits on `9007199254740993/1`, which `test_four_operators` also checks.

**Why an LLM makes this mistake:** `//` is the normal integer division in Python, and it agrees with the rule for all positive inputs. In C++ and Java, `/` on integers rounds toward zero, so a solution translated from those languages picks up this bug.

**Bug 3:** `_infix_tokens`, line 113, which both `calculate` and `calculate_four_operators` use. The call `s.strip()` removes every kind of whitespace at the two ends, including tabs and newlines. The statement allows spaces only and says that a tab or a newline is malformed. The same characters are rejected in the middle of the text, and `evaluate` rejects them everywhere, so the module also disagrees with itself.

- **Minimal input:** `calculate("1+1\n")`
- **Wrong output:** `2`
- **Right output:** `ValueError`
- **Caught by:** silent: no existing test catches it. The infix tests put a tab only in the middle of the text (`1\t+1`), and only `evaluate` is tested with a newline at the end.

```diff
-    s = s.strip()
     depth = 0
```

The loop already skips spaces, so the line is not needed. Removing it also corrects the index in error messages when the text starts with spaces.

This test method catches the bug. Add it to `InfixTest`.

```python
    def test_infix_rejects_tabs_and_newlines_at_the_ends(self):
        for text in ("1+1\n", "\t1+1", "1+1\r\n", "\u00a01"):
            for function in (calculate, calculate_four_operators):
                with self.subTest(text=text, function=function.__name__):
                    self.assertRaises(ValueError, function, text)
```

**Why an LLM makes this mistake:** Calling `strip()` on input text is a habit that looks harmless. The rule about tabs and newlines sits in the Assumptions section, far from the infix variant, so it is easy to apply it to one function and forget it in the other.

**Scoring:** There are 3 bugs. Give one point for each bug that you find, one point for a correct failing input with the expected output, and one point for a correct fix. The total is 9 points.

- **8 to 9 points:** This is a strong result. You found the silent bug by comparing the code with the statement.
- **5 to 7 points:** This is a passing result. You found both bugs that the tests catch, and you explained at least one cause well.
- **0 to 4 points:** Practice again. Read the statement line by line and check each rule against the code before you run the tests.

Subtract one point for each reported problem that is not a real bug. Add one point if you wrote the missing whitespace test yourself.
