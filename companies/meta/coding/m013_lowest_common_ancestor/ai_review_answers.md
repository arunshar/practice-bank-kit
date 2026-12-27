# m013 AI review answers

Read this file only after you finish the review card. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_lca_from_root`, lines 71 to 81. The code never checks that the targets were found, and this gives a wrong answer when both arguments are the same missing node.

- **What is wrong:** The set `ancestors` always contains `p`, even when the search never reached `p`. If `q` is that same node, the climb stops at once and returns it. Two different targets are safe, because a missing one has no parent entry and the climb ends at `None`. The error reaches `lca_or_none`, `lca_nary` and `lowest_common_ancestor`.
- **Minimal input:** Let `x = TreeNode(9)` be a node outside the tree. `lca_or_none(TreeNode(1), x, x)` returns `x`. The right output is `None`. `lowest_common_ancestor(TreeNode(1), x, x)` also returns `x`, and it should raise `ValueError`.
- **Caught by:** `MissingTargetTests.test_one_or_both_missing` catches it with the pair `(stranger, stranger)`.
- **Fix:** Check both targets after the search ends.

```diff
+    if id(p) not in parent or id(q) not in parent:
+        return None
+
     # Collect p and everything above it, then climb from q.
```

- **Why an LLM makes this mistake:** The `.get` calls return `None` for an unknown node, so the missing case seems to handle itself. The model checks one missing target and two different missing targets, and it does not combine "missing" with "equal".

**Bug 2:** `lca_search_tree`, lines 134 to 136. The code returns early when the split node is a target, and it does not check that the other target is in the tree.

- **What is wrong:** The walk down uses only values. When it stops at `p`, that proves `p` is in the tree, but it proves nothing about `q`. The early return skips the check on lines 137 to 139, so a missing target gets a normal answer.
- **Minimal input:** Let `root = TreeNode(7)`. `lca_search_tree(root, root, TreeNode(5))` returns `root`. The right output is a `ValueError`, because no node with value 5 is in the tree.
- **Caught by:** silent: no existing test catches it. `SearchTreeTests.test_missing_target_is_rejected` pairs each missing node only with node 2 or with itself. In those cases the split node is never a target.
- **Fix:** Delete the early return. The check below it already accepts a target at the split node.

```diff
-    # A node is an ancestor of itself, so a target at the split is the answer.
-    if node is p or node is q:
-        return node
     if (node is None or not _reachable_by_value(node, p)
```

- **Why an LLM makes this mistake:** The shortcut is correct in the common version of the problem, where both targets are guaranteed. The model adds the familiar rule "a node is an ancestor of itself" and does not notice that the return skips a check that this version needs.

This test method catches Bug 2. Add it to `SearchTreeTests`.

```python
    def test_missing_target_below_the_other_target_is_rejected(self):
        root, nodes = tree_from_levels(SAMPLE)
        for present, value in ((7, 5), (4, 5), (10, 99)):
            stranger = TreeNode(value)
            for p, q in ((nodes[present], stranger), (stranger, nodes[present])):
                with self.subTest(present=present, missing=value):
                    with self.assertRaises(ValueError):
                        lca_search_tree(root, p, q)
```

**Bug 3:** `lca_with_parents`, lines 147 to 150. The loop stops one node too early, so the root is never in the set of ancestors.

- **What is wrong:** The loop runs while `node.parent is not None`. The root has no parent, so the loop ends before it adds the root. Every pair whose answer is the root gets `None`, which wrongly says that the nodes are in different trees.
- **Minimal input:** Let `r = ParentNode(1)`. `lca_with_parents(r, r)` returns `None`. The right output is `r`. Two children of `r` also give `None`, and the right output is again `r`.
- **Caught by:** `ParentLinkTests.test_random_against_brute_force` catches it. `DeepTreeTests.test_parent_chain` does not, because its answer is not the root.
- **Fix:** Loop until the node itself is `None`.

```diff
-    node = p
-    while node.parent is not None:
+    node: Optional[ParentNode] = p
+    while node is not None:
         ancestors.add(id(node))
         node = node.parent
```

- **Why an LLM makes this mistake:** The condition `node.parent is not None` is the usual way to climb to a root, and it is right when only the root is wanted. Here the loop body must also run for the root. The error looks harmless because `None` is a legal result of this function.

**Not bugs:** The general search stores a parent entry for every node it has seen, so it uses $O(n)$ extra space where the reference uses $O(h)$. The parent-link version stores a set where the reference uses two pointers. The statement sets no space limit, so these are fair comments about trade-offs. The recursion in `lowest_common_ancestor_shallow` is also allowed, because the statement limits that function to 500 levels.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- **One point for finding it:** The candidate names the function and explains the cause.
- **One point for proving it:** The candidate gives a concrete input with the wrong and right outputs.
- **One point for fixing it:** The fix is correct, and the candidate names or writes a test that covers it.

A score of 8 or 9 is strong, and it requires finding Bug 2 without help. A score of 5 to 7 is a pass with gaps. A score of 4 or less means that you should repeat the card on another day. Subtract one point for each correct piece of code that the candidate reports as a bug and does not withdraw after testing.
