# i007 AI review answers

The candidate has 3 planted bugs. Existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `compact_survivors`, line 122, translates a parent before the table is complete.

- **What is wrong:** The loop numbers each survivor and translates its parent in the same pass. When a parent sits after its child, `old_to_new[p]` still holds `-1`. The child then looks like a deleted slot. `compact_forest`, `delete_subtree` and `compact_with_payload` call this function, so they return the same wrong links.
- **Minimal input:** `compact_survivors([1, 1])` returns `[-1, 1]`. The right output is `[1, 1]`.
- **Caught by:** `Compaction.test_parent_after_child`, `Adversarial.test_last_index_is_the_root_of_everything`, `Adversarial.test_deep_chain_compaction` and `Randomized.test_against_brute_force`.
- **Fix:** Number all survivors first, and translate in a second pass.

```diff
-    survivors: list[int] = []
+    next_index = 0
     for old, p in enumerate(marked):
-        if p == DELETED:
-            continue
-        old_to_new[old] = len(survivors)
-        survivors.append(old_to_new[p])
-    return survivors
+        if p != DELETED:
+            old_to_new[old] = next_index
+            next_index += 1
+    return [old_to_new[p] for p in marked if p != DELETED]
```

- **Why an LLM makes this mistake:** One pass looks cleaner than two, and the prompt's main example stores every parent before its children. The code gives the right answer on that example, so nothing prompts a second look.

**Bug 2:** `mark_subtree_ordered`, line 99, starts the scan at the target and skips the order check for earlier nodes.

- **What is wrong:** The loop runs over `range(target, len(parent))`. In a valid ordered forest no descendant comes before the target, so the shortcut looks safe. The docstring also promises a `ValueError` when any live node has a parent with a larger index, and the loop never checks the nodes before the target. A child stored before the target then survives with a deleted parent.
- **Minimal input:** `mark_subtree_ordered([1, 1], 1)` returns `[1, -1]`. The right result is a `ValueError`, because node 0 comes before its parent 1.
- **Caught by:** `Ordered.test_order_violation`. No other existing test catches it.
- **Fix:** Scan the whole array.

```diff
-    for i in range(target, len(parent)):
-        p = parent[i]
+    for i, p in enumerate(parent):
```

- **Why an LLM makes this mistake:** It optimizes from the promise that parents come first, and it forgets that the same loop is the only place that checks the promise.

**Bug 3:** `mark_subtrees`, lines 80 to 86, walks overlapping subtrees again for every target.

- **What is wrong:** Each target starts a new traversal, and the traversal never stops at a node that is already deleted. The output is right, but the time is $O(nk)$ for $k$ targets that overlap. The module docstring promises time linear in the array length plus the number of targets.
- **Minimal input:** `mark_subtrees([0, 0, 1], [0, 1, 2])` returns the right list `[-1, -1, -1]`, but it pops 3 + 2 + 1 = 6 nodes to delete 3. On a chain of $n$ nodes with every node as a target, it pops $n(n+1)/2$ nodes. That is about $5 \times 10^9$ pops for $n = 10^5$. The right code pops each target once and each child once, which is at most $2n$ pops here.
- **Caught by:** silent: no existing test catches it. The existing tests check overlapping targets only on small forests, and they compare only the output.
- **Fix:** Skip a node that is already deleted.

```diff
             node = stack.pop()
+            if result[node] == DELETED:
+                continue
             result[node] = DELETED
             stack.extend(children[node])
```

- **Why an LLM makes this mistake:** It takes the correct loop for one target and wraps it in a loop over targets. Marking a node twice does no harm to the output, so the repeated work is easy to miss.
- **Test that catches it:** Add this method to `ManyTargets`, and add `import time` at the top of the test file. It compares two runs on the same machine, so it does not depend on the machine's speed.

```python
def test_overlapping_targets_stay_linear(self):
    n = 8_000
    chain = [max(i - 1, 0) for i in range(n)]

    def best_time(targets):
        best = float("inf")
        for _ in range(3):
            start = time.perf_counter()
            result = mark_subtrees(chain, targets)
            best = min(best, time.perf_counter() - start)
            self.assertEqual(result, [-1] * n)
        return best

    one_target = best_time([0])
    all_targets = best_time(range(n))
    self.assertLess(all_targets, 50 * one_target)
```

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for finding the bug and naming the function and the cause.
- Give 1 point for proof. Bugs 1 and 2 need a failing input with the wrong and the right result. Bug 3 needs an input family and a step count or a timing.
- Give 1 point for a small, correct fix together with the missing test or the existing test that covers it.

A score of 8 or 9 is strong, 6 or 7 is a pass, and 5 or less means the card needs another attempt. Finding only the two bugs that the tests report gives at most 6 points. Take off 1 point for each reported "bug" that is not one, such as the missing cycle check in `compact_in_place`, which question.md allows.
