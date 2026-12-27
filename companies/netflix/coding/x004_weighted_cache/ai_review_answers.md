# x004 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

## The bugs

**Bug 1:** `WeightedCache.put`, lines 76 to 78. The shortcut for an unchanged weight does not renew the write time.

- **What is wrong:** When the new weight equals the old weight, the code replaces the value, keeps the old version number and returns. Assumption 2 in `question.md` says that an update counts as a new write even when the weight stays the same. The version number decides ties, so a later eviction picks the wrong entry. The error affects both settings of `newest_first`.
- **Minimal input:**

  ```python
  cache = WeightedCache(10)
  cache.put("a", 1, 5)
  cache.put("b", 2, 5)
  cache.put("a", 3, 5)
  cache.put("c", 4, 1)
  cache.entries()
  ```

- **Wrong output:** `{'a': (3, 5), 'c': (4, 1)}`
- **Right output:** `{'b': (2, 5), 'c': (4, 1)}`, because `a` was written last among the equal weights and must leave first.
- **Caught by:** `HeaviestFirst.test_an_update_renews_the_write_time` and `HeaviestFirst.test_random_against_brute_force`.
- **Fix:**

  ```diff
  -            _, old_weight, version = existing
  -            if old_weight == weight:
  -                self._data[key] = (value, weight, version)
  -                return
  -            self._total -= old_weight
  +            self._total -= existing[1]
  ```

- **Why an LLM makes this mistake:** An early return for "nothing changed" looks like a free speedup, and the total really does stay the same. The model checks the total and forgets that a write also changes the tie order.

**Bug 2:** `WeightedLRUCache.get`, lines 135 to 137. A stored `None` is treated as a missing key.

- **What is wrong:** The code unpacks a default of `(None, 0)` and then tests the value. A key whose stored value is `None` takes the miss path, so the read does not call `move_to_end`. Assumption 9 allows `None` as a stored value, and assumption 5 says that every successful `get` counts as a use. The return value looks right, so only a later eviction shows the error.
- **Minimal input:**

  ```python
  cache = WeightedLRUCache(2)
  cache.put("a", None, 1)
  cache.put("b", 1, 1)
  cache.get("a")
  cache.put("c", 1, 1)
  cache.entries()
  ```

- **Wrong output:** `{'b': (1, 1), 'c': (1, 1)}`
- **Right output:** `{'a': (None, 1), 'c': (1, 1)}`, because `b` is the least recently used entry.
- **Caught by:** `RecencyPolicy.test_stored_none_is_present`. The random test misses it, because that test never stores `None`.
- **Fix:**

  ```diff
  -        value, _ = self._data.get(key, (None, 0))
  -        if value is None:
  +        if key not in self._data:
               return None
           self._data.move_to_end(key)
  -        return value
  +        return self._data[key][0]
  ```

- **Why an LLM makes this mistake:** `dict.get` followed by an `is None` check is one of the most common Python patterns. It works while no caller stores `None`, and most examples that a model has seen store numbers or strings.

**Bug 3:** `ScoredWeightedCache.get`, lines 211 and 212. The state changes before the score is checked.

- **What is wrong:** `_touch` stores the new use count and the new clock value, and only then does `_compute_score` run. When the score is NaN, the call raises `ValueError` after the map has changed and before the new heap item exists. The old heap item is now stale, so the entry has no current heap item. Nothing can evict that entry until some later call pushes a new item for it. `put` in the same class computes the score first, so the two methods disagree.
- **Minimal input:**

  ```python
  cache = ScoredWeightedCache(
      2, lambda entry: float("nan") if entry.use_count > 1 else 0.0
  )
  cache.put("a", 1, 2)
  try:
      cache.get("a")        # raises ValueError, which is correct
  except ValueError:
      pass
  cache.put("b", 2, 1)
  cache.entries()
  ```

- **Wrong output:** `cache.put("b", 2, 1)` raises `IndexError: index out of range`, because the eviction loop pops from an empty heap.
- **Right output:** `{'b': (2, 1)}`, because `a` leaves to make room for `b`.
- **Caught by:** silent: no existing test catches it. `ScorePolicy.test_nan_score_changes_nothing` covers a NaN score in `put` only.
- **Fix:**

  ```diff
  +        score = self._compute_score(entry)
           self._touch(entry)
  -        self._push(entry.key, self._compute_score(entry))
  +        self._push(entry.key, score)
  ```

- **Why an LLM makes this mistake:** The two lines read naturally as "update the entry, then update the heap", and the nested call hides the only step that can fail. Models usually check the path where nothing raises, and a `get` does not look like a call that can fail halfway.
- **Test that catches it:** Add this method to `ScorePolicy` in `test_solution.py`. The reference solution passes it.

  ```python
  def test_nan_score_on_get_changes_nothing(self):
      cache = ScoredWeightedCache(
          2, lambda entry: float("nan") if entry.use_count > 1 else 0.0
      )
      cache.put("a", 1, 2)
      with self.assertRaises(ValueError):
          cache.get("a")
      cache.put("b", 2, 1)
      self.assertEqual(cache.entries(), {"b": (2, 1)})
      self.assertEqual(cache.total_weight(), 1)
  ```

## Missing tests

- A `get` whose score is NaN or whose score function raises needs a test. The test must use the cache again after the error.
- The random tests should sometimes store `None`, so that they also cover the missed-value case.

**Scoring:** Give each bug up to 3 points, for a total of 9. One point is for finding the bug and naming the broken rule. One point is for a failing input with the expected output. One point is for a correct and small fix.

- **8 or 9 points:** This is a strong result. You found the silent bug by reading the code.
- **5 to 7 points:** This is a passing result. You handled the two bugs that the tests show, and you may have seen part of the third.
- **4 points or fewer:** Practice again. Read each method against the numbered assumptions before you run any test.

Take away one point for each reported bug that is not real, and for each fix that breaks another test.
