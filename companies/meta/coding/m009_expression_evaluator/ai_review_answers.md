# m009 AI review answers

The candidate has three planted bugs. Existing tests catch the first two, and the third is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_tokenize`, line 166, deletes every space before it reads the numbers.

- **What is wrong:** Two numbers with only a space between them become one number. Assumption 5 in `question.md` says that a space inside a number is invalid. Every public function uses this tokenizer, so all of them accept such input.
- **Minimal input:** `calculate("1 2")` returns `12`. It should raise `ValueError`. In the same way, `evaluate_line("1 2")` returns `"12"` and should return `"Invalid"`.
- **Caught by:** `CalculateTest.test_invalid`, `CalculateTest.test_random_strings_against_grammar`, `EvaluateLineTest.test_invalid`, `ParenthesesTest.test_invalid` and `AdversarialTest.test_every_short_string`.
- **Fix:** Keep the spaces in the text and skip them between tokens.

```diff
-    text = expression.replace(" ", "")
+    text = expression
...
+        elif character == " ":
+            position += 1
         else:
             raise ValueError(f"unexpected character {character!r}")
```

- **Why an LLM makes this mistake:** Many published calculator solutions remove the spaces first. That is safe when the input is promised to be valid. The model copies the habit and misses that this statement defines invalid input.

**Bug 2:** `_truncating_divide`, line 189, computes the quotient through a float.

- **What is wrong:** `numerator / denominator` rounds to 53 bits before `int` drops the fraction. The result can be wrong when the numerator is above 2^53. A quotient too large for a float raises `OverflowError`, which is not the promised `ValueError` and is not a correct answer either. Assumption 14 says that large integers are still evaluated exactly. The bug affects `calculate`, `calculate_with_parentheses` and `calculate_with_power`. It does not affect `evaluate_line`, which uses exact fractions.
- **Minimal input:** `calculate("9007199254740993/1")` returns `9007199254740992`. It should return `9007199254740993`. Also, `calculate_with_power("2^2000/1")` raises `OverflowError` and should return `2^2000`.
- **Caught by:** `DivideTest.test_large_values_stay_exact` and `PowerTest.test_random_against_python_grouping`.
- **Fix:** Divide the absolute values with integers and then set the sign.

```diff
-    return int(numerator / denominator)
+    quotient = abs(numerator) // abs(denominator)
+    return quotient if (numerator < 0) == (denominator < 0) else -quotient
```

- **Why an LLM makes this mistake:** `int(a / b)` is the usual Python idiom for truncation toward zero. It is correct for 32-bit values, so it passes the common judge for this problem. A plain `//` is not a fix, because it rounds `-7 / 2` down to `-4`.

**Bug 3:** `should_reduce` inside `evaluate_with_operators`, lines 92 to 98, applies the grouping direction of the incoming operator to a waiting unary minus.

- **What is wrong:** Assumption 13 gives unary minus precedence 3 and says that only operators above 3 run before it. An incoming operator of precedence 3 must therefore wait for the minus, whatever its grouping direction is. The candidate lets a right-grouping operator of precedence 3 run first. The built-in tables have no operator at precedence 3, so only custom tables show the bug.
- **Minimal input:** Use a table with `-` at precedence 1 and `@` at precedence 3, where `@` groups from the right and computes `left * left + right`. `evaluate_with_operators("-2@1", table)` returns `-5`, which is `-(2@1)`. It should return `5`, which is `(-2)@1`.
- **Caught by:** silent: no existing test catches it. `CustomOperatorTest.test_unary_minus_precedence` checks precedence 3 only with left grouping.
- **Fix:** Handle unary minus before the grouping rule, because grouping only settles ties between binary operators.

```diff
         if top == _UNARY_MINUS:
-            precedence = _UNARY_MINUS_PRECEDENCE
-        else:
-            precedence = operators[top].precedence
+            return _UNARY_MINUS_PRECEDENCE >= incoming.precedence
+        precedence = operators[top].precedence
```

- **Why an LLM makes this mistake:** Treating unary minus as one more operator with a precedence number makes the code shorter and looks tidy. The standard tie rule then applies to it by accident. The usual examples, such as `-2^2`, never create a tie, so they give no warning.

This test method catches the silent bug. Add it to `CustomOperatorTest`.

```python
    def test_unary_minus_ties_with_right_grouping(self):
        def table(precedence):
            return {
                "-": Operator(1, lambda left, right: left - right),
                "@": Operator(precedence, lambda left, right: left * left + right, True),
            }

        self.assertEqual(evaluate_with_operators("-2@1", table(3)), 5)
        self.assertEqual(evaluate_with_operators("-2@1", table(4)), -5)
```

**Scoring:** Give up to three points for each of the 3 bugs, for a total of nine.

- Give one point for naming the faulty line and the rule that it breaks.
- Give one point for a concrete failing input with the wrong output and the right output.
- Give one point for a small fix that keeps every other test green. For Bug 3, the fix must come with a new test.

A score of eight or nine is a strong result, and it requires the silent bug. A score of five to seven is a pass if both caught bugs are fixed. A score below five means that you should repeat the card after you review the assumptions in `question.md`. Subtract one point for each reported problem that is not real, because false alarms cost time in a real review.
