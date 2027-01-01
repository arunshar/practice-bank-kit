# p012 AI review answer key

Do not read this file before you finish the review. The candidate has 3 planted bugs, and the tests catch each of them. Two bugs give wrong results. The third one returns the right count and breaks the space rule.

`count_nodes` is correct, and so is the left walk in `count_chain_or_ring`. The messaging part (`Message`, `NetworkNode` and `ChainNetwork`) is also correct. Reporting a bug in any of these places is a false alarm.

**Bug 1:** `count_chain_or_ring`, lines 64 to 67. The code returns when it reaches the start node, before it checks that the closing link is returned.

- **What is wrong:** The statement says that the function must raise `ValueError` when it follows a link that the neighbor does not return. The link that closes the ring is also a followed link. The candidate checks every link on the right walk except that one, so it reports a damaged ring as a good one.
- **Minimal input:** Use one node whose right link is itself and whose left link is null. In code, this is `n = Node(); n.right = n; count_chain_or_ring(n)`.
- **Wrong output:** The candidate returns `1`.
- **Right output:** The function raises `ValueError`.
- **Caught by:** `CountChainOrRingTest.test_ring_with_one_broken_closing_link` and `CountChainOrRingTest.test_all_small_inputs_against_brute_force` catch it.
- **Fix:** Check the link first, and then test for the full lap.

```diff
         neighbor = node.right
-        if neighbor is start:
-            return total
         if neighbor.left is not node:
             raise ValueError("inconsistent link between a node and its right neighbor")
+        if neighbor is start:
+            return total
         total += 1
```

- **Why an LLM makes this mistake:** The usual pattern for walking a ring puts the stop test at the top of the loop. The model adds the new link check below that pattern, and each line looks right alone. Only the order is wrong.

**Bug 2:** `_validate_id`, line 84. The type check accepts `True` and `False` as node IDs.

- **What is wrong:** The statement says that booleans are not accepted as IDs. In Python, `bool` is a subclass of `int`, so `isinstance(True, int)` is true. The value `True` then passes the range check and acts as the ID 1.
- **Minimal input:** `count_nodes_from_arrays([-1, 0], [1, -1], True)` shows it for the start. `count_nodes_from_arrays([-1, 0], [True, -1], 0)` shows it for a link.
- **Wrong output:** The candidate returns `2` for both calls.
- **Right output:** Both calls raise `ValueError`.
- **Caught by:** `CountNodesFromArraysTest.test_bad_start`, `test_bad_link` and `test_bad_type_in_a_returned_link` in the same class catch it.
- **Fix:** Reject booleans before the integer check.

```diff
-    if not isinstance(node_id, int):
+    if isinstance(node_id, bool) or not isinstance(node_id, int):
         raise ValueError(f"node ID must be an integer, got {node_id!r}")
```

- **Why an LLM makes this mistake:** `isinstance(x, int)` is the most common integer check in Python code. The rule about booleans is one short line at the end of the assumptions, and a model can easily drop it.

**Bug 3:** `_walk`, lines 93, 101 and 106. The function stores every visited ID in a set, so the array form uses O(n) extra space.

- **What is wrong:** The statement allows only O(1) extra space, not counting the input. The module docstring claims O(1), and the code does not deliver it. Every returned count is still correct, so a test that looks only at outputs cannot see the problem. The test has to measure memory.
- **Minimal input:** Any chain with a neighbor shows the growth when you read the code. For `count_nodes_from_arrays([-1, 0, 1], [1, 2, -1], 0)`, the right walk ends with the set `{0, 1, 2}`. A measurement needs a long chain, so use 200000 nodes in order and start at node 100000.
- **Wrong output:** The count is `200000`, which is right, but the peak extra memory was 6291800 bytes in one run of the test below. The exact figure depends on the Python version.
- **Right output:** The count is `200000`, and the peak extra memory stays under 50000 bytes.
- **Caught by:** Only `CountNodesFromArraysTest.test_array_form_uses_constant_extra_space` catches it. `CountNodesTest.test_largest_size_and_extra_space` measures memory only for `count_nodes` and `count_chain_or_ring`.
- **Fix:** Compare with the start node only. The link check already rules out every other loop. If the walk came back to a visited node other than the start, that node would need two different nodes as its back link, and the check would fail.

```diff
-    visited = {start}
     count = 0
     node = start
@@
-        if neighbor in visited:
+        if neighbor == start:
             raise ValueError("the nodes form a ring")
@@
-        visited.add(neighbor)
         count += 1
```

- **Why an LLM makes this mistake:** A visited set is the standard answer to "detect a cycle", and it is safe for any graph. The model uses it by habit and then copies the O(1) claim from the prompt into the docstring.

This is the test that catches it.

```python
    def test_array_form_uses_constant_extra_space(self):
        size = 200_000
        left = list(range(-1, size - 1))
        right = list(range(1, size)) + [-1]
        tracemalloc.start()
        try:
            total = count_nodes_from_arrays(left, right, size // 2)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(total, size)
        self.assertLess(peak, 50_000)
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for proving it with a concrete input and the expected result. For Bug 3, a memory measurement or a clear argument about the size of the set counts as proof.
- Give 1 point for a correct, small fix that keeps the other tests green.
- Take away 1 point for each false alarm that the candidate defends as a real bug.

A score of 8 or 9 is strong, above all when you found Bug 3 by reading and before you ran the tests. A score of 5 to 7 is a pass. A score below 5 means that you should repeat the card after a few days.
