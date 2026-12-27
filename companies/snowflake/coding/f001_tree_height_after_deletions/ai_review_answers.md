# f001 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 24 of the 34 tests. The ten failing tests come from Bugs 1 and 2, and Bug 3 is silent.

## The bugs

**Bug 1:** `min_deletion_set`, lines 200 to 202, ignores the level that a kept root uses.

- **What is wrong:** With `keep_root=True`, the root survives and takes one level of the limit. Each subtree below it may then use only `budget - 1` levels. The code compares with the full budget and only removes the root from the answer, so the returned set can be too small to meet the limit. `min_deletions` returns the size of this set, so it is wrong too.
- **Minimal input:** `min_deletion_set({1: None, 2: 1, 3: 1}, 1, keep_root=True)`
- **Wrong output:** `set()`, which leaves a height of 2.
- **Right output:** `{2, 3}`
- **Caught by:** `SourceExamples.test_deletion_set_examples`, `SourceExamples.test_edge_limit_zero_keeps_all_but_the_inner_nodes` and `MinimumDeletions.test_labels_that_are_falsy_or_not_ascii` fail because of this bug alone. It also breaks three tests that Bug 2 breaks: `MinimumDeletions.test_every_small_tree_against_brute_force`, `Randomized.test_deletions_against_brute_force` and `Randomized.test_set_and_totals_agree_on_larger_trees`.
- **Fix:**

```diff
-    too_tall = {node for node in tree.order if tree.levels[node] > budget}
+    allowed = budget - 1 if keep_root else budget
+    too_tall = {node for node in tree.order if tree.levels[node] > allowed}
```

- **Why an LLM makes this mistake:** The flag reads like a filter on the answer, so the model solves the version without the flag and then removes the root. It does not ask how the kept root changes the budget of the nodes below it.

**Bug 2:** `_deletion_prices`, line 215, uses a base price that is too small to make the number of deletions come first.

- **What is wrong:** The price of a node is `base - depth`, and a smaller total price should always mean fewer deletions. That holds only if `base` is larger than any possible depth sum. The code uses one more than the largest single depth, so several deep nodes can cost as little as one shallow node. `deepest_min_deletion_set` can then return a set that is not smallest. `deepest_min_deletion_totals` also splits the total price into a size and a depth sum with `base`, and that split fails when the depth sum reaches `base`.
- **Minimal input:** `deepest_min_deletion_set({0: None, 1: 0, 2: 0}, 1)`
- **Wrong output:** `{1, 2}`. Here `base` is 2, so the root costs 2 and the two leaves together also cost 2.
- **Right output:** `{0}`
- **Second input:** `deepest_min_deletion_totals({0: None, 1: 0, 2: 0}, 0)` returns `(2, 0)`, and the right answer is `(3, 2)`.
- **Caught by:** `MinimumDeletions.test_depth_preference`, `MinimumDeletions.test_size_beats_depth_on_a_broom`, `MinimumDeletions.test_limit_zero_in_nodes_deletes_everything` and `DeepTrees.test_long_chain` fail because of this bug alone. It also breaks the three shared tests listed under Bug 1.
- **Fix:**

```diff
-    base = 1 + max(tree.depth.values())
+    base = 1 + sum(tree.depth.values())
```

- **Why an LLM makes this mistake:** Packing two goals into one number is a familiar trick, and "one more than the maximum" is the familiar constant. That constant is right when one depth is compared with another. Here whole sets are compared, so the bound must cover a sum of depths.

**Bug 3:** `remaining_height`, lines 158 to 163, reads `deleted` twice, so it loses the labels when `deleted` is a generator.

- **What is wrong:** The signature accepts any `Iterable`. A generator or another iterator can be read only once. The validation loop uses it up, and `set(deleted)` is then empty. The function treats every node as a survivor and raises no error.
- **Minimal input:** `remaining_height({1: None, 2: 1}, (node for node in [2]))`
- **Wrong output:** `2`
- **Right output:** `1`, which is also what the code returns for the list `[2]`.
- **Caught by:** silent: no existing test catches it. The tests pass sets, lists, a dict and a range, and all of these can be read many times.
- **Fix:**

```diff
-    for label in deleted:
+    removed = set(deleted)
+    for label in removed:
         if label not in parent:
             raise ValueError(f"deleted node {label!r} is not in the tree")
         if keep_root and parent[label] is None:
             raise ValueError("the root cannot be deleted")
-    removed = set(deleted)
```

- **Why an LLM makes this mistake:** "Validate the argument, then convert it" is a common order of steps. The model writes `Iterable` as a flexible type hint, but it pictures a list or a set while it writes the body.
- **Missing test:** Add this method to `BaseHeight`.

```python
def test_deleted_can_be_a_generator(self):
    self.assertEqual(remaining_height({1: None, 2: 1}, (node for node in [2])), 1)
    self.assertEqual(remaining_height(FIRST, iter([2, 3, 6])), 2)
```

## Code that looks suspicious but is correct

- `_analyze` appends to `order` while a loop reads it. This is a normal way to write a breadth-first walk over a Python list.
- Each table row in `deepest_min_deletion_set` stops at `levels[node]`. A larger budget costs nothing, so a parent may skip the missing entries.
- `-(-cheapest // base)` is division that rounds up. It gives the right size once `base` is larger than the sum of all depths.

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
