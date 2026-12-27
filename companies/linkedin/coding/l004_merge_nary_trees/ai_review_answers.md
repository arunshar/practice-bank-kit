# l004 AI review answers

Do not read this file before you finish the review in `ai_review.md`. Line numbers refer to the original `ai_candidate.py`.

The trees below are written as `key:value -> children`.

**Bug 1:** `merge_trees`, line 110. The result shares nodes with the second input.

- **What is wrong:** A child that exists only in the second tree is attached directly instead of copied. The merged tree then holds the caller's own `Node` objects. The loop also never visits that subtree, so a repeated sibling key or an invalid key inside it is accepted.
- **Minimal input:** Merge `r` with `r -> x:1`, and then set the value of the second tree's `x` to 99.
- **Wrong output:** The merged tree now shows `r -> x:99`.
- **Right output:** The merged tree still shows `r -> x:1`.
- **Second input:** Merge `r` with `r -> a`, where `a` has two children named `x`. The candidate accepts it, and the right result is `ValueError`.
- **Wider effect:** `SharedTree.merge_in` publishes the caller's nodes, so a later edit of the update changes a snapshot that should never change.
- **Caught by:** `test_inputs_unchanged_and_no_shared_nodes` and `test_duplicate_siblings_are_rejected_everywhere`.
- **Fix:**

```diff
-        out.children.extend(b_children.values())
+        for b_child in b_children.values():
+            merged = join(b_child, None)
+            out.children.append(merged)
+            stack.append((b_child, None, merged))
```

- **Why an LLM makes this mistake:** The statement says that an unmatched child joins "with everything below it unchanged", and attaching the subtree is the shortest code for that sentence. The keys and values look right when printed, so the shared ownership is easy to miss.

**Bug 2:** `_tree_from_records`, line 147. A cycle that is cut off from the root is accepted.

- **What is wrong:** The code counts nodes that have a parent. Every node on a cycle has a parent, so the count is correct even when the root cannot reach the cycle. The records on the cycle then disappear from the output.
- **Minimal input:** Call `merge_records("1\nr 0\n3\nr 0\na 1 b\nb 1 a")`.
- **Wrong output:** The function returns `"1\nr 0"`.
- **Right output:** The function raises `ValueError`.
- **Caught by:** `test_bad_text`, in the subtest for a cycle away from the root.
- **Fix:**

```diff
-    if len(has_parent) != len(nodes) - 1:
+    if sum(1 for _ in _preorder(root)) != len(nodes):
```

- **Why an LLM makes this mistake:** "A tree with n nodes has n - 1 edges" is a familiar fact, and it is used here without its second condition. The graph must also be connected. The check does reject a single unreachable record, so a quick test makes it look complete.

**Bug 3:** `_preorder`, lines 156 and 159. The traversal takes quadratic time on a wide tree.

- **What is wrong:** Each step unpacks the whole pending list into `rest` and then builds a new list from it. A root with n - 1 leaf children costs O(n^2) list copying. `merge_records` and `serialize_tree` both use this traversal. The output is correct, but the merge stops being linear apart from the sibling sort.
- **Minimal input:** Merge a root with 99,999 leaf children (n = 100,000, the stated limit) with a single root node through `merge_records`.
- **Wrong output:** The text is right, but one measured run took about 30 seconds. The time grew about four times for each doubling of n: 1.8 s at 25,000 nodes, 7.5 s at 50,000 and 29.7 s at 100,000.
- **Right output:** The same text took about 0.25 seconds after the fix on the same machine.
- **Caught by:** silent: no existing test catches it. The suite has a wide tree for `merge_trees`, which does not call `_preorder`. The large text and serializer tests use a chain, where the pending list holds at most one node.
- **Fix:**

```diff
     while pending:
-        node, *rest = pending
+        node = pending.pop()
         yield node
         children = sorted(node.children, key=lambda child: child.key) if by_key else node.children
-        pending = [*children, *rest]
+        pending.extend(reversed(children))
```

- **Why an LLM makes this mistake:** Star unpacking is short and reads like the definition of preorder. The cost of the copy does not appear in the code as a loop, and small examples run instantly.
- **Test that catches it:** Add this method to `RecordTests`. The limit of 5 seconds leaves a wide margin on both sides. On the buggy code the test takes about half a minute or longer to fail.

```python
    def test_wide_records_finish_quickly(self):
        size = 100_000
        keys = [f"k{i:06d}" for i in range(size - 1)]
        rows = [" ".join(["r", str(size - 1), *keys]), *[f"{key} 0" for key in keys]]
        block = "\n".join([str(size), *rows])
        started = time.perf_counter()
        self.assertEqual(merge_records(block + "\n1\nr 0"), block)
        self.assertLess(time.perf_counter() - started, 5.0)
```

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the right line and the broken rule.
- Give 1 point for a concrete failing input with the expected output. For Bug 3, a timing at two sizes or a clear cost argument counts.
- Give 1 point for a correct fix that keeps the other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 5 to 7 | This is a solid review. You probably fixed the failing tests and missed part of the silent bug. |
| 0 to 4 | Practice again. Read the constraints and assumptions line by line against the code. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input.
