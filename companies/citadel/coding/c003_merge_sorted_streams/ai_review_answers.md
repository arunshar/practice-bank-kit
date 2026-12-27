# c003 AI review answers

Do not read this file before you try the card in `ai_review.md`. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `merge_by_timestamp`, lines 127 to 139, splits a timestamp that repeats inside one feed.

- **What is wrong:** The inner loop pops every head that has the current timestamp, and the feeds advance only after the group is closed. If a feed holds the same timestamp again, that event enters the heap too late. It then forms a second output row for the same timestamp.
- **Minimal input:** `merge_by_timestamp([[(1, 10), (1, 20)]])`
- **Wrong output:** `[(1, 10), (1, 20)]`
- **Right output:** `[(1, 30)]`
- **Caught by:** `MergeByTimestampTest.test_repeats_inside_one_feed_join_the_group`, `MergeByTimestampTest.test_random_against_brute_force` and `AdversarialTest.test_tied_payloads_are_never_compared`.
- **Fix:** Push each successor right after its pop, while the group is still open. Close the group after the inner loop ends.

```diff
         group: list[int] = []
-        contributors: list[int] = []
         while heap and heap[0][0] == current:
             _, index, value = heapq.heappop(heap)
             group.append(value)
-            contributors.append(index)
-        merged.append((current, combine(group)))
-
-        for index in contributors:
             for timestamp, value in itertools.islice(iterators[index], 1):
                 if timestamp < current:
                     raise ValueError(f"feed {index} is not in ascending timestamp order")
                 heapq.heappush(heap, (timestamp, index, value))
+        merged.append((current, combine(group)))
```

- **Why an LLM makes this mistake:** The statement says to combine the elements at the front of several lists. "Pop all equal heads, then advance those lists" is a direct translation of that sentence. It is correct when timestamps are unique inside each feed, and the usual small examples have that property.

**Bug 2:** `absolute_prices`, lines 150, 154 and 166, breaks ties by push order. The rule asks for the lower feed index.

- **What is wrong:** The heap entry is `(timestamp, sequence number, feed index, change)`. The first entries get their numbers in feed order, so simple ties look right. A successor always gets a larger number than the entries already in the heap. A low feed therefore loses its priority after its first event.
- **Minimal input:** `absolute_prices([[(1, 1), (1, 2)], [(1, 10)]])`
- **Wrong output:** `[1, 11, 13]`
- **Right output:** `[1, 3, 13]`
- **Caught by:** `AbsolutePricesTest.test_example_3`, `AbsolutePricesTest.test_random_against_brute_force` and `AdversarialTest.test_lower_feed_that_reaches_a_tie_late_still_goes_first`.
- **Fix:** Remove the sequence number, so that the feed index settles ties. Each feed has at most one entry in the heap, so the change is never compared.

```diff
-    sequence = itertools.count()
-    heap: list[tuple[int, int, int, int]] = []
+    heap: list[tuple[int, int, int]] = []
...
-            heap.append((timestamp, next(sequence), index, change))
+            heap.append((timestamp, index, change))
...
-        current, _, index, change = heapq.heappop(heap)
+        current, index, change = heapq.heappop(heap)
...
-            heapq.heappush(heap, (timestamp, next(sequence), index, next_change))
+            heapq.heappush(heap, (timestamp, index, next_change))
```

- **Why an LLM makes this mistake:** A counter in the heap entry is a well-known Python pattern for stable priority queues, and it appears in many examples. It makes the order deterministic, which sounds like the requirement. The required order here is a different one.

**Bug 3:** `MergedStream.__init__`, lines 66 to 70, has a hidden quadratic step in the check for duplicate streams.

- **What is wrong:** `stream in self._streams` scans a list, and it runs once for each stream. Construction does k(k - 1)/2 comparisons, so it takes O(k^2) time. The module docstring claims O(k + N log k). The operator `in` also uses `==`, so two different stream objects that define equality by value would be rejected by mistake.
- **Minimal input:** Build a `MergedStream` from 500 one-element streams and count the calls to `__eq__`.
- **Wrong output:** The constructor makes 124,750 equality calls. The merged values are correct, so only the cost shows the bug.
- **Right output:** The constructor needs no equality calls when it compares identities through a set.
- **Timing evidence:** Construction from one-element `ListStream` objects took about 0.25 s for k = 4,000, 1.1 s for k = 8,000 and 5.5 s for k = 16,000 in one local run. The time grows by a factor of four or more when k doubles. The fixed version took less than 0.03 s at every size.
- **Caught by:** silent: no existing test catches it. `test_many_streams` uses 2,000 streams, and it checks only the values.
- **Fix:** Compare object identities in a set.

```diff
-        self._streams: list[Stream] = []
-        for stream in streams:
-            if stream in self._streams:
-                raise ValueError("the same stream object was passed twice")
-            self._streams.append(stream)
+        self._streams: list[Stream] = list(streams)
+        if len({id(stream) for stream in self._streams}) != len(self._streams):
+            raise ValueError("the same stream object was passed twice")
```

- **Why an LLM makes this mistake:** The line reads like plain English, and its cost is hidden inside `in`. The model puts its attention on the heap and states the textbook complexity of the merge. It does not add the cost of input validation.

This test catches the bug by counting comparisons, so it does not depend on the speed of the machine. Add the helper class beside `CountingStream` and the method to `MergedStreamTest`.

```python
class EqualityCountingStream(ListStream):
    comparisons = 0

    def __eq__(self, other):
        EqualityCountingStream.comparisons += 1
        return self is other

    __hash__ = object.__hash__

# inside MergedStreamTest
    def test_construction_does_not_compare_every_pair(self):
        EqualityCountingStream.comparisons = 0
        k = 500
        merged = MergedStream([EqualityCountingStream([i]) for i in range(k)])
        self.assertEqual(list(merged), list(range(k)))
        self.assertLessEqual(EqualityCountingStream.comparisons, 10 * k)
```

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the faulty line and the rule or claim that it breaks.
- Give 1 point for a proof. Bugs 1 and 2 need an input with both outputs, and Bug 3 needs a count or a timing.
- Give 1 point for a correct small fix that keeps the other tests green.

| Score | Reading |
|---|---|
| 8 to 9 | This is a strong result. The candidate checked the cost claims as well as the outputs. |
| 5 to 7 | This is a passing result. The candidate usually fixed both failing behaviors and missed the silent bug. |
| 0 to 4 | The candidate should practice again. Trace a feed that repeats a timestamp by hand first. |

Take 1 point off for each reported bug that is not real and that the candidate defends without a failing input. Rewriting the whole file earns no fix points, because the round tests review skill.
