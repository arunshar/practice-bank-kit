# f017 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate usually passes 47 of the 54 tests. The failing tests come from Bugs 1 and 2, and Bug 3 is silent. The count can move by one or two, because `test_mismatch_in_first_subtree` depends on thread timing under Bug 2.

The class `SharedCases` runs each of its tests three times, through `SerialTest`, `OneWorkerTest` and `ThreeWorkersTest`.

## The bugs

**Bug 1:** `_child_pairs`, lines 52 to 55, checks the shape in one direction only.

- **What is wrong:** The loop skips a position as soon as the first tree has no child there. It never asks whether the second tree has a child at that position. An extra node in `root2` therefore raises no error. `_write_sums` then adds the old value of that extra node to its parent, so the sums are wrong too. Both tree functions use this helper.
- **Minimal input:** `write_subtree_sums(TreeNode(1), TreeNode(9, TreeNode(9)))`
- **Wrong output:** The call returns a tree with the root value 10 and the left child 9.
- **Right output:** The call raises `ValueError`, and `root2` keeps the values 9 and 9.
- **Caught by:** `test_extra_node_at_the_end_of_a_chain` fails in all three classes because of this bug alone. `SerialTest.test_deep_mismatch_leaves_second_tree_unchanged` also fails because of this bug alone. The same test in the two parallel classes fails because of Bug 1 and Bug 2, so it needs both fixes.
- **Fix:**

```diff
-        if source_child is None:
+        if source_child is None and target_child is None:
             continue
-        if target_child is None:
+        if source_child is None or target_child is None:
             raise ValueError("the trees must have the same shape")
```

- **Why an LLM makes this mistake:** The first tree drives the walk, so the model thinks only about what each source node needs. A check for a missing partner looks like a full shape check, and the reverse case is easy to forget. `_root_pairs` does check both directions, which makes the helper below it look safe.

**Bug 2:** `write_subtree_sums_parallel`, line 139, writes some subtrees before the other subtrees are checked.

- **What is wrong:** Each pool task checks its own subtree and then writes to it at once. A mismatch in one subtree raises `ValueError`, but other tasks may already have written their sums. The rule says that `root2` stays unchanged after a shape error. The serial function is correct here, because it checks the whole tree before its first write.
- **Minimal input:** With one worker, the code cuts the tree into four subtrees. In the example below, these are the four leaves, and only the last leaf has a mismatch.

```python
def full(value):
    leaves = [TreeNode(value) for _ in range(4)]
    return TreeNode(value, TreeNode(value, *leaves[:2]), TreeNode(value, *leaves[2:]))

root1, root2 = full(1), full(0)
root1.right.right.left = TreeNode(1)
write_subtree_sums_parallel(root1, root2, 1)
```

- **Wrong output:** The call raises `ValueError`, but `root2` is now `[0,0,0,1,1,1,0]` in level order.
- **Right output:** The call raises `ValueError`, and `root2` is still `[0,0,0,0,0,0,0]`.
- **Caught by:** `test_deep_mismatch_leaves_second_tree_unchanged` in `OneWorkerTest` and `ThreeWorkersTest`. It still fails there after Bug 1 is fixed. `ThreeWorkersTest.test_mismatch_in_first_subtree` usually fails because of this bug alone. The outcome of that test depends on timing, because the pool cancels the waiting tasks after the first error.
- **Fix:** Finish all the checks first, and write in a second phase.

```diff
-            list(pool.map(_process_subtree, subtrees))
+            collected = list(pool.map(_collect_pairs, subtrees))
+            list(pool.map(_write_sums, collected))
```

- **Why an LLM makes this mistake:** Giving the serial routine to each worker is the shortest way to add threads. The model checks that the tasks share no nodes, so it sees no data race. It does not notice that "check everything, then write" was a promise about the whole tree, and that the split reduces it to one promise per subtree.

**Bug 3:** `subtree_sums_level_order`, lines 107 and 108, returns the caller's own list when the input has zero or one entry.

- **What is wrong:** The statement asks for a new list. The early return hands back the same object, so a later change to the result also changes the input. A tuple with one entry comes back as a tuple, which breaks the declared return type. Longer inputs are copied, so the behavior depends on the size.
- **Minimal input:** `values = [5]; result = subtree_sums_level_order(values); result[0] = 99`
- **Wrong output:** `values` is now `[99]`.
- **Right output:** `values` is still `[5]`.
- **Second input:** `subtree_sums_level_order((5,))` returns `(5,)`, and the right answer is `[5]`.
- **Caught by:** silent: no existing test catches it. `LevelOrderTest.test_examples` compares the values of the result and the input, but it never checks that they are different objects.
- **Fix:** Delete the special case. The general code already handles both sizes.

```diff
-    if len(values) <= 1:
-        return values
-
     sums = list(values)
```

- **Why an LLM makes this mistake:** A guard for small inputs looks careful, and models often add one by habit. The returned values are correct, so the shared object is easy to miss.
- **Missing test:** Add this method to `LevelOrderTest`.

```python
def test_result_is_always_a_new_list(self):
    for values in ([], [5], [1, 2]):
        with self.subTest(values=values):
            self.assertIsNot(subtree_sums_level_order(values), values)
    self.assertEqual(subtree_sums_level_order((5,)), [5])
```

## Code that looks suspicious but is correct

- `_write_sums` reads child values from the second tree. The list is read backwards, so those children already hold their final sums.
- The stack in `_collect_pairs` visits the right child before the left child. Only the order of parents before children matters.
- The loop that opens the upper nodes may use up the whole tree. In that case `subtrees` is empty, and the calling thread writes every sum. A chain always takes this path.
- `list(pool.map(...))` looks like a wasted list. It waits for the tasks and raises their errors in the calling thread.
- The check for `bool` is needed, because `True` is an `int` in Python and the tests reject it.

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
