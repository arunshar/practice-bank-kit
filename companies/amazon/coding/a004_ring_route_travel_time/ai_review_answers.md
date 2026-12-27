# a004 AI review answers

Do not read this file before you try the card. The candidate has three planted bugs. Two of them fail existing tests, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `_clockwise_time`, line 41, charges a full loop when the drone is already at the requested hub.

- **What is wrong:** The check `end > start` sends the case `end == start` to the wrapping branch. That branch returns the full loop time. The statement says that a leg from a hub to itself costs 0. `_shortest_time` returns 0 for equal hubs on its own, so only the clockwise version shows the bug.
- **Minimal input:** `clockwise_delivery_time([3, 2, 4, 6], [1])` returns 15, and the right answer is 0. With the route `[3, 3]` it returns 20, and the right answer is 5.
- **Caught by:** `TestClockwise.test_repeat_costs_zero` fails only because of this bug. The clockwise checks in `TestTwoHubs.test_every_small_ring_of_two`, `TestSingleLegs.test_every_pair_on_a_hand_checked_ring` and `TestRandomAgainstBruteForce.test_random` also catch it.
- **Fix:**

```diff
-    if end > start:
+    if end >= start:
         return prefix[end - 1] - prefix[start - 1]
```

- **Why an LLM makes this mistake:** The model thinks of two cases, which are "ahead" and "wrap around". The equal case falls into the second one without a decision. The model then patches the equal case in the helper where it noticed it, and the other caller stays wrong.

**Bug 2:** `_shortest_time`, lines 53 to 56, picks the direction with fewer edges and not the direction with less time.

- **What is wrong:** Edge times differ, so a path with one edge can cost more than a path with four edges. When both directions have the same number of edges, the code always flies clockwise, even if that is slower.
- **Minimal input:** `min_delivery_time([5, 1], [2])` returns 5, and the right answer is 1. A clearer example is `min_delivery_time([100, 1, 1, 1, 1], [2])`, which returns 100 when the right answer is 4.
- **Caught by:** `TestMinDelivery.test_fewer_hops_can_cost_more`, `TestMinDelivery.test_examples` and `TestQueries.test_example` fail only because of this bug. The shortest-time checks in `TestTwoHubs`, `TestSingleLegs` and `TestRandomAgainstBruteForce` also catch it.
- **Fix:**

```diff
-    hub_count = len(prefix) - 1
-    hops = (end - start) % hub_count
-    if hops <= hub_count - hops:
-        return clockwise
-    return prefix[-1] - clockwise
+    return min(clockwise, prefix[-1] - clockwise)
```

- **Why an LLM makes this mistake:** Many ring problems have equal steps, such as a dial or a circular list, and there the hop count does decide the direction. The model reuses that familiar pattern and does not check that this ring has weights.

**Bug 3:** `_pair_distance`, line 61, rebuilds the prefix sums for every pair. `total_query_distance` calls it on line 110.

- **What is wrong:** Each pair costs $O(m)$ time, so $k$ pairs cost $O(mk)$. The intended cost is $O(m + k)$. The returned totals are not affected by this bug. At the limits of 100,000 hubs and 100,000 pairs, the code does about $10^{10}$ steps.
- **Minimal input:** Use `[1] * 100_000` as the ring and `[(1, 2)] * k` as the pairs. The wrong behavior is the growth in running time. In one local run, 100 pairs took about 0.17 seconds and 200 pairs took about 0.32 seconds. With the fix, both took about 0.005 seconds. The totals, 100 and 200, are right in both versions. On a small ring, `[3, 2, 4, 6]` with 50 pairs makes the code read the whole ring 51 times, and the fixed code reads it twice.
- **Caught by:** This bug is silent: no existing test catches it. `TestMinDelivery.test_large_input` uses a large ring, but it never calls `total_query_distance`.
- **Fix:**

```diff
     _validate_times(transition_times)
-    return sum(_pair_distance(transition_times, a, b) for a, b in queries)
+    prefix = _build_prefix(transition_times)
+    return sum(_shortest_time(prefix, a, b) for a, b in queries)
```

Delete `_pair_distance` afterwards, because nothing else calls it.

- **Why an LLM makes this mistake:** The pairs are independent, so the model writes a neat helper that answers one pair from the raw input. The helper hides the setup cost, and the calling line looks like constant work per pair.

This test catches Bug 3 without a timer. It counts full passes over the ring, and the count must not depend on the number of pairs. Add the class and the method to `test_solution.py`:

```python
class CountingList(list):
    """A list that counts how often it is iterated or sliced."""

    passes = 0

    def __iter__(self):
        self.passes += 1
        return super().__iter__()

    def __getitem__(self, key):
        if isinstance(key, slice):
            self.passes += 1
        return super().__getitem__(key)

class TestQueryCost(unittest.TestCase):
    def test_ring_is_not_reread_for_every_pair(self):
        def passes(pair_count):
            times = CountingList([3, 2, 4, 6])
            total_query_distance(times, [(1, 3)] * pair_count)
            return times.passes

        self.assertEqual(passes(50), passes(1))
```

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- Give 1 point for naming the bug and its line.
- Give 1 point for proof. Bugs 1 and 2 need a failing input with the wrong and the right output. Bug 3 needs a cost argument or a measurement.
- Give 1 point for a correct small fix that keeps the other tests green.

A score of 8 or 9 is strong, and it needs Bug 3. A score of 5 to 7 is a pass if Bugs 1 and 2 are both fixed. A score below 5 means that you should practice this card again. Take off 1 point for each false alarm that you insist on after checking it. A candidate who only makes the failing tests pass can earn at most 6 points, because the tests do not show Bug 3.
