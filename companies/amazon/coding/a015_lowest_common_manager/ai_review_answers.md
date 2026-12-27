# a015 AI review answers

`ai_candidate.py` has three planted bugs. Two of them make existing tests fail, and one is silent. The line numbers refer to the original candidate.

**Bug 1:** The upward walk stops at a name such as `0` or an empty string (`_path_to_top`, line 51).

- **What is wrong:** The loop tests `while person:`, which is false for every falsy name, not only for `None`. The path then leaves out that person and everyone above them. The rule in `question.md` says that an empty string and the number 0 are valid names. The bug reaches `lowest_common_manager` and `lowest_common_manager_of_group`, because both call `_path_to_top`. The binary-tree function also uses this helper, but it is safe because `BinaryNode` objects are always truthy.
- **Minimal input:** `lowest_common_manager({0: None}, 0, 0)`
- **Wrong output:** `ValueError: the employees have no common manager`
- **Right output:** `0`
- **Second input:** `lowest_common_manager({0: None, 2: 0, 3: 0}, 2, 3)` raises the same error, and the right output is `0`.
- **Same cause in the group function:** `lowest_common_manager_of_group({0: None}, [0])` raises `IndexError: list index out of range`, and the right output is `0`. The path is empty, so `path[answer]` fails. Count this as bug 1, because the same fix removes it.
- **Caught by:** `PairTests.test_falsy_names_are_valid`, `GroupTests.test_negative_zero_and_non_ascii_names`, `LargeTests.test_many_targets_share_one_long_climb`, `ExhaustiveTests.test_every_group_in_every_small_hierarchy` and `RandomTests.test_against_brute_force`.
- **Fix:**

```diff
-    while person:
+    while person is not None:
```

- **Why an LLM makes this mistake:** `while node:` is the common way to walk a linked list or a tree of node objects, and it is safe there. Here the loop walks over names, which can be falsy. The examples use only names such as Ana and Ben, so they hide the difference.

**Bug 2:** A repeated name makes the count impossible to reach (`lowest_common_manager_of_group_in_reports`, line 198).

- **What is wrong:** The counts come from the set `listed`, so each person counts once. The code compares them with `len(targets)`, which is the length of the list with its repeats. No organization can reach that number when a name repeats. The rule says that a repeated name in the list counts once. The bug also reaches `lowest_common_manager_in_reports` when both names are equal, because that function passes a list of two names.
- **Minimal input:** `lowest_common_manager_of_group_in_reports({"a": []}, ["a", "a"])`
- **Wrong output:** `ValueError: the employees have no common manager`
- **Right output:** `"a"`
- **Caught by:** `GroupTests.test_examples`, `GroupTests.test_inputs_are_not_changed`, `PairTests.test_examples_in_both_orders`, `PairTests.test_one_person_company` and `RandomTests.test_against_brute_force`. The exhaustive test does not catch it, because its groups never repeat a name.
- **Fix:**

```diff
-        if covered[person] == len(targets):
+        if covered[person] == len(listed):
```

- **Why an LLM makes this mistake:** The set looks like a detail for fast lookup, so the code keeps using the original list for the size. The two sizes agree on every query without repeats, and most examples have none.

**Bug 3:** The early exit skips employees who share no manager with the others (`lowest_common_manager_of_group`, lines 175 and 176).

- **What is wrong:** The loop stops when the answer reaches the top of the first employee's path. That is safe only if every remaining employee sits under the same top person. The code has not checked that yet. The rule says that the `manager_of` functions raise `ValueError` when the search finds no shared person. The candidate returns a person who does not cover the whole list. The result also depends on the order of the list.
- **Minimal input:** `lowest_common_manager_of_group({"a": None, "b": "a", "z": None}, ["a", "b", "z"])`
- **Wrong output:** `"a"`
- **Right output:** `ValueError`, because `z` is not in the organization of `a`. The candidate does raise it for the order `["z", "b", "a"]`.
- **Caught by:** silent: no existing test catches it. `PairTests.test_bad_manager_maps` has a map with two top people, but it queries only two names. The early exit needs at least one more name after the answer reaches the top.
- **Fix:**

```diff
             answer = max(answer, height[person])
-            if answer == top:
-                break
```

  The variable `top` is then unused, so remove it too. The function stays linear without the early exit, because each person off the path is still stepped through at most once.

- **Why an LLM makes this mistake:** The shortcut looks like a free speedup, and it is correct on every valid tree. The model reasons about the answer and forgets that the loop also does the validation.
- **Missing test:** Add this method to the `GroupTests` class. The file already imports `itertools`.

```python
def test_disconnected_employee_is_rejected_in_any_order(self):
    manager_of = {"a": None, "b": "a", "z": None}
    for employees in itertools.permutations(["a", "b", "z"]):
        with self.subTest(employees=employees):
            with self.assertRaises(ValueError):
                lowest_common_manager_of_group(manager_of, employees)
```

**Scoring:** Give up to 3 points per bug, for a total of 9.

- Give 1 point for naming the function and the cause.
- Give 1 point for a small failing input with both the wrong output and the right output.
- Give 1 point for a correct small fix that keeps the other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 5 to 7 | This is a passing review. You probably fixed what the tests showed and missed or did not prove the silent bug. |
| 0 to 4 | Repeat the card after a week. Read the Assumptions section of `question.md` against the code, one rule at a time. |

Subtract 1 point for each reported bug that is not real, because false alarms cost a reviewer trust. Fixing bugs 1 and 2 turns the whole suite green, so a candidate who stops there has missed bug 3.
