# d002 AI review answers

The candidate passes 46 of the 51 existing tests. It has three planted bugs. Two of them make existing tests fail, and one is silent. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `DasherPicker.adjust_key`, lines 66 and 67, moves the cursor back after a removal.

- **What is wrong:** The code subtracts one from the cursor when the gap lies before it. That repair suits a list whose later entries all shift left. Here only the last entry moves, so every other dasher keeps its slot. `question.md` says that the cursor keeps its slot number and returns to 0 only when that slot no longer exists.
- **Minimal input:** Start with `DasherPicker(["a", "b", "c"])`, call `pick()` once, call `remove("a")`, and then pick three times.
- **Wrong output:** The three picks are `c b c`.
- **Right output:** The three picks are `b c b`.
- **Visible harm:** Start with `a b c d`, pick twice, remove `a`, and pick again. The candidate returns `b` twice in a row. The right pick is `c`.
- **Caught by:** `TestDasherPicker.test_example_5_a_moved_dasher_can_wait` and `TestDasherPicker.test_random_against_brute`.
- **Why an LLM makes this mistake:** Most round-robin code that supports removal uses a shifting list, and "step back if the removed index is before the cursor" is correct there. The model copies the familiar repair without checking it against the swap.

```diff
-        if gap < self._cursor:
-            self._cursor -= 1
-        elif self._cursor >= len(self._dashers):
+        if self._cursor >= len(self._dashers):
             self._cursor = 0
```

**Bug 2:** `HashRing._first_index`, line 331, uses `bisect_right` where the rule needs `bisect_left`.

- **What is wrong:** A key belongs to the first point whose hash is at least its own, so an equal hash is a hit. `bisect_right` skips every point with an equal hash. It also skips the tie rule, under which the smaller node name wins.
- **Minimal input:** Use one point per node, with A at 10 and B at 20, and look up a key whose hash is 10.
- **Wrong output:** `get_node` returns `B`.
- **Right output:** `get_node` returns `A`.
- **Caught by:** `TestHashRing.test_example_8_touching_wrap_and_tie`, `TestHashRing.test_random_against_brute` and `TestAssignBounded.test_repeated_key_against_brute`. The last one fails because `assign_bounded` starts its walk at the same index.
- **Why an LLM makes this mistake:** Many published ring examples use `bisect` or `bisect_right`, and with a 64-bit hash an exact match almost never happens. The boundary shows only when a test supplies its own small hash values.

```diff
-        index = bisect.bisect_right(self._points, self._hash(key), key=lambda point: point[0])
+        index = bisect.bisect_left(self._points, self._hash(key), key=lambda point: point[0])
```

**Bug 3:** `ConsistentHashRouter.add_pod`, lines 363 and 364, changes the pod map before the ring has accepted the name.

- **What is wrong:** A repeated name raises `ValueError`, as it should. By then the new `Pod` object has already replaced the live one in `_pods`. The router now reads the availability flag of an object that it claims to have rejected.
- **Minimal input:** Build a router over one available pod `p0`. Call `add_pod(Pod("p0", available=False))`, catch the `ValueError`, and route any request.
- **Wrong output:** `route` returns `None`, so a rejected call has taken the service down.
- **Right output:** `route` returns the original `p0`.
- **Caught by:** silent: no existing test catches it. `TestConsistentHashRouter.test_add_and_remove_pod` checks that the error is raised, but it does not check the router afterwards.
- **Why an LLM makes this mistake:** The two lines look independent, and the normal path works in either sequence. A model tends to check that an error is raised and to forget the state that the failed call leaves behind.

```diff
-        self._pods[pod.name] = pod
         self._ring.add_node(pod.name)
+        self._pods[pod.name] = pod
```

This method fits in `TestConsistentHashRouter`. It fails on the candidate and passes on the reference solution.

```python
def test_rejected_pod_does_not_replace_the_live_one(self):
    live = Pod("p0")
    router = ConsistentHashRouter(Backend("api", [live]))
    with self.assertRaises(ValueError):
        router.add_pod(Pod("p0", available=False))
    self.assertIs(router.route(HttpRequest("u")), live)
```

**Missing tests:** The suite needs the test above. More generally, each test that expects an exception should also check that the object did not change.

**Scoring:** Give up to 3 points per bug, for a total of 9.

- **Find:** Give 1 point for naming the line and the rule that it breaks.
- **Prove:** Give 1 point for a small input with both the wrong output and the right output.
- **Fix:** Give 1 point for a small repair that keeps the signatures and the running times.
- **Strong result:** A score of 8 or 9 includes the silent bug and a test for it.
- **Passing result:** A score of 6 or 7 usually means that both bugs with failing tests are proved and fixed.
- **Needs practice:** A score of 5 or less means that you should repeat the card after you review the invariants in `solution.md`.
- **Deduction:** Take away 1 point for each correct piece of code that was reported as a bug without a failing input.
