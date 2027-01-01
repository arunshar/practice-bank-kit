# u137 AI review answers

The line numbers refer to the original `ai_candidate.py`. The candidate has 3 bugs, and the tests catch each of them. The source example passes in all three functions, so it does not show any of the bugs.

**Bug 1:** `vertical_order`, lines 70 to 77, uses recursion on a tree that can be 1,000 levels deep.

- **What is wrong:** The order of the output is correct, but `visit` calls itself once per level. The constraints allow a chain of 1,000 nodes, and Python's default recursion limit is 1,000.
- **Minimal input:** Use a chain of right children with the values 0 to 999. The exact length that fails depends on how many calls are already on the stack. In a run from the top level of a script with Python 3.14, 997 nodes passed and 998 nodes failed.
- **Wrong output:** The call raises `RecursionError`.
- **Right output:** `[[0], [1], [2], ..., [999]]`
- **Caught by:** `test_deep_chains` catches it with 10,000 nodes.
- **Fix:** Use an explicit stack. The sort at the end fixes the order, so the order of the walk does not matter here. A higher recursion limit is a weaker fix, because it changes a global setting and still depends on the depth of the tree.

```diff
-    def visit(node: Optional[TreeNode], column: int, row: int) -> None:
-        if node is None:
-            return
-        cells.append((column, row, node.val))
-        visit(node.left, column - 1, row + 1)
-        visit(node.right, column + 1, row + 1)
-
-    visit(root, 0, 0)
+    stack = [(root, 0, 0)] if root else []
+    while stack:
+        node, column, row = stack.pop()
+        cells.append((column, row, node.val))
+        if node.left:
+            stack.append((node.left, column - 1, row + 1))
+        if node.right:
+            stack.append((node.right, column + 1, row + 1))
```

- **Why an LLM makes this mistake:** The short recursive walk is the best-known version. It passes every small example, so the model does not connect the limit of 1,000 nodes with the recursion limit.

**Bug 2:** `vertical_order_second_method`, lines 97 and 98, sorts a whole column.

- **What is wrong:** `columns[column]` already holds the values of all earlier rows. Sorting it moves small values from a lower row above larger values from a higher row. The value may break ties only inside one row and one column.
- **Minimal input:** Use `build_tree([2, None, 3, 1])`. The root 2 is in column 0, and the node 1 is in column 0 two rows below.
- **Wrong output:** `[[1, 2], [3]]`
- **Right output:** `[[2, 1], [3]]`
- **Caught by:** `test_row_comes_before_value`, `test_high_node_in_right_subtree_beats_low_node_in_left_subtree`, `test_ties_deep_inside_a_wide_row`, `test_distant_cousins_share_a_cell` and `test_random_against_brute_force` catch it.
- **Fix:** Collect the values of the current row per column, sort each small group, and then append it.

```diff
         next_level = []
+        row_cells: dict[int, list[int]] = {}
         for node, column in level:
-            columns.setdefault(column, []).append(node.val)
+            row_cells.setdefault(column, []).append(node.val)
@@
-        for column in {column for _, column in level}:
-            columns[column].sort()
+        for column, values in row_cells.items():
+            columns.setdefault(column, []).extend(sorted(values))
```

- **Why an LLM makes this mistake:** The comment above the loop describes the right intention, and sorting the list that is at hand looks like the shortest way to do it. In many small examples the columns happen to grow from top to bottom.

**Bug 3:** `vertical_order_by_position`, lines 110 to 113, walks the tree from right to left.

- **What is wrong:** The sort by column and row is stable, so ties keep the order of the walk. The walk uses a stack, and the right child is pushed last. It is popped first, so nodes on the right are visited before nodes on the left. Every tie comes out reversed.
- **Minimal input:** Use `build_tree([1, 2, 3, None, 5, 4])`. Nodes 5 and 4 share row 2 and column 0, and 5 is on the left.
- **Wrong output:** `[[2], [1, 4, 5], [3]]`
- **Right output:** `[[2], [1, 5, 4], [3]]`
- **Caught by:** `test_larger_value_on_the_left_of_a_shared_cell`, `test_smaller_value_on_the_left_of_a_shared_cell`, `test_row_comes_before_value`, `test_perfect_tree`, `test_ties_deep_inside_a_wide_row`, `test_distant_cousins_share_a_cell` and `test_random_against_brute_force` catch it.
- **Fix:** Push the right child first, so that the left child is popped first. A breadth-first walk is the simpler repair, because it also removes the sort.

```diff
-        if node.left:
-            stack.append((node.left, column - 1, row + 1))
         if node.right:
             stack.append((node.right, column + 1, row + 1))
+        if node.left:
+            stack.append((node.left, column - 1, row + 1))
```

- **Why an LLM makes this mistake:** The claim about the stable sort is true, and it draws attention away from the order of the walk. Left before right is the natural order in recursive code, and a stack reverses it. On this input the wrong answer also equals the right answer of the base problem, so it looks plausible.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find:** Give 1 point for naming the line and the broken rule.
- **Prove:** Give 1 point for a failing input with the expected result.
- **Fix:** Give 1 point for a correct fix that breaks no other test. For bug 1, a higher recursion limit earns no fix point.
- **Strong result:** A score of 8 or 9 means that all three bugs were found and nearly everything was proved and fixed.
- **Passing result:** A score of 6 or 7 usually means that two bugs were handled completely.
- **Needs practice:** A score of 5 or less means that you should repeat the card after a few days.
- **False alarms:** Take away 1 point for each correct piece of code that you report as a bug. For example, `vertical_order` sorts whole triples, and that is correct because the row is compared before the value.
