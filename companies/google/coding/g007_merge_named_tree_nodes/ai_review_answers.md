# g007 AI review answers

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent. Each bug was checked on its own: a copy of the candidate with only that bug fixed still failed exactly the tests that belong to the other bugs, and a copy with all three fixes passed all 24 tests.

**Bug 1:** `_match_children`, line 116 of `ai_candidate.py`, takes the rightmost unmatched child instead of the leftmost.

The helper stores the candidate indices for each name in a plain list in left-to-right order, and then calls `pool.pop()`. A list pops from the end, so each `t1` child pairs with the rightmost unmatched `t2` sibling of the same name. The statement asks for the leftmost one. The bug only shows when siblings share a name, so every example with unique names still passes. Because `merge_in_place` calls the same helper, the in-place variant has the same bug.

- **Input:** `t1 = r(0)[a(1), a(2)]` and `t2 = r(0)[a(10), a(20)]`.
- **Wrong output:** `r(0)[a(20), a(10)]`.
- **Right output:** `r(0)[a(10), a(20)]`.
- **Caught by:** `test_example3_duplicate_names`, `test_ties_all_same_name`, `test_against_brute_force` and `test_rules_against_brute_force`. `test_in_place` still passes, because it compares `merge_in_place` with the equally wrong `merge_trees`.

```diff
-from collections import defaultdict
+from collections import defaultdict, deque
-    candidates: Dict[str, List[int]] = defaultdict(list)
+    candidates: Dict[str, Deque[int]] = defaultdict(deque)
-            j = pool.pop()
+            j = pool.popleft()
```

Add `Deque` to the `typing` import as well. Do not fix it with `pool.pop(0)`. That call gives the right order, but it shifts the whole list on every pop, so a level with k children of one name costs O(k^2). A `deque`, or a per-name cursor into the list, keeps each lookup at O(1).

**Why an LLM makes this mistake:** Models know that `list.pop(0)` is slow and reach for `list.pop()` as the fast form. They forget that the two calls take from opposite ends, and the usual unique-name examples cannot show the difference.

**Bug 2:** `merge_with_rules`, lines 324 and 344, treats `replace` as a value rule only and never replaces the subtree.

The candidate adds `"replace": lambda v1, v2: v2` to `_VALUE_RULES` and calls `merge_trees(t1, t2, value_rule)` without a `replace_names` set. A `replace` node therefore takes the `t2` value but still merges its children with the `t1` children. The statement says the `t2` node wins outright, so its whole subtree replaces the `t1` subtree.

- **Input:** `t1 = r(0)[db(1)[host(1), port(2)]]`, `t2 = r(0)[db(9)[url(3)]]` and `rules = {"db": "replace"}`.
- **Wrong output:** `r(0)[db(9)[host(1), port(2), url(3)]]`.
- **Right output:** `r(0)[db(9)[url(3)]]`.
- **Caught by:** `test_rules_replace` and `test_rules_against_brute_force`.

```diff
     def value_rule(name: str, v1: int, v2: int) -> int:
         return _VALUE_RULES[rules.get(name, default)](v1, v2)

-    return merge_trees(t1, t2, value_rule)
+    replace = {n for n, r in rules.items() if r == "replace"}
+    return merge_trees(t1, t2, value_rule, replace)
```

The `replace` entry in `_VALUE_RULES` can stay. It still gives the right value for a root whose name has the `replace` rule, because the root is never replaced.

**Why an LLM makes this mistake:** Five of the six rules are value rules, so the model fits the sixth into the same table. The `replace` rule is the one rule that changes structure, and folding it into the value table silently drops that part of its meaning.

**Bug 3:** `merge_many`, line 355, returns the caller's own tree when the list has one tree.

The fold starts with `result = trees[0]`. When the list has two or more trees, `merge_trees` builds a new tree, so the result shares nothing with the inputs. When the list has exactly one tree, the loop body never runs and the function returns the input object itself. The assumptions in `question.md` say that a list of one tree returns a copy, and the base problem requires that inputs are never modified. With this bug, any later edit to the result changes the caller's tree.

- **Input:** `t = r(1)[a(2)]`, then `out = merge_many([t])` and `out.value = 50`.
- **Wrong output:** `t` becomes `r(50)[a(2)]`, and `out is t` is `True`.
- **Right output:** `t` stays `r(1)[a(2)]`, and `out is t` is `False`.
- **Caught by:** No existing test catches it, so the bug is silent. `test_merge_many` compares only `shape(merge_many([ts[0]]))` with `shape(ts[0])`, and the same object has the same shape.

```diff
-    result = trees[0]
+    result = copy_tree(trees[0])
```

This test catches it. Add it to `TestVariants` in `test_solution.py`. It fails on the candidate and passes on the reference solution.

```python
    def test_merge_many_single_tree_is_a_copy(self):
        t = N("r", 1, N("a", 2))
        out = merge_many([t])
        self.assertIsNot(out, t)
        out.value = 50
        out.children[0].value = 99
        self.assertEqual(shape(t), ("r", 1, [("a", 2, [])]))
```

**Why an LLM makes this mistake:** A fold that starts from the first element is the standard pattern, and it is correct for values such as numbers. For mutable trees it creates aliasing in exactly the one-element case, and that case is easy to skip because the loop looks like the only place where work happens.

**Missing tests:** The existing suite has no aliasing test for `merge_many`, so Bug 3 survives. A test that checks `merge_in_place` against a brute force with duplicate names, instead of against `merge_trees`, would also have kept Bug 1 from hiding behind a matching wrong answer in `test_in_place`.

**Scoring:**

- **Strong (hire signal):** The candidate finds all three bugs, proves each one with a small input and the expected output, and fixes Bug 1 with a `deque` or a cursor while naming the O(k^2) trap in `pop(0)`. They write the aliasing test for Bug 3 without a prompt.
- **Solid:** The candidate finds Bugs 1 and 2 from the failing tests and fixes them correctly. They find Bug 3 after a hint to check the one-tree case and the "inputs must not be modified" rule.
- **Weak:** The candidate fixes only what the failing tests point to, uses `pop(0)` for Bug 1 without noticing the quadratic cost, or patches Bug 2 by special-casing the test input. They do not find Bug 3.
- **Point guide:** Score 3 points per bug (1 to find it, 1 to prove it with an input and expected output, 1 to fix it correctly), for 9 points. Add 1 point for the new test that catches Bug 3. A score of 8 or more out of 10 is strong, 5 to 7 is solid, and 4 or less is weak.
