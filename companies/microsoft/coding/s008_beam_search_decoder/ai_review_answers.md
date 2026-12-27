# s008 AI review card, answer key

Do not read this file before your timed attempt. The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent.

The inputs below use `INF = math.inf`, and every row holds log probabilities.

**Bug 1:** `beam_search_normalized`, line 118.

- **What is wrong:** `heapq.nlargest` compares only the score, so equal scores stay in the order in which the candidates were generated. That order follows the rank of the parent beams. The statement says that equal scores go to the lexicographically smaller token tuple, both at the cut and in the final order. `beam_search` and `beam_search_with_probability` call this function, so they have the same fault.
- **Minimal input:** Token 0 is EOS. The rows are `[-INF, -2.0, -1.0]` for `[]`, `[0.0, -INF, -INF]` for `[1]` and `[-1.0, -INF, -INF]` for `[2]`. Call `beam_search(model, 0, 2, 2)`. Both sequences end with the score -2.0.
- **Wrong output:** The token tuples come back as `(2, 0)` and then `(1, 0)`.
- **Right output:** The token tuples come back as `(1, 0)` and then `(2, 0)`.
- **Caught by:** `Randomized.test_against_reference_beam` and `Randomized.test_uncut_search_finds_every_sequence`. The hand-written tie tests pass, because their parent beams already stand in lexicographic order.
- **Fix:** Two beams in the pool are never prefixes of each other, so the parent tokens and then the new token sort like the full tuple. The key only refers to the parent tuple and does not copy it.

```diff
-        best = heapq.nlargest(beam_width, candidates(), key=lambda item: item[0])
+        best = heapq.nsmallest(
+            beam_width,
+            candidates(),
+            key=lambda item: (-item[0], beams[item[2]].tokens, item[3]),
+        )
```

- **Partial fix to watch for:** Sorting only the returned list is not enough, because a tie can also decide which sequence survives the cut.
- **Why an LLM makes this mistake:** `nlargest` with the score as its key is the usual short form of a top-K step. The tie rule stands in the assumptions, far from the main rules. The code also gives the right order on simple ties, so a quick check looks fine.

**Bug 2:** `beam_search_normalized`, line 111.

- **What is wrong:** `penalty` is the current step raised to `alpha`. The code divides the total of a finished beam by it again at every step. A finished beam must keep the score that it had when it ended, which uses its own length. Dividing a negative total by a growing number moves the score toward 0, so short finished beams rise unfairly. The plain search is safe, because `alpha = 0` makes the penalty 1.
- **Minimal input:** Token 0 is EOS. The rows are `[-1.0, -1.0]` for `[]` and `[-0.5, -INF]` for `[1]`. Call `beam_search_normalized(model, 0, 2, 2, 1.0)`.
- **Wrong output:** `(0,)` comes first with the score -0.5, and `(1, 0)` follows with -0.75.
- **Right output:** `(1, 0)` comes first with the score -0.75, and `(0,)` follows with -1.0.
- **Caught by:** `Examples.test_normalized`, `Adversarial.test_normalized_order_can_reverse_the_raw_order` and `Randomized.test_against_reference_beam`.
- **Fix:**

```diff
-                    yield beam.log_prob / penalty, beam.log_prob, index, eos_token
+                    yield beam.score, beam.log_prob, index, eos_token
```

- **Why an LLM makes this mistake:** All unfinished beams in one step share a length, so one shared penalty is a natural shortcut. The model then applies it to every candidate for symmetry. It misses that finished beams stopped at an earlier length.

**Bug 3:** `call_once_per_prefix`, lines 17 and 163 to 165.

- **What is wrong:** The rows are stored in the module-level dictionary `_ROW_CACHE`, and the key is only the prefix. All wrappers therefore share one cache. A wrapper around a second model returns the rows of the first model for each prefix that the first one has seen. The dictionary also keeps its rows after the wrappers are gone, so the memory is never released.
- **Minimal input:** Let `first = call_once_per_prefix(lambda p: [0.0, -1.0])` and `second = call_once_per_prefix(lambda p: [-1.0, 0.0])`. Call `first([])` and then `second([])`.
- **Wrong output:** `second([])` returns `[0.0, -1.0]`, which is the row of the first model.
- **Right output:** `second([])` returns `[-1.0, 0.0]`.
- **Caught by:** silent: no existing test catches it. `test_call_once_per_prefix` is the only test of the wrapper, and it wraps one model once.
- **Fix:**

```diff
-_ROW_CACHE: Dict[Tokens, Tuple[float, ...]] = {}
 ...
+    row_cache: Dict[Tokens, Tuple[float, ...]] = {}
+
     def cached(prefix: List[int]) -> List[float]:
         key = tuple(prefix)
-        if key not in _ROW_CACHE:
-            _ROW_CACHE[key] = tuple(next_token_logits(prefix))
-        return list(_ROW_CACHE[key])
+        if key not in row_cache:
+            row_cache[key] = tuple(next_token_logits(prefix))
+        return list(row_cache[key])
```

- **Why an LLM makes this mistake:** The statement asks for a cache that a greedy run and a beam run can share, and a module-level dictionary seems to serve that goal. Many short scripts use this pattern with a single model, where it does no harm. The model does not ask what happens when a second function is wrapped.
- **Missing test:** Add this method to `test_solution.py` inside any `unittest.TestCase` class. It fails on the candidate, and it passes on the reference and on the fix above.

```python
def test_wrappers_do_not_share_rows(self):
    first = call_once_per_prefix(lambda prefix: [0.0, -1.0])
    second = call_once_per_prefix(lambda prefix: [-1.0, 0.0])
    self.assertEqual(list(first([7])), [0.0, -1.0])
    self.assertEqual(list(second([7])), [-1.0, 0.0])
    self.assertEqual(list(first([7])), [0.0, -1.0])
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find and prove (1 point):** The candidate names the faulty line and gives a concrete input with the wrong and the right result.
- **Fix (1 point):** The change is correct and small, and it breaks no other test. For Bug 1, give half a point if only the returned list is sorted.
- **Explain and test (1 point):** The candidate says why the code is wrong and names a test that would catch it. For Bug 1, a small fixed input is better than relying on the random test.

| Points | Reading |
|---|---|
| 8 to 9 | Strong. The silent bug was found and proved. |
| 5 to 7 | Good. Both bugs that the tests catch were handled well. |
| 3 to 4 | Mixed. The candidate leaned on the failing tests and explained little. |
| 0 to 2 | Practice again after you review `solution.md`. |

Take away 1 point for each correct piece of code that is reported as a bug without a failing input. One likely false alarm is `max` in `_run_greedy`, which returns the first maximum and so already prefers the smaller token id. Another is the token `eos_token` that a finished beam yields, because the code never appends it to that beam.
