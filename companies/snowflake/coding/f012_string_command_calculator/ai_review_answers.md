# f012 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 38 of the 43 tests. The five failing tests come from Bugs 1 and 2, and Bug 3 is silent.

## The bugs

**Bug 1:** `total_with_precedence`, lines 76 and 77, puts the start value in the finished sum when it should be the open term.

- **What is wrong:** The start value is the first term of the expression, so a leading `MULT` or `DIV` must change it. The candidate starts the open term at 0. A leading `MULT` then multiplies 0, and the start value stays unchanged. The result is correct when the start value is 0 or when the first command is `ADD` or `SUB`.
- **Minimal input:** `total_with_precedence(["MULT 3"], 5)`
- **Wrong output:** `5`
- **Right output:** `15`
- **Caught by:** `Precedence.test_examples` and `Precedence.test_random_against_python_parser`
- **Fix:**

```diff
-    total = _to_fraction(start)
-    term = Fraction(0)
+    total = Fraction(0)
+    term = _to_fraction(start)
```

- **Why an LLM makes this mistake:** The flat function above it begins with `total = _to_fraction(start)`, and the model repeats that line. The default start value of 0 also hides the error, because the common example `ADD 2`, `ADD 3`, `MULT 4` still gives 14.

**Bug 2:** `_reduce`, lines 201 to 235, leaves `in_progress` set on the function bodies when a call fails.

- **What is wrong:** The flag marks a block that is half done, and it is cleared only when the block finishes. An undefined name or a zero divisor raises an exception in the middle, so every unfinished block keeps its flag. The next call of such a function sees the old flag and reports a recursion that does not exist. The function stays broken for the life of the calculator. The assumptions say that a failed command must leave the functions as they were.
- **Minimal input:** Build `c = Calculator()` and run `c.execute("DEF a (CALL b)")`. Then run `c.execute("CALL a")`, which correctly raises `ValueError`. Then run `c.execute("DEF b (ADD 5)")` and `c.execute("CALL a")`.
- **Wrong output:** The last call raises `ValueError: recursive function call: a`.
- **Right output:** The last call returns `5`.
- **Caught by:** `Functions.test_body_may_name_a_later_function`, `Adversarial.test_call_that_failed_deep_down_works_after_the_missing_definition` and `RandomPrograms.test_against_tree_walk`. The random test sees the zero divisor form, where a second call raises `ValueError` and the right error is `ZeroDivisionError`.
- **Fix:** Keep the unfinished blocks in a set that belongs to one call of `_reduce`. The attribute `in_progress` can then be removed from `_Block`.

```diff
-    target.in_progress = True
+    active = {target}
...
-                if dependency.in_progress:
+                if dependency in active:
                     raise ValueError(f"recursive function call: {argument}")
-                dependency.in_progress = True
+                active.add(dependency)
...
             block.pair = (a, b)
-            block.in_progress = False
+            active.discard(block)
```

- **Why an LLM makes this mistake:** Marking nodes during a graph search is a standard pattern, and in most examples the first error ends the whole program. Here the blocks outlive the error. The model checks that the total is safe after a failure and forgets that the flag is state too.

**Bug 3:** `_parse`, line 165, rejects `DEF` inside an operand only when the operand stands outside every function body.

- **What is wrong:** An operand block shares the scope of the block around it. The check `current.scope is top` is therefore true only for an operand in a top-level command. An operand inside a function body passes the check, and its `DEF` is added to the table of the enclosing function. Assumption 9 says that a nested operand may not contain `DEF`. The name also leaks, so the rest of the body can call it.
- **Minimal input:** `Calculator(2).execute("DEF g (MULT (DEF h (ADD 5); CALL h))")`
- **Wrong output:** The definition is accepted and the call returns `2`. A later `CALL g` returns `10`.
- **Right output:** The definition raises `ValueError`, and `g` stays undefined.
- **Caught by:** silent: no existing test catches it. `NestedOperands.test_malformed` tries `DEF` only in the operand of a top-level command, and the random programs never put a `DEF` inside an operand.
- **Fix:** Record on each block whether it is an operand, and test that mark.

```diff
-    __slots__ = ("scope", "steps", "pair", "in_progress")
+    __slots__ = ("scope", "steps", "pair", "in_progress", "is_operand")

-    def __init__(self, scope: _Scope) -> None:
+    def __init__(self, scope: _Scope, is_operand: bool = False) -> None:
         self.scope = scope
+        self.is_operand = is_operand
...
-                opened = _Block(current.scope)
+                opened = _Block(current.scope, is_operand=True)
...
-            elif current.scope is top:
+            elif current.is_operand:
                 raise ValueError("DEF is not allowed inside an operand")
```

- **Why an LLM makes this mistake:** The rule for operands comes from an early variant, and definitions inside bodies come from a later one. The check was correct while only top-level definitions existed. The error message also states the full rule, so a quick reader trusts the condition above it.

This test catches Bug 3. Add it to `NestedDefinitions` in `test_solution.py`.

```python
def test_operand_inside_a_body_cannot_define_a_function(self):
    c = Calculator(2)
    for text in ("DEF g (MULT (DEF h (ADD 5); CALL h))",
                 "DEF g (DEF k (ADD (DEF h ())); CALL k)"):
        with self.subTest(text=text):
            self.assertRaises(ValueError, c.execute, text)
    c.execute("DEF g (ADD 1)")
    self.assertEqual(c.execute("CALL g"), 3)
```

## Code that looks suspicious but is correct

- `_reduce` stores a pair on each block and never clears it. This is safe because a name cannot be redefined in the same scope.
- A `CALL` resolves its name when it runs, and the parser does not check that the name exists. The question allows a body to name a function that is defined later.
- The composition `c * a, c * b + d` has the right order. The body so far runs first, and the called function runs second.
- `_apply` ends with a division and has no check for an unknown operator. Both parsers accept only the four arithmetic operators, so nothing else can reach it.
- `_apply` has no check for a zero divisor. `Fraction` raises `ZeroDivisionError` by itself.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found and proved. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each method with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
