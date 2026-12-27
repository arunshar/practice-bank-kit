# t006 AI review answers

The candidate has three planted bugs. The existing tests catch the first two, and the third is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_common_prefix_length`, line 41. It appears in the output of `fibonacci_tree_directions`.

- **What is wrong:** The function counts every position where the two routes agree. A shared prefix must stop at the first position where they differ. Two lists of turns can split and later hold the same word at the same position, and that later match is counted by mistake. The label functions use the same helper and stay correct, because two routes that have split never hold the same label again.
- **Minimal input:** `fibonacci_tree_directions(4, 3, 7)`. The turns are `["Left", "Left"]` and `["Right", "Left"]`. They share no prefix, but the second positions match.
- **Wrong output:** `["Up", "Left"]`
- **Right output:** `["Up", "Up", "Right", "Left"]`
- **Caught by:** `test_variant_examples`, `test_all_pairs_in_small_trees`, `test_random_pairs_in_larger_trees` and `test_random_labels_at_order_45`.
- **Fix:**

```diff
-    return sum(a == b for a, b in zip(first, second))
+    length = 0
+    for a, b in zip(first, second):
+        if a != b:
+            break
+        length += 1
+    return length
```

- **Why an LLM makes this mistake:** The one-line sum looks clean, and it is correct for unique labels. The model writes the helper for the base problem and then reuses it for turns, where values repeat. It does not check again whether the helper's hidden condition still holds.

**Bug 2:** `_level_order_route`, line 124.

- **What is wrong:** `index` is a position that starts at 0, and `in_left` is a count. The left subtree therefore owns the positions from 0 to `in_left - 1`. The comparison `<=` also sends position `in_left` to the left, but that position is the first node of the right subtree on the target level.
- **Minimal input:** `fibonacci_tree_path_level_order(3, 1, 3)`. Node 3 is the right child of the root.
- **Wrong output:** `[1, 2]`, which does not even end at label 3.
- **Right output:** `[1, 3]`
- **Caught by:** `test_variant_examples`, `test_all_pairs_in_small_trees` and `test_random_pairs_in_larger_trees`.
- **Fix:**

```diff
-        if index <= in_left:
+        if index < in_left:
```

- **Why an LLM makes this mistake:** The preorder and postorder walks compare a label with the last label on the left, so `<=` is right there. The model copies that pattern into a walk that uses positions starting at 0.

**Bug 3:** `multiway_fibonacci_tree_path`, line 219.

- **What is wrong:** The function checks only the range of the two labels. Assumption 1 in question.md says that any argument that is not a plain integer raises `ValueError`, and that `True` and `False` count as not plain integers. The binary functions follow this rule through `_validated_sizes`, but this variant does not.
- **Minimal input:** `multiway_fibonacci_tree_path(4, 3, True, 8)`
- **Wrong output:** `[1, 8]`
- **Right output:** `ValueError`
- **More inputs:** A start of `2.0` returns `[2, 1, 8]`. A start of `2.5` raises `IndexError`, and a start of `"2"` or `None` raises `TypeError`. All four must raise `ValueError`.
- **Caught by:** silent: no existing test catches it. `test_bad_multiway_arguments` passes only plain integers as labels.
- **Fix:**

```diff
     for name, label in (("start", start), ("end", end)):
-        if not 1 <= label <= sizes[k]:
+        _require_int(name, label, 1)
+        if label > sizes[k]:
             raise ValueError(f"{name} must be between 1 and {sizes[k]}, got {label}")
```

- **Why an LLM makes this mistake:** This variant needs its own size table, so it cannot call the shared validator. The model writes a new check that looks complete, because it covers both ends of the range, and it drops the type rule.
- **Test that catches it:** Add this method to `ValidationTests` in `test_solution.py`.

```python
def test_multiway_rejects_labels_that_are_not_plain_integers(self):
    for bad in (2.0, 2.5, "2", None, True):
        with self.subTest(bad=bad):
            with self.assertRaises(ValueError):
                multiway_fibonacci_tree_path(4, 3, bad, 8)
            with self.assertRaises(ValueError):
                multiway_fibonacci_tree_path(4, 3, 8, bad)
```

**Scoring:** Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the right line and saying why it is wrong.
- Give 1 point for a failing input with both the wrong and the right result.
- Give 1 point for a small fix that passes the tests and breaks nothing else.

| Points | Reading |
|---|---|
| 8 to 9 | You found all three bugs, including the silent one, and you proved them. This is a strong result. |
| 5 to 7 | You found the bugs that the tests show. Next time, compare each variant with the list of assumptions. |
| 0 to 4 | Practice again. Start from one failing test, shrink its input by hand, and trace the code on it. |

Take away 1 point for each reported bug that is not real. For bug 1, a strong answer also explains why the label paths still come out right.
