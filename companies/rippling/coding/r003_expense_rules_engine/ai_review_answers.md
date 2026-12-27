# r003 AI review answers

The candidate has three planted bugs. Existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`. The inputs below use the test helper `exp(expense_id, trip, amount, etype, vtype, name)`, which fills in the fields that a call leaves out.

**Bug 1:** `GroupRuleStream.add`, line 388. The crossing check uses `old_total < limit`, so it misses a group whose sum was exactly at the limit before the new expense.

- **What is wrong:** Assumption 1 says that a sum equal to the limit still passes. Assumption 16 says that `add` reports a move from at or under the limit to over it. The code reports only a move from strictly under the limit. A rule with a threshold of 0 is hit hardest, because every group starts at 0 and its first expense is never reported. `evaluate_group_rules` stays correct, because it reads `current_violations` and ignores what `add` returns.
- **Minimal input:**

```python
stream = GroupRuleStream([GroupRule("g", "d", "100")])
stream.add(exp("a", amount="100"))
stream.add(exp("b", amount="0.01"))
```

- **Wrong output:** The second `add` returns `[]`.
- **Right output:** The second `add` returns one `GroupViolation` for trip `t1`, with an actual value of 100.01, a threshold of 100 and the expense ids `("a", "b")`.
- **Caught by:** `Groups.test_stream_reports_each_crossing_once` and `Randomized.test_group_rules_and_stream`.
- **Fix:**

```diff
-            if old_total < self._limits[index] < new_total:
+            if old_total <= self._limits[index] < new_total:
```

- **Why an LLM makes this mistake:** The chained form `old < limit < new` looks symmetric and reads like the word "crossing". The model does not check the case where one side equals the limit.

**Bug 2:** `_anchors`, line 648, in the `Or` branch. The code drops the parts of an OR that have no `field == value` pair, and it indexes the rule only under the pairs that remain.

- **What is wrong:** An index entry must be a condition that every match satisfies. An AND may use any one of its parts for this. An OR needs a pair in every part, because an expense can match through the part that has none. `RuleSet` then never looks at the rule for such an expense, so it loses the violation without any error. `evaluate_rules` stays correct, so the two functions disagree.
- **Minimal input:**

```python
either = Or((Condition("amount_usd", Operator.GT, "100"),
             Condition("vendor_name", Operator.EQ, "Cafe")))
RuleSet([Rule("r", "d", either)]).evaluate([exp("a", amount="500", name="Hotel")])
```

- **Wrong output:** The call returns `[]`.
- **Right output:** The call returns `[Violation("a", "t1", "r", "d")]`, which is also what `evaluate_rules` returns.
- **Caught by:** `Randomized.test_expense_rules`. The hand-written composite tests miss it, because both parts of their OR rule contain an equality.
- **Fix:**

```diff
     if isinstance(node, Or):
-        options = [pairs for pairs in map(_anchors, node.parts) if pairs is not None]
-        return set().union(*options) if options else None
+        options = [_anchors(part) for part in node.parts]
+        return None if None in options else set().union(*options)
```

- **Why an LLM makes this mistake:** The filter line is correct in the `And` branch just above, and the model repeats the pattern. The two branches look consistent, but AND and OR need opposite rules here.

**Bug 3:** `evaluate_forbidden_pairs`, line 464. The code skips an expense only when its group key is `None`, so an empty `trip_id` counts as a real trip.

- **What is wrong:** Assumption 11 says that an expense with a missing or empty `trip_id` belongs to no trip. All expenses with an empty `trip_id` fall into one shared group, and unrelated expenses can then look like a forbidden pair. `GroupRuleStream.add` handles the same case correctly with `if not key`.
- **Minimal input:**

```python
rule = ForbiddenPairRule("p", "d", "airfare", "mileage")
evaluate_forbidden_pairs([rule], [exp("a", "", etype="airfare"), exp("b", "", etype="mileage")])
```

- **Wrong output:** The call returns `[PairViolation("", "p", "d", ("a",), ("b",))]`.
- **Right output:** The call returns `[]`.
- **Caught by:** silent: no existing test catches it. `test_forbidden_pairs` covers a missing `trip_id` but not an empty one.
- **Fix:**

```diff
-            if group_key is None:
+            if not group_key:
```

- **Why an LLM makes this mistake:** `is None` is the usual advice for a value from `dict.get`, and it looks more careful than a truth test. The model also writes each follow-up on its own, so a rule that it applied to trip totals does not carry over to pairs.
- **Missing test:** Add this method to the `Groups` class.

```python
    def test_forbidden_pairs_ignore_an_empty_trip(self):
        rule = ForbiddenPairRule("p", "d", "airfare", "mileage")
        rows = [exp("a", "", etype="airfare"), exp("b", "", etype="mileage")]
        self.assertEqual(evaluate_forbidden_pairs([rule], rows), [])
```

**Scoring:** Give up to 3 points per bug, for a total of 9.

- **Find:** Give 1 point for naming the line and the rule that it breaks.
- **Prove:** Give 1 point for a small failing input with the correct expected output.
- **Fix:** Give 1 point for a minimal fix that keeps the other tests green.

| Score | Reading |
|---|---|
| 8 to 9 | This is a strong result. The candidate found the silent bug and checked the code against the statement. |
| 5 to 7 | This is a passing result. The candidate used the failing tests well but probably missed the silent bug or a proof. |
| 0 to 4 | This needs more practice. Read the assumptions one at a time and find the line that implements each one. |

Take away 1 point for each reported problem that is not a real bug, down to a minimum of 0. A strong candidate also asks for a direct test that compares `RuleSet` with `evaluate_rules` on an OR rule that has a numeric part.
