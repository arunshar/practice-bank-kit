# b024 AI review answers

Do not read this file before you finish the review in `ai_review.md`. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `BasicMemoryAllocator._release`, lines 69 to 74. A released block joins only one of its two neighbor gaps.

- **What is wrong:** The branches form an `if` / `elif` chain, so they treat "touches the left gap" and "touches the right gap" as exclusive cases. When both are true, only the left join runs. The list then holds two gaps that touch, and `allocate` looks at each one alone. A request that needs the joined run fails.
- **Minimal input:** Use `memory = BasicMemoryAllocator(3)`. Call `allocate(1, 1)`, `allocate(1, 2)`, `allocate(1, 3)`, `free(1)`, `free(3)`, `free(2)`, `allocate(3, 4)`.
- **Wrong output:** The last call returns `-1`, although all three units are free.
- **Right output:** The last call returns `0`.
- **Caught by:** `BaseEdgeCases.test_join_on_both_sides`, `BaseEdgeCases.test_one_id_with_touching_and_scattered_blocks` and `RandomizedAgainstUnitArray.test_base_and_free_block`. All three examples of variant 1 still pass, because each release in them has at most one free neighbor. `MemoryAllocator` is not affected, because `_GapStore.release` uses two separate `if` statements.
- **Fix:** Join the right gap first and remove it from the list. Then join the left gap, or insert the result.

```diff
-        if index > 0 and gaps[index - 1][1] == start:
-            gaps[index - 1] = (gaps[index - 1][0], end)
-        elif index < len(gaps) and gaps[index][0] == end:
-            gaps[index] = (start, gaps[index][1])
-        else:
-            gaps.insert(index, (start, end))
+        if index < len(gaps) and gaps[index][0] == end:
+            end = gaps.pop(index)[1]
+        if index > 0 and gaps[index - 1][1] == start:
+            gaps[index - 1] = (gaps[index - 1][0], end)
+        else:
+            gaps.insert(index, (start, end))
```

- **Why an LLM makes this mistake:** The model lists the cases as left, right and neither, and an `elif` chain is the usual shape for a list of cases. Each branch is correct when it is read alone. The missing fourth case has no line of its own, so nothing on the page looks wrong.

**Bug 2:** `_BestFitStore.take`, line 202. A tie between gaps of equal length goes to the oldest gap, and the rule asks for the leftmost one.

- **What is wrong:** The starts of equally long gaps are the keys of a dictionary, and `next(iter(...))` returns the key that was inserted first. That is the order in which the gaps were created. Gaps are created in any order, because blocks are released in any order.
- **Minimal input:** Use `memory = BestFitAllocator(4)`. Call `allocate(1, 1)`, `allocate(1, 2)`, `allocate(1, 3)`, `free(1)`, `allocate(1, 9)`. Before the last call the free gaps are unit 0 and unit 3, and both have length 1.
- **Wrong output:** The last call returns `3`. The gap at unit 3 is older, because it was left over from the third allocation.
- **Right output:** The last call returns `0`.
- **Caught by:** `BestFitVariant.test_example`, which gets `8` where it expects `5`, and `RandomizedAgainstUnitArray.test_best_fit`. `BestFitVariant.test_first_fit_can_beat_best_fit` still passes, because its gaps never tie when a block is placed.
- **Fix:**

```diff
-        start = next(iter(self._by_length[self._lengths[index]]))
+        start = min(self._by_length[self._lengths[index]])
```

The call to `min` scans all gaps of that length. This is the smallest fix, and it is linear when many gaps tie. A sorted list of `(length, start)` pairs finds the same gap with one binary search, although its inserts still shift list entries. A reviewer who names this trade-off gives a stronger answer.

- **Why an LLM makes this mistake:** The model concentrates on the main rule, which is the shortest gap that fits. Grouping by length makes that rule easy, and any member of the group then seems good enough. Python dictionaries keep insertion order, so the result is stable from run to run and looks intended. The docstrings mention only the shortest gap and never state the tie rule.

