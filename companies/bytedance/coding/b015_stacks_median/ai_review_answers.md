# b015 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. The unfixed candidate passes 39 of 44 tests in the summary line. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `ReservoirQuantile.add`, line 448. The random slot comes from a closed interval, so the sample is not uniform.

- **What is wrong:** `randint(0, n)` includes both ends, so it picks one of $n + 1$ slots. Value number $t$ then enters a full sample of capacity $k$ with probability $k/(t+1)$. The correct probability is $k/t$. Early values stay too often, and the quantiles lean toward the start of the stream.
- **Minimal input:** Use capacity 1 and the stream `10, 20`. Each value should be the sample with probability 1/2.
- **Wrong output:** The sample is 10 with probability 2/3. Over seeds 0 to 5999, it was 10 in 3999 runs and 20 in 2001 runs.
- **Right output:** After the fix, the same seeds gave 10 in 3019 runs and 20 in 2981 runs.
- **Caught by:** `ReservoirQuantileTests.test_every_position_is_equally_likely`. It feeds five values to a sample of size 1. The first value survives with probability 1/3, and the test expects 1/5. `test_sorted_stream_is_close` does not catch the bug, because the bias is tiny when the capacity is 2000.

```diff
-        slot = self._rng.randint(0, self._seen)
+        slot = self._rng.randrange(self._seen)
```

- **Why an LLM makes this mistake:** Many versions of this algorithm use a 0-based index `i` and call `randint(0, i)`, which is correct there. This code counts values from 1, so the same call is off by one. `randint` is also one of the few Python range functions that include the upper end.

**Bug 2:** `RemovableMedian.remove`, line 300. It guesses the half from the value, and the guess is wrong when equal values sit in both halves.

- **What is wrong:** `remove` drops the newest id of the value, and that copy may be in the upper heap. The code then calls `_belongs_to_lower(value)`, which is true whenever the value is at most the top of the lower heap. If another copy of the value is that top, the code lowers `_lower_size` although the removed copy was in the upper heap. The two live counts are now wrong, so the balance step moves the wrong values.
- **Minimal input:** Add `1, 2, 2, 3`, remove `2`, and call `findMedian()`. The stored values are now 1, 2 and 3.
- **Wrong output:** `3.0`
- **Right output:** `2.0`
- **A shorter input that crashes:** Add `1, 2, 2`, remove `2`, and call `findMedian()`. It raises `IndexError`, and the right answer is `1.5`.
- **Caught by:** `AdversarialTests.test_copies_of_one_value_in_both_halves`, `RemovableMedianTests.test_random_against_list` and `MedianMaxStackTests.test_random_against_list`. `MaxStackTests.test_random_against_list` also fails for `MedianMaxStack`, because that class uses `RemovableMedian`.

The fix records the half of each live id, and it updates the record when a value moves. The other uses of `_live` only test membership or take the length, so they work with a dictionary too.

```diff
 # __init__
-        self._live: set[int] = set()
+        self._live: dict[int, bool] = {}  # id -> True while in the lower heap

 # add
-        self._live.add(ident)
         ...
             heapq.heappush(self._lower, (-value, ident))
+            self._live[ident] = True
         ...
             heapq.heappush(self._upper, (value, ident))
+            self._live[ident] = False

 # remove
-        self._live.remove(idents.pop())
+        was_lower = self._live.pop(idents.pop())
         ...
-        if self._belongs_to_lower(value):
+        if was_lower:

 # _rebalance
             heapq.heappush(self._upper, (-negated, ident))
+            self._live[ident] = False
         ...
             heapq.heappush(self._lower, (-value, ident))
+            self._live[ident] = True
```

- **Why an LLM makes this mistake:** `add` really can choose the half from the value, and reusing the same helper in `remove` looks tidy. The common version of this algorithm counts pending deletions per value and has no ids, and there the comparison is safe. The model mixed that comparison with a design that removes one specific copy.

**Bug 3:** `PopMaxStack._detach`, line 206. The rebuild rule uses a fixed limit, so plain pops can take quadratic time in total.

- **What is wrong:** The heap is rebuilt as soon as it holds more than 16 dead entries, however many live entries there are. If the maximum is at the bottom of the stack, each popped value is buried in the heap and no dead entry reaches the top. Every 17th pop then scans all live entries. The total cost of $n$ pops is $O(n^2)$, and the docstring promises amortized $O(\log n)$ per pop. Every returned value is still correct.
- **Minimal input:** Push `n, n-1, ..., 1`, and then call `pop()` $n$ times.
- **Wrong output:** The pop phase took 0.16 s for $n = 10000$, 0.67 s for 20000 and 2.66 s for 40000 on one laptop. The time grows about four times when $n$ doubles.
- **Right output:** The time should grow about two times when $n$ doubles. After the fix, the same runs took 0.003 s, 0.005 s and 0.011 s.
- **Caught by:** silent: no existing test catches it. The random tests keep the stack small or do not measure time, and the memory tests hold almost no live values.

```diff
-        if len(self._heap) - self._size > 16:
+        if len(self._heap) > 2 * self._size + 16:
```

With the fix, a rebuild runs only when dead entries outnumber live ones. A rebuild over $m$ entries therefore follows at least about $m/2$ removals, and its cost is paid by them.

- **Why an LLM makes this mistake:** The model knows that lazy deletion needs a cleanup, and a small constant limit looks careful about memory. The amortized argument needs a limit that grows with the live size. Correctness tests never show the difference.

This test method catches the bug. It needs `import time`. The candidate took about 6 to 8 s here, and the fixed version took less than 0.1 s.

```python
def test_pop_max_stack_scales_when_the_maximum_is_at_the_bottom(self):
    n = 60_000
    stack = PopMaxStack()
    for value in range(n, 0, -1):
        stack.push(value)
    start = time.perf_counter()
    for value in range(1, n + 1):
        self.assertEqual(stack.pop(), value)
    self.assertLess(time.perf_counter() - start, 1.5)
```

**Checking the fixes:** The table shows which tests fail after each fix is applied alone.

| Version | Failing tests |
|---|---|
| Original | the reservoir test of bug 1 and the four tests of bug 2 |
| Only bug 1 fixed | the four tests of bug 2 |
| Only bug 2 fixed | the reservoir test of bug 1 |
| Only bug 3 fixed | the same five tests as the original |
| Bugs 1 and 2 fixed | none, but the new timing test still fails |
| All fixed | none, and the new timing test passes |

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the right line and the reason.
- Give 1 point for a concrete failing input with the actual and the expected result. A measurement counts for bugs 1 and 3.
- Give 1 point for a correct fix that breaks nothing else.
- Take away 1 point for each correct piece of code that you reported as a bug and did not withdraw.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong result. You found the silent bug and proved it. |
| 6 to 7 | This is a pass. You probably fixed both failing areas and missed the cost problem. |
| 3 to 5 | This is borderline. Practise turning a failing test into a small input and a cause. |
| 0 to 2 | Study `solution.md` again, and then repeat the card. |

A good reviewer also says that green tests did not prove the complexity claims. That remark is the way to find bug 3.
