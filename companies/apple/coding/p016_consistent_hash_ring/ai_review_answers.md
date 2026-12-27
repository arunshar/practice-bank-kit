# p016 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

## The bugs

**Bug 1:** `HashRing.add_node`, lines 54 and 55, changes the ring before all the positions are checked.

- **What is wrong:** The loop hashes one label and appends its point at once. If a later label hashes outside the ring, the call raises `ValueError`, but the earlier points stay in the list. The statement says that an `add_node` call that raises leaves the ring as it was. The leftover points belong to a node that is not in `nodes()`, and the list may no longer be sorted.
- **Minimal input:** Use `ring_size=100`, `points_per_node=2` and the positions `A = 10`, `A#1 = 20`, `N = 50`, `N#1 = 100` and `q = 30`. Create the ring with node A, call `add_node("N")`, catch the `ValueError`, and then call `get_node("q")`.
- **Wrong output:** `get_node("q")` returns `"N"`, although `nodes()` returns `["A"]`. A call to `owned_positions()` raises `KeyError`.
- **Right output:** `get_node("q")` returns `"A"`, and `owned_positions()` returns `{"A": 100}`.
- **Caught by:** `test_failed_add_changes_nothing` catches it.
- **Fix:** Compute every point first, and change the ring only after that. The set also merges two equal points of the same node.

```diff
-        for label in self._labels(node, weight):
-            self._points.append((self._position(label), node))
+        labels = self._labels(node, weight)
+        new_points = {(self._position(label), node) for label in labels}
+        self._points.extend(sorted(new_points))
         self._points.sort()
```

- **Why an LLM makes it:** The name and the weight are checked first in `_labels`, so the method looks safe. The model does not notice that the caller's hash function can also fail in the middle of the loop.

**Bug 2:** `HashRing.get_nodes`, line 90, limits the number of points it visits when it should limit the number of different nodes.

- **What is wrong:** The loop visits only `count` points. When a node has several points and the walk meets the same node twice, the repeat uses up one step. The method then returns too few nodes. With one point per node the result is correct, so the hand examples pass.
- **Minimal input:** Use `ring_size=100`, `points_per_node=2` and the positions `A = 10`, `A#1 = 20`, `B = 40`, `B#1 = 70` and `k = 5`. Create the ring with nodes A and B, and call `get_nodes("k", 2)`.
- **Wrong output:** The call returns `["A"]`.
- **Right output:** The call returns `["A", "B"]`.
- **Caught by:** `test_against_walk` catches it. `test_variant_examples` misses it, because its nodes have one point each.
- **Fix:** Allow one full lap, and stop when enough different nodes are found.

```diff
-        for step in range(min(count, len(self._points))):
+        for step in range(len(self._points)):
             node = self._points[(start + step) % len(self._points)][1]
             if node not in seen:
                 seen.add(node)
                 replicas.append(node)
+                if len(replicas) == count:
+                    break
```

- **Why an LLM makes it:** The model writes the loop for the base ring, where one point means one node. It then adds the `seen` set for the variant and does not revisit the loop limit. The `seen` set makes the code look as if repeats were handled.

**Bug 3:** `HashRing.nodes`, line 79, returns the internal list of the ring.

- **What is wrong:** The caller receives the same list object that the ring uses for its own checks. A caller that changes the result damages the ring. A saved result also changes later, so a comparison of the nodes before and after a change always finds them equal.
- **Minimal input:** Create `ring = HashRing(["a", "b"])`, save `before = ring.nodes()`, and call `ring.add_node("c")`.
- **Wrong output:** `before` is now `["a", "b", "c"]`.
- **Right output:** `before` is still `["a", "b"]`.
- **Second proof:** On a new ring with nodes a and b, call `ring.nodes().clear()` and then `ring.add_node("a")`. The candidate accepts the repeated node. The right result is a `ValueError`.
- **Caught by:** This bug is silent: no existing test catches it. The tests compare each result at once, and they never keep it or change it.
- **Fix:**

```diff
-        return self._nodes
+        return list(self._nodes)
```

- **Why an LLM makes it:** The list is already sorted, so returning it directly looks like a clean saving over `sorted(...)`. The model checks the value that is returned and does not ask who else holds the list.

This test belongs in `AdversarialTests`, and it catches Bug 3:

```python
    def test_nodes_returns_a_copy(self):
        ring = HashRing(["b", "a"])
        before = ring.nodes()
        ring.add_node("c")
        self.assertEqual(before, ["a", "b"])
        ring.nodes().clear()
        self.assertEqual(ring.nodes(), ["a", "b", "c"])
        with self.assertRaises(ValueError):
            ring.add_node("a")
```

## Scoring

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the method and the broken rule.
- Give 1 point for a concrete failing input with the wrong output and the right output.
- Give 1 point for a correct fix that breaks no other test.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It includes the silent bug, which the tests do not show. |
| 5 to 7 | This is a solid review. The usual gap is the silent bug or a missing proof. |
| 0 to 4 | Practice again. Compare each method with its rule before you run the tests. |

Take away 1 point for each correct piece of code that you report as a bug without a failing input. Someone who only follows the failing tests can score at most 6.
