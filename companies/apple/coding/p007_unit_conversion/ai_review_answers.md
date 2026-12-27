# p007 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `convert_queries`, line 157, answers a query with equal names before it checks that the unit is known.

- **What is wrong:** The statement says that a unit in no fact gives -1, even when the query names it twice. The shortcut returns 1.0 for any repeated name.
- **Minimal input:** `convert_queries([("m", "cm", 100)], [("mile", "mile")])`
- **Wrong output:** `[1.0]`
- **Right output:** `[-1.0]`
- **Caught by:** `ConvertQueriesTest.test_same_unit` catches it. So do `test_source_example`, `test_no_relations` and `test_random_against_brute_force` in the same class, and `TextTest.test_source_example` and `TextTest.test_zero_relations`.
- **Fix:** Remove the shortcut. A known unit then divides its amount by itself and gives exactly 1.0.

```diff
-        if source == target:
-            answers.append(1.0)
-        elif source not in system_of or target not in system_of:
+        if source not in system_of or target not in system_of:
             answers.append(NOT_CONVERTIBLE)
```

- **Why an LLM makes this mistake:** "A unit converts to itself with 1" looks like a safe early exit, and it is true in most versions of this problem. The rule about unknown units is one line in the statement, and it is easy to lose.

**Bug 2:** `UnitConverter.add_relation`, line 262, swaps the two roots for union by size but does not invert the link.

- **What is wrong:** `link` is how many `root_b` equal one `root_a`. After the swap, the code needs how many of the new child equal one new parent, which is the reciprocal. The error appears only when the system of `a` is smaller than the system of `b`.
- **Minimal input:** Call `add_relation("a", "b", 2)`, then `add_relation("c", "a", 3)`, then `convert("c", "a")`.
- **Wrong output:** `0.3333333333333333`
- **Right output:** `3.0`
- **Caught by:** `UnitConverterTest.test_source_example` catches it. So do `test_smallest_and_largest_float_factors` and `test_random_against_brute_force` in the same class.
- **Fix:** Invert the link in the same statement as the swap.

```diff
         if self._size[root_a] < self._size[root_b]:
-            root_a, root_b = root_b, root_a
+            root_a, root_b, link = root_b, root_a, _divide(_ONE, link)
```

- **Why an LLM makes this mistake:** A plain union-find swaps the roots and needs nothing else, and that version is far more common than the weighted one. The model adds the weight formula but copies the swap unchanged.

**Bug 3:** `UnitConverter._agrees`, line 291, adds an absolute tolerance to a check that must be relative.

- **What is wrong:** Two values agree when their relative gap is at most 1e-9. With `abs_tol=1e-9`, `math.isclose` accepts any two factors whose difference is at most 1e-9. Two tiny factors then always agree, so the class accepts a contradiction and returns `True`. The stored value stays the same, so the caller is never told that a fact was wrong.
- **Minimal input:** Call `add_relation("nm", "km", 1e-12)`, then `add_relation("nm", "km", 5e-12)`.
- **Wrong output:** The second call returns `True`.
- **Right output:** The second call returns `False`, because the factors differ by five times.
- **Caught by:** silent: no existing test catches it. `test_contradiction_changes_nothing` uses factors near 1 to 7, where the absolute tolerance has no effect.
- **Fix:** Compare the ratio of the two values with 1, and use only the relative tolerance.

```diff
-        return math.isclose(
-            _to_float(x),
-            _to_float(y),
-            rel_tol=self.RELATIVE_TOLERANCE,
-            abs_tol=1e-9,
-        )
+        ratio = _to_float(_divide(x, y))
+        return math.isclose(ratio, 1.0, rel_tol=self.RELATIVE_TOLERANCE)
```

- **Smaller fix:** Deleting only the `abs_tol` line earns the full point, because it is right for every factor in the normal float range. It still compares rounded floats below that range (under about 2.2e-308). With `a b 5e-324` and `b c 1.3`, it accepts the contradiction `a c 5e-324`, and the ratio form rejects it.

- **Why an LLM makes this mistake:** Passing both tolerances to `math.isclose` is a common habit, because a relative tolerance alone fails near zero. Factors here are always positive and can be very small, so the habit does harm.

This test method catches the silent bug. Add it to `UnitConverterTest`.

```python
    def test_contradiction_between_tiny_factors(self):
        converter = UnitConverter()
        self.assertTrue(converter.add_relation("nm", "km", 1e-12))
        self.assertFalse(converter.add_relation("nm", "km", 5e-12))
        self.assertTrue(converter.add_relation("km", "nm", 1e12))
        self.assertAlmostEqual(converter.convert("nm", "km") / 1e-12, 1.0)
```

**Missing tests:** The suite needs a contradiction test with very small factors. A small direct test that attaches a new unit to a larger system, with the new unit named first, would also show Bug 2 more clearly than the random test does.

**Scoring:** Give up to 3 points per bug, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for a failing input with both the wrong and the right output.
- Give 1 point for a correct fix that keeps the other tests green.

A score of 8 or 9 is a strong result. A score of 6 or 7 is a pass, and it usually means that the silent bug was missed. A score of 5 or less means that you should repeat the card. Take away 1 point for each correct piece of code that you report as a bug without a failing input.
