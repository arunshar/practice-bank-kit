# a001 AI review answers

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent. `practicebank test a001 --target candidate` shows 4 failing tests out of 56 before any fix. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `RateLimiter.allow`, line 264, treats the time window as closed at its far end.

- **What is wrong:** The contract says that an accepted request counts while less than `window_seconds` have passed, and that it no longer counts at exactly `window_seconds`. The code drops an old request only when its age is greater than the window, so a request that is exactly one window old still uses up a slot. `PostGuard` uses this class, so it has the same fault.
- **Minimal input:** `r = RateLimiter(1, 10)`, then `r.allow("a", 0)`, then `r.allow("a", 10)`.
- **Wrong output:** The second call returns `False`.
- **Right output:** The second call returns `True`.
- **Caught by:** `ThrottleTests.test_edge_of_the_period`, `ThrottleTests.test_guard` and `ThrottleTests.test_random_against_full_history`.
- **Fix:**

```diff
-        while history and now - history[0] > self._window:
+        while history and now - history[0] >= self._window:
```

- **Why an LLM makes this mistake:** The comment "requests that have left the window" sounds right with either operator. Many published rate limiters use each version, so the model picks a familiar form and does not check the boundary sentence in the contract.

**Bug 2:** `WatchListService.add_movies`, line 540, writes to the stored list before all checks have passed.

- **What is wrong:** A bulk add is all or nothing, and a rejected request changes no saved record. The loop appends each movie as soon as that movie passes the duplicate check. When a later movie is a duplicate, the call returns 409 but the earlier movies stay in the list.
- **Minimal input:** `s = WatchListService([1, 2])`, then `s.create_list("w")`, `s.add_movies(1, [1])` and `s.add_movies(1, [2, 1])`.
- **Wrong output:** The last call returns 409, and `s.get_list(1)` shows the movies `[1, 2]`.
- **Right output:** The last call returns 409, and `s.get_list(1)` shows the movies `[1]`.
- **Caught by:** `WatchListTests.test_rejected_bulk_add_changes_nothing`. Only its last assertion fails, because every status code is correct.
- **Fix:**

```diff
             present.add(movie_id)
-            record["movies"].append(movie_id)
+        record["movies"].extend(requested)
         return _success(201, list=record)
```

- **Why an LLM makes this mistake:** One loop that checks and writes is short and looks tidy. The model sees the correct status code on every path, and it does not trace what is already stored when the loop returns early.

**Bug 3:** `route_return`, lines 644 to 649, applies the rules in the wrong order.

- **What is wrong:** The first rule that fits decides, and the first rule covers both a final sale and more than 30 days. The code splits that rule in two and puts the damaged check between the halves. A damaged item that comes back too late is then recycled, although it must be denied.
- **Minimal input:** `route_return('{"days_since_delivery": 31, "price": 10, "condition": "damaged", "final_sale": false}')`
- **Wrong output:** `"recycle"`
- **Right output:** `"deny"`
- **Caught by:** silent: no existing test catches it. The tests try 31 days only with a new item, and they try a damaged item only within 30 days.
- **Fix:**

```diff
-    if final_sale:
+    if final_sale or days > RETURN_WINDOW_DAYS:
         return "deny"
     if condition == "damaged":
         return "recycle"
-    if days > RETURN_WINDOW_DAYS:
-        return "deny"
     if price >= INSPECTION_PRICE:
```

- **Why an LLM makes this mistake:** The model likes one simple condition per guard clause, so it splits a rule that joins two conditions. Each clause is correct alone, and only an input that fits two rules shows that the order matters.
- **Missing test:** This method fails on the original candidate and passes after the fix. Add it to `RoutingTests`.

```python
    def test_late_damaged_return_is_denied(self):
        raw = ('{"days_since_delivery": 31, "price": 10, "condition": "damaged", '
               '"final_sale": false}')
        self.assertEqual(route_return(raw), "deny")
```

**Effect of each fix alone:** Each row was checked on a temporary copy of the candidate.

| Bugs fixed | Existing tests that still fail | New test |
|---|---|---|
| none | 4 | fails |
| only Bug 1 | 1, the watch list test | fails |
| only Bug 2 | 3, all in `ThrottleTests` | fails |
| only Bug 3 | 4 | passes |
| Bugs 1 and 2 | 0 | fails |
| all three | 0 | passes |

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **Find (1 point):** The candidate names the function and the rule that it breaks.
- **Prove (1 point):** The candidate gives a concrete input with the wrong output and the right output.
- **Fix (1 point):** The change is small, meets the contract and breaks no other test. For Bug 3, this point also needs a test that would have caught the bug.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong result. The candidate kept reviewing after the tests turned green. |
| 5 to 7 | This is a passing result. The usual gap is Bug 3, which no existing test shows. |
| 0 to 4 | More practice is needed. Start from each failing assertion and trace it back to one line. |

Take off 1 point for each correct piece of code that the candidate reports as a bug without a failing input. Take off 2 points for an edit to an existing test that hides a failure.
