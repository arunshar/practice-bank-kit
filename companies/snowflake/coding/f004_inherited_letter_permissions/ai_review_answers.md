# f004 AI review answers

This is the answer key for `ai_candidate.py`. Finish the review before you read it. The line numbers refer to the original file.

The unchanged candidate passes 26 of the 28 tests. The two failing tests come from Bugs 1 and 2, and Bug 3 is silent.

## The bugs

**Bug 1:** `effective_letters_final_state`, line 55, lets allow win when one node both allows and disallows a letter.

- **What is wrong:** The code removes the disallowed letters from the inherited set and adds the node's own allowed letters afterwards. The question gives the opposite order. A node adds its own letters first and then removes what it disallows, so disallow wins a tie in every variant.
- **Minimal input:** `effective_letters_final_state([["a", "b"]], [["a"]], [])`
- **Wrong output:** `[["a", "b"]]`
- **Right output:** `[["b"]]`
- **Caught by:** `EdgeCases.test_same_node_allows_and_disallows` and `Randomized.test_against_brute_force`
- **Fix:**

```diff
-        final[node] = (inherited & ~denied[node]) | allowed[node]
+        final[node] = (inherited | allowed[node]) & ~denied[node]
```

- **Why an LLM makes this mistake:** This variant lets a descendant bring a letter back, so "take the inherited set, apply the denials, then add the grants" sounds natural. The examples in the question do not expose the error, because no node in them allows and disallows the same letter.

**Bug 2:** `_topological_order`, lines 109 to 112, counts a repeated edge once and later subtracts it twice.

- **What is wrong:** `parents` holds sets, so a repeated edge adds one parent and `pending` counts it once. `children` holds lists, so the same edge appears there twice and lowers `pending` twice. The child can then enter the queue before another parent is finished, and it misses what that parent inherits from its own ancestors. In the final-state variant it misses everything from that parent. The length check does not notice, because every node still enters the order once. All four public functions use this helper.
- **Minimal input:** `effective_letters([["b"], [], [], []], [[], [], [], ["b"]], [[0, 1], [0, 1], [2, 1], [3, 2]])`
- **Wrong output:** `[["b"], ["b"], [], []]`. Node 1 keeps a letter that its ancestor, node 3, disallows.
- **Right output:** `[["b"], [], [], []]`
- **Second symptom:** The same error can hide a cycle. `effective_letters([["a"], [], ["b"]], [[], [], []], [[0, 1], [0, 1], [2, 1], [1, 2]])` must raise `ValueError`, because nodes 1 and 2 form a cycle. The candidate returns `[["a"], ["a", "b"], ["a", "b"]]`. No existing test covers this case. Count it as part of Bug 2, because the same fix removes it.
- **Caught by:** `Randomized.test_against_brute_force`. `EdgeCases.test_repeated_edges_and_letters` misses it, because its child has only one distinct parent.
- **Fix:** Store each distinct edge once in both structures.

```diff
-        parents[child].add(parent)
-        children[parent].append(child)
+        if parent not in parents[child]:
+            parents[child].add(parent)
+            children[parent].append(child)
```

- **Why an LLM makes this mistake:** A set for the parents looks like a careful way to handle repeated edges, and a list for the children is the usual form in Kahn's algorithm. Each choice is fine alone. The error appears only when the two structures are compared.

This short test shows Bug 2 without random input. Add it to `EdgeCases`.

```python
def test_repeated_edge_does_not_release_a_child_early(self):
    edges = [[0, 1], [0, 1], [2, 1], [3, 2]]
    self.assertEqual(
        effective_letters([["b"], [], [], []], [[], [], [], ["b"]], edges),
        [["b"], [], [], []],
    )
```

**Bug 3:** `_to_letters`, line 92, returns the same list object for every node that has the same letters.

- **What is wrong:** The `decoded` dictionary saves work by decoding each distinct mask once, but the result then holds several references to one mutable list. The question asks for one list per node. If the caller changes the list of one node, the answers of other nodes change too. In access-control code, a letter added for one node would silently appear at others.
- **Minimal input:** Run `result = effective_letters([["a"], []], [[], []], [[0, 1]])`, then `result[0].append("z")`, and then read `result`.
- **Wrong output:** `[["a", "z"], ["a", "z"]]`
- **Right output:** `[["a", "z"], ["a"]]`
- **Caught by:** silent: no existing test catches it. The tests compare the returned values and never change a returned list.
- **Fix:** Keep the cache and copy the list for each node.

```diff
-    return [decoded[mask] for mask in masks]
+    return [list(decoded[mask]) for mask in masks]
```

- **Why an LLM makes this mistake:** Many nodes share a mask, so a cache looks like a free speedup. Caching is safe for immutable values, and the model applies the same pattern to lists. The printed output looks correct.

This test catches Bug 3. Add it to `EdgeCases` in `test_solution.py`.

```python
def test_each_node_gets_its_own_list(self):
    for rule in RULES:
        with self.subTest(rule=rule.__name__):
            result = rule([["a"], []], [[], []], [[0, 1]])
            result[0].append("z")
            self.assertEqual(result[1], ["a"])
```

## Code that looks suspicious but is correct

- `inherited_privileges` passes `[()] * len(privileges)`, which repeats one object. This is safe, because a tuple cannot change and the code only reads it.
- `effective_letters` changes `allowed` and `denied` in place while it loops. This is safe, because the lists are fresh and every parent is meant to be finished before its child.
- `effective_letters_local_disallow` never passes `denied` down. That is the rule of this variant.
- `type(node) is not int` looks too strict, but it rejects `True`, which `isinstance` would accept as an integer.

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
