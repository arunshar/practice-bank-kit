# m128 AI review card: answer key

**Bug 1:** `predict_time` (line 133), the loop over `operator_counts(text)` that returns `None` when `symbol not in costs`.

**What is wrong:** The function predicts a time only when every needed cost is fixed on its own. The samples can fix a sum of costs, such as `+` plus `=`, without fixing either part. The time is then fixed too. The function also never raises `ValueError` for a negative fixed time in this case.

**Minimal input:**

```python
predict_time([("a = b + c", 2)], "x = y + z")
# wrong: None
# right: 2
```

**Caught by:** `InferTests.test_assignment_cannot_be_split_without_a_copy_line`, `InferTests.test_negative_time` and `InferTests.test_random_against_rank`.

**Fix:** Test whether the count vector of the query lies in the row space of the sample matrix.

```diff
-    costs = infer_costs(samples)
-    total = Fraction(0)
-    for symbol, count in operator_counts(text).items():
-        if count == 0:
-            continue
-        if symbol not in costs:
-            return None
-        total += count * costs[symbol]
+    infer_costs(samples)
+    width = len(OPERATORS)
+    matrix = []
+    for sample, time in samples:
+        counts = operator_counts(sample)
+        matrix.append([Fraction(counts[s]) for s in OPERATORS] + [Fraction(time)])
+    pivot_columns = _row_reduce(matrix, width)
+    counts = operator_counts(text)
+    rest = [Fraction(counts[s]) for s in OPERATORS]
+    total = Fraction(0)
+    for row, col in zip(matrix, pivot_columns):
+        factor = rest[col]
+        rest = [a - factor * b for a, b in zip(rest, row[:width])]
+        total += factor * row[width]
+    if any(rest):
+        return None
+    if total < 0:
+        raise ValueError("samples imply a negative time")
     return _as_number(total)
```

**Why an LLM makes this mistake:** It reuses the function it has just written. "Infer the costs, then add them up" reads as a complete plan, and it works on the practice table because that table fixes all five costs.

**Bug 2:** `earliest_finish_time` (line 148), the line `done = start + costs.get("=", 0) + costs.get(op, 0)`.

**What is wrong:** A missing cost counts as 0, and a negative cost is accepted. The rules say that both raise `ValueError`. `program_cost` follows the rule through `_instruction_cost`, but the variant skips that helper.

**Minimal input:**

```python
earliest_finish_time("a = b * c", {"=": 1})
# wrong: 1
# right: ValueError
```

**Caught by:** silent: no existing test catches it.

**Fix:**

```diff
-        done = start + costs.get("=", 0) + costs.get(op, 0)
+        done = start + _instruction_cost(op, costs)
```

**Test that catches it:**

```python
    def test_parallel_variant_rejects_bad_costs(self):
        for table in ({"=": 1}, {"*": 1}, {"*": -1, "=": 1}, {}):
            with self.assertRaises(ValueError, msg=table):
                earliest_finish_time("a = b * c", table)
```

**Why an LLM makes this mistake:** `dict.get` with a default of 0 looks like careful defensive code, and it also handles `op = None` in one expression. The model applies the input rules to the main function and forgets them in the variant.

**Bug 3:** `peak_values_held` (line 161), the loop over `reversed(program)`.

**What is wrong:** A result that no later line reads still needs a slot at the moment it is written. The loop counts only the names that are read later, plus the result of the last line.

**Minimal input:**

```python
peak_values_held("d = 1\nc = a + b")
# wrong: 2
# right: 3
```

**Caught by:** `VariantTests.test_edges` and `VariantTests.test_random`.

**Fix:**

```diff
     for target, _, operands in reversed(program):
+        peak = max(peak, len(live) + (target not in live))
         live.discard(target)
```

**Why an LLM makes this mistake:** It writes the textbook backward liveness pass, which tracks only live values. A compiler usually removes a dead definition before this step, so the model does not give it a slot.

**Scoring:**

- **Find:** You get 1 point for each bug that you located and explained correctly.
- **Prove:** You get 1 point for each bug with a failing input and the right expected output.
- **Fix:** You get 1 point for each correct fix that keeps every existing passing test green.
- **Missing tests:** You get 1 extra point if you saw that no test passes a bad cost table to `earliest_finish_time`.
- **Result:** The maximum is 10 points. A strong round scores 8 or more within 30 minutes, and it includes the bug that the tests do not show.
