# q002 AI review answers

Read this file only after you finish the review. The line numbers refer to the original `ai_candidate.py`. That file fails 5 of the 39 existing tests.

## The bugs

**Bug 1:** `per_entity_rate_limiter`, lines 84 and 85. The code rebuilds both lists on every request.

- **What is wrong:** Each request copies every live timestamp of its user and of its experience. The cost of one request is therefore proportional to the number of live entries, which can reach `maxRequests`. The total time is $O(n \cdot \min(n, L))$ for $n$ requests and cap $L$. The module docstring claims linear time, and the claim is false for this function. The decisions are still correct.
- **Minimal input:** No input gives a wrong list, so the proof is a running time. Send $n$ requests from different users to one experience, with a window and a cap that are too large to matter: `per_entity_rate_limiter(list(range(n)), list(range(n)), ["hot"] * n, 10**6, n)`.
- **Wrong result:** With `n = 20000`, the call returned the right list in about 1.6 seconds on the machine that checked this card. Doubling `n` makes the time about four times as long. The practice constraint allows 200,000 requests.
- **Right result:** The call should return the same list in linear time. The fixed version took about 0.01 seconds for `n = 20000`.
- **Caught by:** silent: no existing test catches it. `Part1Test.test_large_input` checks the speed of `rate_limiter` only, and every test of Part 2 uses short lists.
- **Fix:** Use deques and remove only the expired entries at the front. The helper `_evict` already does this.

```diff
-    by_user: Dict[int, List[int]] = defaultdict(list)
-    by_experience: Dict[str, List[int]] = defaultdict(list)
+    by_user: Dict[int, Deque[int]] = defaultdict(deque)
+    by_experience: Dict[str, Deque[int]] = defaultdict(deque)
...
-        by_user[user] = [seen for seen in by_user[user] if seen > cutoff]
-        by_experience[experience] = [seen for seen in by_experience[experience] if seen > cutoff]
+        _evict(by_user[user], cutoff)
+        _evict(by_experience[experience], cutoff)
```

- **Why an LLM makes this mistake:** Filtering a list in one line is a very common Python pattern, and it looks clean. Small examples give the right answers, so nothing exposes the cost. The model also writes the complexity claim from the known algorithm, and it does not check that claim against each function.

This test method catches the bug. Add it to `Part2Test`, where `time` is already imported:

```python
    def test_one_popular_experience_stays_linear(self):
        n = 50_000
        times = list(range(n))
        start = time.perf_counter()
        got = per_entity_rate_limiter(times, times, ["hot"] * n, 10**6, n)
        self.assertLess(time.perf_counter() - start, 2)
        self.assertEqual(got, [True] * n)
```

**Bug 2:** `multi_field_rate_limiter_with_limits`, lines 133 to 136. The code records a request in one field before it has checked the other fields.

- **What is wrong:** The loop checks a field and appends to its window in the same step. When one field has room and another field is full, the request is denied but still uses capacity in the first field. The statement says that a denied request counts against nothing. `multi_field_rate_limiter` calls this function, so it has the same bug.
- **Minimal input:** `multi_field_rate_limiter([1, 2, 3], {"user": [1, 2, 2], "experience": ["A", "A", "B"]}, 10, 1)`
- **Wrong output:** `[True, False, False]`
- **Right output:** `[True, False, True]`. Experience A denies the request at time 2, so user 2 must still have full capacity at time 3.
- **Caught by:** `MultiFieldTest.test_one_limit_per_field`, `MultiFieldTest.test_random_against_brute_force` and `Part2Test.test_random_against_brute_force`. The last one fails because it also calls `multi_field_rate_limiter`. `per_entity_rate_limiter` gives correct decisions.
- **Fix:** Check every field first, and write only after all of them have room.

```diff
         accepted = True
+        current: List[Deque[int]] = []
         for name, (window_length, max_requests) in limitsByName.items():
             window = windows[name][fieldsByName[name][i]]
             _evict(window, timestamp - window_length)
-            if len(window) < max_requests:
-                window.append(timestamp)
-            else:
+            current.append(window)
+            if len(window) >= max_requests:
                 accepted = False
+        if accepted:
+            for window in current:
+                window.append(timestamp)
```

- **Why an LLM makes this mistake:** Part 1 checks and appends in one step, and that is correct for one window. The model wraps the same step in a loop over fields when it generalizes the code. The rule that ties the fields together is then lost.

**Bug 3:** `StreamingRateLimiter.allow`, lines 164 to 166. The call to `all` stops at the first full field.

- **What is wrong:** `_has_room` does two jobs. It removes the expired events of a field, and then it compares the count with the cap. `all` reads a generator, so it stops at the first field that has no room. The fields after it keep their expired events. The decisions stay correct, because a field always expires its events before its own check. `tracked_entities()` is wrong, because the statement says that it must count only pairs with an accepted request in the current window.
- **Minimal input:** Create `StreamingRateLimiter({"user": (9, 1), "ip": (2, 1)})`. Call `allow(0, {"user": 1, "ip": "x"})`, then `allow(2, {"user": 1, "ip": "y"})`, and then `tracked_entities()`.
- **Wrong output:** The two calls return `True` and `False`, and `tracked_entities()` returns `2`.
- **Right output:** The two calls return `True` and `False`, and `tracked_entities()` returns `1`. The event of IP address `"x"` expired at time 2.
- **Caught by:** `StreamingTest.test_denial_still_expires_every_field` and `StreamingTest.test_tracked_entities_against_brute_force`.
- **Fix:** Build the whole list first, so that every field expires its events. A separate loop that expires every field before the checks is clearer still.

```diff
         accepted = all(
-            self._has_room(name, value, timestamp) for name, value in valuesByName.items()
+            [self._has_room(name, value, timestamp) for name, value in valuesByName.items()]
         )
```

- **Why an LLM makes this mistake:** `all` with a generator is the usual Python way to test every item, and stopping early normally saves work. The name `_has_room` sounds like a plain question, so the side effect is easy to forget.

**Scoring:**

Give up to 3 points for each bug, for a total of 9.

- Give 1 point for finding the bug and naming the rule that it breaks.
- Give 1 point for the proof. Bugs 2 and 3 need a failing input with the expected output. Bug 1 needs a timing or a clear cost argument.
- Give 1 point for a small and correct fix that keeps the other tests green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. You found all three bugs, including the silent one. |
| 5 to 7 | This is a passing result. You probably found the two bugs that the tests show and missed the cost problem. |
| 0 to 4 | Practice again. Compare each function with each rule of the statement before you run the tests. |

Take away 1 point for each false alarm that you defend as a bug. The `<=` in `_evict` is correct, because a request that is exactly `windowLength` old is outside the window.

After you fix only bugs 2 and 3, all 39 existing tests pass. A reviewer who stops at a green run therefore misses bug 1.
