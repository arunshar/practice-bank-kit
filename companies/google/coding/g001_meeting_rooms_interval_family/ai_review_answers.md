# g001 AI review card: answer key

The candidate has 3 planted bugs. Two of them make existing tests fail, and one of them is silent. Every other function in `ai_candidate.py` matches the reference solution, so a claimed bug anywhere else counts as a false alarm unless the candidate proves it with a failing input.

**Bug 1:** `min_meeting_rooms`, line 39, `if ends and ends[0] < s:`.

The comparison is strict, so a room whose meeting ends at time s is not reused by a meeting that starts at s. That treats intervals as closed, but the statement says they are half-open, and touching meetings can share a room.

- **Failing input:** `min_meeting_rooms([[1, 2], [2, 3]])` returns 2, and the right answer is 1. The chain `[[1, 2], [2, 3], [3, 4]]` returns 2, and the right answer is 1. It returns 2 and not 3 because the third meeting does reuse the room that ends at 2.
- **Caught by:** `TestBase.test_edges` (the touching chain), `TestBase.test_random` (it disagrees with the brute force and with `peak_concurrency`) and `TestAdversarialReview.test_identical_and_touching_chain`.
- **Fix:**

```diff
-        if ends and ends[0] < s:
+        if ends and ends[0] <= s:
```

- **Why an LLM makes it:** Most training examples of the heap solution are copied between LC 252, LC 253 and closed-interval variants, and the `<` versus `<=` choice is the only line that encodes the boundary rule. The model writes the common form and does not check it against the half-open assumption. The sweep line in the same file sorts ends before starts and so handles the boundary correctly, which makes the two functions quietly disagree.

**Bug 2:** `most_booked_room`, line 414, `if count[r] >= count[best]:`.

The manual argmax loop uses `>=`, so on a tie it moves to the larger room number. The statement says ties go to the smaller room number.

- **Failing input:** `most_booked_room(2, [[0, 5], [1, 6]])` returns 1, and the right answer is 0, because each room hosts one meeting. The statement's own example `most_booked_room(2, [[0, 10], [1, 5], [2, 7], [3, 4]])` also returns 1 instead of 0.
- **Caught by:** `TestMeetingRoomsIII.test_example` and `TestMeetingRoomsIII.test_random`.
- **Fix:**

```diff
-        if count[r] >= count[best]:
+        if count[r] > count[best]:
```

The cleaner fix is `return max(range(n), key=lambda r: (count[r], -r))`, which states the tie rule in the key.

- **Why an LLM makes it:** The model hand-rolls an argmax loop and picks the comparison by habit. The `>=` form appears often in "last index of the maximum" code, and the tie rule sits at the end of a long statement, far from the line that needs it. The heaps above the loop do follow the smaller-room rule, so the code looks consistent at a glance.

**Bug 3:** `assign_cars`, lines 296 to 305, the `for c, t in enumerate(free_at):` scan.

For each request the code scans every car from car 1 to find the first one that is free. The answers are correct, because the first free car in the scan is the free car with the smallest number. The cost is O(M times N) in the worst case, and the variant allows M and N up to 2*10^5. When every request overlaps the earlier ones, the scan touches every car each time, which is about 2*10^10 steps at full size.

- **Failing input:** Use 20,000 requests `(i, 10**9, i)` with `n_cars = 20000`. The output `(20000, [(0, 1), (1, 2), ...])` is correct, but the call takes about 3.5 to 4.4 seconds on this machine. The heap version takes about 0.01 seconds. At the stated limit of 2*10^5 requests the scan would run about 100 times longer than at 20,000.
- **Caught by:** silent: no existing test catches it. `TestAdversarialReview.test_large_inputs_fast` times several functions on 2*10^5 meetings, but it never calls `assign_cars`, and the other car tests use at most 10 requests.
- **Fix:** Keep a min-heap of `(return_time, car)` for busy cars and a min-heap of free car numbers, as `assign_rooms` already does in the same file.

```diff
-    free_at: list[int] = []
+    busy: list[tuple[int, int]] = []
+    free: list[int] = []
+    used = 0
     car_of = [0] * len(requests)
     for i in order:
         pick, ret, _ = requests[i]
-        for c, t in enumerate(free_at):
-            if t <= pick:
-                car = c + 1
-                break
-        else:
-            if n_cars is not None and len(free_at) == n_cars:
-                return -1
-            free_at.append(ret)
-            car = len(free_at)
-        free_at[car - 1] = ret
+        while busy and busy[0][0] <= pick:
+            heapq.heappush(free, heapq.heappop(busy)[1])
+        if free:
+            car = heapq.heappop(free)
+        else:
+            if n_cars is not None and used == n_cars:
+                return -1
+            used += 1
+            car = used
         car_of[i] = car
-    return len(free_at), [(requests[i][2], car_of[i]) for i in range(len(requests))]
+        heapq.heappush(busy, (ret, car))
+    return used, [(requests[i][2], car_of[i]) for i in range(len(requests))]
```

- **Why an LLM makes it:** The "smallest free car id" rule is easiest to satisfy with a first-fit scan, and the scan reads as obviously correct. The model optimizes for a clear and correct answer on the examples and does not reread the constraints line. Small tests pass, so nothing pushes back until the input is large.
- **Test that catches it:** Add this method to a test class in `test_solution.py`, and add `import time` at the top of the file. The heap version finishes in about 0.01 seconds and the scan takes about 3.5 to 4.4 seconds, so the 1 second budget leaves a wide margin on both sides.

```python
    def test_assign_cars_many_overlapping_requests_is_fast(self):
        # Every request overlaps every earlier one, so the fleet grows to n.
        # A per-request scan over all cars is quadratic on this input.
        n = 20_000
        req = [(i, 10**9, i) for i in range(n)]
        t0 = time.perf_counter()
        used, pairs = assign_cars(req, n)
        elapsed = time.perf_counter() - t0
        self.assertEqual(used, n)
        self.assertEqual([c for _, c in pairs], list(range(1, n + 1)))
        self.assertLess(elapsed, 1.0)
```

**Missing tests:** The suite has no scale test for `assign_cars` or `assign_rooms`, even though the car variant states limits of 2*10^5. A good answer also notes that the random tests only check that room and car choices are valid, so a test of the smallest-free-id rule on a hand-built case would pin that contract down.

**Scoring:**

- **Bugs found:** Give 1 point for each bug that the candidate finds and proves with a concrete failing input and the expected output, for a maximum of 3. Give half a point when the candidate names the right line but cannot produce a failing input.
- **Fixes:** Give 1 point for each correct, minimal fix that turns the failing tests green without breaking others, for a maximum of 3. For Bug 3 the fix must restore O(M log M) time, so a faster scan with the same worst case does not count.
- **Silent bug and test quality:** Give 2 points for catching Bug 3 from the constraints and writing a test that fails on the candidate and passes on the fix. Give 1 point for naming the complexity problem without a test.
- **False alarms:** Subtract half a point for each claimed bug elsewhere that the candidate cannot prove with a failing input.
- **Communication:** Give up to 2 points for clear reasoning aloud: tying each bug to the rule it breaks, stating the risk to users, and saying what test was missing.
- **Bands:** A score of 9 or 10 is a strong hire signal. A score of 6 to 8 means the candidate found the visible bugs but missed the silent one or wrote weak tests. A score below 6 means the review missed a test-visible bug or produced several false alarms.
