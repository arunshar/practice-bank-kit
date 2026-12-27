# s019 AI review card, answers

`ai_candidate.py` has three planted bugs. The existing tests catch two of them. The line numbers refer to the original file.

| Bug | Function | Line | Caught by an existing test |
|---|---|---|---|
| 1 | `_next_source` | 62 | yes |
| 2 | `_item_index`, with `_advance` | 269 and 246 | yes |
| 3 | `load_state_dict` | 199 | no |

**Bug 1:** `_next_source`, line 62, picks the source with the largest debt, and that rule does not keep the balance rule.

- **What is wrong:** Rule 1 in `question.md` says that every count must equal the share of its source, rounded down or up, after any number of items. The largest-debt rule compares how far each source is behind, but it ignores how soon the next item of each source is due. Three small sources can then take slots that a large source needs. The large source falls a whole item behind, and it misses its count at a slot where its share is a whole number.
- **Minimal input:** `mix_counts([1, 1, 1, 6, 6], 10, 1)` returns `[[1, 1, 1, 4, 3]]`. After 10 items, the share of source 4 is 10 * 6 / 15, which is exactly 4. The last two counts must therefore be 4 and 4. The reference solution returns `[[1, 1, 0, 4, 4]]`, and any row with 4 and 4 at the end and two of the small sources at 1 is right.
- **Caught by:** `test_five_sources_need_exact_balance` and `test_repeat_keeps_the_balance`. The test `test_random_balance` passes, so random weights alone do not show this bug here.
- **Fix:** Allow only the sources that are below their share, and take the one whose next item is due first.

```diff
-    return max(active, key=lambda i: (slot * weights[i] - counts[i] * total, -i))
+    allowed = [i for i in active if counts[i] * total < slot * weights[i]]
+    return min(allowed, key=lambda i: (-(-(counts[i] + 1) * total // weights[i]), i))
```

- **Why an LLM makes this mistake:** The largest-debt rule is the well-known short answer, and it is right on every small example. The docstring explains the integer arithmetic correctly, so the code sounds proven. The model never checks the stated bound against a hard set of weights.

**Bug 2:** `_item_index`, line 269, reuses a cached shuffle order without checking which pass it belongs to.

- **What is wrong:** The cache `_orders` is keyed by the source alone. Line 246 drops an order when a pass ends, and the code trusts that this is the only way to change the pass. A call to `load_state_dict` can also change the pass. The loader then reads the restored pass with the order of another pass, so it repeats some items and skips others. A failed read has the same effect when the batch had already crossed into the next pass, because the place goes back but the cache does not.
- **Minimal input:**

```python
loader = WeightedBatchLoader([list("abcd")], [1], 2, on_exhausted="repeat", shuffle=True)
start = loader.state_dict()
for _ in range(3):
    next(loader)
loader.load_state_dict(start)
next(loader)
```

  The last call returns `[(0, "b"), (0, "d")]`. The right output is `[(0, "a"), (0, "b")]`, which is what the first call returned from the same place.
- **Caught by:** `test_resume_equals_replay`, in the case with `on_exhausted="repeat"` and `shuffle=True`. That test loads a state into a loader that has already been used.
- **Fix:** Store the pass number with the order, and rebuild the order when the number differs.

```diff
-        self._orders: Dict[int, List[int]] = {}
+        self._orders: Dict[int, Tuple[int, List[int]]] = {}
```

```diff
                 place.positions[source] = 0
-                self._orders.pop(source, None)  # the next pass has its own order
```

```diff
-        if source not in self._orders:
-            self._orders[source] = sorted(
+        cached = self._orders.get(source)
+        if cached is None or cached[0] != pass_number:
+            order = sorted(
                 range(self._lengths[source]),
                 key=lambda i: _digest("item", self._seed, source, pass_number, i),
             )
-        return self._orders[source][position]
+            cached = (pass_number, order)
+            self._orders[source] = cached
+        return cached[1][position]
```

  Adding `self._orders.clear()` at the end of `load_state_dict` makes the existing tests pass, but it is only half a fix. The case with the failed read stays wrong. Give 2 of the 3 points for it unless the candidate names that case.
- **Second missing test:** No existing test covers the failed read with shuffle. Add this method to `ResumeTest` in `test_solution.py`. The batch crosses into the next pass of source 0, and then the read from source 1 fails. The test fails on the original candidate and on the half fix, and it passes on the full fix and on the reference solution.

