# g010 AI review card, answer key

The candidate has three planted bugs. Two of them fail existing tests, and one is silent. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `max_envelopes_non_strict`, line 76.

- **What is wrong:** The non-strict variant reuses `_sort_envelopes`, which sorts heights in descending order when widths tie. That tie rule exists only to stop equal widths from chaining in the strict problem. Under non-strict nesting, envelopes with equal widths are allowed to chain, so the heights in a width group must be sorted ascending. With the descending order, `bisect_right` can never pick two envelopes from the same width group unless their heights are equal.
- **Failing input:** `max_envelopes_non_strict([[1, 2], [1, 3]])` returns `1`. The right answer is `2`, because `[1, 2]` fits inside `[1, 3]` when equality is allowed.
- **Existing test that catches it:** `TestAdversarial.test_one_huge_width_group` fails with `1 != 100000`. `TestRandomized.test_against_brute_force` also fails on its `brute_non_strict` check once the mountain bug is fixed.
- **Fix:**

```diff
-    for _, h in _sort_envelopes(envelopes):
+    for _, h in sorted((int(w), int(h)) for w, h in envelopes):
         i = bisect_right(tails, h)
```

- **Why an LLM makes this mistake:** The model writes the strict solution first and then treats the variant as a one-line change from `bisect_left` to `bisect_right`. It reuses the helper because the helper's name sounds generic, and it does not notice that the tie rule is tied to strictness. The variant then silently keeps a rule that the new problem drops.

**Bug 2:** `longest_mountain_subsequence`, line 114.

- **What is wrong:** The function takes the best `up[i] + down[i] - 1` over every index. It never checks that both sides of the peak are nonempty, so a purely rising run, a purely falling run or a single element counts as a mountain. The question says both parts must be nonempty and that an array with no valid peak returns 0.
- **Failing input:** `longest_mountain_subsequence([1, 2, 3])` returns `3`, and the right answer is `0`. The smallest case is `[5]`, which returns `1` when the right answer is `0`.
- **Existing test that catches it:** `TestVariants.test_mountain` fails with `3 != 0`. `TestRandomized.test_against_brute_force` also fails on its `brute_mountain` check.
- **Fix:**

```diff
-    return max((u + d - 1 for u, d in zip(up, down)), default=0)
+    return max((u + d - 1 for u, d in zip(up, down) if u >= 2 and d >= 2), default=0)
```

- **Why an LLM makes this mistake:** The up-plus-down formula is the memorable part of the method, and the peak rule is one short line in the prompt. The model writes the formula it remembers and drops the edge rule, because every example it checks by hand has a real peak.

**Bug 3:** `max_envelopes_chain`, line 59.

- **What is wrong:** The chain is rebuilt with `chain.insert(0, env[cur])`. Each insert at the front of a Python list shifts every element already in it, so rebuilding a chain of length L costs O(L^2). The answer can be as long as n, so the variant runs in O(n^2) in the worst case. The question allows n up to 100000 and the solution promises O(n log n).
- **Failing input:** `max_envelopes_chain([[i, i] for i in range(1, 100001)])` returns the correct chain of length 100000, but it took about 2.0 seconds in our run while the reference solution took about 0.04 seconds. At 200000 envelopes the candidate took about 7.9 seconds and the reference took about 0.08 seconds, which shows the fourfold growth of a quadratic step. The right behavior is the same chain in O(n log n) time.
- **Existing test that catches it:** Silent: no existing test catches it. The large random test in `TestAdversarial` builds a chain of only a few hundred envelopes, and `test_long_chain` calls `max_envelopes`, which does not rebuild a chain.
- **Fix:**

```diff
     while cur != -1:
-        chain.insert(0, env[cur])
+        chain.append(env[cur])
         cur = parent[cur]
+    chain.reverse()
     return chain
```

- **Test that catches it:** Add this method to a test class in `test_solution.py`. It failed against a copy with only this bug left (2.4 seconds) and passed against the fixed copy and the reference solution.

```python
    def test_long_chain_reconstruction_is_fast(self):
        # A sorted staircase makes the answer chain as long as the input.
        import time
        envs = [[i, i] for i in range(1, 100_001)]
        t0 = time.perf_counter()
        chain = max_envelopes_chain(envs)
        self.assertLess(time.perf_counter() - t0, 0.5)
        self.assertEqual(len(chain), 100_000)
        self.assertEqual(chain[0], (1, 1))
        self.assertEqual(chain[-1], (100_000, 100_000))
```

- **Why an LLM makes this mistake:** Prepending reads naturally when the walk goes from the outermost envelope back to the innermost, and it avoids a separate reverse step. Small examples finish instantly, so nothing in a short chat session shows the cost. The model also tends to state the complexity of the main loop and ignore the cost of the output step.

**Scoring:**

- **Strong (3 of 3):** The candidate finds all three bugs, proves Bug 1 and Bug 2 with tiny inputs, and explains Bug 3 by naming the O(L) cost of `insert(0, ...)` and the worst case where the chain is as long as the input. The candidate writes a test for the silent bug and fixes all three with small diffs.
- **Hire bar (2 of 3):** The candidate finds the two bugs that the tests expose, explains each root cause in terms of the problem rule it breaks, and fixes both without breaking other tests. Spotting Bug 3 only when prompted about complexity still counts toward this level.
- **Below the bar (1 of 3 or fewer):** The candidate only reruns the tests and patches lines until they pass, cannot give a minimal failing input, or calls the code correct once the suite turns green.
- **Extra credit:** The candidate notes that the non-strict fix needs ascending heights within a width group, explains why the strict problem needs the opposite tie rule, or suggests a brute-force comparison test for the chain variant on long staircases.
