# m005 AI review answers

The line numbers refer to the original `ai_candidate.py`. The candidate has 3 bugs. The existing tests catch bugs 1 and 2, and they do not catch bug 3.

**Bug 1:** `left_and_right_views`, lines 127 and 128, picks each visible node by its column.

- **What is wrong:** The code takes the node with the smallest column and the node with the largest column on each level. The question defines the visible nodes as the first and the last node of the level, and it says that the drawn horizontal position does not matter. The two rules differ when subtrees cross. They also differ on ties, because `max` returns the first of several equal items.
- **Minimal input:** Use `left_and_right_views(build_tree([1, 2, 3, None, 5, 4]))`. Nodes 5 and 4 are both in column 0.
- **Wrong output:** `([1, 2, 5], [1, 3, 5])`
- **Right output:** `([1, 2, 5], [1, 3, 4])`
- **Caught by:** `test_level_order_beats_horizontal_position` and `test_random_trees_match_brute_force` catch it.
- **Fix:** The level list is already in left-to-right order, so read its two ends. The column numbers are then unused, and you can remove them.

```diff
-        leftmost, _ = min(level, key=lambda entry: entry[1])
-        rightmost, _ = max(level, key=lambda entry: entry[1])
-        left_view.append(leftmost.val)
-        right_view.append(rightmost.val)
+        left_view.append(level[0][0].val)
+        right_view.append(level[-1][0].val)
```

- **Why an LLM makes this mistake:** The other functions in the file use columns, and the words "left" and "right" suggest a horizontal position. The model reuses the column idea and does not go back to the definition of "visible".

**Bug 2:** `right_side_view_second_method`, lines 156 to 169, uses recursion on a tree that can be 10,000 levels deep.

- **What is wrong:** The right-first order is correct, but `visit` calls itself once per level. The constraints allow a chain whose height equals the number of nodes, and Python's default recursion limit is 1000.
- **Minimal input:** Use a chain of right children with the values 0 to 999. The exact length that fails depends on how many calls are already on the stack. A chain of 990 nodes passed and a chain of 1000 nodes failed when the function was called from the top level of a script.
- **Wrong output:** The call raises `RecursionError`.
- **Right output:** `[0, 1, 2, ..., 999]`
- **Caught by:** `test_deep_chains` and `test_deep_tree_of_zeros` catch it.
- **Fix:** Use an explicit stack. Push the left child first, so that the right child is popped first. A higher recursion limit is a weaker fix, because it changes a global setting and still depends on the depth of the tree.

```diff
-    def visit(node: Optional[TreeNode], depth: int) -> None:
-        if node is None:
-            return
-        if depth == len(view):
-            view.append(node.val)
-        visit(node.right, depth + 1)
-        visit(node.left, depth + 1)
-
-    visit(root, 0)
+    stack = [(root, 0)] if root else []
+    while stack:
+        node, depth = stack.pop()
+        if depth == len(view):
+            view.append(node.val)
+        if node.left:
+            stack.append((node.left, depth + 1))
+        if node.right:
+            stack.append((node.right, depth + 1))
     return view
```

- **Why an LLM makes this mistake:** The short recursive version is the best-known answer to this problem. It passes every small example, so the model does not connect the height constraint to the recursion limit.

**Bug 3:** `vertical_order`, lines 71 and 72, searches a list for every node, so the function is quadratic.

- **What is wrong:** `seen_columns` is a list, and `col not in seen_columns` scans it. A tree with $n$ nodes and $w$ columns costs $O(nw)$. A chain that leans one way has $w = n$, so the cost is $O(n^2)$. The docstring promises $O(n)$.
- **Minimal input:** Use a one-sided chain, and double its length. The values that come back are correct, so the proof is the running time.
- **Wrong output:** On one test machine, chains of 10,000, 20,000 and 40,000 nodes took 0.42, 1.82 and 6.71 seconds. The time grows about four times when the length doubles.
- **Right output:** The time should about double when the length doubles. `vertical_order_second_method` is linear, and it took 0.005, 0.010 and 0.017 seconds on the same chains.
- **Caught by:** silent: no existing test catches it. `test_deep_chains` checks the values on 10,000 nodes, but it has no time limit.
- **Fix:** The `columns` dictionary already knows which columns exist, so delete the list.

```diff
-    seen_columns: list[int] = []
     queue = deque([(root, 0)])
     while queue:
         node, col = queue.popleft()
-        if col not in seen_columns:
-            seen_columns.append(col)
         columns[col].append(node.val)
@@
-    return [columns[col] for col in range(min(seen_columns), max(seen_columns) + 1)]
+    return [columns[col] for col in range(min(columns), max(columns) + 1)]
```

- **Why an LLM makes this mistake:** "Append it if it is not there yet" is a common pattern in short scripts. The scan hides behind the word `in`, and the examples have too few columns to show the cost.

**Missing test for bug 3:** Add `import time` at the top of `test_solution.py`, import `vertical_order` as the file already does, and add this method to `ScaleAndRandomTests`. The chain is longer than the problem allows, because the larger size separates the two growth rates clearly. The limit of 2 seconds is far above the linear time and far below the quadratic time that was measured.

```python
    def test_vertical_order_is_linear_on_a_one_sided_chain(self):
        n = 50_000
        root = chain(n, lambda i: "right")
        start = time.perf_counter()
        columns = vertical_order(root)
        elapsed = time.perf_counter() - start
        self.assertTrue(columns == [[v] for v in range(n)])
        self.assertLess(elapsed, 2.0)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find:** Give 1 point for naming the line and the broken rule.
- **Prove:** Give 1 point for a failing input with the expected result. For bug 3, accept a timing table or a clear count of the list comparisons.
- **Fix:** Give 1 point for a correct fix that breaks no other test. For bug 2, a higher recursion limit earns no fix point.
- **Strong result:** A score of 8 or 9 includes the silent bug and a test for it.
- **Passing result:** A score of 6 or 7 usually means that both bugs with failing tests were found, proved and fixed.
- **Needs practice:** A score of 5 or less means that you should repeat the card after a few days.
- **False alarms:** Take away 1 point for each correct piece of code that you report as a bug. For example, `vertical_order_sorted_cells` sorts whole triples, and that is correct because the row is compared before the value.
