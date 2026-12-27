# g005 AI review card: answer key

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent. Every claim below was checked by fixing one bug at a time in a scratch copy and rerunning `test_solution.py`.

**Bug 1:** `has_duplicate_within_k`, lines 37 and 38.

**What is wrong:** The window evicts `a[j - k + 1]` after adding `a[j]`, so after each step the set holds only the last `k - 1` values. Two equal values exactly `k` apart are never compared. The rule says `j - i <= k` counts as a duplicate, so the window must hold the previous `k` values when `a[j]` is checked. This is an off-by-one at the window boundary.

**Proof:** `has_duplicate_within_k([1, 1], 1)` returns `False`, and the right answer is `True`. The example from `question.md` also fails, because `has_duplicate_within_k([1, 2, 3, 1], 3)` returns `False` and should return `True`.

**Caught by:** `test_window_example`, `test_k_zero_and_bad_range`, `test_copy_exactly_at_l` and `test_static_queries`. Fixing this bug alone removes all four failures.

**Fix:**

```diff
         window.add(x)
-        if j >= k - 1:
-            window.discard(a[j - k + 1])
+        if j - k >= 0:
+            window.discard(a[j - k])
```

**Why an LLM makes it:** The phrase "a window of size k" pulls toward a set of `k` elements that includes the current one. The rule here is a distance of at most `k`, which needs the `k` elements before the current one. Models often blend the two common versions of this problem and land one slot short.

**Bug 2:** `DynamicRangeDistinct.update`, lines 157 and 158.

**What is wrong:** When `a[i]` changes, the code removes `i` from the old value's position list but never repairs the next position with the old value. That successor keeps `prev` pointing at `i`, even though `a[i]` no longer holds the old value. The update follow-up names three `prev` entries that must change, and this version handles only two of them. It is a follow-up that silently drops one rule.

**Proof:** Build `DynamicRangeDistinct([1, 2, 1])` and call `update(0, 3)`. The array is now `[3, 2, 1]`, so `query(0, 2)` should return `True`. The candidate returns `False`, because `prev[2]` still equals `0`.

**Caught by:** `test_updates`. Fixing this bug alone removes that failure. `test_update_example` does not catch it, because neither of its updates has a later copy of the old value.

**Fix:**

```diff
         lst = self._pos[old]
-        lst.pop(bisect.bisect_left(lst, i))
+        k = bisect.bisect_left(lst, i)
+        lst.pop(k)
+        self._fix_next(lst, k)
         if not lst:
             del self._pos[old]
```

**Why an LLM makes it:** The insert side is visible in the code, because the new value's list gets an insert and two calls to `_fix_next`. The delete side looks complete once the index leaves the list. Models copy the visible pattern for the insert and forget that a removal also changes a neighbor.

**Bug 3:** `RangeDistinct.query`, line 80.

**What is wrong:** The query takes `max(self._prev[l : r + 1])`, which slices and scans the whole range. Each query costs $O(r - l + 1)$ time and extra space, so Stage 3 misses its stated $O(1)$ query target. The answer is still correct, which is why no test sees it. The class already builds `self._reach`, the prefix maximum that makes the query one comparison, and then never uses it in `query`. Only `leftmost_start` reads it.

**Proof:** On `list(range(100_000))`, 5,000 queries of `query(0, 99_999)` took about 6 seconds with the candidate. The fixed version took about 0.01 seconds. Every answer is `True` in both versions, so the bug shows up only in time.

**Caught by:** No existing test catches it, so this bug is silent. The large test runs only one full-range query on `RangeDistinct`, which is fast even at linear cost.

**Fix:**

```diff
-        return max(self._prev[l : r + 1]) < l
+        return self._reach[r] < l
```

The fix is safe because every index `j < l` has `prev[j] < j < l`. Those indices can never push the prefix maximum to `l` or above, so the prefix maximum and the range maximum give the same answer to the test `< l`.

**Missing test:** Add this method to a test class in `test_solution.py`, with `import time` at the top. It fails on the candidate (about 6 seconds against a 1.0 second limit) and passes on the fixed code in about 0.01 seconds.

```python
    def test_many_full_range_queries_are_fast(self):
        n = 100_000
        rd = RangeDistinct(list(range(n)))
        start = time.perf_counter()
        for _ in range(5_000):
            self.assertTrue(rd.query(0, n - 1))
        self.assertLess(time.perf_counter() - start, 1.0)
```

**Why an LLM makes it:** The model states the right definition, "the range is distinct when every `prev[j]` in the range is below `l`," and codes that definition directly. It computes `reach` because the prompt mentions the leftmost start, but it does not connect `reach` to the query. The prefix-maximum step is the one insight in this problem, and a literal translation of the definition skips it.

**Scoring:**

- Each bug is worth 3 points: 1 for finding it, 1 for a correct failing input with the wrong and right outputs, and 1 for a correct minimal fix. The total is 9 points.
- Give 1 bonus point for naming the missing timing test for Bug 3, and 1 more for explaining why the prefix maximum is safe.
- A score of 9 or more is a strong pass. A score of 6 to 8 is a pass if Bug 3 was found, because the complexity bug is the one the tests hide. A score below 6, or any score that misses Bug 3, means you should redo the card after reading `solution.md`.
- Subtract 1 point for any fix that breaks a passing test or rewrites a whole function when a one-line change would do.
