# d012 AI review answers

This card has 3 planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `compare`, lines 100 and 102, treats a boolean as an integer.

- **What is wrong:** Python says that `True == 1` and `False == 0`. The statement says that values of different types are never equal. `decide`, `explain` and `solve` all use `compare`, so they can give the wrong refund. `decide_all` compares values together with their type names, so it gives the right answer and disagrees with `decide`.
- **Minimal input:**

  ```
  3 1
  I x == 1 2 3
  L YES
  L NO
  1 x=true
  ```

  The wrong output is `YES`. The right output is `NO`.
- **Caught by:** `CompareTests.test_types_never_mix` and `DecideTests.test_boolean_is_not_one` fail because of this bug alone. `RandomTests.test_against_brute_force` and `RandomTests.test_bad_requests_fail_the_same_way` also catch it.
- **Fix:**

  ```diff
       if op == "==":
  -        return actual == expected
  +        return _typed(actual) == _typed(expected)
       if op == "!=":
  -        return actual != expected
  +        return _typed(actual) != _typed(expected)
  ```

- **Why an LLM makes this mistake:** The plain `==` looks obviously correct, and most code never compares a boolean with an integer. The model guards the ordering operators, because the statement names an error there, and it forgets that equality needs the same care.

**Bug 2:** `_Constraint.allows`, line 152, includes the upper end of a half-open range.

- **What is wrong:** The class stores the integer range as `[low, high)`, and `add` computes `high` on that basis. `allows` then tests `value <= self.high`, so it accepts one integer too many. Every upper bound in `decide_all` is off by one. `decide` does not use this class, so it stays correct.
- **Minimal input:** Use the tree `[Check("x", "<=", 2, 2, 3), Leaf("YES"), Leaf("NO")]` and call `decide_all([{"x": 3}])`. The wrong output is `["YES"]`. The right output is `["NO"]`.
- **Caught by:** `DecideTests.test_both_evaluators_at_the_boundary`, `DecideTests.test_thresholds_that_leave_one_value` and `DeepTests.test_many_requests_on_a_deep_chain` fail because of this bug alone. The two tests in `RandomTests` also catch it.
- **Fix:**

  ```diff
  -        if self.numeric and not (_is_integer(value) and self.low <= value <= self.high):
  +        if self.numeric and not (_is_integer(value) and self.low <= value < self.high):
  ```

- **Why an LLM makes this mistake:** Closed and half-open ranges are both common in training code. The model writes `add` with one convention and `allows` with the other, and each method looks right when it is read alone.

**Bug 3:** `RefundRules.explain`, lines 229 to 237, uses recursion, so it crashes on a deep tree.

- **What is wrong:** `visit` calls itself once for each level. The statement allows a height of 10,000, and the default recursion limit in Python is 1,000. `decide` uses a loop, so the same request gets a result from `decide` and a crash from `explain`.
- **Minimal input:** Build a chain of 1,000 checks where check `i` is `x == i`, its true side is a leaf, and its false side is the next check. The last false side is `Leaf("END")`. Call `explain({"x": -1})`. The wrong output is `RecursionError`. The right output is `"END"` with a trail of 1,000 pairs that all have the outcome `False`. A chain of 900 checks still worked in a plain script, so the crash starts close to the limit.
- **Caught by:** silent: no existing test catches it. The deep tests call `decide` and `decide_all` only, and `explain` is tested only on small trees.
- **Fix:**

  ```diff
  -        def visit(node_id: int) -> str:
  -            node = self._node(node_id)
  -            if isinstance(node, Leaf):
  -                return node.result
  -            outcome = self._passes(node, request)
  -            trail.append((node_id, outcome))
  -            return visit(node.left if outcome else node.right)
  -
  -        return visit(1), trail
  +        node_id = 1
  +        node = self._node(node_id)
  +        while isinstance(node, Check):
  +            outcome = self._passes(node, request)
  +            trail.append((node_id, outcome))
  +            node_id = node.left if outcome else node.right
  +            node = self._node(node_id)
  +        return node.result, trail
  ```

  Raising the recursion limit is a weaker fix, because it changes a setting for the whole process.
- **Why an LLM makes this mistake:** Recursion is the usual way to write a tree walk. The model applies the height limit to the main method, and then it treats the follow-up method as a small extra.
- **Missing test:** Add this method to `DeepTests`. It uses the existing `chain` helper.

  ```python
  def test_explain_on_a_deep_chain(self):
      rules = RefundRules(chain([("x", "==", i) for i in range(self.HEIGHT)]))
      result, trail = rules.explain({"x": -1})
      self.assertEqual(result, "END")
      self.assertEqual(trail, [(2 * i + 1, False) for i in range(self.HEIGHT)])
  ```

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a failing input with the wrong output and the right output.
- Give 1 point for a correct small fix. For Bug 3, this point also needs the missing test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found by checking the code against the limits. |
| 5 to 7 | This is a passing review. The failing tests were explained and fixed, and the silent bug was probably missed or not proved. |
| 0 to 4 | Practice this card again. Read the assumptions in `question.md` first, and check each one against the code. |

Take away 1 point for each correct part of the code that was reported as a bug without a failing input.
