# a012 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `top_k_frequent_ranked`, line 70. The tie order is reversed.

- **What is wrong:** The rule asks for falling count and then the smaller value first. `nlargest` with the key `(count, value)` prefers the larger value on a tie. This also changes which values are returned when the tie is at the cut.
- **Minimal input:** `top_k_frequent_ranked([1, 2], 1)` returns `[2]`. The right output is `[1]`.
- **Caught by:** `BatchTests.test_ranked_rule`, `BatchTests.test_zero_and_negative_values_with_ties` and `BatchTests.test_random_against_brute_force`.
- **Fix:** Import `nsmallest` from `heapq`, and negate only the count.

```diff
-from heapq import nlargest
+from heapq import nlargest, nsmallest
-    ranked = nlargest(k, counts.items(), key=lambda item: (item[1], item[0]))
+    ranked = nsmallest(k, counts.items(), key=lambda item: (-item[1], item[0]))
```

- **Why an LLM makes this mistake:** "Largest count first" matches `nlargest` closely, and a tuple key looks like a complete tie rule. The two parts of the key need opposite directions, and one call to `nlargest` applies the same direction to both. Negating the value would not be a general fix, because the values may be strings.

**Bug 2:** `RecentTopK.add`, line 233. The window holds one value too many.

- **What is wrong:** The code removes the oldest value before it appends the new one. At that moment a full window has exactly `size` values, but the check waits for more than `size`. The window therefore grows to `size + 1` values and stays there.
- **Minimal input:** Create `RecentTopK(2, 1)`, then add `"a"` and `"b"`. `top_k()` returns `["a", "b"]`. The right output is `["b"]`.
- **Caught by:** `RecentTests.test_size_one`, `RecentTests.test_old_values_leave` and `RecentTests.test_every_step`.
- **Fix:** Remove the oldest value as soon as the window is full. Moving the original check below the append is also correct.

```diff
-        if len(self._window) > self._size:
+        if len(self._window) == self._size:
             self._ranking.decrement(self._window.popleft())
```

- **Why an LLM makes this mistake:** Two common patterns exist. One appends first and then checks `> size`, and the other checks `== size` and then appends. The code mixes the check from the first with the order from the second, and each line looks familiar on its own.

**Bug 3:** `BoundedTopK.add`, line 271, and `BoundedTopK._evict_smallest`, line 281. The heap compares the values themselves when counts tie.

- **What is wrong:** The heap entries are `(count, value)` tuples. When two counts are equal, Python compares the values. The assumptions in `question.md` say that only `top_k_frequent_ranked` and `SmallestFirst` need comparable items, so this class must accept any hashable values. The result is a crash in the middle of a stream, and the value is already in the count tables when the push fails.
- **Minimal input:** Create `BoundedTopK(2, 2)`, then add `"a"` and `1`. The second add raises `TypeError`. The right output of `top_k()` is `("a", 1, 1)` and `(1, 1, 1)`, in either order.
- **Caught by:** silent: no existing test catches it. The tests for this class use only integers or only strings within one stream.
- **Fix:** Put a unique serial number between the count and the value, as `top_k_frequent_small_k` already does. The serial number settles every tie, so the values are never compared.

```diff
         self._heap = SmallestFirst()
+        self._serial = 0
...
-        self._heap.push((inherited + 1, value))
+        self._serial += 1
+        self._heap.push((inherited + 1, self._serial, value))
...
-            count, value = self._heap.pop()
+            count, serial, value = self._heap.pop()
...
-            self._heap.push((current, value))
+            self._heap.push((current, serial, value))
```

- **Why an LLM makes this mistake:** The pair `(priority, item)` is the usual heap example, and it works for integers and for strings. The rule about comparison is in the assumptions, far from the text of the follow-up. The model handled it in the batch heap and did not carry it over to the streaming class.
- **Missing test:** Add this method to `BoundedTests`. It covers the push of a new value and the refresh of an old entry.

```python
    def test_values_that_cannot_be_compared(self):
        bounded = BoundedTopK(2, 2)
        bounded.add("a")
        bounded.add(1)
        self.assertCountEqual(bounded.top_k(), [("a", 1, 1), (1, 1, 1)])
        bounded.add("a")
        bounded.add(None)  # takes over the counter of 1
        self.assertCountEqual(bounded.top_k(), [("a", 2, 2), (None, 1, 2)])
        bounded.add(None)
        bounded.add((2, 3))  # both counters are ahead of their heap entries
        self.assertCountEqual(bounded.top_k(), [(None, 2, 3), ((2, 3), 1, 3)])
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the function and the rule that it breaks.
- Give 1 point for a small failing input with the expected output.
- Give 1 point for a correct fix that keeps the stated complexity.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug from the statement, because no test points to it. |
| 5 to 7 | This is a fair review. You probably fixed the failing tests and stopped there. |
| 0 to 4 | Practice again. Check each rule in `question.md` against the code before you run the tests. |

Take away 1 point for each reported problem that is not real, down to a total of 0. A claim that `top_k_frequent_small_k` is wrong because it returns the lowest count first is one example, since any order is accepted there.