**Bug 3:** `MemoryAllocator.free_block`, lines 244 to 251. The call searches through every id to find the owner of one block.

- **What is wrong:** The loop checks the ids one by one until it finds the one that holds a block at `start`. With $m$ live ids, one call costs $O(m)$, and $m$ calls can cost $O(m^2)$. The module docstring promises $O(\log n)$ for `free_block`. A call for a start that begins no block always scans all of the ids.
- **Minimal input:** There is no small input with a wrong answer, because the returned values are correct. Give each of `m` units its own id with `allocate(1, unit)`, and then call `free_block` on every unit from the last one to the first. Double `m` and measure the release phase.
- **Wrong output:** The time grows about 4 times when `m` doubles. One run took 0.62 seconds for `m = 8000` and 2.33 seconds for `m = 16000`.
- **Right output:** The time should grow slightly more than 2 times. With the fix, the same run took 0.023 seconds and 0.051 seconds. Every call returns `1` in both versions.
- **Caught by:** silent: no existing test catches it. The tests call `free_block` only on memory of at most 20 units. `BaseEdgeCases.test_many_small_gaps` is large, but it uses only `allocate` and `free` with three ids.
- **Fix:** Keep a second dictionary from block start to id, and update it in all three methods.

```diff
         self._blocks: dict[OwnerId, dict[int, int]] = {}  # id -> {start: size}
+        self._owner_at: dict[int, OwnerId] = {}           # block start -> id
```

```diff
             self._blocks.setdefault(owner, {})[start] = size
+            self._owner_at[start] = owner
```

```diff
         for start, size in blocks.items():
+            del self._owner_at[start]
             self._gaps.release(start, start + size)
```

```diff
-        for owner, blocks in self._blocks.items():
-            if start in blocks:
-                size = blocks.pop(start)
-                if not blocks:
-                    del self._blocks[owner]
-                self._gaps.release(start, start + size)
-                return size
-        return 0
+        if start not in self._owner_at:
+            return 0
+        owner = self._owner_at.pop(start)
+        size = self._blocks[owner].pop(start)
+        if not self._blocks[owner]:
+            del self._blocks[owner]
+        self._gaps.release(start, start + size)
+        return size
```

- **Test that catches it:** Add this method to `FreeBlockVariant`, and add `import time` at the top of the test file. The time limit is far above the fixed version and well below the buggy one.

```python
    def test_free_block_is_fast_with_many_ids(self):
        count = 20_000
        memory = MemoryAllocator(count)
        for unit in range(count):
            self.assertEqual(memory.allocate(1, unit), unit)
        start = time.perf_counter()
        for unit in reversed(range(count)):
            self.assertEqual(memory.free_block(unit), 1)
        self.assertLess(time.perf_counter() - start, 1.0)
        self.assertEqual(memory.allocate(count, 0), 0)
```

- **Why an LLM makes this mistake:** The model writes the version with caller ids first and picks a dictionary keyed by id, which is right for `free(id)`. The variant arrives later and needs the opposite lookup. The model reuses the data that it already has, because a new index would mean changes in three methods. The inner check `start in blocks` is $O(1)$, and that hides the cost of the loop around it. The docstring still describes the intended design.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **1 point:** The reviewer names the right line and says what is wrong.
- **1 point:** The reviewer proves it with a concrete input, the actual output and the expected output. For Bug 3, a measured growth rate or a clear $O(m^2)$ argument counts.
- **1 point:** The fix is small and correct, and the other tests stay green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It includes the silent bug and a test for it. |
| 5 to 7 | This is a passing review. Usually the two bugs behind the failing tests were explained well, and the slow lookup was missed. |
| 3 to 4 | The reviewer followed the red tests but did not read the code closely. |
| 0 to 2 | Repeat the card after you review the release step and the best-fit variant in `solution.md`. |

Subtract 1 point for each correct piece of code that the reviewer reports as a bug and changes without proof.
