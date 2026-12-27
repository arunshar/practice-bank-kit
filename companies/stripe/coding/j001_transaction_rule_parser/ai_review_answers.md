# j001 AI review answers

Do not read this file before you try the card. The line numbers refer to the original `ai_candidate.py`. Two of the bugs make existing tests fail, and one is silent.

**Bug 1:** `Chain.matches`, lines 135 to 138, returns too early.

- **What is wrong:** The loop returns false at the first `false AND` and true at the first `true OR`. `AND` and `OR` have equal rank here, so a later term can still change the running result. The code may skip the next term, but it must go on to the terms after it.
- **Input:** `apply_rules(["BLOCK if a OR b AND c"], [{"a": True}])`
- **Wrong output:** `["block"]`
- **Right output:** `["accept"]`, because the condition reads as `(a OR b) AND c` and `c` is missing. The mirror case is `BLOCK if a AND b OR c` with `{"c": True}`, which gives `accept` and should give `block`.
- **Caught by:** `test_no_precedence_reads_left_to_right`, `test_and_first_mixed_chain`, `test_long_flat_rule_has_no_depth_limit`, `test_parentheses_change_the_answer` and `test_random_rule_lists`.
- **Fix:**

```diff
-            if joiner == "and" and not result:
-                return False
-            if joiner == "or" and result:
-                return True
-            result = term.matches(transaction)
+            if result == (joiner == "and"):
+                result = term.matches(transaction)
```

- **Why an LLM makes this mistake:** Early return is the usual way to write short-circuit logic, and it is correct for a chain with only one joining word. With `and_first=True` every chain has one joining word, so the code looks right in that mode. The model copies the familiar pattern and misses the unusual equal-rank rule.

**Bug 2:** `Parser.term`, lines 199 to 205, never lowers the depth counter.

- **What is wrong:** `self.depth` goes up at each opening parenthesis and never comes down at the closing one. It therefore counts all the groups in a rule, and the limit should apply only to groups inside each other.
- **Input:** `apply_rules(["BLOCK if " + " AND ".join(["(a)"] * 101)], [{"a": True}])`
- **Wrong output:** `ValueError: parentheses nest deeper than 100 levels`
- **Right output:** `["block"]`, because the nesting depth is 1. With 100 groups the candidate still gives the right answer.
- **Caught by:** `test_groups_side_by_side_do_not_count_as_nesting`.
- **Fix:**

```diff
             inner = self.condition()
             self.expect("close")
+            self.depth -= 1
             return inner
```

- **Why an LLM makes this mistake:** The model adds the limit as a guard on the way in, and nothing forces it to write the matching step on the way out. A test with one deeply nested rule passes, so the guard looks finished.

**Bug 3:** `filter_records` and `satisfies`, lines 320 to 332, parse every condition again for each record.

- **What is wrong:** `satisfies` builds a new `Parser` on each call. With $N$ records and a total condition length of $L$, parsing can cost $O(N \cdot L)$ time, and parsing once costs $O(L)$. The late parsing also changes the results. A malformed condition raises no error when there are no records, or when an earlier condition rejects every record. A one-pass iterable of conditions is used up on the first record, so later records are not checked fully.
- **Input:** `filter_records(['id = "1"', "id ="], ["id=2"])`
- **Wrong output:** `[]`
- **Right output:** `ValueError`, because `id =` is malformed. In the same way, `filter_records(iter(['id != "2"']), ["id=1", "id=2"])` gives `["id=1", "id=2"]` and should give `["id=1"]`.
- **Caught by:** silent: no existing test catches it.
- **Fix:** Parse the conditions first, and then remove the unused `satisfies` helper.

```diff
+    parsed = [Parser(text).parse_condition() for text in conditions]
     kept: list[str] = []
     for record in records:
         fields = parse_record(record)
-        if all(satisfies(condition, fields) for condition in conditions):
+        if all(condition.matches(fields) for condition in parsed):
             kept.append(record)
```

- **Why an LLM makes this mistake:** A small helper that takes the condition as text reads well, and it hides the parser call from the loop. The answers are right for valid lists, so small examples show nothing. The model also treats the variant as an add-on and forgets the "parse once" design of the main class.
- **Missing test:** Add this method to the `Records` class. It fails on the candidate and passes after the fix.

```python
def test_conditions_are_parsed_once_before_any_record(self):
    for conditions, records in ((["id ="], []), (['id = "1"', "id ="], ["id=2"])):
        with self.subTest(conditions=conditions), self.assertRaises(ValueError):
            filter_records(conditions, records)
    one_pass = iter(['id != "2"'])
    self.assertEqual(filter_records(one_pass, ["id=1", "id=2"]), ["id=1"])
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find (1 point):** You name the function and say what is wrong before you look at this file.
- **Prove (1 point):** You give a concrete input with the wrong output and the right output. For Bug 3, a clear cost argument with the repeated parser call also counts.
- **Fix (1 point):** Your change is small, all existing tests still pass, and your new test for Bug 3 passes.

A score of 8 or 9 is strong. A score of 5 to 7 means that you should practice the step you missed. A score of 4 or less means that you should read `solution.md` and try the card again on another day. If you found only Bugs 1 and 2, you relied on the failing tests, so next time review the cost and the variants by hand. Take off 1 point for each "bug" that you report in correct code without a failing input.
