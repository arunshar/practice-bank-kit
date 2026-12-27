# g004 AI review card: answer key

The candidate has three planted bugs. Two of them break existing tests. The third is silent, because the current tests never look at the field it corrupts.

**Bug 1:** `earliest_all_connected`, line 133 (`dsu = DSU(len(ids))`).

- **What is wrong:** The union-find is sized by the number of people who appear in the log. The problem says that people with no events still count toward n and stay isolated. So the code reports "everyone is connected" as soon as the people it has seen form one group.
- **Failing input:** `earliest_all_connected(3, [(1, "A", "B", "friend")])` returns `1`. The right answer is `None`, because the third person never joins.
- **Existing tests that catch it:** `TestBase.test_isolated_person_counts` and `TestDynamic.test_random_friend_only_matches_base`.
- **Fix:**

```diff
-    dsu = DSU(len(ids))
+    dsu = DSU(n)
```

- **Why an LLM makes this mistake:** The model builds an id map from the log and then sizes every array from that map, which is the usual pattern when labels are strings. Apart from the `n <= 1` shortcut, it uses the parameter n only as a sanity check in `_index_people`, and it forgets that n also defines the population.

**Bug 2:** `TimelineConnectivity.snapshot_index`, lines 219 to 221 (`bisect_left`), with the import on line 18.

- **What is wrong:** A query at time t must see every event with timestamp at most t, which is a closed bound on the right. `bisect_left(times, t) - 1` returns the last snapshot strictly before t. So a query at exactly an event's timestamp misses that event.
- **Failing input:** On the record log `[(1, "A", "B", "friend"), (5, "B", "C", "friend")]` with n = 3, `are_connected_at([(5, "A", "C"), (1, "A", "B")])` returns `[False, False]`. The right answer is `[True, True]`.
- **Existing tests that catch it:** `TestRecordExamples.test_followup1_example`, `TestDynamic.test_unfriend_breaks_group`, `TestDynamic.test_random_against_brute`, `TestAdversarialReview.test_unfriend_then_refriend_same_time` and `TestAdversarialReview.test_large_chain_with_churn`.
- **Fix:**

```diff
-from bisect import bisect_left
+from bisect import bisect_right
 ...
-        return bisect_left(self.times, t) - 1
+        return bisect_right(self.times, t) - 1
```

- **Why an LLM makes this mistake:** `bisect_left` is the more common default in generated code, and "the snapshot before t" sounds right when the model thinks of events as happening between snapshots. The half-open versus closed choice at t is exactly the detail that a confident answer glosses over. Note that `components_timeline` never calls this method, so that part of the class still looks correct.

**Bug 3:** `RollbackDSU.rollback`, lines 111 to 118 (`_, rb = rec` and no size restore).

- **What is wrong:** Undoing a union resets `parent[rb]` and the component count, but it never subtracts `size[rb]` from `size[ra]`. After any rollback, the old root keeps an inflated size. Connectivity answers stay correct, because `find` only reads `parent`. But union by size now compares wrong numbers, so it can hang a large tree under a small one. Tree depth is then no longer bounded by log n, and `find` (which has no path compression here) can cost O(n). That breaks the O((E log m + m + Q) log n) bound in the class docstring and the docstring's claim that rollback restores the previous state.
- **Failing input:** `d = RollbackDSU(2); m = d.snapshot(); d.union(0, 1); d.rollback(m)` leaves `d.size == [2, 1]`. The right state is `[1, 1]`. The depth test below builds a 17-node instance in which the candidate produces a find path of length 15, while the fixed code keeps it at 1.
- **Existing tests that catch it:** None. The bug is silent, because `TestDSU.test_rollback` checks only `components` and `find`.
- **Fix:**

```diff
-            _, rb = rec
+            ra, rb = rec
             self.parent[rb] = rb
+            self.size[ra] -= self.size[rb]
             self.components += 1
```

- **Missing tests:** Add these two methods to `TestDSU`. The first proves the state is wrong, and the second proves the complexity consequence. Both fail on the candidate and pass on the fix and on `solution.py`.

```python
    def test_rollback_restores_sizes(self):
        d = RollbackDSU(4)
        mark = d.snapshot()
        d.union(0, 1)
        d.union(2, 3)
        d.union(0, 2)
        d.rollback(mark)
        self.assertEqual(d.size, [1, 1, 1, 1])
        self.assertEqual(d.parent, [0, 1, 2, 3])

    def test_rollback_keeps_trees_shallow(self):
        n = 16
        d = RollbackDSU(n + 1)  # node n is a helper that stays a singleton
        for x in range(1, n):
            for _ in range(d.size[d.find(0)]):
                mark = d.snapshot()
                d.union(x, n)
                d.rollback(mark)
            d.union(x, 0)
        depth, node = 0, 0
        while d.parent[node] != node:
            node, depth = d.parent[node], depth + 1
        self.assertLessEqual(depth, 4)  # union by size bounds depth by log2(16)
```

- **Why an LLM makes this mistake:** The model writes rollback as the mirror of the two lines it remembers most clearly, the parent pointer and the component counter. The size array only feeds a heuristic, so dropping it never changes an answer on small examples. Because the outputs stay right, a model that checks its work by running examples will not notice the problem.

**Other things a strong reviewer says:**

- The random tests catch Bug 2 and Bug 1, but only because they compare against an independent brute force. Point out that a fixed example at a timestamp boundary (query at exactly t) is the cheapest test for Bug 2.
- The current suite has no test that checks internal state after rollback, and no test that bounds tree depth or running time. Bug 3 lives in that gap.

**Scoring:**

- **3 of 3 found, each proven with an input and fixed:** strong hire signal for this round.
- **Bugs 1 and 2 found and fixed, Bug 3 missed:** solid. Bugs 1 and 2 show up as test failures, so finding them is the baseline. Ask whether the candidate checked the complexity claims at all.
- **Bug 3 found but Bug 1 or Bug 2 missed:** mixed. Good depth on invariants, but the candidate did not use the failing tests to locate the obvious defects.
- **Bugs named without failing inputs, or fixes that are not minimal:** subtract one level. The round rewards proof, and a guess that happens to be right counts for less.
- **Bonus:** the candidate writes the missing test for Bug 3 without being asked, or explains why path compression is absent from `RollbackDSU` and why that makes the size bookkeeping matter.
