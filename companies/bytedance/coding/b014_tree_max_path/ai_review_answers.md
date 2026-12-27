# b014 AI review answers

The trees below are in level order, and `null` marks a missing child. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** The prefix sums are kept in a set, so a repeated sum is closed too early.

- **Where:** `has_downward_sum`, lines 146, 151 and 160.
- **What is wrong:** `seen` should hold the prefix sums of the open ancestors. A zero value, or a negative value that cancels earlier ones, makes two open nodes share one sum. The set stores that sum once. When the lower node is finished, `seen.discard(prefix)` also removes the entry that the higher node still needs.
- **Minimal input:** `has_downward_sum([2,0,9], 9)` returns `False`. The right output is `True`, because the node 9 alone is a path. The left child repeats the prefix 2, and leaving it removes the prefix 2 of the root.
- **Caught by:** `TestDownwardTarget.test_repeated_prefix_stays_open` and `TestDownwardTarget.test_random`.
- **Fix:** Count how many open nodes have each sum.

```diff
-    seen = {0}
+    seen = {0: 1}
...
-            seen.discard(prefix)
+            seen[prefix] -= 1
+            if seen[prefix] == 0:
+                del seen[prefix]
...
-        seen.add(prefix)
+        seen[prefix] = seen.get(prefix, 0) + 1
```

- **Why an LLM makes this mistake:** The question only asks whether a path exists, so a set looks like enough. A set is also correct when every value is positive, which is how the source states this variant. The assumptions in `question.md` allow zero and negative values, and the code does not follow that rule.

**Bug 2:** The leaf-to-leaf variant lets an arm stop at a node that is not a leaf.

- **Where:** `max_leaf_to_leaf`, lines 185 to 188.
- **What is wrong:** A missing child counts as an arm with sum 0. When a node has one child and the best sum below that child is negative, the 0 wins. The step then points to the missing child, so the arm ends at a node that still has a child. An existing left arm wins a tie at 0, but an existing right arm loses it.
- **Minimal input:** `max_leaf_to_leaf([5,1,2,-3])` returns `(8, [1, 5, 2])`. The right output is `(5, [-3, 1, 5, 2])`, because node 1 has a child and is not a leaf. No tree with fewer than four nodes shows this bug.
- **Caught by:** `TestExtraRules.test_leaf_to_leaf`, `TestExtraRules.test_random` and `TestAdversarial.test_ties_when_a_leaf_is_required`.
- **Fix:** Choose only among the children that exist.

```diff
-        step[node] = node.left if left_sum >= right_sum else node.right
-        down[node] = node.val + max(left_sum, right_sum)
+        if node.left is None or node.right is None:
+            step[node] = node.left or node.right
+        else:
+            step[node] = node.left if left_sum >= right_sum else node.right
+        down[node] = node.val + (down[step[node]] if step[node] else 0)
```

- **Why an LLM makes this mistake:** In the base problem a missing child is worth 0, and an arm may be dropped at any time. The model copies that habit into a variant where an arm must reach a leaf. The check for two children at the top node looks like it enforces the rule, but it covers only the top of the path.

**Bug 3:** The search starts from a fixed number that real sums can fall below.

- **Where:** `NEG_INF` on line 13, used in `_best_path` on line 219. It affects `max_path`, `max_path_sum`, `max_path_avoiding_root` and `max_path_without_leaves`.
- **What is wrong:** `NEG_INF` is `-10**9`, which is an ordinary integer. The statement gives no limit on the size of the values. When every legal path has a sum of `-10**9` or less, no node beats the starting value. The function then reports that no path exists.
- **Minimal input:** `max_path([-2000000000])` raises `ValueError`. The right output is `(-2000000000, [-2000000000])`. The recursive version returns the right answer on the same tree, so comparing the two versions also finds the bug.
- **Caught by:** silent: no existing test catches it.
- **Fix:** Start with no best sum at all, and delete the constant.

```diff
-    best_sum = NEG_INF
+    best_sum: Optional[int] = None
...
-        if total > best_sum:
+        if best_sum is None or total > best_sum:
```

- **Why an LLM makes this mistake:** Much published contest code uses a constant such as `-10**9` as minus infinity, because those problems limit the values. The model repeats the constant without checking that this problem has such a limit. The name `NEG_INF` makes the line look safe.

This test catches the silent bug. Add it to `TestBaseAndPath` in `test_solution.py`, which already imports every name it needs:

```python
    def test_very_negative_values_are_still_paths(self):
        low = -2 * 10**9
        self.assertEqual(max_path_sum(TreeNode(low)), low)
        self.assertEqual(max_path(TreeNode(low, TreeNode(low - 1))), (low, [low]))
        self.assertEqual(max_path(TreeNode(low)), max_path_recursive(TreeNode(low)))
        self.assertEqual(max_path_avoiding_root(TreeNode(1, TreeNode(low))), (low, [low]))
        self.assertEqual(max_path_without_leaves(TreeNode(low, TreeNode(1))), (low, [low]))
```

**Scoring:** There are 3 bugs, and each one is worth 3 points.

- Give 1 point for naming the wrong line and the rule that it breaks.
- Give 1 point for a failing input with both the wrong output and the right output.
- Give 1 point for a small fix that keeps the other tests green.

Add 1 point for a new test that catches Bug 3, which makes 10 points in total. Take away 1 point for each correct piece of code that you reported as a bug and did not withdraw.

| points | reading |
|---|---|
| 9 to 10 | This is a strong round. You checked the code against the statement and did not stop at the failing tests. |
| 6 to 8 | This is a pass. You probably fixed the bugs that the tests show and missed part of the silent one. |
| 3 to 5 | This is borderline. Practice building small inputs by hand for each rule in the statement. |
| 0 to 2 | Solve `exercise.py` again first, and then repeat this card. |
