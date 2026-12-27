# g014 AI review card: answer key

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent. Every claim below was checked by fixing one bug at a time in a scratch copy and rerunning `test_solution.py`. With all three bugs in place, the candidate passes 6 of 14 tests.

**Bug 1:** `sum_of_distances_weighted`, line 61.

**What is wrong:** The top-down pass uses the unit-weight transition `ans[c] = ans[p] + n - 2 * size[c]`. Moving the root across an edge of weight `w` changes each distance by `w`, so the change must be multiplied by `w`. The bottom-up pass on line 55 already includes `pw[u]`, so the code handles weights in one pass and ignores them in the other. This is the weighted follow-up silently dropping one rule.

**Proof:** `sum_of_distances_weighted(3, [(0, 1, 2), (1, 2, 3)])` returns `[7, 6, 7]`, and the right answer is `[7, 5, 8]`. The root answer is correct because it comes from the bottom-up pass. Every other answer is off. Unit-weight inputs all pass, because `w = 1` makes the two formulas equal.

**Caught by:** `test_weighted_example`, `test_weighted_text_example`, `test_large_weights_exceed_32_bits`, `test_long_chain_no_recursion`, `test_large_star_heavy_weights`, `test_text_with_odd_whitespace` and `test_against_brute_force`. Fixing this bug alone removes all seven failures.

**Fix:**

```diff
     for c in order[1:]:
         p = parent[c]
-        ans[c] = ans[p] + n - 2 * size[c]
+        ans[c] = ans[p] + pw[c] * (n - 2 * size[c])
```

**Why an LLM makes it:** The unit formula from LC 834 is heavily memorized. A model that adapts the bottom-up pass for weights often recalls the top-down line from memory and does not re-derive it. `question.md` says candidates who memorized only the unit formula struggled here, and models fail in the same way.

**Bug 2:** `sum_of_distances_weighted`, line 40.

**What is wrong:** The guard special-cases `n == 1` and returns `[0]`, but it lets `n = 0` through. With `n = 0`, `_bfs_order` builds `seen = []` and then writes `seen[0] = True`, which raises `IndexError`. The assumptions in `question.md` say `n = 0` returns an empty list. This is a missed edge case.

**Proof:** `sum_of_distances(0, [])` raises `IndexError: list assignment index out of range`, and the right answer is `[]`. `solve_text("")` still returns `""`, because it checks for empty tokens before it calls the solver. `solve_text("0")` crashes the same way.

**Caught by:** `test_empty`. Fixing this bug alone removes that error.

**Fix:**

```diff
-    if n == 1:
-        return [0]
+    if n <= 0:
+        return []
```

The `n == 1` case needs no special handling. With one node there are no edges, the BFS order is `[0]`, and `down[0] = 0`, so the main path already returns `[0]`.

**Why an LLM makes it:** Models add a guard for the smallest interesting case they think of, which here is a single node with no other nodes to reach. The empty tree sits outside the weighted constraints ($n \ge 1$), so the model does not think of it even though the assumptions require it.

**Bug 3:** `_bfs_order`, lines 22 to 24 and line 31.

**What is wrong:** The BFS uses a Python list as its queue and removes the front with `queue.pop(0)`. Each `pop(0)` shifts every remaining element, so it costs $O(\text{len(queue)})$. When the frontier is wide, the BFS costs $O(n^2)$ in total, and the stated $O(n)$ bound fails. The answers stay correct, which is why no test sees it.

**Proof:** On a star of 200000 nodes centered at node 0, `sum_of_distances` returns correct answers in both versions. With only this bug left, it took between 3.6 and 5.9 seconds across two measurement runs on one laptop. The fixed version took between 0.1 and 0.17 seconds. Halving `n` to 100000 cut the buggy time by a factor of about four (from 3.6 to 0.9 seconds in the later run), which is what a quadratic step predicts. The whole existing suite also ran in about 3.7 to 3.9 seconds with this bug and about 0.25 seconds without it, but nothing failed. Absolute times depend on the machine, and the factor of four is the evidence.

**Caught by:** silent: no existing test catches it. A chain keeps the queue at one element, so `test_long_chain_no_recursion` stays fast. `test_large_star_heavy_weights` does trigger the slow path, because its center is node `n - 1` and the whole frontier sits in the queue at once. That test has no time limit, so it passes slowly.

**Fix:** Walk the `order` list with an index and drop the separate queue. A `collections.deque` with `popleft()` also works.

```diff
     order: List[int] = []
-    queue = [0]
-    while queue:
-        u = queue.pop(0)
-        order.append(u)
+    order.append(0)
+    i = 0
+    while i < len(order):
+        u = order[i]
+        i += 1
         for v, w in adj[u]:
             if not seen[v]:
                 seen[v] = True
                 parent[v] = u
                 pw[v] = w
-                queue.append(v)
+                order.append(v)
```

**Missing test:** Add this method to a test class in `test_solution.py`, with `import time` at the top. It failed on the candidate with only this bug left (3.6 to 3.9 seconds against a 2.0 second limit) and passed on the fixed code in about 0.1 seconds. On a much slower machine, raise the limit. The buggy code runs about thirty times slower than the fixed code on this input, so a limit several times above the fixed time still catches the bug.

```python
    def test_wide_star_rooted_at_center_is_linear(self):
        # Node 0 is the center, so the BFS frontier holds n - 1 nodes at once.
        n = 200000
        edges = [(0, i) for i in range(1, n)]
        start = time.perf_counter()
        ans = sum_of_distances(n, edges)
        elapsed = time.perf_counter() - start
        self.assertEqual(ans[0], n - 1)
        self.assertEqual(ans[1], 1 + 2 * (n - 2))
        self.assertLess(elapsed, 2.0)
```

**Why an LLM makes it:** `list.pop(0)` reads like a queue and is common in short Python examples, where it is fast enough. The model wrote the BFS to avoid recursion and checked that box, but it did not check the cost of each queue operation. The chain case it was worried about keeps the queue short, so the quadratic step hides there.

**Scoring:**

- Each bug is worth 3 points: 1 for finding it, 1 for a correct failing input with the wrong and right outputs, and 1 for a correct minimal fix. The total is 9 points.
- Give 1 bonus point for naming the missing timing test for Bug 3, and 1 more for re-deriving the weighted transition in Bug 1 from the edge split instead of quoting it.
- A score of 9 or more is a strong pass. A score of 6 to 8 is a pass if Bug 3 was found, because the complexity bug is the one the tests hide. A score below 6, or any score that misses Bug 3, means you should redo the card after reading `solution.md`.
- Subtract 1 point for any fix that breaks a passing test or rewrites a whole function when a one-line change would do.
