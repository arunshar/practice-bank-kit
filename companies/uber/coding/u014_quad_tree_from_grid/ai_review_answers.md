# u014 AI review answers

Read this only after your own review. The candidate has 3 planted bugs. It passes 21 of the 24 existing tests.

**Bug 1:** `_build`, line 127. The merge check reads `isLeaf` on the top-left child only, and it compares only `val` on the other three.

- **What is wrong:** In the binary version, an internal node has `val` False, which is also the value of a leaf of zeros. When the top-left quarter is a leaf of zeros, a mixed quarter elsewhere looks equal to it. The code then merges the region into one leaf and loses the 1 cells. `construct_values` is not affected, because its internal nodes hold None and no leaf holds None.
- **Minimal input:** `construct([[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,1]])` returns a single leaf with `val` False. The right output is an internal root with three False leaves and an internal `bottomRight`, whose four leaves are False, False, False and True. That tree has 9 nodes. The grid must be at least 4 by 4, because a 2 by 2 grid has only leaves below the root. If the single 1 moves into the top-left quarter, the output is correct.
- **Caught by:** `TestConstruct.test_internal_next_to_zero_leaves` and `TestConstruct.test_random_against_brute`.
- **Fix:**

```diff
-    if top_left.isLeaf and top_left.val == top_right.val == bottom_left.val == bottom_right.val:
+    children = (top_left, top_right, bottom_left, bottom_right)
+    if all(c.isLeaf and c.val == top_left.val for c in children):
```

- **Why an LLM makes this mistake:** The chained comparison is short and reads well. It seems to follow that if the first child is a leaf and all values are equal, then all four are leaves. That holds only when an internal node cannot share a value with a leaf, and the statement's rule for the internal `val` breaks it.

**Bug 2:** `rebuild_grid`, line 67. The shortcut for a single leaf builds its result with `[row] * side`, so every row is the same list object.

- **What is wrong:** The returned grid compares equal to the right answer, but its rows share state. A caller who changes one cell changes that column in every row.
- **Minimal input:** Run `g = rebuild_grid(Node(False, True), 2)` and then `g[0][0] = 9`. The candidate gives `[[9, 0], [9, 0]]`. The right result is `[[9, 0], [0, 0]]`.
- **Caught by:** `TestRebuild.test_rows_are_independent`.
- **Fix:**

```diff
-        return [[_leaf_value(root)] * side] * side
+        value = _leaf_value(root)
+        return [[value] * side for _ in range(side)]
```

- **Why an LLM makes this mistake:** Multiplying a list is safe for the inner row, because integers cannot be changed in place. The model repeats the same pattern one level up, where the repeated item is a list. A test that only compares grids for equality does not show the difference.

**Bug 3:** `rebuild_grid`, line 68 and the inner function `paint`, line 81. The check for an internal node on a single cell runs only for the root.

- **What is wrong:** The statement asks for ValueError whenever an internal node covers a single cell. Below the root, `paint` halves a size of 1 to 0 and calls itself on empty regions. Those calls write nothing, so the cell keeps its starting value of 0 and no error appears.
- **Minimal input:** Let `one = Node(True, True)`, `deep = Node(False, False, one, one, one, one)` and `root = Node(False, False, deep, one, one, one)`. Then `rebuild_grid(root, 2)` returns `[[0, 1], [1, 1]]`. The right result is a ValueError. The 0 is invented, because every leaf of the tree holds True.
- **Caught by:** silent: no existing test catches it. `TestRebuild.test_tree_too_deep` uses side 1, so it reaches only the check on the root.
- **Fix:** Move the check into `paint`, after the leaf case. The check on line 68 is then redundant and can be deleted.

```diff
                 grid[r][left:left + size] = [value] * size
             return
+        if size == 1:
+            raise ValueError("an internal node cannot cover a single cell")
         half = size // 2
```

- **Why an LLM makes this mistake:** The model puts all input checks at the top of the function, next to the other early exits. That looks tidy, but this rule applies to every node of the tree. The only obvious test for it uses side 1, and it passes.

This test method catches the silent bug. Add it to `TestRebuild`.

```python
    def test_tree_too_deep_below_the_root(self):
        deep = Node(False, False, leaf(True), leaf(True), leaf(True), leaf(True))
        root = Node(False, False, deep, leaf(True), leaf(True), leaf(True))
        with self.assertRaises(ValueError):
            rebuild_grid(root, 2)
```

**Code that looks wrong but is right:** `[value] * size` inside `paint` is safe. The slice assignment copies the integers into an existing row, so no list is shared. Creating a new leaf on each merge is also fine, because it costs constant time and the old leaves are released.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for finding the bug and naming the line.
- Give 1 point for a failing input with the wrong output and the right output.
- Give 1 point for a correct fix that keeps the other tests green.
- Take away 1 point for each false alarm that the candidate defends without a failing input.
- A score of 8 or 9 is a strong result, 5 to 7 is a pass, and 4 or less means that the card is worth repeating.
- Finding only the two bugs that the tests expose gives at most 6 points. The third bug shows whether the candidate reviewed the code itself or only the test output.
