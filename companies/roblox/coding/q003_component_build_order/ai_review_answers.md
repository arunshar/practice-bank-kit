# q003 AI review answers

The candidate has three planted bugs. Existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_emit_waves`, line 53. Only the first wave is sorted.

- **What is wrong:** Later waves keep the order in which their components were released. That order follows the position of the dependencies in the previous wave. The rule asks for the declaration order of the components themselves.
- **Input:** `build_order([["x","q"],["y","p"],["p"],["q"]])`
- **Wrong output:** `["p","q","y","x"]`
- **Right output:** `["p","q","x","y"]`, because `x` is declared before `y`.
- **Caught by:** `SourceExamples.test_two_waves` and `BaseProblem.test_random_against_rescan`. It also breaks `Variants.test_random_against_rescan`.
- **Fix:**

```diff
-        wave = next_wave
+        wave = sorted(next_wave, key=rank.__getitem__)
```

- **Why an LLM makes this mistake:** Level-by-level search is a familiar template, and the template has no tie-break. The sort on the first wave makes the rule look finished. The diamond example also passes, because one dependency releases its dependents in declaration order.

**Bug 2:** `build_order_with_rules`, line 103. The `"row"` tie rule is ignored when undeclared names are allowed.

- **What is wrong:** The line rebuilds `needs` in order of first appearance. The `"row"` branch then ranks names by the order of `needs`, so `"row"` silently becomes `"first_seen"`. Undeclared names should come after every declared component that is buildable at the same time.
- **Input:** `build_order_with_rules([["b","y"],["a"]], "row", "wave", True)`
- **Wrong output:** `["y","a","b"]`
- **Right output:** `["a","y","b"]`
- **Caught by:** `Variants.test_undeclared_names` and `Variants.test_random_against_rescan`.
- **Fix:**

```diff
-        needs = {name: needs.get(name, {}) for name in first_seen}
+        for name in first_seen:
+            needs.setdefault(name, {})
```

- **Why an LLM makes this mistake:** The one-line dictionary rebuild looks neat and holds the right keys and values. The order of a dictionary carries meaning here, and nothing on that line shows it. The variant was added on top of working code, so its effect on another option is easy to miss.

**Bug 3:** `_parse`, line 25. A second row for the same component replaces the first row.

- **What is wrong:** The assignment throws away the dependencies from earlier rows. The statement says that the rows are merged and that the dependencies are the union. The candidate can return an illegal order, and it can hide a cycle. All three `build_order` functions use this helper.
- **Input:** `build_order([["a","b"],["b"],["a"]])`
- **Wrong output:** `["a","b"]`, which builds `a` before its dependency `b`.
- **Right output:** `["b","a"]`
- **Second input:** `build_order([["a","b"],["b","a"],["a"]])` returns `["a","b"]`, but the right output is `["Error"]`.
- **Caught by:** silent: no existing test catches it. In `test_component_declared_twice`, the last row for `x` alone gives the same answer as the merged rows. In `test_second_row_can_close_a_cycle`, the first row for `a` has no dependencies to lose. The random tests only repeat a row exactly, so replacing it changes nothing.
- **Fix:**

```diff
-        needs[component] = dict.fromkeys(dependencies)
+        needs.setdefault(component, {}).update(dict.fromkeys(dependencies))
```

- **Why an LLM makes this mistake:** Plain assignment is the usual way to turn rows into a dictionary, and most versions of this problem have one row per component. The rule about repeated rows is in the assumptions, far from the main statement.

This test method catches the silent bug. Add it to the `BaseProblem` class in `test_solution.py`:

```python
    def test_repeated_declarations_merge_their_dependencies(self):
        rows = [["a", "b"], ["b"], ["a"]]
        self.assertEqual(build_order(rows), ["b", "a"])
        self.assertEqual(build_order_without_waves(rows), ["b", "a"])
        self.assertEqual(build_order([["a", "b"], ["b", "a"], ["a"]]), ERROR)
```

A stronger random test would also help. It should split the dependencies of one component across two different rows.

**Scoring:** Give one point for each part of each bug, for a total of 9 points.

| Part | Bug 1 | Bug 2 | Bug 3 |
|---|---|---|---|
| The candidate names the function and explains the cause. | 1 | 1 | 1 |
| The candidate gives a failing input with the wrong and the right output. | 1 | 1 | 1 |
| The candidate makes a small fix that breaks nothing else. | 1 | 1 | 1 |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by comparing the code with the statement.
- **5 to 7 points:** This is a passing result. The candidate usually fixed the two bugs that the tests show and missed part of the third.
- **0 to 4 points:** The candidate needs more practice. Read the assumptions in `question.md` one by one, and find the line of code that handles each one.

Take off one point for each correct piece of code that is reported as a bug without a failing input. A good review also says that the tests never split one component's dependencies across rows in a way that matters.
