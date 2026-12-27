# l005 AI review answers

This key is for `ai_candidate.py`. The line numbers refer to the original file. The original passes 38 of the 54 tests.

**Bug 1:** `MaxStack.push`, line 54. The tie-break is reversed.

- **What is wrong:** The heap key is `(-x, node.serial, node)`. `heapq` returns the smallest key first, so among equal values the oldest copy reaches the root. The statement says that `pop_max()` removes the copy that was pushed last. `ThreadSafeMaxStack` wraps `MaxStack`, so it has the same fault.
- **Minimal input:** Push 7, 1, 7, then call `pop_max()`, then call `top()`. The wrong output of `top()` is 7. The right output is 1.
- **Caught by:** `test_tie_removes_the_newest_copy`, `test_three_equal_copies`, `test_source_example`, `test_every_short_call_sequence` and `test_random_against_brute_force`. Each one fails for both `MaxStack` and `ThreadSafeMaxStack`, which makes 10 failing tests.
- **Fix:**

```diff
-        heapq.heappush(self._heap, (-x, node.serial, node))
+        heapq.heappush(self._heap, (-x, -node.serial, node))
```

- **Why an LLM makes this mistake:** A rising counter is the usual tie-breaker in `heapq` code, because it stops Python from comparing the payloads. Most examples want first-in, first-out order. The model copies that pattern and does not check which copy this problem wants. The value returned by `pop_max()` is still right, so the fault only shows in the order of what remains.

**Bug 2:** `RarePopMaxStack.pop_max`, line 193. The moved entries keep an outdated maximum.

- **What is wrong:** The method lifts off `(value, running maximum)` pairs, removes the maximum and puts the same pairs back. Those pairs still store the value that was just removed. `peek_max()` then reports a value that is no longer in the stack. A second `pop_max()` searches for that value and can run off the bottom of the list.
- **Minimal input:** Push 9, 4, then call `pop_max()`, then call `peek_max()`. The wrong output of `peek_max()` is 9. The right output is 4. In the candidate, a second `pop_max()` raises `IndexError` although one value is stored. The right output of that call is 4.
- **Caught by:** `test_pop_max_from_the_middle`, `test_push_after_pop_max`, `test_negative_zero_and_large_values`, `test_source_example`, `test_every_short_call_sequence` and `test_random_against_brute_force`, all in `TestRarePopMaxStack`. That makes 6 failing tests.
- **Fix:**

```diff
-        self._items.extend(reversed(buffer))
+        while buffer:
+            self.push(buffer.pop()[0])
```

- **Why an LLM makes this mistake:** Putting back exactly what was removed looks like a safe and tidy restore step. The model treats the stored maximum as part of the element. It is really a value derived from everything below, so it must be computed again when something below changes.

**Bug 3:** `MaxStack._clean_heap`, line 106. The heap is rebuilt too often, so `pop` takes linear time.

- **What is wrong:** The rebuild runs as soon as one dead entry is left in the heap. Every `pop()` of a value that is not at the heap root leaves one dead entry, so every such call scans and rebuilds the whole heap in $O(N)$ time. The module docstring promises amortized $O(\log N)$ time. All returned values are correct, and only the cost is wrong.
- **Minimal input:** Push 2000, 1999, and so on down to 1, then call `pop()` 2000 times. The wrong result is 1,999,000 entries passed to `heapq.heapify` in total. With the fix the total is 1,984 entries. Doubling the input makes the candidate take about four times as long. In one run on this machine, 20,000 pops took about 11 seconds in the candidate and about 0.01 seconds after the fix.
- **Caught by:** silent: no existing test catches it. The large `pop_max` test always removes the heap root, so it never leaves a dead entry. The memory tests keep the stack almost empty, so each rebuild is tiny.
- **Fix:**

```diff
-        if len(self._heap) > self._size:
+        if len(self._heap) > 2 * self._size:
```

The factor of 2 means that a rebuild runs only when dead entries outnumber live ones. The removals since the last rebuild then pay for it, and memory still stays at $O(N)$.

- **Why an LLM makes this mistake:** The condition "the heap is larger than the stack" is a correct test for dead entries, and it reads like good cleanup. The amortized argument needs a gap between rebuilds, and that argument is not visible in the code. The model repeats the right complexity in the docstring without deriving it from the threshold.
- **Test that catches it:** Add this method to `TestMaxStack` in `test_solution.py`. It counts work and does not use a clock, so it gives the same result on every machine.

```python
    def test_pop_does_not_rebuild_the_heap_every_time(self):
        import heapq
        from unittest import mock

        n = 2_000
        s = filled(MaxStack, range(n, 0, -1))  # every pop removes a value that is not the maximum
        real_heapify = heapq.heapify
        rebuilt = 0

        def counting_heapify(entries):
            nonlocal rebuilt
            rebuilt += len(entries)
            real_heapify(entries)

        with mock.patch("heapq.heapify", counting_heapify):
            self.assertEqual(drain(s), list(range(1, n + 1)))
        self.assertLessEqual(rebuilt, 10 * n)
```

The test sees rebuilds that call `heapq.heapify`. For a design that rebuilds in another way, compare the running time at two sizes.

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the faulty line and the rule that it breaks.
- Give 1 point for a proof with a concrete input, the wrong result and the right result. For Bug 3, a count of the work or a timing at two sizes is a proof.
- Give 1 point for a small fix that keeps all 54 tests green.

| Score | Meaning |
|---|---|
| 8 to 9 | This is a strong result. The candidate also checked the cost claims and did not stop when the tests turned green. |
| 5 to 7 | This is a passing result. The usual gap is Bug 3, because no test points to it. |
| 0 to 4 | This needs another try. Practice tracing `[7, 1, 7]` and `[9, 4]` by hand after each call. |

Take off 1 point for each reported problem that is not real. Rewriting a whole class also costs 1 point, because the round rewards small and proven fixes.
