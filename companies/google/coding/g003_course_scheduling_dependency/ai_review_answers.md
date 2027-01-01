# g003 AI review answers

The candidate has three planted bugs, and each one makes at least one existing test fail. Bugs 1 and 2 give wrong answers. Bug 3 gives right answers too slowly, so only the test that counts work can see it. Line numbers refer to the original `ai_candidate.py`. The four merge functions in Part 3 have no planted bug.

**Bug 1:** `find_order_levels`, line 104 (the final `return levels`).

The function drops the cycle check. It peels off zero in-degree layers until none are left and returns whatever it collected. When a cycle blocks some courses, the courses outside the cycle still come back as a partial grouping. The docstring and `question.md` both say the answer must be `[]` when a cycle exists.

- Minimal input: `find_order_levels(2, [(1, 1)])`.
- Wrong output: `[[0]]`.
- Right output: `[]`, because course 1 is its own prerequisite.
- A second input: `find_order_levels(3, [(1, 0), (2, 2)])` returns `[[0], [1]]` and should return `[]`.
- Caught by: `TestLevels.test_random_against_brute`. The existing test `test_cycle_and_empty` does not catch it, because its cycle `[(0, 1), (1, 0)]` has no zero in-degree node, so the result is `[]` by accident.

Fix:

```diff
         layer = nxt
-    return levels
+    if sum(map(len, levels)) != n:
+        return []
+    return levels
```

Why an LLM makes this mistake: the layered version is usually written as a rewrite of plain Kahn's algorithm, and the `len(order) == n` check lives at the end of that other function. When the model switches to a layer loop, the counter disappears and the final check goes with it. The model also tends to test cycles with a pure two-node cycle, which hides the bug.

**Bug 2:** `unusable_nodes`, line 113 (`adj, _ = _build(n, _prereq_edges(edges))`).

The function reuses the Part 1 helper `_prereq_edges`, which flips each pair. That helper is right for `(course, prereq)` pairs, but Part 2 edges `(u, v)` already point from `u` to the node `v` that depends on it. After the flip, damage spreads upstream to the prerequisites of a damaged node and never reaches its dependents. The same root cause breaks `usable_order` and `path_avoiding_damage`, which both call `unusable_nodes`.

- Minimal input: `unusable_nodes(2, [(0, 1)], [0])`.
- Wrong output: `{0}`.
- Right output: `{0, 1}`, because node 1 depends on the damaged node 0.
- On the worked example from `question.md`, `unusable_nodes(6, EDGES, [1])` returns `{0, 1}` and should return `{1, 3, 5}`. Then `usable_order(6, EDGES, [1])` returns `[2, 4, 3, 5]` and should return an order of `[0, 2, 4]`.
- A path example: `path_avoiding_damage(2, [(0, 1)], [0], 1, 1)` returns `[1]` and should return `None`.
- Caught by: `TestDamaged.test_downstream_spread`, `test_usable_order`, `test_everything_damaged`, `test_path_avoiding` and `test_random_against_brute`. `TestUsableOrderWork.test_label_checks_stay_linear` also fails, because the wrong nodes survive.

Fix:

```diff
-    adj, _ = _build(n, _prereq_edges(edges))
+    adj, _ = _build(n, edges)
```

Why an LLM makes this mistake: the prompt has two edge conventions, one for course pairs and one for dependency edges. A model that already wrote a helper for the first convention reaches for it again because the shapes look the same. The interviewer asks the candidate to clarify edge direction for exactly this reason.

**Bug 3:** `usable_order`, line 136 (`if u in survivors and v in survivors`).

The `survivors` name points to a list, so each membership test scans the list. The filter therefore costs O(E times V), and the module docstring promises O(V + E). The answer is still correct, so the tests that compare answers pass. A dict named `index` is already built one line above and gives O(1) lookups.

- Minimal input: a chain with `n = 20000`, edges `(i, i + 1)` for `i` in `0..n-2`, and `damaged = [n - 1]`.
- Wrong behavior: the order is correct, but the call took 3.2 seconds in one run and 5.7 seconds in another. At `n = 50000` it took about 20 seconds.
- Right behavior: the fixed call took between 0.012 and 0.016 seconds at `n = 20000`, and about 0.03 seconds at `n = 50000`.
- Caught by: `TestUsableOrderWork.test_label_checks_stay_linear`. It counts equality checks between labels on a chain of 600 nodes and allows 30,000. With bugs 1 and 2 fixed, the candidate makes 361,194 checks. With bug 3 fixed as well, it makes 2,393.

Fix:

```diff
-        (index[u], index[v]) for u, v in edges if u in survivors and v in survivors
+        (index[u], index[v]) for u, v in edges if u in index and v in index
```

A timing test also catches it, and it is quicker to write in an interview:

```python
class TestUsableOrderScale(unittest.TestCase):
    def test_usable_order_is_linear(self):
        import time
        n = 20_000
        edges = [(i, i + 1) for i in range(n - 1)]
        start = time.perf_counter()
        order = usable_order(n, edges, [n - 1])
        elapsed = time.perf_counter() - start
        self.assertEqual(order, list(range(n - 1)))
        self.assertLess(elapsed, 1.0)
```

On the candidate with only bugs 1 and 2 fixed, this test failed with an elapsed time of about 3.25 seconds. It passed once bug 3 was fixed. A timing limit depends on the machine, so the test file counts checks and does not use a clock.

Why an LLM makes this mistake: in Python, `x in some_list` and `x in some_set` read the same, so the cost is invisible in the code. The model builds a list because it needs ordered survivors for the output, then reuses that list for membership. Small examples run instantly, so nothing in a quick check exposes the quadratic step.

**What the tests were missing:**

- Only `usable_order` has a test that counts work. The other Part 2 functions have no such test, so a quadratic step in `unusable_nodes` or `path_avoiding_damage` would go unnoticed.
- The levels cycle test uses only a pure cycle. A direct test such as `find_order_levels(3, [(1, 0), (2, 2)]) == []` would catch bug 1 without depending on the random sweep.

**Scoring:**

- **3 bugs found by reading, proved and fixed, and bug 3 explained with a timing or operation count:** strong pass. This matches what the round rewards.
- **3 bugs found and fixed, but bug 3 found only from its failing test:** pass.
- **Bugs 1 and 2 found and fixed, bug 3 missed:** borderline. The candidate did not check the stated complexity and did not explain the last failing test.
- **Only bug 2 found:** weak. Bug 2 shows up in six failing tests of `test_solution.py`, so finding it alone shows little review skill.
- **A bug "fixed" by changing a test instead of the code:** fail, whatever else was found.
