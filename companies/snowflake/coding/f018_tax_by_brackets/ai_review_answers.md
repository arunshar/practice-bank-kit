# f018 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 22 of the 25 tests. The three failing tests come from Bugs 1 and 2, and Bug 3 is silent. The randomized test fails for either of the first two bugs, so it turns green only after both are fixed.

## The bugs

**Bug 1:** `calculate_tax`, lines 76 to 79, adds the tax of each layer as a float.

- **What is wrong:** The question asks for the float closest to the exact value. Line 78 divides by 100 inside the loop, so each layer adds a rounded number, and the rounding errors build up in the total. The integer sum in `calculate_tax_cents` is exact.
- **Minimal input:** `calculate_tax([[1, 10], [2, 20]], 2)`
- **Wrong output:** `0.30000000000000004`
- **Right output:** `0.3`
- **Caught by:** `CalculateTaxTests.test_float_is_closest_to_exact_value` and `RandomizedTests.test_all_incomes_against_brute_force`
- **Fix:** Add integers, and divide once at the end.

```diff
-    total = 0.0
-    for amount, rate in _taxed_layers(brackets, income):
-        total += amount * rate / 100
-    return total
+    return calculate_tax_cents(brackets, income) / 100
```

- **Why an LLM makes this mistake:** The loop is a direct translation of "add up the tax of each layer". Both source examples still print the right number, so a quick check does not show the error.

**Bug 2:** `TaxCalculator.__init__`, line 119, tests `if top_rate:` and so treats a top rate of 0 as if no rate was given.

- **What is wrong:** `None` means that no rate exists above the last bound. The value 0 means that the money there is free of tax. Both are false in a Python condition, so the constructor accepts a rate of 0 and then ignores it.
- **Minimal input:** `TaxCalculator([[3, 50]], top_rate=0).tax_cents(4)`
- **Wrong output:** `ValueError: income is above the last upper bound`
- **Right output:** `150`
- **Caught by:** `TaxCalculatorTests.test_top_rate_zero_is_not_missing` and `RandomizedTests.test_all_incomes_against_brute_force`, which draws a top rate of 0 for at least one schedule
- **Fix:** Compare with `None`, as the validation a few lines above already does.

```diff
-        if top_rate:
+        if top_rate is not None:
             self._rates.append(top_rate)
```

- **Why an LLM makes this mistake:** `if value:` is the common short check for an optional argument. It is safe for most objects, but it is wrong for a number when 0 is a valid value.

**Bug 3:** `TaxCalculator.breakdown`, lines 163 and 164, returns the same list object that it keeps in its cache.

- **What is wrong:** The caller owns the returned list and may edit it, for example to add a line for a fee. That edit also changes the cached bill, so every later call with the same income returns the edited rows. The calculator should answer from its fixed schedule only.
- **Minimal input:** Build `calculator = TaxCalculator([[3, 50]])`. Run `calculator.breakdown(2).append("x")`, and then call `calculator.breakdown(2)`.
- **Wrong output:** `[(2, 50, 100), 'x']`
- **Right output:** `[(2, 50, 100)]`
- **Caught by:** silent: no existing test catches it. The tests never edit a returned bill.
- **Fix:** Return a copy. A shallow copy is enough, because the rows are tuples of integers.

```diff
-        return self._bills[income]
+        return list(self._bills[income])
```

Removing the cache is also a good fix. The question does not ask for one, and the cache grows with every new income.

- **Why an LLM makes this mistake:** A cache looks like a free gain when the schedule never changes. The model checks that the inputs are fixed, but it forgets that the cached result is a mutable list that leaves the object.

This test catches Bug 3. Add it to `TaxCalculatorTests` in `test_solution.py`.

```python
def test_editing_a_bill_does_not_change_the_next_one(self):
    calculator = TaxCalculator(SCHEDULE)
    first = calculator.breakdown(7)
    first.append(("fee", 0, 500))
    self.assertEqual(calculator.breakdown(7), [(3, 50, 150), (4, 10, 40)])
    calculator.breakdown(7).clear()
    self.assertEqual(calculator.breakdown(7), [(3, 50, 150), (4, 10, 40)])
```

The second half checks the path that reads from the cache. A fix that copies only the first result would fail there.

## Code that looks suspicious but is correct

- `_checked_schedule` starts `previous_bound` at 0. The same comparison then rejects a first bound below 1.
- `_lowers` and `_base_cents` have one more entry than `_uppers`. The extra entry describes the open top layer.
- `_layer_of` compares the layer with `len(self._rates)`. That length grows by one when a top rate is stored, so one check covers both cases.
- `bisect_left` keeps an income that equals a bound in the layer that ends there. `bisect_right` would fail at the last bound.
- `tax` divides by 100, but it does so once and on an exact integer. It does not have the problem of Bug 1.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output. For Bug 3, the proof needs two calls with an edit between them.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found and proved. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each method with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