```python
    def test_failed_read_keeps_the_shuffle_order(self):
        def build(source):
            return WeightedBatchLoader(
                [list("abcd"), source], [3, 1], 4, on_exhausted="repeat", shuffle=True
            )

        expected = take(build(list("wxyz")), 2)
        source = BrokenSource(list("wxyz"))
        loader = build(source)
        self.assertEqual(next(loader), expected[0])
        source.broken = True
        with self.assertRaises(OSError):
            next(loader)
        source.broken = False
        self.assertEqual(next(loader), expected[1])
```

- **Why an LLM makes this mistake:** The model thinks about the normal run, where a pass changes in one place only. It clears the cache at that place and does not look for other code that moves the loader. A resume into a fresh loader works, and that is the case that people try first.

**Bug 3:** `load_state_dict`, line 199, keeps the caller's own lists inside the loader.

- **What is wrong:** The new `_Place` holds the three lists of the `state` dict without copying them. Assumption 10 in `question.md` says that changing the dict does not move the loader. After the load, any change that the caller makes to the dict moves the loader without a check. The other direction is safe, because `__next__` works on a copy.
- **Minimal input:**

```python
loader = WeightedBatchLoader([list("abcdef")], [1], 2)
state = loader.state_dict()
loader.load_state_dict(state)
state["positions"][0] = 4
next(loader)
```

  The last call returns `[(0, "e"), (0, "f")]`, and the right output is `[(0, "a"), (0, "b")]`.
- **Caught by:** silent: no existing test catches it. `test_changing_the_saved_dict_does_not_move_the_loader` changes a dict that came from `state_dict`, and it never loads that dict. `test_state_is_a_snapshot` loads a dict, but it checks only that the loader does not change the dict.
- **Fix:**

```diff
-        place = _Place(state["passes"], state["positions"], state["counts"])
+        place = _Place(state["passes"], state["positions"], state["counts"]).copy()
```

- **Why an LLM makes this mistake:** The model remembers to copy on the way out, because a snapshot is a well-known trap. It then treats the way in as a matter of validation only. Most examples pass the state through JSON, which makes new lists, so the shared lists never show.
- **Missing test:** Add this method to `ResumeTest` in `test_solution.py`. It fails on the original candidate and passes on the reference solution.

```python
    def test_changing_a_loaded_dict_does_not_move_the_loader(self):
        def build():
            return WeightedBatchLoader(make_sources([6, 6]), [2, 1], 2)

        first = build()
        next(first)
        state = first.state_dict()
        second = build()
        second.load_state_dict(state)
        for name in ("passes", "positions", "counts"):
            state[name][:] = [0, 0]
        self.assertEqual(second.state_dict(), first.state_dict())
        self.assertEqual(list(second), list(first))
```

**Correct code that can look wrong:** Do not count these as bugs.

- `_normalize_weights` turns a float into text before it makes a fraction. That is right, because assumption 2 says that 0.1 means exactly 1/10.
- `_advance` sets all the counts to zero when a source leaves. That is right, because rule 3 restarts the balance from zero for the sources that stay.
- `_advance` returns `None` in the "stop" mode without saving a flag. That is right, because the loader makes the same choice again on the next call.
- `_setup` leaves out the batch size. That is right, because assumption 8 allows a state to be loaded with another batch size.
- `_draw_source` uses a modulo, which adds a bias. The bias is negligible for a 256-bit hash.

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

| Points | What the candidate did for one bug |
|---|---|
| 1 | Found the line and said what is wrong. |
| 1 | Proved it with a small input, the wrong output and the right output. |
| 1 | Fixed it with a small change that breaks nothing else. |

- **8 to 9 points:** This is a strong result. The candidate found the silent bug by checking who owns each list.
- **5 to 7 points:** This is a pass. The usual gap is Bug 3, because the test run gives no sign of it.
- **0 to 4 points:** This is not a pass yet. Practice comparing each function with its rule or assumption before you run the tests.
- **Bonus:** Add 1 point for a working test that catches Bug 3, and 1 point for the failed-read case of Bug 2.
- **Penalty:** Take away 1 point for each correct line that the candidate reports as a bug without a failing input.
