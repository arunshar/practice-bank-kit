# f014 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 21 of the 28 tests. The seven failing tests come from Bugs 1 and 2, and Bug 3 is silent.

Trees below are level-order lists, and `make_tree` is the helper in `test_solution.py`.

## The bugs

**Bug 1:** `_leaf_values`, lines 57 to 66, returns the leaves level by level.

- **What is wrong:** The walk uses a queue, so it is a breadth-first walk. It meets a shallow leaf before a deeper leaf that lies further to the left. The order is right only when no such pair of leaves exists. Both source examples have this property, so they pass. The sums stay right, because order does not affect a sum.
- **Minimal input:** `boundary_values(make_tree([1, 2, 3, 4]))`
- **Wrong output:** `[1, 2, 3, 4]`
- **Right output:** `[1, 2, 4, 3]`
- **Caught by:** `BoundaryValuesTest.test_left_edge_turns_right_when_it_must`, `BoundaryValuesTest.test_deeper_inner_nodes_are_not_on_the_edge`, `RandomAndScaleTest.test_mirrored_tree_reverses_all_but_the_root` and `AdversarialTest.test_every_tree_shape_up_to_seven_nodes` fail because of this bug alone. It also breaks `RandomAndScaleTest.test_random_trees_match_brute_force`, which Bug 2 breaks too.
- **Fix:** Use a stack, and push the right child first. The `deque` import is then unused, so delete it too.

```diff
-    queue = deque([root])
-    while queue:
-        node = queue.popleft()
+    stack = [root]
+    while stack:
+        node = stack.pop()
         if _is_leaf(node):
             leaves.append(node.val)
             continue
-        if node.left is not None:
-            queue.append(node.left)
-        if node.right is not None:
-            queue.append(node.right)
+        if node.right is not None:
+            stack.append(node.right)
+        if node.left is not None:
+            stack.append(node.left)
```

- **Why an LLM makes this mistake:** A queue is the most familiar loop for a tree walk without recursion. It handles the left child before the right child, so it looks like a walk from left to right. That is true only inside one level.

**Bug 2:** `boundary_sum`, lines 94 to 95, ignores `include_root` when the root is the only node.

- **What is wrong:** The early return for a root without children gives `root.val` in every case. The rule in `question.md` says that the root never counts when `include_root` is `False`, even though a lone root is also a leaf.
- **Minimal input:** `boundary_sum(TreeNode(5), include_root=False)`
- **Wrong output:** `5`
- **Right output:** `0`
- **Caught by:** `BoundarySumTest.test_lone_root` and `PerfectTreeTest.test_matches_the_node_version` fail because of this bug alone. It also breaks `RandomAndScaleTest.test_random_trees_match_brute_force`, which Bug 1 breaks too.
- **Fix:**

```diff
     if _is_leaf(root):
-        return root.val
+        return root.val if include_root else 0
```

- **Why an LLM makes this mistake:** The model copies the early return from `boundary_values`, where it is correct. It then handles the new flag only on the main path at the end of the function.

**Bug 3:** `_leaf_values`, line 50, keeps its results in a cache that never notices a change to the tree.

- **What is wrong:** `lru_cache` uses the root node as the key. `TreeNode` has `eq=False`, so the key is the identity of the object. A node can be changed, but its identity stays the same. After a change to a value or a child, the next call combines fresh edges with old leaves. The cache has no size limit, so it also keeps every tree in memory for the life of the process.
- **Minimal input:**

```python
root = make_tree([1, 2, 3])
boundary_sum(root)      # 6, which is right
root.left.val = 10
boundary_sum(root)
```

- **Wrong output:** `6`. `boundary_values(root)` also returns the old list `[1, 2, 3]`.
- **Right output:** `14`, and `[1, 10, 3]` for the list.
- **Caught by:** silent: no existing test catches it. `BoundaryValuesTest.test_input_is_not_changed` calls the function twice on one tree, but it does not change the tree between the calls.
- **Fix:** Remove the cache. One walk is already linear. The `lru_cache` import is then unused, so delete it too.

```diff
-@lru_cache(maxsize=None)
 def _leaf_values(root: TreeNode) -> tuple[int, ...]:
```

- **Why an LLM makes this mistake:** Two public functions need the same walk, and a cache decorator looks like a free speedup. The node can be hashed, so Python gives no error. The model does not ask whether the key captures everything that the result depends on.
- **Missing test:** Add this method to `BoundaryValuesTest`.

```python
def test_values_follow_a_change_to_the_tree(self):
    root = make_tree([1, 2, 3])
    self.assertEqual(boundary_values(root), [1, 2, 3])
    self.assertEqual(boundary_sum(root), 6)
    root.left.val = 10
    self.assertEqual(boundary_values(root), [1, 10, 3])
    self.assertEqual(boundary_sum(root), 14)
```

## Code that looks suspicious but is correct

- `_left_edge` starts at `root.left` and never falls back to `root.right`. The left edge is empty when the root has no left child.
- `size & (size + 1)` is zero exactly when the length is one less than a power of two, and it accepts an empty array.
- In `boundary_sum_perfect`, a level that starts at index `start` ends at index `2 * start`. The loop stops before the last level, so no leaf is added twice.
- `return total + root.val if include_root else total` reads as `(total + root.val) if include_root else total`, which is the intended meaning.

**Scoring:**

Give up to 3 points for each of the 3 bugs, for a total of 9.

- **Find:** 1 point for naming the right function and the reason.
- **Prove:** 1 point for a concrete failing input with the expected output.
- **Fix:** 1 point for a small fix that keeps all other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. The silent bug was found and proved. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Start from the failing tests, and then compare each function with the assumptions in `question.md`. |

Take away 1 point for each reported problem that is not real.
