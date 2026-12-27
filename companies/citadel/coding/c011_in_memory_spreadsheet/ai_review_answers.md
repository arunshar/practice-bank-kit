# c011 AI review answers

Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_DependencyGraph.downstream`, lines 273 to 284, returns the dependents in breadth-first order.

- **What is wrong:** `ReadHeavySpreadsheet._propagate` evaluates the cells in the order that `downstream` returns. Breadth-first order puts a cell at its shortest distance from the written cell. A formula with one short and one long route from that cell can therefore run before one of its inputs, and it then stores a value built from an old result. `WriteHeavySpreadsheet` uses `downstream` only as a set for the circular check, so it is not affected.
- **Minimal input:**

```text
sheet = ReadHeavySpreadsheet()
set_formula("C", "A + B")
set_formula("B", "A + 1")
set_cell("A", 1)
get_cell("C")  -> 2.0 (wrong), 3.0 (right)
```

- **Caught by:** `WorkCounts.test_the_three_designs_agree_and_variant_2_never_works_more`. `Shared.test_random_against_brute_force` also fails, and it still fails if this is the only bug left.
- **Fix:** Return the reverse of a depth-first finishing order, which is a topological order. The `deque` import is then unused.

```diff
-        order = [name]
+        finished: list[str] = []
         seen = {name}
-        queue = deque([name])
-        while queue:
-            for reader in self.readers(queue.popleft()):
+        stack = [(name, iter(self.readers(name)))]
+        while stack:
+            cell, pending = stack[-1]
+            for reader in pending:
                 if reader not in seen:
                     seen.add(reader)
-                    order.append(reader)
-                    queue.append(reader)
-        return order
+                    stack.append((reader, iter(self.readers(reader))))
+                    break
+            else:
+                finished.append(cell)
+                stack.pop()
+        return finished[::-1]
```

- **Why an LLM makes this mistake:** Breadth-first search is the usual pattern for "find everything affected". It is correct for a chain and for a simple diamond, which are the examples that people check first. The need for an order is easy to miss, because the function does return the right set of cells.

**Bug 2:** `_DependencyGraph.set_inputs`, lines 265 and 266, returns early when the new content reads no cells.

- **What is wrong:** The early return also skips the removal of the old edges. When a number or a constant formula replaces a formula, the graph still says that the cell reads its old inputs. Both variants can then refuse a legal formula. Both can also evaluate a formula again for no reason. For example, after `B` changes from `A + 1` to the constant formula `5`, a write to `A` makes `ReadHeavySpreadsheet` evaluate `B` again in the write, and it makes `WriteHeavySpreadsheet` evaluate `B` again on the next read.
- **Minimal input:**

```text
sheet = ReadHeavySpreadsheet()   (WriteHeavySpreadsheet does the same)
set_formula("B", "A + 1")
set_cell("B", 7)
set_formula("A", "B * 2")  -> raises CycleError (wrong), is accepted (right)
get_cell("A")              -> 14.0 (right)
```

- **Caught by:** `RefusedCycles.test_circle_through_a_cell_that_was_never_read`, for both variants. `Shared.test_random_against_brute_force` also fails with an unexpected `CycleError`. `Shared.test_overwriting_drops_the_old_references` does not catch it.
- **Fix:** Remove the old edges first, and only then check whether there is anything to add.

```diff
-        if not refs:
-            return
         for ref in self._inputs.pop(name, ()):
             self._readers[ref].pop(name, None)
+        if not refs:
+            return
         self._inputs[name] = refs
```

- **Why an LLM makes this mistake:** A guard clause at the top of a function looks clean, and "no inputs means nothing to record" sounds true. It is true for a new cell and false for an overwrite. The model thinks about what the call adds and forgets the state that an earlier call left behind.

**Bug 3:** `_evaluate`, lines 181 to 184, checks for overflow only on the final result.

- **What is wrong:** A step inside the formula can reach infinity, and a later step can turn it back into a finite number. The sheet then returns a plausible wrong value with no error. The rules say that a result too large for a float raises `OverflowError`, and that the first error from the left wins. All three classes share this function, so all three are wrong. The answer also depends on layout: if `A * 10` sits in its own cell, the error does appear.
- **Minimal input:**

```text
set_cell("A", 1e308)
set_formula("B", "1 / (A * 10)")
get_cell("B")  -> 0.0 (wrong), raises OverflowError (right)

set_formula("B", "A * 10 + 1 / 0")
get_cell("B")  -> raises ZeroDivisionError (wrong), raises OverflowError (right)
```

- **Caught by:** silent: no existing test catches it. Every formula in `test_overflow_is_an_error_and_not_infinity` still ends in infinity, so the final check is enough there.
- **Fix:** Check the result of every arithmetic step.

```diff
             if payload == "+":
-                stack.append(left + right)
+                result = left + right
             elif payload == "-":
-                stack.append(left - right)
+                result = left - right
             elif payload == "*":
-                stack.append(left * right)
+                result = left * right
             elif right == 0:
                 return ZeroDivisionError("division by zero in formula")
             else:
-                stack.append(left / right)
-    result = stack.pop()
-    if not math.isfinite(result):
-        return OverflowError("formula result is too large for a float")
-    return result
+                result = left / right
+            if not math.isfinite(result):
+                return OverflowError("formula result is too large for a float")
+            stack.append(result)
+    return stack.pop()
```

- **Missing test:** Add this method to the `Shared` class.

```python
    def test_overflow_inside_a_formula_is_an_error(self):
        for make in ALL_SHEETS:
            with self.subTest(sheet=make.__name__):
                sheet = make()
                sheet.set_cell("A", 1e308)
                for text in ("1 / (A * 10)", "A * 10 + 1 / 0"):
                    sheet.set_formula("B", text)
                    with self.assertRaises(OverflowError, msg=text):
                        sheet.get_cell("B")
```

- **Why an LLM makes this mistake:** One check at the exit looks simpler than a check at each step. It rests on the belief that infinity always survives to the end. That holds for sums and products of large numbers, but dividing by infinity gives 0.

**Scoring:** There are 3 bugs. Give up to 3 points for each one, for a total of 9.

- **1 point for finding it:** The candidate names the function and says what is wrong.
- **1 point for proving it:** The candidate gives a small failing input with the expected and the actual output.
- **1 point for fixing it:** The fix is correct, and `practicebank test c011 --target candidate` shows no new failure.

A score of 8 or 9 is strong, 5 to 7 is a pass that needs more practice, and 4 or less means that you should repeat the card. The existing tests lead to Bugs 1 and 2, so finding Bug 3 is the sign of a careful reading. Take away 1 point for each correct piece of code that is reported as a bug and "fixed" without a failing input.
