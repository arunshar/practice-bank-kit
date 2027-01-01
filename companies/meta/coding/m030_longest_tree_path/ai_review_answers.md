# m030 AI review answers

The candidate has three planted bugs, and the tests catch all three. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `longest_path_binary`, lines 42, 43 and 45. The height table uses the node value as its key.

- **What is wrong:** Node values may repeat, so two nodes with the same value share one entry. The node that is processed later overwrites the height of the earlier one, and a parent can then read the height of the wrong node.
- **Minimal input:** The level-order tree `[1, 1, 1, null, null, null, 1]`. The root has a leaf on the left, and it has a chain of two nodes on the right.
- **Wrong output:** 2
- **Right output:** 3
- **Second input:** The tree `[7, 7, 7, 7, 7]` gives 4, and the right output is 3. The error can therefore go in either direction.
- **Caught by:** `test_repeated_values`, `test_best_path_deep_below_a_long_stem` and `BinaryTreeTests.test_random_against_brute_force`.
- **Fix:** Use the identity of the node as the key. The list `order` keeps every node alive, so no identity is reused during the call.

```diff
-        left = height[node.left.val] if node.left else 0
-        right = height[node.right.val] if node.right else 0
+        left = height[id(node.left)] if node.left else 0
+        right = height[id(node.right)] if node.right else 0
         best = max(best, left + right)
-        height[node.val] = 1 + max(left, right)
+        height[id(node)] = 1 + max(left, right)
```

- **Why an LLM makes this mistake:** Most example trees have distinct values, so a value looks like a name for its node. The recursive form needs no table at all, and the mistake enters when the model rewrites it as a loop.

**Bug 2:** `_breadth_first`, line 98. The code never checks that the search reached every node.

- **What is wrong:** The code rejects self-loops and repeated edges, and then treats any `n - 1` distinct edges as a tree. Those edges can also form a cycle and leave another node disconnected. The three edge functions then answer for the part that holds the start node, and they raise no error.
- **Minimal input:** `longest_path_edges([(0, 1), (1, 2), (2, 0)])`. There are four nodes, and node 3 has no edge.
- **Wrong output:** 2
- **Right output:** `ValueError`
- **Other functions:** On the same edges, `longest_path_nodes` returns `[0, 2]`. With every weight equal to 1, `longest_weighted_path` returns 3. Both must raise `ValueError`.
- **Caught by:** `test_bad_edge_lists`, in the case named "cycle and a lone node", for all three functions.
- **Fix:** One check in the shared search repairs all three functions.

```diff
             if parent[other] == -1:
                 parent[other] = node
                 queue.append(other)
+    if len(order) != len(neighbors):
+        raise ValueError("the edges do not form one tree")
     return order, parent
```

- **Why an LLM makes this mistake:** The model remembers that a tree has `n - 1` edges and forgets that the graph must also be connected. The visible checks for loops and repeats make the validation look complete.

**Bug 3:** `longest_weighted_path`, inner function `best_chain`, lines 160 to 173. The function recurses once per level of the tree.

- **What is wrong:** The constraints allow a chain of $10^5$ nodes. Python's default recursion limit is 1000, so a long chain stops the function with an error. The other five functions use loops and handle a long chain.
- **Failing input:** `longest_weighted_path([(i, i + 1, 1) for i in range(999)])`, which is a chain of 1,000 nodes. This is close to the smallest chain that fails, and the exact size depends on how deep the caller already is.
- **Wrong output:** `RecursionError: maximum recursion depth exceeded`
- **Right output:** 999
- **Caught by:** only `WeightedTests.test_deep_weighted_chain`. `test_large_chain_and_star` calls only the two edge functions without weights, and the other weighted tests use at most 14 nodes.
- **Fix:** The breadth-first order lists parents before children, so read it backward. Raising the recursion limit is a weaker fix, because a deep call can still exhaust the stack in some Python versions.

```diff
     best = 0
-
-    def best_chain(node: int) -> int:
-        """Return the best sum of a chain that starts at node and goes down."""
-        nonlocal best
+    down = [0] * len(neighbors)
+    for node in reversed(order):
         first = second = 0
         for child, weight in children[node]:
-            chain = best_chain(child) + weight
+            chain = down[child] + weight
             if chain > first:
                 first, second = chain, first
             elif chain > second:
                 second = chain
         best = max(best, first + second)
-        return first
-
-    best_chain(order[0])
+        down[node] = first
     return best
```

- **Why an LLM makes this mistake:** The recursive form is the best-known answer to this problem, and it is short and clear. The model used loops where the deep chain was in view, and it fell back to the familiar form in the last variant.
- **The test that catches it:** This is the method in `WeightedTests`. Without it, the suite stays green on this bug.

```python
    def test_deep_weighted_chain(self):
        n = 100_000
        edges = [(i, i + 1, 1) for i in range(n - 1)]
        self.assertEqual(longest_weighted_path(edges), n - 1)
```

**Not a bug:** `longest_path_nary` and `longest_sorted_path_bst` are correct. `longest_path_nodes` uses two breadth-first searches. That method fails when weights are negative, but here every edge counts as 1, so it is correct. Dropping a chain with a negative sum in `longest_weighted_path` is also correct, because a path may stop at any node.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the faulty line.
- Give 1 point for a failing input with the wrong output and the right output.
- Give 1 point for a correct fix that breaks nothing else.

| Points | Meaning |
|---|---|
| 8 to 9 | You found all three bugs by reading, including the recursion, and proved them. This is a strong result. |
| 5 to 7 | You handled the bugs that the tests show. Practice checking every variant against the size limits. |
| 0 to 4 | Work through the failing tests one at a time, and trace the smallest failing input by hand. |

Take away 1 point for each reported problem that is not real and that you could not support with a failing input.
